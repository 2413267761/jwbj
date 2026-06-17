"""真理区：论点与辩论"""
from flask import current_app, render_template, request, redirect, url_for
from flask_login import current_user, login_required

from app.ext import db
from app.model.extras import DebateTopic, DebateReply
from app.util import build_template_path
from app.util.ajax_result import R
from app.util.config_util import config_bool
from app.util.deepseek import check_rate_limit
from app.util.sanitize import markdown_to_safe_html
from app.util.notify import notify_if
from .. import main as main_bp

MAX_TITLE = 200
MAX_TOPIC_CONTENT = 20000
MAX_REPLY_CONTENT = 2048


def _debate_enabled() -> bool:
    return config_bool('H3BLOG_DEBATE', True)


def _reply_moderate() -> bool:
    return config_bool('H3BLOG_DEBATE_MODERATE', False)


def _author_name():
    return (getattr(current_user, 'nickname', '') or current_user.username or '').strip()


def _user_topics(user_id=None):
    """当前用户已发表的论点列表"""
    uid = user_id if user_id is not None else getattr(current_user, 'id', None)
    if not uid:
        return []
    return DebateTopic.query.filter(
        DebateTopic.deleted == 0,
        DebateTopic.create_by == uid,
    ).order_by(DebateTopic.id.desc())


def _visible_replies(topic):
    q = topic.debate_replies.filter(DebateReply.reply_id.is_(None))
    if _reply_moderate():
        q = q.filter(DebateReply.status == 1)
    return q


@main_bp.route('/debate/')
def debate_index():
    if not _debate_enabled():
        return render_template(build_template_path('debate_index.html'), debate_enabled=False)
    page = request.args.get('page', 1, type=int)
    st = request.args.get('st', 'time')
    query = DebateTopic.query.filter(
        DebateTopic.deleted == 0,
        DebateTopic.state == 1,
    )
    if st == 'hot':
        query = query.order_by(DebateTopic.reply_count.desc(), DebateTopic.vc.desc(), DebateTopic.id.desc())
    else:
        query = query.order_by(DebateTopic.id.desc())
    pagination = query.paginate(
        page=page,
        per_page=current_app.config.get('H3BLOG_POST_PER_PAGE', 10),
        error_out=False,
    )
    return render_template(
        build_template_path('debate_index.html'),
        debate_enabled=True,
        pagination=pagination,
        topics=pagination.items,
        st=st,
    )


@main_bp.route('/debate/mine/')
@login_required
def debate_mine():
    if not _debate_enabled():
        return redirect(url_for('main.index'))
    page = request.args.get('page', 1, type=int)
    pagination = _user_topics().paginate(
        page=page,
        per_page=current_app.config.get('H3BLOG_POST_PER_PAGE', 10),
        error_out=False,
    )
    return render_template(
        build_template_path('debate_mine.html'),
        pagination=pagination,
        topics=pagination.items,
    )


@main_bp.route('/debate/new/')
@login_required
def debate_new():
    if not _debate_enabled():
        return redirect(url_for('main.index'))
    return render_template(build_template_path('debate_new.html'), debate_enabled=True)


@main_bp.route('/debate/create/', methods=['POST'])
@login_required
def debate_create():
    if not _debate_enabled():
        return R.error(msg='真理区功能未开启')

    data = request.get_json(silent=True) or {}
    title = (data.get('title') or '').strip()
    content = (data.get('content') or '').strip()

    if not title:
        return R.error(msg='请填写论点标题')
    if len(title) > MAX_TITLE:
        return R.error(msg=f'标题不超过 {MAX_TITLE} 字')
    if len(content) > MAX_TOPIC_CONTENT:
        return R.error(msg='论点内容过长')

    topic = DebateTopic(
        title=title,
        content=content,
        content_html=markdown_to_safe_html(content),
        author=_author_name(),
        state=1,
        reply_count=0,
        vc=0,
        create_by=current_user.id,
    )
    db.session.add(topic)
    db.session.commit()
    return R.success({'id': topic.id, 'url': url_for('main.debate_detail', topic_id=topic.id)})


def _collect_reply_ids(replies):
    ids = []
    for r in replies:
        ids.append(r.id)
        children = getattr(r, 'replies', None)
        if children:
            ids.extend(_collect_reply_ids(children))
    return ids


@main_bp.route('/debate/<int:topic_id>/')
def debate_detail(topic_id):
    if not _debate_enabled():
        return redirect(url_for('main.index'))
    topic = DebateTopic.query.filter(
        DebateTopic.id == topic_id,
        DebateTopic.deleted == 0,
        DebateTopic.state == 1,
    ).first_or_404()
    topic.vc = (topic.vc or 0) + 1
    db.session.commit()
    replies = _visible_replies(topic).all()
    debate_vote_ids = set()
    if current_user.is_authenticated and replies:
        from app.util.enhance_services import get_debate_vote_reply_ids
        debate_vote_ids = get_debate_vote_reply_ids(
            current_user.id, _collect_reply_ids(replies),
        )
    is_owner = (
        current_user.is_authenticated
        and topic.create_by == current_user.id
    )
    return render_template(
        build_template_path('debate_detail.html'),
        topic=topic,
        replies=replies,
        reply_moderate=_reply_moderate(),
        is_owner=is_owner,
        debate_vote_ids=debate_vote_ids,
    )


@main_bp.route('/debate/<int:topic_id>/reply/', methods=['POST'])
@login_required
def debate_reply(topic_id):
    if not _debate_enabled():
        return R.error(msg='真理区功能未开启')
    if not check_rate_limit('debate_reply', max_calls=60, window=86400):
        return R.error(msg='今日辩论回复次数已达上限，请明天再试')

    topic = DebateTopic.query.filter(
        DebateTopic.id == topic_id,
        DebateTopic.deleted == 0,
        DebateTopic.state == 1,
    ).first()
    if not topic:
        return R.error(msg='论点不存在或已关闭')

    data = request.get_json(silent=True) or {}
    content_md = (data.get('content') or '').strip()
    reply_id = data.get('reply_id') or None

    if not content_md:
        return R.error(msg='评论内容不能为空')
    if len(content_md) > MAX_REPLY_CONTENT:
        return R.error(msg=f'内容不超过 {MAX_REPLY_CONTENT} 字')

    parent = None
    if reply_id:
        parent = DebateReply.query.filter(
            DebateReply.id == reply_id,
            DebateReply.topic_id == topic_id,
        ).first()
        if not parent:
            return R.error(msg='回复对象不存在')

    moderate = _reply_moderate()
    content_html = markdown_to_safe_html(content_md)
    reply = DebateReply(
        topic_id=topic_id,
        user_id=current_user.id,
        content=content_html,
        status=0 if moderate else 1,
        reply_id=parent.id if parent else None,
    )
    db.session.add(reply)
    if not moderate:
        topic.reply_count = (topic.reply_count or 0) + 1
    db.session.commit()

    from flask import url_for
    actor = current_user.id
    topic_link = url_for('main.debate_detail', topic_id=topic_id) + f'#debate-reply-{reply.id}'
    if parent and parent.user_id:
        notify_if(
            parent.user_id,
            '辩论回复',
            f'{current_user.username} 回复了你的观点',
            topic_link,
            actor_id=actor,
        )
    elif not moderate and topic.create_by:
        notify_if(
            topic.create_by,
            '新辩论',
            f'{current_user.username} 参与了你的论点《{topic.title}》',
            topic_link,
            actor_id=actor,
        )
    if (parent and parent.user_id) or (not moderate and topic.create_by):
        db.session.commit()

    if moderate:
        return R.success(msg='评论已提交，审核通过后将展示')
    return R.success({
        'id': reply.id,
        'html': _reply_html(reply, parent),
        'reply_count': topic.reply_count,
    })


def _reply_html(reply, parent=None, voted=False):
    """生成单条回复 HTML 片段（供 AJAX 追加）"""
    user = reply.user
    username = user.username if user else '用户'
    parent_name = parent.user.username if parent and parent.user else ''
    time_str = reply.timestamp.strftime('%Y年%m月%d日 %H:%M') if reply.timestamp else ''
    parent_line = ''
    if parent_name:
        parent_line = (
            f'<span style="color:var(--bp-text-muted);font-weight:400;font-size:12px;">'
            f'回复 @{parent_name}</span>'
        )
    vote_cls = ' is-active' if voted else ''
    upvotes = reply.upvote_count or 0
    vote_btn = (
        f'<button type="button" class="bp-debate-vote-btn{vote_cls}" '
        f'data-reply-id="{reply.id}" aria-label="赞同">'
        f'<i class="fa fa-thumbs-o-up"></i> <span class="bp-debate-vote-count">{upvotes}</span>'
        f'</button>'
    )
    return (
        f'<div class="bp-comment-item" id="debate-reply-{reply.id}">'
        f'<div class="bp-comment-head">'
        f'<img class="bp-comment-avatar" src="/cstatics/img/avatar.png" alt="{username}">'
        f'<div class="bp-comment-meta">'
        f'<div class="bp-comment-user">{username} {parent_line}</div>'
        f'<div class="bp-comment-time">{time_str}</div>'
        f'</div>'
        f'{vote_btn}'
        f'<a class="bp-comment-reply-btn debate-rep-btn" href="#debate-write" '
        f'data-repid="{reply.id}" data-repuser="{username}">回复</a>'
        f'</div>'
        f'<div class="bp-comment-body">{reply.content}</div>'
        f'</div>'
    )

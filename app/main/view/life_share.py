"""生活分享"""
import json

from flask import abort, current_app, render_template, request, redirect, url_for, jsonify
from flask_login import current_user, login_required

from app.ext import db
from app.model.extras import LifeShare, LifeShareLike, LifeShareComment
from app.util import build_template_path, upload
from app.util.ajax_result import R
from app.util.config_util import config_bool
from app.util.deepseek import check_rate_limit
from app.util.notify import notify_if
from .. import main as main_bp

MAX_CONTENT = 2000
MAX_IMAGES = 9
MAX_COMMENT = 500


def _enabled() -> bool:
    return config_bool('H3BLOG_LIFE_SHARE', True)


def _author_name():
    return (getattr(current_user, 'nickname', '') or current_user.username or '').strip()


def _public_query():
    return LifeShare.query.filter(
        LifeShare.deleted == 0,
        LifeShare.state == 1,
        LifeShare.visibility == 1,
    )


def _can_view(item: LifeShare) -> bool:
    if not item or item.deleted:
        return False
    if item.state != 1:
        return (
            current_user.is_authenticated
            and item.create_by == current_user.id
        )
    if item.visibility == 1:
        return True
    return (
        current_user.is_authenticated
        and item.create_by == current_user.id
    )


def _user_liked(life_id: int) -> bool:
    if not current_user.is_authenticated:
        return False
    return LifeShareLike.query.filter_by(
        user_id=current_user.id, life_id=life_id,
    ).first() is not None


def _recount_comments(life_id: int):
    item = LifeShare.query.get(life_id)
    if item:
        item.comment_count = LifeShareComment.query.filter_by(life_id=life_id).count()
        db.session.commit()


@main_bp.route('/life/')
def life_index():
    if not _enabled():
        return render_template(build_template_path('life_index.html'), life_enabled=False)
    page = request.args.get('page', 1, type=int)
    pagination = _public_query().order_by(
        LifeShare.ctime.desc(), LifeShare.id.desc(),
    ).paginate(
        page=page,
        per_page=current_app.config.get('H3BLOG_POST_PER_PAGE', 10),
        error_out=False,
    )
    return render_template(
        build_template_path('life_index.html'),
        life_enabled=True,
        pagination=pagination,
        items=pagination.items,
    )


@main_bp.route('/life/mine/')
@login_required
def life_mine():
    if not _enabled():
        return redirect(url_for('main.index'))
    page = request.args.get('page', 1, type=int)
    q = LifeShare.query.filter(
        LifeShare.deleted == 0,
        LifeShare.create_by == current_user.id,
    )
    pagination = q.order_by(LifeShare.ctime.desc(), LifeShare.id.desc()).paginate(
        page=page,
        per_page=current_app.config.get('H3BLOG_POST_PER_PAGE', 10),
        error_out=False,
    )
    return render_template(
        build_template_path('life_mine.html'),
        pagination=pagination,
        items=pagination.items,
    )


@main_bp.route('/life/new/')
@login_required
def life_new():
    if not _enabled():
        return redirect(url_for('main.index'))
    return render_template(build_template_path('life_new.html'), life_enabled=True)


@main_bp.route('/life/upload/', methods=['POST'])
@login_required
def life_upload():
    if not _enabled():
        return R.error(msg='生活分享功能未开启')
    try:
        url = upload('file', 'life')
        return R.success({'url': url})
    except Exception:
        return R.error(msg='上传失败，请检查文件格式与大小')


@main_bp.route('/life/create/', methods=['POST'])
@login_required
def life_create():
    if not _enabled():
        return R.error(msg='生活分享功能未开启')
    if not check_rate_limit('life_share', max_calls=30, window=86400):
        return R.error(msg='今日发布次数已达上限，请明天再试')

    data = request.get_json(silent=True) or {}
    content = (data.get('content') or '').strip()
    video_url = (data.get('video_url') or '').strip()[:500]
    images_raw = data.get('images') or []
    visibility = 1 if data.get('visibility', 1) in (1, '1', True) else 0

    images = []
    if isinstance(images_raw, list):
        for u in images_raw[:MAX_IMAGES]:
            if isinstance(u, str) and u.strip():
                images.append(u.strip())

    if not content and not images and not video_url:
        return R.error(msg='请至少填写文字、图片或视频其中一项')
    if len(content) > MAX_CONTENT:
        return R.error(msg=f'文字不超过 {MAX_CONTENT} 字')

    item = LifeShare(
        content=content,
        images=json.dumps(images, ensure_ascii=False),
        video_url=video_url,
        author=_author_name(),
        state=1,
        visibility=visibility,
        vc=0,
        like_count=0,
        comment_count=0,
        create_by=current_user.id,
    )
    db.session.add(item)
    db.session.flush()
    from app.util.enhance_services import sync_hashtags_from_text
    sync_hashtags_from_text(content, 'life_share', item.id)
    db.session.commit()
    return R.success({'id': item.id, 'url': url_for('main.life_detail', item_id=item.id)})


@main_bp.route('/life/<int:item_id>/')
def life_detail(item_id):
    if not _enabled():
        return redirect(url_for('main.index'))
    item = LifeShare.query.filter(
        LifeShare.id == item_id, LifeShare.deleted == 0,
    ).first_or_404()
    if not _can_view(item):
        abort(404)
    item.vc = (item.vc or 0) + 1
    db.session.commit()
    comments = LifeShareComment.query.filter_by(life_id=item_id).order_by(
        LifeShareComment.id.asc(),
    ).all()
    is_owner = (
        current_user.is_authenticated
        and item.create_by == current_user.id
    )
    return render_template(
        build_template_path('life_detail.html'),
        item=item,
        comments=comments,
        liked=_user_liked(item_id),
        is_owner=is_owner,
    )


@main_bp.route('/life/<int:item_id>/like/', methods=['POST'])
@login_required
def life_like(item_id):
    if not _enabled():
        return R.error(msg='功能未开启')
    item = LifeShare.query.filter(LifeShare.id == item_id, LifeShare.deleted == 0).first()
    if not item or not _can_view(item):
        return R.error(msg='内容不存在')
    like = LifeShareLike.query.filter_by(user_id=current_user.id, life_id=item_id).first()
    if like:
        db.session.delete(like)
        item.like_count = max(0, (item.like_count or 0) - 1)
        db.session.commit()
        return R.success({'liked': False, 'count': item.like_count})
    db.session.add(LifeShareLike(user_id=current_user.id, life_id=item_id))
    item.like_count = (item.like_count or 0) + 1
    notify_if(
        item.create_by,
        '生活分享被点赞',
        f'{current_user.username} 赞了你的分享',
        url_for('main.life_detail', item_id=item_id),
        actor_id=current_user.id,
    )
    db.session.commit()
    return R.success({'liked': True, 'count': item.like_count})


@main_bp.route('/life/<int:item_id>/like/status/')
def life_like_status(item_id):
    item = LifeShare.query.filter(LifeShare.id == item_id, LifeShare.deleted == 0).first()
    return jsonify(
        code=0,
        liked=_user_liked(item_id),
        count=item.like_count if item else 0,
    )


@main_bp.route('/life/<int:item_id>/comment/', methods=['POST'])
@login_required
def life_comment(item_id):
    if not _enabled():
        return R.error(msg='功能未开启')
    if not check_rate_limit('life_comment', max_calls=60, window=86400):
        return R.error(msg='今日评论次数已达上限')

    item = LifeShare.query.filter(LifeShare.id == item_id, LifeShare.deleted == 0).first()
    if not item or not _can_view(item):
        return R.error(msg='内容不存在')

    data = request.get_json(silent=True) or {}
    content = (data.get('content') or '').strip()
    if not content:
        return R.error(msg='评论不能为空')
    if len(content) > MAX_COMMENT:
        return R.error(msg=f'评论不超过 {MAX_COMMENT} 字')

    comment = LifeShareComment(
        life_id=item_id,
        user_id=current_user.id,
        content=content,
    )
    db.session.add(comment)
    db.session.flush()
    from app.util.enhance_services import sync_hashtags_from_text
    sync_hashtags_from_text(content, 'life_comment', comment.id)
    item.comment_count = (item.comment_count or 0) + 1
    notify_if(
        item.create_by,
        '生活分享新评论',
        f'{current_user.username}：{content[:40]}',
        url_for('main.life_detail', item_id=item_id),
        actor_id=current_user.id,
    )
    db.session.commit()
    user = current_user
    return R.success({
        'id': comment.id,
        'username': user.username,
        'content': content,
        'ctime': comment.ctime.strftime('%Y-%m-%d %H:%M') if comment.ctime else '',
        'count': item.comment_count,
    })

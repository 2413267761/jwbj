"""短视频：刷视频 + 上传"""
from flask import abort, current_app, render_template, request, redirect, url_for, jsonify
from flask_login import current_user, login_required
from sqlalchemy import or_, and_

from app.ext import db
from app.model.extras import ShortVideo, ShortVideoLike, ShortVideoComment, ShortVideoDanmaku
from app.util import build_template_path, upload
from app.util.ajax_result import R
from app.util.config_util import config_bool
from app.util.deepseek import check_rate_limit
from app.util.notify import notify_if
from .. import main as main_bp

MAX_TITLE = 80
MAX_CONTENT = 300
MAX_COMMENT = 500
MAX_DANMAKU = 80
DANMAKU_COLORS = ('#ffffff', '#fb7299', '#f9f871', '#7dd3fc', '#86efac', '#f472b6')
FEED_PAGE_SIZE = 24


def _feed_stats():
    q = _public_query()
    total_count = q.count()
    from sqlalchemy import func
    total_views = db.session.query(func.coalesce(func.sum(ShortVideo.vc), 0)).filter(
        ShortVideo.deleted == 0,
        ShortVideo.state == 1,
        ShortVideo.video_url != '',
    ).scalar() or 0
    return total_count, int(total_views)


def _enabled() -> bool:
    return config_bool('H3BLOG_SHORT_VIDEO', True)


def _author_name():
    return (getattr(current_user, 'nickname', '') or current_user.username or '').strip()


def _public_query():
    return ShortVideo.query.filter(
        ShortVideo.deleted == 0,
        ShortVideo.state == 1,
        ShortVideo.video_url != '',
    )


def _can_view(item: ShortVideo) -> bool:
    if not item or item.deleted:
        return False
    if item.state == 1:
        return True
    return (
        current_user.is_authenticated
        and item.create_by == current_user.id
    )


def _user_liked(video_id: int) -> bool:
    if not current_user.is_authenticated:
        return False
    return ShortVideoLike.query.filter_by(
        user_id=current_user.id, video_id=video_id,
    ).first() is not None


def _serialize_video(item: ShortVideo, liked=None):
    if liked is None:
        liked = _user_liked(item.id)
    return {
        'id': item.id,
        'title': item.title or '',
        'content': item.content or '',
        'video_url': item.video_url,
        'cover_url': item.cover_url or '',
        'author': item.author or '',
        'vc': item.vc or 0,
        'like_count': item.like_count or 0,
        'comment_count': ShortVideoComment.query.filter_by(video_id=item.id).count(),
        'liked': liked,
        'ctime': item.ctime.strftime('%Y-%m-%d %H:%M') if item.ctime else '',
    }


def _serialize_comment(comment: ShortVideoComment):
    user = comment.user
    name = ''
    if user:
        name = (getattr(user, 'nickname', '') or user.username or '').strip()
    return {
        'id': comment.id,
        'username': name or '用户',
        'content': comment.content or '',
        'ctime': comment.ctime.strftime('%m-%d %H:%M') if comment.ctime else '',
    }


def _serialize_danmaku(d: ShortVideoDanmaku):
    user = d.user
    name = ''
    if user:
        name = (getattr(user, 'nickname', '') or user.username or '').strip()
    return {
        'id': d.id,
        'content': d.content or '',
        'time_sec': float(d.time_sec or 0),
        'color': d.color or '#ffffff',
        'username': name or '用户',
    }


def _neighbor_ids(video_id: int):
    """按推荐流顺序返回上一条(更新)、下一条(更旧)视频 id"""
    item = ShortVideo.query.filter(
        ShortVideo.id == video_id, ShortVideo.deleted == 0,
    ).first()
    if not item or not _can_view(item):
        return None, None
    prev_row = _public_query().filter(
        or_(
            ShortVideo.ctime > item.ctime,
            and_(ShortVideo.ctime == item.ctime, ShortVideo.id > item.id),
        ),
    ).order_by(ShortVideo.ctime.asc(), ShortVideo.id.asc()).first()
    next_row = _public_query().filter(
        or_(
            ShortVideo.ctime < item.ctime,
            and_(ShortVideo.ctime == item.ctime, ShortVideo.id < item.id),
        ),
    ).order_by(ShortVideo.ctime.desc(), ShortVideo.id.desc()).first()
    return (prev_row.id if prev_row else None, next_row.id if next_row else None)


@main_bp.route('/shorts/')
def shorts_feed():
    if not _enabled():
        return render_template(build_template_path('shorts_feed.html'), shorts_enabled=False)
    start_id = request.args.get('start', type=int)
    q = _public_query().order_by(ShortVideo.ctime.desc(), ShortVideo.id.desc())
    items = q.limit(FEED_PAGE_SIZE).all()
    if start_id:
        anchor = ShortVideo.query.filter(
            ShortVideo.id == start_id, ShortVideo.deleted == 0,
        ).first()
        if anchor:
            items = _public_query().filter(
                or_(
                    ShortVideo.ctime < anchor.ctime,
                    and_(ShortVideo.ctime == anchor.ctime, ShortVideo.id < anchor.id),
                ),
            ).order_by(ShortVideo.ctime.desc(), ShortVideo.id.desc()).limit(FEED_PAGE_SIZE).all()
            items = [anchor] + [i for i in items if i.id != anchor.id]
    total_count, total_views = _feed_stats()
    return render_template(
        build_template_path('shorts_feed.html'),
        shorts_enabled=True,
        items=items,
        feed_url=url_for('main.shorts_feed_api'),
        total_count=total_count,
        total_views=total_views,
    )


@main_bp.route('/shorts/feed/')
def shorts_feed_api():
    if not _enabled():
        return jsonify(code=1, msg='功能未开启', items=[])
    cursor = request.args.get('cursor', type=int)
    size = request.args.get('size', FEED_PAGE_SIZE, type=int)
    size = min(max(size, 1), 20)
    q = _public_query()
    if cursor:
        anchor = ShortVideo.query.get(cursor)
        if anchor:
            q = q.filter(
                or_(
                    ShortVideo.ctime < anchor.ctime,
                    and_(ShortVideo.ctime == anchor.ctime, ShortVideo.id < anchor.id),
                ),
            )
    rows = q.order_by(ShortVideo.ctime.desc(), ShortVideo.id.desc()).limit(size).all()
    items = [_serialize_video(r) for r in rows]
    next_cursor = rows[-1].id if rows else None
    return jsonify(code=0, items=items, next_cursor=next_cursor)


@main_bp.route('/shorts/upload/')
@login_required
def shorts_upload_page():
    if not _enabled():
        return redirect(url_for('main.index'))
    return render_template(build_template_path('shorts_upload.html'), shorts_enabled=True)


@main_bp.route('/shorts/mine/')
@login_required
def shorts_mine():
    if not _enabled():
        return redirect(url_for('main.index'))
    page = request.args.get('page', 1, type=int)
    q = ShortVideo.query.filter(
        ShortVideo.deleted == 0,
        ShortVideo.create_by == current_user.id,
    )
    pagination = q.order_by(ShortVideo.ctime.desc(), ShortVideo.id.desc()).paginate(
        page=page,
        per_page=current_app.config.get('H3BLOG_POST_PER_PAGE', 10),
        error_out=False,
    )
    return render_template(
        build_template_path('shorts_mine.html'),
        pagination=pagination,
        items=pagination.items,
    )


@main_bp.route('/shorts/upload-file/', methods=['POST'])
@login_required
def shorts_upload_file():
    if not _enabled():
        return R.error(msg='轻松时刻功能未开启')
    try:
        url = upload('file', 'shorts')
        return R.success({'url': url})
    except Exception:
        return R.error(msg='上传失败，请检查文件格式与大小')


@main_bp.route('/shorts/create/', methods=['POST'])
@login_required
def shorts_create():
    if not _enabled():
        return R.error(msg='轻松时刻功能未开启')
    if not check_rate_limit('short_video', max_calls=20, window=86400):
        return R.error(msg='今日上传次数已达上限，请明天再试')

    data = request.get_json(silent=True) or {}
    title = (data.get('title') or '').strip()[:MAX_TITLE]
    content = (data.get('content') or '').strip()[:MAX_CONTENT]
    video_url = (data.get('video_url') or '').strip()[:500]
    cover_url = (data.get('cover_url') or '').strip()[:500]

    if not video_url:
        return R.error(msg='请先上传视频')

    item = ShortVideo(
        title=title,
        content=content,
        video_url=video_url,
        cover_url=cover_url,
        author=_author_name(),
        state=1,
        vc=0,
        like_count=0,
        create_by=current_user.id,
    )
    db.session.add(item)
    db.session.commit()
    return R.success({
        'id': item.id,
        'url': url_for('main.shorts_feed', start=item.id),
    })


@main_bp.route('/shorts/<int:video_id>/play/', methods=['POST'])
def shorts_play(video_id):
    if not _enabled():
        return R.error(msg='功能未开启')
    item = ShortVideo.query.filter(ShortVideo.id == video_id, ShortVideo.deleted == 0).first()
    if not item or not _can_view(item):
        return R.error(msg='视频不存在')
    item.vc = (item.vc or 0) + 1
    db.session.commit()
    return R.success({'vc': item.vc})


@main_bp.route('/shorts/<int:video_id>/like/', methods=['POST'])
@login_required
def shorts_like(video_id):
    if not _enabled():
        return R.error(msg='功能未开启')
    item = ShortVideo.query.filter(ShortVideo.id == video_id, ShortVideo.deleted == 0).first()
    if not item or not _can_view(item):
        return R.error(msg='视频不存在')
    like = ShortVideoLike.query.filter_by(user_id=current_user.id, video_id=video_id).first()
    if like:
        db.session.delete(like)
        item.like_count = max(0, (item.like_count or 0) - 1)
        db.session.commit()
        return R.success({'liked': False, 'count': item.like_count})
    db.session.add(ShortVideoLike(user_id=current_user.id, video_id=video_id))
    item.like_count = (item.like_count or 0) + 1
    notify_if(
        item.create_by,
        '视频被点赞',
        f'{current_user.username} 赞了你的视频《{item.title or "短视频"}》',
        url_for('main.shorts_feed', start=video_id),
        actor_id=current_user.id,
    )
    db.session.commit()
    return R.success({'liked': True, 'count': item.like_count})


@main_bp.route('/shorts/<int:video_id>/comments/')
def shorts_comments(video_id):
    if not _enabled():
        return jsonify(code=1, msg='功能未开启', items=[])
    item = ShortVideo.query.filter(ShortVideo.id == video_id, ShortVideo.deleted == 0).first()
    if not item or not _can_view(item):
        return jsonify(code=1, msg='视频不存在', items=[])
    rows = ShortVideoComment.query.filter_by(video_id=video_id).order_by(
        ShortVideoComment.id.asc(),
    ).limit(200).all()
    items = [_serialize_comment(c) for c in rows]
    return jsonify(code=0, items=items, count=len(items))


@main_bp.route('/shorts/<int:video_id>/comment/', methods=['POST'])
@login_required
def shorts_comment(video_id):
    if not _enabled():
        return R.error(msg='功能未开启')
    if not check_rate_limit('short_video_comment', max_calls=80, window=86400):
        return R.error(msg='今日评论次数已达上限')

    item = ShortVideo.query.filter(ShortVideo.id == video_id, ShortVideo.deleted == 0).first()
    if not item or not _can_view(item):
        return R.error(msg='视频不存在')

    data = request.get_json(silent=True) or {}
    content = (data.get('content') or '').strip()
    if not content:
        return R.error(msg='评论不能为空')
    if len(content) > MAX_COMMENT:
        return R.error(msg=f'评论不超过 {MAX_COMMENT} 字')

    comment = ShortVideoComment(
        video_id=video_id,
        user_id=current_user.id,
        content=content,
    )
    db.session.add(comment)
    notify_if(
        item.create_by,
        '视频新评论',
        f'{current_user.username}：{content[:40]}',
        url_for('main.shorts_feed', start=video_id),
        actor_id=current_user.id,
    )
    db.session.commit()
    payload = _serialize_comment(comment)
    payload['count'] = ShortVideoComment.query.filter_by(video_id=video_id).count()
    return R.success(payload)


@main_bp.route('/shorts/<int:video_id>/danmaku/')
def shorts_danmaku_list(video_id):
    if not _enabled():
        return jsonify(code=1, msg='功能未开启', items=[])
    item = ShortVideo.query.filter(ShortVideo.id == video_id, ShortVideo.deleted == 0).first()
    if not item or not _can_view(item):
        return jsonify(code=1, msg='视频不存在', items=[])
    rows = ShortVideoDanmaku.query.filter_by(video_id=video_id).order_by(
        ShortVideoDanmaku.time_sec.asc(), ShortVideoDanmaku.id.asc(),
    ).limit(500).all()
    return jsonify(code=0, items=[_serialize_danmaku(d) for d in rows])


@main_bp.route('/shorts/<int:video_id>/danmaku/', methods=['POST'])
@login_required
def shorts_danmaku_send(video_id):
    if not _enabled():
        return R.error(msg='功能未开启')
    if not check_rate_limit('short_video_danmaku', max_calls=120, window=86400):
        return R.error(msg='今日弹幕次数已达上限')

    item = ShortVideo.query.filter(ShortVideo.id == video_id, ShortVideo.deleted == 0).first()
    if not item or not _can_view(item):
        return R.error(msg='视频不存在')

    data = request.get_json(silent=True) or {}
    content = (data.get('content') or '').strip()
    if not content:
        return R.error(msg='弹幕不能为空')
    if len(content) > MAX_DANMAKU:
        return R.error(msg=f'弹幕不超过 {MAX_DANMAKU} 字')

    try:
        time_sec = float(data.get('time_sec', 0))
    except (TypeError, ValueError):
        time_sec = 0
    time_sec = max(0, min(time_sec, 36000))

    color = (data.get('color') or '').strip()
    if color not in DANMAKU_COLORS:
        import random
        color = random.choice(DANMAKU_COLORS)

    danmaku = ShortVideoDanmaku(
        video_id=video_id,
        user_id=current_user.id,
        content=content,
        time_sec=time_sec,
        color=color,
    )
    db.session.add(danmaku)
    notify_if(
        item.create_by,
        '视频新弹幕',
        f'{current_user.username}：{content[:30]}',
        url_for('main.shorts_feed', start=video_id),
        actor_id=current_user.id,
    )
    db.session.commit()
    return R.success(_serialize_danmaku(danmaku))


@main_bp.route('/shorts/<int:video_id>/nav/')
def shorts_nav(video_id):
    if not _enabled():
        return jsonify(code=1, msg='功能未开启')
    prev_id, next_id = _neighbor_ids(video_id)
    return jsonify(code=0, prev_id=prev_id, next_id=next_id)

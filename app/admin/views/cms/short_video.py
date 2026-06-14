"""短视频后台管理"""
import re

from flask import Blueprint, render_template, request, jsonify
from flask_login.utils import login_required
from sqlalchemy import or_

from app.util.permission import admin_perm
from app.util import R
from app.ext import db
from app.admin.views.cms import cms_bp
from app.model.extras import ShortVideo
from app.util.user_resolve import member_username_map

bp = Blueprint('short_video', __name__)
cms_bp.register_blueprint(bp, url_prefix='/short_video')
tpl_prefix = 'admin/cms/short_video/'
model_name = '轻松时刻'


@bp.route('/', methods=['GET'])
@login_required
@admin_perm(model_name, '查看列表', permission='cms:short:view')
def index():
    return render_template(tpl_prefix + 'list.html')


@bp.route('/list', methods=['GET', 'POST'])
@login_required
@admin_perm(model_name, '获取列表', permission='cms:short:view')
def list_data():
    page = request.values.get('pageNumber', type=int) or request.values.get('pageNum', 1, type=int)
    size = request.values.get('pageSize', 10, type=int)
    title = request.values.get('title', '').strip()
    state = request.values.get('state', 'all').strip()

    q = ShortVideo.query.filter(ShortVideo.deleted == 0)
    if title:
        q = q.filter(or_(
            ShortVideo.title.like(f'%{title}%'),
            ShortVideo.content.like(f'%{title}%'),
        ))
    if state and state != 'all':
        q = q.filter(ShortVideo.state == int(state))

    total = q.count()
    rows = q.order_by(ShortVideo.ctime.desc(), ShortVideo.id.desc()).offset((page - 1) * size).limit(size).all()

    uids = {r.create_by for r in rows if r.create_by}
    user_map = member_username_map(uids)

    data = []
    for r in rows:
        label = (r.title or r.content or '（无标题）').strip()
        plain = re.sub(r'\s+', ' ', label)
        data.append({
            'id': r.id,
            'title': plain[:80] + ('…' if len(plain) > 80 else ''),
            'author': r.author or user_map.get(r.create_by, ''),
            'username': user_map.get(r.create_by, ''),
            'video_url': r.video_url,
            'state': r.state,
            'like_count': r.like_count or 0,
            'vc': r.vc or 0,
            'ctime': r.ctime.strftime('%Y-%m-%d %H:%M') if r.ctime else '',
        })
    return jsonify({'code': 0, 'msg': '', 'total': total, 'rows': data})


@bp.route('/preview/<int:id>/', methods=['GET'])
@login_required
@admin_perm(model_name, '预览', permission='cms:short:view')
def preview(id):
    item = ShortVideo.query.filter(ShortVideo.id == id, ShortVideo.deleted == 0).first()
    if not item:
        return R.error(msg='视频不存在')
    return R.success({
        'title': item.title,
        'content': item.content,
        'video_url': item.video_url,
        'cover_url': item.cover_url,
        'author': item.author,
    })


@bp.route('/approve', methods=['POST'])
@login_required
@admin_perm(model_name, '通过', permission='cms:short:edit')
def approve():
    ids = request.values.get('ids', '') or (request.json or {}).get('ids', '')
    if not ids:
        return R.error(msg='请选择记录')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    from flask import url_for
    from app.main.view.features import notify_user
    items = ShortVideo.query.filter(ShortVideo.id.in_(id_list), ShortVideo.deleted == 0).all()
    for item in items:
        item.state = 1
        if item.create_by:
            notify_user(
                item.create_by, '轻松时刻已通过', item.title or '短视频',
                url_for('main.shorts_feed'),
            )
    db.session.commit()
    return R.success(msg=f'已通过 {len(id_list)} 条')


@bp.route('/reject', methods=['POST'])
@login_required
@admin_perm(model_name, '拒绝', permission='cms:short:edit')
def reject():
    ids = request.values.get('ids', '') or (request.json or {}).get('ids', '')
    if not ids:
        return R.error(msg='请选择记录')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    from flask import url_for
    from app.main.view.features import notify_user
    items = ShortVideo.query.filter(ShortVideo.id.in_(id_list), ShortVideo.deleted == 0).all()
    for item in items:
        item.state = 0
        if item.create_by:
            notify_user(item.create_by, '轻松时刻未通过', item.title or '短视频', url_for('main.shorts_feed'))
    db.session.commit()
    return R.success(msg=f'已拒绝 {len(id_list)} 条')


@bp.route('/remove', methods=['GET', 'POST'])
@login_required
@admin_perm(model_name, '删除', permission='cms:short:remove')
def remove():
    ids = request.values.get('ids', type=str)
    if not ids:
        return R.error(msg='请选择记录')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    ShortVideo.query.filter(ShortVideo.id.in_(id_list)).update(
        {'deleted': 1}, synchronize_session=False,
    )
    db.session.commit()
    return R.success(msg=f'已删除 {len(id_list)} 条')

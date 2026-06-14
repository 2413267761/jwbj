"""生活分享后台管理"""
import json
import re

from flask import Blueprint, render_template, request, jsonify
from flask_login.utils import login_required

from app.util.permission import admin_perm
from app.util import R
from app.ext import db
from app.admin.views.cms import cms_bp
from app.model.extras import LifeShare
from app.util.user_resolve import member_username_map

bp = Blueprint('life_share', __name__)
cms_bp.register_blueprint(bp, url_prefix='/life_share')
tpl_prefix = 'admin/cms/life_share/'
model_name = '生活分享'


@bp.route('/', methods=['GET'])
@login_required
@admin_perm(model_name, '查看列表', permission='cms:life:view')
def index():
    return render_template(tpl_prefix + 'list.html')


@bp.route('/list', methods=['GET', 'POST'])
@login_required
@admin_perm(model_name, '获取列表', permission='cms:life:view')
def list_data():
    page = request.values.get('pageNumber', type=int) or request.values.get('pageNum', 1, type=int)
    size = request.values.get('pageSize', 10, type=int)
    content = request.values.get('content', '').strip()
    state = request.values.get('state', 'all').strip()

    q = LifeShare.query.filter(LifeShare.deleted == 0)
    if content:
        q = q.filter(LifeShare.content.like(f'%{content}%'))
    if state and state != 'all':
        q = q.filter(LifeShare.state == int(state))

    total = q.count()
    rows = q.order_by(LifeShare.ctime.desc(), LifeShare.id.desc()).offset((page - 1) * size).limit(size).all()

    uids = {r.create_by for r in rows if r.create_by}
    user_map = member_username_map(uids)

    data = []
    for r in rows:
        plain = re.sub(r'\s+', ' ', (r.content or '')).strip()
        imgs = r.image_list()
        data.append({
            'id': r.id,
            'content': plain[:100] + ('…' if len(plain) > 100 else ''),
            'image_count': len(imgs),
            'has_video': 1 if r.video_url else 0,
            'author': r.author or user_map.get(r.create_by, ''),
            'username': user_map.get(r.create_by, ''),
            'visibility': r.visibility,
            'visibility_label': '仅自己' if r.visibility == 0 else '公开',
            'state': r.state,
            'like_count': r.like_count or 0,
            'comment_count': r.comment_count or 0,
            'vc': r.vc or 0,
            'ctime': r.ctime.strftime('%Y-%m-%d %H:%M') if r.ctime else '',
        })
    return jsonify({'code': 0, 'msg': '', 'total': total, 'rows': data})


@bp.route('/preview/<int:id>/', methods=['GET'])
@login_required
@admin_perm(model_name, '预览', permission='cms:life:view')
def preview(id):
    item = LifeShare.query.filter(LifeShare.id == id, LifeShare.deleted == 0).first()
    if not item:
        return R.error(msg='内容不存在')
    return R.success({
        'content': item.content,
        'images': item.image_list(),
        'video_url': item.video_url,
        'author': item.author,
    })


@bp.route('/toggle_state', methods=['POST'])
@login_required
@admin_perm(model_name, '切换状态', permission='cms:life:edit')
def toggle_state():
    ids = request.values.get('ids', '') or (request.json or {}).get('ids', '')
    state = request.values.get('state', type=int)
    if not ids or state not in (0, 1):
        return R.error(msg='参数错误')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    LifeShare.query.filter(LifeShare.id.in_(id_list), LifeShare.deleted == 0).update(
        {'state': state}, synchronize_session=False,
    )
    db.session.commit()
    label = '通过' if state == 1 else '拒绝'
    return R.success(msg=f'已{label} {len(id_list)} 条')


@bp.route('/approve', methods=['POST'])
@login_required
@admin_perm(model_name, '通过', permission='cms:life:edit')
def approve():
    ids = request.values.get('ids', '') or (request.json or {}).get('ids', '')
    if not ids:
        return R.error(msg='请选择记录')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    from flask import url_for
    from app.main.view.features import notify_user
    items = LifeShare.query.filter(LifeShare.id.in_(id_list), LifeShare.deleted == 0).all()
    for item in items:
        item.state = 1
        if item.create_by:
            notify_user(
                item.create_by, '生活分享已通过', (item.content or '')[:40],
                url_for('main.life_detail', item_id=item.id),
            )
    db.session.commit()
    return R.success(msg=f'已通过 {len(id_list)} 条')


@bp.route('/reject', methods=['POST'])
@login_required
@admin_perm(model_name, '拒绝', permission='cms:life:edit')
def reject():
    ids = request.values.get('ids', '') or (request.json or {}).get('ids', '')
    if not ids:
        return R.error(msg='请选择记录')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    from flask import url_for
    from app.main.view.features import notify_user
    items = LifeShare.query.filter(LifeShare.id.in_(id_list), LifeShare.deleted == 0).all()
    for item in items:
        item.state = 0
        if item.create_by:
            notify_user(item.create_by, '生活分享未通过', (item.content or '')[:40], url_for('main.life_mine'))
    db.session.commit()
    return R.success(msg=f'已拒绝 {len(id_list)} 条')


@bp.route('/remove', methods=['GET', 'POST'])
@login_required
@admin_perm(model_name, '删除', permission='cms:life:remove')
def remove():
    ids = request.values.get('ids', type=str)
    if not ids:
        return R.error(msg='请选择记录')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    LifeShare.query.filter(LifeShare.id.in_(id_list)).update(
        {'deleted': 1}, synchronize_session=False,
    )
    db.session.commit()
    return R.success(msg=f'已删除 {len(id_list)} 条')

"""投稿审核"""
from datetime import datetime

from flask import render_template, request, jsonify, Blueprint, url_for
from flask_login.utils import login_required

from app.util.permission import admin_perm
from app.util import R
from app.ext import db

from app.admin.views.cms import cms_bp
from app.model import Article, Category
from app.util.user_resolve import member_username_map

bp = Blueprint('submission', __name__)
cms_bp.register_blueprint(bp, url_prefix='/submission')
tpl_prefix = 'admin/cms/submission/'
model_name = '投稿审核'

_REVIEW_LABEL = {-1: '—', 0: '待审', 1: '通过', 2: '拒绝'}


def _base_query():
    return Article.query.filter(Article.deleted == 0, Article.is_submission == 1)


@bp.route('/', methods=['GET'])
@login_required
@admin_perm(model_name, '查看列表', permission='cms:submission:view')
def index():
    return render_template(tpl_prefix + 'list.html')


@bp.route('/list', methods=['GET', 'POST'])
@login_required
@admin_perm(model_name, '获取列表', permission='cms:submission:view')
def list_data():
    page = request.values.get('pageNumber', type=int) or request.values.get('pageNum', 1, type=int)
    size = request.values.get('pageSize', 10, type=int)
    review_status = request.values.get('review_status', 'all').strip()

    q = _base_query()
    title = request.values.get('title', '').strip()
    if title:
        q = q.filter(Article.title.like(f'%{title}%'))
    if review_status and review_status != 'all':
        q = q.filter(Article.review_status == int(review_status))

    total = q.count()
    rows = q.order_by(Article.ctime.desc(), Article.id.desc()).offset((page - 1) * size).limit(size).all()

    uids = {a.create_by for a in rows if a.create_by}
    user_map = member_username_map(uids)

    cat_map = {}
    cids = {a.category_id for a in rows if a.category_id}
    if cids:
        for c in Category.query.filter(Category.id.in_(cids)).all():
            cat_map[c.id] = c.title

    data = []
    for a in rows:
        data.append({
            'id': a.id,
            'title': a.title,
            'summary': (a.summary or '')[:80],
            'author': a.author or user_map.get(a.create_by, ''),
            'username': user_map.get(a.create_by, ''),
            'category': cat_map.get(a.category_id, ''),
            'review_status': a.review_status,
            'review_label': _REVIEW_LABEL.get(a.review_status, ''),
            'reject_reason': a.reject_reason or '',
            'ctime': a.ctime.strftime('%Y-%m-%d %H:%M') if a.ctime else '',
        })

    return jsonify({'code': 0, 'msg': '', 'total': total, 'rows': data})


@bp.route('/approve', methods=['POST'])
@login_required
@admin_perm(model_name, '通过', permission='cms:submission:approve')
def approve():
    ids = request.values.get('ids', '') or (request.json or {}).get('ids', '')
    if not ids:
        return R.error(msg='请选择投稿')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    articles = _base_query().filter(Article.id.in_(id_list)).all()
    from app.main.view.features import notify_user
    for a in articles:
        a.review_status = 1
        a.state = 1
        a.reject_reason = ''
        if not a.publish_time:
            a.publish_time = datetime.now()
        if not a.name:
            a.name = str(a.id)
        if a.create_by:
            notify_user(
                a.create_by, '投稿已通过',
                f'《{a.title}》已发布',
                url_for('main.article', name=a.name),
            )
    db.session.commit()
    return R.success(msg=f'已通过 {len(articles)} 篇')


@bp.route('/reject', methods=['POST'])
@login_required
@admin_perm(model_name, '拒绝', permission='cms:submission:reject')
def reject():
    ids = request.values.get('ids', '') or (request.json or {}).get('ids', '')
    reason = (request.values.get('reason') or (request.json or {}).get('reason') or '').strip()[:300]
    if not ids:
        return R.error(msg='请选择投稿')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    articles = _base_query().filter(Article.id.in_(id_list)).all()
    from app.main.view.features import notify_user
    for a in articles:
        a.review_status = 2
        a.state = 0
        a.reject_reason = reason
        if a.create_by:
            notify_user(
                a.create_by, '投稿未通过',
                reason or '请修改后重新提交',
                url_for('main.submit_mine'),
            )
    db.session.commit()
    return R.success(msg=f'已拒绝 {len(articles)} 篇')


@bp.route('/remove', methods=['GET', 'POST'])
@login_required
@admin_perm(model_name, '删除', permission='cms:submission:reject')
def remove():
    ids = request.values.get('ids', type=str)
    if not ids:
        return R.error(msg='请选择投稿')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    _base_query().filter(Article.id.in_(id_list)).update({'deleted': 1}, synchronize_session=False)
    db.session.commit()
    return R.success(msg=f'已删除 {len(id_list)} 篇投稿')


@bp.route('/preview/<int:id>/', methods=['GET'])
@login_required
@admin_perm(model_name, '预览', permission='cms:submission:view')
def preview(id):
    a = _base_query().filter(Article.id == id).first()
    if not a:
        return R.error(msg='投稿不存在')
    return R.success({
        'title': a.title,
        'summary': a.summary,
        'author': a.author,
        'content_html': a.content_html,
        'content': a.content,
    })

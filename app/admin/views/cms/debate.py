"""真理区后台管理"""
from flask import Blueprint, render_template, request, jsonify
from flask_login.utils import login_required

from app.util.permission import admin_perm
from app.util import R
from app.ext import db
from app.admin.views.cms import cms_bp
from app.model.extras import DebateTopic, DebateReply
from app.util.notify import notify_user, notify_if
from app.util.user_resolve import member_username_map

bp = Blueprint('debate', __name__)
cms_bp.register_blueprint(bp, url_prefix='/debate')
tpl_prefix = 'admin/cms/debate/'
model_name = '真理区管理'

_STATUS_LABEL = {0: '待审', 1: '通过', 2: '拒绝'}


@bp.route('/', methods=['GET'])
@login_required
@admin_perm(model_name, '查看论点', permission='cms:debate:view')
def topic_index():
    return render_template(tpl_prefix + 'topic_list.html')


def _page_size():
    page = request.values.get('pageNumber', type=int) or request.values.get('pageNum', 1, type=int)
    size = request.values.get('pageSize', 10, type=int)
    return page, size


@bp.route('/list', methods=['GET', 'POST'])
@login_required
@admin_perm(model_name, '论点列表', permission='cms:debate:view')
def topic_list():
    page, size = _page_size()
    title = request.values.get('title', '').strip()
    state = request.values.get('state', '').strip()

    q = DebateTopic.query.filter(DebateTopic.deleted == 0)
    if title:
        q = q.filter(DebateTopic.title.like(f'%{title}%'))
    if state and state != 'all':
        q = q.filter(DebateTopic.state == int(state))

    total = q.count()
    rows = q.order_by(DebateTopic.ctime.desc(), DebateTopic.id.desc()).offset((page - 1) * size).limit(size).all()

    uids = {t.create_by for t in rows if t.create_by}
    user_map = member_username_map(uids)

    data = []
    for t in rows:
        data.append({
            'id': t.id,
            'title': t.title,
            'author': t.author or user_map.get(t.create_by, ''),
            'username': user_map.get(t.create_by, ''),
            'state': t.state,
            'state_label': '通过' if t.state == 1 else '拒绝',
            'reply_count': t.reply_count or 0,
            'vc': t.vc or 0,
            'ctime': t.ctime.strftime('%Y-%m-%d %H:%M') if t.ctime else '',
        })
    return jsonify({'code': 0, 'msg': '', 'total': total, 'rows': data})


@bp.route('/toggle_state', methods=['POST'])
@login_required
@admin_perm(model_name, '切换状态', permission='cms:debate:edit')
def toggle_state():
    ids = request.values.get('ids', '') or (request.json or {}).get('ids', '')
    state = request.values.get('state', type=int)
    if not ids or state not in (0, 1):
        return R.error(msg='参数错误')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    DebateTopic.query.filter(
        DebateTopic.id.in_(id_list),
        DebateTopic.deleted == 0,
    ).update({'state': state}, synchronize_session=False)
    db.session.commit()
    label = '通过' if state == 1 else '拒绝'
    return R.success(msg=f'已{label} {len(id_list)} 条')


@bp.route('/approve', methods=['POST'])
@login_required
@admin_perm(model_name, '通过论点', permission='cms:debate:edit')
def approve_topic():
    ids = request.values.get('ids', '') or (request.json or {}).get('ids', '')
    if not ids:
        return R.error(msg='请选择论点')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    from flask import url_for
    topics = DebateTopic.query.filter(
        DebateTopic.id.in_(id_list),
        DebateTopic.deleted == 0,
    ).all()
    for t in topics:
        t.state = 1
        if t.create_by:
            notify_user(
                t.create_by, '论点已通过', t.title,
                url_for('main.debate_detail', topic_id=t.id),
            )
    db.session.commit()
    return R.success(msg=f'已通过 {len(id_list)} 条')


@bp.route('/reject', methods=['POST'])
@login_required
@admin_perm(model_name, '拒绝论点', permission='cms:debate:edit')
def reject_topic():
    ids = request.values.get('ids', '') or (request.json or {}).get('ids', '')
    if not ids:
        return R.error(msg='请选择论点')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    from flask import url_for
    topics = DebateTopic.query.filter(
        DebateTopic.id.in_(id_list),
        DebateTopic.deleted == 0,
    ).all()
    for t in topics:
        t.state = 0
        if t.create_by:
            notify_user(t.create_by, '论点未通过', t.title, url_for('main.debate_mine'))
    db.session.commit()
    return R.success(msg=f'已拒绝 {len(id_list)} 条')


@bp.route('/remove', methods=['GET', 'POST'])
@login_required
@admin_perm(model_name, '删除论点', permission='cms:debate:remove')
def remove_topic():
    ids = request.values.get('ids', type=str)
    if not ids:
        return R.error(msg='请选择论点')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    DebateTopic.query.filter(DebateTopic.id.in_(id_list)).update(
        {'deleted': 1}, synchronize_session=False,
    )
    db.session.commit()
    return R.success(msg=f'已删除 {len(id_list)} 条论点')


@bp.route('/replies/', methods=['GET'])
@login_required
@admin_perm(model_name, '查看回复', permission='cms:debate:reply')
def reply_index():
    return render_template(tpl_prefix + 'reply_list.html')


@bp.route('/replies/list', methods=['GET', 'POST'])
@login_required
@admin_perm(model_name, '回复列表', permission='cms:debate:reply')
def reply_list():
    page, size = _page_size()
    status = request.values.get('status', 'all').strip()
    topic_id = request.values.get('topic_id', '').strip()

    q = DebateReply.query
    if status and status != 'all':
        q = q.filter(DebateReply.status == int(status))
    if topic_id:
        q = q.filter(DebateReply.topic_id == int(topic_id))

    total = q.count()
    rows = q.order_by(DebateReply.timestamp.desc(), DebateReply.id.desc()).offset((page - 1) * size).limit(size).all()

    topic_map = {}
    tids = {r.topic_id for r in rows}
    if tids:
        for t in DebateTopic.query.filter(DebateTopic.id.in_(tids)).all():
            topic_map[t.id] = t.title

    uids = {r.user_id for r in rows if r.user_id}
    user_map = member_username_map(uids)

    import re
    data = []
    for r in rows:
        plain = re.sub(r'<[^>]+>', '', r.content or '')
        data.append({
            'id': r.id,
            'topic_id': r.topic_id,
            'topic_title': topic_map.get(r.topic_id, ''),
            'username': user_map.get(r.user_id, ''),
            'content': plain[:120] + ('…' if len(plain) > 120 else ''),
            'status': r.status,
            'status_label': _STATUS_LABEL.get(r.status, ''),
            'ctime': r.timestamp.strftime('%Y-%m-%d %H:%M') if r.timestamp else '',
        })
    return jsonify({'code': 0, 'msg': '', 'total': total, 'rows': data})


def _recount_topic_replies(topic_id):
    topic = DebateTopic.query.get(topic_id)
    if not topic:
        return
    topic.reply_count = DebateReply.query.filter(
        DebateReply.topic_id == topic_id,
        DebateReply.status == 1,
        DebateReply.reply_id.is_(None),
    ).count()
    db.session.commit()


@bp.route('/replies/approve', methods=['POST'])
@login_required
@admin_perm(model_name, '通过回复', permission='cms:debate:reply')
def approve_reply():
    ids = request.values.get('ids', '') or (request.json or {}).get('ids', '')
    if not ids:
        return R.error(msg='请选择回复')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    replies = DebateReply.query.filter(DebateReply.id.in_(id_list)).all()
    topic_ids = set()
    from flask import url_for
    for r in replies:
        if r.status != 1:
            r.status = 1
            topic_ids.add(r.topic_id)
            topic = DebateTopic.query.get(r.topic_id)
            if topic:
                link = url_for('main.debate_detail', topic_id=topic.id) + f'#debate-reply-{r.id}'
                notify_if(r.user_id, '辩论回复已通过', f'你在《{topic.title}》下的回复已通过审核', link)
                if not r.reply_id and topic.create_by:
                    notify_if(
                        topic.create_by,
                        '新辩论',
                        f'有人参与了你的论点《{topic.title}》',
                        link,
                        actor_id=r.user_id,
                    )
    db.session.commit()
    for tid in topic_ids:
        _recount_topic_replies(tid)
    return R.success(msg=f'已通过 {len(replies)} 条回复')


@bp.route('/replies/reject', methods=['POST'])
@login_required
@admin_perm(model_name, '拒绝回复', permission='cms:debate:reply')
def reject_reply():
    ids = request.values.get('ids', '') or (request.json or {}).get('ids', '')
    if not ids:
        return R.error(msg='请选择回复')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    replies = DebateReply.query.filter(DebateReply.id.in_(id_list)).all()
    topic_ids = {r.topic_id for r in replies}
    for r in replies:
        topic = DebateTopic.query.get(r.topic_id)
        title = topic.title if topic else '论点'
        notify_if(r.user_id, '辩论回复未通过', f'你在《{title}》下的回复未通过审核')
    DebateReply.query.filter(DebateReply.id.in_(id_list)).update(
        {'status': 2}, synchronize_session=False,
    )
    db.session.commit()
    for tid in topic_ids:
        _recount_topic_replies(tid)
    return R.success(msg=f'已拒绝 {len(id_list)} 条回复')


@bp.route('/replies/remove', methods=['GET', 'POST'])
@login_required
@admin_perm(model_name, '删除回复', permission='cms:debate:reply')
def remove_reply():
    ids = request.values.get('ids', type=str)
    if not ids:
        return R.error(msg='请选择回复')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    replies = DebateReply.query.filter(DebateReply.id.in_(id_list)).all()
    topic_ids = {r.topic_id for r in replies}
    DebateReply.query.filter(DebateReply.id.in_(id_list)).delete(synchronize_session=False)
    db.session.commit()
    for tid in topic_ids:
        _recount_topic_replies(tid)
    return R.success(msg=f'已删除 {len(id_list)} 条回复')

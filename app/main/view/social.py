"""站内社交：好友、群聊、私信、在线状态"""
from datetime import datetime, timedelta

from flask import jsonify, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import and_, or_

from app.ext import db
from app.model import Member
from app.model.extras import (
    UserMessage, FriendLink, FriendRequest, ChatGroup, ChatGroupMember, GroupMessage,
)
from app.util.notify import notify_if
from .. import main as main_bp

ONLINE_MINUTES = 10


def _display_name(u):
    return (u.nickname or u.name or u.username or '用户').strip()[:20]


def _user_brief(u, online=False, *, username=''):
    avatar = u.avatar or url_for('main.static', filename='img/avatar.png')
    uname = username or (u.username or '')
    return {
        'id': u.id,
        'username': uname,
        'name': _display_name(u),
        'avatar': avatar,
        'online': online,
    }


def _online_threshold():
    return datetime.now() - timedelta(minutes=ONLINE_MINUTES)


def _is_online(u):
    if not u or not u.last_seen:
        return False
    return u.last_seen >= _online_threshold()


def _friend_pair(a, b):
    return (min(a, b), max(a, b))


def _friend_ids(user_id):
    uid = int(user_id)
    rows = FriendLink.query.filter(
        or_(FriendLink.user_lo_id == uid, FriendLink.user_hi_id == uid),
    ).all()
    ids = set()
    for r in rows:
        if r.user_lo_id == uid:
            ids.add(r.user_hi_id)
        elif r.user_hi_id == uid:
            ids.add(r.user_lo_id)
    ids.discard(uid)
    return ids


def _is_friend(a, b):
    lo, hi = _friend_pair(a, b)
    return FriendLink.query.filter_by(user_lo_id=lo, user_hi_id=hi).first() is not None


def _add_friend_link(a, b):
    lo, hi = _friend_pair(a, b)
    if FriendLink.query.filter_by(user_lo_id=lo, user_hi_id=hi).first():
        return
    db.session.add(FriendLink(user_lo_id=lo, user_hi_id=hi))


def _member_or_404(uid):
    return Member.query.filter(Member.id == uid, Member.deleted == 0, Member.status == 0).first()


def _group_member_or_404(group_id, user_id=None):
    uid = user_id or current_user.id
    return ChatGroupMember.query.filter_by(group_id=group_id, user_id=uid).first()


@main_bp.post('/api/social/ping/')
@login_required
def social_ping():
    current_user.last_seen = datetime.now()
    db.session.commit()
    return jsonify(code=1)


@main_bp.get('/api/social/members/')
def social_members():
    """站点会员列表（含在线状态，兼容旧版）"""
    threshold = _online_threshold()
    users = Member.query.filter(Member.deleted == 0, Member.status == 0).order_by(
        Member.last_seen.desc(),
    ).limit(40).all()
    me = current_user.id if current_user.is_authenticated else None
    items = []
    for u in users:
        if me and u.id == me:
            continue
        items.append(_user_brief(u, online=_is_online(u)))
    online_count = sum(1 for i in items if i['online'])
    return jsonify(code=1, online_count=online_count, items=items)


@main_bp.get('/api/social/friends/')
@login_required
def social_friends():
    """我的好友列表"""
    me_id = int(current_user.id)
    fids = _friend_ids(me_id)
    if not fids:
        return jsonify(code=1, online_count=0, items=[], me={
            'id': me_id,
            'username': current_user.username or '',
            'name': _display_name(current_user),
        })
    users = Member.query.filter(Member.id.in_(fids), Member.deleted == 0).all()
    items = [_user_brief(u, online=_is_online(u), username=u.username or '') for u in users]
    items = [i for i in items if int(i['id']) != me_id]
    items.sort(key=lambda x: (not x['online'], x['name']))
    online_count = sum(1 for i in items if i['online'])
    return jsonify(code=1, online_count=online_count, items=items, me={
        'id': me_id,
        'username': current_user.username or '',
        'name': _display_name(current_user),
    })


@main_bp.get('/api/social/search/')
@login_required
def social_search():
    """按账号搜索用户（用于加好友）"""
    q = (request.args.get('username') or request.args.get('q') or '').strip()
    if len(q) < 2:
        return jsonify(code=0, msg='请输入至少 2 个字符')
    rows = Member.query.filter(
        Member.deleted == 0,
        Member.status == 0,
        Member.id != current_user.id,
        or_(Member.username.like(f'%{q}%'), Member.nickname.like(f'%{q}%')),
    ).limit(10).all()
    items = []
    for u in rows:
        brief = _user_brief(u, online=_is_online(u), username=u.username or '')
        brief['is_friend'] = _is_friend(current_user.id, u.id)
        pending = FriendRequest.query.filter(
            FriendRequest.status == 0,
            or_(
                and_(FriendRequest.from_user_id == current_user.id, FriendRequest.to_user_id == u.id),
                and_(FriendRequest.from_user_id == u.id, FriendRequest.to_user_id == current_user.id),
            ),
        ).first()
        brief['request_pending'] = bool(pending)
        brief['request_outgoing'] = bool(
            pending and pending.from_user_id == current_user.id,
        )
        if pending and pending.to_user_id == current_user.id:
            brief['incoming_request_id'] = pending.id
        items.append(brief)
    return jsonify(code=1, items=items)


@main_bp.post('/api/social/friend/request/')
@login_required
def social_friend_request():
    data = request.get_json(silent=True) or {}
    to_id = data.get('to_user_id')
    username = (data.get('username') or '').strip()
    message = (data.get('message') or '').strip()[:120]

    peer = None
    if to_id:
        peer = _member_or_404(int(to_id))
    elif username:
        peer = Member.query.filter(
            Member.username == username,
            Member.deleted == 0,
            Member.status == 0,
        ).first()
    if not peer:
        return jsonify(code=0, msg='用户不存在')
    if peer.id == current_user.id:
        return jsonify(code=0, msg='不能添加自己为好友')
    if _is_friend(current_user.id, peer.id):
        return jsonify(code=0, msg='你们已经是好友了')

    existing = FriendRequest.query.filter(
        FriendRequest.status == 0,
        or_(
            and_(FriendRequest.from_user_id == current_user.id, FriendRequest.to_user_id == peer.id),
            and_(FriendRequest.from_user_id == peer.id, FriendRequest.to_user_id == current_user.id),
        ),
    ).first()
    if existing:
        if existing.from_user_id == peer.id:
            return jsonify(code=0, msg='对方已向你发送申请，请在「新朋友」中处理')
        return jsonify(code=0, msg='已发送过申请，请等待对方处理')

    req = FriendRequest(
        from_user_id=current_user.id,
        to_user_id=peer.id,
        message=message,
    )
    db.session.add(req)
    notify_if(
        peer.id,
        '好友申请',
        f'{current_user.username} 请求添加你为好友',
        actor_id=current_user.id,
    )
    db.session.commit()
    return jsonify(code=1, msg='好友申请已发送')


@main_bp.get('/api/social/friend/requests/')
@login_required
def social_friend_requests():
    """待处理的好友申请（收到的）"""
    rows = FriendRequest.query.filter(
        FriendRequest.to_user_id == current_user.id,
        FriendRequest.status == 0,
    ).order_by(FriendRequest.id.desc()).limit(30).all()
    items = []
    for r in rows:
        u = Member.query.get(r.from_user_id)
        if not u:
            continue
        items.append({
            'id': r.id,
            'message': r.message or '',
            'ctime': r.ctime.strftime('%m-%d %H:%M') if r.ctime else '',
            'user': _user_brief(u, online=_is_online(u), username=u.username or ''),
        })
    return jsonify(code=1, items=items)


@main_bp.post('/api/social/friend/respond/')
@login_required
def social_friend_respond():
    data = request.get_json(silent=True) or {}
    req_id = data.get('request_id')
    action = (data.get('action') or '').strip().lower()
    if not req_id or action not in ('accept', 'reject'):
        return jsonify(code=0, msg='参数错误')

    req = FriendRequest.query.filter_by(id=int(req_id), to_user_id=current_user.id, status=0).first()
    if not req:
        return jsonify(code=0, msg='申请不存在或已处理')

    if action == 'accept':
        req.status = 1
        _add_friend_link(req.from_user_id, req.to_user_id)
        notify_if(
            req.from_user_id,
            '好友申请已通过',
            f'{current_user.username} 已接受你的好友申请',
            actor_id=current_user.id,
        )
        msg = '已添加为好友'
    else:
        req.status = 2
        notify_if(
            req.from_user_id,
            '好友申请被拒绝',
            f'{current_user.username} 拒绝了你的好友申请',
            actor_id=current_user.id,
        )
        msg = '已拒绝申请'
    db.session.commit()
    return jsonify(code=1, msg=msg)


@main_bp.delete('/api/social/friend/<int:friend_id>/')
@login_required
def social_friend_remove(friend_id):
    if friend_id == current_user.id:
        return jsonify(code=0, msg='无效操作')
    lo, hi = _friend_pair(current_user.id, friend_id)
    FriendLink.query.filter_by(user_lo_id=lo, user_hi_id=hi).delete()
    db.session.commit()
    return jsonify(code=1, msg='已删除好友')


@main_bp.get('/api/social/conversations/')
@login_required
def social_conversations():
    """最近会话（私聊 + 群聊）"""
    me = current_user.id
    items = []

    fids = _friend_ids(me)
    for fid in fids:
        last = UserMessage.query.filter(
            or_(
                and_(UserMessage.from_user_id == me, UserMessage.to_user_id == fid),
                and_(UserMessage.from_user_id == fid, UserMessage.to_user_id == me),
            ),
        ).order_by(UserMessage.id.desc()).first()
        if not last:
            continue
        peer = Member.query.get(fid)
        if not peer or int(peer.id) == me:
            continue
        unread = UserMessage.query.filter(
            UserMessage.from_user_id == fid,
            UserMessage.to_user_id == me,
            UserMessage.is_read == 0,
        ).count()
        items.append({
            'type': 'private',
            'id': fid,
            'username': peer.username or '',
            'name': _display_name(peer),
            'avatar': peer.avatar or url_for('main.static', filename='img/avatar.png'),
            'online': _is_online(peer),
            'preview': last.content[:40],
            'time': last.ctime.strftime('%H:%M') if last.ctime else '',
            'sort_ts': last.ctime.timestamp() if last.ctime else 0,
            'unread': unread,
        })

    memberships = ChatGroupMember.query.filter_by(user_id=me).all()
    for m in memberships:
        group = ChatGroup.query.get(m.group_id)
        if not group:
            continue
        last = GroupMessage.query.filter_by(group_id=group.id).order_by(
            GroupMessage.id.desc(),
        ).first()
        unread = GroupMessage.query.filter(
            GroupMessage.group_id == group.id,
            GroupMessage.id > (m.last_read_id or 0),
            GroupMessage.from_user_id != me,
        ).count()
        items.append({
            'type': 'group',
            'id': group.id,
            'name': group.name,
            'avatar': group.avatar or url_for('main.static', filename='img/avatar.png'),
            'online': False,
            'preview': last.content[:40] if last else '群聊已创建',
            'time': last.ctime.strftime('%H:%M') if last and last.ctime else '',
            'sort_ts': last.ctime.timestamp() if last and last.ctime else group.ctime.timestamp() if group.ctime else 0,
            'unread': unread,
        })

    items.sort(key=lambda x: x['sort_ts'], reverse=True)
    for i in items:
        i.pop('sort_ts', None)
    return jsonify(code=1, items=items)


@main_bp.get('/api/social/groups/')
@login_required
def social_groups():
    """我的群聊列表"""
    memberships = ChatGroupMember.query.filter_by(user_id=current_user.id).all()
    items = []
    for m in memberships:
        g = ChatGroup.query.get(m.group_id)
        if not g:
            continue
        member_count = ChatGroupMember.query.filter_by(group_id=g.id).count()
        last = GroupMessage.query.filter_by(group_id=g.id).order_by(GroupMessage.id.desc()).first()
        unread = GroupMessage.query.filter(
            GroupMessage.group_id == g.id,
            GroupMessage.id > (m.last_read_id or 0),
            GroupMessage.from_user_id != current_user.id,
        ).count()
        items.append({
            'id': g.id,
            'name': g.name,
            'avatar': g.avatar or url_for('main.static', filename='img/avatar.png'),
            'member_count': member_count,
            'owner_id': g.owner_id,
            'is_owner': g.owner_id == current_user.id,
            'preview': last.content[:30] if last else '',
            'unread': unread,
        })
    return jsonify(code=1, items=items)


@main_bp.post('/api/social/group/create/')
@login_required
def social_group_create():
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()[:60]
    member_ids = data.get('member_ids') or []
    if not name:
        return jsonify(code=0, msg='请输入群名称')
    if len(name) < 2:
        return jsonify(code=0, msg='群名称至少 2 个字')

    group = ChatGroup(name=name, owner_id=current_user.id)
    db.session.add(group)
    db.session.flush()

    db.session.add(ChatGroupMember(group_id=group.id, user_id=current_user.id, role=2))
    added = {current_user.id}
    for mid in member_ids:
        try:
            uid = int(mid)
        except (TypeError, ValueError):
            continue
        if uid in added or uid == current_user.id:
            continue
        if not _is_friend(current_user.id, uid):
            continue
        peer = _member_or_404(uid)
        if not peer:
            continue
        db.session.add(ChatGroupMember(group_id=group.id, user_id=uid, role=0))
        added.add(uid)
        notify_if(
            uid,
            '群聊邀请',
            f'{current_user.username} 邀请你加入群聊「{name}」',
            actor_id=current_user.id,
        )

    welcome = GroupMessage(
        group_id=group.id,
        from_user_id=current_user.id,
        content=f'「{name}」群聊已创建，欢迎大家～',
    )
    db.session.add(welcome)
    db.session.commit()
    return jsonify(code=1, msg='群聊创建成功', group_id=group.id)


@main_bp.post('/api/social/group/<int:group_id>/invite/')
@login_required
def social_group_invite(group_id):
    data = request.get_json(silent=True) or {}
    member_ids = data.get('member_ids') or []
    membership = _group_member_or_404(group_id)
    if not membership:
        return jsonify(code=0, msg='你不在该群中')
    group = ChatGroup.query.get(group_id)
    if not group:
        return jsonify(code=0, msg='群不存在')

    added_names = []
    invited_ids = []
    for mid in member_ids:
        try:
            uid = int(mid)
        except (TypeError, ValueError):
            continue
        if ChatGroupMember.query.filter_by(group_id=group_id, user_id=uid).first():
            continue
        if not _is_friend(current_user.id, uid):
            continue
        peer = _member_or_404(uid)
        if not peer:
            continue
        db.session.add(ChatGroupMember(group_id=group_id, user_id=uid, role=0))
        added_names.append(peer.nickname or peer.username or '用户')
        invited_ids.append(uid)

    if not added_names:
        return jsonify(code=0, msg='没有可邀请的好友')
    group_name = group.name or '群聊'
    for uid in invited_ids:
        notify_if(
            uid,
            '群聊邀请',
            f'{current_user.username} 邀请你加入群聊「{group_name}」',
            actor_id=current_user.id,
        )
    db.session.add(GroupMessage(
        group_id=group_id,
        from_user_id=current_user.id,
        content=f'{current_user.nickname or current_user.username} 邀请 {", ".join(added_names[:5])} 加入了群聊',
    ))
    db.session.commit()
    return jsonify(code=1, msg='邀请成功')


@main_bp.get('/api/social/group/<int:group_id>/messages/')
@login_required
def social_group_messages(group_id):
    membership = _group_member_or_404(group_id)
    if not membership:
        return jsonify(code=0, msg='你不在该群中')
    rows = GroupMessage.query.filter_by(group_id=group_id).order_by(
        GroupMessage.id.asc(),
    ).limit(100).all()
    if rows:
        membership.last_read_id = rows[-1].id
        db.session.commit()

    items = []
    for m in rows:
        sender = Member.query.get(m.from_user_id)
        items.append({
            'id': m.id,
            'from_me': m.from_user_id == current_user.id,
            'sender_name': (sender.nickname or sender.username or '用户')[:12] if sender else '用户',
            'content': m.content,
            'ctime': m.ctime.strftime('%H:%M') if m.ctime else '',
        })
    group = ChatGroup.query.get(group_id)
    members = ChatGroupMember.query.filter_by(group_id=group_id).count()
    return jsonify(code=1, items=items, group={
        'id': group_id,
        'name': group.name if group else '',
        'member_count': members,
    })


@main_bp.post('/api/social/group/<int:group_id>/message/')
@login_required
def social_group_send_message(group_id):
    membership = _group_member_or_404(group_id)
    if not membership:
        return jsonify(code=0, msg='你不在该群中')
    data = request.get_json(silent=True) or {}
    content = (data.get('content') or '').strip()
    if not content:
        return jsonify(code=0, msg='消息不能为空')
    msg = GroupMessage(
        group_id=group_id,
        from_user_id=current_user.id,
        content=content[:500],
    )
    db.session.add(msg)
    group = ChatGroup.query.get(group_id)
    group_name = (group.name if group else '群聊')[:20]
    for m in ChatGroupMember.query.filter_by(group_id=group_id).all():
        notify_if(
            m.user_id,
            f'群消息 · {group_name}',
            f'{current_user.username}：{content[:40]}',
            actor_id=current_user.id,
        )
    db.session.commit()
    return jsonify(code=1, msg='已发送', id=msg.id)


@main_bp.get('/api/social/messages/<int:peer_id>/')
@login_required
def social_messages(peer_id):
    if peer_id == current_user.id:
        return jsonify(code=0, msg='不能和自己聊天')
    if not _is_friend(current_user.id, peer_id):
        return jsonify(code=0, msg='请先添加对方为好友')
    rows = UserMessage.query.filter(
        or_(
            and_(UserMessage.from_user_id == current_user.id, UserMessage.to_user_id == peer_id),
            and_(UserMessage.from_user_id == peer_id, UserMessage.to_user_id == current_user.id),
        ),
    ).order_by(UserMessage.id.asc()).limit(80).all()
    UserMessage.query.filter(
        UserMessage.from_user_id == peer_id,
        UserMessage.to_user_id == current_user.id,
        UserMessage.is_read == 0,
    ).update({'is_read': 1})
    db.session.commit()
    peer = Member.query.get(peer_id)
    peer_brief = _user_brief(peer, online=_is_online(peer), username=peer.username or '') if peer else None
    return jsonify(
        code=1,
        peer_online=_is_online(peer) if peer else False,
        peer=peer_brief,
        items=[
            {
                'id': m.id,
                'from_me': m.from_user_id == current_user.id,
                'content': m.content,
                'ctime': m.ctime.strftime('%H:%M') if m.ctime else '',
            }
            for m in rows
        ],
    )


@main_bp.post('/api/social/message/')
@login_required
def social_send_message():
    data = request.get_json(silent=True) or {}
    to_id = data.get('to_user_id')
    content = (data.get('content') or '').strip()
    if not to_id or not content:
        return jsonify(code=0, msg='消息不能为空')
    if int(to_id) == current_user.id:
        return jsonify(code=0, msg='不能给自己发消息')
    if not _is_friend(current_user.id, int(to_id)):
        return jsonify(code=0, msg='请先添加对方为好友')
    peer = _member_or_404(int(to_id))
    if not peer:
        return jsonify(code=0, msg='用户不存在')
    msg = UserMessage(from_user_id=current_user.id, to_user_id=int(to_id), content=content[:500])
    db.session.add(msg)
    notify_if(
        int(to_id),
        '新私信',
        f'{current_user.username}：{content[:40]}',
        actor_id=current_user.id,
    )
    db.session.commit()
    return jsonify(code=1, msg='已发送', id=msg.id)


@main_bp.get('/api/social/unread/')
@login_required
def social_unread():
    private_unread = UserMessage.query.filter(
        UserMessage.to_user_id == current_user.id,
        UserMessage.is_read == 0,
    ).count()
    friend_requests = FriendRequest.query.filter(
        FriendRequest.to_user_id == current_user.id,
        FriendRequest.status == 0,
    ).count()
    group_unread = 0
    for m in ChatGroupMember.query.filter_by(user_id=current_user.id).all():
        group_unread += GroupMessage.query.filter(
            GroupMessage.group_id == m.group_id,
            GroupMessage.id > (m.last_read_id or 0),
            GroupMessage.from_user_id != current_user.id,
        ).count()
    total = private_unread + group_unread
    return jsonify(
        code=1,
        unread=total,
        private_unread=private_unread,
        group_unread=group_unread,
        friend_requests=friend_requests,
    )

"""跨表用户解析（后台展示博客会员作者名）"""
from app.model import Member, User


def member_username_map(uids):
    """根据 id 集合返回 {id: username}，优先 member 表，其次 admin user 表"""
    if not uids:
        return {}
    uids = {int(x) for x in uids if x}
    result = {}
    for m in Member.query.filter(Member.id.in_(uids), Member.deleted == 0).all():
        result[m.id] = m.username or m.nickname or m.name
    remaining = uids - set(result.keys())
    if remaining:
        for u in User.query.filter(User.id.in_(remaining), User.deleted == 0).all():
            result[u.id] = u.username or u.name
    return result


def resolve_display_name(uid):
    if not uid:
        return ''
    m = Member.query.get(uid)
    if m:
        return m.username or m.nickname or m.name or ''
    u = User.query.get(uid)
    if u:
        return u.username or u.name or ''
    return ''

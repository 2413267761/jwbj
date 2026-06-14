"""将 user 表中的前台会员迁移到 member 表（保留相同 id）"""
from app.ext import db
from app.model import User, Member


def _member_from_user(u: User, *, user_type: str | None = None) -> Member:
    return Member(
        id=u.id,
        username=u.username,
        password_hash=u.password_hash,
        nickname=u.nickname or u.name or '',
        avatar=u.avatar or '',
        mobile=u.mobile,
        email=u.email or '',
        name=u.name or '',
        status=u.status,
        user_type=user_type or (
            u.user_type if u.user_type in ('member', 'vip') else 'member'
        ),
        vip_deadline=u.vip_deadline,
        org_id=u.org_id,
        last_seen=u.last_seen,
        ctime=u.ctime,
        deleted=u.deleted,
    )


def _sync_member_from_user(m: Member, u: User, *, user_type: str | None = None) -> None:
    m.username = u.username
    m.password_hash = u.password_hash
    m.nickname = u.nickname or u.name or ''
    m.avatar = u.avatar or ''
    m.mobile = u.mobile
    m.email = u.email or ''
    m.name = u.name or ''
    m.status = u.status
    if user_type:
        m.user_type = user_type
    m.vip_deadline = u.vip_deadline
    m.org_id = u.org_id
    m.deleted = u.deleted


def ensure_admin_blog_member():
    """在 member 表创建/同步与后台 admin 同 id 的账号，以绑定原有 create_by 数据"""
    admin_user = User.query.filter(
        User.username == 'admin',
        User.deleted == 0,
        User.user_type == 'admin',
    ).first()
    if not admin_user:
        return False, '未找到后台 admin 账号'

    existing = Member.query.get(admin_user.id)
    if existing:
        _sync_member_from_user(existing, admin_user, user_type='member')
        db.session.commit()
        return True, f'已同步博客 admin 账号 (id={admin_user.id})'

    name_taken = Member.query.filter(
        Member.username == 'admin',
        Member.id != admin_user.id,
        Member.deleted == 0,
    ).first()
    if name_taken:
        return False, f'用户名 admin 已被 member(id={name_taken.id}) 占用，请先处理冲突'

    m = _member_from_user(admin_user, user_type='member')
    db.session.add(m)
    db.session.commit()
    return True, f'已创建博客 admin 账号 (id={admin_user.id})，密码与后台 admin 一致'


def migrate_members_from_user():
    """把 user 表中非 admin 账号复制到 member 表，便于双表分离后继续使用旧数据"""
    users = User.query.filter(
        User.user_type.in_(['member', 'vip']),
        User.deleted == 0,
    ).all()
    created = 0
    for u in users:
        if Member.query.get(u.id):
            continue
        m = _member_from_user(u)
        db.session.add(m)
        created += 1
    if created:
        db.session.commit()
    ensure_admin_blog_member()
    return created

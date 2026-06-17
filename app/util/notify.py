"""站内通知：统一写入 UserNotification 表，可选邮件。"""
from flask import current_app

from app.ext import db
from app.model.extras import UserNotification


def notify_user(user_id: int, title: str, content: str, link: str = '') -> None:
    if not user_id:
        return
    db.session.add(UserNotification(
        user_id=user_id,
        title=(title or '')[:120],
        content=(content or '')[:500],
        link=(link or '')[:300],
    ))


def notify_if(user_id: int, title: str, content: str, link: str = '', *, actor_id=None) -> None:
    """发送站内通知；actor_id 为触发者时跳过（不通知自己）。"""
    if not user_id:
        return
    if actor_id is not None and user_id == actor_id:
        return
    notify_user(user_id, title, content, link)
    if current_app.config.get('H3BLOG_NOTIFY_EMAIL', True):
        try:
            from app.util.enhance_services import send_notify_email
            site = current_app.config.get('H3BLOG_TITLE', '佳伟笔记')
            body = f'<p><strong>{title}</strong></p><p>{content}</p>'
            if link:
                body += f'<p><a href="{link}">查看详情</a></p>'
            body += f'<p style="color:#888;font-size:12px;">来自 {site}</p>'
            send_notify_email(user_id, f'[{site}] {title}', body)
        except Exception:
            current_app.logger.exception('notify email skip')


def notify_mentions(content: str, actor_id: int, title: str, link: str = '') -> None:
    from app.model import Member
    from app.util.enhance_services import parse_mentions
    for username in parse_mentions(content):
        u = Member.query.filter(Member.username == username, Member.deleted == 0).first()
        if u:
            notify_if(u.id, title, content[:200], link, actor_id=actor_id)

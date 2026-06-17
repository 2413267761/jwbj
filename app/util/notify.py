"""站内通知：统一写入 UserNotification 表。"""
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

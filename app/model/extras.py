"""博客扩展模型"""
from datetime import datetime

from app.ext import db


class ArticleFavorite(db.Model):
    """文章收藏"""
    __tablename__ = 'cms_article_favorite'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    article_id = db.Column(db.Integer, db.ForeignKey('cms_article.id'), nullable=False, index=True)
    ctime = db.Column(db.DateTime, default=datetime.now)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'article_id', name='uq_user_article_fav'),
    )


class UserNotification(db.Model):
    """站内通知"""
    __tablename__ = 'cms_user_notification'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    title = db.Column(db.String(120), default='')
    content = db.Column(db.String(500), default='')
    link = db.Column(db.String(300), default='')
    is_read = db.Column(db.Integer, default=0)
    ctime = db.Column(db.DateTime, default=datetime.now)


class ArticleVersion(db.Model):
    """文章版本历史"""
    __tablename__ = 'cms_article_version'
    id = db.Column(db.Integer, primary_key=True)
    article_id = db.Column(db.Integer, db.ForeignKey('cms_article.id'), nullable=False, index=True)
    title = db.Column(db.String(120))
    content = db.Column(db.Text)
    summary = db.Column(db.String(300))
    editor = db.Column(db.String(20))
    create_by = db.Column(db.Integer)
    ctime = db.Column(db.DateTime, default=datetime.now)

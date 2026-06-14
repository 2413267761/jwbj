"""博客扩展模型"""
from datetime import datetime

from app.ext import db
from app.model.common import BaseModel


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


class DebateTopic(BaseModel):
    """真理区论点"""
    __tablename__ = 'cms_debate_topic'
    title = db.Column(db.String(200), nullable=False, default='', comment='论点标题')
    content = db.Column(db.Text, default='', comment='论点正文 Markdown')
    content_html = db.Column(db.Text, default='', comment='论点 HTML')
    author = db.Column(db.String(64), default='', comment='显示作者名')
    state = db.Column(db.Integer, default=1, comment='0隐藏 1显示')
    reply_count = db.Column(db.Integer, default=0, comment='辩论回复数')
    vc = db.Column(db.Integer, default=0, comment='浏览量')

    creator = db.relationship(
        'User',
        foreign_keys='DebateTopic.create_by',
        primaryjoin='User.id==DebateTopic.create_by',
        lazy=True,
    )


class DebateReply(db.Model):
    """真理区辩论回复"""
    __tablename__ = 'cms_debate_reply'
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey('cms_debate_topic.id'), nullable=False, index=True)
    topic = db.relationship(
        'DebateTopic',
        backref=db.backref('debate_replies', lazy='dynamic', order_by='DebateReply.id.desc()'),
        lazy=True,
    )
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, default=0)
    user = db.relationship('User', backref=db.backref('debate_replies', lazy='dynamic'), lazy=True)
    content = db.Column(db.String(2048), default='')
    status = db.Column(db.Integer, default=1, comment='0待审 1通过 2拒绝')
    reply_id = db.Column(db.Integer, db.ForeignKey('cms_debate_reply.id'), default=None, comment='回复的评论id')
    replies = db.relationship('DebateReply', back_populates='parent_reply')
    parent_reply = db.relationship('DebateReply', back_populates='replies', remote_side=[id])
    timestamp = db.Column(db.DateTime, default=datetime.now)


class LifeShare(BaseModel):
    """生活分享动态"""
    __tablename__ = 'cms_life_share'
    content = db.Column(db.Text, default='', comment='文字内容')
    images = db.Column(db.Text, default='[]', comment='图片URL JSON数组')
    video_url = db.Column(db.String(500), default='', comment='视频地址')
    author = db.Column(db.String(64), default='', comment='显示作者名')
    state = db.Column(db.Integer, default=1, comment='0下架 1显示')
    visibility = db.Column(db.Integer, default=1, comment='0仅自己 1公开')
    vc = db.Column(db.Integer, default=0, comment='浏览量')
    like_count = db.Column(db.Integer, default=0, comment='点赞数')
    comment_count = db.Column(db.Integer, default=0, comment='评论数')

    creator = db.relationship(
        'User',
        foreign_keys='LifeShare.create_by',
        primaryjoin='User.id==LifeShare.create_by',
        lazy=True,
    )

    def image_list(self):
        import json
        try:
            data = json.loads(self.images or '[]')
            return [u for u in data if isinstance(u, str) and u.strip()]
        except Exception:
            return []


class LifeShareLike(db.Model):
    """生活分享点赞"""
    __tablename__ = 'cms_life_share_like'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    life_id = db.Column(db.Integer, db.ForeignKey('cms_life_share.id'), nullable=False, index=True)
    ctime = db.Column(db.DateTime, default=datetime.now)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'life_id', name='uq_life_share_like'),
    )


class LifeShareComment(db.Model):
    """生活分享评论"""
    __tablename__ = 'cms_life_share_comment'
    id = db.Column(db.Integer, primary_key=True)
    life_id = db.Column(db.Integer, db.ForeignKey('cms_life_share.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, default=0)
    content = db.Column(db.String(500), default='')
    ctime = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User', backref=db.backref('life_comments', lazy='dynamic'), lazy=True)
    life = db.relationship(
        'LifeShare',
        backref=db.backref('comments', lazy='dynamic', order_by='LifeShareComment.id.asc()'),
        lazy=True,
    )


class ShortVideo(BaseModel):
    """短视频"""
    __tablename__ = 'cms_short_video'
    title = db.Column(db.String(120), default='', comment='标题')
    content = db.Column(db.String(500), default='', comment='描述')
    video_url = db.Column(db.String(500), nullable=False, default='', comment='视频地址')
    cover_url = db.Column(db.String(500), default='', comment='封面图')
    author = db.Column(db.String(64), default='', comment='显示作者名')
    state = db.Column(db.Integer, default=1, comment='0拒绝 1通过')
    vc = db.Column(db.Integer, default=0, comment='播放次数')
    like_count = db.Column(db.Integer, default=0, comment='点赞数')

    creator = db.relationship(
        'User',
        foreign_keys='ShortVideo.create_by',
        primaryjoin='User.id==ShortVideo.create_by',
        lazy=True,
    )


class ShortVideoLike(db.Model):
    """短视频点赞"""
    __tablename__ = 'cms_short_video_like'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    video_id = db.Column(db.Integer, db.ForeignKey('cms_short_video.id'), nullable=False, index=True)
    ctime = db.Column(db.DateTime, default=datetime.now)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'video_id', name='uq_short_video_like'),
    )


class ShortVideoComment(db.Model):
    """短视频评论"""
    __tablename__ = 'cms_short_video_comment'
    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.Integer, db.ForeignKey('cms_short_video.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, default=0)
    content = db.Column(db.String(500), default='')
    ctime = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User', backref=db.backref('short_video_comments', lazy='dynamic'), lazy=True)
    video = db.relationship(
        'ShortVideo',
        backref=db.backref('comments', lazy='dynamic', order_by='ShortVideoComment.id.asc()'),
        lazy=True,
    )


class ShortVideoDanmaku(db.Model):
    """短视频弹幕"""
    __tablename__ = 'cms_short_video_danmaku'
    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.Integer, db.ForeignKey('cms_short_video.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, default=0)
    content = db.Column(db.String(100), default='')
    time_sec = db.Column(db.Float, default=0, comment='出现时间(秒)')
    color = db.Column(db.String(16), default='#ffffff')
    ctime = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User', backref=db.backref('short_video_danmaku', lazy='dynamic'), lazy=True)
    video = db.relationship(
        'ShortVideo',
        backref=db.backref('danmaku_list', lazy='dynamic', order_by='ShortVideoDanmaku.time_sec.asc()'),
        lazy=True,
    )

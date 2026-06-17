"""功能扩展模型：积分、话题、优惠券、阅读进度、AI 缓存等。"""
from datetime import datetime

from app.ext import db
from app.model.common import BaseModel


class ArticleReadProgress(db.Model):
    """文章阅读进度（百分比）"""
    __tablename__ = 'cms_article_read_progress'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False, index=True)
    article_id = db.Column(db.Integer, db.ForeignKey('cms_article.id'), nullable=False, index=True)
    progress_pct = db.Column(db.Integer, default=0, comment='0-100')
    utime = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'article_id', name='uq_user_article_progress'),
    )


class MemberPointsLog(db.Model):
    """会员积分流水"""
    __tablename__ = 'cms_member_points_log'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False, index=True)
    points = db.Column(db.Integer, default=0)
    action = db.Column(db.String(40), default='')
    ref_type = db.Column(db.String(30), default='')
    ref_id = db.Column(db.Integer, default=0)
    remark = db.Column(db.String(200), default='')
    ctime = db.Column(db.DateTime, default=datetime.now)


class Hashtag(db.Model):
    """话题标签 #xxx"""
    __tablename__ = 'cms_hashtag'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(60), nullable=False, default='')
    slug = db.Column(db.String(60), nullable=False, unique=True, index=True)
    use_count = db.Column(db.Integer, default=0)
    ctime = db.Column(db.DateTime, default=datetime.now)


class HashtagLink(db.Model):
    """话题关联内容"""
    __tablename__ = 'cms_hashtag_link'
    id = db.Column(db.Integer, primary_key=True)
    hashtag_id = db.Column(db.Integer, db.ForeignKey('cms_hashtag.id'), nullable=False, index=True)
    target_type = db.Column(db.String(30), nullable=False, index=True)
    target_id = db.Column(db.Integer, nullable=False, index=True)
    ctime = db.Column(db.DateTime, default=datetime.now)

    __table_args__ = (
        db.UniqueConstraint('hashtag_id', 'target_type', 'target_id', name='uq_hashtag_target'),
    )


class DebateReplyVote(db.Model):
    """真理区回复赞同"""
    __tablename__ = 'cms_debate_reply_vote'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False, index=True)
    reply_id = db.Column(db.Integer, db.ForeignKey('cms_debate_reply.id'), nullable=False, index=True)
    ctime = db.Column(db.DateTime, default=datetime.now)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'reply_id', name='uq_debate_reply_vote'),
    )


class Coupon(BaseModel):
    """优惠券"""
    __tablename__ = 'cms_coupon'
    code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    title = db.Column(db.String(120), default='')
    discount_type = db.Column(db.String(20), default='vip_days', comment='vip_days/points/percent')
    discount_value = db.Column(db.Integer, default=0)
    max_uses = db.Column(db.Integer, default=0, comment='0=不限')
    used_count = db.Column(db.Integer, default=0)
    expire_at = db.Column(db.DateTime, default=None)
    state = db.Column(db.Integer, default=1, comment='0停用 1启用')


class CouponRedemption(db.Model):
    """优惠券兑换记录"""
    __tablename__ = 'cms_coupon_redemption'
    id = db.Column(db.Integer, primary_key=True)
    coupon_id = db.Column(db.Integer, db.ForeignKey('cms_coupon.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False, index=True)
    ctime = db.Column(db.DateTime, default=datetime.now)

    __table_args__ = (
        db.UniqueConstraint('coupon_id', 'user_id', name='uq_coupon_user'),
    )


class ReferralRecord(db.Model):
    """邀请注册记录"""
    __tablename__ = 'cms_referral_record'
    id = db.Column(db.Integer, primary_key=True)
    inviter_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False, index=True)
    invitee_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False, unique=True)
    reward_points = db.Column(db.Integer, default=0)
    ctime = db.Column(db.DateTime, default=datetime.now)


class AiResponseCache(db.Model):
    """AI 响应缓存"""
    __tablename__ = 'cms_ai_response_cache'
    id = db.Column(db.Integer, primary_key=True)
    cache_key = db.Column(db.String(64), unique=True, nullable=False, index=True)
    response = db.Column(db.Text, default='')
    ctime = db.Column(db.DateTime, default=datetime.now)
    expire_at = db.Column(db.DateTime, default=None)


class EditorAutosave(db.Model):
    """编辑器自动保存草稿"""
    __tablename__ = 'cms_editor_autosave'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False, index=True)
    scope = db.Column(db.String(40), default='article', comment='article/submission/comment')
    ref_id = db.Column(db.Integer, default=0)
    title = db.Column(db.String(200), default='')
    content = db.Column(db.Text, default='')
    payload = db.Column(db.Text, default='{}')
    utime = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'scope', 'ref_id', name='uq_editor_autosave'),
    )


class CategoryEmailSubscription(db.Model):
    """栏目邮件订阅"""
    __tablename__ = 'cms_category_email_sub'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey('cms_category.id'), nullable=False, index=True)
    token = db.Column(db.String(64), default='')
    state = db.Column(db.Integer, default=1, comment='0取消 1订阅')
    ctime = db.Column(db.DateTime, default=datetime.now)

    __table_args__ = (
        db.UniqueConstraint('email', 'category_id', name='uq_category_email_sub'),
    )


class AuditEvent(db.Model):
    """扩展审计日志"""
    __tablename__ = 'cms_audit_event'
    id = db.Column(db.Integer, primary_key=True)
    actor_type = db.Column(db.String(20), default='admin')
    actor_id = db.Column(db.Integer, default=0)
    action = db.Column(db.String(60), default='')
    target_type = db.Column(db.String(40), default='')
    target_id = db.Column(db.Integer, default=0)
    detail = db.Column(db.String(500), default='')
    ip = db.Column(db.String(45), default='')
    ctime = db.Column(db.DateTime, default=datetime.now, index=True)


class ArticleSearchIndex(db.Model):
    """文章搜索/相似度索引（关键词向量）"""
    __tablename__ = 'cms_article_search_index'
    id = db.Column(db.Integer, primary_key=True)
    article_id = db.Column(db.Integer, db.ForeignKey('cms_article.id'), unique=True, nullable=False, index=True)
    keywords = db.Column(db.Text, default='')
    utime = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)


class CategoryBundle(BaseModel):
    """专题/栏目文章打包付费"""
    __tablename__ = 'cms_category_bundle'
    category_id = db.Column(db.Integer, db.ForeignKey('cms_category.id'), nullable=False, index=True)
    title = db.Column(db.String(120), default='')
    price = db.Column(db.Float, default=0)
    article_ids = db.Column(db.Text, default='[]', comment='JSON 文章 id 列表')
    state = db.Column(db.Integer, default=1)

    def article_id_list(self):
        import json
        try:
            return [int(x) for x in json.loads(self.article_ids or '[]')]
        except Exception:
            return []


class VipAutoRenew(db.Model):
    """VIP 自动续费意向（到期前邮件提醒 / 手动续费）"""
    __tablename__ = 'cms_vip_auto_renew'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('member.id'), unique=True, nullable=False, index=True)
    vip_price_id = db.Column(db.Integer, default=0)
    enabled = db.Column(db.Integer, default=1)
    last_remind_at = db.Column(db.DateTime, default=None)
    ctime = db.Column(db.DateTime, default=datetime.now)

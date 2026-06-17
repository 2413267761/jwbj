"""功能扩展服务：积分、邮件通知、搜索、话题、优惠券、AI 缓存、审计等。"""
import hashlib
import json
import re
import secrets
import smtplib
from datetime import datetime, timedelta
from email.header import Header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from flask import current_app, request, url_for
from sqlalchemy import case, or_

from app.ext import db
from app.model import Article, Category, Member
from app.model.enhance import (
    AiResponseCache,
    ArticleReadProgress,
    AuditEvent,
    CategoryEmailSubscription,
    Coupon,
    CouponRedemption,
    DebateReplyVote,
    EditorAutosave,
    Hashtag,
    HashtagLink,
    MemberPointsLog,
    ReferralRecord,
    VipAutoRenew,
)

HASHTAG_RE = re.compile(r'#([\u4e00-\u9fa5\w\-]{2,30})')
MENTION_RE = re.compile(r'@([\w\-]{2,32})')

LEVEL_THRESHOLDS = (0, 50, 200, 500, 1000, 2000, 5000)


def calc_level(points: int) -> int:
    pts = max(0, points or 0)
    lvl = 1
    for i, th in enumerate(LEVEL_THRESHOLDS, start=1):
        if pts >= th:
            lvl = i
    return min(lvl, len(LEVEL_THRESHOLDS))


def add_points(user_id: int, points: int, action: str, ref_type: str = '', ref_id: int = 0, remark: str = '') -> None:
    if not user_id or not points:
        return
    member = Member.query.filter_by(id=user_id, deleted=0).first()
    if not member:
        return
    member.points = (member.points or 0) + points
    member.level = calc_level(member.points)
    db.session.add(MemberPointsLog(
        user_id=user_id, points=points, action=action,
        ref_type=ref_type, ref_id=ref_id, remark=remark,
    ))


def ensure_referral_code(member: Member) -> str:
    if member.referral_code:
        return member.referral_code
    code = secrets.token_urlsafe(6).replace('-', '')[:10].upper()
    while Member.query.filter_by(referral_code=code).first():
        code = secrets.token_urlsafe(6).replace('-', '')[:10].upper()
    member.referral_code = code
    return code


def record_referral(inviter_id: int, invitee_id: int) -> None:
    if not inviter_id or inviter_id == invitee_id:
        return
    if ReferralRecord.query.filter_by(invitee_id=invitee_id).first():
        return
    reward = int(current_app.config.get('H3BLOG_REFERRAL_POINTS', 50))
    db.session.add(ReferralRecord(inviter_id=inviter_id, invitee_id=invitee_id, reward_points=reward))
    add_points(inviter_id, reward, 'referral', 'member', invitee_id, '邀请新用户注册')
    add_points(invitee_id, reward // 2, 'referral_bonus', 'member', inviter_id, '受邀注册奖励')


def send_notify_email(user_id: int, subject: str, body_html: str) -> None:
    if not current_app.config.get('H3BLOG_NOTIFY_EMAIL', True):
        return
    member = Member.query.filter_by(id=user_id, deleted=0).first()
    if not member or not member.email or not getattr(member, 'email_notify', 1):
        return
    smtp_user = current_app.config.get('H3BLOG_SMTP_USER') or current_app.config.get('MAIL_USERNAME')
    smtp_pwd = current_app.config.get('H3BLOG_SMTP_PWD_AUTH') or current_app.config.get('MAIL_PASSWORD')
    smtp_sender = current_app.config.get('H3BLOG_SMTP_SENDER') or smtp_user
    if not smtp_user or not smtp_pwd:
        return
    msg = MIMEMultipart('alternative')
    msg['From'] = smtp_sender
    msg['To'] = member.email
    msg['Subject'] = Header(subject, 'utf-8')
    msg.attach(MIMEText(body_html, 'html', 'utf-8'))
    try:
        with smtplib.SMTP_SSL(current_app.config.get('H3BLOG_SMTP_SERVER', 'smtp.163.com'), 465) as smtp:
            smtp.login(smtp_user, smtp_pwd)
            smtp.sendmail(smtp_sender, [member.email], msg.as_string())
    except Exception:
        current_app.logger.exception('notify email failed user=%s', user_id)


def save_reading_progress(user_id: int, article_id: int, progress_pct: int) -> None:
    progress_pct = max(0, min(100, int(progress_pct or 0)))
    row = ArticleReadProgress.query.filter_by(user_id=user_id, article_id=article_id).first()
    if row:
        row.progress_pct = progress_pct
        row.utime = datetime.now()
    else:
        db.session.add(ArticleReadProgress(
            user_id=user_id, article_id=article_id, progress_pct=progress_pct,
        ))


def get_continue_reading(user_id: int, limit: int = 5):
    rows = (
        ArticleReadProgress.query.filter_by(user_id=user_id)
        .filter(ArticleReadProgress.progress_pct > 0, ArticleReadProgress.progress_pct < 100)
        .order_by(ArticleReadProgress.utime.desc())
        .limit(limit)
        .all()
    )
    articles = []
    for r in rows:
        a = Article.query.filter(Article.id == r.article_id, Article.deleted == 0, Article.state == 1).first()
        if a:
            articles.append({'article': a, 'progress': r.progress_pct})
    return articles


def search_articles_weighted(keyword: str, category_name: str = '', sort: str = 'time', page: int = 1, per_page: int = 10):
    kw = (keyword or '').strip()
    from app.model import Article, Category
    from app.util.meilisearch_client import search_articles as meili_search

    if kw:
        ids = meili_search(kw, limit=per_page * 5, offset=(page - 1) * per_page)
        if ids:
            query = Article.query.filter(Article.id.in_(ids), Article.state == 1, Article.deleted == 0)
            if category_name:
                cat = Category.query.filter_by(name=category_name, deleted=0).first()
                if cat:
                    query = query.filter(Article.category_id.in_(cat._children_ids()))
            whens = {aid: i for i, aid in enumerate(ids)}
            query = query.order_by(case(whens, value=Article.id))
            return query.paginate(page=1, per_page=per_page, error_out=False)

    query = Article.query.filter(Article.state == 1, Article.deleted == 0)
    if kw:
        like = f'%{kw}%'
        query = query.filter(or_(
            Article.title.like(like),
            Article.summary.like(like),
            Article.content_html.like(like),
        ))
        query = query.order_by(
            case(
                (Article.title.like(like), 3),
                (Article.summary.like(like), 2),
                else_=1,
            ).desc(),
        )
    if category_name:
        cat = Category.query.filter_by(name=category_name, deleted=0).first()
        if cat:
            query = query.filter(Article.category_id.in_(cat._children_ids()))
    if sort == 'views':
        query = query.order_by(Article.vc.desc(), Article.publish_time.desc())
    elif not kw:
        query = query.order_by(Article.publish_time.desc())
    else:
        query = query.order_by(Article.publish_time.desc())
    return query.paginate(page=page, per_page=per_page, error_out=False)


def slugify_tag(name: str) -> str:
    s = re.sub(r'\s+', '-', (name or '').strip().lower())
    return re.sub(r'[^\w\-]', '', s)[:60] or 'topic'


def sync_hashtags_from_text(text: str, target_type: str, target_id: int) -> None:
    if not text:
        return
    names = HASHTAG_RE.findall(text)
    if not names:
        return
    HashtagLink.query.filter_by(target_type=target_type, target_id=target_id).delete()
    seen = set()
    for name in names:
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        slug = slugify_tag(name)
        tag = Hashtag.query.filter_by(slug=slug).first()
        if not tag:
            tag = Hashtag(name=name, slug=slug, use_count=0)
            db.session.add(tag)
            db.session.flush()
        tag.use_count = (tag.use_count or 0) + 1
        db.session.add(HashtagLink(hashtag_id=tag.id, target_type=target_type, target_id=target_id))


def parse_mentions(text: str) -> list:
    return list(dict.fromkeys(MENTION_RE.findall(text or '')))


def ai_cache_get(key: str) -> str | None:
    row = AiResponseCache.query.filter_by(cache_key=key).first()
    if not row:
        return None
    if row.expire_at and row.expire_at < datetime.now():
        db.session.delete(row)
        return None
    return row.response or ''


def ai_cache_set(key: str, response: str, ttl_hours: int = 24) -> None:
    row = AiResponseCache.query.filter_by(cache_key=key).first()
    expire_at = datetime.now() + timedelta(hours=ttl_hours)
    if row:
        row.response = response
        row.expire_at = expire_at
    else:
        db.session.add(AiResponseCache(cache_key=key, response=response, expire_at=expire_at))


def ai_cache_key(prefix: str, payload: dict) -> str:
    raw = prefix + json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()[:48]


def redeem_coupon(user_id: int, code: str) -> tuple[bool, str]:
    code = (code or '').strip().upper()
    coupon = Coupon.query.filter_by(code=code, deleted=0, state=1).first()
    if not coupon:
        return False, '优惠券不存在或已失效'
    if coupon.expire_at and coupon.expire_at < datetime.now():
        return False, '优惠券已过期'
    if coupon.max_uses and coupon.used_count >= coupon.max_uses:
        return False, '优惠券已被领完'
    if CouponRedemption.query.filter_by(coupon_id=coupon.id, user_id=user_id).first():
        return False, '您已使用过该优惠券'
    member = Member.query.get(user_id)
    if not member:
        return False, '用户不存在'
    val = coupon.discount_value or 0
    if coupon.discount_type == 'vip_days':
        from datetime import datetime as dt
        base = member.vip_deadline if member.vip_deadline and member.vip_deadline > dt.now() else dt.now()
        member.vip_deadline = base + timedelta(days=val)
        member.user_type = 'vip'
    elif coupon.discount_type == 'points':
        add_points(user_id, val, 'coupon', 'coupon', coupon.id, coupon.title)
    db.session.add(CouponRedemption(coupon_id=coupon.id, user_id=user_id))
    coupon.used_count = (coupon.used_count or 0) + 1
    return True, '兑换成功'


def autosave_editor(user_id: int, scope: str, ref_id: int, title: str, content: str, payload: dict | None = None) -> None:
    row = EditorAutosave.query.filter_by(user_id=user_id, scope=scope, ref_id=ref_id).first()
    data = json.dumps(payload or {}, ensure_ascii=False)
    if row:
        row.title = title or ''
        row.content = content or ''
        row.payload = data
        row.utime = datetime.now()
    else:
        db.session.add(EditorAutosave(
            user_id=user_id, scope=scope, ref_id=ref_id,
            title=title or '', content=content or '', payload=data,
        ))


def load_autosave(user_id: int, scope: str, ref_id: int = 0):
    return EditorAutosave.query.filter_by(user_id=user_id, scope=scope, ref_id=ref_id).first()


def toggle_debate_vote(user_id: int, reply_id: int) -> tuple[bool, int]:
    from app.model.extras import DebateReply
    reply = DebateReply.query.get(reply_id)
    if not reply:
        return False, 0
    row = DebateReplyVote.query.filter_by(user_id=user_id, reply_id=reply_id).first()
    if row:
        db.session.delete(row)
        reply.upvote_count = max(0, (reply.upvote_count or 0) - 1)
        voted = False
    else:
        db.session.add(DebateReplyVote(user_id=user_id, reply_id=reply_id))
        reply.upvote_count = (reply.upvote_count or 0) + 1
        voted = True
    return voted, reply.upvote_count


def audit_log(action: str, target_type: str = '', target_id: int = 0, detail: str = '',
              actor_type: str = 'admin', actor_id: int = 0) -> None:
    db.session.add(AuditEvent(
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        detail=(detail or '')[:500],
        ip=(request.remote_addr if request else '')[:45],
    ))


def subscribe_category_email(email: str, category_id: int) -> str:
    email = (email or '').strip().lower()
    if not email or '@' not in email:
        return ''
    token = secrets.token_urlsafe(16)
    row = CategoryEmailSubscription.query.filter_by(email=email, category_id=category_id).first()
    if row:
        row.state = 1
        row.token = token
    else:
        db.session.add(CategoryEmailSubscription(email=email, category_id=category_id, token=token))
    return token


def get_debate_vote_reply_ids(user_id: int, reply_ids: list) -> set:
    if not user_id or not reply_ids:
        return set()
    rows = DebateReplyVote.query.filter(
        DebateReplyVote.user_id == user_id,
        DebateReplyVote.reply_id.in_(reply_ids),
    ).all()
    return {r.reply_id for r in rows}


def user_purchased_bundle(user_id: int, bundle_id: int) -> bool:
    from app.model import PayLog
    return PayLog.query.filter(
        PayLog.create_by == user_id,
        PayLog.action_type == '专题打包',
        PayLog.ref_id == bundle_id,
        PayLog.state == 1,
    ).first() is not None


def toggle_vip_auto_renew(user_id: int, enabled: bool, vip_price_id: int = 0) -> None:
    row = VipAutoRenew.query.filter_by(user_id=user_id).first()
    if row:
        row.enabled = 1 if enabled else 0
        if vip_price_id:
            row.vip_price_id = vip_price_id
    elif enabled:
        db.session.add(VipAutoRenew(user_id=user_id, enabled=1, vip_price_id=vip_price_id or 0))


def get_vip_auto_renew(user_id: int):
    return VipAutoRenew.query.filter_by(user_id=user_id).first()


def send_vip_renew_reminders(days_ahead: int = 7) -> int:
    """到期前邮件提醒已开启自动续费意向的 VIP 用户"""
    from app.model import Member
    from datetime import datetime as dt

    if not current_app.config.get('H3BLOG_NOTIFY_EMAIL', True):
        return 0
    now = dt.now()
    deadline = now + timedelta(days=days_ahead)
    rows = VipAutoRenew.query.filter_by(enabled=1).all()
    sent = 0
    for row in rows:
        member = Member.query.get(row.user_id)
        if not member or member.user_type != 'vip' or not member.vip_deadline:
            continue
        if member.vip_deadline <= now or member.vip_deadline > deadline:
            continue
        if row.last_remind_at and (now - row.last_remind_at).days < 3:
            continue
        site = current_app.config.get('H3BLOG_TITLE', 'H3Blog')
        renew_url = url_for('main.account.vip_pay', _external=True)
        body = (
            f'您的 VIP 将于 {member.vip_deadline.strftime("%Y-%m-%d")} 到期。\n'
            f'续费链接：{renew_url}'
        )
        send_notify_email(member.id, f'[{site}] VIP 到期提醒', body)
        row.last_remind_at = now
        sent += 1
    return sent

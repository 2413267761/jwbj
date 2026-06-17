"""同步扩展表与字段（无需完整 migrate 时使用）"""
from sqlalchemy import inspect, text

from app.ext import db


_ARTICLE_COLS = {
    'series_title': "VARCHAR(120) DEFAULT ''",
    'series_index': 'INT DEFAULT 0',
    'download_url': "VARCHAR(500) DEFAULT ''",
    'download_pwd': "VARCHAR(64) DEFAULT ''",
    'ai_summary': "VARCHAR(300) DEFAULT ''",
    'preview_token': "VARCHAR(64) DEFAULT ''",
    'like_count': 'INT DEFAULT 0',
    'is_submission': 'INT DEFAULT 0',
    'review_status': 'INT DEFAULT -1',
    'reject_reason': "VARCHAR(300) DEFAULT ''",
}

_COMMENT_COLS = {
    'status': 'INT DEFAULT 1',
}

_LIFE_SHARE_COLS = {
    'visibility': 'INT DEFAULT 1',
    'like_count': 'INT DEFAULT 0',
    'comment_count': 'INT DEFAULT 0',
}

_DEBATE_REPLY_COLS = {
    'upvote_count': 'INT DEFAULT 0',
}

_MEMBER_COLS = {
    'email': "VARCHAR(64) DEFAULT ''",
    'user_type': "VARCHAR(64) DEFAULT 'member'",
    'vip_deadline': 'DATETIME DEFAULT NULL',
    'points': 'INT DEFAULT 0',
    'level': 'INT DEFAULT 1',
    'referral_code': 'VARCHAR(32) DEFAULT NULL',
    'email_notify': 'INT DEFAULT 1',
    'locale': "VARCHAR(8) DEFAULT 'zh'",
    'font_scale': 'INT DEFAULT 100',
}


def sync_feature_schema():
    """创建新表并补齐扩展字段"""
    from app.model import extras  # noqa: F401
    from app.model import enhance  # noqa: F401

    db.create_all()
    insp = inspect(db.engine)
    if insp.has_table('cms_article'):
        existing = {c['name'] for c in insp.get_columns('cms_article')}
        for name, ddl in _ARTICLE_COLS.items():
            if name not in existing:
                db.session.execute(text(f'ALTER TABLE cms_article ADD COLUMN {name} {ddl}'))
    if insp.has_table('cms_comment'):
        existing = {c['name'] for c in insp.get_columns('cms_comment')}
        for name, ddl in _COMMENT_COLS.items():
            if name not in existing:
                db.session.execute(text(f'ALTER TABLE cms_comment ADD COLUMN {name} {ddl}'))
    if insp.has_table('cms_life_share'):
        existing = {c['name'] for c in insp.get_columns('cms_life_share')}
        for name, ddl in _LIFE_SHARE_COLS.items():
            if name not in existing:
                db.session.execute(text(f'ALTER TABLE cms_life_share ADD COLUMN {name} {ddl}'))
    if insp.has_table('member'):
        existing = {c['name'] for c in insp.get_columns('member')}
        for name, ddl in _MEMBER_COLS.items():
            if name not in existing:
                db.session.execute(text(f'ALTER TABLE member ADD COLUMN {name} {ddl}'))
    if insp.has_table('cms_debate_reply'):
        existing = {c['name'] for c in insp.get_columns('cms_debate_reply')}
        for name, ddl in _DEBATE_REPLY_COLS.items():
            if name not in existing:
                db.session.execute(text(f'ALTER TABLE cms_debate_reply ADD COLUMN {name} {ddl}'))
    db.session.commit()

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
}

_COMMENT_COLS = {
    'status': 'INT DEFAULT 1',
}


def sync_feature_schema():
    """创建新表并补齐扩展字段"""
    from app.model import extras  # noqa: F401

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
    db.session.commit()

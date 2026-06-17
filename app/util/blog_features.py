"""博客增强功能工具"""
from __future__ import annotations

import re
import secrets
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.model.cms import Article


def reading_minutes(text: str, wpm: int = 300) -> int:
    text = re.sub(r'<[^>]+>', '', text or '')
    chars = len(re.sub(r'\s+', '', text))
    return max(1, round(chars / wpm))


def get_related_articles(article, limit: int = 5) -> list:
    from app.model import Article, Tag
    from app.util.search_index import find_similar_articles

    similar = find_similar_articles(article, limit=limit)
    if similar:
        return similar

    tag_ids = [t.id for t in article.tags]
    q = Article.query.filter(
        Article.id != article.id,
        Article.state == 1,
        Article.deleted == 0,
    )
    if tag_ids:
        q = q.filter(Article.tags.any(Tag.id.in_(tag_ids)))
    elif article.category_id:
        q = q.filter(Article.category_id == article.category_id)
    return q.order_by(Article.vc.desc()).limit(limit).all()


def get_series_articles(article) -> list:
    from app.model import Article

    title = getattr(article, 'series_title', None) or ''
    if not title:
        return []
    return Article.query.filter(
        Article.series_title == title,
        Article.state == 1,
        Article.deleted == 0,
    ).order_by(Article.series_index.asc(), Article.id.asc()).all()


def ensure_preview_token(article) -> str:
    token = getattr(article, 'preview_token', None) or ''
    if not token:
        token = secrets.token_urlsafe(16)
        article.preview_token = token
    return token


def save_article_version(article, user_id: int | None = None) -> None:
    from app.ext import db
    from app.model.extras import ArticleVersion

    v = ArticleVersion(
        article_id=article.id,
        title=article.title,
        content=article.content,
        summary=article.summary,
        editor=article.editor,
        create_by=user_id or article.create_by,
    )
    db.session.add(v)

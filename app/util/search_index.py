"""文章搜索索引与相似度推荐"""
import re
from collections import Counter

from app.ext import db
from app.model.enhance import ArticleSearchIndex


def _tokenize(text: str) -> list:
    text = re.sub(r'<[^>]+>', ' ', text or '')
    text = text.lower()
    zh = re.findall(r'[\u4e00-\u9fa5]{2,}', text)
    en = re.findall(r'[a-z0-9]{3,}', text)
    return zh + en


def build_keywords(article) -> str:
    parts = [article.title or '', article.summary or '', (article.content or '')[:8000]]
    for tag in getattr(article, 'tags', []) or []:
        parts.append(getattr(tag, 'name', '') or '')
    tokens = _tokenize(' '.join(parts))
    counts = Counter(tokens)
    top = [w for w, _ in counts.most_common(80)]
    return ' '.join(top)


def sync_article_index(article) -> None:
    if not article or not article.id:
        return
    if article.deleted or article.state != 1:
        row = ArticleSearchIndex.query.filter_by(article_id=article.id).first()
        if row:
            db.session.delete(row)
        try:
            from app.util.meilisearch_client import delete_article_doc
            delete_article_doc(article.id)
        except Exception:
            pass
        return
    keywords = build_keywords(article)
    row = ArticleSearchIndex.query.filter_by(article_id=article.id).first()
    if row:
        row.keywords = keywords
    else:
        db.session.add(ArticleSearchIndex(article_id=article.id, keywords=keywords))
    try:
        from app.util.meilisearch_client import index_article_doc
        index_article_doc(article)
    except Exception:
        pass


def keyword_similarity(a_keywords: str, b_keywords: str) -> float:
    sa = set((a_keywords or '').split())
    sb = set((b_keywords or '').split())
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def find_similar_articles(article, limit: int = 5) -> list:
    from app.model import Article

    base = ArticleSearchIndex.query.filter_by(article_id=article.id).first()
    if not base or not base.keywords:
        return []
    rows = ArticleSearchIndex.query.filter(ArticleSearchIndex.article_id != article.id).all()
    scored = []
    for row in rows:
        score = keyword_similarity(base.keywords, row.keywords)
        if score > 0.05:
            scored.append((score, row.article_id))
    scored.sort(key=lambda x: x[0], reverse=True)
    ids = [aid for _, aid in scored[: limit * 2]]
    if not ids:
        return []
    articles = Article.query.filter(Article.id.in_(ids), Article.state == 1, Article.deleted == 0).all()
    order = {aid: i for i, aid in enumerate(ids)}
    articles.sort(key=lambda a: order.get(a.id, 999))
    return articles[:limit]

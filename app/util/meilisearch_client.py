"""Meilisearch 可选全文搜索（未配置时回退 SQL）"""
import json
import urllib.error
import urllib.request

from flask import current_app


def _enabled() -> bool:
    return bool(current_app.config.get('MEILISEARCH_URL', '').strip())


def _request(method: str, path: str, body: dict | None = None):
    base = current_app.config['MEILISEARCH_URL'].rstrip('/')
    key = current_app.config.get('MEILISEARCH_API_KEY', '')
    url = f'{base}{path}'
    data = json.dumps(body).encode('utf-8') if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header('Content-Type', 'application/json')
    if key:
        req.add_header('Authorization', f'Bearer {key}')
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read().decode('utf-8'))


def ensure_index():
    if not _enabled():
        return
    index = current_app.config.get('MEILISEARCH_INDEX', 'articles')
    try:
        _request('GET', f'/indexes/{index}')
    except urllib.error.HTTPError as e:
        if e.code == 404:
            _request('POST', '/indexes', {'uid': index, 'primaryKey': 'id'})


def index_article_doc(article) -> None:
    if not _enabled() or not article or article.deleted or article.state != 1:
        return
    index = current_app.config.get('MEILISEARCH_INDEX', 'articles')
    doc = {
        'id': article.id,
        'title': article.title or '',
        'summary': article.summary or '',
        'content': (article.content_html or '')[:50000],
        'category_id': article.category_id or 0,
        'publish_time': int((article.publish_time or article.ctime).timestamp()) if article.publish_time or article.ctime else 0,
    }
    _request('POST', f'/indexes/{index}/documents', [doc])


def delete_article_doc(article_id: int) -> None:
    if not _enabled():
        return
    index = current_app.config.get('MEILISEARCH_INDEX', 'articles')
    try:
        _request('DELETE', f'/indexes/{index}/documents/{article_id}')
    except Exception:
        pass


def search_articles(keyword: str, limit: int = 20, offset: int = 0) -> list | None:
    if not _enabled() or not keyword.strip():
        return None
    index = current_app.config.get('MEILISEARCH_INDEX', 'articles')
    body = {
        'q': keyword,
        'limit': limit,
        'offset': offset,
        'attributesToRetrieve': ['id'],
    }
    try:
        res = _request('POST', f'/indexes/{index}/search', body)
        return [hit['id'] for hit in res.get('hits', []) if 'id' in hit]
    except Exception:
        current_app.logger.exception('meilisearch search failed')
        return None

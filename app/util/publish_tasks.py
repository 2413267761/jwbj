"""定时发布与 SEO 推送任务"""
from datetime import datetime

from app.ext import db
from app.model import Article
from app.util.common import baidu_push_urls


def publish_scheduled_articles() -> int:
    """将到达发布时间的草稿自动上线"""
    now = datetime.now()
    pending = Article.query.filter(
        Article.state == 0,
        Article.deleted == 0,
        Article.is_submission == 0,
        Article.publish_time != None,
        Article.publish_time <= now,
    ).all()
    count = 0
    for article in pending:
        article.state = 1
        count += 1
    if count:
        db.session.commit()
    return count


def push_article_urls(articles, domain: str | None = None) -> dict:
    """百度主动推送文章链接"""
    from flask import current_app

    token = current_app.config.get('BAIDU_PUSH_TOKEN')
    if not token:
        return {'success': 0, 'msg': '未配置 BAIDU_PUSH_TOKEN'}
    domain = domain or current_app.config.get('H3BLOG_DOMAIN', '')
    if not domain:
        return {'success': 0, 'msg': '未配置 H3BLOG_DOMAIN'}
    urls = '\n'.join(
        f'https://{domain}/article/{a.name}/' for a in articles if a.name
    )
    if not urls:
        return {'success': 0, 'msg': '无可用链接'}
    return baidu_push_urls(domain, urls)

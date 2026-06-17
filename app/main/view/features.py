"""博客扩展功能路由"""
from datetime import datetime
import json

from flask import Response, current_app, jsonify, render_template, request, url_for
from flask_login import current_user, login_required

from app.ext import db
from app.model import Article, Comment
from app.model.extras import ArticleFavorite, UserNotification
from app.util import build_template_path
from app.util.notify import notify_if
from app.util.publish_tasks import push_article_urls
from .. import main as main_bp


@main_bp.route('/feed.xml')
def rss_feed_xml():
    """RSS XML 源（供阅读器订阅）"""
    articles = Article.query.filter(
        Article.state == 1, Article.deleted == 0
    ).order_by(Article.publish_time.desc()).limit(30).all()
    xml = render_template(
        build_template_path('rss.xml'),
        articles=articles,
        site_title=current_app.config.get('H3BLOG_TITLE', '佳伟笔记'),
        site_url=request.url_root.rstrip('/'),
        build_date=datetime.now().strftime('%a, %d %b %Y %H:%M:%S +0800'),
    )
    return Response(xml, mimetype='application/rss+xml; charset=utf-8')


@main_bp.route('/rss/')
def rss_feed_page():
    """RSS 订阅说明页（浏览器友好）"""
    articles = Article.query.filter(
        Article.state == 1, Article.deleted == 0
    ).order_by(Article.publish_time.desc()).limit(30).all()
    return render_template(
        build_template_path('rss.html'),
        articles=articles,
        site_title=current_app.config.get('H3BLOG_TITLE', '佳伟笔记'),
        feed_url=request.url_root.rstrip('/') + '/feed.xml',
    )


@main_bp.post('/article/<int:article_id>/favorite/')
@login_required
def article_favorite(article_id):
    article = Article.query.filter(
        Article.id == article_id, Article.deleted == 0
    ).first()
    if not article:
        return jsonify(code=0, msg='文章不存在')
    fav = ArticleFavorite.query.filter_by(
        user_id=current_user.id, article_id=article_id
    ).first()
    if fav:
        db.session.delete(fav)
        article.like_count = max(0, (article.like_count or 0) - 1)
        db.session.commit()
        return jsonify(code=1, msg='已取消收藏', favorited=False, count=article.like_count)
    db.session.add(ArticleFavorite(user_id=current_user.id, article_id=article_id))
    article.like_count = (article.like_count or 0) + 1
    notify_if(
        article.create_by,
        '文章被收藏',
        f'{current_user.username} 收藏了《{article.title}》',
        url_for('main.article', name=article.name) if article.name else f'/article/{article.id}/',
        actor_id=current_user.id,
    )
    db.session.commit()
    return jsonify(code=1, msg='收藏成功', favorited=True, count=article.like_count)


@main_bp.get('/article/<int:article_id>/favorite/status/')
def article_favorite_status(article_id):
    favorited = False
    if current_user.is_authenticated:
        favorited = ArticleFavorite.query.filter_by(
            user_id=current_user.id, article_id=article_id
        ).first() is not None
    article = Article.query.get(article_id)
    return jsonify(
        code=1,
        favorited=favorited,
        count=article.like_count if article else 0,
    )


@main_bp.get('/notifications/')
@login_required
def notifications():
    items = UserNotification.query.filter_by(
        user_id=current_user.id
    ).order_by(UserNotification.id.desc()).limit(50).all()
    unread = UserNotification.query.filter_by(
        user_id=current_user.id, is_read=0
    ).count()
    return jsonify(code=1, unread=unread, items=[
        {
            'id': n.id,
            'title': n.title,
            'content': n.content,
            'link': n.link,
            'is_read': n.is_read,
            'ctime': n.ctime.strftime('%Y-%m-%d %H:%M') if n.ctime else '',
        }
        for n in items
    ])


@main_bp.post('/notifications/read/')
@login_required
def notifications_read():
    nid = request.json.get('id') if request.is_json else request.form.get('id')
    if nid:
        n = UserNotification.query.filter_by(id=int(nid), user_id=current_user.id).first()
        if n:
            n.is_read = 1
    else:
        UserNotification.query.filter_by(user_id=current_user.id, is_read=0).update({'is_read': 1})
    db.session.commit()
    return jsonify(code=1, msg='ok')


@main_bp.post('/admin-hook/baidu-push/')
@login_required
def baidu_push_hook():
    """后台触发百度推送（需管理员）"""
    if not current_user.is_authenticated or not getattr(current_user, 'is_admin', lambda: False)():
        return jsonify(code=0, msg='无权限')
    limit = request.json.get('limit', 20) if request.is_json else 20
    articles = Article.query.filter(
        Article.state == 1, Article.deleted == 0
    ).order_by(Article.publish_time.desc()).limit(int(limit)).all()
    result = push_article_urls(articles)
    return jsonify(code=1, data=result)

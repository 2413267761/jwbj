"""用户投稿"""
from datetime import datetime

from flask import render_template, request, redirect, url_for
from flask_login import current_user, login_required

from app.ext import db
from app.model import Article, Category, Tag
from app.util import build_template_path, get_short_id, upload
from app.util.ajax_result import R
from app.util.config_util import config_bool
from app.util.deepseek import check_rate_limit
from .. import main as main_bp

MAX_TITLE = 120
MAX_SUMMARY = 300
MAX_CONTENT = 50000


def _submit_enabled() -> bool:
    return config_bool('H3BLOG_ARTICLE_SUBMIT', True)


def _categories():
    return Category.query.filter(
        Category.deleted == 0,
        Category.visible == 1,
        Category.tpl_mold == 'list',
    ).order_by(Category.order_num.asc()).all()


@main_bp.route('/submit/')
@login_required
def submit_page():
    if not _submit_enabled():
        return render_template(build_template_path('submit.html'), submit_enabled=False)
    return render_template(
        build_template_path('submit.html'),
        submit_enabled=True,
        categories=_categories(),
    )


@main_bp.route('/submit/mine/')
@login_required
def submit_mine():
    if not _submit_enabled():
        return redirect(url_for('main.index'))
    items = Article.query.filter(
        Article.deleted == 0,
        Article.is_submission == 1,
        Article.create_by == current_user.id,
    ).order_by(Article.id.desc()).limit(50).all()
    return render_template(
        build_template_path('submit_mine.html'),
        items=items,
    )


@main_bp.route('/submit/upload/', methods=['POST'])
@login_required
def submit_upload():
    if not _submit_enabled():
        return R.error(msg='投稿功能未开启')
    try:
        url = upload('file', 'submission')
        return R.success({'url': url})
    except Exception:
        return R.error(msg='上传失败')


@main_bp.route('/submit/', methods=['POST'])
@login_required
def submit_create():
    if not _submit_enabled():
        return R.error(msg='投稿功能未开启')
    if not check_rate_limit('article_submit', max_calls=10, window=86400):
        return R.error(msg='今日投稿次数已达上限，请明天再试')

    data = request.get_json(silent=True) or {}
    title = (data.get('title') or '').strip()
    content = (data.get('content') or '').strip()
    summary = (data.get('summary') or '').strip()
    category_id = data.get('category_id')
    tags_raw = (data.get('tags') or '').strip()
    thumbnail = (data.get('thumbnail') or '').strip()

    if not title:
        return R.error(msg='请填写标题')
    if len(title) > MAX_TITLE:
        return R.error(msg=f'标题不超过 {MAX_TITLE} 字')
    if not content:
        return R.error(msg='请填写正文')
    if len(content) > MAX_CONTENT:
        return R.error(msg='正文过长')
    if len(summary) > MAX_SUMMARY:
        return R.error(msg=f'摘要不超过 {MAX_SUMMARY} 字')

    category = Category.query.filter(
        Category.id == category_id,
        Category.deleted == 0,
        Category.visible == 1,
        Category.tpl_mold == 'list',
    ).first()
    if not category:
        return R.error(msg='请选择有效分类')

    dup = Article.query.filter(
        Article.is_submission == 1,
        Article.create_by == current_user.id,
        Article.deleted == 0,
        Article.title == title,
        Article.content == content,
    ).first()
    if dup:
        return R.error(msg='该文章已提交过，请勿重复投稿')

    moderate = config_bool('H3BLOG_ARTICLE_SUBMIT_MODERATE', True)
    author_name = (getattr(current_user, 'nickname', '') or current_user.username or '').strip()

    article = Article(
        title=title,
        name=get_short_id(),
        editor='markdown',
        content=content,
        summary=summary,
        thumbnail=thumbnail,
        category_id=category.id,
        author=author_name,
        create_by=current_user.id,
        state=0 if moderate else 1,
        is_submission=1,
        review_status=0 if moderate else 1,
        h_role=0,
        h_content='',
    )
    article.content_html, article.toc = article.md_convert()
    if not moderate:
        article.publish_time = datetime.now()

    db.session.add(article)
    db.session.commit()
    if not article.name:
        article.name = str(article.id)
        db.session.commit()

    if tags_raw:
        for tag_name in tags_raw.split(','):
            tag_name = tag_name.strip()
            if not tag_name:
                continue
            t = Tag.add(tag_name)
            if t not in article.tags:
                article.tags.append(t)
        db.session.commit()

    if moderate:
        return R.success(
            msg='投稿已提交，审核通过后将发布',
            data={'redirect': url_for('main.submit_mine', submitted=1)},
        )
    return R.success(
        msg='文章已发布',
        data={
            'url': url_for('main.article', name=article.name),
            'redirect': url_for('main.submit_mine', submitted=1),
        },
    )

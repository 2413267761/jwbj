import markdown
from flask import current_app, jsonify, request
from flask_login import current_user, login_required

from app.ext import db
from app.main.forms import CommentForm
from app.model import Article, Comment
from .. import main as main_bp


def _comment_enabled():
    v = current_app.config.get('H3BLOG_COMMENT', False)
    return v is True or str(v).lower() in ('1', 'true', 'yes')


def _markdown_to_html(text):
    return markdown.markdown(text, extensions=['markdown.extensions.extra'])


@main_bp.route('/comment/add/', methods=['POST'])
@login_required
def comment_add():
    if not _comment_enabled():
        return jsonify(code=0, msg='评论功能未开启')

    form = CommentForm(data=request.form)
    if not form.validate():
        return jsonify(code=0, msg='参数错误')

    article_id = form.article_id.data
    reply_id = form.reply_id.data or 0
    content_md = (form.content.data or '').strip()

    if not content_md:
        return jsonify(code=0, msg='评论内容不能为空')
    if len(content_md) > 1048:
        return jsonify(code=0, msg='评论内容过长')

    article = Article.query.filter(
        Article.id == article_id, Article.deleted == 0, Article.state == 1
    ).first()
    if article is None:
        return jsonify(code=0, msg='文章不存在')

    parent_reply_id = None
    if reply_id:
        parent = Comment.query.filter(
            Comment.id == reply_id, Comment.article_id == article_id
        ).first()
        if parent is None:
            return jsonify(code=0, msg='回复的评论不存在')
        parent_reply_id = reply_id

    content_html = _markdown_to_html(content_md)
    if len(content_html) > 1024:
        return jsonify(code=0, msg='评论内容过长，请精简后再提交')

    comment = Comment(
        user_id=current_user.id,
        article_id=article_id,
        content=content_html,
        reply_id=parent_reply_id,
    )
    db.session.add(comment)
    article.comment_num = (article.comment_num or 0) + 1
    db.session.commit()

    return jsonify(code=1, id='#com-{}'.format(comment.id))

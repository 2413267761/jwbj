import markdown

from flask import current_app, jsonify, request

from flask_login import current_user, login_required



from app.ext import db

from app.main.forms import CommentForm

from app.model import Article, Comment

from app.util.config_util import config_bool

from app.util.sanitize import markdown_to_safe_html
from app.util.notify import notify_if
from .. import main as main_bp





def _comment_moderate() -> bool:

    return config_bool('H3BLOG_COMMENT_MODERATE')





def _approved_comments(article):

    q = article.comments.filter_by(reply_id=None)

    if hasattr(Comment, 'status'):

        q = q.filter(Comment.status == 1)

    return q





@main_bp.route('/comment/add/', methods=['POST'])

@login_required

def comment_add():

    if not config_bool('H3BLOG_COMMENT'):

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

    parent_user_id = None

    if reply_id:

        parent = Comment.query.filter(

            Comment.id == reply_id, Comment.article_id == article_id

        ).first()

        if parent is None:

            return jsonify(code=0, msg='回复的评论不存在')

        parent_reply_id = reply_id

        parent_user_id = parent.user_id



    content_html = markdown_to_safe_html(content_md)

    if len(content_html) > 1024:

        return jsonify(code=0, msg='评论内容过长，请精简后再提交')



    moderate = _comment_moderate()

    comment = Comment(

        user_id=current_user.id,

        article_id=article_id,

        content=content_html,

        reply_id=parent_reply_id,

        status=0 if moderate else 1,

    )

    db.session.add(comment)

    if not moderate:

        article.comment_num = (article.comment_num or 0) + 1

    db.session.commit()



    actor = current_user.id
    article_link = f'/article/{article.name}/#com-{comment.id}'

    if parent_user_id and parent_user_id != actor:
        notify_if(
            parent_user_id,
            '评论回复',
            f'{current_user.username} 回复了你的评论',
            article_link,
            actor_id=actor,
        )
    elif not parent_user_id and not moderate and article.create_by:
        notify_if(
            article.create_by,
            '新评论',
            f'{current_user.username} 评论了你的文章《{article.title}》',
            article_link,
            actor_id=actor,
        )

    if parent_user_id or (not parent_user_id and not moderate and article.create_by):
        db.session.commit()

    from app.util.enhance_services import add_points, sync_hashtags_from_text
    from app.util.notify import notify_mentions
    if not moderate:
        add_points(current_user.id, 2, 'comment', 'article', article_id, '发表评论')
        sync_hashtags_from_text(content_md, 'article', article_id)
        notify_mentions(content_md, current_user.id, '有人在评论中提到了你', article_link)
        db.session.commit()

    if moderate:

        return jsonify(code=1, id='#com-{}'.format(comment.id), msg='评论已提交，审核通过后将显示')

    return jsonify(code=1, id='#com-{}'.format(comment.id))



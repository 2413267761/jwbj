from flask import render_template, request, jsonify, Blueprint
from flask_login.utils import login_required

from app.util.permission import admin_perm
from app.util import R
from app.util.model import query_model
from app.ext import db

from app.admin.views.cms import cms_bp
from app.model import Comment, Article, Member
from app.util.notify import notify_if

bp = Blueprint('comment', __name__)
cms_bp.register_blueprint(bp, url_prefix='/comment')
tpl_prefix = 'admin/cms/comment/'
model_name = '评论管理'


def _strip_html(text: str, limit: int = 80) -> str:
    import re
    text = re.sub(r'<[^>]+>', '', text or '')
    text = text.replace('\n', ' ').strip()
    return text if len(text) <= limit else text[:limit] + '…'


@bp.route('/', methods=['GET'])
@login_required
@admin_perm(model_name, '查看列表', permission='cms:comment:view')
def index():
    return render_template(tpl_prefix + 'list.html')


@bp.route('/list', methods=['GET', 'POST'])
@login_required
@admin_perm(model_name, '获取列表数据', permission='cms:comment:view')
def list():
    return jsonify(query_model(Comment, search_query, need_delete=False))


def search_query(query):
    value = request.values.get('article_id', '').strip()
    if value:
        query = query.filter(Comment.article_id == int(value))
    value = request.values.get('username', '').strip()
    if value:
        user_ids = [u.id for u in Member.query.filter(Member.username.like(f'%{value}%')).all()]
        if user_ids:
            query = query.filter(Comment.user_id.in_(user_ids))
        else:
            query = query.filter(Comment.id == -1)
    return query.order_by(Comment.id.desc())


@bp.route('/remove', methods=['GET', 'POST'])
@login_required
@admin_perm(model_name, '删除', permission='cms:comment:remove')
def remove():
    ids = request.values.get('ids', type=str)
    if not ids:
        return R.error(msg='请选择要删除的评论')
    id_list = [int(i) for i in ids.split(',') if i.strip()]
    comments = Comment.query.filter(Comment.id.in_(id_list)).all()
    article_ids = {c.article_id for c in comments}
    Comment.query.filter(Comment.id.in_(id_list)).delete(synchronize_session=False)
    for aid in article_ids:
        article = Article.query.get(aid)
        if article:
            article.comment_num = Comment.query.filter(
                Comment.article_id == aid,
                Comment.status == 1,
            ).count()
    db.session.commit()
    return R.success()


@bp.route('/approve', methods=['POST'])
@login_required
@admin_perm(model_name, '审核', permission='cms:comment:edit')
def approve():
    ids = request.values.get('ids', '') or (request.json or {}).get('ids', '')
    if not ids:
        return R.error(msg='请选择评论')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    comments = Comment.query.filter(Comment.id.in_(id_list)).all()
    from flask import url_for
    for c in comments:
        was_pending = getattr(c, 'status', 1) != 1
        if was_pending:
            c.status = 1
            article = Article.query.get(c.article_id)
            if article:
                link = url_for('main.article', name=article.name) + f'#com-{c.id}' if article.name else '/'
                notify_if(c.user_id, '评论已通过', f'你在《{article.title}》下的评论已通过审核', link)
                if not c.reply_id and article.create_by:
                    notify_if(
                        article.create_by,
                        '新评论',
                        f'有人评论了你的文章《{article.title}》',
                        link,
                        actor_id=c.user_id,
                    )
    db.session.commit()
    article_ids = {c.article_id for c in comments}
    for aid in article_ids:
        article = Article.query.get(aid)
        if article:
            article.comment_num = Comment.query.filter(
                Comment.article_id == aid, Comment.status == 1,
            ).count()
    db.session.commit()
    return R.success(msg='已通过')


@bp.route('/reject', methods=['POST'])
@login_required
@admin_perm(model_name, '审核', permission='cms:comment:edit')
def reject():
    ids = request.values.get('ids', '') or (request.json or {}).get('ids', '')
    if not ids:
        return R.error(msg='请选择评论')
    id_list = [int(i) for i in str(ids).split(',') if i.strip()]
    comments = Comment.query.filter(Comment.id.in_(id_list)).all()
    for c in comments:
        if getattr(c, 'status', 1) != 2:
            article = Article.query.get(c.article_id)
            title = article.title if article else '文章'
            notify_if(c.user_id, '评论未通过', f'你在《{title}》下的评论未通过审核')
    Comment.query.filter(Comment.id.in_(id_list)).update({'status': 2}, synchronize_session=False)
    db.session.commit()
    return R.success(msg='已拒绝')


@bp.route('/ai_reply', methods=['POST'])
@login_required
@admin_perm(model_name, 'AI回复', permission='cms:comment:edit')
def ai_reply():
    from app.util.deepseek import chat_with_system, is_configured, check_rate_limit

    if not is_configured():
        return R.error(msg='未配置 DeepSeek API')
    if not check_rate_limit('admin_comment_ai', max_calls=30):
        return R.error(msg='请求过于频繁')

    cid = request.json.get('id') if request.is_json else request.form.get('id')
    comment = Comment.query.get(int(cid))
    if not comment:
        return R.error(msg='评论不存在')
    article = Article.query.get(comment.article_id)
    import re
    plain = re.sub(r'<[^>]+>', '', comment.content or '')
    ok, reply = chat_with_system(
        f'你是博客作者。文章《{article.title if article else ""}》。为读者评论草拟一条友好专业的回复（80～200字）。',
        plain,
        max_tokens=400,
    )
    if not ok:
        return R.error(msg=reply)
    return R.success({'reply': reply})

from datetime import datetime, timedelta
import json
from flask import render_template, current_app, redirect,g, request,abort, jsonify, send_from_directory
from flask.helpers import url_for
from flask_login import current_user, login_required
from jinja2 import TemplateNotFound
from app.ext import sitemap
from app.model.common import PayLog
from app.model import VipPrice, Member
from app.util.ajax_result import R
from app.util.ali_face_pay import AliFacePay
from app.util.common import get_bing_img_url

from .. import main as main_bp
from app.util import build_template_path
from app.ext import db,csrf
from app.model import Article,Category,Tag
from sqlalchemy import or_

# 仅用于文章详情；栏目列表/关于页等模板不能套用
_ARTICLE_DETAIL_TEMPLATES = frozenset({
    'article.html',
    'subject_detail.html',
    'subject_details.html',
})


def _article_detail_template(category) -> str:
    if category and category.tpl_page in _ARTICLE_DETAIL_TEMPLATES:
        return category.tpl_page
    return 'subject_detail.html'


@main_bp.before_request
def before_request():
    if request.endpoint == 'main.static':
    # if '/css/' in request.path or '/js/' in request.path or '/img/' in request.path:
        return

@main_bp.route('/favicon.ico')
def favicon():
    return main_bp.send_static_file('img/favicon.ico')


@main_bp.route('/uploads/<path:filename>')
@main_bp.route('/admin/uploads/<path:filename>')
def uploaded_file(filename):
    """博客端提供本地上传文件（与后台 /admin/uploads 路径兼容）"""
    return send_from_directory(current_app.config['H3BLOG_UPLOAD_PATH'], filename)


@main_bp.route('/', methods=['GET'])
def index():
    if not current_user.is_authenticated:
        return render_template(build_template_path('welcome.html'))
    return render_template(build_template_path('index.html'))

@main_bp.route('/category/<c>/', methods=['GET', 'POST'])
def category(c):
    """
    文章分类
    """
    cty = Category.query.filter_by(name=c).first()
    if cty is None :
        return abort(404)
    tpl_name = cty.tpl_list
    if cty.tpl_mold == 'single_page':
        tpl_name = cty.tpl_page
    return render_template(build_template_path(tpl_name), category=cty)

@main_bp.route('/article/<name>/', methods=['GET', 'POST'])
def article(name):
    from app.util.blog_features import (
        get_related_articles,
        get_series_articles,
        reading_minutes,
    )

    article = Article.query.filter(Article.name==name,Article.deleted==0).first()
    if article is None:
        abort(404)

    preview_token = request.args.get('token', '')
    is_preview = request.args.get('preview', 'no') == 'yes' or (
        preview_token and preview_token == getattr(article, 'preview_token', '')
    )

    if article.state != 1:
        if not is_preview:
            abort(404)
    else:
        if not is_preview:
            article.vc = article.vc + 1
    db.session.commit()

    if current_user.is_authenticated and not is_preview:
        from app.model.extras import ArticleReadHistory
        row = ArticleReadHistory.query.filter_by(
            user_id=current_user.id, article_id=article.id,
        ).first()
        if row:
            row.last_read_at = datetime.now()
        else:
            db.session.add(ArticleReadHistory(
                user_id=current_user.id, article_id=article.id,
            ))
        db.session.commit()

    category = article.category
    tpl_name = _article_detail_template(category)
    related_articles = get_related_articles(article)
    series_articles = get_series_articles(article)
    mins = reading_minutes(article.content_html or article.content or '')

    ctx = dict(
        article=article,
        category=category,
        related_articles=related_articles,
        series_articles=series_articles,
        reading_minutes=mins,
        is_preview=is_preview,
    )
    try:
        return render_template(build_template_path(tpl_name), **ctx)
    except TemplateNotFound:
        return render_template(build_template_path('article.html'), **ctx)



@main_bp.route('/search', methods=['GET', 'POST'])
def search():
    kw = request.values.get('q', '').strip()
    page = request.args.get('page', 1, type=int)
    sort = request.args.get('sort', 'time')
    category_name = request.args.get('category', '').strip()

    query = Article.query.filter(
        Article.state == 1, Article.deleted == 0,
    )
    if kw:
        query = query.filter(or_(
            Article.title.like(f'%{kw}%'),
            Article.summary.like(f'%{kw}%'),
            Article.content_html.like(f'%{kw}%'),
        ))
    if category_name:
        cat = Category.query.filter_by(name=category_name, deleted=0).first()
        if cat:
            query = query.filter(Article.category_id.in_(cat._children_ids()))
    if sort == 'views':
        query = query.order_by(Article.vc.desc(), Article.publish_time.desc())
    else:
        query = query.order_by(Article.publish_time.desc())

    pagelist = query.paginate(
        page=page,
        per_page=current_app.config['H3BLOG_POST_PER_PAGE'],
        error_out=False,
    )
    ai_search_tip = None
    if page == 1 and kw:
        from .ai_chat import enhance_search_tip
        ai_search_tip = enhance_search_tip(kw)
    categories = Category.query.filter(
        Category.deleted == 0, Category.visible == 1, Category.parent_id == None,
    ).order_by(Category.order_num.asc()).all()
    return render_template(
        build_template_path('search_result.html'),
        pagelist=pagelist,
        ai_search_tip=ai_search_tip,
        kw=kw,
        sort=sort,
        category_name=category_name,
        categories=categories,
    )


@main_bp.route('/tag/<t>/', methods=['GET'])
def tag(t):
    page = request.args.get('page', 1, type=int)
    tag = Tag.query.filter(Tag.code == t).first()
    if tag is None:
        return abort(404)
    articles = tag.articles.filter(Article.state == 1, Article.deleted==0).\
        order_by(Article.sn.desc(),Article.publish_time.desc()). \
        paginate(page=page, per_page=current_app.config['H3BLOG_POST_PER_PAGE'], error_out=False)
    return render_template(build_template_path('tag.html'), articles=articles, tag=tag,orderby='time')


@main_bp.route('/subject', methods=['GET'])
def subject():
    categorys = Category.query.filter(
        Category.deleted == 0, Category.visible == 1, Category.parent_id == None
    ).order_by(Category.order_num.asc()).all()
    return render_template(
        build_template_path('subject.html'),
        categorys=categorys,
    )

@main_bp.route('/archives/')
def archives():
    articles = Article.query.filter(Article.state == 1, Article.deleted == 0).order_by(Article.publish_time.desc()).all()
    groups = {}
    for a in articles:
        dt = a.publish_time or a.ctime
        key = dt.strftime('%Y年%m月')
        groups.setdefault(key, []).append(a)
    class TimeGroup:
        def __init__(self, name, articles):
            self.name = name
            self.articles = articles
    time_tag = [TimeGroup(k, v) for k, v in groups.items()]
    return render_template(build_template_path('archives.html'), time_tag=time_tag)

@main_bp.route('/health')
def health():
    status = {'status': 'ok', 'app': current_app.config.get('H3BLOG_TITLE', 'h3blog')}
    try:
        from app.util.deepseek import _get_redis
        r = _get_redis()
        status['redis'] = 'ok' if r else 'unavailable'
    except Exception:
        status['redis'] = 'unavailable'
    return jsonify(status)

@main_bp.route('/tags/')
def tags_page():
    tags = Tag.query.filter(Tag.deleted == 0).all()
    return render_template(build_template_path('tags.html'), tags=tags)

@sitemap.register_generator
def site_map():
    """
    sitemap生成
    """
    import datetime
    now = datetime.datetime.now()
    now_str = now.strftime('%Y-%m-%dT%H:%M:%S')

    yield 'main.index', {}, now_str, 'daily', 1.0
    yield 'main.archives', {}, now_str, 'weekly', 0.8
    yield 'main.tags_page', {}, now_str, 'weekly', 0.7
    yield 'main.subject', {}, now_str, 'weekly', 0.8

    for category in Category.query.filter(Category.deleted == 0).all():
        yield 'main.category', {'c': category.name}, now_str, 'weekly', 0.9

    for tag in Tag.query.filter(Tag.deleted == 0).all():
        yield 'main.tag', {'t': tag.code}, now_str, 'weekly', 0.6

    for a in Article.query.filter(Article.state == 1, Article.deleted == 0).all():
        yield 'main.article', {'name': a.name}

    if current_app.config.get('H3BLOG_DEBATE'):
        from app.model.extras import DebateTopic
        for t in DebateTopic.query.filter(DebateTopic.deleted == 0, DebateTopic.state == 1).all():
            yield 'main.debate_detail', {'topic_id': t.id}

    if current_app.config.get('H3BLOG_LIFE_SHARE'):
        from app.model.extras import LifeShare
        for item in LifeShare.query.filter(LifeShare.deleted == 0, LifeShare.state == 1).all():
            yield 'main.life_detail', {'item_id': item.id}

    if current_app.config.get('H3BLOG_SHORT_VIDEO'):
        yield 'main.shorts_feed', {}, now_str, 'daily', 0.7

    yield 'main.games.index', {}, now_str, 'weekly', 0.6


@main_bp.route('/robots.txt')
def robots():
    return current_app.config['H3BLOG_ROBOTS']

@main_bp.post('/article/pay/')
@login_required
def vip_pay():
    """
    文章付费
    """
    pay_amount = request.form.get("price",type=float)
    print(pay_amount)
    article_id = request.form.get("article_id", type=int)
    article = Article.query.get(article_id)
    out_trade_no = AliFacePay.gen_trade_no(pre_string='atc' +  str(current_user.id))
    log = PayLog()
    log.pay_type = '支付宝当面付'
    log.action_type = '文章付费'
    log.order_no = out_trade_no
    log.subject = article.title
    log.total_fee = pay_amount
    log.ref_id = article_id
    log.state = 0

    db.session.add(log)
    db.session.commit()
    sendbox_debug = current_app.config.get('ALIPAY_SENDBOX_DEBUG','FALSE').upper() == 'TRUE'
    pay = AliFacePay(
        app_id=current_app.config.get('ALIPAY_APPID'),
        app_private_key= current_app.config.get('ALIPAY_PRIVATE_KEY'),
        alipay_public_key= current_app.config.get('ALIPAY_PUBLIC_KEY'),
        notify_url= current_app.config.get('ALIPAY_NOTIFY_URL'),
        sandbox_debug=sendbox_debug,
    )
    qrcode_url = pay.precreate(out_trade_no, pay_amount,'文章付费')
    result = {
        'out_trade_no': out_trade_no,
        'qrcode_url': qrcode_url,
    }
    return R.success(result)

@main_bp.post('/is_pay/')
@login_required
def is_pay():
    """
    查看是否支付成功
    """
    order_no = request.form.get('order_no','')
    log = PayLog.query.filter(PayLog.order_no == order_no).first()
    if log and log.state == 1:
        return R.success(True,msg='支付成功')
    return R.error(False,msg='未支付')

@main_bp.route('/alipay_nofity', methods=['POST'])
@csrf.exempt
def alipay_nofity():
    data = request.form.to_dict()
    print(data)
    sendbox_debug = current_app.config.get('ALIPAY_SENDBOX_DEBUG','FALSE').upper() == 'TRUE'
    pay = AliFacePay(
        app_id=current_app.config.get('ALIPAY_APPID'),
        app_private_key= current_app.config.get('ALIPAY_PRIVATE_KEY'),
        alipay_public_key= current_app.config.get('ALIPAY_PUBLIC_KEY'),
        notify_url= current_app.config.get('ALIPAY_NOTIFY_URL'),
        sandbox_debug=sendbox_debug,
    )
    if pay.verify_params_sign(data):
        trade_status = data['trade_status']
        if trade_status == 'TRADE_SUCCESS':
            order_no = data['out_trade_no']
            log = PayLog.query.filter(PayLog.order_no == order_no).first()
            if log:
                log.state = 1
                log.return_code = trade_status
                log.return_data = json.dumps(data)
                log.return_time = datetime.now()
                log.trade_no = data['trade_no']

                if log.action_type == '开通VIP':
                    vipprice = VipPrice.query.get(log.ref_id)
                    days = int(vipprice.days)
                    member = Member.query.get(log.create_by)
                    if member.user_type == 'vip':
                        if member.vip_deadline and member.vip_deadline > datetime.now():
                            member.vip_deadline = member.vip_deadline + timedelta(days=days)
                        else:
                            member.vip_deadline = datetime.now() + timedelta(days=days)
                    else:
                        member.user_type = 'vip'
                        member.vip_deadline = datetime.now() + timedelta(days=days)
            pass
        return 'success'

    print('验证签名失败')
    return '404'




@main_bp.route('/bing_bg')
def bing_bg():
    '''
    获取背景地址
    '''
    return redirect(get_bing_img_url())
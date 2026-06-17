"""功能扩展路由：阅读进度、用户主页、话题、优惠券、PWA、OpenAPI 等。"""
import json
import os
import shutil
from datetime import datetime

from flask import (
    Response, current_app, jsonify, redirect, render_template, request, send_from_directory, url_for,
)
from flask_login import current_user, login_required

from app.ext import db
from app.model import Article, Category, Member, Tag
from app.model.enhance import Coupon, Hashtag, HashtagLink, CategoryBundle
from app.model.extras import ArticleFavorite, ArticleReadHistory, DebateTopic, LifeShare, ShortVideo
from app.util import build_template_path
from app.util.enhance_services import (
    autosave_editor,
    ensure_referral_code,
    get_continue_reading,
    get_vip_auto_renew,
    load_autosave,
    redeem_coupon,
    save_reading_progress,
    subscribe_category_email,
    sync_hashtags_from_text,
    toggle_debate_vote,
    toggle_vip_auto_renew,
    user_purchased_bundle,
)
from app.util.notify import notify_mentions
from .. import main as main_bp


@main_bp.route('/feed/category/<name>.xml')
def rss_category_feed(name):
    cat = Category.query.filter_by(name=name, deleted=0).first()
    if not cat:
        return Response('Not Found', status=404)
    articles = Article.query.filter(
        Article.state == 1, Article.deleted == 0,
        Article.category_id.in_(cat._children_ids()),
    ).order_by(Article.publish_time.desc()).limit(30).all()
    xml = render_template(
        build_template_path('rss.xml'),
        articles=articles,
        site_title=f'{current_app.config.get("H3BLOG_TITLE")} - {cat.title}',
        site_url=request.url_root.rstrip('/'),
        build_date=datetime.now().strftime('%a, %d %b %Y %H:%M:%S +0800'),
    )
    return Response(xml, mimetype='application/rss+xml; charset=utf-8')


@main_bp.post('/api/reading/progress/')
@login_required
def api_reading_progress():
    data = request.get_json(silent=True) or {}
    article_id = int(data.get('article_id') or 0)
    progress = int(data.get('progress_pct') or 0)
    if not article_id:
        return jsonify(code=0, msg='参数错误')
    save_reading_progress(current_user.id, article_id, progress)
    db.session.commit()
    return jsonify(code=1)


@main_bp.get('/api/continue-reading/')
def api_continue_reading():
    if not current_user.is_authenticated:
        return jsonify(code=1, items=[])
    items = []
    for row in get_continue_reading(current_user.id, 8):
        a = row['article']
        items.append({
            'title': a.title,
            'url': url_for('main.article', name=a.name),
            'progress': row['progress'],
        })
    return jsonify(code=1, items=items)


@main_bp.route('/u/<username>/')
def user_profile(username):
    member = Member.query.filter(Member.username == username, Member.deleted == 0).first()
    if not member:
        return redirect(url_for('main.index'))
    articles = Article.query.filter(
        Article.create_by == member.id, Article.state == 1, Article.deleted == 0,
    ).order_by(Article.publish_time.desc()).limit(20).all()
    fav_count = ArticleFavorite.query.filter_by(user_id=member.id).count()
    return render_template(
        build_template_path('user_profile.html'),
        profile_user=member,
        articles=articles,
        fav_count=fav_count,
        level=member.level or 1,
        points=member.points or 0,
    )


@main_bp.route('/topic/<slug>/')
def topic_page(slug):
    tag = Hashtag.query.filter_by(slug=slug).first()
    if not tag:
        return redirect(url_for('main.index'))
    links = HashtagLink.query.filter_by(hashtag_id=tag.id).order_by(HashtagLink.id.desc()).limit(50).all()
    articles, lives, videos = [], [], []
    for lk in links:
        if lk.target_type == 'article':
            a = Article.query.filter(Article.id == lk.target_id, Article.deleted == 0, Article.state == 1).first()
            if a:
                articles.append(a)
        elif lk.target_type == 'life':
            x = LifeShare.query.filter(LifeShare.id == lk.target_id, LifeShare.deleted == 0, LifeShare.state == 1).first()
            if x:
                lives.append(x)
        elif lk.target_type == 'short':
            x = ShortVideo.query.filter(ShortVideo.id == lk.target_id, ShortVideo.deleted == 0, ShortVideo.state == 1).first()
            if x:
                videos.append(x)
    return render_template(
        build_template_path('topic.html'),
        topic=tag,
        articles=articles,
        lives=lives,
        videos=videos,
    )


@main_bp.route('/learning-path/<category_name>/')
def learning_path(category_name):
    cat = Category.query.filter_by(name=category_name, deleted=0).first()
    if not cat:
        return redirect(url_for('main.index'))
    articles = Article.query.filter(
        Article.category_id.in_(cat._children_ids()),
        Article.state == 1, Article.deleted == 0,
    ).order_by(Article.series_index.asc(), Article.publish_time.asc()).all()
    series = {}
    for a in articles:
        key = a.series_title or cat.title
        series.setdefault(key, []).append(a)
    return render_template(
        build_template_path('learning_path.html'),
        category=cat,
        series=series,
        articles=articles,
    )


@main_bp.post('/debate/reply/<int:reply_id>/vote/')
@login_required
def debate_reply_vote(reply_id):
    voted, count = toggle_debate_vote(current_user.id, reply_id)
    db.session.commit()
    return jsonify(code=1, voted=voted, count=count)


@main_bp.post('/api/coupon/redeem/')
@login_required
def api_coupon_redeem():
    code = (request.get_json(silent=True) or {}).get('code', '')
    ok, msg = redeem_coupon(current_user.id, code)
    if ok:
        db.session.commit()
        return jsonify(code=1, msg=msg)
    return jsonify(code=0, msg=msg)


@main_bp.get('/invite/<code>/')
def invite_landing(code):
    return redirect(url_for('main.regist', ref=code))


@main_bp.post('/api/autosave/')
@login_required
def api_autosave():
    data = request.get_json(silent=True) or {}
    scope = (data.get('scope') or 'article')[:40]
    ref_id = int(data.get('ref_id') or 0)
    autosave_editor(
        current_user.id, scope, ref_id,
        data.get('title') or '', data.get('content') or '', data.get('payload'),
    )
    db.session.commit()
    return jsonify(code=1)


@main_bp.get('/api/autosave/')
@login_required
def api_autosave_load():
    scope = request.args.get('scope', 'article')
    ref_id = int(request.args.get('ref_id') or 0)
    row = load_autosave(current_user.id, scope, ref_id)
    if not row:
        return jsonify(code=1, data=None)
    return jsonify(code=1, data={
        'title': row.title,
        'content': row.content,
        'payload': json.loads(row.payload or '{}'),
        'utime': row.utime.isoformat() if row.utime else '',
    })


@main_bp.post('/api/category/<int:category_id>/subscribe/')
def api_category_subscribe(category_id):
    email = (request.get_json(silent=True) or {}).get('email') or request.form.get('email')
    token = subscribe_category_email(email, category_id)
    if not token:
        return jsonify(code=0, msg='邮箱无效')
    db.session.commit()
    return jsonify(code=1, msg='订阅成功', token=token)


@main_bp.post('/api/preferences/')
@login_required
def api_preferences():
    data = request.get_json(silent=True) or {}
    if 'email_notify' in data:
        current_user.email_notify = 1 if data.get('email_notify') else 0
    if 'locale' in data and data['locale'] in ('zh', 'en'):
        current_user.locale = data['locale']
    if 'font_scale' in data:
        current_user.font_scale = max(80, min(140, int(data['font_scale'])))
    db.session.commit()
    return jsonify(code=1)


@main_bp.get('/account/referral/')
@login_required
def account_referral():
    code = ensure_referral_code(current_user)
    db.session.commit()
    invite_url = url_for('main.invite_landing', code=code, _external=True)
    return render_template(
        build_template_path('account/referral.html'),
        referral_code=code,
        invite_url=invite_url,
    )


@main_bp.get('/set-locale/<lang>/')
def set_locale(lang):
    from flask import make_response, session
    lang = lang if lang in ('zh', 'en') else 'zh'
    session['locale'] = lang
    if current_user.is_authenticated:
        current_user.locale = lang
        db.session.commit()
    resp = make_response(redirect(request.referrer or url_for('main.index')))
    resp.set_cookie('bp_locale', lang, max_age=86400 * 365)
    return resp


@main_bp.get('/bundle/<int:bundle_id>/')
def bundle_detail(bundle_id):
    bundle = CategoryBundle.query.filter(
        CategoryBundle.id == bundle_id, CategoryBundle.deleted == 0, CategoryBundle.state == 1,
    ).first_or_404()
    cat = Category.query.get(bundle.category_id) if bundle.category_id else None
    article_ids = bundle.article_id_list()
    articles = []
    if article_ids:
        articles = Article.query.filter(
            Article.id.in_(article_ids), Article.deleted == 0, Article.state == 1,
        ).all()
        order = {aid: i for i, aid in enumerate(article_ids)}
        articles.sort(key=lambda a: order.get(a.id, 999))
    purchased = current_user.is_authenticated and user_purchased_bundle(current_user.id, bundle.id)
    return render_template(
        build_template_path('bundle_detail.html'),
        bundle=bundle,
        category=cat,
        articles=articles,
        purchased=purchased,
    )


@main_bp.post('/bundle/<int:bundle_id>/pay/')
@login_required
def bundle_pay(bundle_id):
    from app.model import PayLog
    from app.util.ali_face_pay import AliFacePay

    bundle = CategoryBundle.query.filter(
        CategoryBundle.id == bundle_id, CategoryBundle.deleted == 0, CategoryBundle.state == 1,
    ).first()
    if not bundle:
        return jsonify(code=0, msg='专题不存在')
    if user_purchased_bundle(current_user.id, bundle.id):
        return jsonify(code=0, msg='您已购买该专题')
    pay_amount = float(bundle.price or 0)
    if pay_amount <= 0:
        return jsonify(code=0, msg='该专题暂不支持购买')
    out_trade_no = AliFacePay.gen_trade_no(pre_string='bdl' + str(current_user.id))
    log = PayLog()
    log.pay_type = '支付宝当面付'
    log.action_type = '专题打包'
    log.order_no = out_trade_no
    log.subject = bundle.title or '专题打包'
    log.total_fee = pay_amount
    log.ref_id = bundle.id
    log.state = 0
    db.session.add(log)
    db.session.commit()
    sendbox_debug = current_app.config.get('ALIPAY_SENDBOX_DEBUG', 'FALSE').upper() == 'TRUE'
    pay = AliFacePay(
        app_id=current_app.config.get('ALIPAY_APPID'),
        app_private_key=current_app.config.get('ALIPAY_PRIVATE_KEY'),
        alipay_public_key=current_app.config.get('ALIPAY_PUBLIC_KEY'),
        notify_url=current_app.config.get('ALIPAY_NOTIFY_URL'),
        sandbox_debug=sendbox_debug,
    )
    qrcode_url = pay.precreate(out_trade_no, pay_amount, log.subject)
    return jsonify(code=1, data={'out_trade_no': out_trade_no, 'qrcode_url': qrcode_url})


@main_bp.route('/api/vip-auto-renew/', methods=['GET', 'POST'])
@login_required
def api_vip_auto_renew():
    if request.method == 'GET':
        row = get_vip_auto_renew(current_user.id)
        return jsonify(code=1, enabled=bool(row and row.enabled), vip_price_id=row.vip_price_id if row else 0)
    data = request.get_json(silent=True) or {}
    enabled = bool(data.get('enabled'))
    vip_price_id = int(data.get('vip_price_id') or 0)
    toggle_vip_auto_renew(current_user.id, enabled, vip_price_id)
    db.session.commit()
    return jsonify(code=1, enabled=enabled)


@main_bp.get('/manifest.json')
def pwa_manifest():
    title = current_app.config.get('H3BLOG_TITLE', '佳伟笔记')
    data = {
        'name': title,
        'short_name': title[:12],
        'start_url': '/',
        'display': 'standalone',
        'background_color': '#f5f6fa',
        'theme_color': '#06a7ff',
        'icons': [{
            'src': url_for('main.static', filename='img/favicon.ico'),
            'sizes': '64x64',
            'type': 'image/x-icon',
        }],
    }
    return jsonify(data)


@main_bp.get('/sw.js')
def pwa_service_worker():
    path = os.path.join(current_app.root_path, 'main', 'themes', current_app.config['H3BLOG_TEMPLATE'], 'static', 'js', 'sw.js')
    if os.path.isfile(path):
        return send_from_directory(os.path.dirname(path), 'sw.js', mimetype='application/javascript')
    return Response('// sw not found', mimetype='application/javascript')


@main_bp.get('/api/openapi.json')
def openapi_spec():
    spec = {
        'openapi': '3.0.0',
        'info': {'title': 'H3Blog API', 'version': '1.0.0'},
        'paths': {
            '/api/login': {'post': {'summary': '会员登录'}},
            '/api/regist': {'post': {'summary': '会员注册'}},
            '/api/reading/progress/': {'post': {'summary': '保存阅读进度'}},
            '/api/continue-reading/': {'get': {'summary': '继续阅读列表'}},
            '/api/coupon/redeem/': {'post': {'summary': '兑换优惠券'}},
            '/api/vip-auto-renew/': {'get': {'summary': 'VIP 续费提醒设置'}, 'post': {'summary': '更新 VIP 续费提醒'}},
            '/bundle/{id}/pay/': {'post': {'summary': '购买专题打包'}},
            '/set-locale/{lang}/': {'get': {'summary': '切换语言'}},
            '/api/autosave/': {'get': {'summary': '加载草稿'}, 'post': {'summary': '自动保存'}},
            '/notifications/': {'get': {'summary': '通知列表'}},
        },
    }
    return jsonify(spec)

from datetime import datetime
import re
from flask import flash, render_template, request, session, abort, g, redirect, url_for
from flask_login import login_user, logout_user, login_required, current_user

from app.util.email_util import send_yzm
from app.util.permission import admin_perm
from .. import main as main_bp
from app.util import build_template_path, build_mcode
from app.util import R, request_form_auto_fill
from sqlalchemy.sql import or_
from sqlalchemy.exc import IntegrityError
from app.model import Member, Org
from app.ext import db, cache

def flash_success(msg):
    flash({'success':msg})

def flash_error(msg):
    flash({'error':msg})


def _default_member_org_id():
    org = Org.query.filter(Org.deleted == 0).order_by(Org.id.asc()).first()
    return org.id if org else None


@main_bp.route('/login', methods=['GET', 'POST'])
@admin_perm('登录模块','登录', admin_required=False)
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        username = request.form.get('username','').strip()
        password = request.form.get('password', '').strip()

        user = Member.query.filter(
            or_(Member.username == username, Member.email == username),
            Member.deleted == 0,
        ).first()
        if user is None:
            flash_error('账号或密码错误')
            return render_template(build_template_path('login.html'))
        if user.status == 1:
            flash_error('账号已停用')
            return render_template(build_template_path('login.html'))
        if user.verify_password(password):
            if user.user_type == 'vip' and (user.vip_deadline and user.vip_deadline < datetime.now()):
                user.user_type = 'member'
                db.session.commit()
            flash_success('登录成功')
            login_user(user=user, remember=True)
            next = request.args.get('next',url_for('main.index'))
            if '/login' in next:
                next = url_for('main.index')
            return redirect(next)
        flash_error('账号或密码错误')
        return render_template(build_template_path('login.html'))
    return render_template(build_template_path('login.html'))

@main_bp.route('/login_with_api', methods=['POST'])
@admin_perm('登录模块','登录', admin_required=False)
def login_with_api():
    username = request.form.get('username','').strip()
    password = request.form.get('password', '').strip()

    user = Member.query.filter(
        or_(Member.username == username, Member.email == username),
        Member.deleted == 0,
    ).first()
    if user is None:
        return R.error('账号密码错误')
    if user.verify_password(password):
        if user.user_type == 'vip' and (user.vip_deadline and user.vip_deadline < datetime.now()):
            user.user_type = 'member'
            db.session.commit()
        login_user(user=user, remember=True)
        return R.success('登录成功')
    return R.error('账号密码错误')


_USERNAME_RE = re.compile(r'^[A-Za-z0-9_]{3,32}$')


@main_bp.route('/regist', methods=['GET', 'POST'])
@admin_perm('注册模块','注册', admin_required=False)
def regist():
    """注册"""
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        password2 = request.form.get('password2', '').strip()

        if not _USERNAME_RE.match(username):
            flash_error('账号需为 3-32 位字母、数字或下划线')
            return render_template(build_template_path('regist.html'))
        if len(password) < 6 or len(password) > 64:
            flash_error('密码长度需在 6-64 位之间')
            return render_template(build_template_path('regist.html'))
        if password != password2:
            flash_error('两次输入的密码不一致')
            return render_template(build_template_path('regist.html'))
        if Member.query.filter(Member.username == username, Member.deleted == 0).first():
            flash_error('账号已存在')
            return render_template(build_template_path('regist.html'))

        user = Member()
        user.username = username
        user.password = password
        user.email = None
        user.user_type = 'member'
        user.status = 0
        user.org_id = _default_member_org_id()
        user.avatar = '/cstatics/img/avatar.png'
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash_error('注册失败，请更换账号后重试')
            return render_template(build_template_path('regist.html'))
        from app.util.enhance_services import ensure_referral_code, record_referral
        ref = (request.form.get('ref') or request.args.get('ref') or '').strip().upper()
        if ref:
            inviter = Member.query.filter(Member.referral_code == ref, Member.deleted == 0).first()
            if inviter and inviter.id != user.id:
                record_referral(inviter.id, user.id)
        ensure_referral_code(user)
        db.session.commit()
        login_user(user=user)
        flash_success(f'欢迎{user.username}注册成功')
        return redirect(url_for('main.index'))

    return render_template(build_template_path('regist.html'))


@main_bp.get('/regist/agreement')
def regist_agreement():
    return render_template(build_template_path('agreement.html'))


@main_bp.route('/logout')
def logout():
    next = request.values.get('next',url_for('main.index'))
    logout_user()
    flash_success('账号已退出')
    return redirect(next)


@main_bp.post('/yzm_mcode')
def yzm_mcode():
    email = request.form.get('email', '')
    mcode = build_mcode(6)
    print(mcode)
    send_yzm(email,mcode)
    cache.set(email,mcode, timeout=60*5)
    return R.success(msg='发送成功')

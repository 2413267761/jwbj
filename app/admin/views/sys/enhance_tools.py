"""后台扩展工具：备份、审计、优惠券、任务状态。"""
import os
import shutil
from datetime import datetime

from flask import current_app, flash, redirect, render_template, request, url_for

from app.admin import admin
from app.admin.views.sys import sys_bp
from app.ext import db
from app.model.enhance import AuditEvent, Coupon, CategoryBundle
from app.util.enhance_services import audit_log
from app.util.permission import admin_perm


@sys_bp.route('/enhance/')
@admin_perm('sys:enhance:view', '扩展工具')
def enhance_tools_index():
    audits = AuditEvent.query.order_by(AuditEvent.id.desc()).limit(50).all()
    coupons = Coupon.query.filter(Coupon.deleted == 0).order_by(Coupon.id.desc()).limit(20).all()
    bundles = CategoryBundle.query.filter(CategoryBundle.deleted == 0).order_by(CategoryBundle.id.desc()).limit(20).all()
    tasks = [
        {'name': '定时发布', 'cmd': 'flask publish-scheduled', 'desc': '发布到达发布时间的文章'},
        {'name': '百度推送', 'cmd': 'flask baidu-push', 'desc': '推送最新文章链接到百度'},
        {'name': '扩展同步', 'cmd': 'flask sync-features', 'desc': '同步扩展表结构与菜单'},
        {'name': 'VIP 续费提醒', 'cmd': 'flask vip-renew-remind', 'desc': '向开启提醒的 VIP 发送到期邮件'},
    ]
    return render_template('admin/sys/enhance/index.html', audits=audits, coupons=coupons, bundles=bundles, tasks=tasks)


@sys_bp.route('/enhance/backup/', methods=['POST'])
@admin_perm('sys:enhance:backup', '数据库备份')
def enhance_backup():
    uri = current_app.config.get('SQLALCHEMY_DATABASE_URI', '')
    backup_dir = os.path.join(current_app.root_path, '..', 'backups')
    os.makedirs(backup_dir, exist_ok=True)
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    if uri.startswith('sqlite'):
        src = uri.replace('sqlite:///', '').replace('sqlite:////', '')
        if os.path.isfile(src):
            dst = os.path.join(backup_dir, f'db_{ts}.db')
            shutil.copy2(src, dst)
            audit_log('db_backup', 'database', 0, dst, actor_type='admin', actor_id=0)
            db.session.commit()
            flash(f'备份成功: {dst}', 'success')
        else:
            flash('SQLite 文件不存在', 'danger')
    else:
        flash('MySQL 备份请使用 mysqldump 或运维脚本', 'warning')
    return redirect(url_for('admin.sys.enhance_tools_index'))


@sys_bp.route('/enhance/coupon/add/', methods=['POST'])
@admin_perm('sys:enhance:coupon', '创建优惠券')
def enhance_coupon_add():
    code = (request.form.get('code') or '').strip().upper()
    title = (request.form.get('title') or '').strip()
    dtype = request.form.get('discount_type') or 'vip_days'
    val = int(request.form.get('discount_value') or 0)
    if not code:
        flash('优惠券码不能为空', 'danger')
        return redirect(url_for('admin.sys.enhance_tools_index'))
    if Coupon.query.filter_by(code=code, deleted=0).first():
        flash('优惠券码已存在', 'danger')
        return redirect(url_for('admin.sys.enhance_tools_index'))
    db.session.add(Coupon(code=code, title=title, discount_type=dtype, discount_value=val, state=1))
    audit_log('coupon_create', 'coupon', 0, code)
    db.session.commit()
    flash('优惠券已创建', 'success')
    return redirect(url_for('admin.sys.enhance_tools_index'))


@sys_bp.route('/enhance/bundle/add/', methods=['POST'])
@admin_perm('sys:enhance:bundle', '创建专题打包')
def enhance_bundle_add():
    title = (request.form.get('title') or '').strip()
    category_id = int(request.form.get('category_id') or 0)
    price = float(request.form.get('price') or 0)
    article_ids = (request.form.get('article_ids') or '').strip()
    if not title or not category_id:
        flash('标题与栏目不能为空', 'danger')
        return redirect(url_for('admin.sys.enhance_tools_index'))
    ids = []
    for part in article_ids.replace('，', ',').split(','):
        part = part.strip()
        if part.isdigit():
            ids.append(int(part))
    import json
    db.session.add(CategoryBundle(
        title=title,
        category_id=category_id,
        price=price,
        article_ids=json.dumps(ids, ensure_ascii=False),
        state=1,
    ))
    audit_log('bundle_create', 'category_bundle', 0, title)
    db.session.commit()
    flash('专题打包已创建', 'success')
    return redirect(url_for('admin.sys.enhance_tools_index'))

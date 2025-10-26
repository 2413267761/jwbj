from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login.utils import login_required
from app.util.permission import admin_perm
from app.model.cms import Theme
from app.ext import db
from app.util import R,request_form_auto_fill
from app.util.template_manager import template_manager
import os

bp = Blueprint('theme', __name__)

@bp.route('/')
@login_required
@admin_perm(model_name='theme', opt='查看列表', permission='cms:theme:view')
def index():
    """主题管理首页 - 直接渲染主题列表"""
    # 获取所有未删除的主题
    themes = Theme.query.filter_by(deleted=0).order_by(Theme.sn.asc()).all()
    
    # 处理主题数据
    theme_list = []
    for theme in themes:
        theme_dict = theme.to_dict()
        # 添加主题目录检查信息
        theme_path = os.path.join(current_app.root_path, 'main', 'themes', theme.code)
        theme_dict['directory_exists'] = os.path.exists(theme_path)
        theme_list.append(theme_dict)
    
    return render_template('admin/cms/theme/list.html', themes=theme_list)

@bp.route('/add', methods=['GET', 'POST'])
@login_required
@admin_perm(model_name='theme', opt='添加', permission='cms:theme:add')
def add_theme():
    """添加主题"""
    if request.method == 'GET':
        return render_template('admin/cms/theme/form.html')
    
    data = request.form.to_dict()
    
    # 检查主题代码是否已存在
    existing_theme = Theme.query.filter_by(code=data['code'], deleted=0).first()
    if existing_theme:
        return R.error(msg='主题代码已存在')
    
    # 检查主题目录是否存在
    theme_path = os.path.join(current_app.root_path, 'main', 'themes', data['code'])
    if not os.path.exists(theme_path):
        return R.error(msg='主题目录不存在')
    
    theme = Theme()
    theme.name = data.get('name', '')
    theme.code = data.get('code', '')
    theme.description = data.get('description', '')
    theme.author = data.get('author', '')
    theme.version = data.get('version', '1.0.0')
    theme.preview_img = data.get('preview_img', '')
    theme.sn = int(data.get('sort', 0))
    theme.is_active = int(data.get('status', 1))
    
    try:
        db.session.add(theme)
        db.session.commit()
        return R.success(msg='添加成功')
    except Exception as e:
        db.session.rollback()
        return R.error(msg=f'添加失败: {str(e)}')

@bp.route('/edit', methods=['GET', 'POST'])
@login_required
@admin_perm(model_name='theme', opt='编辑', permission='cms:theme:edit')
def edit_theme():
    """编辑主题"""
    if request.method == 'GET':
        theme_id = request.args.get('id', type=int)
        if not theme_id:
            return R.error(msg='参数错误')
        
        theme = Theme.query.get_or_404(theme_id)
        return render_template('admin/cms/theme/form.html', theme=theme)
    
    data = request.form.to_dict()
    theme_id = data.get('id')
    
    if not theme_id:
        return R.error(msg='参数错误')
    
    theme = Theme.query.get_or_404(theme_id)
    request_form_auto_fill(theme)
    
    # 检查主题代码是否已存在（排除自身）
    if theme.code != data['code']:
        existing_theme = Theme.query.filter_by(code=data['code'], deleted=0).first()
        if existing_theme and existing_theme.id != theme_id:
            return R.error(msg='主题代码已存在')
    
    # 检查主题目录是否存在
    theme_path = os.path.join(current_app.root_path, 'main', 'themes', data['code'])
    if not os.path.exists(theme_path):
        return R.error(msg='主题目录不存在')
    
    try:
        db.session.commit()
        return R.success(msg='编辑成功')
    except Exception as e:
        db.session.rollback()
        return R.error(msg=f'编辑失败: {str(e)}')

@bp.route('/remove', methods=['POST'])
@login_required
@admin_perm(model_name='theme', opt='删除', permission='cms:theme:remove')
def remove_theme():
    """删除主题"""
    ids = request.form.get('ids')
    if not ids:
        return R.error(msg='参数错误')
    
    try:
        ids_list = [int(id.strip()) for id in ids.split(',')]
        
        # 检查是否有激活的主题
        active_themes = Theme.query.filter(Theme.id.in_(ids_list), Theme.is_active == True, Theme.deleted == 0).all()
        if active_themes:
            return R.error(msg='不能删除激活的主题')
        
        # 软删除
        Theme.query.filter(Theme.id.in_(ids_list)).update({'deleted': 1})
        db.session.commit()
        
        return R.success(msg='删除成功')
    except Exception as e:
        db.session.rollback()
        return R.error(msg=f'删除失败: {str(e)}')

@bp.route('/activate', methods=['POST'])
@login_required
@admin_perm(model_name='theme', opt='查看列表', permission='cms:theme:view')
def activate_theme():
    """激活主题"""
    theme_id = request.form.get('id', type=int)
    if not theme_id:
        return R.error(msg='参数错误')
    
    theme = Theme.query.get_or_404(theme_id)
    
    # 使用模板管理器激活主题
    success, message = template_manager.activate_theme(theme.code)
    
    if success:
        return R.success(msg=message)
    else:
        return R.error(msg=message)

@bp.route('/scan', methods=['POST'])
@login_required
@admin_perm(model_name='theme', opt='扫描', permission='cms:theme:scan')
def scan_themes():
    """扫描主题目录"""
    # 使用模板管理器扫描主题
    added_count, message = template_manager.scan_themes()
    
    if added_count >= 0:
        return R.success(msg=message, data={'added': added_count})
    else:
        return R.error(msg=message)

@bp.route('/preview/<int:theme_id>')
@login_required
@admin_perm(model_name='theme', opt='预览', permission='cms:theme:preview')
def preview_theme(theme_id):
    """预览主题"""
    theme = Theme.query.get_or_404(theme_id)
    
    # 获取主题信息
    theme_info = template_manager.get_theme_info(theme.code)
    if not theme_info:
        return R.error(msg='主题信息获取失败')
    
    return R.success(data=theme_info)

@bp.route('/current')
@login_required
@admin_perm(model_name='theme', opt='查看列表', permission='cms:theme:view')
def get_current_theme():
    """获取当前激活的主题"""
    current_theme_code = template_manager.get_active_theme()
    current_theme = Theme.query.filter_by(code=current_theme_code, deleted=0).first()
    
    if current_theme:
        theme_info = current_theme.to_dict()
        theme_info['directory_exists'] = os.path.exists(
            os.path.join(current_app.root_path, 'main', 'themes', current_theme.code)
        )
        return R.success(data=theme_info)
    else:
        return R.success(data={
            'code': current_theme_code,
            'name': current_theme_code.capitalize(),
            'is_active': True
        })
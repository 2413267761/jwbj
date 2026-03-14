from datetime import datetime
from functools import wraps
from flask import render_template, request, jsonify, Blueprint,current_app, make_response
from flask_login.utils import login_required, current_user

from app.model.cms import Article
from app.util.common import get_short_id,upload
from app.util.permission import admin_perm
from app.util import R, request_form_auto_fill
from app.util.model import query_model
from app.util.dict_data import get_dict_data, get_label_by_value
from app.ext import db

from app.model import Material
import os

from . import api
from app.ext import csrf

bp = Blueprint('cms_api', __name__)
api.register_blueprint(bp, url_prefix='/cms_api')
model_name = 'cms_api'

def api_key_required(f):
    """API Key 验证装饰器，从 Header 中获取 key"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key', '').strip()
        if not api_key or api_key != current_app.config.get('H3BLOG_CMS_API_KEY'):
            return R.error(msg='key错误')
        return f(*args, **kwargs)
    return decorated_function


@csrf.exempt
@bp.post('/upload_img')
@api_key_required
def upload_img():
    """
    上传图片
    """
    o = Material()
    url = upload('file','cms')
    o.url = url
    o.name = request.form.get('name','').strip()
    o.type = 'image'
    db.session.add(o)
    db.session.commit()

    data = {
        'media_id':o.id,
        'url':url
    }
    return R.success(msg='上传成功',data=data)


@csrf.exempt
@bp.post('/create_article')
@api_key_required
def create_article():
    """创建文章"""
    editor = request.args.get('editor', 'markdown')
    id = request.form.get('id', 0, type=int)
    o = Article.query.get(id)
    if o is None:
        o = Article()
        o.editor = editor
    request_form_auto_fill(o)
    print(o.__dict__)
    name = o.name
    if o.id is None or o.id == '':
        o.id = None
        db.session.add(o)
    if name is None or name == '':
        if o.id is None:
            o.name = get_short_id()
        else:
            o.name = o.id
    db.session.commit()
    if name is None or name == '':
        if o.id:
            o.name = o.id
    db.session.commit()

    data = {
        'id':o.id,
        'name':o.name,
        'title': o.title,
    }
    return R.success(msg='已创建',data=data)

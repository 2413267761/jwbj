
from flask import Blueprint

admin = Blueprint('admin', __name__, template_folder="templates", static_folder='static', static_url_path='/astatics',)


@admin.context_processor
def inject_admin_globals():
    from app.util.blog_url import get_blog_public_url
    return {'blog_public_url': get_blog_public_url()}

# 在末尾导入相关模块，是为了避免循环导入依赖，因为在下面的模块中还要导入蓝本main
from . import errors
from .views import login, regist, captcha, common, ai_assist
from .views.sys import *
from .views.cms import *

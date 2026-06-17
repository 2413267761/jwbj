from flask import Blueprint
from app.settings import BaseConfig

tpl_path = BaseConfig.H3BLOG_TEMPLATE

main = Blueprint('main', __name__, template_folder="themes", static_url_path='/cstatics',
				 static_folder='themes')

def change_static_folder(blueprint: Blueprint,template_path: str = None):
	if template_path == None:
		return
	# blueprint.template_folder = "themes/{}".format(template_path)
	blueprint.static_folder = 'themes/{}/static'.format(template_path)
	

# 在末尾导入相关模块，是为了避免循环导入依赖，因为在下面的模块中还要导入蓝本main
from . import errors
from .view import account, index, login, tool, ai_chat, ark_studio, comment, features, submission, debate, life_share, short_video, games, social, enhance

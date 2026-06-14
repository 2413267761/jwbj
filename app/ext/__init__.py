from flask import current_app
from flask.app import Flask
from flask_login import LoginManager
from flask_sitemap import Sitemap
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from flask_caching import Cache

from app.util.auth import auth_decode
from app.util.config_util import parse_bool

class AppHelper(object):
    def init_app(self, app: Flask, db=None, directory=None, **kwargs):
        self.app = app
        self.config_update()
    def config_update(self):
        with self.app.app_context():
            try:
                from app.model import Setting
                settings = Setting.query.all()
                for o in settings:
                    if o.skey:
                        if o.skey in ['h3blog_comment','h3blog_register_invitecode']:
                            self.app.config[o.skey.upper()] = parse_bool(o.svalue)
                        else:
                            self.app.config[o.skey.upper()] = o.svalue
            except Exception:
                pass
            try:
                from app.model import Theme
                theme = Theme.query.filter(Theme.is_active == True).first()
                if theme:
                    self.app.config['H3BLOG_TEMPLATE'] = theme.code
            except Exception:
                pass

class DBConfig(object):
    def init_app(self, app, db=None):
        try:
            with db.get_engine(app=app).connect() as conn:
                objs = conn.execute("select * from setting")
                for o in objs:
                    if o.skey:
                        if o.skey in ['h3blog_comment','h3blog_register_invitecode']:
                            app.config[o.skey.upper()] = parse_bool(o.svalue)
                        else:
                            app.config[o.skey.upper()] = o.svalue
        except:
            # print('连接数据库失败或setting表不存在')
            pass
        
db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()
app_helper = AppHelper()
csrf = CSRFProtect()
db_config = DBConfig()
cache = Cache()
sitemap = Sitemap()


@login_manager.user_loader
def load_user(user_id):
    from app.model import User, Member
    app_mode = current_app.config.get('H3BLOG_APP_MODE', 'full')
    parts = user_id.split('.')
    try:
        prefix, uid = parts[0], int(parts[1])
        if prefix == 'admin':
            if app_mode == 'blog':
                return None
            return User.query.filter(
                User.id == uid, User.user_type == 'admin', User.deleted == 0
            ).first()
        if prefix == 'member':
            if app_mode == 'admin':
                return None
            return Member.query.filter(Member.id == uid, Member.deleted == 0).first()
        return None
    except Exception:
        return None


@login_manager.request_loader
def request_loader(request):
    from app.model import User, Member
    app_mode = current_app.config.get('H3BLOG_APP_MODE', 'full')
    token = request.headers.get(current_app.config.get('H3BLOG_AUTHORIZATION_HEADER'))
    if not token:
        return None
    user_info = auth_decode(token)
    if len(user_info) != 2:
        return None
    Model = Member if app_mode in ('blog', 'full') else User
    if app_mode == 'admin':
        return User.query.filter(
            User.username == user_info[0],
            User.password_hash == user_info[1],
            User.user_type == 'admin',
        ).first()
    return Model.query.filter(
        Model.username == user_info[0], Model.password_hash == user_info[1]
    ).first()

login_manager.session_protection = 'strong'
login_manager.login_view = 'admin.login'
if 1 == 1:
    from app.model import AnonymousUser
    login_manager.anonymous_user = AnonymousUser
#在主__init__.py -》 register_blueprints() 方法中已经设置
# login_manager.blueprint_login_views = {
#         'main' : 'main.login',
#         'main.profile' : 'main.login',
#         'main.study' : 'main.login',
#     }
login_manager.login_message = ''
login_manager.login_message_category = 'warning'

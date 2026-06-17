"""轻量 i18n（JSON 词典，无需 Flask-Babel）"""
import json
import os

from flask import g, request, session

_CACHE = {}


def _load_locale(lang: str) -> dict:
    if lang in _CACHE:
        return _CACHE[lang]
    base = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'i18n')
    path = os.path.join(base, f'{lang}.json')
    if not os.path.isfile(path):
        path = os.path.join(base, 'zh.json')
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    _CACHE[lang] = data
    return data


def get_locale(user=None) -> str:
    if user and getattr(user, 'locale', None) in ('zh', 'en'):
        return user.locale
    lang = session.get('locale') or request.args.get('lang') or request.cookies.get('bp_locale') or 'zh'
    return lang if lang in ('zh', 'en') else 'zh'


def translate(key: str, lang: str | None = None, **kwargs) -> str:
    lang = lang or get_locale()
    data = _load_locale(lang)
    text = data.get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text


def init_i18n(app):
    @app.before_request
    def _set_locale():
        from flask_login import current_user
        g.locale = get_locale(current_user if current_user.is_authenticated else None)

    @app.context_processor
    def _inject_i18n():
        return {'t': translate, 'current_locale': getattr(g, 'locale', 'zh')}

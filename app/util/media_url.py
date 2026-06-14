"""统一解析前台图片/上传文件 URL（兼容双端分离后的路径）"""
from urllib.parse import urlparse

# 后台默认占位图（文件不存在，需回退到主题默认图）
_PLACEHOLDER_PATHS = frozenset({
    '/static/img/thumbnail.jpg',
    '/cstatics/img/thumbnail.jpg',
    'static/img/thumbnail.jpg',
    'img/thumbnail.jpg',
})


def is_placeholder_media(url: str) -> bool:
    if not url:
        return True
    path = urlparse(url).path if '://' in url else url
    return path in _PLACEHOLDER_PATHS or path.endswith('/img/thumbnail.jpg')


def resolve_media_url(url: str) -> str:
    if is_placeholder_media(url):
        from flask import url_for
        return url_for('main.static', filename='img/banner.jpg')
    if not url:
        return ''
    path = url
    if '://' in url:
        path = urlparse(url).path or ''
    if path.startswith('/admin/uploads/'):
        filename = path[len('/admin/uploads/'):]
        from flask import url_for
        return url_for('main.uploaded_file', filename=filename)
    if path.startswith('/uploads/'):
        filename = path[len('/uploads/'):]
        from flask import url_for
        return url_for('main.uploaded_file', filename=filename)
    if path.startswith('/static/'):
        return '/cstatics/' + path[len('/static/'):]
    return url


def uploaded_file_url(filename: str) -> str:
    """根据运行模式生成本地上传文件的访问 URL"""
    from flask import current_app, url_for

    app_mode = current_app.config.get('H3BLOG_APP_MODE', 'full')
    if app_mode == 'admin':
        return url_for('admin.uploaded_file', filename=filename)
    return url_for('main.uploaded_file', filename=filename)

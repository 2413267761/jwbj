"""博客前台公开地址（管理端预览用）"""
from flask import current_app


def get_blog_public_url() -> str:
    """博客端根地址，默认 http://127.0.0.1:5000"""
    return (current_app.config.get('H3BLOG_BLOG_URL') or 'http://127.0.0.1:5000').rstrip('/')


def resolve_menu_blank_url(url: str) -> str:
    """将「新窗口」菜单链接解析为可访问的博客地址"""
    url = (url or '').strip()
    if url in ('/admin/preview-site', '/admin/preview-site/'):
        return '/admin/preview-site/'
    if not url or url in ('/', '#'):
        return '/admin/preview-site/'
    if url.startswith('/') and not url.startswith('/admin'):
        return get_blog_public_url() + url
    if not url.startswith('http'):
        return get_blog_public_url() + '/' + url.lstrip('/')
    # 开发环境：误指向管理端端口时改到博客端
    if ':5001' in url and get_blog_public_url().endswith(':5000'):
        return get_blog_public_url() + '/'
    return url

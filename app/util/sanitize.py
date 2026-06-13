"""HTML 内容安全过滤"""

import bleach
from markdown import markdown

ALLOWED_TAGS = [
    'p', 'br', 'strong', 'em', 'b', 'i', 'code', 'pre', 'blockquote',
    'a', 'ul', 'ol', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'img', 'table',
    'thead', 'tbody', 'tr', 'th', 'td', 'hr', 'del', 'sup', 'sub',
]
ALLOWED_ATTRS = {
    'a': ['href', 'title', 'target', 'rel'],
    'img': ['src', 'alt', 'title'],
    'code': ['class'],
    'pre': ['class'],
}


def sanitize_html(html: str) -> str:
    html = (html or '').strip()
    if not html:
        return ''
    cleaned = bleach.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRS,
        strip=True,
    )
    return bleach.linkify(cleaned, callbacks=[bleach.callbacks.nofollow])


def markdown_to_safe_html(text: str) -> str:
    raw = markdown(text, extensions=['markdown.extensions.extra'])
    return sanitize_html(raw)

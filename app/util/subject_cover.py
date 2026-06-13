"""专题封面配色与标识（按名称/ID 稳定分配）"""
from urllib.parse import quote

from markupsafe import Markup

# 预设渐变配色池，新增专题自动按编码哈希选取
SUBJECT_COVER_GRADIENTS = [
    ('#3776ab', '#ffd343'),
    ('#e76f00', '#5382a1'),
    ('#06a7ff', '#2d8cf0'),
    ('#667eea', '#764ba2'),
    ('#11998e', '#38ef7d'),
    ('#ee0979', '#ff6a00'),
    ('#4568dc', '#b06ab3'),
    ('#134e5e', '#71b280'),
    ('#c94b4b', '#4b134f'),
    ('#f7971e', '#ffd200'),
    ('#2193b0', '#6dd5ed'),
    ('#834d9b', '#d04ed6'),
    ('#1d976c', '#93f9b9'),
    ('#ff512f', '#dd2476'),
    ('#373b44', '#4286f4'),
    ('#00c6ff', '#0072ff'),
]

# 常见专题优先使用固定图标
SUBJECT_COVER_ICONS = {
    'python': ('abbr', 'Py'),
    'java': ('abbr', 'Jv'),
    'flask': ('fa', 'fa-flask'),
    'linux': ('fa', 'fa-linux'),
    'javascript': ('abbr', 'JS'),
    'js': ('abbr', 'JS'),
    'vue': ('abbr', 'Vu'),
    'react': ('abbr', 'Re'),
    'go': ('abbr', 'Go'),
    'rust': ('abbr', 'Rs'),
    'docker': ('fa', 'fa-docker'),
    'mysql': ('fa', 'fa-database'),
    'redis': ('fa', 'fa-bolt'),
    'ai': ('fa', 'fa-magic'),
    '爬虫': ('fa', 'fa-bug'),
    'spider': ('fa', 'fa-bug'),
    'crawler': ('fa', 'fa-bug'),
}


def _cover_key(category) -> str:
    name = getattr(category, 'name', None) or ''
    title = getattr(category, 'title', None) or ''
    cid = getattr(category, 'id', None)
    return (name or str(cid or '') or title).strip().lower()


def get_subject_cover_index(category) -> int:
    """按专题 ID 分配配色，保证每个专题颜色不同且稳定"""
    cid = getattr(category, 'id', None)
    if cid is not None:
        return (int(cid) * 7 + 3) % len(SUBJECT_COVER_GRADIENTS)
    key = _cover_key(category)
    return (sum(ord(c) for c in key) * 7 + 3) % len(SUBJECT_COVER_GRADIENTS)


def get_subject_cover_colors(category) -> tuple[str, str]:
    idx = get_subject_cover_index(category)
    return SUBJECT_COVER_GRADIENTS[idx]


def get_subject_cover_style(category) -> str:
    c1, c2 = get_subject_cover_colors(category)
    return f'linear-gradient(135deg, {c1} 0%, {c2} 100%)'


def get_subject_cover_svg_url(category) -> str:
    """SVG 渐变 data URI，不依赖外部 CSS"""
    c1, c2 = get_subject_cover_colors(category)
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 150" preserveAspectRatio="none">'
        '<defs><linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="{c1}"/>'
        f'<stop offset="100%" stop-color="{c2}"/>'
        '</linearGradient></defs>'
        '<rect width="400" height="150" fill="url(#g)"/></svg>'
    )
    return f"url('data:image/svg+xml,{quote(svg)}')"


def get_subject_cover_badge(category) -> str | Markup:
    icon = (getattr(category, 'icon', None) or '').strip()
    if icon and icon != '#' and 'fa' in icon:
        return Markup(f'<i class="{icon}"></i>')

    name = (getattr(category, 'name', None) or '').strip().lower()
    title = (getattr(category, 'title', None) or '').strip()

    if name in SUBJECT_COVER_ICONS:
        kind, value = SUBJECT_COVER_ICONS[name]
        if kind == 'fa':
            return Markup(f'<i class="fa {value}"></i>')
        return value

    text = title or name or '?'
    if text.isascii():
        parts = text.replace('_', ' ').replace('-', ' ').split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return text[:2].upper() if len(text) >= 2 else text.upper()

    return text[:2] if len(text) >= 2 else text

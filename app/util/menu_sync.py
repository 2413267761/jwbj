"""同步扩展功能的后台菜单（幂等，可重复执行）"""
from app.ext import db, cache
from app.model import Menu


# (name, url, perms, icon, order_num, buttons)
_FEATURE_MENUS = [
    (
        '投稿审核',
        '/admin/cms/submission/',
        'cms:submission:view',
        'fa fa-inbox',
        22,
        [
            ('查看', 'cms:submission:view'),
            ('通过', 'cms:submission:approve'),
            ('拒绝', 'cms:submission:reject'),
        ],
    ),
    (
        '真理区论点',
        '/admin/cms/debate/',
        'cms:debate:view',
        'fa fa-comments',
        23,
        [
            ('查看', 'cms:debate:view'),
            ('通过', 'cms:debate:edit'),
            ('拒绝', 'cms:debate:edit'),
            ('删除', 'cms:debate:remove'),
        ],
    ),
    (
        '真理区回复',
        '/admin/cms/debate/replies/',
        'cms:debate:reply',
        'fa fa-reply',
        24,
        [
            ('查看', 'cms:debate:reply'),
            ('通过', 'cms:debate:reply'),
            ('拒绝', 'cms:debate:reply'),
        ],
    ),
    (
        '生活分享',
        '/admin/cms/life_share/',
        'cms:life:view',
        'fa fa-camera-retro',
        25,
        [
            ('查看', 'cms:life:view'),
            ('通过', 'cms:life:edit'),
            ('拒绝', 'cms:life:edit'),
            ('删除', 'cms:life:remove'),
        ],
    ),
    (
        '轻松时刻',
        '/admin/cms/short_video/',
        'cms:short:view',
        'fa fa-coffee',
        26,
        [
            ('查看', 'cms:short:view'),
            ('通过', 'cms:short:edit'),
            ('拒绝', 'cms:short:edit'),
            ('删除', 'cms:short:remove'),
        ],
    ),
]

_SYS_FEATURE_MENUS = [
    (
        '扩展工具',
        '/admin/sys/enhance/',
        'sys:enhance:view',
        'fa fa-puzzle-piece',
        90,
        [
            ('查看', 'sys:enhance:view'),
            ('备份', 'sys:enhance:backup'),
            ('优惠券', 'sys:enhance:coupon'),
        ],
    ),
]


def _sys_parent_id():
    parent = Menu.query.filter(
        Menu.deleted == 0,
        Menu.parent_id.is_(None),
        Menu.menu_type == 'M',
        Menu.name.in_(('系统管理', '系统工具', 'System')),
    ).order_by(Menu.order_num.asc()).first()
    if parent:
        return parent.id
    fallback = Menu.query.filter(Menu.id == 1, Menu.deleted == 0).first()
    return fallback.id if fallback else None


def _cms_parent_id():
    """内容管理 / 网站管理 一级目录"""
    parent = Menu.query.filter(
        Menu.deleted == 0,
        Menu.parent_id.is_(None),
        Menu.menu_type == 'M',
        Menu.name.in_(('网站管理', '内容管理', 'CMS')),
    ).order_by(Menu.order_num.asc()).first()
    if parent:
        return parent.id
    # 常见安装：id=2 为 CMS 模块
    fallback = Menu.query.filter(Menu.id == 2, Menu.deleted == 0).first()
    return fallback.id if fallback else None


def _dedupe_feature_menus(parent_id):
    """合并同 URL 的重复菜单"""
    seen = {}
    for m in Menu.query.filter(
        Menu.deleted == 0,
        Menu.parent_id == parent_id,
        Menu.menu_type == 'C',
    ).order_by(Menu.id.asc()).all():
        key = m.url or m.name
        if key in seen:
            keep = seen[key]
            # 子按钮迁移到保留项
            for child in Menu.query.filter(Menu.parent_id == m.id, Menu.deleted == 0).all():
                dup_btn = Menu.query.filter(
                    Menu.parent_id == keep.id,
                    Menu.perms == child.perms,
                    Menu.deleted == 0,
                ).first()
                if dup_btn:
                    child.deleted = 1
                else:
                    child.parent_id = keep.id
            m.deleted = 1
        else:
            seen[key] = m


def _ensure_menu(parent_id, name, url, perms, icon, order_num, menu_type='C'):
    _dedupe_feature_menus(parent_id)
    menu = Menu.query.filter(
        Menu.deleted == 0,
        Menu.parent_id == parent_id,
        Menu.url == url,
    ).first()
    if not menu:
        menu = Menu.query.filter(
            Menu.deleted == 0,
            Menu.parent_id == parent_id,
            Menu.name == name,
            Menu.menu_type == 'C',
        ).first()
    if menu:
        menu.name = name
        menu.url = url
        menu.perms = perms
        menu.icon = icon
        menu.order_num = order_num
        menu.menu_type = menu_type
        menu.target = 'menuItem'
        menu.visible = 0
        return menu, False
    menu = Menu(
        name=name,
        parent_id=parent_id,
        order_num=order_num,
        url=url,
        target='menuItem',
        menu_type=menu_type,
        visible=0,
        perms=perms,
        icon=icon,
        is_refresh=1,
    )
    db.session.add(menu)
    db.session.flush()
    return menu, True


def _ensure_buttons(parent_menu, buttons):
    for i, (btn_name, btn_perm) in enumerate(buttons, start=1):
        exists = Menu.query.filter(
            Menu.deleted == 0,
            Menu.parent_id == parent_menu.id,
            Menu.perms == btn_perm,
            Menu.menu_type == 'F',
        ).first()
        if exists:
            exists.name = btn_name
            continue
        db.session.add(Menu(
            name=btn_name,
            parent_id=parent_menu.id,
            order_num=i,
            url='#',
            menu_type='F',
            visible=0,
            perms=btn_perm,
            icon='#',
        ))


def _clear_menu_cache():
    try:
        if hasattr(cache, 'delete_many'):
            cache.delete_many('MENUS_USER_*')
        elif hasattr(cache, 'clear'):
            cache.clear()
    except Exception:
        pass


def _ensure_preview_menu(parent_id):
    """确保「预览网站」菜单指向博客端"""
    preview_path = '/admin/preview-site/'
    menu = Menu.query.filter(
        Menu.deleted == 0,
        Menu.name == '预览网站',
        Menu.parent_id == parent_id,
    ).first()
    if not menu:
        menu = Menu.query.filter(Menu.deleted == 0, Menu.name == '预览网站').first()
    if menu:
        menu.url = preview_path
        menu.target = 'menuBlank'
        if not menu.icon:
            menu.icon = 'fa fa-external-link'
        menu.menu_type = menu.menu_type or 'C'
        menu.visible = 0
        return False
    menu = Menu(
        name='预览网站',
        parent_id=parent_id,
        order_num=20,
        url=preview_path,
        target='menuBlank',
        menu_type='C',
        visible=0,
        perms='',
        icon='fa fa-external-link',
        is_refresh=1,
    )
    db.session.add(menu)
    db.session.flush()
    return True


def _fix_blank_menu_urls():
    """修正历史「新窗口」菜单的错误链接（如 / 或管理端端口）"""
    for m in Menu.query.filter(Menu.deleted == 0, Menu.target == 'menuBlank').all():
        url = (m.url or '').strip()
        if not url or url in ('/', '#') or (url.startswith('http') and ':5001' in url):
            m.url = '/admin/preview-site/'


def sync_feature_menus():
    """创建或更新扩展功能菜单"""
    parent_id = _cms_parent_id()
    if not parent_id:
        return 0
    created = 0
    if _ensure_preview_menu(parent_id):
        created += 1
    _fix_blank_menu_urls()
    for name, url, perms, icon, order_num, buttons in _FEATURE_MENUS:
        menu, is_new = _ensure_menu(parent_id, name, url, perms, icon, order_num)
        if is_new:
            created += 1
        _ensure_buttons(menu, buttons)
    sys_parent = _sys_parent_id()
    if sys_parent:
        for name, url, perms, icon, order_num, buttons in _SYS_FEATURE_MENUS:
            menu, is_new = _ensure_menu(sys_parent, name, url, perms, icon, order_num)
            if is_new:
                created += 1
            _ensure_buttons(menu, buttons)
    db.session.commit()
    _clear_menu_cache()
    return created


def init_database_data(db_session=None):
    """flask initdb 种子数据入口"""
    sync_feature_menus()

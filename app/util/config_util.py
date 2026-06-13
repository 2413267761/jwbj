"""配置解析工具"""

_BOOL_TRUE = frozenset({'1', 'true', 'yes', 'on'})


def parse_bool(value, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in _BOOL_TRUE


def config_bool(key: str, default: bool = False) -> bool:
    from flask import current_app
    return parse_bool(current_app.config.get(key), default)

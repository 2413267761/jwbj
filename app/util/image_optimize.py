"""上传图片 WebP 优化"""
import io
import os

from flask import current_app
from PIL import Image


def should_convert_webp(filename: str) -> bool:
    if not current_app.config.get('H3BLOG_WEBP_UPLOAD', True):
        return False
    ext = (filename or '').rsplit('.', 1)[-1].lower()
    return ext in ('jpg', 'jpeg', 'png', 'bmp', 'gif')


def save_as_webp(file_storage, dest_path: str, quality: int = 85) -> str:
    """将图片保存为 WebP，返回最终文件名（含 .webp）"""
    try:
        file_storage.stream.seek(0)
        img = Image.open(file_storage.stream)
    except Exception:
        img = Image.open(dest_path)
    if img.mode in ('RGBA', 'P'):
        img = img.convert('RGBA')
    elif img.mode != 'RGB':
        img = img.convert('RGB')
    base, _ = os.path.splitext(dest_path)
    webp_path = base + '.webp'
    save_kwargs = {'quality': quality, 'method': 4}
    if img.mode == 'RGBA':
        img.save(webp_path, 'WEBP', **save_kwargs)
    else:
        img.save(webp_path, 'WEBP', **save_kwargs)
    if webp_path != dest_path and os.path.isfile(dest_path):
        try:
            os.remove(dest_path)
        except OSError:
            pass
    return webp_path

"""火山引擎文生图：视觉智能 CVProcess（通用3.0）与方舟 Ark 双通道"""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime

import requests
from flask import current_app

VISUAL_REQ_KEY = 'high_aes_general_v30l_zt2i'
VISUAL_HOST = 'visual.volcengineapi.com'
ARK_IMAGE_URL = 'https://ark.cn-beijing.volces.com/api/v3/images/generations'


def _visual_credentials() -> tuple[str, str]:
    ak = (
        current_app.config.get('VOLC_VISUAL_ACCESS_KEY', '')
        or current_app.config.get('VOLC_ACCESS_KEY', '')
    )
    sk = (
        current_app.config.get('VOLC_VISUAL_SECRET_KEY', '')
        or current_app.config.get('VOLC_SECRET_KEY', '')
        or current_app.config.get('VOLC_SECRETKEY', '')
    )
    return ak.strip(), sk.strip()


def _ark_api_key() -> str:
    return (current_app.config.get('VOLC_ARK_API_KEY', '') or '').strip()


def _ark_model() -> str:
    return current_app.config.get('VOLC_ARK_IMAGE_MODEL', 'doubao-seedream-4-0-250828')


def is_configured() -> bool:
    ak, sk = _visual_credentials()
    if ak and sk:
        return True
    return bool(_ark_api_key())


def backend_name() -> str:
    ak, sk = _visual_credentials()
    if ak and sk:
        return 'visual'
    if _ark_api_key():
        return 'ark'
    return ''


def _generate_via_visual(prompt: str, *, width: int = 1328, height: int = 1328) -> tuple[bool, str | dict]:
    ak, sk = _visual_credentials()
    if not ak or not sk:
        return False, '未配置视觉智能 AK/SK，请在 .env 设置 VOLC_ACCESS_KEY 与 VOLC_SECRET_KEY'

    try:
        from volcengine.visual.VisualService import VisualService

        service = VisualService()
        service.set_ak(ak)
        service.set_sk(sk)
        form = {
            'req_key': VISUAL_REQ_KEY,
            'prompt': prompt,
            'width': width,
            'height': height,
            'return_url': True,
            'logo_info': {'add_logo': False},
        }
        raw = service.cv_process(form)
        if isinstance(raw, str):
            result = json.loads(raw)
        else:
            result = raw
    except Exception:
        current_app.logger.exception('Volcengine Visual API error')
        return False, '视觉智能文生图请求失败，请检查 AK/SK 与是否已开通服务'

    code = result.get('code') or result.get('status')
    if code != 10000:
        msg = result.get('message') or result.get('status_message') or '文生图失败'
        return False, str(msg)

    data = result.get('data') or {}
    urls = data.get('image_urls') or []
    b64_list = data.get('binary_data_base64') or []
    if urls:
        return True, urls[0]
    if b64_list:
        return True, {'base64': b64_list[0]}
    return False, '接口未返回图片数据'


def _generate_via_ark(prompt: str, *, width: int = 1328, height: int = 1328) -> tuple[bool, str | dict]:
    api_key = _ark_api_key()
    if not api_key:
        return False, '未配置 VOLC_ARK_API_KEY'

    size = f'{width}x{height}'
    try:
        resp = requests.post(
            ARK_IMAGE_URL,
            headers={
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json',
            },
            json={
                'model': _ark_model(),
                'prompt': prompt,
                'size': size,
                'response_format': 'url',
                'watermark': False,
            },
            timeout=120,
        )
        result = resp.json()
    except requests.Timeout:
        return False, '文生图请求超时，请稍后再试'
    except Exception:
        current_app.logger.exception('Ark image API error')
        return False, '方舟文生图请求异常'

    if resp.status_code != 200:
        err = result.get('error', {})
        code = err.get('code', '')
        msg = err.get('message', '文生图失败')
        if code == 'ModelNotOpen':
            return False, (
                f'方舟模型未开通：请在火山方舟控制台开通「{_ark_model()}」推理服务后再试'
            )
        return False, msg

    items = result.get('data') or []
    if not items:
        return False, '方舟接口未返回图片'
    url = items[0].get('url') or items[0].get('b64_json')
    if not url:
        return False, '方舟返回数据格式异常'
    if items[0].get('b64_json'):
        return True, {'base64': items[0]['b64_json']}
    return True, url


def generate_image(
    prompt: str,
    *,
    width: int = 1328,
    height: int = 1328,
) -> tuple[bool, str | dict]:
    """生成图片，成功返回图片 URL 或 {'base64': '...'}"""
    prompt = (prompt or '').strip()
    if not prompt:
        return False, '生图提示词不能为空'
    if not is_configured():
        return False, (
            '文生图未配置：请设置 VOLC_ACCESS_KEY/VOLC_SECRET_KEY（视觉智能，见接入文档）'
            '或 VOLC_ARK_API_KEY（方舟）'
        )

    ak, sk = _visual_credentials()
    if ak and sk:
        ok, data = _generate_via_visual(prompt, width=width, height=height)
        if ok:
            return ok, data
        current_app.logger.warning('Visual 文生图失败，尝试方舟: %s', data)

    if _ark_api_key():
        return _generate_via_ark(prompt, width=width, height=height)

    return False, '文生图服务未正确配置'


def save_image_to_uploads(image_data: str | dict, *, folder: str = 'material') -> tuple[bool, str]:
    """下载或解码图片并保存到 uploads，返回可写入 thumbnail 的 URL 路径"""
    import base64

    upload_root = current_app.config['H3BLOG_UPLOAD_PATH']
    target_dir = os.path.join(upload_root, folder)
    os.makedirs(target_dir, exist_ok=True)
    filename = f'ai-cover-{datetime.now().strftime("%Y%m%d%H%M%S")}-{uuid.uuid4().hex[:8]}.jpg'
    filepath = os.path.join(target_dir, filename)

    try:
        if isinstance(image_data, dict) and image_data.get('base64'):
            raw = base64.b64decode(image_data['base64'])
            with open(filepath, 'wb') as f:
                f.write(raw)
        else:
            url = str(image_data)
            resp = requests.get(url, timeout=60)
            resp.raise_for_status()
            with open(filepath, 'wb') as f:
                f.write(resp.content)
    except Exception:
        current_app.logger.exception('保存 AI 封面失败')
        return False, '封面图片保存失败'

    rel = f'{folder}/{filename}'
    from app.util.media_url import uploaded_file_url
    return True, uploaded_file_url(rel)


def build_cover_prompt(title: str, summary: str = '', content: str = '') -> str:
    """根据文章信息拼装生图提示词（不调用 LLM）"""
    title = (title or '技术博客').strip()
    hint = (summary or content or '')[:200].strip()
    parts = [
        f'博客文章封面插画，主题：{title}',
        '扁平现代风格，色彩和谐，画面简洁有设计感',
        '适合作为网站文章缩略图，不要文字、不要水印、不要边框',
    ]
    if hint:
        parts.insert(1, f'内容氛围参考：{hint}')
    return '，'.join(parts)

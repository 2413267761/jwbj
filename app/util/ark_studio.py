"""火山方舟 AI 创作：识图 / 文生图 / 视频生成"""
from __future__ import annotations

import requests
from flask import current_app

ARK_BASE = 'https://ark.cn-beijing.volces.com/api/v3'


def is_configured() -> bool:
    return bool((current_app.config.get('VOLC_ARK_API_KEY') or '').strip())


def _api_key() -> str:
    return (current_app.config.get('VOLC_ARK_API_KEY') or '').strip()


def _vision_model() -> str:
    return current_app.config.get('VOLC_ARK_VISION_MODEL', 'doubao-seed-2-0-lite-260428')


def _image_model() -> str:
    return current_app.config.get('VOLC_ARK_IMAGE_MODEL', 'doubao-seedream-5-0-260128')


def _video_model() -> str:
    return current_app.config.get('VOLC_ARK_VIDEO_MODEL', 'doubao-seedance-2-0-260128')


def _parse_error(result: dict, status_code: int) -> str:
    err = result.get('error', {})
    code = err.get('code', '')
    msg = err.get('message', '请求失败')
    if code == 'ModelNotOpen':
        return f'模型未开通，请在火山方舟控制台开通对应服务：{msg}'
    return msg


def _extract_vision_text(data: dict) -> str:
    parts: list[str] = []
    for item in data.get('output') or []:
        if item.get('type') != 'message':
            continue
        for block in item.get('content') or []:
            if block.get('type') == 'output_text' and block.get('text'):
                parts.append(str(block['text']).strip())
    return '\n\n'.join(parts)


def vision_analyze(image_url: str, question: str = '你看见了什么？') -> tuple[bool, str]:
    image_url = (image_url or '').strip()
    question = (question or '你看见了什么？').strip()
    if not image_url:
        return False, '请提供图片'
    if not is_configured():
        return False, '未配置 VOLC_ARK_API_KEY'

    try:
        resp = requests.post(
            f'{ARK_BASE}/responses',
            headers={'Authorization': f'Bearer {_api_key()}', 'Content-Type': 'application/json'},
            json={
                'model': _vision_model(),
                'input': [{
                    'role': 'user',
                    'content': [
                        {'type': 'input_image', 'image_url': image_url},
                        {'type': 'input_text', 'text': question},
                    ],
                }],
            },
            timeout=120,
        )
        result = resp.json()
    except requests.Timeout:
        return False, '识图请求超时'
    except Exception:
        current_app.logger.exception('Ark vision error')
        return False, '识图服务异常'

    if resp.status_code != 200:
        return False, _parse_error(result, resp.status_code)
    reply = _extract_vision_text(result)
    return (True, reply) if reply else (False, '模型未返回内容')


def generate_image(prompt: str, *, size: str = '2K', watermark: bool = False) -> tuple[bool, str | dict]:
    prompt = (prompt or '').strip()
    if not prompt:
        return False, '请输入画面描述'
    if not is_configured():
        return False, '未配置 VOLC_ARK_API_KEY'

    try:
        resp = requests.post(
            f'{ARK_BASE}/images/generations',
            headers={'Authorization': f'Bearer {_api_key()}', 'Content-Type': 'application/json'},
            json={
                'model': _image_model(),
                'prompt': prompt,
                'size': size,
                'response_format': 'url',
                'watermark': watermark,
            },
            timeout=180,
        )
        result = resp.json()
    except requests.Timeout:
        return False, '生图请求超时'
    except Exception:
        current_app.logger.exception('Ark image error')
        return False, '生图服务异常'

    if resp.status_code != 200:
        return False, _parse_error(result, resp.status_code)
    items = result.get('data') or []
    if not items or not items[0].get('url'):
        return False, '未返回图片地址'
    return True, {'url': items[0]['url']}


def create_video_task(
    prompt: str,
    *,
    ratio: str = '16:9',
    duration: int = 8,
    generate_audio: bool = False,
    references: list[dict] | None = None,
) -> tuple[bool, str | dict]:
    prompt = (prompt or '').strip()
    if not prompt:
        return False, '请输入视频描述'
    if not is_configured():
        return False, '未配置 VOLC_ARK_API_KEY'

    content: list[dict] = [{'type': 'text', 'text': prompt}]
    for ref in references or []:
        ref_type = ref.get('type')
        url = (ref.get('url') or '').strip()
        role = ref.get('role', 'reference_image')
        if not url:
            continue
        if ref_type == 'image':
            content.append({
                'type': 'image_url',
                'image_url': {'url': url},
                'role': role,
            })
        elif ref_type == 'video':
            content.append({
                'type': 'video_url',
                'video_url': {'url': url},
                'role': role,
            })
        elif ref_type == 'audio':
            content.append({
                'type': 'audio_url',
                'audio_url': {'url': url},
                'role': role,
            })

    body = {
        'model': _video_model(),
        'content': content,
        'generate_audio': generate_audio,
        'ratio': ratio,
        'duration': max(4, min(int(duration or 8), 15)),
        'watermark': False,
    }
    try:
        resp = requests.post(
            f'{ARK_BASE}/contents/generations/tasks',
            headers={'Authorization': f'Bearer {_api_key()}', 'Content-Type': 'application/json'},
            json=body,
            timeout=60,
        )
        result = resp.json()
    except requests.Timeout:
        return False, '创建视频任务超时'
    except Exception:
        current_app.logger.exception('Ark video create error')
        return False, '视频服务异常'

    if resp.status_code != 200:
        return False, _parse_error(result, resp.status_code)
    task_id = result.get('id')
    if not task_id:
        return False, '未返回任务 ID'
    return True, {'task_id': task_id, 'status': result.get('status', 'queued')}


def get_video_task(task_id: str) -> tuple[bool, str | dict]:
    task_id = (task_id or '').strip()
    if not task_id:
        return False, '任务 ID 无效'
    if not is_configured():
        return False, '未配置 VOLC_ARK_API_KEY'

    try:
        resp = requests.get(
            f'{ARK_BASE}/contents/generations/tasks/{task_id}',
            headers={'Authorization': f'Bearer {_api_key()}'},
            timeout=30,
        )
        result = resp.json()
    except Exception:
        current_app.logger.exception('Ark video poll error')
        return False, '查询任务失败'

    if resp.status_code != 200:
        return False, _parse_error(result, resp.status_code)

    content = result.get('content') or {}
    video_url = content.get('video_url', '')
    err = result.get('error') or {}
    return True, {
        'task_id': task_id,
        'status': result.get('status', ''),
        'video_url': video_url,
        'error': err.get('message', '') if isinstance(err, dict) else '',
    }

"""DeepSeek API 统一封装"""
from __future__ import annotations

import time
from collections import defaultdict
from typing import Any

import requests
from flask import current_app, request

DEEPSEEK_API_URL = 'https://api.deepseek.com/chat/completions'
MAX_CONTENT_LEN = 12000

_rate_buckets: dict[str, list[float]] = defaultdict(list)
_redis_client = None
_redis_checked = False


def is_configured() -> bool:
    return bool(current_app.config.get('H3BLOG_DEEPSEEK_API_KEY', ''))


def _api_key() -> str:
    return current_app.config.get('H3BLOG_DEEPSEEK_API_KEY', '')


def _model() -> str:
    return current_app.config.get('H3BLOG_DEEPSEEK_MODEL', 'deepseek-chat')


def _get_redis():
    global _redis_client, _redis_checked
    if _redis_checked:
        return _redis_client
    _redis_checked = True
    try:
        import redis
        url = current_app.config.get('REDIS_URL') or current_app.config.get('CACHE_REDIS_URL')
        if not url:
            return None
        client = redis.from_url(url, decode_responses=True, protocol=2)
        client.ping()
        _redis_client = client
    except Exception:
        current_app.logger.warning('Redis 不可用，AI 限流回退到进程内存')
        _redis_client = None
    return _redis_client


def check_rate_limit(scope: str = 'default', max_calls: int = 30, window: int = 3600) -> bool:
    """按 IP + scope 限流，优先 Redis，失败回退内存"""
    ip = request.remote_addr or 'unknown'
    key = f'ai:rate:{ip}:{scope}'
    r = _get_redis()
    if r is not None:
        try:
            count = r.incr(key)
            if count == 1:
                r.expire(key, window)
            return count <= max_calls
        except Exception:
            current_app.logger.warning('Redis 限流失败，回退内存')

    bucket_key = f'{ip}:{scope}'
    now = time.time()
    _rate_buckets[bucket_key] = [t for t in _rate_buckets[bucket_key] if now - t < window]
    if len(_rate_buckets[bucket_key]) >= max_calls:
        return False
    _rate_buckets[bucket_key].append(now)
    return True


def truncate_text(text: str, limit: int = MAX_CONTENT_LEN) -> str:
    text = (text or '').strip()
    if len(text) <= limit:
        return text
    return text[:limit] + '\n...(内容已截断)'


def chat(
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.7,
    max_tokens: int = 1024,
    timeout: int = 90,
) -> tuple[bool, str]:
    """调用 DeepSeek，返回 (成功, 文本或错误信息)"""
    if not is_configured():
        return False, '智能服务未配置 DeepSeek API Key'

    api_key = _api_key()
    try:
        resp = requests.post(
            DEEPSEEK_API_URL,
            headers={
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json',
            },
            json={
                'model': _model(),
                'messages': messages,
                'temperature': temperature,
                'max_tokens': max_tokens,
            },
            timeout=timeout,
        )
        result = resp.json()
        if resp.status_code != 200:
            err = result.get('error', {})
            return False, err.get('message', 'AI 服务暂时不可用')
        reply = result['choices'][0]['message']['content']
        return True, (reply or '').strip()
    except requests.Timeout:
        return False, '请求超时，请稍后再试'
    except Exception:
        current_app.logger.exception('DeepSeek API error')
        return False, 'AI 服务异常，请稍后再试'


def chat_with_system(
    system: str,
    user: str,
    *,
    temperature: float = 0.7,
    max_tokens: int = 1024,
) -> tuple[bool, str]:
    return chat(
        [
            {'role': 'system', 'content': system},
            {'role': 'user', 'content': truncate_text(user)},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )


def site_title() -> str:
    return current_app.config.get('H3BLOG_TITLE', '佳伟笔记')


def base_system_prompt(extra: str = '') -> str:
    prompt = (
        f'你是「{site_title()}」的智能助手，语气友好、简洁专业。'
        '回答技术、学习、博客相关问题；不确定时请诚实说明，不要编造信息。'
    )
    if extra:
        prompt += extra
    return prompt


def chat_stream(messages: list[dict[str, str]], *, temperature: float = 0.7, max_tokens: int = 1024):
    """流式生成，yield SSE 数据块"""
    if not is_configured():
        yield 'data: ' + '{"error":"未配置 API Key"}\n\n'
        return
    try:
        resp = requests.post(
            DEEPSEEK_API_URL,
            headers={
                'Authorization': f'Bearer {_api_key()}',
                'Content-Type': 'application/json',
            },
            json={
                'model': _model(),
                'messages': messages,
                'temperature': temperature,
                'max_tokens': max_tokens,
                'stream': True,
            },
            timeout=120,
            stream=True,
        )
        if resp.status_code != 200:
            yield 'data: ' + '{"error":"AI 服务不可用"}\n\n'
            return
        for line in resp.iter_lines(decode_unicode=True):
            if not line or not line.startswith('data:'):
                continue
            payload = line[5:].strip()
            if payload == '[DONE]':
                yield 'data: [DONE]\n\n'
                break
            yield f'data: {payload}\n\n'
    except Exception:
        current_app.logger.exception('DeepSeek stream error')
        yield 'data: ' + '{"error":"流式请求异常"}\n\n'

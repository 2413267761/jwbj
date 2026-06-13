import requests
from flask import request, current_app

from app.util.ajax_result import R
from .. import main as main_bp

DEEPSEEK_API_URL = 'https://api.deepseek.com/chat/completions'
MAX_MESSAGES = 20
MAX_CONTENT_LEN = 2000


@main_bp.route('/ai/chat/', methods=['POST'])
def ai_chat():
    api_key = current_app.config.get('H3BLOG_DEEPSEEK_API_KEY', '')
    if not api_key:
        return R.error(msg='智能问答服务未配置')

    data = request.get_json(silent=True) or {}
    messages = data.get('messages', [])
    if not messages:
        return R.error(msg='请输入问题')

    if len(messages) > MAX_MESSAGES:
        messages = messages[-MAX_MESSAGES:]

    system_prompt = {
        'role': 'system',
        'content': (
            f'你是「{current_app.config.get("H3BLOG_TITLE", "佳伟笔记")}」的智能问答助手，'
            '语气友好、简洁专业。回答技术、学习、博客相关问题，'
            '不确定时请诚实说明，不要编造信息。'
        ),
    }
    payload_messages = [system_prompt]
    for msg in messages:
        role = msg.get('role', '')
        content = (msg.get('content') or '').strip()
        if role not in ('user', 'assistant') or not content:
            continue
        if len(content) > MAX_CONTENT_LEN:
            content = content[:MAX_CONTENT_LEN]
        payload_messages.append({'role': role, 'content': content})

    if len(payload_messages) < 2:
        return R.error(msg='请输入有效问题')

    model = current_app.config.get('H3BLOG_DEEPSEEK_MODEL', 'deepseek-chat')
    try:
        resp = requests.post(
            DEEPSEEK_API_URL,
            headers={
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json',
            },
            json={
                'model': model,
                'messages': payload_messages,
                'temperature': 0.7,
                'max_tokens': 1024,
            },
            timeout=60,
        )
        result = resp.json()
        if resp.status_code != 200:
            err = result.get('error', {})
            return R.error(msg=err.get('message', 'AI 服务暂时不可用'))
        reply = result['choices'][0]['message']['content']
        return R.success({'reply': reply}, msg='ok')
    except requests.Timeout:
        return R.error(msg='请求超时，请稍后再试')
    except Exception:
        current_app.logger.exception('DeepSeek API error')
        return R.error(msg='AI 服务异常，请稍后再试')

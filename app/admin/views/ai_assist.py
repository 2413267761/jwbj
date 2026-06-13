"""后台 AI 写作助手"""
from flask import request
from flask_login import login_required

from app.admin import admin
from app.model import Tag
from app.util.ajax_result import R
from app.util.deepseek import chat_with_system, check_rate_limit, is_configured, truncate_text


@admin.route('/ai/assist', methods=['POST'])
@login_required
def ai_assist():
    if not is_configured():
        return R.error(msg='请先在 .env 配置 H3BLOG_DEEPSEEK_API_KEY')
    if not check_rate_limit('admin_assist', max_calls=60):
        return R.error(msg='AI 请求过于频繁，请稍后再试')

    data = request.get_json(silent=True) or request.form
    task = (data.get('task') or '').strip()
    title = (data.get('title') or '').strip()
    content = truncate_text((data.get('content') or '').strip(), 10000)
    summary = (data.get('summary') or '').strip()

    if not content and task not in ('seo',):
        return R.error(msg='请先填写文章内容')

    prompts = {
        'summary': (
            '根据文章标题和正文，生成 80～150 字的中文摘要，适合作为博客简介。只输出摘要正文，不要引号或标题。',
            f'标题：{title}\n\n正文：\n{content}',
        ),
        'tags': (
            '根据文章内容推荐 3～6 个中文标签，用英文逗号分隔，只输出标签名，不要编号和解释。',
            f'标题：{title}\n\n正文：\n{content}',
        ),
        'polish': (
            '你是技术博客编辑。润色以下 Markdown 文章：改进表达和结构，保持技术准确，直接输出完整 Markdown。',
            content,
        ),
        'seo': (
            '根据文章生成 SEO 信息。严格按 JSON 输出，不要 markdown 代码块：'
            '{"title":"SEO标题≤60字","description":"描述≤150字","keywords":"关键词,逗号分隔"}',
            f'标题：{title}\n摘要：{summary}\n\n正文节选：\n{truncate_text(content, 3000)}',
        ),
        'title': (
            '根据文章内容生成 3 个吸引人的博客标题，每行一个，不要编号。',
            f'当前标题：{title}\n\n正文：\n{truncate_text(content, 4000)}',
        ),
    }

    if task not in prompts:
        return R.error(msg='不支持的任务类型')

    system, user = prompts[task]
    ok, reply = chat_with_system(system, user, max_tokens=2500)
    if not ok:
        return R.error(msg=reply)

    result = {'reply': reply, 'task': task}
    if task == 'tags':
        existing = {t.name for t in Tag.query.filter(Tag.deleted == 0).all()}
        suggested = [x.strip() for x in reply.replace('，', ',').split(',') if x.strip()]
        result['tags'] = suggested
        result['known'] = [t for t in suggested if t in existing]
    if task == 'seo':
        import json
        import re
        try:
            m = re.search(r'\{.*\}', reply, re.DOTALL)
            result['seo'] = json.loads(m.group()) if m else {}
        except json.JSONDecodeError:
            result['seo'] = {}

    return R.success(result)

"""前台 AI 功能接口"""
import json
import re

from flask import request, current_app

from app.ext import db
from app.model import Article, Category, Tag
from app.util.ajax_result import R
from app.util.deepseek import (
    base_system_prompt,
    chat,
    chat_with_system,
    check_rate_limit,
    is_configured,
    truncate_text,
)
from .. import main as main_bp

MAX_MESSAGES = 20
MAX_USER_LEN = 2000


def _require_ai(scope: str = 'default'):
    if not is_configured():
        return R.error(msg='智能服务未配置，请在 .env 设置 H3BLOG_DEEPSEEK_API_KEY')
    if not check_rate_limit(scope):
        return R.error(msg='请求过于频繁，请稍后再试')
    return None


def _article_context(article: Article, include_hidden: bool = False) -> str:
    parts = [
        f'标题：{article.title}',
        f'分类：{article.category.title if article.category else ""}',
        f'摘要：{article.summary or ""}',
    ]
    content = article.content or ''
    if len(content) < 100 and article.content_html:
        content = re.sub(r'<[^>]+>', '', article.content_html)
    parts.append(f'正文：{truncate_text(content, 6000)}')
    if include_hidden and article.h_content:
        parts.append(f'隐藏/会员内容：{truncate_text(article.h_content, 2000)}')
    return '\n'.join(parts)


@main_bp.route('/ai/chat/', methods=['POST'])
def ai_chat():
    err = _require_ai('chat')
    if err:
        return err

    data = request.get_json(silent=True) or {}
    messages = data.get('messages', [])
    if not messages:
        return R.error(msg='请输入问题')
    if len(messages) > MAX_MESSAGES:
        messages = messages[-MAX_MESSAGES:]

    payload = [{'role': 'system', 'content': base_system_prompt()}]
    for msg in messages:
        role = msg.get('role', '')
        content = (msg.get('content') or '').strip()
        if role not in ('user', 'assistant') or not content:
            continue
        if len(content) > MAX_USER_LEN:
            content = content[:MAX_USER_LEN]
        payload.append({'role': role, 'content': content})

    if len(payload) < 2:
        return R.error(msg='请输入有效问题')

    ok, reply = chat(payload)
    if not ok:
        return R.error(msg=reply)
    return R.success({'reply': reply}, msg='ok')


@main_bp.route('/ai/article/', methods=['POST'])
def ai_article():
    """文章页：总结 / 要点 / 提问 / 试读导读 / 习题"""
    err = _require_ai('article')
    if err:
        return err

    data = request.get_json(silent=True) or {}
    article_id = data.get('article_id')
    action = (data.get('action') or 'summary').strip()
    question = (data.get('question') or '').strip()

    article = Article.query.filter(Article.id == article_id, Article.deleted == 0, Article.state == 1).first()
    if not article:
        return R.error(msg='文章不存在')

    ctx = _article_context(article, include_hidden=action in ('exercises', 'trial'))
    prompts = {
        'summary': (
            '请用 3 句话总结以下文章，面向初学者，简洁易懂。',
            ctx,
        ),
        'points': (
            '请列出这篇文章的 5 个核心要点，使用有序列表，每条一行。',
            ctx,
        ),
        'audience': (
            '说明这篇文章适合什么水平的读者阅读，以及阅读前需要哪些基础知识。控制在 150 字内。',
            ctx,
        ),
        'trial': (
            '这篇文章包含会员/付费隐藏内容。请根据公开部分写一段 120 字以内的试读导读，吸引读者继续阅读，不要泄露隐藏内容细节。',
            ctx,
        ),
        'exercises': (
            '根据文章内容（含隐藏部分若提供）出 3 道思考题或面试题，附简要参考答案。',
            ctx,
        ),
        'ask': (
            base_system_prompt('请仅根据提供的文章内容回答问题；文中没有的信息请明确说不知道。'),
            f'{ctx}\n\n读者问题：{question or "请概括本文"}',
        ),
    }
    if action not in prompts:
        return R.error(msg='不支持的操作')

    system, user = prompts[action]
    if action == 'ask' and not question:
        return R.error(msg='请输入问题')

    from app.util.enhance_services import ai_cache_get, ai_cache_set, ai_cache_key
    cache_payload = {'article_id': article_id, 'action': action, 'question': question}
    ck = ai_cache_key('ai_article', cache_payload)
    cached = ai_cache_get(ck)
    if cached:
        return R.success({'reply': cached, 'action': action, 'cached': True})

    ok, reply = chat_with_system(system, user, max_tokens=1500)
    if not ok:
        return R.error(msg=reply)
    ai_cache_set(ck, reply)
    db.session.commit()
    return R.success({'reply': reply, 'action': action})


@main_bp.route('/ai/search/', methods=['POST'])
def ai_search():
    """搜索增强：基于候选文章给出阅读建议"""
    err = _require_ai('search')
    if err:
        return err

    data = request.get_json(silent=True) or {}
    keyword = (data.get('q') or '').strip()
    if not keyword:
        return R.error(msg='请输入搜索词')

    from sqlalchemy import or_

    candidates = (
        Article.query.filter(
            or_(Article.title.like(f'%{keyword}%'), Article.summary.like(f'%{keyword}%'), Article.content.like(f'%{keyword}%')),
            Article.state == 1,
            Article.deleted == 0,
        )
        .order_by(Article.publish_time.desc())
        .limit(15)
        .all()
    )
    if not candidates:
        return R.success({'reply': f'站内暂无与「{keyword}」明显相关的文章，可尝试换个关键词。', 'ids': []})

    lines = []
    for a in candidates:
        lines.append(f'- id={a.id} | {a.title} | 摘要:{(a.summary or "")[:80]}')
    catalog = '\n'.join(lines)

    ok, reply = chat_with_system(
        '你是站内搜索助手。根据用户搜索词和文章列表，推荐最相关的 1～3 篇文章并说明理由。'
        '输出格式：先一句话总评，再列出推荐文章标题。不要编造列表外的文章。',
        f'搜索词：{keyword}\n\n候选文章：\n{catalog}',
        max_tokens=800,
    )
    if not ok:
        return R.error(msg=reply)
    return R.success({'reply': reply, 'ids': [a.id for a in candidates[:5]]})


@main_bp.route('/ai/category/', methods=['POST'])
def ai_category():
    """专题/分类学习路线"""
    err = _require_ai('category')
    if err:
        return err

    data = request.get_json(silent=True) or {}
    category_id = data.get('category_id')
    level = (data.get('level') or '初学者').strip()
    question = (data.get('question') or '').strip()

    category = Category.query.filter(Category.id == category_id, Category.deleted == 0).first()
    if not category:
        return R.error(msg='分类不存在')

    articles = category.articles(page=1, is_page=False, per_page=30)
    if not articles:
        articles = []

    lines = [f'专题：{category.title}', f'描述：{category.desp or category.remark or ""}']
    for a in articles:
        lines.append(f'- {a.title} | {(a.summary or "")[:60]}')

    user_msg = f'学习者水平：{level}\n文章列表：\n' + '\n'.join(lines)
    if question:
        user_msg += f'\n\n用户问题：{question}'
    else:
        user_msg += '\n\n请给出分阶段学习路线（第1周、第2周…），并标注推荐阅读顺序。'

    ok, reply = chat_with_system(
        base_system_prompt('你擅长制定技术学习路线，结合提供的专题文章列表给出可执行计划。'),
        user_msg,
        max_tokens=1500,
    )
    if not ok:
        return R.error(msg=reply)
    return R.success({'reply': reply})


@main_bp.route('/ai/subject/', methods=['POST'])
def ai_subject():
    """专题合集页：全站学习规划"""
    err = _require_ai('subject')
    if err:
        return err

    data = request.get_json(silent=True) or {}
    question = (data.get('question') or '帮我规划一个入门学习路线').strip()

    cats = Category.query.filter(Category.deleted == 0, Category.visible == 1, Category.parent_id == None).order_by(Category.order_num).all()
    lines = []
    for c in cats:
        cnt = c.articles_count()
        lines.append(f'- {c.title}（{cnt} 篇）')

    ok, reply = chat_with_system(
        base_system_prompt('根据站点专题列表，为学习者制定跨专题的学习顺序建议。'),
        f'站点专题：\n' + '\n'.join(lines) + f'\n\n用户问题：{question}',
        max_tokens=1200,
    )
    if not ok:
        return R.error(msg=reply)
    return R.success({'reply': reply})


@main_bp.route('/ai/comment/', methods=['POST'])
def ai_comment():
    """评论：垃圾检测 + 回复建议"""
    err = _require_ai('comment')
    if err:
        return err

    data = request.get_json(silent=True) or {}
    content = (data.get('content') or '').strip()
    article_title = (data.get('article_title') or '').strip()
    action = (data.get('action') or 'check').strip()

    if not content:
        return R.error(msg='请输入评论内容')
    if len(content) > 1000:
        content = content[:1000]

    if action == 'check':
        ok, reply = chat_with_system(
            '你是评论审核助手。判断评论是否为垃圾广告/无关内容。'
            '只输出 JSON：{"safe":true/false,"reason":"简短原因"}，不要其他文字。',
            content,
            temperature=0.2,
            max_tokens=200,
        )
        if not ok:
            return R.error(msg=reply)
        try:
            m = re.search(r'\{.*\}', reply, re.DOTALL)
            parsed = json.loads(m.group()) if m else {'safe': True, 'reason': ''}
        except json.JSONDecodeError:
            parsed = {'safe': True, 'reason': ''}
        return R.success(parsed)

    ok, reply = chat_with_system(
        f'你是博客作者助手。文章标题：{article_title}。根据读者评论草拟一条友好、专业的回复（80～200字），标注为博主口吻。',
        f'读者评论：{content}',
        max_tokens=400,
    )
    if not ok:
        return R.error(msg=reply)
    return R.success({'reply': reply})


@main_bp.route('/ai/tool/', methods=['POST'])
def ai_tool():
    """在线工具：cron / 代码解释 / markdown 润色"""
    err = _require_ai('tool')
    if err:
        return err

    data = request.get_json(silent=True) or {}
    tool = (data.get('tool') or '').strip()
    content = (data.get('content') or '').strip()
    if not content:
        return R.error(msg='请输入内容')

    content = truncate_text(content, 8000)
    prompts = {
        'cron': (
            '将用户的自然语言描述转换为标准 Cron 表达式（Linux crontab 五段式）。'
            '输出格式：第一行是表达式，第二行起用中文解释每个字段含义。只输出结果，不要废话。',
            content,
        ),
        'code': (
            '你是编程讲师。解释以下代码的功能、关键逻辑，并指出可改进点。使用 Markdown，适合初学者。',
            content,
        ),
        'markdown': (
            '你是技术博客编辑。优化以下 Markdown 的排版与表达，保持原意和技术准确性，直接输出优化后的 Markdown。',
            content,
        ),
    }
    if tool not in prompts:
        return R.error(msg='不支持的工具类型')

    system, user = prompts[tool]
    ok, reply = chat_with_system(system, user, max_tokens=2000)
    if not ok:
        return R.error(msg=reply)
    return R.success({'reply': reply, 'tool': tool})


def enhance_search_tip(keyword: str) -> str | None:
    """供 search 视图同步调用的搜索建议（失败时返回 None）"""
    if not is_configured() or not keyword or not check_rate_limit('search_sync'):
        return None
    from sqlalchemy import or_

    candidates = (
        Article.query.filter(
            or_(Article.title.like(f'%{keyword}%'), Article.summary.like(f'%{keyword}%')),
            Article.state == 1,
            Article.deleted == 0,
        )
        .order_by(Article.publish_time.desc())
        .limit(10)
        .all()
    )
    if not candidates:
        return None
    lines = [f'- {a.title}' for a in candidates]
    ok, reply = chat_with_system(
        '用一两句话告诉用户站内哪些文章最相关，语气简洁。',
        f'搜索：{keyword}\n文章：\n' + '\n'.join(lines),
        max_tokens=300,
    )
    return reply if ok else None


@main_bp.route('/ai/stream/', methods=['POST'])
def ai_stream():
    """SSE 流式输出"""
    from flask import Response
    from app.util.deepseek import chat_stream

    if not is_configured():
        return R.error(msg='智能服务未配置')
    if not check_rate_limit('stream'):
        return R.error(msg='请求过于频繁')

    data = request.get_json(silent=True) or {}
    question = (data.get('question') or data.get('content') or '').strip()
    if not question:
        return R.error(msg='请输入问题')
    if len(question) > MAX_USER_LEN:
        question = question[:MAX_USER_LEN]

    messages = [
        {'role': 'system', 'content': base_system_prompt()},
        {'role': 'user', 'content': question},
    ]

    def generate():
        for chunk in chat_stream(messages, max_tokens=1500):
            yield chunk

    return Response(generate(), mimetype='text/event-stream')

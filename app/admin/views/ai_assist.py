"""后台 AI 写作助手"""

from flask import request

from flask_login import login_required



from app.admin import admin

from app.model import Tag

from app.util.ajax_result import R

from app.util.deepseek import chat_with_system, check_rate_limit, is_configured, truncate_text

from app.util.volc_image import (

    build_cover_prompt,

    generate_image,

    is_configured as image_configured,

    save_image_to_uploads,

)





@admin.route('/ai/assist', methods=['POST'])

@login_required

def ai_assist():

    data = request.get_json(silent=True) or request.form

    task = (data.get('task') or '').strip()

    title = (data.get('title') or '').strip()

    content = truncate_text((data.get('content') or '').strip(), 10000)

    summary = (data.get('summary') or '').strip()



    if task == 'cover':

        if not image_configured():

            return R.error(msg='请先在 .env 配置 VOLC_ARK_API_KEY 或 VOLC_ACCESS_KEY/VOLC_SECRET_KEY')

        if not check_rate_limit('admin_cover', max_calls=20):

            return R.error(msg='封面生成过于频繁，请稍后再试')

        if not title and not content and not summary:

            return R.error(msg='请先填写标题或正文')



        image_prompt = build_cover_prompt(title, summary, content)

        if is_configured():

            ok, llm_prompt = chat_with_system(

                '你是视觉设计师。根据博客文章信息，写一段中文文生图提示词（80字以内），'

                '描述封面画面：主体、风格、色调、构图。不要文字水印，不要编号说明，只输出提示词。',

                f'标题：{title}\n摘要：{summary}\n\n正文节选：\n{truncate_text(content, 1500)}',

                max_tokens=300,

            )

            if ok and llm_prompt:

                image_prompt = llm_prompt.strip()



        ok, image_data = generate_image(image_prompt, width=1328, height=1328)

        if not ok:

            return R.error(msg=image_data if isinstance(image_data, str) else '封面生成失败')



        ok, thumbnail_url = save_image_to_uploads(image_data)

        if not ok:

            return R.error(msg=thumbnail_url if isinstance(thumbnail_url, str) else '封面保存失败')



        return R.success({

            'task': task,

            'thumbnail': thumbnail_url,

            'prompt': image_prompt,

            'reply': '封面已生成',

        })



    if not is_configured():

        return R.error(msg='请先在 .env 配置 H3BLOG_DEEPSEEK_API_KEY')

    if not check_rate_limit('admin_assist', max_calls=60):

        return R.error(msg='AI 请求过于频繁，请稍后再试')



    if not content and task not in ('seo', 'draft'):

        return R.error(msg='请先填写文章内容')



    existing_tags = [

        t.name for t in Tag.query.filter(Tag.deleted == 0, Tag.visible == True).order_by(Tag.name).all()

    ]



    prompts = {

        'summary': (

            '根据文章标题和正文，生成 80～150 字的中文摘要，适合作为博客简介。只输出摘要正文，不要引号或标题。',

            f'标题：{title}\n\n正文：\n{content}',

        ),

        'tags': None,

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

        'draft': (

            '你是技术博客作者。根据用户给出的主题，生成一篇完整的 Markdown 技术博客草稿。'

            '包含：一级标题、引言、3～5 个小节（二级标题）、代码示例（如适用）、总结。'

            '语气专业友好，适合初学者。只输出 Markdown，不要额外说明。',

            f'主题：{(data.get("topic") or title or "技术入门").strip()}',

        ),

    }



    if task == 'tags':

        if not existing_tags:

            return R.error(msg='请先在「标签管理」中添加标签')

        tag_pool = '、'.join(existing_tags[:80])

        system = (

            '你是博客编辑。只能从下列已有标签中选取 3～6 个与文章最相关的标签。'

            '禁止输出列表以外的标签。多个标签用英文逗号分隔，不要编号和解释。\n'

            f'可选标签：{tag_pool}'

        )

        user = f'标题：{title}\n\n正文：\n{content}'

        ok, reply = chat_with_system(system, user, max_tokens=500)

        if not ok:

            return R.error(msg=reply)

        existing_set = set(existing_tags)

        matched = []

        for part in reply.replace('，', ',').split(','):

            name = part.strip().strip('"\'')

            if name in existing_set and name not in matched:

                matched.append(name)

        if not matched:

            return R.error(msg='未匹配到标签库中的标签，请稍后重试或手动选择')

        return R.success({

            'reply': ','.join(matched),

            'tags': matched,

            'task': task,

        })



    if task not in prompts:

        return R.error(msg='不支持的任务类型')



    if task == 'draft':

        system, user = prompts['draft']

        ok, reply = chat_with_system(system, user, max_tokens=4000)

        if not ok:

            return R.error(msg=reply)

        import re

        draft_title = title

        m = re.search(r'^#\s+(.+)$', reply, re.MULTILINE)

        if m:

            draft_title = m.group(1).strip()

        return R.success({'reply': reply, 'task': task, 'title': draft_title})



    system, user = prompts[task]

    ok, reply = chat_with_system(system, user, max_tokens=2500)

    if not ok:

        return R.error(msg=reply)



    result = {'reply': reply, 'task': task}

    if task == 'title':

        import re

        titles = []

        for line in reply.splitlines():

            line = line.strip()

            if not line:

                continue

            line = re.sub(r'^[\d]+[.\)、]\s*', '', line)

            line = re.sub(r'^[-*•]\s*', '', line)

            if line:

                titles.append(line)

        result['titles'] = titles[:5]

    if task == 'seo':

        import json

        import re

        try:

            m = re.search(r'\{.*\}', reply, re.DOTALL)

            result['seo'] = json.loads(m.group()) if m else {}

        except json.JSONDecodeError:

            result['seo'] = {}



    return R.success(result)



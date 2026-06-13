"""火山方舟 AI 创作台"""
from flask import render_template, request

from app.util import build_template_path
from app.util.ajax_result import R
from app.util.ark_studio import (
    create_video_task,
    generate_image,
    get_video_task,
    is_configured,
    vision_analyze,
)
from app.util.deepseek import check_rate_limit
from .. import main as main_bp


@main_bp.route('/ai-studio/')
def ai_studio_page():
    if not is_configured():
        return render_template(
            build_template_path('ark_studio.html'),
            ark_configured=False,
        )
    return render_template(build_template_path('ark_studio.html'), ark_configured=True)


@main_bp.route('/ai-studio/vision/', methods=['POST'])
def ai_studio_vision():
    if not is_configured():
        return R.error(msg='未配置 VOLC_ARK_API_KEY')
    if not check_rate_limit('ark_vision', max_calls=20):
        return R.error(msg='请求过于频繁')

    data = request.get_json(silent=True) or {}
    image_url = (data.get('image_url') or '').strip()
    image_base64 = (data.get('image_base64') or '').strip()
    question = (data.get('question') or '你看见了什么？').strip()[:500]

    if image_base64:
        image_url = image_base64 if image_base64.startswith('data:') else f'data:image/jpeg;base64,{image_base64}'
    if not image_url:
        return R.error(msg='请上传图片或填写链接')

    ok, reply = vision_analyze(image_url, question)
    if not ok:
        return R.error(msg=reply)
    return R.success({'reply': reply})


@main_bp.route('/ai-studio/image/', methods=['POST'])
def ai_studio_image():
    if not is_configured():
        return R.error(msg='未配置 VOLC_ARK_API_KEY')
    if not check_rate_limit('ark_image', max_calls=10):
        return R.error(msg='生图请求过于频繁')

    data = request.get_json(silent=True) or {}
    prompt = (data.get('prompt') or '').strip()
    size = (data.get('size') or '2K').strip()
    if size not in ('1K', '2K', '1024x1024', '2048x2048'):
        size = '2K'

    ok, result = generate_image(prompt, size=size)
    if not ok:
        return R.error(msg=result if isinstance(result, str) else '生图失败')
    return R.success(result)


@main_bp.route('/ai-studio/video/', methods=['POST'])
def ai_studio_video_create():
    if not is_configured():
        return R.error(msg='未配置 VOLC_ARK_API_KEY')
    if not check_rate_limit('ark_video', max_calls=5):
        return R.error(msg='视频任务创建过于频繁')

    data = request.get_json(silent=True) or {}
    prompt = (data.get('prompt') or '').strip()
    references = data.get('references') or []

    ok, result = create_video_task(
        prompt,
        ratio=(data.get('ratio') or '16:9'),
        duration=int(data.get('duration') or 8),
        generate_audio=bool(data.get('generate_audio')),
        references=references,
    )
    if not ok:
        return R.error(msg=result if isinstance(result, str) else '创建失败')
    return R.success(result)


@main_bp.route('/ai-studio/video/<task_id>/')
def ai_studio_video_status(task_id):
    if not is_configured():
        return R.error(msg='未配置 VOLC_ARK_API_KEY')
    ok, result = get_video_task(task_id)
    if not ok:
        return R.error(msg=result if isinstance(result, str) else '查询失败')
    return R.success(result)

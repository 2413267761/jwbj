(function () {
    'use strict';

    function csrf() {
        var m = document.querySelector('meta[name="csrf-token"]');
        return m ? m.getAttribute('content') : '';
    }

    function esc(t) {
        var d = document.createElement('div');
        d.textContent = t;
        return d.innerHTML;
    }

    function fmt(t) {
        return esc(t).replace(/\n/g, '<br>');
    }

    function post(url, body) {
        return fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf() },
            body: JSON.stringify(body || {}),
        }).then(function (r) { return r.json(); });
    }

    function get(url) {
        return fetch(url, { headers: { 'X-CSRFToken': csrf() } }).then(function (r) { return r.json(); });
    }

    function setResult(el, html) {
        if (el) el.innerHTML = html;
    }

    function loading() {
        return '<div class="bp-ark-loading"><i class="fa fa-spinner fa-spin"></i> 处理中，请稍候...</div>';
    }

    // Tabs
    document.querySelectorAll('[data-ark-tab]').forEach(function (tab) {
        tab.addEventListener('click', function () {
            var name = tab.getAttribute('data-ark-tab');
            document.querySelectorAll('[data-ark-tab]').forEach(function (t) { t.classList.remove('active'); });
            document.querySelectorAll('[data-ark-pane]').forEach(function (p) { p.classList.remove('active'); });
            tab.classList.add('active');
            var pane = document.querySelector('[data-ark-pane="' + name + '"]');
            if (pane) pane.classList.add('active');
        });
    });

    // Vision upload
    var visionFile = document.getElementById('ark-vision-file');
    var visionPreview = document.getElementById('ark-vision-preview');
    var visionImg = document.getElementById('ark-vision-img');
    var visionData = '';

    function showVision(src, dataUrl) {
        visionData = dataUrl || '';
        if (visionImg) {
            visionImg.src = src;
            visionImg.style.display = 'block';
        }
        var empty = visionPreview && visionPreview.querySelector('.bp-ark-preview-empty');
        if (empty) empty.style.display = 'none';
    }

    if (visionPreview && visionFile) {
        visionPreview.addEventListener('click', function () { visionFile.click(); });
        visionFile.addEventListener('change', function () {
            var f = visionFile.files && visionFile.files[0];
            if (!f) return;
            var reader = new FileReader();
            reader.onload = function (e) { showVision(e.target.result, e.target.result); };
            reader.readAsDataURL(f);
        });
        visionPreview.addEventListener('dragover', function (e) { e.preventDefault(); });
        visionPreview.addEventListener('drop', function (e) {
            e.preventDefault();
            var f = e.dataTransfer.files && e.dataTransfer.files[0];
            if (f) {
                var reader = new FileReader();
                reader.onload = function (ev) { showVision(ev.target.result, ev.target.result); };
                reader.readAsDataURL(f);
            }
        });
    }

    var loadUrlBtn = document.getElementById('ark-vision-load-url');
    if (loadUrlBtn) {
        loadUrlBtn.addEventListener('click', function () {
            var url = (document.getElementById('ark-vision-url').value || '').trim();
            if (!url) { showToast('请输入图片链接', 'warn'); return; }
            visionData = '';
            showVision(url, '');
            visionData = url;
        });
    }

    var videoPollTimer = null;

    function pollVideo(taskId, outEl) {
        if (videoPollTimer) clearInterval(videoPollTimer);
        var tries = 0;
        videoPollTimer = setInterval(function () {
            tries += 1;
            if (tries > 60) {
                clearInterval(videoPollTimer);
                setResult(outEl, '<span class="bp-ark-error">轮询超时，请稍后手动刷新任务</span>');
                return;
            }
            get('/ai-studio/video/' + encodeURIComponent(taskId) + '/').then(function (res) {
                if (res.code !== 0 || !res.data) {
                    setResult(outEl, '<span class="bp-ark-error">' + esc(res.msg || '查询失败') + '</span>');
                    clearInterval(videoPollTimer);
                    return;
                }
                var d = res.data;
                var st = d.status || '';
                if (st === 'succeeded' && d.video_url) {
                    clearInterval(videoPollTimer);
                    setResult(outEl,
                        '<p class="text-success">视频生成成功</p>' +
                        '<video controls class="bp-ark-video" src="' + esc(d.video_url) + '"></video>' +
                        '<p class="mt-2"><a href="' + esc(d.video_url) + '" target="_blank" rel="noopener">下载视频</a>（链接约 24 小时有效）</p>');
                } else if (st === 'failed' || st === 'expired' || st === 'cancelled') {
                    clearInterval(videoPollTimer);
                    setResult(outEl, '<span class="bp-ark-error">任务结束：' + esc(st) + (d.error ? ' — ' + esc(d.error) : '') + '</span>');
                } else {
                    setResult(outEl, '<div class="bp-ark-loading"><i class="fa fa-spinner fa-spin"></i> 状态：' + esc(st || '处理中') + '（' + tries + '/60）</div>');
                }
            });
        }, 10000);
    }

    document.querySelectorAll('[data-ark-action]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var action = btn.getAttribute('data-ark-action');
            btn.disabled = true;

            if (action === 'vision') {
                var out = document.getElementById('ark-vision-result');
                var q = (document.getElementById('ark-vision-q').value || '').trim();
                var urlInput = (document.getElementById('ark-vision-url').value || '').trim();
                var payload = { question: q };
                if (visionData && visionData.indexOf('data:') === 0) {
                    payload.image_base64 = visionData;
                } else if (visionData) {
                    payload.image_url = visionData;
                } else if (urlInput) {
                    payload.image_url = urlInput;
                } else {
                    showToast('请上传图片或填写链接', 'warn');
                    btn.disabled = false;
                    return;
                }
                setResult(out, loading());
                post('/ai-studio/vision/', payload).then(function (res) {
                    if (res.code === 0) setResult(out, '<div class="bp-ark-text">' + fmt(res.data.reply) + '</div>');
                    else setResult(out, '<span class="bp-ark-error">' + esc(res.msg) + '</span>');
                }).catch(function () {
                    setResult(out, '<span class="bp-ark-error">网络错误</span>');
                }).finally(function () { btn.disabled = false; });
            }

            if (action === 'image') {
                var outImg = document.getElementById('ark-image-result');
                var prompt = (document.getElementById('ark-image-prompt').value || '').trim();
                if (!prompt) { showToast('请输入描述', 'warn'); btn.disabled = false; return; }
                setResult(outImg, loading());
                post('/ai-studio/image/', {
                    prompt: prompt,
                    size: document.getElementById('ark-image-size').value,
                }).then(function (res) {
                    if (res.code === 0 && res.data && res.data.url) {
                        setResult(outImg, '<img class="bp-ark-gen-img" src="' + esc(res.data.url) + '" alt="生成图"><p class="mt-2"><a href="' + esc(res.data.url) + '" target="_blank" rel="noopener">打开原图</a></p>');
                    } else {
                        setResult(outImg, '<span class="bp-ark-error">' + esc(res.msg || '失败') + '</span>');
                    }
                }).catch(function () {
                    setResult(outImg, '<span class="bp-ark-error">网络错误</span>');
                }).finally(function () { btn.disabled = false; });
            }

            if (action === 'video') {
                var outVid = document.getElementById('ark-video-result');
                var vprompt = (document.getElementById('ark-video-prompt').value || '').trim();
                if (!vprompt) { showToast('请输入视频描述', 'warn'); btn.disabled = false; return; }
                var refs = [];
                var img1 = (document.getElementById('ark-ref-img1').value || '').trim();
                var img2 = (document.getElementById('ark-ref-img2').value || '').trim();
                var vid = (document.getElementById('ark-ref-video').value || '').trim();
                var aud = (document.getElementById('ark-ref-audio').value || '').trim();
                if (img1) refs.push({ type: 'image', url: img1, role: 'reference_image' });
                if (img2) refs.push({ type: 'image', url: img2, role: 'reference_image' });
                if (vid) refs.push({ type: 'video', url: vid, role: 'reference_video' });
                if (aud) refs.push({ type: 'audio', url: aud, role: 'reference_audio' });
                setResult(outVid, loading());
                post('/ai-studio/video/', {
                    prompt: vprompt,
                    ratio: document.getElementById('ark-video-ratio').value,
                    duration: parseInt(document.getElementById('ark-video-duration').value, 10) || 8,
                    generate_audio: document.getElementById('ark-video-audio').checked,
                    references: refs,
                }).then(function (res) {
                    if (res.code === 0 && res.data && res.data.task_id) {
                        setResult(outVid, '<p>任务已创建：<code>' + esc(res.data.task_id) + '</code></p><div class="bp-ark-loading">排队生成中...</div>');
                        pollVideo(res.data.task_id, outVid);
                    } else {
                        setResult(outVid, '<span class="bp-ark-error">' + esc(res.msg || '创建失败') + '</span>');
                    }
                }).catch(function () {
                    setResult(outVid, '<span class="bp-ark-error">网络错误</span>');
                }).finally(function () { btn.disabled = false; });
            }
        });
    });
})();

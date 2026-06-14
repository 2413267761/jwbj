(function () {
    var videoUrl = '';
    var uploading = false;

    function csrfToken() {
        var m = document.querySelector('meta[name="csrf-token"]');
        return m ? m.getAttribute('content') : '';
    }

    function showResult(msg, ok) {
        var el = document.getElementById('shorts-result');
        if (!el) return;
        el.style.display = 'block';
        el.className = 'bp-submit-result ' + (ok ? 'bp-submit-result--ok' : 'bp-submit-result--err');
        el.textContent = msg;
    }

    function renderVideo() {
        var box = document.getElementById('shorts-video-preview');
        if (!box) return;
        if (!videoUrl) {
            box.innerHTML = '';
            return;
        }
        box.innerHTML = '<div class="bp-life-preview-video">' +
            '<video src="' + videoUrl + '" controls></video>' +
            '<button type="button" class="bp-life-preview-remove" id="shorts-video-remove">&times;</button></div>';
        var rm = document.getElementById('shorts-video-remove');
        if (rm) rm.addEventListener('click', function () { videoUrl = ''; renderVideo(); });
    }

    function uploadFile(file, cb) {
        var fd = new FormData();
        fd.append('file', file);
        var xhr = new XMLHttpRequest();
        xhr.open('POST', '/shorts/upload-file/');
        xhr.setRequestHeader('X-CSRFToken', csrfToken());
        xhr.onload = function () {
            try {
                cb(JSON.parse(xhr.responseText));
            } catch (e) {
                cb({ code: 1, msg: '上传失败' });
            }
        };
        xhr.onerror = function () { cb({ code: 1, msg: '网络错误' }); };
        xhr.send(fd);
    }

    var videoInput = document.getElementById('shorts-video-input');
    if (videoInput) {
        videoInput.addEventListener('change', function () {
            var file = (videoInput.files || [])[0];
            videoInput.value = '';
            if (!file) return;
            uploading = true;
            showResult('视频上传中…', true);
            uploadFile(file, function (res) {
                uploading = false;
                if (res.code === 0 && res.data && res.data.url) {
                    videoUrl = res.data.url;
                    renderVideo();
                    showResult('视频上传成功', true);
                } else {
                    showResult(res.msg || '上传失败', false);
                }
            });
        });
    }

    var submitBtn = document.getElementById('shorts-submit');
    if (submitBtn) {
        submitBtn.addEventListener('click', function () {
            if (uploading) {
                showResult('视频仍在上传中，请稍候', false);
                return;
            }
            if (!videoUrl) {
                showResult('请先上传视频', false);
                return;
            }
            submitBtn.disabled = true;
            fetch('/shorts/create/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken()
                },
                body: JSON.stringify({
                    title: (document.getElementById('shorts-title') || {}).value || '',
                    content: (document.getElementById('shorts-content') || {}).value || '',
                    video_url: videoUrl
                })
            }).then(function (r) { return r.json(); }).then(function (res) {
                submitBtn.disabled = false;
                if (res.code === 0 && res.data && res.data.url) {
                    showResult('发布成功，正在跳转…', true);
                    window.location.href = res.data.url;
                } else {
                    showResult(res.msg || '发布失败', false);
                }
            }).catch(function () {
                submitBtn.disabled = false;
                showResult('网络错误', false);
            });
        });
    }
})();

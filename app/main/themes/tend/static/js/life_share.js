(function () {
    var images = [];
    var videoUrl = '';
    var uploading = false;

    function csrfToken() {
        var m = document.querySelector('meta[name="csrf-token"]');
        return m ? m.getAttribute('content') : '';
    }

    function showResult(msg, ok) {
        var el = document.getElementById('life-result');
        if (!el) return;
        el.style.display = 'block';
        el.className = 'bp-submit-result ' + (ok ? 'bp-submit-result--ok' : 'bp-submit-result--err');
        el.textContent = msg;
    }

    function renderImages() {
        var box = document.getElementById('life-image-preview');
        if (!box) return;
        box.innerHTML = images.map(function (url, i) {
            return '<div class="bp-life-preview-item">' +
                '<img src="' + url + '" alt="">' +
                '<button type="button" class="bp-life-preview-remove" data-i="' + i + '">&times;</button></div>';
        }).join('');
        box.querySelectorAll('.bp-life-preview-remove').forEach(function (btn) {
            btn.addEventListener('click', function () {
                images.splice(parseInt(btn.getAttribute('data-i'), 10), 1);
                renderImages();
            });
        });
    }

    function renderVideo() {
        var box = document.getElementById('life-video-preview');
        if (!box) return;
        if (!videoUrl) {
            box.innerHTML = '';
            return;
        }
        box.innerHTML = '<div class="bp-life-preview-video">' +
            '<video src="' + videoUrl + '" controls></video>' +
            '<button type="button" class="bp-life-preview-remove" id="life-video-remove">&times;</button></div>';
        var rm = document.getElementById('life-video-remove');
        if (rm) rm.addEventListener('click', function () { videoUrl = ''; renderVideo(); });
    }

    function uploadFile(file, cb) {
        var fd = new FormData();
        fd.append('file', file);
        var xhr = new XMLHttpRequest();
        xhr.open('POST', '/life/upload/');
        xhr.setRequestHeader('X-CSRFToken', csrfToken());
        xhr.onload = function () {
            try {
                var res = JSON.parse(xhr.responseText);
                cb(res);
            } catch (e) {
                cb({ code: 1, msg: '上传失败' });
            }
        };
        xhr.onerror = function () { cb({ code: 1, msg: '网络错误' }); };
        xhr.send(fd);
    }

    var imgInput = document.getElementById('life-image-input');
    if (imgInput) {
        imgInput.addEventListener('change', function () {
            var files = Array.from(imgInput.files || []);
            imgInput.value = '';
            files.forEach(function (file) {
                if (images.length >= 9) return;
                uploading = true;
                uploadFile(file, function (res) {
                    uploading = false;
                    if (res.code === 0 && res.data && res.data.url) {
                        images.push(res.data.url);
                        renderImages();
                    } else {
                        showResult(res.msg || '图片上传失败', false);
                    }
                });
            });
        });
    }

    var vidInput = document.getElementById('life-video-input');
    if (vidInput) {
        vidInput.addEventListener('change', function () {
            var file = vidInput.files && vidInput.files[0];
            vidInput.value = '';
            if (!file) return;
            uploading = true;
            uploadFile(file, function (res) {
                uploading = false;
                if (res.code === 0 && res.data && res.data.url) {
                    videoUrl = res.data.url;
                    renderVideo();
                } else {
                    showResult(res.msg || '视频上传失败', false);
                }
            });
        });
    }

    var submitBtn = document.getElementById('life-submit');
    if (submitBtn) {
        submitBtn.addEventListener('click', function () {
            if (uploading) {
                showResult('文件上传中，请稍候', false);
                return;
            }
            var content = (document.getElementById('life-content') || {}).value || '';
            if (!content.trim() && !images.length && !videoUrl) {
                showResult('请至少填写文字、图片或视频', false);
                return;
            }
            submitBtn.disabled = true;
            fetch('/life/create/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken()
                },
                body: JSON.stringify({
                    content: content.trim(),
                    images: images,
                    video_url: videoUrl,
                    visibility: (document.getElementById('life-private') || {}).checked ? 0 : 1
                })
            }).then(function (r) { return r.json(); }).then(function (res) {
                submitBtn.disabled = false;
                if (res.code === 0) {
                    showResult('发布成功，正在跳转…', true);
                    setTimeout(function () {
                        window.location.href = res.data && res.data.url ? res.data.url : '/life/';
                    }, 600);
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

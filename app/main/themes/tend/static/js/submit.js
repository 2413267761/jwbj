(function () {
    'use strict';

    var editor = null;
    var PLACEHOLDER_MARK = '### 开始写作';

    function csrf() {
        var m = document.querySelector('meta[name="csrf-token"]');
        return m ? m.getAttribute('content') : '';
    }

    function toast(msg, type) {
        var box = document.getElementById('submit-toast');
        if (!box) {
            box = document.createElement('div');
            box.id = 'submit-toast';
            box.className = 'bp-submit-toast';
            document.body.appendChild(box);
        }
        box.className = 'bp-submit-toast bp-submit-toast--' + (type || 'info');
        box.innerHTML = msg;
        box.style.display = 'block';
        clearTimeout(box._timer);
        box._timer = setTimeout(function () { box.style.display = 'none'; }, 4500);
    }

    function showResult(html, ok) {
        var el = document.getElementById('submit-result');
        if (!el) return;
        el.className = 'bp-submit-result ' + (ok ? 'is-success' : 'is-error');
        el.innerHTML = html;
        el.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    function clearFieldErrors() {
        document.querySelectorAll('.bp-field-error').forEach(function (n) {
            n.textContent = '';
            n.style.display = 'none';
        });
        document.querySelectorAll('.bp-form-control.is-invalid').forEach(function (n) {
            n.classList.remove('is-invalid');
        });
    }

    function fieldError(id, msg) {
        var input = document.getElementById(id);
        var err = document.getElementById(id + '-error');
        if (input) input.classList.add('is-invalid');
        if (err) {
            err.textContent = msg;
            err.style.display = 'block';
        }
        if (input) input.scrollIntoView({ behavior: 'smooth', block: 'center' });
        return false;
    }

    function getContent() {
        try {
            if (editor && editor.cm && typeof editor.getMarkdown === 'function') {
                return editor.getMarkdown();
            }
            if (editor && editor.cm) {
                return editor.cm.getValue();
            }
        } catch (e) {
            console.warn('getMarkdown failed', e);
        }
        var cmTa = document.querySelector('#submit-editormd .CodeMirror-code');
        if (cmTa) {
            var lines = document.querySelectorAll('#submit-editormd .CodeMirror-line');
            if (lines.length) {
                return Array.prototype.map.call(lines, function (l) { return l.textContent; }).join('\n');
            }
        }
        var ta = document.querySelector('#submit-editormd textarea');
        return ta ? ta.value : '';
    }

    function isPlaceholderContent(text) {
        var t = (text || '').trim();
        if (!t) return true;
        if (t.indexOf(PLACEHOLDER_MARK) === 0 && t.length < 120) return true;
        return false;
    }

    function initEditor() {
        if (typeof editormd === 'undefined' || !document.getElementById('submit-editormd')) {
            toast('编辑器加载失败，请刷新页面重试', 'error');
            return;
        }
        try {
            editor = editormd('submit-editormd', {
                width: '100%',
                height: 480,
                syncScrolling: 'single',
                path: window.SUBMIT_EDITOR_PATH || '/cstatics/js/markdown-editor/lib/',
                placeholder: '在此撰写正文，支持 Markdown 语法…',
                onload: function () {
                    editor = this;
                },
            });
        } catch (e) {
            console.error(e);
            toast('编辑器初始化失败：' + e.message, 'error');
        }
    }

    function bindSubmit() {
        var submitBtn = document.getElementById('submit-btn');
        var stickyBtn = document.getElementById('submit-btn-sticky');
        var submitting = false;

        function setButtonsDisabled(disabled) {
            if (submitBtn) submitBtn.disabled = disabled;
            if (stickyBtn) stickyBtn.disabled = disabled;
        }

        function resetForm() {
            var titleEl = document.getElementById('submit-title');
            var catEl = document.getElementById('submit-category');
            var summaryEl = document.getElementById('submit-summary');
            var tagsEl = document.getElementById('submit-tags');
            var thumbEl = document.getElementById('submit-thumbnail');
            var thumbPreview = document.getElementById('submit-thumb-preview');
            if (titleEl) titleEl.value = '';
            if (catEl) catEl.value = '';
            if (summaryEl) summaryEl.value = '';
            if (tagsEl) tagsEl.value = '';
            if (thumbEl) thumbEl.value = '';
            if (thumbPreview) {
                thumbPreview.src = '';
                thumbPreview.style.display = 'none';
            }
            try {
                if (editor && typeof editor.setMarkdown === 'function') {
                    editor.setMarkdown('');
                } else if (editor && editor.cm) {
                    editor.cm.setValue('');
                }
            } catch (e) {
                console.warn('reset editor', e);
            }
        }

        function doSubmit(btn) {
            if (submitting) return;
            clearFieldErrors();
            var title = (document.getElementById('submit-title').value || '').trim();
            var categoryId = document.getElementById('submit-category').value;
            var content = getContent();
            var valid = true;

            if (!title) {
                fieldError('submit-title', '请填写标题');
                valid = false;
            }
            if (!categoryId) {
                fieldError('submit-category', '请选择分类');
                valid = false;
            }
            if (isPlaceholderContent(content)) {
                toast('请撰写正文内容', 'warn');
                var editorBox = document.getElementById('submit-editormd');
                if (editorBox) editorBox.scrollIntoView({ behavior: 'smooth', block: 'center' });
                valid = false;
            }
            if (!valid) return;

            submitting = true;
            setButtonsDisabled(true);
            showResult('<i class="fa fa-spinner fa-spin"></i> 正在提交，请稍候…', true);
            toast('<i class="fa fa-spinner fa-spin"></i> 提交中…', 'info');

            fetch('/submit/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrf(),
                },
                body: JSON.stringify({
                    title: title,
                    category_id: parseInt(categoryId, 10),
                    content: content,
                    summary: (document.getElementById('submit-summary').value || '').trim(),
                    tags: (document.getElementById('submit-tags').value || '').trim(),
                    thumbnail: (document.getElementById('submit-thumbnail').value || '').trim(),
                }),
            }).then(function (r) {
                return r.json().then(function (data) {
                    if (!r.ok && !data.msg) throw new Error('HTTP ' + r.status);
                    return data;
                });
            }).then(function (res) {
                if (res.code === 0) {
                    resetForm();
                    var redirect = (res.data && res.data.redirect) || '/submit/mine/?submitted=1';
                    toast('<i class="fa fa-check-circle"></i> ' + (res.msg || '提交成功') + '，正在跳转…', 'success');
                    showResult('<i class="fa fa-check-circle"></i> ' + (res.msg || '提交成功') + '，即将跳转到我的投稿…', true);
                    setTimeout(function () {
                        window.location.href = redirect;
                    }, 600);
                    return;
                }
                submitting = false;
                setButtonsDisabled(false);
                showResult('<i class="fa fa-times-circle"></i> ' + (res.msg || '提交失败'), false);
                toast('<i class="fa fa-times-circle"></i> ' + (res.msg || '提交失败'), 'error');
            }).catch(function (err) {
                console.error(err);
                submitting = false;
                setButtonsDisabled(false);
                showResult('<i class="fa fa-times-circle"></i> 提交失败，请检查网络或登录状态后重试', false);
                toast('提交失败，请重试', 'error');
            });
        }

        if (submitBtn) submitBtn.addEventListener('click', function () { doSubmit(submitBtn); });
        if (stickyBtn) stickyBtn.addEventListener('click', function () { doSubmit(stickyBtn); });
    }

    function bindUpload() {
        var thumbFile = document.getElementById('submit-thumb-file');
        if (!thumbFile) return;
        thumbFile.addEventListener('change', function () {
            var f = thumbFile.files && thumbFile.files[0];
            if (!f) return;
            toast('<i class="fa fa-spinner fa-spin"></i> 上传中…', 'info');
            var fd = new FormData();
            fd.append('file', f);
            fetch('/submit/upload/', {
                method: 'POST',
                headers: { 'X-CSRFToken': csrf() },
                body: fd,
            }).then(function (r) { return r.json(); }).then(function (res) {
                if (res.code === 0 && res.data && res.data.url) {
                    document.getElementById('submit-thumbnail').value = res.data.url;
                    var img = document.getElementById('submit-thumb-preview');
                    img.src = res.data.url;
                    img.style.display = 'block';
                    toast('封面上传成功', 'success');
                } else {
                    toast(res.msg || '上传失败', 'error');
                }
            }).catch(function () {
                toast('上传失败', 'error');
            });
        });
    }

    function boot() {
        initEditor();
        bindUpload();
        bindSubmit();
    }

    if (typeof jQuery !== 'undefined') {
        jQuery(boot);
    } else if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', boot);
    } else {
        boot();
    }
})();

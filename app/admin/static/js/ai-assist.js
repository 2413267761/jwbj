(function ($) {
    if (!$ || !window.BpAiService) return;

    var url = '/admin/ai/assist';

    function getEditor() {
        return window.myEditor || window.editor || null;
    }

    function getContent() {
        var ed = getEditor();
        if (ed && typeof ed.getMarkdown === 'function') {
            return ed.getMarkdown();
        }
        if (typeof tinymce !== 'undefined') {
            var ed = tinymce.get('content') || tinymce.activeEditor;
            if (ed) return ed.getContent();
        }
        return $('textarea[name="content"]').val() || '';
    }

    function setContent(text) {
        var ed = getEditor();
        if (ed && typeof ed.setMarkdown === 'function') {
            ed.setMarkdown(text);
            return;
        }
        if (typeof tinymce !== 'undefined') {
            var ed = tinymce.get('content') || tinymce.activeEditor;
            if (ed) { ed.setContent(text); return; }
        }
        $('textarea[name="content"]').val(text);
    }

    function assist(task, cb) {
        $.ajax({
            url: url,
            type: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({
                task: task,
                title: $('#title').val() || '',
                content: getContent(),
                summary: $('#summary').val() || '',
            }),
            beforeSend: function (xhr) {
                var token = $('meta[name="csrf-token"]').attr('content');
                if (token) xhr.setRequestHeader('X-CSRFToken', token);
            },
            success: function (res) {
                if (res.code === 0) {
                    cb(null, res.data);
                } else {
                    cb(res.msg || '失败');
                }
            },
            error: function () { cb('网络错误'); },
        });
    }

    $(document).on('click', '[data-admin-ai]', function () {
        var task = $(this).data('admin-ai');
        var $btn = $(this);
        $btn.prop('disabled', true).append(' <i class="fa fa-spinner fa-spin"></i>');
        assist(task, function (err, data) {
            $btn.prop('disabled', false).find('.fa-spin').remove();
            if (err) {
                $.modal && $.modal.alertWarning ? $.modal.alertWarning(err) : alert(err);
                return;
            }
            if (task === 'summary' && data.reply) {
                $('#summary').val(data.reply.substring(0, 300));
            } else if (task === 'tags' && data.reply) {
                $('#tags').tagsinput('removeAll');
                $('#tags').tagsinput('add', data.reply.replace(/，/g, ','));
            } else if (task === 'polish' && data.reply) {
                setContent(data.reply);
            } else if (task === 'seo' && data.seo) {
                var s = data.seo;
                var msg = 'SEO 建议：\n标题：' + (s.title || '') + '\n描述：' + (s.description || '') + '\n关键词：' + (s.keywords || '');
                $.modal && $.modal.alert ? $.modal.alert(msg) : alert(msg);
            } else if (task === 'title' && data.reply) {
                $.modal && $.modal.alert ? $.modal.alert('标题建议：\n' + data.reply) : alert('标题建议：\n' + data.reply);
            } else if (data.reply) {
                $.modal && $.modal.alert ? $.modal.alert(data.reply) : alert(data.reply);
            }
        });
    });
})(window.jQuery);

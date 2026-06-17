(function () {
    'use strict';

    var url = '/admin/ai/assist';
    var bound = false;

    function getEditor() {
        return window.myEditor || window.editor || null;
    }

    function getContent() {
        var ed = getEditor();
        if (ed) {
            if (typeof ed.getMarkdown === 'function') {
                return ed.getMarkdown();
            }
            if (ed.cm && typeof ed.cm.getValue === 'function') {
                return ed.cm.getValue();
            }
        }
        if (typeof tinymce !== 'undefined') {
            var tm = tinymce.get('content') || tinymce.activeEditor;
            if (tm) {
                return tm.getContent();
            }
        }
        var $ta = $('textarea[name="content"]');
        return ($ta.length ? $ta.val() : '') || '';
    }

    function setContent(text) {
        var ed = getEditor();
        if (ed) {
            if (typeof ed.setMarkdown === 'function') {
                ed.setMarkdown(text);
                return;
            }
            if (ed.cm && typeof ed.cm.setValue === 'function') {
                ed.cm.setValue(text);
                return;
            }
        }
        if (typeof tinymce !== 'undefined') {
            var tm = tinymce.get('content') || tinymce.activeEditor;
            if (tm) {
                tm.setContent(text);
                return;
            }
        }
        $('textarea[name="content"]').val(text);
    }

    function escapeHtml(text) {
        return String(text)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;');
    }

    function applyTags(tagList) {
        var $ = window.jQuery;
        var $tags = $('#tags');
        if (!$tags.length || !tagList || !tagList.length) {
            showMsg('没有可应用的标签', true);
            return;
        }
        if ($tags.data('tagsinput')) {
            $tags.tagsinput('removeAll');
            tagList.forEach(function (t) {
                t = String(t).trim();
                if (t) {
                    $tags.tagsinput('add', t);
                }
            });
        } else {
            $tags.val(tagList.join(','));
        }
        showMsg('已添加 ' + tagList.length + ' 个标签：' + tagList.join('、'));
    }

    function setTitleValue(text) {
        var $ = window.jQuery;
        if (!text) {
            return false;
        }
        var $title = $('#title');
        if (!$title.length) {
            $title = $('input[name="title"]');
        }
        if ($title.length) {
            $title.val(text).trigger('input').trigger('change');
        }
        var el = document.getElementById('title');
        if (el) {
            el.value = text;
        }
        return !!($title.length || el);
    }

    function parseTitles(reply, titlesFromApi) {
        if (titlesFromApi && titlesFromApi.length) {
            return titlesFromApi;
        }
        return String(reply || '').split('\n').map(function (s) {
            return s.trim().replace(/^[\d]+[.\)、]\s*/, '').replace(/^[-*•]\s*/, '');
        }).filter(Boolean);
    }

    function showTitlePicker(reply, titlesFromApi) {
        var $ = window.jQuery;
        var titles = parseTitles(reply, titlesFromApi);
        if (!titles.length) {
            showMsg('未解析到标题建议', true);
            return;
        }
        if (titles.length === 1) {
            if (setTitleValue(titles[0])) {
                showMsg('标题已更新');
            } else {
                showMsg('未找到标题输入框', true);
            }
            return;
        }

        var html = '<div class="ai-title-picker" style="padding:16px 20px;">';
        titles.forEach(function (t, i) {
            html += '<label style="display:block;margin:10px 0;cursor:pointer;font-size:14px;line-height:1.5;">' +
                '<input type="radio" name="ai-title-pick" data-idx="' + i + '" style="margin-right:8px;"' +
                (i === 0 ? ' checked' : '') + '> ' + escapeHtml(t) + '</label>';
        });
        html += '<div style="margin-top:14px;text-align:right;border-top:1px solid #eee;padding-top:12px;">' +
            '<button type="button" class="btn btn-primary btn-sm ai-title-apply-btn">填入标题栏</button> ' +
            '<button type="button" class="btn btn-default btn-sm ai-title-cancel-btn">取消</button>' +
            '</div></div>';

        var bindPicker = function (layerApi, $ctx) {
            layerApi.open({
                type: 1,
                title: '选择标题（将填入标题栏）',
                area: ['520px', 'auto'],
                content: html,
                success: function (layero, index) {
                    var $box = $ctx(layero);
                    $box.find('.ai-title-apply-btn').on('click', function () {
                        var $checked = $box.find('input[name="ai-title-pick"]:checked');
                        var idx = parseInt($checked.data('idx'), 10);
                        if (isNaN(idx)) {
                            idx = 0;
                        }
                        var picked = titles[idx];
                        if (!picked) {
                            showMsg('请先选择一条标题', true);
                            return;
                        }
                        if (setTitleValue(picked)) {
                            showMsg('标题已更新为：' + picked);
                            layerApi.close(index);
                        } else {
                            showMsg('未找到标题输入框', true);
                        }
                    });
                    $box.find('.ai-title-cancel-btn').on('click', function () {
                        layerApi.close(index);
                    });
                },
            });
        };

        if (window.layer) {
            bindPicker(window.layer, $);
            return;
        }

        var picked = window.prompt('请输入要使用的标题序号（1-' + titles.length + '），默认 1：', '1');
        var n = parseInt(picked, 10);
        if (isNaN(n) || n < 1 || n > titles.length) {
            n = 1;
        }
        setTitleValue(titles[n - 1]);
    }

    function showMsg(msg, isError) {
        var ly = window.layer || (window.parent && window.parent.layer);
        if (ly && ly.msg) {
            ly.msg(msg, { icon: isError ? 2 : 1, time: 2500 });
            return;
        }
        if (window.$ && $.modal) {
            if (isError && $.modal.alertWarning) {
                $.modal.alertWarning(msg);
            } else if ($.modal.alert) {
                $.modal.alert(msg);
            } else if ($.modal.msgError) {
                $.modal.msgError(msg);
            }
        }
    }

    function assist(task, cb) {
        var $ = window.jQuery;
        var ajaxOpts = {
            url: url,
            type: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({
                task: task,
                title: ($('#title').val() || '').trim(),
                content: getContent(),
                summary: ($('#summary').val() || '').trim(),
                topic: ($('#ai-draft-topic').val() || '').trim(),
            }),
            beforeSend: function (xhr) {
                var token = $('meta[name="csrf-token"]').attr('content');
                if (token) {
                    xhr.setRequestHeader('X-CSRFToken', token);
                }
            },
            success: function (res) {
                if (res && res.code === 0) {
                    cb(null, res.data || {});
                } else {
                    cb((res && res.msg) || '请求失败');
                }
            },
            error: function (xhr) {
                var msg = '网络错误';
                try {
                    var res = xhr.responseJSON;
                    if (res && res.msg) {
                        msg = res.msg;
                    }
                } catch (e) {}
                cb(msg);
            },
        };
        if (task === 'cover') {
            ajaxOpts.timeout = 120000;
        }
        $.ajax(ajaxOpts);
    }

    function bindEvents() {
        if (bound || !window.jQuery) {
            return;
        }
        bound = true;
        var $ = window.jQuery;

        $(document).on('click', '[data-admin-ai]', function (e) {
            e.preventDefault();
            e.stopPropagation();

            var task = $(this).attr('data-admin-ai') || $(this).data('adminAi') || $(this).data('admin-ai');
            var $btn = $(this);
            if ($btn.prop('disabled')) {
                return;
            }

            $btn.prop('disabled', true);
            var $spin = $('<i class="fa fa-spinner fa-spin"></i>');
            $btn.append(' ').append($spin);

            assist(task, function (err, data) {
                $btn.prop('disabled', false);
                $spin.remove();

                if (err) {
                    showMsg(err, true);
                    return;
                }

                if (task === 'summary' && data.reply) {
                    $('#summary').val(String(data.reply).substring(0, 300));
                    showMsg('摘要已填入概述栏');
                } else if (task === 'tags') {
                    var tagList = data.tags || data.known || [];
                    if (!tagList.length && data.reply) {
                        var pool = window.tags_source || [];
                        tagList = String(data.reply).replace(/，/g, ',').split(',').map(function (t) {
                            return t.trim();
                        }).filter(function (t) {
                            return t && pool.indexOf(t) !== -1;
                        });
                    }
                    applyTags(tagList);
                } else if (task === 'polish' && data.reply) {
                    setContent(data.reply);
                    showMsg('正文已润色替换');
                } else if (task === 'seo' && data.seo) {
                    var s = data.seo;
                    showMsg('SEO 建议：\n标题：' + (s.title || '') + '\n描述：' + (s.description || '') + '\n关键词：' + (s.keywords || ''));
                } else if (task === 'title' && data.reply) {
                    showTitlePicker(data.reply, data.titles);
                } else if (task === 'cover' && data.thumbnail) {
                    $('#thumbnail-img').attr('src', data.thumbnail);
                    $('#thumbnail').val(data.thumbnail);
                    showMsg('AI 封面已生成并填入缩略图');
                } else if (task === 'draft' && data.reply) {
                    setContent(data.reply);
                    if (data.title) {
                        setTitleValue(data.title);
                    }
                    showMsg('草稿已生成，请审核后发布');
                } else if (data.reply) {
                    showMsg(data.reply);
                } else {
                    showMsg('AI 未返回有效内容', true);
                }
            });
        });

        $(document).on('click', '#btn-preview-link', function () {
            var id = $('input[name="id"]').val();
            if (!id) { showMsg('请先保存文章', true); return; }
            $.post('/admin/cms/article/preview_link/' + id, function (res) {
                if (res.code === 0 && res.data && res.data.url) {
                    if (window.layer) {
                        layer.open({ type: 1, title: '预览链接', area: ['560px', 'auto'],
                            content: '<div style="padding:16px;word-break:break-all;"><a href="' + res.data.url + '" target="_blank">' + res.data.url + '</a></div>' });
                    } else {
                        prompt('预览链接（复制后打开）', res.data.url);
                    }
                } else {
                    showMsg((res && res.msg) || '获取失败', true);
                }
            });
        });

        $(document).on('click', '#btn-versions', function () {
            var id = $('input[name="id"]').val();
            if (!id) { showMsg('请先保存文章', true); return; }
            $.get('/admin/cms/article/versions/' + id, function (res) {
                if (res.code !== 0 || !res.data || !res.data.versions) {
                    showMsg((res && res.msg) || '无版本记录', true);
                    return;
                }
                var list = res.data.versions;
                if (!list.length) { showMsg('暂无历史版本'); return; }
                var html = '<ul class="list-group" style="margin:12px;">';
                list.forEach(function (v) {
                    html += '<li class="list-group-item" style="display:flex;justify-content:space-between;align-items:center;">' +
                        '<span>#' + v.id + ' ' + escapeHtml(v.title || '') + ' <small class="text-muted">' + v.ctime + '</small></span>' +
                        '<button type="button" class="btn btn-xs btn-primary btn-restore-ver" data-vid="' + v.id + '">恢复</button></li>';
                });
                html += '</ul>';
                if (window.layer) {
                    layer.open({ type: 1, title: '版本历史', area: ['520px', '400px'], content: html });
                } else {
                    showMsg('共 ' + list.length + ' 个版本，请在控制台查看');
                    console.log(list);
                }
            });
        });

        $(document).on('click', '.btn-restore-ver', function () {
            var vid = $(this).data('vid');
            if (!confirm('确认恢复该版本？当前内容将先备份。')) return;
            $.post('/admin/cms/article/restore_version/' + vid, function (res) {
                if (res.code === 0) {
                    showMsg('已恢复，请刷新页面查看');
                    if (window.layer) layer.closeAll();
                } else {
                    showMsg((res && res.msg) || '恢复失败', true);
                }
            });
        });
    }

    function init() {
        bindEvents();
    }

    if (window.jQuery) {
        window.jQuery(init);
    } else {
        document.addEventListener('DOMContentLoaded', function () {
            if (window.jQuery) {
                init();
            }
        });
    }
})();

/**
 * 后台列表批量操作（通过 / 拒绝 / 删除）
 * 在 iframe 内优先使用当前页的 layer，避免弹窗出现在父页面看不见。
 */
(function ($) {
    if (!$) return;

    function getLayer() {
        return window.layer
            || (window.parent && window.parent.layer)
            || (window.top && window.top.layer);
    }

    function closeLoading() {
        if ($.modal && $.modal.closeLoading) {
            $.modal.closeLoading();
        }
    }

    function showLoading() {
        if ($.modal && $.modal.loading) {
            $.modal.loading('正在处理中，请稍后...');
        }
    }

    function toast(msg, icon) {
        var ly = getLayer();
        if (ly && ly.msg) {
            ly.msg(msg, { icon: icon || 1, time: 1500 });
        } else {
            alert(msg);
        }
    }

    function alertMsg(msg, icon) {
        var ly = getLayer();
        if (ly && ly.alert) {
            ly.alert(msg, { icon: icon || 0, title: '系统提示', btn: ['确认'] });
        } else {
            alert(msg);
        }
    }

    function confirmMsg(msg, ok) {
        var ly = getLayer();
        if (ly && ly.confirm) {
            ly.confirm(msg, { icon: 3, title: '系统提示', btn: ['确认', '取消'] }, function (idx) {
                ly.close(idx);
                ok();
            });
            return;
        }
        if (window.confirm(msg)) {
            ok();
        }
    }

    function selectedIds() {
        if (typeof table !== 'undefined' && table.set) {
            table.set();
        }
        var key = (table && table.options && table.options.uniqueId) ? table.options.uniqueId : 'id';
        return $.table.selectColumns(key);
    }

    function post(url, data, callback) {
        var csrftoken = $('meta[name=csrf-token]').attr('content');
        $.ajax({
            url: url,
            type: 'POST',
            dataType: 'json',
            data: data,
            beforeSend: function (xhr, settings) {
                if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) && !this.crossDomain && csrftoken) {
                    xhr.setRequestHeader('X-CSRFToken', csrftoken);
                }
                showLoading();
            },
            success: function (res) {
                closeLoading();
                if (typeof callback === 'function') {
                    callback(res);
                    return;
                }
                if (res && res.code === 0) {
                    toast(res.msg || '操作成功', 1);
                    if ($.table && $.table.refresh) {
                        $.table.refresh();
                    }
                } else {
                    alertMsg((res && res.msg) || '操作失败', 2);
                }
            },
            error: function (xhr) {
                closeLoading();
                var msg = '请求失败，请稍后重试';
                if (xhr.status === 403) {
                    msg = '没有操作权限';
                } else if (xhr.responseJSON && xhr.responseJSON.msg) {
                    msg = xhr.responseJSON.msg;
                }
                alertMsg(msg, 2);
            }
        });
    }

    window.BpListActions = {
        selectedIds: selectedIds,
        post: post,
        approve: function (url, message) {
            var rows = selectedIds();
            if (!rows || !rows.length) {
                alertMsg('请先勾选要操作的记录', 0);
                return false;
            }
            confirmMsg(message || ('确认通过选中的 ' + rows.length + ' 条吗？'), function () {
                post(url, { ids: rows.join(',') });
            });
            return false;
        },
        reject: function (url, message) {
            var rows = selectedIds();
            if (!rows || !rows.length) {
                alertMsg('请先勾选要操作的记录', 0);
                return false;
            }
            confirmMsg(message || ('确认拒绝选中的 ' + rows.length + ' 条吗？'), function () {
                post(url, { ids: rows.join(',') });
            });
            return false;
        },
        rejectWithReason: function (url, message) {
            var rows = selectedIds();
            if (!rows || !rows.length) {
                alertMsg('请先勾选要操作的记录', 0);
                return false;
            }
            var ly = getLayer();
            if (ly && ly.prompt) {
                ly.prompt({
                    title: '拒绝原因（可选）',
                    formType: 2,
                    value: ''
                }, function (reason, index) {
                    ly.close(index);
                    post(url, { ids: rows.join(','), reason: reason || '' });
                });
            } else {
                var reason = window.prompt('拒绝原因（可选）', '') || '';
                post(url, { ids: rows.join(','), reason: reason });
            }
            return false;
        },
        remove: function (url, modalName) {
            var rows = selectedIds();
            if (!rows || !rows.length) {
                alertMsg('请先勾选要删除的记录', 0);
                return false;
            }
            var label = modalName || ((table && table.options && table.options.modalName) || '记录');
            confirmMsg('确认删除选中的 ' + rows.length + ' 条' + label + '吗？删除后前后台均不可见。', function () {
                post(url, { ids: rows.join(',') });
            });
            return false;
        },
        bindToolbar: function (cfg) {
            var $toolbar = $('#toolbar');
            if (!$toolbar.length) return;
            $toolbar.on('click', '[data-bp-action]', function (e) {
                e.preventDefault();
                e.stopPropagation();
                var action = $(this).data('bp-action');
                if (action === 'approve' && cfg.approveUrl) {
                    return BpListActions.approve(cfg.approveUrl, cfg.approveMsg);
                }
                if (action === 'reject' && cfg.rejectUrl) {
                    if (cfg.rejectWithReason) {
                        return BpListActions.rejectWithReason(cfg.rejectUrl, cfg.rejectMsg);
                    }
                    return BpListActions.reject(cfg.rejectUrl, cfg.rejectMsg);
                }
                if (action === 'remove' && cfg.removeUrl) {
                    return BpListActions.remove(cfg.removeUrl, cfg.modalName);
                }
                return false;
            });
        }
    };
})(window.jQuery);

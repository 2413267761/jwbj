/**
 * 博客前台统一提示：Toast / 对话框，替代原生 alert
 */
(function (global) {
    'use strict';

    var ICONS = {
        success: 'check-circle',
        error: 'times-circle',
        warn: 'exclamation-circle',
        info: 'info-circle'
    };

    function stripHtml(s) {
        var d = document.createElement('div');
        d.innerHTML = String(s == null ? '' : s);
        return d.textContent || d.innerText || '';
    }

    function escapeHtml(text) {
        return String(text)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;');
    }

    function ensureToastStack() {
        var el = document.getElementById('bp-toast-stack');
        if (!el) {
            el = document.createElement('div');
            el.id = 'bp-toast-stack';
            el.className = 'bp-toast-stack';
            el.setAttribute('aria-live', 'polite');
            document.body.appendChild(el);
        }
        return el;
    }

    function showToast(msg, type) {
        type = type || 'info';
        var stack = ensureToastStack();
        var item = document.createElement('div');
        item.className = 'bp-toast bp-toast--' + type;
        var icon = ICONS[type] || ICONS.info;
        item.innerHTML =
            '<i class="fa fa-' + icon + '" aria-hidden="true"></i>' +
            '<span class="bp-toast-msg"></span>' +
            '<button type="button" class="bp-toast-close" aria-label="关闭">&times;</button>';
        item.querySelector('.bp-toast-msg').textContent = stripHtml(msg);
        stack.appendChild(item);

        var timer;
        function dismiss() {
            clearTimeout(timer);
            item.classList.remove('is-show');
            setTimeout(function () { item.remove(); }, 280);
        }

        item.querySelector('.bp-toast-close').addEventListener('click', dismiss);
        requestAnimationFrame(function () { item.classList.add('is-show'); });
        timer = setTimeout(dismiss, type === 'error' ? 5200 : 3600);
        return item;
    }

    function openDialog(msg, opts) {
        opts = opts || {};
        return new Promise(function (resolve) {
            var overlay = document.createElement('div');
            overlay.className = 'bp-dialog-overlay';
            var dialog = document.createElement('div');
            dialog.className = 'bp-dialog';
            dialog.setAttribute('role', 'alertdialog');
            dialog.setAttribute('aria-modal', 'true');

            var foot = opts.confirm
                ? '<button type="button" class="bp-btn bp-btn-outline bp-dialog-cancel">取消</button>' +
                  '<button type="button" class="bp-btn bp-btn-primary bp-dialog-ok">确定</button>'
                : '<button type="button" class="bp-btn bp-btn-primary bp-dialog-ok">确定</button>';

            dialog.innerHTML =
                '<div class="bp-dialog-head">' + escapeHtml(opts.title || (opts.confirm ? '确认' : '提示')) + '</div>' +
                '<div class="bp-dialog-body">' + escapeHtml(stripHtml(msg)) + '</div>' +
                '<div class="bp-dialog-foot">' + foot + '</div>';

            overlay.appendChild(dialog);
            document.body.appendChild(overlay);
            requestAnimationFrame(function () { overlay.classList.add('is-show'); });

            function close(val) {
                overlay.classList.remove('is-show');
                setTimeout(function () {
                    overlay.remove();
                    resolve(val);
                }, 220);
            }

            overlay.addEventListener('click', function (e) {
                if (e.target === overlay) close(opts.confirm ? false : undefined);
            });
            dialog.querySelector('.bp-dialog-ok').addEventListener('click', function () {
                close(opts.confirm ? true : undefined);
            });
            var cancelBtn = dialog.querySelector('.bp-dialog-cancel');
            if (cancelBtn) {
                cancelBtn.addEventListener('click', function () { close(false); });
            }
            dialog.querySelector('.bp-dialog-ok').focus();
        });
    }

    function bpAlert(msg, opts) {
        return openDialog(msg, Object.assign({ confirm: false }, opts || {}));
    }

    function bpConfirm(msg, opts) {
        return openDialog(msg, Object.assign({ confirm: true, title: '确认' }, opts || {}));
    }

    global.showToast = showToast;
    global.bpAlert = bpAlert;
    global.bpConfirm = bpConfirm;

    /* 全局替换原生 alert，第三方编辑器插件也会走 Toast */
    global.alert = function (msg) {
        showToast(msg, 'info');
    };
})(window);

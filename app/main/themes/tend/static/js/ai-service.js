(function (window) {
    'use strict';

    function getCsrf() {
        var m = document.querySelector('meta[name="csrf-token"]');
        return m ? m.getAttribute('content') : '';
    }

    function escapeHtml(t) {
        var d = document.createElement('div');
        d.textContent = t;
        return d.innerHTML;
    }

    function formatMd(text) {
        return escapeHtml(text)
            .replace(/\n/g, '<br>')
            .replace(/`([^`]+)`/g, '<code>$1</code>')
            .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    }

    function postJson(url, body) {
        return fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrf() },
            body: JSON.stringify(body || {}),
        }).then(function (r) { return r.json(); });
    }

    function setLoading(el, on) {
        var box = el.querySelector('[data-ai-result]');
        if (!box) return;
        if (on) {
            box.innerHTML = '<div class="bp-ai-panel-loading"><span class="bp-ai-dots"><i></i><i></i><i></i></span> 思考中...</div>';
        }
    }

    function formatLearningPath(text) {
        var lines = String(text || '').split('\n').filter(function (l) { return l.trim(); });
        var html = '<div class="bp-learning-path">';
        lines.forEach(function (line, i) {
            var isStep = /第\s*\d+\s*周|阶段|步骤|Step|Week/i.test(line);
            html += '<div class="bp-learning-step' + (isStep ? ' bp-learning-step-major' : '') + '">' +
                '<span class="bp-learning-dot">' + (isStep ? (i + 1) : '•') + '</span>' +
                '<span>' + formatMd(line) + '</span></div>';
        });
        html += '</div>';
        return html;
    }

    function showResult(el, text, isError) {
        var box = el.querySelector('[data-ai-result]');
        if (!box) return;
        var inner = formatMd(text);
        if (!isError && /第\s*\d+\s*周|学习路线|阶段/i.test(text)) {
            inner = formatLearningPath(text);
        }
        box.innerHTML = '<div class="bp-ai-panel-text' + (isError ? ' bp-ai-panel-error' : '') + '">' + inner + '</div>';
    }

    window.BpAiService = {
        postJson: postJson,
        setLoading: setLoading,
        showResult: showResult,
        formatMd: formatMd,
    };

    function bindPanel(panel, config) {
        if (!panel || !config.url) return;

        panel.querySelectorAll('[data-ai-action]').forEach(function (btn) {
            btn.addEventListener('click', function () {
                var action = btn.getAttribute('data-ai-action');
                var payload = Object.assign({}, config.payload || {}, { action: action });
                setLoading(panel, true);
                btn.disabled = true;
                postJson(config.url, payload).then(function (res) {
                    if (res.code === 0) {
                        var data = res.data || {};
                        showResult(panel, data.reply || JSON.stringify(data));
                    } else {
                        showResult(panel, res.msg || '请求失败', true);
                    }
                }).catch(function () {
                    showResult(panel, '网络异常', true);
                }).finally(function () {
                    btn.disabled = false;
                });
            });
        });

        var sendBtn = panel.querySelector('[data-ai-send]');
        var input = panel.querySelector('[data-ai-input]');
        if (sendBtn && input) {
            function doAsk() {
                var q = input.value.trim();
                if (!q) return;
                var payload = Object.assign({}, config.payload || {}, { question: q, action: config.askAction || 'ask' });
                setLoading(panel, true);
                sendBtn.disabled = true;
                postJson(config.url, payload).then(function (res) {
                    if (res.code === 0) {
                        showResult(panel, (res.data && res.data.reply) || res.msg);
                    } else {
                        showResult(panel, res.msg || '请求失败', true);
                    }
                }).catch(function () {
                    showResult(panel, '网络异常', true);
                }).finally(function () {
                    sendBtn.disabled = false;
                });
            }
            sendBtn.addEventListener('click', doAsk);
            input.addEventListener('keydown', function (e) {
                if (e.key === 'Enter') { e.preventDefault(); doAsk(); }
            });
        }
    }

    document.addEventListener('DOMContentLoaded', function () {
        document.querySelectorAll('[data-ai-bind]').forEach(function (el) {
            try {
                var cfg = JSON.parse(el.getAttribute('data-ai-bind'));
                bindPanel(el, cfg);
            } catch (e) { /* ignore */ }
        });
    });
})(window);

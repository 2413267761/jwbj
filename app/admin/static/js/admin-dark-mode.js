(function (window, document) {
    'use strict';

    var KEY = 'bp-admin-dark-mode';
    var CLASS = 'bp-admin-dark';

    function isDark() {
        return localStorage.getItem(KEY) === '1';
    }

    function updateToggleButtons(on) {
        var label = on ? '亮色模式' : '暗色模式';
        var nodes = document.querySelectorAll('[data-bp-admin-dark-toggle]');
        for (var i = 0; i < nodes.length; i++) {
            var btn = nodes[i];
            btn.title = label;
            btn.setAttribute('aria-label', label);
            var icon = btn.querySelector('i');
            if (icon) {
                icon.className = on ? 'fa fa-sun-o' : 'fa fa-moon-o';
            }
            var text = btn.querySelector('.bp-admin-dark-toggle-text');
            if (text) {
                text.textContent = label;
            }
        }
    }

    function applyAdminDark(on) {
        document.body.classList.toggle(CLASS, on);
        document.documentElement.classList.toggle(CLASS, on);
        updateToggleButtons(on);
    }

    function broadcastToIframes(on) {
        var frames = document.querySelectorAll('iframe');
        for (var i = 0; i < frames.length; i++) {
            try {
                frames[i].contentWindow.postMessage({ type: 'bp-admin-dark-mode', on: on }, '*');
            } catch (e) { /* ignore cross-origin */ }
        }
    }

    function setAdminDark(on) {
        localStorage.setItem(KEY, on ? '1' : '0');
        applyAdminDark(on);
        broadcastToIframes(on);
    }

    function toggleAdminDark() {
        setAdminDark(!document.body.classList.contains(CLASS));
    }

    function bindToggleButtons() {
        var nodes = document.querySelectorAll('[data-bp-admin-dark-toggle]');
        for (var i = 0; i < nodes.length; i++) {
            nodes[i].addEventListener('click', function (e) {
                e.preventDefault();
                toggleAdminDark();
            });
        }
    }

    function watchIframeLoads() {
        document.addEventListener('load', function (e) {
            var target = e.target;
            if (target && target.tagName === 'IFRAME') {
                try {
                    target.contentWindow.postMessage({ type: 'bp-admin-dark-mode', on: isDark() }, '*');
                } catch (err) { /* ignore */ }
            }
        }, true);
    }

    function init() {
        applyAdminDark(isDark());
        bindToggleButtons();
        watchIframeLoads();
        window.addEventListener('message', function (e) {
            if (!e.data || e.data.type !== 'bp-admin-dark-mode') {
                return;
            }
            applyAdminDark(!!e.data.on);
        });
    }

    window.BpAdminDarkMode = {
        apply: applyAdminDark,
        set: setAdminDark,
        toggle: toggleAdminDark,
        isDark: isDark,
    };

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
}(window, document));

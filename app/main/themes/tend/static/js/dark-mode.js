(function () {
    'use strict';

    if (window.__bpDarkModeBound) return;
    window.__bpDarkModeBound = true;

    var KEY = 'bp-dark-mode';

    function applyDark(on) {
        document.body.classList.toggle('bp-dark', on);
        var label = on ? '亮色模式' : '暗色模式';
        ['bp-dark-toggle', 'bp-dark-toggle-header'].forEach(function (id) {
            var btn = document.getElementById(id);
            if (btn) {
                btn.title = label;
                btn.setAttribute('aria-label', label);
                var icon = btn.querySelector('i');
                if (icon) icon.className = on ? 'fa fa-sun-o' : 'fa fa-moon-o';
            }
        });
    }

    function init() {
        var saved = localStorage.getItem(KEY);
        applyDark(saved === '1');

        var btn = document.getElementById('bp-dark-toggle');
        var headerBtn = document.getElementById('bp-dark-toggle-header');
        function toggle() {
            var on = !document.body.classList.contains('bp-dark');
            applyDark(on);
            localStorage.setItem(KEY, on ? '1' : '0');
        }
        if (btn) btn.addEventListener('click', toggle);
        if (headerBtn) headerBtn.addEventListener('click', toggle);
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();

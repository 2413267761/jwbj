(function () {
    'use strict';

    var KEY = 'bp-dark-mode';

    function applyDark(on) {
        document.body.classList.toggle('bp-dark', on);
        ['bp-dark-toggle', 'bp-dark-toggle-header'].forEach(function (id) {
            var btn = document.getElementById(id);
            if (btn) {
                var icon = btn.querySelector('i');
                if (icon) icon.className = on ? 'fa fa-sun-o' : 'fa fa-moon-o';
            }
        });
    }

    function init() {
        var saved = localStorage.getItem(KEY);
        if (saved === '1') applyDark(true);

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

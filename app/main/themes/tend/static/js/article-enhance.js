(function () {
    'use strict';

    function initProgress() {
        var bar = document.getElementById('bp-reading-progress');
        var body = document.querySelector('.bp-article-body, .article-body');
        if (!bar || !body) return;

        function update() {
            var rect = body.getBoundingClientRect();
            var total = body.scrollHeight - window.innerHeight;
            if (total <= 0) {
                bar.style.width = '100%';
                return;
            }
            var scrolled = window.scrollY - (body.offsetTop - 80);
            var pct = Math.min(100, Math.max(0, (scrolled / total) * 100));
            bar.style.width = pct + '%';
        }

        window.addEventListener('scroll', update, { passive: true });
        update();
    }

    function initToc() {
        var toc = document.getElementById('bp-article-toc');
        if (!toc) return;
        var links = toc.querySelectorAll('a[href^="#"]');
        if (!links.length) return;

        var headings = [];
        links.forEach(function (a) {
            var id = a.getAttribute('href').slice(1);
            var el = document.getElementById(id);
            if (el) headings.push({ link: a, el: el });
        });

        function highlight() {
            var current = null;
            headings.forEach(function (h) {
                if (h.el.getBoundingClientRect().top <= 120) current = h;
            });
            links.forEach(function (l) { l.classList.remove('active'); });
            if (current) current.link.classList.add('active');
        }

        window.addEventListener('scroll', highlight, { passive: true });
        highlight();
    }

    function initFavorite() {
        var btn = document.getElementById('bp-fav-btn');
        if (!btn) return;
        var aid = btn.getAttribute('data-article-id');
        if (!aid) return;

        fetch('/article/' + aid + '/favorite/status/').then(function (r) { return r.json(); }).then(function (res) {
            if (res.code !== 1) return;
            var icon = btn.querySelector('i');
            if (res.favorited && icon) icon.className = 'fa fa-heart';
            var cnt = document.getElementById('bp-fav-count');
            if (cnt) cnt.textContent = res.count || 0;
        }).catch(function () {});

        btn.addEventListener('click', function () {
            var csrf = document.querySelector('meta[name="csrf-token"]');
            fetch('/article/' + aid + '/favorite/', {
                method: 'POST',
                headers: { 'X-CSRFToken': csrf ? csrf.getAttribute('content') : '' },
            }).then(function (r) { return r.json(); }).then(function (res) {
                if (res.code === 0) {
                    showToast(res.msg || '请先登录', 'warn');
                    return;
                }
                var icon = btn.querySelector('i');
                if (icon) icon.className = res.favorited ? 'fa fa-heart' : 'fa fa-heart-o';
                var cnt = document.getElementById('bp-fav-count');
                if (cnt) cnt.textContent = res.count || 0;
            });
        });
    }

    function init() {
        initProgress();
        initToc();
        initFavorite();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();

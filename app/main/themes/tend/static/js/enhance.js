(function () {
    'use strict';

    var I18N = {
        zh: { search_ph: '搜索文章...', continue: '继续阅读', font_up: '放大字体', font_down: '缩小字体' },
        en: { search_ph: 'Search...', continue: 'Continue reading', font_up: 'Font +', font_down: 'Font -' },
    };

    function locale() {
        return document.documentElement.lang === 'en' ? 'en' : 'zh';
    }

    function t(key) {
        return (I18N[locale()] || I18N.zh)[key] || key;
    }

    function applyFontScale(pct) {
        document.documentElement.style.fontSize = pct + '%';
        try { localStorage.setItem('bp-font-scale', String(pct)); } catch (e) {}
    }

    function initFontScale() {
        var saved = parseInt(localStorage.getItem('bp-font-scale') || '100', 10);
        if (saved >= 80 && saved <= 140) applyFontScale(saved);
    }

    function initKeyboard() {
        document.addEventListener('keydown', function (e) {
            if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.isContentEditable)) return;
            if (e.key === '/') {
                var s = document.querySelector('.bp-search input[type="search"]');
                if (s) { e.preventDefault(); s.focus(); }
            }
        });
    }

    function initLazyImages() {
        document.querySelectorAll('.article-body img, .bp-article-body img').forEach(function (img) {
            if (!img.loading) img.loading = 'lazy';
            if (!img.decoding) img.decoding = 'async';
        });
    }

    function initReadingProgress() {
        var body = document.querySelector('.bp-article-body, .article-body');
        if (!body) return;
        var articleId = document.getElementById('bp-fav-btn');
        articleId = articleId ? articleId.getAttribute('data-article-id') : null;
        if (!articleId) return;
        var timer;
        function report() {
            clearTimeout(timer);
            timer = setTimeout(function () {
                var rect = body.getBoundingClientRect();
                var total = body.scrollHeight - window.innerHeight;
                if (total <= 0) return;
                var scrolled = window.scrollY - (body.offsetTop - 80);
                var pct = Math.min(100, Math.max(0, Math.round((scrolled / total) * 100)));
                fetch('/api/reading/progress/', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': (document.querySelector('meta[name="csrf-token"]') || {}).content || '' },
                    body: JSON.stringify({ article_id: parseInt(articleId, 10), progress_pct: pct }),
                }).catch(function () {});
            }, 800);
        }
        window.addEventListener('scroll', report, { passive: true });
    }

    function initContinueReading() {
        var box = document.getElementById('bp-continue-reading');
        if (!box) return;
        fetch('/api/continue-reading/').then(function (r) { return r.json(); }).then(function (res) {
            if (!res.items || !res.items.length) return;
            var html = '<div class="bp-widget-header"><i class="fa fa-bookmark"></i> ' + t('continue') + '</div><div class="bp-widget-body"><ul class="bp-widget-list">';
            res.items.forEach(function (it) {
                html += '<li><a href="' + it.url + '">' + it.title + ' <small>(' + it.progress + '%)</small></a></li>';
            });
            html += '</ul></div>';
            box.innerHTML = html;
            box.hidden = false;
        }).catch(function () {});
    }

    function initAutosave() {
        var ta = document.getElementById('comment-form');
        if (!ta || !window.SimpleMDE) return;
        var timer;
        function save() {
            var val = ta.value || '';
            fetch('/api/autosave/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'X-CSRFToken': (document.querySelector('meta[name="csrf-token"]') || {}).content || '' },
                body: JSON.stringify({ scope: 'comment', ref_id: 0, content: val }),
            }).catch(function () {});
        }
        ta.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(save, 3000); });
    }

    function initPwa() {
        if (!('serviceWorker' in navigator)) return;
        navigator.serviceWorker.register('/sw.js').catch(function () {});
    }

    window.BpEnhance = { applyFontScale: applyFontScale, t: t };

    function init() {
        initFontScale();
        initKeyboard();
        initLazyImages();
        initReadingProgress();
        initContinueReading();
        initAutosave();
        initPwa();
    }

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
})();

(function () {
    var grid = document.getElementById('moment-grid');
    if (!grid) return;

    var feedUrl = grid.getAttribute('data-feed-url') || '/shorts/feed/';
    var player = document.getElementById('moment-player');
    var playerVideo = document.getElementById('moment-player-video');
    var danmakuStage = document.getElementById('moment-danmaku-stage');
    var danmakuOn = document.getElementById('moment-danmaku-on');
    var prevBtn = document.getElementById('moment-player-prev');
    var nextBtn = document.getElementById('moment-player-next');
    var commentList = document.getElementById('moment-comment-list');
    var commentEmpty = document.getElementById('moment-comment-empty');
    var commentForm = document.getElementById('moment-comment-form');
    var commentLogin = document.getElementById('moment-comment-login');

    var currentId = null;
    var currentIndex = -1;
    var playlist = [];
    var loading = false;
    var ended = false;

    var danmakuPool = [];
    var danmakuShown = {};
    var danmakuLanes = [];
    var DANMAKU_LANES = 12;
    var DANMAKU_COLORS = ['#ffffff', '#fb7299', '#f9f871', '#7dd3fc', '#86efac', '#f472b6'];

    function csrfToken() {
        var m = document.querySelector('meta[name="csrf-token"]');
        return m ? m.getAttribute('content') : '';
    }

    function postJson(url, data, cb) {
        fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken()
            },
            body: JSON.stringify(data || {})
        }).then(function (r) { return r.json(); }).then(cb).catch(function () {
            cb({ code: 1 });
        });
    }

    function getJson(url, cb) {
        fetch(url).then(function (r) { return r.json(); }).then(cb).catch(function () {
            cb({ code: 1 });
        });
    }

    function formatCount(n) {
        n = parseInt(n, 10) || 0;
        if (n >= 10000) return (n / 10000).toFixed(1) + '万';
        return String(n);
    }

    function isLogin() {
        return window.BP_MOMENT && window.BP_MOMENT.isLogin;
    }

    function requireLogin() {
        window.location.href = (window.BP_MOMENT && window.BP_MOMENT.loginUrl) || '/login/';
    }

    function updateAuthUI() {
        var loggedIn = isLogin();
        if (commentForm) commentForm.hidden = !loggedIn;
        if (commentLogin) commentLogin.hidden = loggedIn;
        var danmakuBar = document.querySelector('.bp-moment-danmaku-bar');
        if (danmakuBar) {
            danmakuBar.querySelectorAll('#moment-danmaku-input, #moment-danmaku-send').forEach(function (el) {
                if (!loggedIn) el.setAttribute('disabled', 'disabled');
                else el.removeAttribute('disabled');
            });
        }
    }

    function cardHtml(item) {
        var title = item.title || item.content || '未命名视频';
        var cover = item.cover_url
            ? '<img src="' + item.cover_url + '" alt="" loading="lazy">'
            : '<video src="' + item.video_url + '" muted preload="metadata" playsinline></video>';
        return '<article class="bp-moment-card" data-id="' + item.id + '"' +
            ' data-video="' + item.video_url + '"' +
            ' data-title="' + (item.title || item.content || '').replace(/"/g, '&quot;') + '"' +
            ' data-desc="' + (item.content || '').replace(/"/g, '&quot;') + '"' +
            ' data-author="' + (item.author || '用户').replace(/"/g, '&quot;') + '"' +
            ' data-likes="' + (item.like_count || 0) + '"' +
            ' data-views="' + (item.vc || 0) + '"' +
            (item.cover_url ? ' data-cover="' + item.cover_url + '"' : '') + '>' +
            '<div class="bp-moment-card-cover">' + cover +
            '<div class="bp-moment-card-shade"></div>' +
            '<span class="bp-moment-card-play"><i class="fa fa-play"></i></span></div>' +
            '<div class="bp-moment-card-body">' +
            '<h3 class="bp-moment-card-title">' + title + '</h3>' +
            '<div class="bp-moment-card-meta">' +
            '<span class="bp-moment-card-author"><i class="fa fa-user-circle-o"></i> ' + (item.author || '用户') + '</span>' +
            '<span><i class="fa fa-play-circle-o"></i> ' + formatCount(item.vc) + '</span>' +
            '<span><i class="fa fa-heart-o"></i> ' + formatCount(item.like_count) + '</span>' +
            '</div></div></article>';
    }

    function refreshPlaylist() {
        playlist = Array.prototype.slice.call(grid.querySelectorAll('.bp-moment-card'));
    }

    function bindCards(root) {
        (root || grid).querySelectorAll('.bp-moment-card').forEach(function (card) {
            if (card._bound) return;
            card._bound = true;
            card.addEventListener('click', function () {
                refreshPlaylist();
                currentIndex = playlist.indexOf(card);
                openPlayer(card);
            });
        });
    }

    function cardById(id) {
        return grid.querySelector('.bp-moment-card[data-id="' + id + '"]');
    }

    function fillPlayerMeta(card) {
        document.getElementById('moment-player-title').textContent =
            card.getAttribute('data-title') || '未命名视频';
        document.getElementById('moment-player-author').textContent =
            '@' + (card.getAttribute('data-author') || '用户');
        document.getElementById('moment-player-desc').textContent =
            card.getAttribute('data-desc') || '';
        document.getElementById('moment-player-like-count').textContent =
            formatCount(card.getAttribute('data-likes'));
        document.getElementById('moment-player-views').textContent =
            formatCount(card.getAttribute('data-views'));
    }

    function updateNavButtons() {
        if (prevBtn) prevBtn.disabled = currentIndex <= 0;
        if (nextBtn) nextBtn.disabled = currentIndex < 0 || currentIndex >= playlist.length - 1;
    }

    function avatarLetter(name) {
        return (name || '用').charAt(0).toUpperCase();
    }

    function renderCommentItem(c) {
        return '<div class="bp-moment-comment-item" data-id="' + c.id + '">' +
            '<div class="bp-moment-comment-avatar">' + avatarLetter(c.username) + '</div>' +
            '<div class="bp-moment-comment-body">' +
            '<div class="bp-moment-comment-meta"><strong>' + (c.username || '用户') + '</strong>' +
            '<span>' + (c.ctime || '') + '</span></div>' +
            '<p>' + (c.content || '').replace(/</g, '&lt;').replace(/>/g, '&gt;') + '</p>' +
            '</div></div>';
    }

    function loadComments(videoId) {
        if (!commentList) return;
        commentList.querySelectorAll('.bp-moment-comment-item').forEach(function (el) { el.remove(); });
        if (commentEmpty) commentEmpty.hidden = false;
        getJson('/shorts/' + videoId + '/comments/', function (res) {
            if (res.code !== 0) return;
            var items = res.items || [];
            document.getElementById('moment-player-comment-count').textContent = formatCount(res.count || items.length);
            if (!items.length) {
                if (commentEmpty) commentEmpty.hidden = false;
                return;
            }
            if (commentEmpty) commentEmpty.hidden = true;
            items.forEach(function (c) {
                var tmp = document.createElement('div');
                tmp.innerHTML = renderCommentItem(c);
                commentList.appendChild(tmp.firstChild);
            });
            commentList.scrollTop = commentList.scrollHeight;
        });
    }

    function resetDanmaku() {
        danmakuPool = [];
        danmakuShown = {};
        danmakuLanes = [];
        if (danmakuStage) danmakuStage.innerHTML = '';
    }

    function loadDanmaku(videoId) {
        resetDanmaku();
        getJson('/shorts/' + videoId + '/danmaku/', function (res) {
            if (res.code !== 0) return;
            danmakuPool = (res.items || []).slice().sort(function (a, b) {
                return (a.time_sec || 0) - (b.time_sec || 0);
            });
        });
    }

    function pickLane() {
        var now = Date.now();
        danmakuLanes = danmakuLanes.filter(function (l) { return now - l.t < 9000; });
        for (var i = 0; i < DANMAKU_LANES; i++) {
            var busy = danmakuLanes.some(function (l) { return l.i === i; });
            if (!busy) return i;
        }
        return Math.floor(Math.random() * DANMAKU_LANES);
    }

    function spawnDanmaku(item, immediate) {
        if (!danmakuStage || !danmakuOn || !danmakuOn.checked) return;
        var lane = pickLane();
        var topPct = 6 + lane * (84 / DANMAKU_LANES);
        var el = document.createElement('div');
        el.className = 'bp-moment-danmaku-item';
        el.textContent = item.content;
        el.style.color = item.color || '#ffffff';
        el.style.top = topPct + '%';
        if (immediate) {
            var stageW = danmakuStage.offsetWidth || 640;
            var startX = stageW * 0.35;
            el.style.transform = 'translateX(-' + startX + 'px)';
            el.style.animation = 'none';
            el.style.transition = 'transform 9s linear';
            requestAnimationFrame(function () {
                el.style.transform = 'translateX(-' + (stageW + el.offsetWidth + 40) + 'px)';
            });
        }
        danmakuStage.appendChild(el);
        danmakuLanes.push({ i: lane, t: Date.now() });
        setTimeout(function () {
            if (el.parentNode) el.parentNode.removeChild(el);
        }, 9500);
    }

    function onTimeUpdate() {
        if (!playerVideo || !danmakuOn || !danmakuOn.checked) return;
        var t = playerVideo.currentTime;
        danmakuPool.forEach(function (d) {
            var key = d.id || (d.time_sec + ':' + d.content);
            if (danmakuShown[key]) return;
            if (Math.abs((d.time_sec || 0) - t) < 0.35) {
                danmakuShown[key] = true;
                spawnDanmaku(d, false);
            }
        });
    }

    function openPlayer(card) {
        if (!player || !playerVideo || !card) return;
        currentId = card.getAttribute('data-id');
        playerVideo.src = card.getAttribute('data-video');
        playerVideo.poster = card.getAttribute('data-cover') || '';
        fillPlayerMeta(card);
        player.hidden = false;
        document.body.classList.add('bp-moment-player-open');
        updateNavButtons();
        updateAuthUI();
        loadComments(currentId);
        loadDanmaku(currentId);
        playerVideo.play().catch(function () {});
        postJson('/shorts/' + currentId + '/play/', {});
    }

    function openByIndex(index) {
        if (index < 0 || index >= playlist.length) return;
        currentIndex = index;
        openPlayer(playlist[index]);
    }

    function closePlayer() {
        if (!player || !playerVideo) return;
        player.hidden = true;
        document.body.classList.remove('bp-moment-player-open');
        playerVideo.pause();
        playerVideo.removeAttribute('src');
        playerVideo.load();
        currentId = null;
        currentIndex = -1;
        resetDanmaku();
    }

    if (player) {
        player.querySelectorAll('[data-close]').forEach(function (el) {
            el.addEventListener('click', closePlayer);
        });
        document.addEventListener('keydown', function (e) {
            if (player.hidden) return;
            if (e.key === 'Escape') closePlayer();
            if (e.key === 'ArrowLeft') openByIndex(currentIndex - 1);
            if (e.key === 'ArrowRight') openByIndex(currentIndex + 1);
        });
    }

    if (prevBtn) {
        prevBtn.addEventListener('click', function (e) {
            e.stopPropagation();
            openByIndex(currentIndex - 1);
        });
    }
    if (nextBtn) {
        nextBtn.addEventListener('click', function (e) {
            e.stopPropagation();
            openByIndex(currentIndex + 1);
        });
    }

    if (playerVideo) {
        playerVideo.addEventListener('timeupdate', onTimeUpdate);
        playerVideo.addEventListener('seeked', function () {
            danmakuShown = {};
            if (danmakuStage) danmakuStage.innerHTML = '';
            danmakuLanes = [];
        });
    }

    var likeBtn = document.getElementById('moment-player-like');
    if (likeBtn) {
        likeBtn.addEventListener('click', function () {
            if (!isLogin()) { requireLogin(); return; }
            if (!currentId) return;
            postJson('/shorts/' + currentId + '/like/', {}, function (res) {
                if (res.code !== 0 || !res.data) return;
                var icon = likeBtn.querySelector('i');
                if (icon) icon.className = res.data.liked ? 'fa fa-heart' : 'fa fa-heart-o';
                document.getElementById('moment-player-like-count').textContent =
                    formatCount(res.data.count);
                var card = cardById(currentId);
                if (card) {
                    card.setAttribute('data-likes', res.data.count);
                    var meta = card.querySelector('.bp-moment-card-meta span:last-child');
                    if (meta) meta.innerHTML = '<i class="fa fa-heart-o"></i> ' + formatCount(res.data.count);
                }
            });
        });
    }

    var commentSubmit = document.getElementById('moment-comment-submit');
    if (commentSubmit) {
        commentSubmit.addEventListener('click', function () {
            if (!isLogin()) { requireLogin(); return; }
            if (!currentId) return;
            var input = document.getElementById('moment-comment-input');
            var content = input ? input.value.trim() : '';
            if (!content) return;
            postJson('/shorts/' + currentId + '/comment/', { content: content }, function (res) {
                if (res.code !== 0 || !res.data) {
                    if (res.msg) alert(res.msg);
                    return;
                }
                if (input) input.value = '';
                if (commentEmpty) commentEmpty.hidden = true;
                var tmp = document.createElement('div');
                tmp.innerHTML = renderCommentItem(res.data);
                commentList.appendChild(tmp.firstChild);
                commentList.scrollTop = commentList.scrollHeight;
                document.getElementById('moment-player-comment-count').textContent =
                    formatCount(res.data.count);
            });
        });
    }

    var danmakuSend = document.getElementById('moment-danmaku-send');
    var danmakuInput = document.getElementById('moment-danmaku-input');
    function sendDanmaku() {
        if (!isLogin()) { requireLogin(); return; }
        if (!currentId || !playerVideo) return;
        var content = danmakuInput ? danmakuInput.value.trim() : '';
        if (!content) return;
        var color = DANMAKU_COLORS[Math.floor(Math.random() * DANMAKU_COLORS.length)];
        var timeSec = playerVideo.currentTime || 0;
        postJson('/shorts/' + currentId + '/danmaku/', {
            content: content,
            time_sec: timeSec,
            color: color
        }, function (res) {
            if (res.code !== 0 || !res.data) {
                if (res.msg) alert(res.msg);
                return;
            }
            if (danmakuInput) danmakuInput.value = '';
            danmakuPool.push(res.data);
            danmakuPool.sort(function (a, b) { return (a.time_sec || 0) - (b.time_sec || 0); });
            spawnDanmaku(res.data, true);
        });
    }
    if (danmakuSend) danmakuSend.addEventListener('click', sendDanmaku);
    if (danmakuInput) {
        danmakuInput.addEventListener('keydown', function (e) {
            if (e.key === 'Enter') { e.preventDefault(); sendDanmaku(); }
        });
    }

    function loadMore() {
        if (loading || ended) return;
        refreshPlaylist();
        if (!playlist.length) return;
        var last = playlist[playlist.length - 1];
        var cursor = last.getAttribute('data-id');
        loading = true;
        var btn = document.getElementById('moment-load-btn');
        if (btn) btn.textContent = '加载中…';
        fetch(feedUrl + '?cursor=' + cursor + '&size=12')
            .then(function (r) { return r.json(); })
            .then(function (res) {
                loading = false;
                if (btn) btn.textContent = '加载更多';
                if (res.code !== 0 || !res.items || !res.items.length) {
                    ended = true;
                    var wrap = document.getElementById('moment-loadmore');
                    if (wrap) wrap.style.display = 'none';
                    return;
                }
                var html = res.items.map(cardHtml).join('');
                var tmp = document.createElement('div');
                tmp.innerHTML = html;
                while (tmp.firstChild) {
                    grid.appendChild(tmp.firstChild);
                }
                bindCards(grid);
                refreshPlaylist();
                if (!player.hidden) updateNavButtons();
            })
            .catch(function () {
                loading = false;
                if (btn) btn.textContent = '加载更多';
            });
    }

    var loadBtn = document.getElementById('moment-load-btn');
    if (loadBtn) loadBtn.addEventListener('click', loadMore);

    refreshPlaylist();
    bindCards(grid);
    updateAuthUI();

    var playId = sessionStorage.getItem('momentPlayId');
    if (playId) {
        sessionStorage.removeItem('momentPlayId');
        var target = cardById(playId);
        if (target) {
            refreshPlaylist();
            currentIndex = playlist.indexOf(target);
            openPlayer(target);
        }
    }
})();

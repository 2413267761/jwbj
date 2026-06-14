(function () {
    var pad = document.getElementById('reaction-pad');
    var result = document.getElementById('reaction-result');
    var bestEl = document.getElementById('game-best');
    var best = parseInt(localStorage.getItem('bpReactionBest') || '0', 10) || null;
    var running = false, waitTimer = null, startTime = 0, state = 'idle';

    if (best) bestEl.textContent = best + 'ms';

    function setState(s, text) {
        state = s;
        pad.className = 'bp-game-reaction-pad is-' + s;
        pad.textContent = text;
    }

    function stop(manual) {
        running = false;
        clearTimeout(waitTimer);
        if (manual) {
            setState('idle', '已结束测试');
            result.textContent = '点击「开始」重新测试';
        }
        if (window.BP_GAME) window.BP_GAME.setRunning(false);
    }

    function start() {
        if (running) return;
        running = true;
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
        result.textContent = '';
        setState('wait', '等待变绿…');
        waitTimer = setTimeout(function () {
            startTime = Date.now();
            setState('ready', '点击！');
        }, 1200 + Math.random() * 2500);
    }

    pad.addEventListener('click', function () {
        if (!running && state === 'idle') return start();
        if (!running) return;
        if (state === 'wait') {
            clearTimeout(waitTimer);
            running = false;
            setState('idle', '太早了！点击开始');
            result.textContent = '请等屏幕变绿再点击';
            if (window.BP_GAME) window.BP_GAME.setRunning(false);
            return;
        }
        if (state === 'ready') {
            var ms = Date.now() - startTime;
            running = false;
            setState('idle', '点击开始测试');
            result.textContent = '反应时间：' + ms + ' ms';
            if (!best || ms < best) {
                best = ms;
                localStorage.setItem('bpReactionBest', String(best));
                bestEl.textContent = best + 'ms';
                result.textContent += ' 🎉 新纪录！';
            }
            if (window.BP_GAME) window.BP_GAME.setRunning(false);
        }
    });

    document.getElementById('btn-start').addEventListener('click', start);
    if (window.BP_GAME) {
        window.BP_GAME.register({
            isRunning: function () { return running; },
            stop: function (m) { if (running) stop(!!m); }
        });
    }
})();

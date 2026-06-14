(function () {
    var triesEl = document.getElementById('game-score');
    var hint = document.getElementById('guess-hint');
    var input = document.getElementById('guess-input');
    var btnGuess = document.getElementById('btn-guess');
    var overlay = document.getElementById('game-overlay');
    var overlayMsg = document.getElementById('overlay-msg');
    var target, tries, maxTries = 8, running = false;

    function start() {
        target = Math.floor(Math.random() * 100) + 1;
        tries = maxTries;
        running = true;
        triesEl.textContent = String(tries);
        hint.textContent = '请输入你的猜测';
        input.value = '';
        input.disabled = false;
        btnGuess.disabled = false;
        overlay.hidden = true;
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
        input.focus();
    }

    function end(win, manual) {
        running = false;
        input.disabled = true;
        btnGuess.disabled = true;
        if (win) {
            overlayMsg.textContent = '答案就是 ' + target + '，你用了 ' + (maxTries - tries + 1) + ' 次猜中';
            overlay.hidden = false;
        } else if (manual) {
            hint.textContent = '游戏已结束，答案是 ' + target;
        } else {
            overlay.querySelector('h3').textContent = '没猜中';
            overlayMsg.textContent = '正确答案是 ' + target;
            overlay.hidden = false;
        }
        if (window.BP_GAME) window.BP_GAME.setRunning(false);
    }

    function guess() {
        if (!running) return;
        var n = parseInt(input.value, 10);
        if (isNaN(n) || n < 1 || n > 100) {
            hint.textContent = '请输入 1～100 的整数';
            return;
        }
        tries--;
        triesEl.textContent = String(tries);
        if (n === target) return end(true);
        if (tries <= 0) return end(false);
        hint.textContent = n < target ? '太小了，再大一点 ↑' : '太大了，再小一点 ↓';
        input.value = '';
        input.focus();
    }

    document.getElementById('btn-start').addEventListener('click', start);
    document.getElementById('btn-restart').addEventListener('click', start);
    btnGuess.addEventListener('click', guess);
    input.addEventListener('keydown', function (e) { if (e.key === 'Enter') guess(); });
    if (window.BP_GAME) {
        window.BP_GAME.register({
            isRunning: function () { return running; },
            stop: function (m) { if (running) end(false, !!m); }
        });
    }
})();

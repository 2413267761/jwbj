(function () {
    var scoreEl = document.getElementById('game-score');
    var result = document.getElementById('rps-result');
    var picks = ['rock', 'scissors', 'paper'];
    var labels = { rock: '石头', scissors: '剪刀', paper: '布' };
    var emoji = { rock: '✊', scissors: '✌️', paper: '✋' };
    var beats = { rock: 'scissors', scissors: 'paper', paper: 'rock' };
    var streak = 0, running = false;

    function start() {
        streak = 0;
        running = true;
        scoreEl.textContent = '0';
        result.textContent = '选择出拳吧';
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
    }

    function play(player) {
        if (!running) return;
        var cpu = picks[Math.floor(Math.random() * 3)];
        var msg = '你出 ' + labels[player] + ' ' + emoji[player] + '，电脑出 ' + labels[cpu] + ' ' + emoji[cpu] + ' — ';
        if (player === cpu) {
            result.textContent = msg + '平局';
        } else if (beats[player] === cpu) {
            streak++;
            scoreEl.textContent = String(streak);
            result.textContent = msg + '你赢了！连胜 ' + streak;
        } else {
            result.textContent = msg + '你输了，连胜归零';
            streak = 0;
            scoreEl.textContent = '0';
        }
    }

    function stop(manual) {
        if (!running) return;
        running = false;
        if (manual) result.textContent = '游戏已结束，最高连胜 ' + streak;
        if (window.BP_GAME) window.BP_GAME.setRunning(false);
    }

    document.querySelectorAll('.bp-game-rps-btn').forEach(function (btn) {
        btn.addEventListener('click', function () {
            if (!running) start();
            play(btn.dataset.pick);
        });
    });
    document.getElementById('btn-start').addEventListener('click', start);
    if (window.BP_GAME) {
        window.BP_GAME.register({
            isRunning: function () { return running; },
            stop: function (m) { stop(!!m); }
        });
    }
})();

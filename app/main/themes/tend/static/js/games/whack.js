(function () {
    var holes = document.querySelectorAll('.bp-game-whack-hole');
    var scoreEl = document.getElementById('game-score');
    var timerEl = document.getElementById('game-timer');
    var overlay = document.getElementById('game-overlay');
    var overlayTitle = overlay.querySelector('h3');
    var overlayScore = document.getElementById('overlay-score');
    var score = 0;
    var timeLeft = 60;
    var gameTimer = null;
    var moleTimer = null;
    var scheduleTimer = null;
    var running = false;
    var currentHole = null;

    function hideMole() {
        if (currentHole) {
            currentHole.classList.remove('is-up');
            currentHole = null;
        }
    }

    function showRandomMole() {
        if (!running) return;
        hideMole();
        var idx = Math.floor(Math.random() * holes.length);
        currentHole = holes[idx];
        currentHole.classList.add('is-up');
        var duration = Math.max(900, 1600 - score * 3);
        moleTimer = setTimeout(hideMole, duration);
    }

    function tick() {
        timeLeft--;
        timerEl.textContent = String(timeLeft);
        if (timeLeft <= 0) endGame(false);
    }

    function clearTimers() {
        clearInterval(gameTimer);
        clearTimeout(moleTimer);
        clearTimeout(scheduleTimer);
        gameTimer = moleTimer = scheduleTimer = null;
    }

    function endGame(manual) {
        if (!running) return;
        running = false;
        clearTimers();
        hideMole();
        if (overlayTitle) overlayTitle.textContent = manual ? '游戏已结束' : '时间到！';
        overlayScore.textContent = String(score);
        overlay.hidden = false;
        if (window.BP_GAME) window.BP_GAME.setRunning(false);
    }

    function scheduleNext() {
        if (!running) return;
        scheduleTimer = setTimeout(function () {
            if (!running) return;
            showRandomMole();
            scheduleNext();
        }, 1100 + Math.random() * 900);
    }

    function start() {
        if (running) return;
        score = 0;
        timeLeft = 60;
        scoreEl.textContent = '0';
        timerEl.textContent = '60';
        overlay.hidden = true;
        running = true;
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
        gameTimer = setInterval(tick, 1000);
        showRandomMole();
        scheduleNext();
    }

    holes.forEach(function (hole) {
        hole.querySelector('.bp-game-whack-mole').addEventListener('click', function () {
            if (!running || !hole.classList.contains('is-up')) return;
            score += 1;
            scoreEl.textContent = String(score);
            hole.classList.remove('is-up');
            if (hole === currentHole) currentHole = null;
        });
    });

    document.getElementById('btn-start').addEventListener('click', start);
    document.getElementById('btn-restart').addEventListener('click', start);

    if (window.BP_GAME) {
        window.BP_GAME.register({
            isRunning: function () { return running; },
            stop: function (manual) { endGame(!!manual); }
        });
    }
})();

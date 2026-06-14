(function () {
    var canvas = document.getElementById('game-canvas');
    var ctx = canvas.getContext('2d');
    var scoreEl = document.getElementById('game-score');
    var overlay = document.getElementById('game-overlay');
    var overlayScore = document.getElementById('overlay-score');
    var W = canvas.width, H = canvas.height;
    var bird, pipes, score, running, animId, gravity = 0.35;

    function reset() {
        bird = { x: 80, y: H / 2, vy: 0, r: 14 };
        pipes = [];
        score = 0;
        scoreEl.textContent = '0';
        overlay.hidden = true;
    }

    function flap() {
        if (!running) return;
        bird.vy = -6.5;
    }

    function draw() {
        var g = ctx.createLinearGradient(0, 0, 0, H);
        g.addColorStop(0, '#7dd3fc'); g.addColorStop(1, '#e0f2fe');
        ctx.fillStyle = g;
        ctx.fillRect(0, 0, W, H);
        pipes.forEach(function (p) {
            ctx.fillStyle = '#22c55e';
            ctx.fillRect(p.x, 0, 52, p.top);
            ctx.fillRect(p.x, p.top + p.gap, 52, H);
        });
        ctx.font = '28px serif';
        ctx.fillText('🐦', bird.x - 14, bird.y + 8);
    }

    function update() {
        bird.vy += gravity;
        bird.y += bird.vy;
        if (bird.y < bird.r || bird.y > H - bird.r) return end(false);
        if (pipes.length === 0 || pipes[pipes.length - 1].x < W - 200) {
            var top = 80 + Math.random() * (H - 220);
            pipes.push({ x: W, top: top, gap: 150, passed: false });
        }
        pipes.forEach(function (p) {
            p.x -= 2.2;
            if (!p.passed && p.x + 52 < bird.x) { p.passed = true; score++; scoreEl.textContent = String(score); }
            if (bird.x + bird.r > p.x && bird.x - bird.r < p.x + 52 &&
                (bird.y - bird.r < p.top || bird.y + bird.r > p.top + p.gap)) return end(false);
        });
        pipes = pipes.filter(function (p) { return p.x > -60; });
        draw();
        if (running) animId = requestAnimationFrame(update);
    }

    function end(manual) {
        running = false;
        cancelAnimationFrame(animId);
        document.getElementById('overlay-title').textContent = manual ? '游戏已结束' : '游戏结束';
        overlayScore.textContent = String(score);
        overlay.hidden = false;
        if (window.BP_GAME) window.BP_GAME.setRunning(false);
    }

    function start() {
        if (running) return;
        reset();
        running = true;
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
        update();
    }

    canvas.addEventListener('click', flap);
    document.addEventListener('keydown', function (e) {
        if (e.code === 'Space') { e.preventDefault(); if (!running) start(); else flap(); }
    });
    document.getElementById('btn-start').addEventListener('click', start);
    document.getElementById('btn-restart').addEventListener('click', start);
    if (window.BP_GAME) {
        window.BP_GAME.register({
            isRunning: function () { return running; },
            stop: function (m) { if (running) end(!!m); }
        });
    }
    draw();
})();

(function () {
    var canvas = document.getElementById('game-canvas');
    var ctx = canvas.getContext('2d');
    var scoreEl = document.getElementById('game-score');
    var livesEl = document.getElementById('game-lives');
    var overlay = document.getElementById('game-overlay');
    var overlayTitle = document.getElementById('overlay-title');
    var overlayScore = document.getElementById('overlay-score');
    var W = canvas.width;
    var H = canvas.height;
    var paddle, ball, bricks, score, lives, running, animId;
    var BRICK_ROWS = 3;
    var BRICK_COLS = 6;

    function initBricks() {
        bricks = [];
        var colors = ['#06a7ff', '#6366f1', '#8b5cf6'];
        var brickW = 68;
        var gap = 10;
        var offsetX = (W - BRICK_COLS * brickW - (BRICK_COLS - 1) * gap) / 2;
        for (var r = 0; r < BRICK_ROWS; r++) {
            for (var c = 0; c < BRICK_COLS; c++) {
                bricks.push({
                    x: offsetX + c * (brickW + gap),
                    y: 36 + r * 30,
                    w: brickW,
                    h: 24,
                    alive: true,
                    color: colors[r]
                });
            }
        }
    }

    function reset() {
        paddle = { x: W / 2 - 55, w: 110, h: 12 };
        ball = { x: W / 2, y: H - 60, vx: 2.2, vy: -2.2, r: 8 };
        score = 0;
        lives = 5;
        initBricks();
        scoreEl.textContent = '0';
        livesEl.textContent = '5';
        overlay.hidden = true;
    }

    function draw() {
        ctx.fillStyle = '#0f172a';
        ctx.fillRect(0, 0, W, H);
        bricks.forEach(function (b) {
            if (!b.alive) return;
            ctx.fillStyle = b.color;
            roundRect(ctx, b.x, b.y, b.w, b.h, 4);
            ctx.fill();
        });
        ctx.fillStyle = '#06a7ff';
        roundRect(ctx, paddle.x, H - 22, paddle.w, paddle.h, 6);
        ctx.fill();
        ctx.fillStyle = '#f8fafc';
        ctx.beginPath();
        ctx.arc(ball.x, ball.y, ball.r, 0, Math.PI * 2);
        ctx.fill();
    }

    function roundRect(c, x, y, w, h, r) {
        c.beginPath();
        c.moveTo(x + r, y);
        c.arcTo(x + w, y, x + w, y + h, r);
        c.arcTo(x + w, y + h, x, y + h, r);
        c.arcTo(x, y + h, x, y, r);
        c.arcTo(x, y, x + w, y, r);
        c.closePath();
    }

    function finish(title) {
        overlayTitle.textContent = title;
        overlayScore.textContent = String(score);
        overlay.hidden = false;
        running = false;
        cancelAnimationFrame(animId);
        if (window.BP_GAME) window.BP_GAME.setRunning(false);
    }

    function collideBricks() {
        bricks.forEach(function (b) {
            if (!b.alive) return;
            if (ball.x + ball.r > b.x && ball.x - ball.r < b.x + b.w &&
                ball.y + ball.r > b.y && ball.y - ball.r < b.y + b.h) {
                b.alive = false;
                ball.vy *= -1;
                score += 10;
                scoreEl.textContent = String(score);
            }
        });
        if (bricks.every(function (b) { return !b.alive; })) finish('恭喜通关！');
    }

    function update() {
        ball.x += ball.vx;
        ball.y += ball.vy;
        if (ball.x - ball.r < 0 || ball.x + ball.r > W) ball.vx *= -1;
        if (ball.y - ball.r < 0) ball.vy *= -1;
        if (ball.y + ball.r > H - 22 && ball.x > paddle.x && ball.x < paddle.x + paddle.w) {
            ball.vy = -Math.abs(ball.vy);
            var hit = (ball.x - paddle.x) / paddle.w - 0.5;
            ball.vx = hit * 4;
        }
        if (ball.y - ball.r > H) {
            lives--;
            livesEl.textContent = String(lives);
            if (lives <= 0) return finish('游戏结束');
            ball.x = W / 2;
            ball.y = H - 60;
            ball.vx = 2.2 * (Math.random() > 0.5 ? 1 : -1);
            ball.vy = -2.2;
        }
        collideBricks();
        draw();
        if (running) animId = requestAnimationFrame(update);
    }

    function start() {
        if (running) return;
        reset();
        running = true;
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
        update();
    }

    function stopGame(manual) {
        if (!running) return;
        finish(manual ? '游戏已结束' : '游戏结束');
    }

    document.getElementById('btn-start').addEventListener('click', start);
    document.getElementById('btn-restart').addEventListener('click', start);

    document.addEventListener('keydown', function (e) {
        if (!running) return;
        if (e.key === 'ArrowLeft') paddle.x = Math.max(0, paddle.x - 28);
        if (e.key === 'ArrowRight') paddle.x = Math.min(W - paddle.w, paddle.x + 28);
    });

    canvas.addEventListener('mousemove', function (e) {
        if (!running) return;
        var rect = canvas.getBoundingClientRect();
        var x = (e.clientX - rect.left) * (W / rect.width);
        paddle.x = Math.max(0, Math.min(W - paddle.w, x - paddle.w / 2));
    });

    if (window.BP_GAME) {
        window.BP_GAME.register({
            isRunning: function () { return running; },
            stop: function (manual) { stopGame(!!manual); }
        });
    }

    draw();
})();

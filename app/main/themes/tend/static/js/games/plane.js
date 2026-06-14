(function () {
    var canvas = document.getElementById('game-canvas');
    var ctx = canvas.getContext('2d');
    var scoreEl = document.getElementById('game-score');
    var overlay = document.getElementById('game-overlay');
    var overlayScore = document.getElementById('overlay-score');
    var W = canvas.width, H = canvas.height;
    var player, bullets, enemies, score, running, animId, spawnCd = 0;

    function reset() {
        player = { x: W / 2, y: H - 50, w: 36 };
        bullets = [];
        enemies = [];
        score = 0;
        spawnCd = 0;
        scoreEl.textContent = '0';
        overlay.hidden = true;
    }

    function draw() {
        var g = ctx.createLinearGradient(0, 0, 0, H);
        g.addColorStop(0, '#0c4a6e'); g.addColorStop(1, '#082f49');
        ctx.fillStyle = g;
        ctx.fillRect(0, 0, W, H);
        ctx.fillStyle = '#38bdf8';
        ctx.font = '28px serif';
        ctx.fillText('✈️', player.x - 16, player.y);
        bullets.forEach(function (b) {
            ctx.fillStyle = '#fde047';
            ctx.fillRect(b.x - 2, b.y - 8, 4, 12);
        });
        enemies.forEach(function (e) {
            ctx.fillStyle = '#f87171';
            ctx.font = '22px serif';
            ctx.fillText('👾', e.x - 12, e.y);
        });
    }

    function shoot() {
        if (!running) return;
        bullets.push({ x: player.x, y: player.y - 20 });
    }

    function update() {
        spawnCd--;
        if (spawnCd <= 0) {
            enemies.push({ x: 40 + Math.random() * (W - 80), y: -20, vy: 1.2 + Math.random() * 0.8 });
            spawnCd = 45 + Math.floor(Math.random() * 30);
        }
        bullets.forEach(function (b) { b.y -= 7; });
        bullets = bullets.filter(function (b) { return b.y > 0; });
        enemies.forEach(function (e) {
            e.y += e.vy;
            bullets.forEach(function (b) {
                if (Math.abs(b.x - e.x) < 20 && Math.abs(b.y - e.y) < 20) {
                    e.dead = true; b.dead = true; score += 10;
                }
            });
        });
        bullets = bullets.filter(function (b) { return !b.dead; });
        enemies = enemies.filter(function (e) {
            if (e.dead) return false;
            if (e.y > H + 20) return false;
            if (Math.abs(e.x - player.x) < 24 && Math.abs(e.y - player.y) < 24) {
                end(false);
                return false;
            }
            return true;
        });
        scoreEl.textContent = String(score);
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

    document.addEventListener('keydown', function (e) {
        if (!running) return;
        if (e.key === 'ArrowLeft') player.x = Math.max(20, player.x - 18);
        if (e.key === 'ArrowRight') player.x = Math.min(W - 20, player.x + 18);
        if (e.code === 'Space') { e.preventDefault(); shoot(); }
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

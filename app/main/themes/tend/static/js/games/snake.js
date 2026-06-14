(function () {
    var canvas = document.getElementById('game-canvas');
    var ctx = canvas.getContext('2d');
    var scoreEl = document.getElementById('game-score');
    var overlay = document.getElementById('game-overlay');
    var overlayTitle = document.getElementById('overlay-title');
    var overlayScore = document.getElementById('overlay-score');
    var CELL = 20;
    var COLS = canvas.width / CELL;
    var ROWS = canvas.height / CELL;
    var snake, dir, nextDir, food, score, timer, running;

    function reset() {
        snake = [{ x: 8, y: 10 }, { x: 7, y: 10 }];
        dir = { x: 1, y: 0 };
        nextDir = dir;
        score = 0;
        spawnFood();
        scoreEl.textContent = '0';
        overlay.hidden = true;
    }

    function spawnFood() {
        do {
            food = {
                x: Math.floor(Math.random() * COLS),
                y: Math.floor(Math.random() * ROWS)
            };
        } while (snake.some(function (s) { return s.x === food.x && s.y === food.y; }));
    }

    function draw() {
        ctx.fillStyle = '#1e293b';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.fillStyle = '#ef4444';
        ctx.beginPath();
        ctx.arc(food.x * CELL + CELL / 2, food.y * CELL + CELL / 2, CELL / 2 - 2, 0, Math.PI * 2);
        ctx.fill();
        snake.forEach(function (seg, i) {
            ctx.fillStyle = i === 0 ? '#22d3ee' : '#06a7ff';
            ctx.fillRect(seg.x * CELL + 1, seg.y * CELL + 1, CELL - 2, CELL - 2);
        });
    }

    function tick() {
        dir = nextDir;
        var head = { x: snake[0].x + dir.x, y: snake[0].y + dir.y };
        if (head.x < 0 || head.x >= COLS || head.y < 0 || head.y >= ROWS) return gameOver(false);
        if (snake.some(function (s) { return s.x === head.x && s.y === head.y; })) return gameOver(false);
        snake.unshift(head);
        if (head.x === food.x && head.y === food.y) {
            score += 10;
            scoreEl.textContent = String(score);
            spawnFood();
        } else {
            snake.pop();
        }
        draw();
    }

    function gameOver(manual) {
        running = false;
        clearInterval(timer);
        if (overlayTitle) overlayTitle.textContent = manual ? '游戏已结束' : '游戏结束';
        overlayScore.textContent = String(score);
        overlay.hidden = false;
        if (window.BP_GAME) window.BP_GAME.setRunning(false);
    }

    function start() {
        if (running) return;
        reset();
        running = true;
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
        draw();
        timer = setInterval(tick, 200);
    }

    document.getElementById('btn-start').addEventListener('click', start);
    document.getElementById('btn-restart').addEventListener('click', start);

    document.addEventListener('keydown', function (e) {
        var key = e.key.toLowerCase();
        var map = {
            arrowup: { x: 0, y: -1 }, w: { x: 0, y: -1 },
            arrowdown: { x: 0, y: 1 }, s: { x: 0, y: 1 },
            arrowleft: { x: -1, y: 0 }, a: { x: -1, y: 0 },
            arrowright: { x: 1, y: 0 }, d: { x: 1, y: 0 }
        };
        var d = map[key];
        if (!d) return;
        e.preventDefault();
        if (d.x === -dir.x && d.y === -dir.y) return;
        nextDir = d;
        if (!running) start();
    });

    if (window.BP_GAME) {
        window.BP_GAME.register({
            isRunning: function () { return running; },
            stop: function (manual) { if (running) gameOver(!!manual); }
        });
    }

    draw();
})();

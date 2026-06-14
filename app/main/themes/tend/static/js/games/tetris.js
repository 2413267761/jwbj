(function () {
    var canvas = document.getElementById('game-canvas');
    var ctx = canvas.getContext('2d');
    var scoreEl = document.getElementById('game-score');
    var overlay = document.getElementById('game-overlay');
    var overlayTitle = document.getElementById('overlay-title');
    var overlayScore = document.getElementById('overlay-score');
    var COLS = 10, ROWS = 20, CELL = 20;
    var shapes = [[[1,1,1,1]],[[1,1],[1,1]],[[0,1,0],[1,1,1]],[[1,0,0],[1,1,1]],[[0,0,1],[1,1,1]]];
    var colors = ['#06a7ff','#f59e0b','#8b5cf6','#22c55e','#ec4899'];
    var field, piece, px, py, score, running, timer;

    function newPiece() {
        var t = Math.floor(Math.random() * shapes.length);
        piece = { shape: shapes[t].map(function (r) { return r.slice(); }), color: colors[t] };
        px = 3; py = 0;
        if (collide()) end(false);
    }

    function collide(nx, ny, sh) {
        nx = nx == null ? px : nx; ny = ny == null ? py : ny; sh = sh || piece.shape;
        for (var r = 0; r < sh.length; r++) {
            for (var c = 0; c < sh[r].length; c++) {
                if (!sh[r][c]) continue;
                var x = nx + c, y = ny + r;
                if (x < 0 || x >= COLS || y >= ROWS || (y >= 0 && field[y][x])) return true;
            }
        }
        return false;
    }

    function merge() {
        piece.shape.forEach(function (row, r) {
            row.forEach(function (v, c) {
                if (v && py + r >= 0) field[py + r][px + c] = piece.color;
            });
        });
        var cleared = 0;
        for (var r = ROWS - 1; r >= 0; r--) {
            if (field[r].every(function (x) { return x; })) {
                field.splice(r, 1);
                field.unshift(Array(COLS).fill(0));
                cleared++; r++;
            }
        }
        if (cleared) { score += cleared * 100; scoreEl.textContent = String(score); }
        newPiece();
    }

    function rotate() {
        var sh = piece.shape;
        var n = sh[0].length, m = sh.length;
        var r = Array.from({ length: n }, function () { return Array(m).fill(0); });
        for (var i = 0; i < m; i++) {
            for (var j = 0; j < n; j++) r[j][m - 1 - i] = sh[i][j];
        }
        if (!collide(px, py, r)) piece.shape = r;
    }

    function draw() {
        ctx.fillStyle = '#0f172a';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        for (var r = 0; r < ROWS; r++) {
            for (var c = 0; c < COLS; c++) {
                if (field[r][c]) {
                    ctx.fillStyle = field[r][c];
                    ctx.fillRect(c * CELL, r * CELL, CELL - 1, CELL - 1);
                }
            }
        }
        piece.shape.forEach(function (row, r) {
            row.forEach(function (v, c) {
                if (!v || py + r < 0) return;
                ctx.fillStyle = piece.color;
                ctx.fillRect((px + c) * CELL, (py + r) * CELL, CELL - 1, CELL - 1);
            });
        });
    }

    function tick() {
        if (!running) return;
        if (!collide(px, py + 1)) py++;
        else merge();
        draw();
    }

    function end(manual) {
        running = false;
        clearInterval(timer);
        overlayTitle.textContent = manual ? '游戏已结束' : '游戏结束';
        overlayScore.textContent = String(score);
        overlay.hidden = false;
        if (window.BP_GAME) window.BP_GAME.setRunning(false);
    }

    function start() {
        field = Array.from({ length: ROWS }, function () { return Array(COLS).fill(0); });
        score = 0;
        scoreEl.textContent = '0';
        overlay.hidden = true;
        running = true;
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
        newPiece();
        draw();
        clearInterval(timer);
        timer = setInterval(tick, 650);
    }

    document.addEventListener('keydown', function (e) {
        if (!running) return;
        if (e.key === 'ArrowLeft' && !collide(px - 1, py)) px--;
        if (e.key === 'ArrowRight' && !collide(px + 1, py)) px++;
        if (e.key === 'ArrowDown') tick();
        if (e.key === 'ArrowUp') rotate();
        draw();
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

(function () {
    var SIZE = 9, MINES = 10;
    var board = document.getElementById('game-mines');
    var leftEl = document.getElementById('game-score');
    var overlay = document.getElementById('game-overlay');
    var overlayTitle = document.getElementById('overlay-title');
    var overlayMsg = document.getElementById('overlay-msg');
    var grid, revealed, flagged, running, firstClick = true;

    function init() {
        grid = Array.from({ length: SIZE }, function () { return Array(SIZE).fill(0); });
        revealed = Array.from({ length: SIZE }, function () { return Array(SIZE).fill(false); });
        flagged = Array.from({ length: SIZE }, function () { return Array(SIZE).fill(false); });
        firstClick = true;
        running = true;
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
        leftEl.textContent = String(MINES);
        overlay.hidden = true;
        render();
    }

    function placeMines(skipR, skipC) {
        var n = 0;
        while (n < MINES) {
            var r = Math.floor(Math.random() * SIZE);
            var c = Math.floor(Math.random() * SIZE);
            if (grid[r][c] === -1 || (r === skipR && c === skipC)) continue;
            grid[r][c] = -1;
            n++;
        }
        for (var r = 0; r < SIZE; r++) {
            for (var c = 0; c < SIZE; c++) {
                if (grid[r][c] === -1) continue;
                var cnt = 0;
                for (var dr = -1; dr <= 1; dr++) {
                    for (var dc = -1; dc <= 1; dc++) {
                        var nr = r + dr, nc = c + dc;
                        if (nr >= 0 && nr < SIZE && nc >= 0 && nc < SIZE && grid[nr][nc] === -1) cnt++;
                    }
                }
                grid[r][c] = cnt;
            }
        }
    }

    function countFlags() {
        var f = 0;
        for (var r = 0; r < SIZE; r++) {
            for (var c = 0; c < SIZE; c++) if (flagged[r][c]) f++;
        }
        return f;
    }

    function reveal(r, c) {
        if (!running || revealed[r][c] || flagged[r][c]) return;
        if (firstClick) { placeMines(r, c); firstClick = false; }
        revealed[r][c] = true;
        if (grid[r][c] === -1) return end(false);
        if (grid[r][c] === 0) {
            for (var dr = -1; dr <= 1; dr++) {
                for (var dc = -1; dc <= 1; dc++) {
                    var nr = r + dr, nc = c + dc;
                    if (nr >= 0 && nr < SIZE && nc >= 0 && nc < SIZE && !revealed[nr][nc]) reveal(nr, nc);
                }
            }
        }
        checkWin();
        render();
    }

    function checkWin() {
        var open = 0;
        for (var r = 0; r < SIZE; r++) {
            for (var c = 0; c < SIZE; c++) if (revealed[r][c]) open++;
        }
        if (open === SIZE * SIZE - MINES) end(true);
    }

    function end(win, manual) {
        running = false;
        for (var r = 0; r < SIZE; r++) {
            for (var c = 0; c < SIZE; c++) {
                if (grid[r][c] === -1) revealed[r][c] = true;
            }
        }
        render();
        overlayTitle.textContent = manual ? '游戏已结束' : (win ? '胜利！' : '踩雷了！');
        overlayMsg.textContent = win ? '你成功排除了所有地雷' : '再试一次吧';
        overlay.hidden = false;
        if (window.BP_GAME) window.BP_GAME.setRunning(false);
    }

    function render() {
        board.innerHTML = '';
        for (var r = 0; r < SIZE; r++) {
            for (var c = 0; c < SIZE; c++) {
                var btn = document.createElement('button');
                btn.type = 'button';
                btn.className = 'bp-game-cell-btn';
                if (revealed[r][c]) {
                    btn.classList.add('is-open');
                    if (grid[r][c] === -1) { btn.classList.add('is-mine'); btn.textContent = '💣'; }
                    else if (grid[r][c] > 0) btn.textContent = String(grid[r][c]);
                } else if (flagged[r][c]) {
                    btn.classList.add('is-flag');
                    btn.textContent = '🚩';
                }
                (function (rr, cc) {
                    btn.addEventListener('click', function () { reveal(rr, cc); });
                    btn.addEventListener('contextmenu', function (e) {
                        e.preventDefault();
                        if (!running || revealed[rr][cc]) return;
                        flagged[rr][cc] = !flagged[rr][cc];
                        leftEl.textContent = String(MINES - countFlags());
                        render();
                    });
                })(r, c);
                board.appendChild(btn);
            }
        }
    }

    document.getElementById('btn-start').addEventListener('click', init);
    document.getElementById('btn-restart').addEventListener('click', init);
    if (window.BP_GAME) {
        window.BP_GAME.register({
            isRunning: function () { return running; },
            stop: function (m) { if (running) end(false, !!m); }
        });
    }
    grid = Array.from({ length: SIZE }, function () { return Array(SIZE).fill(0); });
    revealed = Array.from({ length: SIZE }, function () { return Array(SIZE).fill(false); });
    flagged = Array.from({ length: SIZE }, function () { return Array(SIZE).fill(false); });
    running = false;
    render();
})();

(function () {
    var SIZE = 15;
    var board = document.getElementById('game-gomoku');
    var overlay = document.getElementById('game-overlay');
    var overlayTitle = document.getElementById('overlay-title');
    var overlayMsg = document.getElementById('overlay-msg');
    var cells = [];
    var running = false;
    var turn = 1;

    function init() {
        cells = Array.from({ length: SIZE }, function () { return Array(SIZE).fill(0); });
        running = true;
        turn = 1;
        overlay.hidden = true;
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
        render();
    }

    function count(r, c, dr, dc, p) {
        var n = 0;
        while (r >= 0 && r < SIZE && c >= 0 && c < SIZE && cells[r][c] === p) {
            n++; r += dr; c += dc;
        }
        return n;
    }

    function checkWin(r, c, p) {
        var dirs = [[0, 1], [1, 0], [1, 1], [1, -1]];
        for (var i = 0; i < dirs.length; i++) {
            var dr = dirs[i][0], dc = dirs[i][1];
            var total = count(r, c, dr, dc, p) + count(r - dr, c - dc, -dr, -dc, p) - 1;
            if (total >= 5) return true;
        }
        return false;
    }

    function scoreMove(r, c, p) {
        var s = 0, dirs = [[0, 1], [1, 0], [1, 1], [1, -1]];
        for (var i = 0; i < dirs.length; i++) {
            var dr = dirs[i][0], dc = dirs[i][1];
            var n = count(r, c, dr, dc, p) + count(r - dr, c - dc, -dr, -dc, p) - 1;
            s += n * n;
        }
        return s + (7 - Math.abs(r - 7) - Math.abs(c - 7)) * 0.1;
    }

    function aiMove() {
        var best = null, bestS = -1;
        for (var r = 0; r < SIZE; r++) {
            for (var c = 0; c < SIZE; c++) {
                if (cells[r][c]) continue;
                var s = scoreMove(r, c, 2) * 1.1 + scoreMove(r, c, 1);
                if (s > bestS) { bestS = s; best = [r, c]; }
            }
        }
        if (best) place(best[0], best[1], 2);
    }

    function place(r, c, p) {
        cells[r][c] = p;
        render();
        if (checkWin(r, c, p)) return end(p === 1 ? '你赢了！' : '电脑赢了');
        turn = p === 1 ? 2 : 1;
        if (turn === 2 && running) setTimeout(aiMove, 200);
    }

    function end(msg, manual) {
        running = false;
        overlayTitle.textContent = manual ? '游戏已结束' : '对局结束';
        overlayMsg.textContent = msg;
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
                if (cells[r][c] === 1) btn.classList.add('is-black');
                if (cells[r][c] === 2) btn.classList.add('is-white');
                (function (rr, cc) {
                    btn.addEventListener('click', function () {
                        if (!running || turn !== 1 || cells[rr][cc]) return;
                        place(rr, cc, 1);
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
            stop: function (m) { if (running) end('对局中断', !!m); }
        });
    }
    render();
})();

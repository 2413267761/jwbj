(function () {
    var SIZE = 4;
    var gridEl = document.getElementById('grid-2048');
    var scoreEl = document.getElementById('game-score');
    var overlay = document.getElementById('game-overlay');
    var overlayTitle = document.getElementById('overlay-title');
    var overlayMsg = document.getElementById('overlay-msg');
    var best = parseInt(localStorage.getItem('bp2048best') || '0', 10);
    var grid, score, sessionActive;

    function setSession(active) {
        sessionActive = active;
        if (window.BP_GAME) window.BP_GAME.setRunning(active);
    }

    function endSession(manual) {
        if (!sessionActive) return;
        setSession(false);
        overlayTitle.textContent = manual ? '游戏已结束' : overlayTitle.textContent;
        overlayMsg.textContent = '当前得分 ' + score + '，最高分 ' + best;
        overlay.hidden = false;
    }

    function emptyGrid() {
        return Array.from({ length: SIZE }, function () {
            return Array(SIZE).fill(0);
        });
    }

    function render() {
        gridEl.innerHTML = '';
        for (var r = 0; r < SIZE; r++) {
            for (var c = 0; c < SIZE; c++) {
                var cell = document.createElement('div');
                cell.className = 'bp-game-2048-cell';
                var v = grid[r][c];
                if (v) {
                    cell.textContent = v;
                    cell.setAttribute('data-v', v);
                }
                gridEl.appendChild(cell);
            }
        }
        scoreEl.textContent = Math.max(score, best);
    }

    function addRandom() {
        var empty = [];
        for (var r = 0; r < SIZE; r++) {
            for (var c = 0; c < SIZE; c++) {
                if (!grid[r][c]) empty.push([r, c]);
            }
        }
        if (!empty.length) return;
        var pick = empty[Math.floor(Math.random() * empty.length)];
        grid[pick[0]][pick[1]] = Math.random() < 0.95 ? 2 : 4;
    }

    function slideLine(line) {
        var arr = line.filter(function (x) { return x; });
        var merged = [];
        var i = 0;
        while (i < arr.length) {
            if (i + 1 < arr.length && arr[i] === arr[i + 1]) {
                var v = arr[i] * 2;
                merged.push(v);
                score += v;
                i += 2;
            } else {
                merged.push(arr[i]);
                i++;
            }
        }
        while (merged.length < SIZE) merged.push(0);
        return merged;
    }

    function move(dir) {
        var moved = false;
        var old = JSON.stringify(grid);
        if (dir === 'left') {
            for (var r = 0; r < SIZE; r++) grid[r] = slideLine(grid[r]);
        } else if (dir === 'right') {
            for (var r2 = 0; r2 < SIZE; r2++) {
                grid[r2] = slideLine(grid[r2].slice().reverse()).reverse();
            }
        } else if (dir === 'up') {
            for (var c = 0; c < SIZE; c++) {
                var col = [];
                for (var r3 = 0; r3 < SIZE; r3++) col.push(grid[r3][c]);
                col = slideLine(col);
                for (var r4 = 0; r4 < SIZE; r4++) grid[r4][c] = col[r4];
            }
        } else if (dir === 'down') {
            for (var c2 = 0; c2 < SIZE; c2++) {
                var col2 = [];
                for (var r5 = 0; r5 < SIZE; r5++) col2.push(grid[r5][c2]);
                col2 = slideLine(col2.reverse()).reverse();
                for (var r6 = 0; r6 < SIZE; r6++) grid[r6][c2] = col2[r6];
            }
        }
        if (JSON.stringify(grid) !== old) {
            moved = true;
            if (!sessionActive) setSession(true);
            addRandom();
            if (score > best) {
                best = score;
                localStorage.setItem('bp2048best', String(best));
            }
            render();
            checkEnd();
        }
        return moved;
    }

    function canMove() {
        for (var r = 0; r < SIZE; r++) {
            for (var c = 0; c < SIZE; c++) {
                if (!grid[r][c]) return true;
                if (c + 1 < SIZE && grid[r][c] === grid[r][c + 1]) return true;
                if (r + 1 < SIZE && grid[r][c] === grid[r + 1][c]) return true;
            }
        }
        return false;
    }

    function has2048() {
        for (var r = 0; r < SIZE; r++) {
            for (var c = 0; c < SIZE; c++) {
                if (grid[r][c] >= 2048) return true;
            }
        }
        return false;
    }

    function checkEnd() {
        if (has2048()) {
            overlayTitle.textContent = '恭喜！';
            overlayMsg.textContent = '你合成了 2048！可以继续挑战更高分';
            overlay.hidden = false;
        } else if (!canMove()) {
            overlayTitle.textContent = '游戏结束';
            overlayMsg.textContent = '最终得分 ' + score;
            overlay.hidden = false;
        }
    }

    function newGame() {
        grid = emptyGrid();
        score = 0;
        setSession(false);
        overlay.hidden = true;
        addRandom();
        addRandom();
        render();
    }

    document.getElementById('btn-new-game').addEventListener('click', newGame);
    document.getElementById('btn-restart').addEventListener('click', newGame);

    document.addEventListener('keydown', function (e) {
        var map = { ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down' };
        if (map[e.key]) {
            e.preventDefault();
            move(map[e.key]);
        }
    });

    var touchStart = null;
    gridEl.addEventListener('touchstart', function (e) {
        if (e.touches.length) touchStart = { x: e.touches[0].clientX, y: e.touches[0].clientY };
    }, { passive: true });
    gridEl.addEventListener('touchend', function (e) {
        if (!touchStart || !e.changedTouches.length) return;
        var dx = e.changedTouches[0].clientX - touchStart.x;
        var dy = e.changedTouches[0].clientY - touchStart.y;
        if (Math.abs(dx) < 30 && Math.abs(dy) < 30) return;
        if (Math.abs(dx) > Math.abs(dy)) move(dx > 0 ? 'right' : 'left');
        else move(dy > 0 ? 'down' : 'up');
        touchStart = null;
    });

    scoreEl.textContent = best;
    newGame();

    if (window.BP_GAME) {
        window.BP_GAME.register({
            isRunning: function () { return sessionActive; },
            stop: function (manual) { endSession(!!manual); }
        });
    }
})();

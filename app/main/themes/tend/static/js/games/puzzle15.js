(function () {
    var board = document.getElementById('game-puzzle15');
    var scoreEl = document.getElementById('game-score');
    var overlay = document.getElementById('game-overlay');
    var overlayScore = document.getElementById('overlay-score');
    var tiles = [], empty = 15, moves = 0, running = false;

    function isSolved() {
        for (var i = 0; i < 15; i++) if (tiles[i] !== i + 1) return false;
        return tiles[15] === 0;
    }

    function shuffle() {
        tiles = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,0];
        do {
            for (var i = 0; i < 80; i++) {
                var a = Math.floor(Math.random() * 16);
                var b = Math.floor(Math.random() * 16);
                var t = tiles[a]; tiles[a] = tiles[b]; tiles[b] = t;
            }
        } while (!solvable() || isSolved());
        empty = tiles.indexOf(0);
        moves = 0;
        scoreEl.textContent = '0';
        overlay.hidden = true;
    }

    function solvable() {
        var inv = 0, arr = tiles.filter(function (x) { return x; });
        for (var i = 0; i < arr.length; i++) {
            for (var j = i + 1; j < arr.length; j++) if (arr[i] > arr[j]) inv++;
        }
        return inv % 2 === 0;
    }

    function tryMove(idx) {
        var er = Math.floor(empty / 4), ec = empty % 4;
        var r = Math.floor(idx / 4), c = idx % 4;
        if (Math.abs(er - r) + Math.abs(ec - c) !== 1) return;
        tiles[empty] = tiles[idx];
        tiles[idx] = 0;
        empty = idx;
        moves++;
        scoreEl.textContent = String(moves);
        render();
        if (isSolved()) {
            running = false;
            overlayScore.textContent = String(moves);
            overlay.hidden = false;
            if (window.BP_GAME) window.BP_GAME.setRunning(false);
        }
    }

    function render() {
        board.innerHTML = '';
        tiles.forEach(function (v, i) {
            var btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'bp-game-cell-btn' + (v === 0 ? ' is-empty' : '');
            btn.textContent = v === 0 ? '' : String(v);
            if (v !== 0) {
                (function (idx) {
                    btn.addEventListener('click', function () { if (running) tryMove(idx); });
                })(i);
            }
            board.appendChild(btn);
        });
    }

    function start() {
        running = true;
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
        shuffle();
        render();
    }

    function stop(manual) {
        if (!running) return;
        running = false;
        if (window.BP_GAME) window.BP_GAME.setRunning(false);
    }

    document.getElementById('btn-start').addEventListener('click', start);
    document.getElementById('btn-restart').addEventListener('click', start);
    if (window.BP_GAME) {
        window.BP_GAME.register({
            isRunning: function () { return running; },
            stop: function (m) { stop(!!m); }
        });
    }
    tiles = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,0];
    running = false;
    render();
})();

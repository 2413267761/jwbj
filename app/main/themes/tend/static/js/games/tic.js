(function () {
    var board = document.getElementById('game-tic');
    var overlay = document.getElementById('game-overlay');
    var overlayTitle = document.getElementById('overlay-title');
    var overlayMsg = document.getElementById('overlay-msg');
    var cells = Array(9).fill(0);
    var running = false;

    function lines() {
        return [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
    }

    function winner(b) {
        for (var i = 0; i < lines().length; i++) {
            var l = lines()[i];
            if (b[l[0]] && b[l[0]] === b[l[1]] && b[l[1]] === b[l[2]]) return b[l[0]];
        }
        return b.every(function (x) { return x; }) ? 'draw' : null;
    }

    function ai() {
        var w = winner(cells);
        if (w) return;
        var empty = [];
        cells.forEach(function (v, i) { if (!v) empty.push(i); });
        for (var i = 0; i < empty.length; i++) {
            var t = cells.slice();
            t[empty[i]] = 2;
            if (winner(t) === 2) return place(empty[i], 2);
        }
        for (var j = 0; j < empty.length; j++) {
            var t2 = cells.slice();
            t2[empty[j]] = 1;
            if (winner(t2) === 1) return place(empty[j], 2);
        }
        if (cells[4] === 0) return place(4, 2);
        place(empty[Math.floor(Math.random() * empty.length)], 2);
    }

    function place(i, p) {
        cells[i] = p;
        render();
        var w = winner(cells);
        if (w === 1) return end('你赢了！');
        if (w === 2) return end('电脑赢了');
        if (w === 'draw') return end('平局');
        if (p === 1 && running) setTimeout(ai, 300);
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
        var marks = ['', '✕', '○'];
        cells.forEach(function (v, i) {
            var btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'bp-game-cell-btn';
            btn.textContent = marks[v];
            btn.addEventListener('click', function () {
                if (!running || v) return;
                place(i, 1);
            });
            board.appendChild(btn);
        });
    }

    function start() {
        cells = Array(9).fill(0);
        running = true;
        overlay.hidden = true;
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
        render();
    }

    document.getElementById('btn-start').addEventListener('click', start);
    document.getElementById('btn-restart').addEventListener('click', start);
    if (window.BP_GAME) {
        window.BP_GAME.register({
            isRunning: function () { return running; },
            stop: function (m) { if (running) end('对局中断', !!m); }
        });
    }
    render();
})();

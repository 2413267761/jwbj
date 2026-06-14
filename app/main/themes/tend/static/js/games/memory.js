(function () {
    var ICONS = ['🍎', '🍋', '🍇', '🍉', '🍒', '🥝'];
    var board = document.getElementById('game-memory');
    var scoreEl = document.getElementById('game-score');
    var overlay = document.getElementById('game-overlay');
    var overlayMoves = document.getElementById('overlay-moves');
    var moves = 0;
    var first = null;
    var lock = false;
    var matched = 0;
    var playing = false;

    function shuffle(arr) {
        for (var i = arr.length - 1; i > 0; i--) {
            var j = Math.floor(Math.random() * (i + 1));
            var t = arr[i];
            arr[i] = arr[j];
            arr[j] = t;
        }
        return arr;
    }

    function finish(manual) {
        playing = false;
        if (manual) {
            overlay.querySelector('h3').textContent = '游戏已结束';
            overlayMoves.textContent = String(moves);
            overlay.hidden = false;
        }
        if (window.BP_GAME) window.BP_GAME.setRunning(false);
    }

    function build() {
        board.innerHTML = '';
        moves = 0;
        matched = 0;
        first = null;
        lock = false;
        playing = true;
        overlay.hidden = true;
        overlay.querySelector('h3').textContent = '恭喜过关！';
        scoreEl.textContent = '0';
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
        var pairs = shuffle(ICONS.slice(0, 6).concat(ICONS.slice(0, 6)));
        pairs.forEach(function (icon, idx) {
            var btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'bp-game-memory-card';
            btn.dataset.icon = icon;
            btn.textContent = '?';
            btn.addEventListener('click', onFlip);
            board.appendChild(btn);
        });
    }

    function onFlip(e) {
        if (!playing) return;
        var card = e.currentTarget;
        if (lock || card.classList.contains('is-flipped') || card.classList.contains('is-matched')) return;
        card.classList.add('is-flipped');
        card.textContent = card.dataset.icon;
        if (!first) {
            first = card;
            return;
        }
        moves++;
        scoreEl.textContent = String(moves);
        lock = true;
        if (first.dataset.icon === card.dataset.icon) {
            first.classList.add('is-matched');
            card.classList.add('is-matched');
            matched += 2;
            first = null;
            lock = false;
            if (matched === 12) {
                playing = false;
                overlayMoves.textContent = String(moves);
                overlay.hidden = false;
                if (window.BP_GAME) window.BP_GAME.setRunning(false);
            }
        } else {
            setTimeout(function () {
                first.classList.remove('is-flipped');
                card.classList.remove('is-flipped');
                first.textContent = '?';
                card.textContent = '?';
                first = null;
                lock = false;
            }, 900);
        }
    }

    document.getElementById('btn-restart').addEventListener('click', build);
    document.getElementById('btn-restart-top').addEventListener('click', build);

    if (window.BP_GAME) {
        window.BP_GAME.register({
            isRunning: function () { return playing; },
            stop: function (manual) { if (playing) finish(!!manual); }
        });
    }

    build();
})();

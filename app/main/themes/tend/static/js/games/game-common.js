(function () {
    var handler = null;
    var btnEnd = null;

    function bindEndBtn() {
        btnEnd = document.getElementById('btn-end-game');
        if (!btnEnd || btnEnd._bpBound) return;
        btnEnd._bpBound = true;
        btnEnd.addEventListener('click', function () {
            if (handler && handler.stop) handler.stop(true);
            dismissOverlay();
        });
    }

    function setRunning(running) {
        bindEndBtn();
        if (btnEnd) btnEnd.hidden = !running;
        var startBtn = document.getElementById('btn-start') || document.getElementById('btn-new-game');
        if (startBtn) startBtn.disabled = !!running;
    }

    function dismissOverlay() {
        var overlay = document.getElementById('game-overlay');
        if (overlay) overlay.hidden = true;
        setRunning(false);
        if (handler && handler.dismiss) handler.dismiss();
    }

    function bindOverlayEndButtons() {
        document.querySelectorAll('.bp-game-overlay-box').forEach(function (box) {
            if (box.querySelector('#btn-end-overlay')) return;
            var restart = box.querySelector('#btn-restart');
            var actions = document.createElement('div');
            actions.className = 'bp-game-overlay-actions';
            if (restart && !restart.closest('.bp-game-overlay-actions')) {
                actions.appendChild(restart);
            }
            var btnOverlayEnd = document.createElement('button');
            btnOverlayEnd.type = 'button';
            btnOverlayEnd.id = 'btn-end-overlay';
            btnOverlayEnd.className = 'bp-btn bp-btn-default';
            btnOverlayEnd.innerHTML = '<i class="fa fa-stop-circle"></i> 结束游戏';
            btnOverlayEnd.addEventListener('click', dismissOverlay);
            actions.appendChild(btnOverlayEnd);
            box.appendChild(actions);
        });
    }

    window.BP_GAME = {
        register: function (h) {
            handler = h;
            bindEndBtn();
            setRunning(h.isRunning ? h.isRunning() : false);
        },
        setRunning: setRunning,
        stop: function () {
            if (handler && handler.stop) handler.stop(true);
            dismissOverlay();
        },
        dismissOverlay: dismissOverlay
    };

    function init() {
        bindEndBtn();
        bindOverlayEndButtons();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();

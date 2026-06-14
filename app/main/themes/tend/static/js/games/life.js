(function () {
    var ageEl = document.getElementById('game-age');
    var happyEl = document.getElementById('game-happy');
    var statsEl = document.getElementById('life-stats');
    var logEl = document.getElementById('life-log');
    var overlay = document.getElementById('game-overlay');
    var overlayTitle = document.getElementById('overlay-title');
    var overlayMsg = document.getElementById('overlay-msg');
    var btnNext = document.getElementById('btn-next-year');
    var running = false;
    var state;

    var EVENTS = [
        { min: 0, max: 6, text: '你在幼儿园交到了好朋友。', happy: 5, health: 2 },
        { min: 0, max: 12, text: '考试得了满分，家人为你骄傲。', happy: 8, wealth: 0, fame: 2 },
        { min: 6, max: 18, text: '运动会上跑步得了第三名。', health: 5, happy: 4 },
        { min: 12, max: 22, text: '你努力学习，成绩稳步提升。', fame: 3, happy: 3 },
        { min: 18, max: 35, text: '你找到了一份稳定的工作。', wealth: 15, happy: 5 },
        { min: 22, max: 45, text: '一次意外感冒，休息几天后康复。', health: -5, happy: -2 },
        { min: 25, max: 55, text: '投资理财小赚一笔。', wealth: 20, happy: 6 },
        { min: 30, max: 60, text: '你参加社区志愿活动，收获好评。', fame: 8, happy: 5 },
        { min: 35, max: 70, text: '你开始注重锻炼，身体更健康。', health: 8, happy: 3 },
        { min: 40, max: 80, text: '工作压力增大，你感到有些疲惫。', health: -6, happy: -5 },
        { min: 0, max: 99, text: '平淡的一年，生活波澜不惊。', happy: 1 },
        { min: 50, max: 99, text: '孙辈来探望，家里充满欢声笑语。', happy: 10, health: 3 },
        { min: 18, max: 40, text: '恋爱顺利，心情甜蜜。', happy: 12, wealth: -5 },
        { min: 20, max: 50, text: '创业失败，损失了一些积蓄。', wealth: -18, happy: -8, health: -3 },
        { min: 0, max: 99, text: '你读了一本好书，眼界更开阔。', happy: 4, fame: 1 }
    ];

    function rand(min, max) {
        return Math.floor(Math.random() * (max - min + 1)) + min;
    }

    function clamp(v, lo, hi) {
        return Math.max(lo, Math.min(hi, v));
    }

    function renderStats() {
        statsEl.innerHTML =
            '<div class="bp-game-life-stat"><span>颜值</span><strong>' + state.looks + '</strong></div>' +
            '<div class="bp-game-life-stat"><span>智力</span><strong>' + state.iq + '</strong></div>' +
            '<div class="bp-game-life-stat"><span>体质</span><strong>' + state.body + '</strong></div>' +
            '<div class="bp-game-life-stat"><span>家境</span><strong>' + state.family + '</strong></div>' +
            '<div class="bp-game-life-stat"><span>健康</span><strong>' + state.health + '</strong></div>' +
            '<div class="bp-game-life-stat"><span>财富</span><strong>' + state.wealth + '</strong></div>' +
            '<div class="bp-game-life-stat"><span>声望</span><strong>' + state.fame + '</strong></div>';
        ageEl.textContent = String(state.age);
        happyEl.textContent = String(state.happy);
    }

    function addLog(text) {
        var p = document.createElement('p');
        p.textContent = state.age + ' 岁：' + text;
        logEl.insertBefore(p, logEl.firstChild);
    }

    function pickEvent() {
        var pool = EVENTS.filter(function (e) {
            return state.age >= e.min && state.age <= e.max;
        });
        return pool[Math.floor(Math.random() * pool.length)];
    }

    function applyEvent(ev) {
        if (ev.health) state.health = clamp(state.health + ev.health, 0, 100);
        if (ev.happy) state.happy = clamp(state.happy + ev.happy, 0, 100);
        if (ev.wealth) state.wealth = clamp(state.wealth + ev.wealth, 0, 999);
        if (ev.fame) state.fame = clamp(state.fame + ev.fame, 0, 100);
        addLog(ev.text);
    }

    function yearBonus() {
        state.health += Math.floor(state.body / 30) - 1;
        state.wealth += Math.floor(state.family / 25);
        state.happy += Math.floor(state.looks / 40) - 1;
        state.health = clamp(state.health, 0, 100);
        state.happy = clamp(state.happy, 0, 100);
    }

    function endLife(reason, manual) {
        running = false;
        btnNext.disabled = true;
        overlayTitle.textContent = manual ? '人生已结束' : '人生落幕';
        var suffix = '享年 ' + state.age + ' 岁，财富 ' + state.wealth + '，快乐 ' + state.happy;
        overlayMsg.textContent = manual ? ('你主动结束了这段人生。' + suffix) : (reason + suffix);
        overlay.hidden = false;
        if (window.BP_GAME) window.BP_GAME.setRunning(false);
    }

    function nextYear() {
        if (!running) return;
        state.age++;
        yearBonus();
        applyEvent(pickEvent());
        renderStats();
        if (state.health <= 0) {
            endLife('健康耗尽，', false);
        } else if (state.age >= 100) {
            endLife('颐养天年，', false);
        }
    }

    function newLife() {
        state = {
            age: 0,
            looks: rand(30, 95),
            iq: rand(30, 95),
            body: rand(30, 95),
            family: rand(20, 90),
            health: 70 + rand(0, 20),
            happy: 50 + rand(-10, 15),
            wealth: Math.floor(rand(10, 50) + rand(0, 40) * 0.3),
            fame: rand(5, 30)
        };
        logEl.innerHTML = '';
        running = true;
        overlay.hidden = true;
        btnNext.disabled = false;
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
        renderStats();
        addLog('你出生了！天赋：颜值' + state.looks + ' 智力' + state.iq + ' 体质' + state.body + ' 家境' + state.family);
    }

    btnNext.addEventListener('click', nextYear);
    document.getElementById('btn-new-life').addEventListener('click', newLife);
    document.getElementById('btn-restart').addEventListener('click', newLife);

    if (window.BP_GAME) {
        window.BP_GAME.register({
            isRunning: function () { return running; },
            stop: function (manual) {
                if (running) endLife('', !!manual);
            }
        });
    }

    newLife();
})();

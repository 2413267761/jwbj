(function () {
    var canvas = document.getElementById('game-canvas');
    var ctx = canvas.getContext('2d');
    var sunEl = document.getElementById('game-score');
    var waveEl = document.getElementById('game-wave');
    var overlay = document.getElementById('game-overlay');
    var overlayTitle = document.getElementById('overlay-title');
    var overlayMsg = document.getElementById('overlay-msg');
    var W = canvas.width;
    var H = canvas.height;
    var ROWS = 5;
    var COLS = 7;
    var cellW = 68;
    var cellH = 60;
    var offsetX = 24;
    var offsetY = 50;
    var running = false;
    var animId = null;
    var sun = 150;
    var wave = 1;
    var maxWave = 5;
    var waveTimer = 0;
    var spawnTimer = 0;
    var selected = 'pea';
    var plants = [];
    var zombies = [];
    var bullets = [];
    var floatSuns = [];
    var zSpawned = 0;
    var zToSpawn = 0;

    var PLANTS = {
        pea: { cost: 100, hp: 80, emoji: '🌱', shootCd: 0 },
        sun: { cost: 50, hp: 60, emoji: '🌻', sunCd: 0 },
        nut: { cost: 50, hp: 300, emoji: '🥜' }
    };

    function reset() {
        sun = 150;
        wave = 1;
        plants = [];
        zombies = [];
        bullets = [];
        floatSuns = [];
        zSpawned = 0;
        zToSpawn = 3;
        waveTimer = 0;
        spawnTimer = 0;
        sunEl.textContent = String(sun);
        waveEl.textContent = wave + '/' + maxWave;
        overlay.hidden = true;
    }

    function plantAt(row, col) {
        var cfg = PLANTS[selected];
        if (!cfg || sun < cfg.cost) return;
        if (plants.some(function (p) { return p.row === row && p.col === col; })) return;
        sun -= cfg.cost;
        sunEl.textContent = String(sun);
        plants.push({
            row: row, col: col, type: selected,
            hp: cfg.hp, maxHp: cfg.hp,
            shootCd: 0, sunCd: 0
        });
    }

    function spawnZombie() {
        var row = Math.floor(Math.random() * ROWS);
        zombies.push({ row: row, x: W - 20, hp: 40, speed: 0.35, eating: null });
    }

    function spawnFloatSun(x, y) {
        floatSuns.push({ x: x, y: y, life: 300 });
    }

    function finish(win, manual) {
        running = false;
        cancelAnimationFrame(animId);
        overlayTitle.textContent = manual ? '游戏已结束' : (win ? '胜利！' : '僵尸入侵！');
        overlayMsg.textContent = win
            ? '你成功守住了草坪，抵御了 ' + maxWave + ' 波僵尸！'
            : '草坪被攻破，共坚持到第 ' + wave + ' 波';
        overlay.hidden = false;
        if (window.BP_GAME) window.BP_GAME.setRunning(false);
    }

    function draw() {
        ctx.fillStyle = '#7cb342';
        ctx.fillRect(0, 0, W, H);
        ctx.fillStyle = '#558b2f';
        ctx.fillRect(0, 0, 16, H);
        for (var r = 0; r < ROWS; r++) {
            for (var c = 0; c < COLS; c++) {
                ctx.fillStyle = (r + c) % 2 === 0 ? '#8bc34a' : '#7cb342';
                ctx.fillRect(offsetX + c * cellW, offsetY + r * cellH, cellW - 2, cellH - 2);
            }
        }
        plants.forEach(function (p) {
            var px = offsetX + p.col * cellW + cellW / 2;
            var py = offsetY + p.row * cellH + cellH / 2;
            ctx.font = '28px serif';
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.fillText(PLANTS[p.type].emoji, px, py);
            if (p.hp < p.maxHp) {
                ctx.fillStyle = 'rgba(0,0,0,.3)';
                ctx.fillRect(px - 24, py + 22, 48, 5);
                ctx.fillStyle = '#22c55e';
                ctx.fillRect(px - 24, py + 22, 48 * (p.hp / p.maxHp), 5);
            }
        });
        zombies.forEach(function (z) {
            var y = offsetY + z.row * cellH + cellH / 2;
            ctx.font = '30px serif';
            ctx.textAlign = 'center';
            ctx.fillText('🧟', z.x, y);
        });
        bullets.forEach(function (b) {
            ctx.fillStyle = '#84cc16';
            ctx.beginPath();
            ctx.arc(b.x, offsetY + b.row * cellH + cellH / 2, 6, 0, Math.PI * 2);
            ctx.fill();
        });
        floatSuns.forEach(function (s) {
            ctx.font = '24px serif';
            ctx.textAlign = 'center';
            ctx.fillText('☀️', s.x, s.y);
        });
    }

    function update() {
        waveTimer++;
        if (waveTimer > 900 && wave < maxWave) {
            wave++;
            waveEl.textContent = wave + '/' + maxWave;
            zSpawned = 0;
            zToSpawn = 2 + wave;
            waveTimer = 0;
        }
        if (zSpawned < zToSpawn) {
            spawnTimer++;
            if (spawnTimer > 180) {
                spawnZombie();
                zSpawned++;
                spawnTimer = 0;
            }
        } else if (zombies.length === 0 && wave >= maxWave) {
            return finish(true, false);
        }

        plants.forEach(function (p) {
            if (p.type === 'sun') {
                p.sunCd--;
                if (p.sunCd <= 0) {
                    spawnFloatSun(offsetX + p.col * cellW + 20, offsetY + p.row * cellH + 10);
                    p.sunCd = 420;
                }
            }
            if (p.type === 'pea') {
                var hasZ = zombies.some(function (z) { return z.row === p.row && z.x > offsetX + p.col * cellW; });
                if (hasZ) {
                    p.shootCd--;
                    if (p.shootCd <= 0) {
                        bullets.push({ row: p.row, x: offsetX + p.col * cellW + cellW - 10 });
                        p.shootCd = 55;
                    }
                }
            }
        });

        bullets.forEach(function (b) {
            b.x += 4;
        });
        bullets = bullets.filter(function (b) {
            var hit = null;
            zombies.forEach(function (z) {
                if (z.row === b.row && Math.abs(z.x - b.x) < 18) hit = z;
            });
            if (hit) {
                hit.hp -= 12;
                return false;
            }
            return b.x < W;
        });
        zombies = zombies.filter(function (z) {
            if (z.hp <= 0) return false;
            var blocked = plants.find(function (p) {
                return p.row === z.row && Math.abs(offsetX + p.col * cellW + cellW / 2 - z.x) < 28;
            });
            if (blocked) {
                blocked.hp -= 0.4;
                if (blocked.hp <= 0) plants = plants.filter(function (p) { return p !== blocked; });
            } else {
                z.x -= z.speed;
            }
            if (z.x < offsetX - 10) {
                finish(false, false);
                return false;
            }
            return true;
        });

        floatSuns.forEach(function (s) { s.life--; });
        floatSuns = floatSuns.filter(function (s) { return s.life > 0; });

        if (Math.random() < 0.003) spawnFloatSun(80 + Math.random() * (W - 120), 60 + Math.random() * 40);

        draw();
        if (running) animId = requestAnimationFrame(update);
    }

    function start() {
        if (running) return;
        reset();
        running = true;
        if (window.BP_GAME) window.BP_GAME.setRunning(true);
        update();
    }

    canvas.addEventListener('click', function (e) {
        var rect = canvas.getBoundingClientRect();
        var x = (e.clientX - rect.left) * (W / rect.width);
        var y = (e.clientY - rect.top) * (H / rect.height);
        var picked = floatSuns.find(function (s) { return Math.hypot(s.x - x, s.y - y) < 24; });
        if (picked) {
            sun += 25;
            sunEl.textContent = String(sun);
            floatSuns = floatSuns.filter(function (s) { return s !== picked; });
            return;
        }
        if (!running) return;
        var col = Math.floor((x - offsetX) / cellW);
        var row = Math.floor((y - offsetY) / cellH);
        if (row >= 0 && row < ROWS && col >= 0 && col < COLS) plantAt(row, col);
    });

    document.querySelectorAll('.bp-game-pvz-plant').forEach(function (btn) {
        btn.addEventListener('click', function () {
            document.querySelectorAll('.bp-game-pvz-plant').forEach(function (b) { b.classList.remove('is-selected'); });
            btn.classList.add('is-selected');
            selected = btn.dataset.plant;
        });
    });

    document.getElementById('btn-start').addEventListener('click', start);
    document.getElementById('btn-restart').addEventListener('click', start);

    if (window.BP_GAME) {
        window.BP_GAME.register({
            isRunning: function () { return running; },
            stop: function (manual) { if (running) finish(false, !!manual); }
        });
    }

    draw();
})();

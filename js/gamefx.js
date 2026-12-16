/* ==========================================================================
   game3d — 게임 화면 3D 파스텔 연출 (2026-12-16 원장님 지시 #86175 · #86180)
   · 정답·콤보·판 클리어·결과 화면에서 파스텔 파티클(별·반짝이)·점수 팝업·축하 리본을 띄운다.
   · 화면 코드와 분리돼 있다 — 각 게임은 GameFX.ok() / .no() / .result() 만 부르면 된다.
   · DOM·캔버스가 없거나 줄어든 움직임(prefers-reduced-motion)이면 조용히 아무 일도 하지 않는다.
     (quickjs 테스트처럼 화면이 없는 곳에서도 안전해야 한다)
   ========================================================================== */
(function (global) {
  'use strict';

  var doc = global && global.document;
  if (!doc || !doc.createElement) return;

  var COLORS = ['#A78BFA', '#74C0FC', '#63D98A', '#FFB056', '#FFD43B', '#FF8FB1', '#5FD9D3', '#C4B5FD'];
  var MAX_PARTS = 240;

  var layer = null, canvas = null, ctx = null, dpr = 1;
  var parts = [], raf = 0, lastT = 0;
  var last = { x: 0, y: 0, has: false };
  var seq = 0;

  function now() {
    try { return (global.performance && global.performance.now) ? global.performance.now() : Date.now(); }
    catch (e) { return Date.now(); }
  }
  function motionOff() {
    try { return !!(global.matchMedia && global.matchMedia('(prefers-reduced-motion: reduce)').matches); }
    catch (e) { return false; }
  }
  function vw() { return global.innerWidth || 390; }
  function vh() { return global.innerHeight || 800; }

  /* ---------- 캔버스 준비 ---------- */
  function size() {
    if (!canvas) return;
    dpr = Math.min(2, global.devicePixelRatio || 1);
    canvas.width = Math.round(vw() * dpr);
    canvas.height = Math.round(vh() * dpr);
    canvas.style.width = vw() + 'px';
    canvas.style.height = vh() + 'px';
    if (ctx && ctx.setTransform) ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  function ensure() {
    if (layer) { if (!layer.parentNode) doc.body.appendChild(layer); return true; }
    if (!doc.body) return false;
    layer = doc.createElement('div');
    layer.className = 'g3d-fx';
    layer.setAttribute('aria-hidden', 'true');
    canvas = doc.createElement('canvas');
    layer.appendChild(canvas);
    doc.body.appendChild(layer);
    try { ctx = canvas.getContext('2d'); } catch (e) { ctx = null; }
    size();
    if (global.addEventListener) global.addEventListener('resize', size, { passive: true });
    /* 손끝 위치 — 정답 파티클은 누른 자리에서 터진다 */
    doc.addEventListener('pointerdown', function (e) {
      if (!e || (e.isPrimary === false)) return;
      last.x = e.clientX; last.y = e.clientY; last.has = true;
    }, true);
    doc.addEventListener('touchstart', function (e) {
      var t = e && e.touches && e.touches[0];
      if (!t) return;
      last.x = t.clientX; last.y = t.clientY; last.has = true;
    }, { capture: true, passive: true });
    return true;
  }

  /* ---------- 위치 ---------- */
  function point(el) {
    if (el && el.getBoundingClientRect) {
      var r = el.getBoundingClientRect();
      if (r && r.width > 2 && r.height > 2) return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
    }
    if (last.has) return { x: last.x, y: last.y };
    return { x: vw() / 2, y: vh() * 0.45 };
  }

  /* ---------- 파티클 ---------- */
  function push(p) {
    if (parts.length >= MAX_PARTS) parts.shift();
    parts.push(p);
  }
  function burst(x, y, opt) {
    opt = opt || {};
    var n = opt.n || 16, i, a, sp;
    for (i = 0; i < n; i++) {
      a = (Math.PI * 2 * i) / n + Math.random() * 0.6;
      sp = (opt.speed || 3.1) * (0.55 + Math.random() * 0.9);
      push({
        x: x, y: y,
        vx: Math.cos(a) * sp,
        vy: Math.sin(a) * sp - (opt.lift || 0.9),
        g: opt.gravity == null ? 0.11 : opt.gravity,
        life: 0, ttl: (opt.ttl || 46) * (0.75 + Math.random() * 0.5),
        r: (opt.size || 4.6) * (0.6 + Math.random() * 0.8),
        rot: Math.random() * Math.PI,
        vr: (Math.random() - 0.5) * 0.28,
        c: (opt.colors || COLORS)[i % (opt.colors || COLORS).length],
        kind: opt.kind || 'star',
        drag: opt.drag == null ? 0.965 : opt.drag
      });
    }
    run();
  }
  function ring(x, y, color, ttl) {
    push({ x: x, y: y, vx: 0, vy: 0, g: 0, life: 0, ttl: ttl || 26,
      r: 8, r0: 8, rot: 0, vr: 0, c: color || '#B197FC', kind: 'ring', drag: 1 });
    run();
  }
  function confetti(n) {
    var i;
    for (i = 0; i < n; i++) {
      push({
        x: Math.random() * vw(),
        y: -20 - Math.random() * vh() * 0.35,
        vx: (Math.random() - 0.5) * 1.5,
        vy: 2.2 + Math.random() * 3.2,
        g: 0.035,
        life: 0, ttl: 130 + Math.random() * 70,
        r: 4 + Math.random() * 4,
        rot: Math.random() * Math.PI,
        vr: (Math.random() - 0.5) * 0.4,
        c: COLORS[i % COLORS.length],
        kind: i % 3 === 0 ? 'dot' : (i % 3 === 1 ? 'square' : 'star'),
        drag: 0.999
      });
    }
    run();
  }

  function star(c, r) {
    var i, a;
    c.beginPath();
    for (i = 0; i < 10; i++) {
      a = (Math.PI / 5) * i - Math.PI / 2;
      var rr = i % 2 ? r * 0.45 : r;
      if (i === 0) c.moveTo(Math.cos(a) * rr, Math.sin(a) * rr);
      else c.lineTo(Math.cos(a) * rr, Math.sin(a) * rr);
    }
    c.closePath();
    c.fill();
  }
  function draw() {
    if (!ctx) return;
    ctx.clearRect(0, 0, vw(), vh());
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i];
      var k = 1 - p.life / p.ttl;
      if (k <= 0) continue;
      ctx.save();
      ctx.globalAlpha = Math.max(0, Math.min(1, k * 1.35));
      ctx.translate(p.x, p.y);
      ctx.rotate(p.rot);
      if (p.kind === 'ring') {
        var rr = (p.r0 || 8) + p.life * 5.2;
        ctx.globalAlpha = Math.max(0, k * 0.75);
        ctx.strokeStyle = p.c;
        ctx.lineWidth = Math.max(1, 3.4 * k);
        ctx.beginPath(); ctx.arc(0, 0, rr, 0, Math.PI * 2); ctx.stroke();
        ctx.restore();
        continue;
      }
      ctx.fillStyle = p.c;
      if (parts.length < 90) { ctx.shadowColor = p.c; ctx.shadowBlur = 7; }
      if (p.kind === 'square') {
        ctx.fillRect(-p.r / 2, -p.r / 2, p.r, p.r * 1.6);
      } else if (p.kind === 'dot') {
        ctx.beginPath(); ctx.arc(0, 0, p.r * 0.6, 0, Math.PI * 2); ctx.fill();
      } else {
        star(ctx, p.r);
      }
      ctx.restore();
    }
  }
  function step(t) {
    raf = 0;
    var dt = lastT ? Math.min(2.4, (t - lastT) / 16.67) : 1;
    lastT = t;
    var alive = [];
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i];
      p.life += dt;
      if (p.life >= p.ttl || p.y > vh() + 40) continue;
      if (p.kind === 'ring') { alive.push(p); continue; }
      p.vx *= Math.pow(p.drag, dt);
      p.vy = p.vy * Math.pow(p.drag, dt) + p.g * dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.rot += p.vr * dt;
      alive.push(p);
    }
    parts = alive;
    draw();
    if (parts.length) raf = global.requestAnimationFrame ? global.requestAnimationFrame(step) : 0;
    else lastT = 0;
  }
  function run() {
    if (!ctx || raf) return;
    if (!global.requestAnimationFrame) { draw(); return; }
    raf = global.requestAnimationFrame(step);
  }

  /* ---------- 점수 팝업·콤보·축하 리본 ---------- */
  function fly(text, cls, x, y) {
    if (!layer || !text) return;
    var el = doc.createElement('div');
    el.className = 'g3d-pop ' + (cls || '');
    el.textContent = text;
    el.style.left = Math.round(x) + 'px';
    el.style.top = Math.round(y) + 'px';
    layer.appendChild(el);
    var kill = function () { if (el && el.parentNode) el.parentNode.removeChild(el); };
    if (global.setTimeout) global.setTimeout(kill, 1100);
  }
  function ribbon(title, sub) {
    if (!layer || !title) return;
    var el = doc.createElement('div');
    el.className = 'g3d-clear';
    el.innerHTML = '<span class="g3d-clear-t">' + title + '</span>' +
      (sub ? '<span class="g3d-clear-s">' + sub + '</span>' : '');
    layer.appendChild(el);
    var kill = function () { if (el && el.parentNode) el.parentNode.removeChild(el); };
    if (global.setTimeout) global.setTimeout(kill, 1700);
  }
  function comboTip(n) {
    if (!layer || !n) return;
    var el = doc.createElement('div');
    el.className = 'g3d-combo';
    el.innerHTML = '🔥 <b>' + n + '</b> COMBO';
    layer.appendChild(el);
    var kill = function () { if (el && el.parentNode) el.parentNode.removeChild(el); };
    if (global.setTimeout) global.setTimeout(kill, 900);
  }

  /* 점수 칩이 통통 튀는 표시 — 앱마다 다른 점수 요소 이름을 모두 받아 준다 */
  function bumpScore() {
    try {
      var els = doc.querySelectorAll('#gameScore, #gcScore, #gmScore, .game-score, #bScore');
      for (var i = 0; i < els.length; i++) {
        var el = els[i];
        el.classList.remove('bump');
        /* 리플로우를 한 번 일으켜야 같은 애니메이션이 다시 돈다 */
        void el.offsetWidth;
        el.classList.add('bump');
        (function (node) {
          if (global.setTimeout) global.setTimeout(function () { node.classList.remove('bump'); }, 380);
        })(el);
      }
    } catch (e) {}
  }

  /* ---------- 공개 API ---------- */
  var API = {
    mount: function () { try { ensure(); } catch (e) {} },

    /* 정답 — 손끝에서 별이 터지고 +점수가 떠오른다 */
    ok: function (gain, combo, el) {
      if (motionOff()) return;
      try {
        if (!ensure()) return;
        var p = point(el);
        burst(p.x, p.y, { n: 20, colors: ['#63D98A', '#FFD43B', '#74C0FC', '#B197FC', '#FFFFFF'], speed: 4.2, size: 5.8, lift: 1.4, ttl: 52 });
        burst(p.x, p.y, { n: 7, colors: ['#FFFFFF'], speed: 1.6, size: 3.4, kind: 'dot' });
        ring(p.x, p.y, '#63D98A');
        if (gain) fly('+' + gain, 'ok', p.x, p.y - 16);
        if (combo >= 2) comboTip(combo);
        bumpScore();
      } catch (e) {}
    },

    /* 오답 — 작게 부스러지는 분홍 연기 */
    no: function (el) {
      if (motionOff()) return;
      try {
        if (!ensure()) return;
        var p = point(el);
        burst(p.x, p.y, { n: 11, colors: ['#FF8FB1', '#FFC2D6', '#E8B4F8'], speed: 2.4, size: 4.4, gravity: 0.16, ttl: 36 });
        bumpScore();
      } catch (e) {}
    },

    /* 한 판 클리어 — 큰 별 폭발 + 보너스 리본 */
    boardClear: function (bonus, el) {
      if (motionOff()) return;
      try {
        if (!ensure()) return;
        var p = point(el);
        burst(p.x, p.y, { n: 30, colors: ['#FFD43B', '#FFB056', '#FF8FB1', '#B197FC', '#63D98A'], speed: 5.2, size: 7, ttl: 64 });
        ring(p.x, p.y, '#FFD43B', 30);
        ribbon('CLEAR!', bonus ? '+' + bonus : '');
      } catch (e) {}
    },

    combo: function (n) { if (motionOff()) return; try { if (ensure()) comboTip(n); } catch (e) {} },

    /* 결과 화면 — 축하 리본 + 색종이 (개인 최고면 한 번 더) */
    result: function (score, isBest) {
      if (motionOff()) return;
      try {
        if (!ensure()) return;
        confetti(isBest ? 90 : 54);
        ribbon(isBest ? 'NEW BEST!' : 'GAME CLEAR', score != null ? Math.round(score) + '점' : '');
      } catch (e) {}
    },

    celebrate: function (title, sub) {
      if (motionOff()) return;
      try { if (ensure()) { confetti(70); ribbon(title || 'CLEAR!', sub || ''); } } catch (e) {}
    },

    /* 점수·안내 팝업 하나 */
    pop: function (text, kind, el) {
      if (motionOff()) return;
      try { if (ensure()) { var p = point(el); fly(text, kind || '', p.x, p.y - 12); } } catch (e) {}
    },

    burstAt: function (el, kind, n) {
      if (motionOff()) return;
      try {
        if (!ensure()) return;
        var p = point(el);
        burst(p.x, p.y, { n: n || 14, colors: kind === 'bad' ? ['#FFA8C5', '#FFD3E4'] : undefined });
      } catch (e) {}
    },

    /* 테스트·검증용 */
    count: function () { return parts.length; }
  };

  global.GameFX = API;
})(typeof window !== 'undefined' ? window : this);

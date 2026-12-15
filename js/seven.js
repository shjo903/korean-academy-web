/* ==========================================================================
   국어끝판왕 · 세븐 파스텔 공통 스크립트 (2026-12-15 원장님 최종 확정)
   기준: `work/demo-seven-english/index.html` · 영어끝판왕 `js/seven.js` (같은 표준)
   - 채점 표시: 정답 = 크라우드픽 손글씨 색연필 동그라미(290×192·선 3.6),
                오답 = 같은 색연필 별표(220×220·선 3.4)
   - 채점하면 화면 맨 위로 부드럽게 올라가 표시·결과를 바로 보게 한다
   - 숫자 키패드: 평소 감춰 두고 숫자 칸을 눌렀을 때만 올라온다
   ========================================================================== */
(function () {
  'use strict';

  /* 수학 앱 tools/make_stamp.py · tools/make_star.py 원본 궤적 */
  var CIRCLE_D = 'M 122 186 C 148 164, 192 136, 215 112 C 242 82, 248 45, 196 28 C 145 12, 62 22, 38 56 C 18 84, 35 112, 82 118 C 122 122, 168 120, 202 118';
  var STAR_D = 'M 152 54 L 114 184 Q 90 120, 66 56 Q 128 84, 184 120 Q 112 128, 42 134 Q 106 86, 168 20';

  var TONES = ['lavender', 'sky', 'green', 'orange', 'yellow', 'pink', 'blueberry', 'sage', 'rose'];
  var markSeq = 0;

  function toneAt(i) {
    var n = TONES.length;
    return TONES[(((i | 0) % n) + n) % n];
  }
  function setTone(el, i) {
    if (!el || !el.setAttribute) return;
    el.setAttribute('data-tone', typeof i === 'string' ? i : toneAt(i));
  }

  function svgEl(name) { return document.createElementNS('http://www.w3.org/2000/svg', name); }

  /* 정답 — 색연필 질감의 가로로 긴 타원 동그라미 (크라우드픽 사진과 같은 모양) */
  function circleMark() {
    var id = 'crayonTex' + (++markSeq);
    var wrap = document.createElement('span');
    wrap.className = 'pencil-mark';
    wrap.setAttribute('aria-hidden', 'true');
    wrap.innerHTML =
      '<svg viewBox="0 0 300 200" focusable="false">' +
      '<defs><filter id="' + id + '" x="-5%" y="-5%" width="110%" height="110%">' +
      '<feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="3" result="noise"/>' +
      '<feDisplacementMap in="SourceGraphic" in2="noise" scale="1.8" xChannelSelector="R" yChannelSelector="G"/>' +
      '</filter></defs>' +
      '<path class="pen" filter="url(#' + id + ')" d="' + CIRCLE_D + '" fill="none" stroke="#eb1c24"' +
      ' stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round" opacity="0.94"/>' +
      '</svg>';
    return wrap;
  }

  /* 오답 — 크라우드픽 손글씨 빨간펜 별표 (동그라미와 같은 색연필 질감) */
  function starMark() {
    var id = 'crayonTex' + (++markSeq);
    var wrap = document.createElement('span');
    wrap.className = 'star-mark';
    wrap.setAttribute('aria-hidden', 'true');
    wrap.innerHTML =
      '<svg viewBox="0 0 220 220" focusable="false">' +
      '<defs><filter id="' + id + '" x="-5%" y="-5%" width="110%" height="110%">' +
      '<feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="3" result="noise"/>' +
      '<feDisplacementMap in="SourceGraphic" in2="noise" scale="1.8" xChannelSelector="R" yChannelSelector="G"/>' +
      '</filter></defs>' +
      '<path class="pen" filter="url(#' + id + ')" d="' + STAR_D + '" fill="none" stroke="#eb1c24"' +
      ' stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round" opacity="0.94"/>' +
      '</svg>';
    return wrap;
  }

  /* host 카드 위에 채점 표시를 그린다. ok === false → 별표, 그 밖에는 동그라미.
     mode='none' 이면 화면 이동 없이 그리기만 한다(pencilAt 이 자리를 잡고 스크롤). */
  function pencil(host, ok, mode) {
    if (!host || !host.classList) return null;
    host.classList.add('pm-host');
    Array.prototype.forEach.call(host.querySelectorAll(':scope > .pencil-mark, :scope > .star-mark'),
      function (n) { if (n.parentNode) n.parentNode.removeChild(n); });

    var el = (ok === false) ? starMark() : circleMark();
    host.appendChild(el);
    /* 선 길이를 실제로 재어 dasharray 를 맞춘다 — 어떤 크기로 그려도 한 번에 쓱 그려진다 */
    var pen = el.querySelector ? el.querySelector('.pen') : null;
    if (pen && pen.getTotalLength) {
      try {
        var len = Math.ceil(pen.getTotalLength());
        pen.setAttribute('stroke-dasharray', String(len));
        pen.setAttribute('stroke-dashoffset', String(len));
      } catch (e) {}
    }
    void el.getBoundingClientRect();
    el.classList.add('show');
    if (mode !== 'none') reveal(host, mode);
    return el;
  }

  /* 정답·오답 선지 위에 그린다 — 선생님이 그 선지에 색연필로 동그라미/별표를 친 모양.
     카드(host) 안에서 그 선지(target) 자리에 앉히고, 카드 밖으로 나가지 않게 당긴다. */
  function placeMark(el, host, target, isStar) {
    var h = host.getBoundingClientRect(), t = target.getBoundingClientRect();
    var maxW = Math.max(160, h.width - 16);
    var w, hh;
    if (isStar) { w = Math.min(Math.max(t.width * 0.62, 150), Math.min(210, maxW)); hh = w; }
    else { w = Math.min(Math.max(t.width * 0.74, 200), Math.min(320, maxW)); hh = w / 1.52; }
    var left = t.left - h.left + t.width / 2 - w / 2;
    var top = t.top - h.top + t.height / 2 - hh / 2;
    left = Math.max(-8, Math.min(left, h.width - w + 8));
    top = Math.max(-10, Math.min(top, h.height - hh + 10));
    el.style.width = Math.round(w) + 'px';
    el.style.height = Math.round(hh) + 'px';
    el.style.left = Math.round(left) + 'px';
    el.style.top = Math.round(top) + 'px';
    el.style.right = 'auto';
  }
  function pencilAt(host, ok, target, mode) {
    var el = pencil(host, ok, 'none');
    if (!el) return null;
    if (target && target.getBoundingClientRect) {
      try { placeMark(el, host, target, ok === false); } catch (e) {}
    }
    reveal(host, mode);
    return el;
  }

  /* 채점하면 화면 맨 위로 올라가 결과를 바로 보게 한다.
     본문 중간에 붙는 카드(말풍선·쪼개기)는 그 카드가 보이게만 맞춘다(mode='host'). */
  function reveal(host, mode) {
    if (mode === 'host') {
      try { host.scrollIntoView({ behavior: 'smooth', block: 'center' }); } catch (e) { try { host.scrollIntoView(); } catch (e2) {} }
      return;
    }
    try { window.scrollTo({ top: 0, behavior: 'smooth' }); } catch (e) { window.scrollTo(0, 0); }
    if (!host) return;
    setTimeout(function () {
      try {
        var r = host.getBoundingClientRect();
        if (r.top < -8) host.scrollIntoView({ behavior: 'smooth', block: 'start' });
      } catch (e) {}
    }, 340);
  }

  /* 선지 묶음을 '채점됨'으로 — 이때부터 번호 뱃지가 보인다(모양은 seven.css) */
  function graded(listEl) {
    if (listEl && listEl.classList) listEl.classList.add('graded');
  }

  /* ---------- 숫자 키패드 (평소 숨김 · 칸을 누르면 올라옴) ---------- */
  var pad = null, padTarget = null, padMax = 4, padTitle = '숫자 입력';

  function buildPad() {
    if (pad) return pad;
    pad = document.createElement('div');
    pad.className = 'numpad';
    pad.id = 'sevenNumpad';
    pad.setAttribute('role', 'group');
    pad.setAttribute('aria-label', '숫자 키패드');
    var keys = '';
    for (var i = 1; i <= 9; i++) keys += '<button class="np-k" type="button" data-np="' + i + '">' + i + '</button>';
    keys += '<button class="np-k fn" type="button" data-np="clear">지우기</button>';
    keys += '<button class="np-k" type="button" data-np="0">0</button>';
    keys += '<button class="np-k fn" type="button" data-np="del">⌫</button>';
    pad.innerHTML =
      '<div class="np-h"><b id="npTitle">숫자 입력</b>' +
      '<button class="np-x" type="button" id="npClose">닫기</button></div>' +
      '<div class="np-grid">' + keys + '</div>';
    document.body.appendChild(pad);
    pad.addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('[data-np]') : null;
      if (b) { press(b.getAttribute('data-np')); return; }
      if (e.target.id === 'npClose') closePad();
    });
    document.addEventListener('pointerdown', function (e) {
      if (!pad || !pad.classList.contains('on')) return;
      if (pad.contains(e.target)) return;
      if (padTarget && padTarget === e.target) return;
      closePad();
    }, true);
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closePad();
    });
    return pad;
  }

  function press(k) {
    if (!padTarget) return;
    var el = padTarget;
    var v = String(el.value || '');
    if (k === 'clear') v = '';
    else if (k === 'del') v = v.slice(0, -1);
    else v = (v + k).slice(0, padMax);
    el.value = v;
    try { el.dispatchEvent(new Event('input', { bubbles: true })); } catch (e) {}
    try { el.dispatchEvent(new Event('change', { bubbles: true })); } catch (e) {}
  }

  function openPad(el) {
    buildPad();
    padTarget = el;
    var want = Number(el.getAttribute('data-np-max')) || Number(el.getAttribute('maxlength')) || 8;
    padMax = Math.max(1, Math.min(12, want));
    padTitle = el.getAttribute('data-np-title') || '숫자 입력';
    var t = pad.querySelector('#npTitle');
    if (t) t.textContent = padTitle;
    pad.classList.add('on');
    document.body.classList.add('np-open');
  }

  function closePad() {
    if (!pad) return;
    pad.classList.remove('on');
    padTarget = null;
    document.body.classList.remove('np-open');
  }

  /* 누르면(pointerdown) 키패드가 올라온다. focus 로 열지 않는 이유 —
     화면을 열자마자·자동 입력에서 키패드가 화면을 가리지 않게. */
  function attachNumPad(input, opts) {
    if (!input || input.__sevPad) return;
    input.__sevPad = 1;
    opts = opts || {};
    if (opts.title) input.setAttribute('data-np-title', opts.title);
    input.addEventListener('pointerdown', function () {
      if (input.disabled) return;
      if (padTarget === input) return;
      if (opts.preventKeyboard !== false) input.setAttribute('inputmode', 'none');
      openPad(input);
    });
    input.addEventListener('focus', function () {
      if (opts.openOnFocus) openPad(input);
    });
  }

  window.Seven = {
    TONES: TONES,
    toneAt: toneAt,
    setTone: setTone,
    pencil: pencil,
    pencilAt: pencilAt,
    graded: graded,
    reveal: reveal,
    attachNumPad: attachNumPad,
    openPad: openPad,
    closePad: closePad
  };
})();

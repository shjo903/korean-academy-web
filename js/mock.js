/* ==========================================================================
   국어끝판왕 · 모의고사 (고1 16회차 · 2023~2026 학평)
   --------------------------------------------------------------------------
   · 홈 메뉴 ‘교과서 → 문제집 → 모의고사’ 차례의 ‘모의고사’ 한 줄에서 들어온다.
   · 회차 목록 → 회차(문항 번호판) → 풀이(지문 · 발문 · 5지선다 · 채점 · 해설 ·
     EBSi 해설강의 · 쌍둥이 1·2) 흐름.
   · 데이터: data/mock_kor_g1.js (window.KOR_MOCKS) — tools/build_mock_kor.py 생성.
   · 기록은 이 기기에만(localStorage 'kor.mock.v1'), 회차별 문항 결과만 담는다.
   ========================================================================== */
(function () {
  'use strict';

  var CIRC = ['①', '②', '③', '④', '⑤'];
  var KEY = 'kor.mock.v1';

  var mocks = [];           /* window.KOR_MOCKS */
  var view = 'list';        /* list | exam | solve */
  var exam = null;          /* 지금 연 회차 */
  var no = 1;               /* 지금 문항 번호 */
  var twinMode = 0;         /* 0 = 원문제, 1·2 = 쌍둥이 */
  var twinPick = -1;        /* 쌍둥이에서 고른 선지 */
  var rec = {};             /* { examId: { no: {pick, ok, t1:{pick,ok}, t2:{pick,ok}} } } */
  var lectOpen = '';        /* 열려 있는 해설강의 키 ('v' | 'a') */

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function loadAll() { try { rec = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { rec = {}; } }
  function saveAll() { try { localStorage.setItem(KEY, JSON.stringify(rec)); } catch (e) {} }
  function recOf(e) { return rec[e.id] || (rec[e.id] = {}); }
  function paraHtml(text) {
    return String(text || '').split('\n').filter(function (x) { return x.trim(); }).map(function (x) {
      return '<p>' + esc(x) + '</p>';
    }).join('');
  }
  function examById(id) { for (var i = 0; i < mocks.length; i++) if (mocks[i].id === id) return mocks[i]; return null; }

  /* ------------------------------ 회차 목록 ------------------------------ */
  function renderList() {
    view = 'list'; exam = null;
    setHead('국어 모의고사', '고1 · 2023~2026 학평 ' + mocks.length + '회차 · ' + totalQs() + '문항');
    $('mkPrev').hidden = true; $('mkNext').hidden = true; $('mkScore').hidden = true;
    var years = [];
    mocks.forEach(function (e) { if (years.indexOf(e.year) < 0) years.push(e.year); });
    years.sort(function (a, b) { return b - a; });
    var html = '<div class="mk-intro card"><b>📝 고1 국어 모의고사</b>' +
      '<span>EBSi 해설강의 · 쌍둥이 문제 2개씩 · 오답률 TOP15 포함. 회차를 골라 풀면 맞은 개수와 다시 볼 문항을 기억합니다.</span></div>';
    years.forEach(function (y) {
      html += '<div class="mk-year"><span>' + y + '학년도</span><i></i><em>' + mocks.filter(function (e) { return e.year === y; }).length + '회차</em></div>';
      mocks.filter(function (e) { return e.year === y; }).forEach(function (e) {
        var r = recOf(e) || {};
        var done = 0, ok = 0;
        for (var k in r) { if (r[k] && r[k].ok !== undefined) { done++; if (r[k].ok) ok++; } }
        var areas = Object.keys(e.areas || {}).map(function (a) { return a + ' ' + e.areas[a]; }).join(' · ');
        html += '<button class="mrow mk-row" type="button" data-exam="' + esc(e.id) + '">' +
          '<span class="ic">' + esc(e.month) + '</span>' +
          '<span class="mt"><b>' + esc(e.examName) + '</b>' +
          '<span class="md">' + e.count + '문항 · ' + esc(areas) + (done ? ' · 풀이 ' + done + '/' + e.count + ' (정답 ' + ok + ')' : '') + '</span></span>' +
          (done ? '<span class="mk-badge">' + Math.round(ok / e.count * 100) + '%</span>' : '<span class="mk-go">→</span>') +
          '</button>';
      });
    });
    $('mkBody').innerHTML = html;
    Array.prototype.forEach.call($('mkBody').querySelectorAll('[data-exam]'), function (b) {
      b.addEventListener('click', function () { openExam(b.getAttribute('data-exam')); });
    });
    $('mkBar').hidden = true;
    scrollTop();
  }
  function totalQs() { var n = 0; mocks.forEach(function (e) { n += e.count; }); return n; }
  function setHead(title, sub) { $('mkTitle').textContent = title; $('mkSub').textContent = sub; }
  function scrollTop() { try { window.scrollTo(0, 0); } catch (e) {} var b = $('mkBody'); if (b && b.scrollTop) b.scrollTop = 0; }

  /* ------------------------------ 회차 화면 ------------------------------ */
  function openExam(id) {
    exam = examById(id);
    if (!exam) return;
    renderExam();
  }
  function renderExam() {
    view = 'exam'; twinMode = 0;
    setHead(exam.title, exam.count + '문항 · ' + (exam.sourceLabel || '학평') + ' · ' + (exam.areas ? Object.keys(exam.areas).map(function (a) { return a + ' ' + exam.areas[a]; }).join(' · ') : ''));
    $('mkPrev').hidden = true; $('mkNext').hidden = true;
    var r = recOf(exam);
    var done = 0, ok = 0;
    for (var k in r) { if (r[k] && r[k].ok !== undefined) { done++; if (r[k].ok) ok++; } }
    $('mkScore').hidden = false;
    $('mkScore').textContent = done ? '✅ ' + ok + ' / ' + done : '아직 안 풀었어요';

    var cells = '';
    exam.questions.forEach(function (q) {
      var x = r[q.no];
      var cls = (x && x.ok === true) ? 'ok' : (x && x.ok === false ? 'no' : '');
      cells += '<button class="mk-cell ' + cls + '" type="button" data-no="' + q.no + '">' + q.no + '</button>';
    });
    var html = '<div class="card pad mk-examcard">' +
      '<div class="mk-examhead"><b>' + esc(exam.title) + '</b>' +
      '<span>' + exam.count + '문항 · ' + esc(exam.sourceLabel || '') + ' · EBSi 해설강의 ' + exam.count + '/' + exam.count + '</span></div>' +
      '<div class="mk-areachips">' + Object.keys(exam.areas || {}).map(function (a) { return '<span class="mk-chip">' + esc(a) + ' ' + exam.areas[a] + '</span>'; }).join('') + '</div>' +
      '<div class="mk-exambtns"><button class="btn primary lg" id="mkStart" type="button">' + (done ? '이어서 풀기 (' + firstUnsolved() + '번)' : '응시하기 · 1번부터') + '</button>' +
      (done ? '<button class="btn ghost" id="mkRestart" type="button">처음부터 다시</button>' : '') + '</div>' +
      '</div>' +
      '<div class="mk-webbox"><div class="mk-webh"><b>문항 번호</b><span>초록 = 맞음 · 분홍 = 틀림 · 누르면 그 문항으로</span></div><div class="mk-grid">' + cells + '</div></div>';
    $('mkBody').innerHTML = html;
    $('mkBar').hidden = true;
    $('mkStart').addEventListener('click', function () { goSolve(r[firstUnsolved()] ? firstUnsolved() : 1); });
    var rs = $('mkRestart');
    if (rs) rs.addEventListener('click', function () {
      if (!window.confirm(exam.examName + ' 기록을 지우고 처음부터 풀까요?')) return;
      rec[exam.id] = {}; saveAll(); renderExam();
    });
    Array.prototype.forEach.call($('mkBody').querySelectorAll('[data-no]'), function (b) {
      b.addEventListener('click', function () { goSolve(Number(b.getAttribute('data-no'))); });
    });
    scrollTop();
  }
  function firstUnsolved() {
    var r = recOf(exam);
    for (var i = 0; i < exam.questions.length; i++) {
      var x = r[exam.questions[i].no];
      if (!x || x.ok === undefined) return exam.questions[i].no;
    }
    return 1;
  }

  /* ------------------------------ 풀이 화면 ------------------------------ */
  function goSolve(n) {
    no = Math.max(1, Math.min(exam.count, Number(n) || 1));
    twinMode = 0; twinPick = -1; lectOpen = '';
    renderSolve();
  }
  function curQ() {
    for (var i = 0; i < exam.questions.length; i++) if (exam.questions[i].no === no) return exam.questions[i];
    return exam.questions[0];
  }
  function passagesOf(q) {
    var out = [];
    (q.pids || []).forEach(function (pid) {
      exam.passages.forEach(function (p) { if (p.id === pid) out.push(p); });
    });
    return out;
  }
  function renderSolve() {
    view = 'solve';
    var q = curQ();
    var r = recOf(exam);
    var x = r[q.no];
    setHead(exam.title, '국어 · ' + q.area + ' · ' + no + ' / ' + exam.count);
    $('mkPrev').hidden = false; $('mkNext').hidden = false;
    $('mkPrev').disabled = (no <= 1);
    $('mkNext').disabled = (no >= exam.count);
    var okN = 0, doneN = 0;
    for (var k in r) { if (r[k] && r[k].ok !== undefined) { doneN++; if (r[k].ok) okN++; } }
    $('mkScore').hidden = false;
    $('mkScore').textContent = doneN ? '✅ ' + okN + ' / ' + doneN : '';

    var html = '';
    if (twinMode) {
      html += renderTwin(q, x);
    } else {
      /* 지문 — 이 문항이 쓰는 지문 전부 */
      passagesOf(q).forEach(function (p) {
        html += '<section class="card pad mk-passage" data-tone="lavender">' +
          '<div class="mk-ptag">지문 ' + esc(p.id) + ' · ' + esc(p.area || '') + '</div>' +
          (p.header ? '<div class="mk-phead">' + esc(p.header) + '</div>' : '') +
          '<div class="mk-ptext">' + paraHtml(p.text) + '</div></section>';
      });
      html += renderQuestion(q, x, false);
      if (x && x.ok !== undefined) html += renderExplain(q, x);
    }
    $('mkBody').innerHTML = html;
    bindSolve(q);

    /* 하단 버튼줄 */
    $('mkBar').hidden = false;
    var bar = '<button class="btn ghost" id="mkBarList" type="button">문항 목록</button>' +
      '<button class="btn ghost" id="mkBarPrev" type="button"' + (no <= 1 ? ' disabled' : '') + '>← 이전</button>' +
      '<button class="btn primary" id="mkBarNext" type="button"' + (no >= exam.count ? ' disabled' : '') + '>' + (no >= exam.count ? '마지막 문항' : '다음 문제 →') + '</button>';
    $('mkBarInner').innerHTML = bar;
    $('mkBarList').addEventListener('click', renderExam);
    $('mkBarPrev').addEventListener('click', function () { if (no > 1) goSolve(no - 1); });
    $('mkBarNext').addEventListener('click', function () { if (no < exam.count) goSolve(no + 1); });
    scrollTop();
  }

  function renderQuestion(q, x, isTwin) {
    var graded = x && x.ok !== undefined;
    var pick = graded ? x.pick : -1;
    var h = '<section class="card pad mk-q" id="mkQcard">' +
      '<div class="mk-qtop"><span class="mk-chip">' + esc(q.area) + '</span><span class="mk-chip">' + q.points + '점</span>' +
      (q.wr != null ? '<span class="mk-chip wr">오답률 ' + q.wr + '%</span>' : '') +
      '<span class="mk-no">' + (isTwin ? '쌍둥이' : q.no + '번') + '</span></div>' +
      '<div class="qtext mk-qt">' + paraHtml(q.q) + '</div>' +
      (q.qimg ? '<figure class="qfig"><img src="' + esc(q.qimg) + '" alt="보기 자료" loading="lazy"></figure>' : '') +
      '<div class="mk-choices' + (graded ? ' graded' : '') + '" role="group" aria-label="선지">';
    (q.choices || []).forEach(function (c, i) {
      var cls = 'mk-choice';
      if (graded) {
        if (i === q.answer - 1) cls += ' ok';
        if (i === pick) cls += (i === q.answer - 1 ? ' ok picked' : ' no picked');
        if (i !== pick && i !== q.answer - 1) cls += ' dim';
      }
      h += '<button class="' + cls + '" type="button" data-pick="' + i + '"' + (graded ? ' disabled' : '') + '>' +
        '<span class="mk-ctext">' + paraHtml(c) + '</span>' +
        '<span class="mk-num">' + (graded ? CIRC[i] : '') + '</span></button>';
    });
    h += '</div>';
    if (graded) {
      h += '<div class="mk-fb ' + (x.ok ? 'ok' : 'no') + '">' +
        (x.ok ? '✅ 정답이에요! ' : '❌ 아쉬워요. 정답은 ' + CIRC[q.answer - 1] + '번이에요. ') +
        (x.ok ? '' : '해설을 읽고 쌍둥이 문제로 한 번 더 확인해 봐요.') + '</div>';
    }
    h += '</section>';
    return h;
  }

  function renderExplain(q, x) {
    var L = q.lec || {};
    var h = '<section class="card pad mk-expl" id="mkExpl">' +
      '<div class="mk-expl-h"><b>📘 해설</b>' + (q.intent ? '<span>출제의도 · ' + esc(q.intent) + '</span>' : '') + '</div>' +
      '<div class="mk-sol"><b>정답 ' + CIRC[q.answer - 1] + '</b>' + paraHtml(q.sol) + '</div>' +
      (q.wx ? '<div class="mk-wx"><b>오답풀이</b>' + paraHtml(q.wx) + '</div>' : '') +
      '<div class="mk-lecbtns">' +
      (L.mp4 ? '<button class="btn soft" id="mkLecV" type="button">▶ EBSi 해설강의' + (L.sec != null ? ' · ' + fmtSec(L.sec) + '부터' : '') + '</button>' : '') +
      (L.mp3 ? '<button class="btn ghost" id="mkLecA" type="button">🎧 음성만 듣기</button>' : '') +
      '</div>' +
      '<div class="mk-lec" id="mkLecBox" hidden></div>' +
      '</section>';
    /* 쌍둥이 */
    h += '<section class="card pad mk-twins" id="mkTwins">' +
      '<div class="mk-expl-h"><b>👯 쌍둥이 문제</b><span>' + (x.ok ? '정답이어도 한 번 더 확인해 보세요.' : '틀렸어요 — 같은 개념의 쌍둥이로 바로 확인해요.') + '</span></div>' +
      '<div class="mk-twinbtns">' +
      (q.t1 ? '<button class="btn ' + (x.ok ? 'ghost' : 'primary') + '" id="mkTwin1" type="button">쌍둥이 1 풀기</button>' : '') +
      (q.t2 ? '<button class="btn ghost" id="mkTwin2" type="button">쌍둥이 2 풀기</button>' : '') +
      '</div></section>';
    return h;
  }
  function fmtSec(s) {
    s = Number(s) || 0;
    var m = Math.floor(s / 60), r = s % 60;
    return m + ':' + (r < 10 ? '0' : '') + r;
  }

  function renderTwin(q, x) {
    var t = twinMode === 2 ? q.t2 : q.t1;
    var key = 't' + twinMode;
    var tr = (x && x[key]) || null;
    var graded = tr && tr.ok !== undefined;
    var h = '<div class="mk-twinbar"><button class="btn ghost sm" id="mkTwinBack" type="button">← 원문제로</button>' +
      '<b>쌍둥이 ' + twinMode + '</b><span>' + q.no + '번과 같은 개념</span></div>';
    h += renderQuestionTwin(q, t, tr, twinMode);
    if (graded) {
      h += '<section class="card pad mk-expl"><div class="mk-sol"><b>정답 ' + CIRC[t.answer - 1] + '</b>' + paraHtml(t.sol) + '</div>' +
        (t.check ? '<div class="mk-wx"><b>정답 근거 · 선지 확인</b>' + paraHtml(t.check) + '</div>' : '') +
        '<div class="mk-lecbtns">' +
        (twinMode === 1 && q.t2 ? '<button class="btn primary" id="mkTwinNext" type="button">쌍둥이 2 →</button>' : '') +
        '<button class="btn ghost" id="mkTwinBack2" type="button">원문제로 돌아가기</button>' +
        '<button class="btn ghost" id="mkTwinGoNext" type="button"' + (no >= exam.count ? ' disabled' : '') + '>다음 문제 →</button>' +
        '</div></section>';
    }
    return h;
  }
  function renderQuestionTwin(q, t, tr, m) {
    var graded = tr && tr.ok !== undefined;
    var pick = graded ? tr.pick : -1;
    var h = '<section class="card pad mk-q">' +
      '<div class="mk-qtop"><span class="mk-chip">쌍둥이 ' + m + '</span><span class="mk-chip">' + q.area + '</span><span class="mk-no">' + q.no + '번 변형</span></div>' +
      '<div class="qtext mk-qt">' + paraHtml(t.q) + '</div>' +
      '<div class="mk-choices' + (graded ? ' graded' : '') + '" role="group" aria-label="쌍둥이 선지">';
    (t.choices || []).forEach(function (c, i) {
      var cls = 'mk-choice';
      if (graded) {
        if (i === t.answer - 1) cls += ' ok';
        if (i === pick) cls += (i === t.answer - 1 ? ' ok picked' : ' no picked');
        if (i !== pick && i !== t.answer - 1) cls += ' dim';
      }
      h += '<button class="' + cls + '" type="button" data-tpick="' + i + '"' + (graded ? ' disabled' : '') + '>' +
        '<span class="mk-ctext">' + paraHtml(c) + '</span><span class="mk-num">' + (graded ? CIRC[i] : '') + '</span></button>';
    });
    h += '</div>';
    if (graded) h += '<div class="mk-fb ' + (tr.ok ? 'ok' : 'no') + '">' + (tr.ok ? '✅ 정답이에요!' : '❌ 정답은 ' + CIRC[t.answer - 1] + '번이에요.') + '</div>';
    return h + '</section>';
  }

  function bindSolve(q) {
    var r = recOf(exam);
    var x = r[q.no];
    /* 원문제 선지 */
    Array.prototype.forEach.call($('mkBody').querySelectorAll('[data-pick]'), function (b) {
      b.addEventListener('click', function () {
        if (x && x.ok !== undefined) return;
        var i = Number(b.getAttribute('data-pick'));
        var nx = x || { pick: i, ok: i === q.answer - 1 };
        nx.pick = i; nx.ok = (i === q.answer - 1);
        r[q.no] = nx; saveAll();
        renderSolve();
        try { if (window.Seven && window.Seven.pencil) { var host = $('mkQcard'); if (host) window.Seven.pencil(host, nx.ok, 'none'); } } catch (e) {}
      });
    });
    /* 쌍둥이 선지 */
    Array.prototype.forEach.call($('mkBody').querySelectorAll('[data-tpick]'), function (b) {
      b.addEventListener('click', function () {
        var t = twinMode === 2 ? q.t2 : q.t1;
        var key = 't' + twinMode;
        if (x && x[key] && x[key].ok !== undefined) return;
        var i = Number(b.getAttribute('data-tpick'));
        var nx = x || (r[q.no] = {});
        nx[key] = { pick: i, ok: i === t.answer - 1 };
        saveAll();
        renderSolve();
      });
    });
    /* 해설강의 */
    var v = $('mkLecV'), a = $('mkLecA'), box = $('mkLecBox');
    if (v) v.addEventListener('click', function () {
      lectOpen = (lectOpen === 'v') ? '' : 'v'; paintLec(q);
    });
    if (a) a.addEventListener('click', function () {
      lectOpen = (lectOpen === 'a') ? '' : 'a'; paintLec(q);
    });
    if (lectOpen) paintLec(q);
    /* 쌍둥이 열기 */
    var t1 = $('mkTwin1'), t2 = $('mkTwin2');
    if (t1) t1.addEventListener('click', function () { twinMode = 1; lectOpen = ''; renderSolve(); });
    if (t2) t2.addEventListener('click', function () { twinMode = 2; lectOpen = ''; renderSolve(); });
    var tb = $('mkTwinBack'), tb2 = $('mkTwinBack2');
    if (tb) tb.addEventListener('click', function () { twinMode = 0; renderSolve(); });
    if (tb2) tb2.addEventListener('click', function () { twinMode = 0; renderSolve(); });
    var tn = $('mkTwinNext');
    if (tn) tn.addEventListener('click', function () { twinMode = 2; renderSolve(); });
    var gn = $('mkTwinGoNext');
    if (gn) gn.addEventListener('click', function () { if (no < exam.count) goSolve(no + 1); });
  }
  function paintLec(q) {
    var box = $('mkLecBox'); if (!box) return;
    var L = q.lec || {};
    if (!lectOpen) { box.hidden = true; box.innerHTML = ''; return; }
    box.hidden = false;
    var sec = Number(L.sec || 0);
    if (lectOpen === 'v' && L.mp4) {
      box.innerHTML = '<div class="mk-lech">🎬 EBSi 해설강의 · ' + esc(L.label || (q.no + '번')) + (L.part ? ' (' + esc(L.part) + ')' : '') + '</div>' +
        '<video class="mk-video" controls playsinline preload="none" src="' + esc(L.mp4) + '#t=' + sec + '"></video>' +
        '<a class="mk-leclink" href="' + esc(L.mp4) + '#t=' + sec + '" target="_blank" rel="noopener">새 창에서 크게 보기 ↗</a>';
      try { var vv = box.querySelector('video'); if (vv) vv.currentTime = sec; } catch (e) {}
    } else if (L.mp3) {
      box.innerHTML = '<div class="mk-lech">🎧 EBSi 해설강의 음성 · ' + esc(L.label || (q.no + '번')) + '</div>' +
        '<audio class="mk-audio" controls preload="none" src="' + esc(L.mp3) + '#t=' + sec + '"></audio>' +
        '<a class="mk-leclink" href="' + esc(L.mp3) + '" target="_blank" rel="noopener">새 창에서 열기 ↗</a>';
      try { var aa = box.querySelector('audio'); if (aa) aa.currentTime = sec; } catch (e) {}
    }
  }

  /* ------------------------------ 열고 닫기 ------------------------------ */
  var dataLoading = false;
  function ensureData(cb) {
    if (window.KOR_MOCKS && window.KOR_MOCKS.length) { mocks = window.KOR_MOCKS; cb(); return; }
    if (dataLoading) return;
    dataLoading = true;
    var s = document.createElement('script');
    s.src = 'data/mock_kor_g1.js?v=20261218a';
    s.onload = function () { dataLoading = false; mocks = window.KOR_MOCKS || []; cb(); };
    s.onerror = function () { dataLoading = false; if (window.KorApp && window.KorApp.setView) window.KorApp.setView('home'); };
    document.head.appendChild(s);
  }

  function open() {
    loadAll();
    if (window.KorApp && window.KorApp.setView) window.KorApp.setView('mock');
    $('mkBody').innerHTML = '<div class="mk-intro card"><b>📝 고1 국어 모의고사</b><span>불러오는 중…</span></div>';
    ensureData(function () { renderList(); });
  }
  function close() {
    if (window.KorApp && window.KorApp.setView) window.KorApp.setView('home');
  }

  function init() {
    mocks = window.KOR_MOCKS || [];
    loadAll();
    var b = $('mkBack');
    if (b) b.addEventListener('click', function () {
      if (view === 'solve') { renderExam(); return; }
      if (view === 'exam') { renderList(); return; }
      close();
    });
    var p = $('mkPrev'), n = $('mkNext');
    if (p) p.addEventListener('click', function () { if (view === 'solve' && no > 1) goSolve(no - 1); });
    if (n) n.addEventListener('click', function () { if (view === 'solve' && no < exam.count) goSolve(no + 1); });
  }

  window.KorMock = {
    open: open, close: close,
    isOpen: function () { return $('mockView') && !$('mockView').hidden; },
    state: function () { return { view: view, exam: exam ? exam.id : null, no: no, twin: twinMode, rec: rec }; },
    examCount: function () { return (window.KOR_MOCKS || []).length; }
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();

/* ==========================================================================
   국어끝판왕 · 초등국어캐츠 5학년 · 6학년 (5-1·5-2 · 6-1·6-2 · 1~6단원)
   --------------------------------------------------------------------------
   · 홈(초등) 메뉴의 ‘초등국어캐츠 5학년’ · ‘초등국어캐츠 6학년’ 한 줄에서 들어온다(js/student.js).
   · 데이터(보는 학년만 지연 로딩):
       data/elem_kor_5.js (window.KOR_ELEM_5) — tools/build_elem_kor5.py 생성.
         초등국어캐츠 5학년 4권 · 원문 1,296문항 + 쌍둥이 1,296 + 무음 문자강의 2,592세트 + 그림 PNG 52장.
       data/elem_kor_6.js (window.KOR_ELEM_6) — tools/build_elem_kor.py 생성.
         초등국어캐츠 6학년 6권 · 원문 1,300문항 + 쌍둥이 1,300 + 무음 문자강의 2,600세트 + 그림 PNG 44장.
   · 흐름: 학년 카드 [초등 5학년][초등 6학년] → 학기 [5-1][5-2] / [6-1][6-2] → 단원 1~6 → 지문 묶음(세트) → 문제 풀이.
       문제: 발문 · <보기> · 그림 → 객관식(복수 정답 포함)/○×/단답/기호/서술형 채점 →
             정답·해설 → [쌍둥이 문제 →] → [✍ 샤갈쌤 문자강의].
   · 문자강의는 소리 없이 글자로만 본다("audio": null).
       · [[BLANK:값]] 은 ‘□’ 알약으로 가려져 있고 하나씩 눌러 연다(한 번에 다 열기 없음).
       · [검] 단계의 답 빈칸은 [구·주·개·풀] 빈칸을 모두 열어야만 열린다(🔒 → □ 순차 잠금).
         (5-2·6-2 일부처럼 [검]에 빈칸이 없는 강의는 마지막 빈칸을 최종 답 빈칸으로 잠근다.)
   · 기록은 이 기기에만(localStorage 'kor.elem.v1').
   ========================================================================== */
(function () {
  'use strict';

  var KEY = 'kor.elem.v1';
  /* 학년별 데이터 — 보는 학년만 불러온다 */
  var SRC = { '5': 'data/elem_kor_5.js?v=20270101a', '6': 'data/elem_kor_6.js?v=20261231e1' };
  var GVAR = { '5': 'KOR_ELEM_5', '6': 'KOR_ELEM_6' };
  var GRADES = [
    { id: '5', label: '초등 5학년', short: '5학년', icon: '🌱', qText: '1,296', sems: ['5-1', '5-2'] },
    { id: '6', label: '초등 6학년', short: '6학년', icon: '📚', qText: '1,300', sems: ['6-1', '6-2'] }
  ];
  var BOOK_NAME = { '5-1': '알갱이 국어 5-1', '5-2': '알갱이 국어 5-2', '6-1': '알갱이 국어 6-1', '6-2': '초등국어캐츠 6-2' };
  var IMG = 'assets/elem/';
  var CIRC = ['①', '②', '③', '④', '⑤'];
  var STAGES = ['구', '주', '개', '풀', '검'];
  var STAGE_NAME = { '구': '문제 파악', '주': '자료 읽기', '개': '개념 정리', '풀': '풀이', '검': '정답 확인' };
  var FMT_LABEL = { mc: '객관식', ox: '○×', short: '단답형', order: '기호·단답', essay: '서술형' };
  var SEM_LABEL = { '5-1': '5-1', '5-2': '5-2', '6-1': '6-1', '6-2': '6-2' };
  var BLANK_RE = /\[\[BLANK:([^\[\]]+)\]\]/g;

  var DATA = { '5': null, '6': null };   /* window.KOR_ELEM_5 · window.KOR_ELEM_6 */
  var rec = {};       /* '책id|세트id|문항id|m' → 1(맞음)·0(틀림) */
  var last = null;    /* 마지막으로 열었던 자리 {sem, unit, set, qi, mode} */
  var dataLoading = false;
  var S = { view: 'list', grade: '6', sem: '6-1', unit: 0, set: -1, qi: 0, mode: 'main', phase: 'ask',
            sel: [], ox: [], text: '', ok: false };

  /* 문자강의 모달 상태 */
  var L = { open: false, key: '', rev: {}, steps: [], label: '' };

  function $(id) { return document.getElementById(id); }
  function all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  /* 글 안의 <u> · <b> · <br> 만 살리고 나머지는 글자 그대로 + 줄바꿈은 <br> 로 */
  function rich(s) {
    var t = esc(s);
    t = t.replace(/&lt;(\/?)(u|b|br)\s*\/?&gt;/gi, function (m, sl, tag) {
      tag = tag.toLowerCase();
      if (tag === 'br') return '<br>';
      if (!sl || sl === '/') return '<' + sl + tag + '>';
      return m;
    });
    return t.replace(/\n/g, '<br>');
  }
  function trim(s) { return String(s == null ? '' : s).replace(/^\s+|\s+$/g, ''); }
  function scrollTop() { try { window.scrollTo(0, 0); } catch (e) {} }
  function gradeOf(sem) { return String(sem || '').charAt(0) === '5' ? '5' : '6'; }
  function gradeInfo(g) { for (var i = 0; i < GRADES.length; i++) if (GRADES[i].id === g) return GRADES[i]; return GRADES[1]; }
  function dataOf(sem) { return DATA[gradeOf(sem)] || null; }

  /* ---------- 정답 풀이(채점용) ---------- */
  function mcNums(ans) {
    var s = String(ans == null ? '' : ans), out = [], i, k;
    for (i = 0; i < s.length; i++) {
      k = CIRC.indexOf(s.charAt(i));
      if (k >= 0 && out.indexOf(k + 1) < 0) out.push(k + 1);
    }
    if (!out.length) {
      var ds = s.match(/\d+/g) || [];
      for (i = 0; i < ds.length; i++) {
        k = Number(ds[i]);
        if (k >= 1 && k <= 5 && out.indexOf(k) < 0) out.push(k);
      }
    }
    out.sort(function (a, b) { return a - b; });
    return out;
  }
  function oxBits(ans) {
    var s = String(ans == null ? '' : ans), out = [], i, c;
    for (i = 0; i < s.length; i++) {
      c = s.charAt(i);
      if (c === '○' || c === '◯' || c === 'O' || c === 'o') out.push(1);
      else if (c === '×' || c === 'X' || c === 'x') out.push(0);
    }
    return out;
  }
  function normA(s) {
    return String(s == null ? '' : s).replace(/[\s.,·・、'"“”‘’()（）\[\]{}「」『』<>《》\/]/g, '').toLowerCase();
  }
  function selfOnly(it) {
    var a = String(it.answer || '');
    return it.fmt === 'essay' || /^\(예\)/.test(a) || a.indexOf('/') >= 0 || a.indexOf('또는') >= 0;
  }
  function sameSet(a, b) {
    if (a.length !== b.length) return false;
    for (var i = 0; i < a.length; i++) if (b.indexOf(a[i]) < 0) return false;
    return true;
  }
  function ansText(it) {
    if (it.fmt === 'mc') {
      var ns = mcNums(it.answer);
      return ns.map(function (n) { return (CIRC[n - 1] || n); }).join(', ');
    }
    return String(it.answer || '');
  }

  /* ---------- 기록 ---------- */
  function loadRec() {
    rec = {}; last = null;
    try {
      var j = JSON.parse(window.localStorage.getItem(KEY) || '{}') || {};
      rec = j.rec || {};
      last = j.last || null;
    } catch (e) { rec = {}; last = null; }
  }
  function saveRec() {
    try { window.localStorage.setItem(KEY, JSON.stringify({ rec: rec, last: last })); } catch (e) {}
  }
  function qkey(bid, sid, qid, mode) { return bid + '|' + sid + '|' + qid + '|' + (mode === 'twin' ? 't' : 'm'); }
  function isDone(c, mode) { return rec[qkey(c.book.id, c.set.id, c.q.id, mode)] !== undefined; }
  function isOk(c, mode) { return rec[qkey(c.book.id, c.set.id, c.q.id, mode)] === 1; }

  /* ---------- 데이터 열기 ---------- */
  function setsOf(sem, unit) {
    var out = [], d = dataOf(sem);
    if (!d) return out;
    (d.books || []).forEach(function (b) {
      if (b.sem !== sem) return;
      (b.sets || []).forEach(function (s) { if (s.unit === unit) out.push({ book: b, set: s }); });
    });
    return out;
  }
  function unitMeta(sem, unit) {
    var d = dataOf(sem);
    var us = (d && d.units && d.units[sem]) || [];
    for (var i = 0; i < us.length; i++) if (us[i].no === unit) return us[i];
    return null;
  }
  function semMeta(sem) {
    var q = 0, sets = 0, d = dataOf(sem);
    ((d && d.units && d.units[sem]) || []).forEach(function (u) { q += u.q; sets += u.sets; });
    return { q: q, sets: sets };
  }
  function progressOf(sem, unit) {
    var list = setsOf(sem, unit), total = 0, done = 0;
    list.forEach(function (c) {
      c.set.qs.forEach(function (q) { total++; if (rec[qkey(c.book.id, c.set.id, q.id, 'main')] !== undefined) done++; });
    });
    return { total: total, done: done };
  }
  function setProgress(c) {
    var total = c.set.qs.length, done = 0;
    c.set.qs.forEach(function (q) { if (rec[qkey(c.book.id, c.set.id, q.id, 'main')] !== undefined) done++; });
    return { total: total, done: done };
  }
  function curList() { return setsOf(S.sem, S.unit); }
  function curItem() {
    var list = curList();
    var c = list[S.set];
    if (!c) return null;
    var q = c.set.qs[S.qi];
    if (!q) return null;
    var it = S.mode === 'twin' ? q.twin : q;
    if (!it) return null;
    return { book: c.book, set: c.set, q: q, item: it };
  }

  function ensureGrade(g, cb) {
    g = g === '5' ? '5' : '6';
    var have = DATA[g] || window[GVAR[g]];
    if (have) { DATA[g] = have; cb(); return; }
    if (dataLoading === g) { setTimeout(function () { ensureGrade(g, cb); }, 120); return; }
    dataLoading = g;
    if ($('elBody')) $('elBody').innerHTML = '<div class="el-loading card"><b>📚 ' + esc(gradeInfo(g).label) + '</b><span>불러오는 중…</span></div>';
    var s = document.createElement('script');
    s.src = SRC[g];
    s.onload = function () {
      dataLoading = false;
      DATA[g] = window[GVAR[g]] || null;
      if (DATA[g]) cb();
      else failLoad();
    };
    s.onerror = function () { dataLoading = false; failLoad(); };
    document.head.appendChild(s);
  }
  function failLoad() {
    if ($('elBody')) $('elBody').innerHTML = '<div class="el-loading card"><b>자료를 불러오지 못했어요</b><span>잠시 뒤 다시 열어 주세요.</span></div>';
  }

  /* ---------- 헤더·화면 전환 ---------- */
  function setHead(title, sub) {
    if ($('elTitle')) $('elTitle').textContent = title;
    if ($('elSub')) $('elSub').textContent = sub || '';
  }
  function setBar(html) {
    var bar = $('elBar'), inner = $('elBarInner');
    if (!bar || !inner) return;
    inner.innerHTML = html || '';
    bar.hidden = !html;
  }

  function render() {
    if (!dataOf(S.sem)) return;
    if (S.view === 'solve') renderSolve();
    else if (S.view === 'unit') renderUnit();
    else renderList();
  }

  /* ---------- 목록: 학기 탭 + 단원 6개 ---------- */
  function renderList() {
    S.view = 'list';
    var d = dataOf(S.sem);
    if (!d) return;
    var gi = gradeInfo(S.grade);
    setHead('초등국어캐츠 ' + gi.short, gi.sems.join(' · ') + ' · 12단원 · ' + gi.qText + '문항');
    setBar('');
    var m = semMeta(S.sem);
    var imgN = (d.units[S.sem] || []).reduce(function (n, u) { return n + (u.images || 0); }, 0);
    var html = '<div class="el-grades" role="tablist" aria-label="학년">' +
      GRADES.map(function (g) {
        var on = S.grade === g.id;
        return '<button class="el-gcard' + (on ? ' on' : '') + '" type="button" role="tab" aria-selected="' + on +
          '" data-grade="' + g.id + '">' +
          '<span class="el-gico" aria-hidden="true">' + g.icon + '</span>' +
          '<span class="el-gt"><b>' + esc(g.label) + '</b><span>' + g.sems.join(' · ') + ' · 12단원</span></span>' +
          '<span class="el-gq">' + g.qText + '문항</span></button>';
      }).join('') + '</div>' +
      '<div class="el-tabs" role="tablist" aria-label="학기">' +
      gi.sems.map(function (sem) {
        var on = S.sem === sem;
        return '<button class="el-tab' + (on ? ' on' : '') + '" type="button" role="tab" aria-selected="' + on +
          '" data-sem="' + sem + '">' + SEM_LABEL[sem] + '</button>';
      }).join('') + '</div>' +
      '<div class="el-bookline">' + (BOOK_NAME[S.sem] || S.sem) + ' · 1~6단원 · ' +
        m.q + '문항 · ' + m.sets + '세트 · 쌍둥이 ' + m.q + ' · 문자강의 ' + (m.q * 2) + '세트' +
        (imgN ? ' · 그림 ' + imgN + '장' : '') + '</div>' +
      '<div class="el-units">';
    (d.units[S.sem] || []).forEach(function (u) {
      var p = progressOf(S.sem, u.no);
      var pct = p.total ? Math.round(p.done * 100 / p.total) : 0;
      html += '<button class="el-ucard" type="button" data-unit="' + u.no + '">' +
        '<span class="el-uno">' + u.no + '</span>' +
        '<span class="el-ut"><b>' + esc(u.title) + '</b>' +
        '<span class="el-ud">' + u.q + '문항 · ' + u.sets + '세트 · 쌍둥이 ' + u.q + ' · 문자강의 ' + (u.q * 2) + '세트' +
          (u.images ? ' · 그림 ' + u.images + '장' : '') + '</span></span>' +
        '<span class="el-go' + (pct >= 100 ? ' done' : '') + '">' + (p.done ? pct + '%' : '시작') + '</span>' +
      '</button>';
    });
    html += '</div>';
    $('elBody').innerHTML = html;
    all('#elBody [data-grade]').forEach(function (b) {
      b.addEventListener('click', function () {
        var g = b.getAttribute('data-grade');
        if (g === S.grade) return;
        openGrade(g);
      });
    });
    all('#elBody [data-sem]').forEach(function (b) {
      b.addEventListener('click', function () {
        var sem = b.getAttribute('data-sem');
        if (sem !== S.sem) { S.sem = sem; renderList(); }
      });
    });
    all('#elBody [data-unit]').forEach(function (b) {
      b.addEventListener('click', function () { openUnit(S.sem, Number(b.getAttribute('data-unit'))); });
    });
    scrollTop();
  }

  /* 학년 카드 [초등 5학년] ↔ [초등 6학년] — 그 학년 데이터를 (없으면 불러와서) 보여 준다 */
  function openGrade(g) {
    S.grade = (g === '5') ? '5' : '6';
    S.sem = S.grade + '-1';
    S.view = 'list'; S.unit = 0; S.set = -1; S.qi = 0; S.mode = 'main';
    ensureGrade(S.grade, function () { loadRec(); renderList(); });
  }

  function openUnit(sem, unit) {
    S.sem = sem; S.unit = unit; S.view = 'unit'; S.set = -1; S.qi = 0; S.mode = 'main';
    renderUnit();
  }

  /* ---------- 단원: 지문 묶음(세트) 목록 ---------- */
  function setLabel(st) {
    if (st.title) return st.title;
    if (st.passage) {
      var lines = String(st.passage).split('\n').map(trim).filter(function (x) { return x; });
      if (lines.length > 1 && /^(다음|아래|글을|시를)/.test(lines[0]) && lines[0].length < 40) lines.shift();
      var body = lines.join(' ').replace(/<[^>]+>/g, '');
      /* ‘다음을 보고, 물음에 답하시오.’ 같은 안내문만 있는 지문은 세트 이름으로 쓰지 않는다 */
      if (/^(다음|아래)[^.。]{0,24}(답하시오|답하세요)/.test(body) && body.length < 42) body = '';
      if (body) return body.length > 34 ? body.slice(0, 34) + '…' : body;
    }
    var q0 = st.qs && st.qs[0];
    if (q0) {
      var s0 = String(q0.stem || '').split('\n')[0].replace(/<[^>]+>/g, '');
      return s0.length > 34 ? s0.slice(0, 34) + '…' : s0;
    }
    return '문항 ' + st.no;
  }
  function secPart(st) {
    var sec = String(st.sec || '');
    if (!sec) return '';
    var p = sec.split('/');
    return trim(p[p.length - 1] || '');
  }
  function renderUnit() {
    S.view = 'unit';
    var um = unitMeta(S.sem, S.unit);
    if (!um) { renderList(); return; }
    var list = curList();
    var p = progressOf(S.sem, S.unit);
    setHead(S.sem + ' ' + S.unit + '단원', um.title);
    setBar('');
    var html = '<div class="el-intro card"><b>' + esc(S.sem + ' ' + S.unit + '단원 · ' + um.title) + '</b>' +
      '<span>' + um.q + '문항 · ' + um.sets + '세트 · 쌍둥이 ' + um.q + ' · 샤갈쌤 문자강의 ' + (um.q * 2) + '세트' +
      (um.images ? ' · 그림 ' + um.images + '장' : '') + '</span>' +
      '<span class="el-prog">진행 ' + p.done + ' / ' + p.total + '문항</span></div>';
    if (last && last.sem === S.sem && last.unit === S.unit && list[last.set] && !isDone2(last, list)) {
      var lc = list[last.set];
      html += '<button class="el-continue" type="button" id="elCont">▶ 이어서 하기 · ' + esc(lc.set.no) + ' (' + (last.qi + 1) + '/' + lc.set.qs.length + ')</button>';
    }
    html += '<div class="el-sets">';
    list.forEach(function (c, i) {
      var sp = setProgress(c);
      var pct = sp.total ? Math.round(sp.done * 100 / sp.total) : 0;
      var sec = secPart(c.set);
      html += '<button class="el-set' + (sp.done >= sp.total ? ' done' : '') + '" type="button" data-set="' + i + '">' +
        '<span class="el-sno">' + esc(c.set.no || (i + 1)) + '</span>' +
        '<span class="el-st"><b>' + esc(setLabel(c.set)) + '</b>' +
        '<span class="el-sd">' + c.set.qs.length + '문항 · 쌍둥이 ' + c.set.qs.length + ' · 문자강의 ' + (c.set.qs.length * 2) +
          (sec ? ' · ' + esc(sec) : '') + (sp.done ? ' · ' + pct + '%' : '') + '</span></span>' +
        '<span class="el-chev">' + (sp.done >= sp.total ? '✓' : '›') + '</span>' +
      '</button>';
    });
    html += '</div>';
    $('elBody').innerHTML = html;
    all('#elBody [data-set]').forEach(function (b) {
      b.addEventListener('click', function () { openSet(Number(b.getAttribute('data-set')), 0, 'main'); });
    });
    var cont = $('elCont');
    if (cont) cont.addEventListener('click', function () { openSet(last.set, last.qi, last.mode || 'main'); });
    scrollTop();
  }
  function isDone2(lastRec, list) {
    var c = list[lastRec.set];
    if (!c) return true;
    var q = c.set.qs[lastRec.qi];
    if (!q) return true;
    var r = rec[qkey(c.book.id, c.set.id, q.id, lastRec.mode || 'main')];
    if (r === undefined) return false;
    if ((lastRec.mode || 'main') === 'main' && q.twin && rec[qkey(c.book.id, c.set.id, q.id, 'twin')] === undefined) return false;
    return true;
  }

  function openSet(si, qi, mode) {
    S.view = 'solve'; S.set = si; S.qi = qi || 0; S.mode = mode || 'main'; S.phase = 'ask';
    S.sel = []; S.ox = []; S.text = ''; S.ok = false;
    rememberLast();
    renderSolve();
  }
  function rememberLast() {
    last = { sem: S.sem, unit: S.unit, set: S.set, qi: S.qi, mode: S.mode };
    saveRec();
  }

  /* ---------- 문제 풀이 화면 ---------- */
  function choiceLabel(c, i) {
    var t = String(c == null ? '' : c);
    var k = CIRC.indexOf(t.charAt(0));
    if (k >= 0) {
      var rest = t.slice(1).replace(/^[\s.)．:：]+/, '');
      return { num: CIRC[i] || CIRC[k], text: rest };
    }
    return { num: CIRC[i] || '', text: t };
  }
  function boxHtml(box) {
    var t = trim(box);
    if (!t) return '';
    var lab = '';
    var m = t.match(/^<\s*보\s*기\s*>/);
    if (m) { lab = '보기'; t = trim(t.slice(m[0].length)); }
    return '<div class="el-box">' + (lab ? '<span class="el-box-tag">' + lab + '</span>' : '') +
      '<div class="el-box-t">' + rich(t) + '</div></div>';
  }
  /* ○× 문항의 (1)(2)(3) 항목 글 뽑기 — 발문 또는 보기에서 */
  function oxItems(it, n) {
    var src = '';
    if (it.box && /(^|\n)\s*\(1\)/.test(it.box)) src = it.box;
    else if (/(^|\n)\s*\(1\)/.test(it.stem)) src = it.stem;
    if (!src) return [];
    var re = /\((\d)\)\s*/g, m, parts = [], prev = null;
    while ((m = re.exec(src))) {
      if (prev) parts.push({ n: prev.n, t: trim(src.slice(prev.end, m.index)) });
      prev = { n: Number(m[1]), end: m.index + m[0].length };
    }
    if (prev) parts.push({ n: prev.n, t: trim(src.slice(prev.end)) });
    var out = [];
    parts.forEach(function (p) {
      var t = p.t.replace(/\n?\s*\(\s*\)\s*$/, '').replace(/\n/g, ' ').replace(/\s+/g, ' ').trim();
      if (t) out.push({ n: p.n, t: t });
    });
    return out.length === n ? out : [];
  }
  function modeToggleHtml(q) {
    var tw = !!q.twin;
    return '<div class="el-modes" role="group" aria-label="원문·쌍둥이 전환">' +
      '<button type="button" class="el-mbtn' + (S.mode === 'main' ? ' on' : '') + '" data-mode="main" aria-pressed="' + (S.mode === 'main') + '">원문</button>' +
      '<button type="button" class="el-mbtn' + (S.mode === 'twin' ? ' on' : '') + '" data-mode="twin" aria-pressed="' + (S.mode === 'twin') + '"' + (tw ? '' : ' disabled') + '>쌍둥이</button>' +
    '</div>';
  }
  function choiceClass(c, i) {
    /* phase done 일 때: 정답 초록, 내가 고른 오답 핑크 */
    if (S.phase === 'ask') return (S.sel.indexOf(i + 1) >= 0) ? ' on' : '';
    var ns = mcNums(c.item.answer), ok = ns.indexOf(i + 1) >= 0, sel = S.sel.indexOf(i + 1) >= 0;
    if (ok) return ' ok';
    if (sel) return ' no';
    return '';
  }

  function ansAreaHtml(c) {
    var it = c.item, q = c.q, html = '', i;
    if (it.fmt === 'mc') {
      var multi = mcNums(it.answer).length > 1;
      html += '<div class="el-choices' + (multi ? ' multi' : '') + '" role="group" aria-label="선택지">';
      it.choices.forEach(function (ch, k) {
        var cl = choiceLabel(ch, k);
        html += '<button type="button" class="el-choice' + choiceClass(c, k) + '" data-ch="' + (k + 1) + '"' +
          ' aria-pressed="' + (S.sel.indexOf(k + 1) >= 0) + '"' + (S.phase === 'done' ? ' disabled' : '') + '>' +
          '<span class="el-cnum">' + cl.num + '</span><span class="el-ctext">' + rich(cl.text) + '</span></button>';
      });
      html += '</div>';
      if (multi) html += '<div class="el-hint">답이 여러 개일 때는 모두 고른 뒤 [제출]을 눌러요.</div>';
      return html;
    }
    if (it.fmt === 'ox') {
      var bits = oxBits(it.answer), n = bits.length;
      var items = oxItems(it, n);
      html += '<div class="el-oxlist">';
      for (i = 0; i < n; i++) {
        var pick = S.ox[i];
        var cls = '';
        if (S.phase === 'done') cls = (pick === bits[i]) ? ' ok' : ' no';
        html += '<div class="el-oxrow' + cls + '">' +
          '<span class="el-oxn">(' + (i + 1) + ')</span>' +
          '<span class="el-oxt">' + (items[i] ? rich(items[i].t) : '') + '</span>' +
          '<span class="el-oxbtns">' +
            '<button type="button" class="el-oxbtn' + (pick === 1 ? ' on' : '') + '" data-ox="' + i + '" data-v="1"' +
              (S.phase === 'done' ? ' disabled' : '') + ' aria-pressed="' + (pick === 1) + '" aria-label="(' + (i + 1) + ') ○">○</button>' +
            '<button type="button" class="el-oxbtn' + (pick === 0 ? ' on' : '') + '" data-ox="' + i + '" data-v="0"' +
              (S.phase === 'done' ? ' disabled' : '') + ' aria-pressed="' + (pick === 0) + '" aria-label="(' + (i + 1) + ') ×">×</button>' +
          '</span></div>';
      }
      html += '</div>';
      if (S.phase === 'done') html += '<div class="el-hint">정답: ' + esc(ansText(it)) + '</div>';
      return html;
    }
    if (it.fmt === 'essay') {
      if (S.phase === 'ask') {
        return '<textarea id="elInp" class="el-inp el-ta" rows="4" placeholder="내 생각을 써 보세요">' + esc(S.text) + '</textarea>';
      }
      return '<div class="el-mynote"><b>내 답</b><span>' + rich(S.text || '(비어 있음)') + '</span></div>';
    }
    /* short · order */
    if (S.phase === 'ask') {
      html += '<input id="elInp" class="el-inp" type="text" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="답을 써 보세요" value="' + esc(S.text) + '">';
      if (it.fmt === 'order') {
        var syms = [], re = /[㉠-㉺]/g, mm;
        var src = String(it.stem || '') + ' ' + String(it.box || '') + ' ' + String(c.set.passage || '') + ' ' + String(it.answer || '');
        while ((mm = re.exec(src))) { if (syms.indexOf(mm[0]) < 0) syms.push(mm[0]); }
        /* 기호(㉠~㉺)로 답하는 문제에만 기호 단추를 보여 준다 — 낱말로 답하는 ‘차례대로 쓰시오’는 단추 없이 */
        if (!/[㉠-㉺]/.test(String(it.answer || ''))) syms = [];
        else if (syms.length < 2) syms = ['㉠', '㉡', '㉢', '㉣', '㉤'];
        syms.sort();
        if (syms.length) {
          html += '<div class="el-syms" role="group" aria-label="기호 입력">' + syms.map(function (sy) {
            return '<button type="button" class="el-sym" data-sym="' + sy + '">' + sy + '</button>';
          }).join('') + '</div><div class="el-hint">기호를 눌러 넣거나 직접 써도 돼요.</div>';
        }
      }
      return html;
    }
    return '<div class="el-mynote"><b>내 답</b><span>' + rich(S.text || '(비어 있음)') + '</span></div>';
  }

  function solBlockHtml(c, headHtml, showSol) {
    var it = c.item;
    var h = '<div class="el-fb">' + headHtml +
      '<div class="el-ansline"><b>' + (it.fmt === 'essay' ? '예시 답안' : '정답') + '</b><span>' + rich(ansText(it)) + '</span></div>';
    if (showSol) h += '<div class="el-sol"><b>해설</b><div>' + rich(it.sol) + '</div></div>';
    h += '</div>';
    return h;
  }

  function renderSolve(keepY) {
    S.view = 'solve';
    var c = curItem();
    if (!c) { S.view = 'unit'; renderUnit(); return; }
    var prevY = 0;
    try { prevY = window.pageYOffset || document.documentElement.scrollTop || 0; } catch (e) {}
    var it = c.item, q = c.q, st = c.set;
    var isTw = S.mode === 'twin';
    setHead(S.sem + ' ' + S.unit + '단원 · ' + (st.no || ''),
      (isTw ? '쌍둥이 · ' : '') + q.id + '번 · ' + (S.qi + 1) + '/' + st.qs.length);

    var html = '';
    if (st.passage) {
      html += '<section class="el-passage">' +
        '<div class="el-ptag">지문 · ' + esc(st.no || '') + (secPart(st) ? ' · ' + esc(secPart(st)) : '') + '</div>' +
        (st.title ? '<div class="el-ptitle">' + esc(st.title) + '</div>' : '') +
        '<div class="el-ptext">' + rich(st.passage) + '</div>' +
      '</section>';
    }
    html += '<section class="el-qcard">' +
      '<div class="el-qhead"><span class="el-qno">' + esc(q.id) + '</span>' +
        '<span class="el-qbadge' + (isTw ? ' tw' : '') + '">' + (isTw ? '쌍둥이 · ' : '') + (FMT_LABEL[it.fmt] || it.fmt) + '</span>' +
        modeToggleHtml(q) + '</div>' +
      '<div class="el-stem">' + rich(it.stem) + '</div>' +
      boxHtml(it.box) +
      (!isTw && q.images && q.images.length ? '<div class="el-imgs">' + q.images.map(function (im) {
        return '<img src="' + IMG + encodeURIComponent(im) + '" alt="문제 자료 그림" loading="lazy" draggable="false">';
      }).join('') + '</div>' : '') +
      '<div class="el-ansbox">' + ansAreaHtml(c) + '</div>';

    if (S.phase === 'check') {
      html += solBlockHtml(c, '<div class="el-fbh check">정답과 내 답을 비교해 보세요</div>', false) +
        '<div class="el-hint">내 답이 정답과 같으면 [맞았어요], 다르면 [틀렸어요]를 눌러요.</div>';
    } else if (S.phase === 'done') {
      html += solBlockHtml(c, S.ok ? '<div class="el-fbh ok">정답이에요! 👏</div>'
                                    : '<div class="el-fbh no">아쉬워요! 해설을 보고 꼭 다시 기억해 둬요.</div>', true);
    }
    html += '</section>';
    $('elBody').innerHTML = html;
    bindSolve(c);
    setBar(barHtml(c));
    if (keepY) { try { window.scrollTo(0, prevY); } catch (e) {} } else scrollTop();
  }

  function btn(id, cls, label) {
    return '<button type="button" class="btn ' + cls + '" id="' + id + '">' + label + '</button>';
  }
  function nextTarget() {
    var list = curList(), c = list[S.set];
    if (!c) return null;
    if (S.qi + 1 < c.set.qs.length) return { kind: 'q', qi: S.qi + 1 };
    if (S.set + 1 < list.length) return { kind: 'set', set: S.set + 1 };
    return { kind: 'unit' };
  }
  function barHtml(c) {
    var it = c.item;
    if (S.phase === 'ask') {
      if (it.fmt === 'mc') return mcNums(it.answer).length > 1 ? btn('elSubmit', 'primary', '제출') : '';
      return btn('elSubmit', 'primary', '제출');
    }
    if (S.phase === 'check') {
      return btn('elSelfOk', 'ok', '맞았어요 ✓') + btn('elSelfNo', 'danger', '틀렸어요 ✗');
    }
    /* done */
    var h = btn('elLec', 'soft', '✍ 샤갈쌤 문자강의');
    var twPending = (S.mode === 'main' && c.q.twin && !isDone(c, 'twin'));
    if (twPending) {
      h += btn('elTwin', S.ok ? 'soft' : 'primary', '쌍둥이 문제 →');
      h += btn('elNext', S.ok ? 'primary' : 'soft', '다음 문제 →');
    } else {
      var nt = nextTarget();
      h += btn('elNext', 'primary', nt && nt.kind === 'q' ? '다음 문제 →' : (nt && nt.kind === 'set' ? '다음 세트 →' : '단원 목록으로'));
    }
    return h;
  }

  function bindSolve(c) {
    var it = c.item;
    all('#elBody .el-choice').forEach(function (b) {
      b.addEventListener('click', function () {
        if (S.phase !== 'ask') return;
        var n = Number(b.getAttribute('data-ch'));
        var multi = mcNums(it.answer).length > 1;
        if (multi) {
          var k = S.sel.indexOf(n);
          if (k >= 0) S.sel.splice(k, 1); else S.sel.push(n);
          S.sel.sort(function (a, b2) { return a - b2; });
          refreshAsk();
        } else {
          S.sel = [n];
          submit();
        }
      });
    });
    all('#elBody .el-oxbtn').forEach(function (b) {
      b.addEventListener('click', function () {
        if (S.phase !== 'ask') return;
        var i = Number(b.getAttribute('data-ox'));
        S.ox[i] = Number(b.getAttribute('data-v'));
        var bits = oxBits(it.answer);
        if (S.ox.length >= bits.length && S.ox.slice(0, bits.length).indexOf(undefined) < 0 && S.ox.slice(0, bits.length).indexOf(null) < 0) submit();
        else refreshAsk();
      });
    });
    var inp = $('elInp');
    if (inp) {
      inp.addEventListener('input', function () { S.text = inp.value; });
      inp.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && !e.shiftKey && it.fmt !== 'essay') { e.preventDefault(); submit(); }
      });
    }
    all('#elBody .el-sym').forEach(function (b) {
      b.addEventListener('click', function () {
        var sy = b.getAttribute('data-sym');
        var cur = S.text || '';
        cur = cur.replace(/\s+$/, '');
        if (cur && !/[,、]\s*$/.test(cur)) cur += ', ';
        S.text = cur + sy;
        if ($('elInp')) { $('elInp').value = S.text; }
      });
    });
    all('#elBody [data-mode]').forEach(function (b) {
      b.addEventListener('click', function () {
        var m = b.getAttribute('data-mode');
        if (m === S.mode || b.disabled) return;
        switchMode(m);
      });
    });
  }
  /* phase ask 에서 선택만 바뀐 경우 — 화면 전체를 다시 그리지 않고 표시만 갱신 */
  function refreshAsk() {
    var c = curItem(); if (!c) return;
    renderSolve(true);
  }
  function switchMode(mode) {
    S.mode = mode; S.phase = 'ask'; S.sel = []; S.ox = []; S.text = ''; S.ok = false;
    rememberLast();
    renderSolve();
  }
  function submit() {
    var c = curItem(); if (!c) return;
    var it = c.item, fmt = it.fmt;
    if (S.phase !== 'ask') return;
    if (fmt === 'mc') {
      if (!S.sel.length) { toast('답을 골라 주세요.'); return; }
      finish(sameSet(S.sel, mcNums(it.answer)));
    } else if (fmt === 'ox') {
      var bits = oxBits(it.answer);
      for (var i = 0; i < bits.length; i++) if (S.ox[i] !== 0 && S.ox[i] !== 1) { toast('모든 항목에 ○ 또는 ×를 골라 주세요.'); return; }
      finish(S.ox.slice(0, bits.length).join(',') === bits.join(','));
    } else if (fmt === 'short' || fmt === 'order') {
      if (!trim(S.text)) { toast('답을 써 보세요.'); return; }
      if (!selfOnly(it) && normA(S.text) === normA(it.answer)) finish(true);
      else { S.phase = 'check'; renderSolve(true); setBar(barHtml(c)); }
    } else {
      if (!trim(S.text)) { toast('내 생각을 써 보세요.'); return; }
      S.phase = 'check'; renderSolve(true); setBar(barHtml(c));
    }
  }
  function finish(ok) {
    var c = curItem(); if (!c) return;
    S.ok = !!ok; S.phase = 'done';
    rec[qkey(c.book.id, c.set.id, c.q.id, S.mode)] = S.ok ? 1 : 0;
    rememberLast();
    renderSolve(true);
  }
  function selfGrade(ok) {
    if (S.phase !== 'check') return;
    finish(ok);
  }
  function goNext() {
    var nt = nextTarget();
    if (!nt) return;
    if (nt.kind === 'q') {
      S.qi = nt.qi; S.mode = 'main'; S.phase = 'ask'; S.sel = []; S.ox = []; S.text = ''; S.ok = false;
      rememberLast(); renderSolve();
    } else if (nt.kind === 'set') {
      openSet(nt.set, 0, 'main');
    } else {
      S.view = 'unit'; renderUnit();
    }
  }
  function toast(msg) {
    var t = $('toast');
    if (!t) return;
    t.textContent = msg;
    t.className = 'toast show';
    setTimeout(function () { t.className = 'toast'; }, 1600);
  }

  /* ======================================================================
     ✍ 샤갈쌤 문자강의 — 무음 · [구·주·개·풀·검] · [[BLANK:…]] 순차 잠금
     ====================================================================== */
  /* 최종 답 빈칸(fin) = [검] 단계의 빈칸. [검]에 빈칸이 없는 강의(6-2 5~6단원)는
     마지막 빈칸(읽는 순서로 맨 끝)을 최종 답 빈칸으로 삼아 똑같이 순차 잠금을 건다. */
  function parseLecture(lec) {
    var steps = (lec && lec.steps) || [], out = [], bid = 0, hasFin = false;
    steps.forEach(function (st, si) {
      var txt = String(st.text || ''), parts = [], lastIdx = 0, m, re = new RegExp(BLANK_RE.source, 'g');
      while ((m = re.exec(txt))) {
        if (m.index > lastIdx) parts.push({ t: txt.slice(lastIdx, m.index) });
        var fin = st.tag === '검';
        if (fin) hasFin = true;
        parts.push({ b: bid++, ans: m[1], st: st.tag, fin: fin });
        lastIdx = m.index + m[0].length;
      }
      if (lastIdx < txt.length) parts.push({ t: txt.slice(lastIdx) });
      out.push({ tag: st.tag || STAGES[si] || '', parts: parts });
    });
    if (!hasFin) {
      for (var i = out.length - 1; i >= 0 && !hasFin; i--) {
        var ps = out[i].parts;
        for (var k = ps.length - 1; k >= 0; k--) {
          if (ps[k].b !== undefined) { ps[k].fin = true; hasFin = true; break; }
        }
      }
    }
    return out;
  }
  function lecBlanks() {
    var out = [];
    L.steps.forEach(function (st) { st.parts.forEach(function (p) { if (p.b !== undefined) out.push(p); }); });
    return out;
  }
  function priorLeft() {
    var n = 0;
    lecBlanks().forEach(function (b) { if (!b.fin && !L.rev[b.b]) n++; });
    return n;
  }
  function lecBlankHtml(b) {
    var fin = !!b.fin, on = !!L.rev[b.b], locked = fin && !on && priorLeft() > 0;
    var lbl = on ? ('빈칸 가리기: ' + b.ans) : (locked ? '답 빈칸 — 앞의 빈칸을 모두 열면 열립니다' : ('빈칸 보기: ' + b.ans));
    return '<span role="button" tabindex="0" class="el-lb' + (locked ? ' locked' : '') + (on ? ' on' : '') + '"' +
      ' data-bid="' + b.b + '" data-ans="' + esc(b.ans) + '" data-st="' + esc(b.st) + '"' + (fin ? ' data-fin="1"' : '') +
      ' aria-pressed="' + (on ? 'true' : 'false') + '" aria-disabled="' + (locked ? 'true' : 'false') + '"' +
      ' aria-label="' + esc(lbl) + '">' +
      '<span class="el-lb-hid" aria-hidden="true">' + (on ? '' : (locked ? '🔒' : '□')) + '</span>' +
      '<span class="el-lb-ans" aria-hidden="true">' + esc(b.ans) + '</span></span>';
  }
  function lecStepsHtml() {
    return L.steps.map(function (st) {
      var body = st.parts.map(function (p) { return p.b !== undefined ? lecBlankHtml(p) : esc(p.t); }).join('');
      return '<div class="el-lec-step" data-tag="' + esc(st.tag) + '">' +
        '<div class="el-lec-sth"><span class="el-lec-tag">' + esc(st.tag) + '</span><b>' + esc(STAGE_NAME[st.tag] || '') + '</b></div>' +
        '<div class="el-lec-stx">' + body.replace(/\n/g, '<br>') + '</div></div>';
    }).join('');
  }
  function ensureLecModal() {
    var ov = $('elLecOverlay');
    if (ov) return ov;
    ov = document.createElement('div');
    ov.className = 'el-lec-overlay';
    ov.id = 'elLecOverlay';
    ov.setAttribute('data-tone', 'orange');   /* 모달은 body 에 붙으므로 톤을 스스로 가진다(세븐 파스텔 [data-tone]) */
    ov.hidden = true;
    ov.innerHTML = '<div class="el-lec-panel" role="dialog" aria-modal="true" aria-label="샤갈쌤 문자강의">' +
      '<div class="el-lec-head"><div class="el-lec-title">✍ 샤갈쌤 문자강의 <span class="el-lec-label" id="elLecLabel"></span></div>' +
      '<button type="button" class="el-lec-close" id="elLecClose" aria-label="닫기">✕</button></div>' +
      '<div class="el-lec-steps" id="elLecSteps"></div>' +
      '<div class="el-lec-locknote" id="elLecNote" role="status" hidden></div>' +
      '<div class="el-lec-foot">빈칸(□)을 하나씩 눌러 열어 보세요. 앞의 빈칸을 모두 열면 [검]의 답이 열려요.</div>' +
    '</div>';
    document.body.appendChild(ov);
    ov.addEventListener('click', function (e) {
      if (e.target === ov) { closeLecture(); return; }
      var t = e.target;
      while (t && t !== ov) {
        if (t.classList && t.classList.contains('el-lb')) { toggleBlank(Number(t.getAttribute('data-bid'))); return; }
        t = t.parentNode;
      }
    });
    $('elLecClose').addEventListener('click', closeLecture);
    document.addEventListener('keydown', function (e) {
      if (!L.open) return;
      if (e.key === 'Escape') { closeLecture(); return; }
      var t = e.target;
      if ((e.key === 'Enter' || e.key === ' ') && t && t.classList && t.classList.contains('el-lb')) {
        e.preventDefault(); toggleBlank(Number(t.getAttribute('data-bid')));
      }
    });
    return ov;
  }
  function openLecture(c, label) {
    var it = c.item;
    if (!it.lecture) return;
    ensureLecModal();
    L.open = true; L.key = qkey(c.book.id, c.set.id, c.q.id, S.mode); L.rev = {};
    L.steps = parseLecture(it.lecture);
    var ov = $('elLecOverlay');
    $('elLecLabel').textContent = label || '';
    $('elLecSteps').innerHTML = lecStepsHtml();
    $('elLecNote').hidden = true;
    ov.hidden = false;
    try { document.body.classList.add('el-lec-on'); } catch (e) {}
    var panel = ov.querySelector('.el-lec-panel');
    if (panel && panel.scrollTop) panel.scrollTop = 0;
  }
  function closeLecture() {
    L.open = false;
    var ov = $('elLecOverlay');
    if (ov) ov.hidden = true;
    try { document.body.classList.remove('el-lec-on'); } catch (e) {}
  }
  function toggleBlank(bid) {
    if (!L.open) return false;
    var blank = null;
    lecBlanks().forEach(function (b) { if (b.b === bid) blank = b; });
    if (!blank) return false;
    var note = $('elLecNote');
    if (L.rev[bid]) {
      if (blank.fin) return false;   /* 연 답 빈칸은 다시 가리지 않는다 */
      delete L.rev[bid];
    } else {
      if (blank.fin && priorLeft() > 0) {
        if (note) { note.hidden = false; note.textContent = '🔒 앞의 빈칸을 모두 열면 답을 확인할 수 있어요 · 남은 빈칸 ' + priorLeft() + '개'; }
        return false;
      }
      L.rev[bid] = 1;
      if (note && priorLeft() === 0) note.hidden = true;
    }
    var panel = $('elLecOverlay').querySelector('.el-lec-panel');
    var top = panel ? panel.scrollTop : 0;
    $('elLecSteps').innerHTML = lecStepsHtml();
    if (panel) panel.scrollTop = top;
    return true;
  }

  /* ---------- 열기·닫기 ---------- */
  function open(grade) {
    var g = (grade === '5' || grade === '6') ? grade : (S.grade || '6');
    if (window.KorApp && window.KorApp.setView) window.KorApp.setView('elem');
    S.grade = g; S.sem = g + '-1';
    ensureGrade(g, function () {
      loadRec();
      S.view = 'list';
      render();
    });
  }
  function close() {
    closeLecture();
    if (window.KorApp && window.KorApp.setView) window.KorApp.setView('home');
  }
  function back() {
    if (L.open) { closeLecture(); return; }
    if (S.view === 'solve') { S.view = 'unit'; renderUnit(); return; }
    if (S.view === 'unit') { S.view = 'list'; renderList(); return; }
    close();
  }

  function init() {
    if (!$('elemView')) return;
    var b = $('elBack');
    if (b) b.addEventListener('click', back);
    document.addEventListener('click', function (e) {
      var t = e.target;
      while (t && t !== document) {
        if (t.id === 'elSubmit') { submit(); return; }
        if (t.id === 'elSelfOk') { selfGrade(true); return; }
        if (t.id === 'elSelfNo') { selfGrade(false); return; }
        if (t.id === 'elNext') { goNext(); return; }
        if (t.id === 'elTwin') {
          var c = curItem();
          if (c) { S.mode = 'twin'; S.phase = 'ask'; S.sel = []; S.ox = []; S.text = ''; S.ok = false; rememberLast(); renderSolve(); }
          return;
        }
        if (t.id === 'elLec') {
          var cc = curItem();
          if (cc) {
            var lbl = S.sem + ' ' + S.unit + '단원 ' + cc.q.id + '번 · ' + (S.mode === 'twin' ? '쌍둥이' : '원문');
            openLecture(cc, lbl);
          }
          return;
        }
        t = t.parentNode;
      }
    });
  }

  window.KorElem = {
    open: open, close: close, back: back,
    isOpen: function () { return $('elemView') && !$('elemView').hidden; },
    openGrade: openGrade,
    openUnit: function (sem, unit) {
      ensureGrade(gradeOf(sem), function () { loadRec(); S.grade = gradeOf(sem); S.sem = sem; S.unit = unit; openUnit(sem, unit); });
    },
    openSet: function (sem, unit, si, qi, mode) {
      ensureGrade(gradeOf(sem), function () {
        loadRec(); S.grade = gradeOf(sem); S.sem = sem; S.unit = unit; openSet(si || 0, qi || 0, mode || 'main');
      });
    },
    state: function () {
      return { view: S.view, grade: S.grade, sem: S.sem, unit: S.unit, set: S.set, qi: S.qi, mode: S.mode, phase: S.phase, ok: S.ok,
        lectureOpen: L.open, blanks: L.open ? lecBlanks().length : 0,
        revealed: L.open ? Object.keys(L.rev).length : 0, rec: rec };
    },
    dataReady: function () { return !!(DATA[S.grade] || window[GVAR[S.grade]]); },
    _mcNums: mcNums, _oxBits: oxBits
  };

  if (document.readyState === 'loading' && document.addEventListener) document.addEventListener('DOMContentLoaded', init);
  else init();
})();

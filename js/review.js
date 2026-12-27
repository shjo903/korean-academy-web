/* 국어끝판왕 🔁 누적오답 — 2026-12-26 원장님 확정 원칙 (#127106 · #127120 · #127143 · #127153)
   -----------------------------------------------------------------------------------------------
   ① 수업 차시(sessionNo) 기준 반복 — 날짜 간격(1·3·7·14일)은 없다.
        · 수업 일자(날짜)가 바뀌면 차시 +1 (sessionOf = 날짜 순번).
        · 오답이 나면 다음 차시부터 시작 누적오답에 내고, 연속 O 3번(OOO)이 될 때까지 이어서 낸다.
          같은 차시에는 다시 내지 않는다.
   ①-1 차시 간격 — **국어 전체 1·2·3차시** (2026-12-27 원장님 지시: 수업이 주 1~2회라 전체 1·2·3 통일).
        · 문제집·개념·유형(common) · 교과서(textbook) 모두 같은 간격 → GAP [1, 1, 1] = **1·2·3차시**
            오답 T → T+1 출제 → 맞히면 T+2 출제 → 맞히면 T+3 출제 → 맞히면(streak 3) 통과.
        · 중간에 틀리면(X) streak = 0 · nextSessionNo = 현재 차시 + 1 — 그 차시부터 간격을 처음부터 다시 센다.
        · nextSessionNo = S + GAP[streak]  (X 뒤 streak 0 → GAP[0] = 1).
        · (2026-12-26 #127260 의 교재 유형별 간격은 12-27 원장님 지시로 폐기 — 문제집·교과서 모두 1·2·3)
   ② 클리어 — 연속 정답 O 3회 (OOO). 본문제·쌍둥이 모두 세어 준다.
        · O → streak + 1, X → streak = 0 (OOX 면 다시 OOO 가 되어야 클리어).
        · streak >= 3 → 클리어.
   ③ 순환 로테이션 — main → twin1 → twin2 → (twin3) → main → … **항상 다음 칸으로** (#127153).
        · O 든 X 든 상관없이 출제 뒤에는 늘 다음 슬롯. 틀렸다고 같은 문제에 머무르지 않는다.
        · 예) 본문제 X · 쌍1 O → 오늘 마무리 오답은 쌍2 → 다음 차시 시작은 쌍3(있으면) 아니면 본문제.
   ④ 마무리 오답 테스트 — 오늘 틀린 문항 **최대 10문제(MAX_FINAL)**.
        · 0개(올백)면 패스, 1~10개면 전부, 10개 초과면 많이 틀린 순(원문제+쌍둥이 오답 합산) 상위 10문제.
   ⑤ 이전 학기 오답 자동 보관 — 오답마다 교재의 학기(중1-1 · 중2-2 · 고1-1 …)를 함께 저장하고,
        학생의 현재 학기보다 이전 학기 오답은 기록은 남긴 채 시작 복습에서 뺀다(이어 풀기 켜면 함께).
   ⑥ 누적오답 대상 ON/OFF (#127188) — 교재·유형별로 누적오답 출제 여부를 켜고 끈다.
        · 국어 기본은 전부 OFF — 원장 화면 🔁 누적오답 탭에서 교과서 단원 / 개념·유형 단원을 켜면 출제한다.
        · OFF 인 유형은 오답 기록만 남기고 시작 누적오답·마무리 오답 테스트에 내지 않는다.
   화면(DOM)과 저장소에 기대지 않는 순수 로직 + 폰 전체 화면 복습 UI. */
window.KorReview = (function () {
  'use strict';
  var V = 2;
  var CLEAR_STREAK = 3;                        /* 연속 정답 OOO 이면 클리어 */
  var MAX_FINAL = 10;                          /* 마무리 오답 테스트 최대 10문제 (#127120) */
  var LIMIT = 0;                               /* 0 = 제한 없음 — 이번 차시 복습 예정 문항 전부 */
  var SLOTS = ['main', 'twin1', 'twin2', 'twin3'];   /* 순환 로테이션 칸 순서 */
  var SLOT_NAME = { main: '본문제', twin1: '쌍둥이 1', twin2: '쌍둥이 2', twin3: '쌍둥이 3' };
  var DAY = 86400000;
  var KINDS = { blank: '빈칸', ox: 'OX', mc: '5지선다', essay: '서술형', multi: '보기 고르기', fill: '빈칸 완성' };
  var KORDS = { 1: 'Ⅰ', 2: 'Ⅱ', 3: 'Ⅲ', 4: 'Ⅳ', 5: 'Ⅴ', 6: 'Ⅵ', 7: 'Ⅶ', 8: 'Ⅷ', 9: 'Ⅸ', 10: 'Ⅹ' };
  /* ---------- 누적오답 대상 (교재·유형별 ON/OFF, 2026-12-26 #127188) ----------
     국어 기본값은 전부 OFF — 원장 화면 🔁 누적오답 탭에서 켜야 누적오답에 낸다.
     교과서 단원 = book 이 있는 단원(비상(박현숙) 등) / 개념·유형 단원 = 공통 단원(맞춤법·문법·문학·독해) */
  var CAT_NAMES = { textbook: '교과서 단원', common: '개념·유형 단원' };
  /* 차시 간격 — 2026-12-27 원장님 지시로 국어 전체 1·2·3차시 통일 (수업 주 1~2회) */
  var CAT_GAP = { textbook: '1·2·3차시', common: '1·2·3차시' };
  var GAP_WORKBOOK = [1, 1, 1];                 /* 문제집·개념 유형 — T+1 → T+2 → T+3 (2026-12-27 통일) */
  var GAP_TEXTBOOK = [1, 1, 1];                 /* 교과서 — T+1 → T+2 → T+3 */
  var DEFAULT_TARGETS = {};
  function gapOf(cat) { return cat === 'textbook' ? GAP_TEXTBOOK : GAP_WORKBOOK; }
  function nextGap(cat, streak) {
    var g = gapOf(cat);
    var i = Math.floor(Number(streak) || 0);
    if (i < 0) i = 0;
    if (i > g.length - 1) i = g.length - 1;
    return g[i];
  }
  function targetsOf(saved) {
    var out = {};
    Object.keys(CAT_NAMES).forEach(function (c) {
      out[c] = (saved && Object.prototype.hasOwnProperty.call(saved, c)) ? !!saved[c] : (DEFAULT_TARGETS[c] === true);
    });
    return out;
  }
  function unitCat(unitId) {
    var g = window.KOR_UNITS || {};
    var u = g[String(unitId)];
    if (!u) return '';
    return u.book ? 'textbook' : 'common';
  }
  function catOfItem(it, opts) {
    if (it && it.cat) return it.cat;
    if (opts && opts.catOf) { try { var c = opts.catOf(it.unitId); if (c) return c; } catch (e) {} }
    return unitCat(it && it.unitId);
  }
  function targetAllowed(it, opts) {
    if (!opts || !opts.targets) return true;
    var cat = catOfItem(it, opts);
    if (!cat) return true;
    return !!opts.targets[cat];
  }

  function iso(ms) { return new Date(ms).toISOString(); }
  function ts(s) { var t = Date.parse(s || ''); return isNaN(t) ? 0 : t; }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function dayKey(iso_) {
    var d = iso_ ? new Date(iso_) : new Date();
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
  }
  function esc(s) {
    return String(s === null || s === undefined ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  /* ---------- 수업 차시 번호(sessionNo) ----------
     날짜 한 칸 = 차시 한 칸. 날짜(로컬 기준)가 바뀌면 차시가 +1 된다.
     검사·수동 지정에서는 opts.sessionNo / rec.sessionNo 로 직접 줄 수 있다. */
  function sessionOf(now) {
    var d;
    if (now === undefined || now === null || now === '') d = new Date();
    else if (Object.prototype.toString.call(now) === '[object Date]') d = now;
    else d = new Date(typeof now === 'number' ? now : String(now));
    if (isNaN(d.getTime())) d = new Date();
    return Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / DAY);
  }
  function curSession(opts) {
    opts = opts || {};
    if (opts.sessionNo !== undefined && opts.sessionNo !== null && opts.sessionNo !== '' &&
        isFinite(Number(opts.sessionNo))) return Math.floor(Number(opts.sessionNo));
    return sessionOf(opts.now);
  }

  /* ---------- 학기(학년+학기) 코드 ----------
     중1-1=11 < 중1-2=12 < 중2-1=21 … < 고1-1=41 … (학년번호 × 10 + 학기)
     학년번호: 초1=-5 … 초6=0, 중1=1 … 중3=3, 고1=4 … 고3=6  →  그래서 중1-1=11, 고1-2=42
     학기를 모르면 학년만('중2') — 그때는 같은 학년 안에서 학기로 막지 않는다. */
  var SCHOOL_BASE = { '초': -6, '중': 0, '고': 3 };
  var STAGE_RE = /([초중고])\s*([1-6])\s*(?:[-–]\s*([12])(?![0-9]))?/;
  function stageParts(text) {
    var m = String(text || '').match(STAGE_RE);
    if (!m) return null;
    var grade = m[1] + m[2];
    var term = m[3] ? Number(m[3]) : 0;
    return { grade: grade, term: term, stage: term ? grade + '-' + term : grade,
             rank: (SCHOOL_BASE[m[1]] + Number(m[2])) * 10 + term };
  }
  function gradeRank(text) { var p = stageParts(text); return p ? p.rank : null; }
  /* 교재에서 학기를 읽는다 — '중2-1'처럼 찍힌 값 → 그대로, '고1 통합과학2' → '고1-2' */
  var TEXTBOOK2 = /(통합과학|통합사회|한국사|공통수학|공통국어|통합국어)\s*([12])/;
  function termOfUnit(u) {
    if (!u) return '';
    var g = String(u.grade || ''), lab = String(u.label || ''), ti = String(u.title || '');
    var m = (g + ' ' + lab).match(/([초중고])\s*([1-6])\s*-\s*([12])(?![0-9])/);
    if (m) return m[1] + m[2] + '-' + m[3];
    var b = (g + ' ' + lab + ' ' + ti).match(TEXTBOOK2);
    if (b) return '고1-' + b[2];
    var p = stageParts(g) || stageParts(lab) || stageParts(ti);
    return p ? p.grade : '';
  }
  function stageLabel(text) { var p = stageParts(text); return p ? p.stage : String(text || ''); }
  /* 이 오답을 지금 시작 복습에 내도 되는가 — false 면 '보관'(기록은 남는다) */
  function keepForTerm(itemStage, studentStage, keepPrev) {
    if (keepPrev) return true;
    var a = stageParts(itemStage), b = stageParts(studentStage);
    if (!a || !b) return true;                          /* 학기를 모르면 건드리지 않는다 */
    if (a.grade !== b.grade) {
      var ya = SCHOOL_BASE[a.grade[0]] + Number(a.grade[1]);
      var yb = SCHOOL_BASE[b.grade[0]] + Number(b.grade[1]);
      return ya >= yb;                                  /* 위 학년(선행)은 낸다 */
    }
    if (!a.term || !b.term) return true;                /* 한쪽 학기를 모르면 같은 학년 모두 낸다 */
    return a.term >= b.term;                            /* 같은 학년 — 이전 학기만 보관 */
  }

  /* ---------- 순환 슬롯 (main → twin1 → twin2 → twin3 → main …) ---------- */
  function twinsOf(it) {
    if (!it) return 0;
    if (it.twins && it.twins.length) return it.twins.length;
    return it.twin ? 1 : 0;
  }
  function twinAt(it, n) {
    if (!it) return null;
    if (it.twins && it.twins.length) return it.twins[n - 1] || null;
    return n === 1 ? (it.twin || null) : null;
  }
  function cycleFromTwins(n) {
    n = Math.max(0, Math.min(SLOTS.length - 1, Number(n) || 0));
    var out = ['main'];
    for (var i = 1; i <= n; i++) out.push('twin' + i);
    return out;
  }
  function normCycle(c, kind) {
    if (!c || !c.length) return kind === 'mc' ? ['main', 'twin1'] : ['main'];
    var have = {};
    (c || []).forEach(function (s) { if (SLOTS.indexOf(s) >= 0) have[s] = 1; });
    var out = [];
    SLOTS.forEach(function (s) { if (have[s]) out.push(s); });
    return out.length ? out : ['main'];
  }
  /* 이 슬롯 다음 순환 슬롯 — 없는 칸은 건너뛰고 한 바퀴 돌면 본문제로 (#127153 항상 다음 칸) */
  function afterSlot(cycle, slot) {
    var i = cycle.indexOf(slot);
    if (i < 0) i = 0;
    return cycle[(i + 1) % cycle.length];
  }
  /* 문항(본문제 또는 쌍둥이)의 화면 방식 — 'mc'(5지선다) · 'multi'(보기 고르기) · 'fill'(빈칸 완성) */
  function fmtOf(it, kind) {
    if (!it) return kind || 'mc';
    if (kind && kind !== 'mc') return kind;
    var f = String(it.fmt || '');
    if (f === 'multi') return 'multi';
    if (f === 'essay') return 'fill';
    if (f === 'mc') return 'mc';
    if (it.choices && it.choices.length) return 'mc';
    if (it.items && it.items.length && it.multi) return 'multi';
    if (it.blanks && it.blanks.length) return 'fill';
    return 'mc';
  }
  /* 복습 화면에 낼 문제 — 슬롯(main·twin1·twin2·twin3)에 맞는 실제 문항 { kind, item, slot } */
  function slotQuestion(it, kind, slot) {
    if (!it) return null;
    if (!slot || slot === 'main') return { kind: fmtOf(it, kind), item: it, slot: 'main' };
    var n = Number(String(slot).replace('twin', '')) || 1;
    var tw = twinAt(it, n);
    if (!tw) return { kind: fmtOf(it, kind), item: it, slot: 'main' };
    return { kind: fmtOf(tw, 'mc'), item: tw, slot: slot };
  }

  /* ---------- 큐 ---------- */
  function empty() {
    return { v: V, items: {}, seeded: false, lastStartDay: '', lastStartSession: null, updatedAt: iso(Date.now()) };
  }
  function key(unitId, kind, itemId) { return String(unitId) + '|' + String(kind) + '|' + String(itemId); }
  function parseKey(k) { var p = String(k).split('|'); return { unitId: p[0], kind: p[1], itemId: p[2] }; }

  /* 구버전(1·3·7·14일 · step) 아이템을 새 모델(streak · nextSlot · nextSessionNo)로 안전하게 옮긴다 */
  function migrateItem(it) {
    if (!it || typeof it !== 'object') return it;
    it.cycle = normCycle(it.cycle, it.kind);
    if (!it.cat) it.cat = unitCat(it.unitId) || '';
    if (!(it.streak >= 0)) {
      var st = Number(it.step);
      it.streak = isFinite(st) && st > 0 ? Math.min(CLEAR_STREAK - 1, Math.floor(st)) : 0;
    }
    if (it.wrongs === undefined || it.wrongs === null) it.wrongs = 1;
    if (it.asks === undefined || it.asks === null) it.asks = 0;
    if (it.passes === undefined || it.passes === null) it.passes = it.streak || 0;
    if (it.status !== 'cleared') it.status = 'queued';
    if (it.status === 'cleared') {
      it.nextSlot = '';
      it.nextSessionNo = null;
    } else {
      if (!it.nextSlot || it.cycle.indexOf(it.nextSlot) < 0) it.nextSlot = it.cycle[0];
      if (it.nextSessionNo === undefined || it.nextSessionNo === null) {
        it.nextSessionNo = it.dueAt ? sessionOf(it.dueAt) : 0;   /* 구 dueAt → 차시 번호 */
      }
      /* 2026-12-27 1·2·3차시 통일 — 옛 간격으로 잡혀 있던 다음 차시를 새 간격에 맞춰 당긴다 */
      if (it.lastSessionNo !== undefined && it.lastSessionNo !== null) {
        var maxNs = Number(it.lastSessionNo) + nextGap(it.cat, it.streak);
        if (Number(it.nextSessionNo) > maxNs) it.nextSessionNo = maxNs;
      }
    }
    if (it.lastSessionNo === undefined) it.lastSessionNo = null;
    if (it.clearedAt === undefined) it.clearedAt = null;
    return it;
  }
  function norm(st) {
    if (!st || typeof st !== 'object' || !st.items || typeof st.items !== 'object') return empty();
    st.v = V;
    if (!st.lastStartDay) st.lastStartDay = '';
    if (st.lastStartSession === undefined || st.lastStartSession === null) {
      st.lastStartSession = st.lastStartDay ? sessionOf(st.lastStartDay) : null;
    }
    Object.keys(st.items).forEach(function (k) { st.items[k] = migrateItem(st.items[k]); });
    return st;
  }

  /* 데이터에서 실제 쌍둥이 수를 읽어 순환 칸(cycle)을 맞춘다 — student.js 가 상태를 불러온 뒤 부른다 */
  function attachTwins(state, fn) {
    if (!state || !state.items) return state;
    Object.keys(state.items).forEach(function (k) {
      var it = state.items[k];
      var n = null;
      try { n = fn ? fn(it.unitId, it.kind, it.itemId, it) : null; } catch (e) { n = null; }
      if (n === null || n === undefined) return;
      var cy = cycleFromTwins(n);
      it.twins = Math.max(0, Math.min(SLOTS.length - 1, Number(n) || 0));
      it.cycle = cy;
      if (it.status !== 'cleared' && (!it.nextSlot || cy.indexOf(it.nextSlot) < 0)) it.nextSlot = cy[0];
    });
    return state;
  }
  function ensureCycle(state, unitId, kind, itemId, twins) {
    if (!state || !state.items) return null;
    var it = state.items[key(unitId, kind, itemId)];
    if (!it) return null;
    if (twins !== undefined && twins !== null) {
      var cy = cycleFromTwins(twins);
      it.twins = Math.max(0, Math.min(SLOTS.length - 1, Number(twins) || 0));
      if (!it.cycle || it.cycle.join(',') !== cy.join(',')) {
        it.cycle = cy;
        if (it.status !== 'cleared' && (!it.nextSlot || cy.indexOf(it.nextSlot) < 0)) it.nextSlot = cy[0];
      }
    }
    return it;
  }

  /* 한 번의 채점 반영 — study(수업 중) · review(시작 누적오답) · final(마무리 오답 테스트) 공통
       · 처음부터 맞힌 문항(큐에 없을 때 O)은 올리지 않는다.
       · X → streak = 0 · wrongs + 1 / O → streak + 1, streak >= 3 이면 클리어.
       · 출제 칸은 O·X 와 상관없이 **항상 다음 순환 슬롯**으로 (#127153).
       · 다음 출제 차시 = S + GAP[streak] — 국어 전체 1·2·3차시 (2026-12-27 통일):
         문제집·개념 유형·교과서 모두 [1, 1, 1] (T+1 → T+2 → T+3).
         중간에 틀리면 streak 0 → 다시 다음 차시(+1)부터 그 간격을 처음부터. */
  function apply(state, rec, opts) {
    state = norm(state);
    rec = rec || {};
    opts = opts || {};
    var unitId = String(rec.unitId || ''), itemId = String(rec.itemId || ''), kind = String(rec.kind || '');
    if (!unitId || !itemId || !kind) return state;
    var k = key(unitId, kind, itemId);
    var it = state.items[k];
    var nowMs = rec.at ? (ts(rec.at) || Date.now()) : Date.now();
    var S = curSession({ sessionNo: rec.sessionNo, now: rec.now });
    var final = !!opts.final, study = !!opts.study;
    if (!it && rec.ok) return state;                     /* 첫 시도 정답 — 오답 아님 */
    var twinsKnown = rec.twins !== undefined && rec.twins !== null;
    if (!it) {
      it = state.items[k] = {
        unitId: unitId, itemId: itemId, kind: kind, term: rec.term || '', title: rec.title || '',
        cat: rec.cat || unitCat(unitId) || '',
        cycle: twinsKnown ? cycleFromTwins(rec.twins) : (rec.cycle ? normCycle(rec.cycle, kind) : normCycle(null, kind)),
        twins: twinsKnown ? Math.max(0, Math.min(SLOTS.length - 1, Number(rec.twins) || 0)) : undefined,
        streak: 0, passes: 0, wrongs: 0, asks: 0, status: 'queued',
        nextSlot: 'main', lastSlot: '', nextSessionNo: 0, lastSessionNo: null,
        createdAt: iso(nowMs), lastAt: iso(nowMs), lastOk: false, clearedAt: null, cleared: [], dueAt: null
      };
    }
    var cycle = it.cycle || normCycle(null, kind);
    if (twinsKnown) cycle = cycleFromTwins(rec.twins);
    else if (rec.cycle && rec.cycle.length) cycle = normCycle(rec.cycle, kind);
    var slot = rec.slot && SLOTS.indexOf(rec.slot) >= 0 ? rec.slot : (it.nextSlot || 'main');
    if (cycle.indexOf(slot) < 0) {
      if (rec.slot && SLOTS.indexOf(rec.slot) >= 0) {
        /* 데이터의 쌍둥이 수와 사건이 다르면 그 칸까지 순환에 넣는다 */
        var have = {};
        cycle.concat([slot]).forEach(function (s) { if (SLOTS.indexOf(s) >= 0) have[s] = 1; });
        cycle = SLOTS.filter(function (s) { return have[s]; });
      } else slot = cycle[0];
    }
    it.cycle = cycle;
    if (twinsKnown) it.twins = Math.max(0, Math.min(SLOTS.length - 1, Number(rec.twins) || 0));
    if (!it.cat) it.cat = rec.cat || unitCat(unitId) || '';
    if (rec.term) it.term = rec.term;
    if (rec.title) it.title = rec.title;
    it.asks = (it.asks || 0) + 1;
    it.lastAt = iso(nowMs);
    it.lastOk = !!rec.ok;
    it.lastSlot = slot;
    it.lastSessionNo = S;
    if (it.status === 'cleared' && rec.ok) {
      /* 이미 클리어한 문항을 다시 맞혀도 큐에 되살리지 않는다 */
      state.updatedAt = iso(nowMs);
      return state;
    }
    if (it.status === 'cleared') { it.status = 'queued'; it.clearedAt = null; }
    if (rec.ok) {
      it.streak = (it.streak || 0) + 1;
      it.passes = (it.passes || 0) + 1;
    } else {
      it.streak = 0;
      it.wrongs = (it.wrongs || 0) + 1;
    }
    if (it.streak >= CLEAR_STREAK) {
      it.status = 'cleared';
      it.clearedAt = iso(nowMs);
      it.nextSlot = '';
      it.nextSessionNo = null;
      (it.cleared = it.cleared || []).push({ at: it.clearedAt, result: final ? 'final' : (study ? 'study' : 'review'), slot: slot });
    } else {
      it.status = 'queued';
      it.nextSlot = afterSlot(cycle, slot);              /* O·X 상관없이 늘 다음 칸 */
      it.nextSessionNo = S + nextGap(it.cat, it.streak); /* 차시 간격 — 국어 전체 1·2·3차시 (2026-12-27 통일) */
    }
    state.updatedAt = iso(nowMs);
    return state;
  }
  /* 수업 중 채점 1건 (본문제 + 쌍둥이 twin1·twin2·twin3 모두) */
  function observe(state, rec) { return apply(state, rec, { study: true }); }
  /* 시작 누적오답 · 마무리 오답 테스트에서 한 문항을 풀었을 때 — opts.final 이면 마무리 테스트 */
  function answer(state, rec, opts) {
    opts = opts || {};
    return apply(state, rec, { final: !!opts.final || opts.advance === false });
  }

  /* 이번 차시에 낼 수 있는가 — 다음 차시 번호(nextSessionNo)가 지금 차시 이하이면 낸다 */
  function isDue(it, S) {
    if (!it || it.status !== 'queued') return false;
    var ns = it.nextSessionNo;
    if (ns === undefined || ns === null) ns = it.dueAt ? sessionOf(it.dueAt) : 0;
    return Number(ns) <= S;
  }
  /* 지금 이번 차시 복습할 문항 — 학기 보관 규칙을 지키고, 많이 틀린 것 → 먼저 밀린 것 순서로 최대 limit */
  function due(state, opts) {
    state = norm(state);
    opts = opts || {};
    var S = curSession(opts);
    var studentStage = String(opts.studentStage || '');
    var keepPrev = !!opts.keepPrev;
    var limit = opts.limit === undefined ? LIMIT : Math.max(0, Number(opts.limit) || 0);
    var out = [];
    Object.keys(state.items).forEach(function (k) {
      var it = state.items[k];
      if (!isDue(it, S)) return;
      if (!targetAllowed(it, opts)) return;            /* 누적오답 대상 OFF 인 교재·유형은 내지 않는다 (#127188) */
      if (opts.subject && String(it.unitId).indexOf(String(opts.subject) + '-') !== 0) return;
      if (!keepForTerm(it.term, studentStage, keepPrev)) return;
      out.push({ unitId: it.unitId, itemId: it.itemId, kind: it.kind, term: it.term || '',
                 title: it.title || '', step: it.streak || 0, streak: it.streak || 0,
                 wrongs: it.wrongs || 0, slot: it.nextSlot || 'main', cat: catOfItem(it, opts),
                 cycle: (it.cycle || ['main']).slice(), twins: it.twins,
                 nextSessionNo: (it.nextSessionNo === undefined || it.nextSessionNo === null) ? 0 : it.nextSessionNo });
    });
    out.sort(function (a, b) {
      if (b.wrongs !== a.wrongs) return b.wrongs - a.wrongs;
      var da = Number(a.nextSessionNo) || 0, db = Number(b.nextSessionNo) || 0;
      if (da !== db) return da - db;
      return String(a.itemId).localeCompare(String(b.itemId));
    });
    return limit > 0 ? out.slice(0, limit) : out;
  }
  /* 🎯 마무리 오답 테스트 — 오늘 틀린 문항(wrongToday) 중 최대 MAX_FINAL(10)문제
       · 0개(올백) → 빈 배열(테스트 패스) / 1~10개 → 전부 / 10개 초과 → 많이 틀린 순 상위 10문제
       · '많이 틀린 순' = 그 문제(본문제+쌍둥이)의 총 오답 횟수(wrongs) 내림차순, 같으면 먼저 틀린 순서
       · slot = 큐의 다음 순환 슬롯 (본문제 → 쌍1 → 쌍2 …) */
  function finalPick(state, wrongToday, opts) {
    opts = opts || {};
    var max = (opts.max === undefined || opts.max === null) ? MAX_FINAL : Math.max(0, Number(opts.max) || 0);
    var st = norm(state);
    var list = (wrongToday || []).map(function (w, i) {
      var kd = w.qkind || w.kind || '';
      var it = st.items[key(w.unitId, kd, w.itemId)];
      var probe = it || { unitId: w.unitId, cat: w.cat || '' };
      if (!targetAllowed(probe, opts)) return null;      /* 누적오답 대상 OFF 인 교재·유형은 빼고 */
      var wr = it ? (it.wrongs || 0) : (w.wrongs || 1);
      var slot = it ? (it.nextSlot || 'main') : (w.slot || 'main');
      var dead = !!(it && it.status === 'cleared');
      return { entry: w, unitId: w.unitId, itemId: w.itemId, kind: kd, term: w.term || (it && it.term) || '',
               wrongs: wr, slot: dead ? '' : slot, streak: it ? (it.streak || 0) : 0, order: i };
    }).filter(function (x) { return x && x.slot !== ''; });
    list.sort(function (a, b) {
      if (b.wrongs !== a.wrongs) return b.wrongs - a.wrongs;
      return a.order - b.order;
    });
    return max > 0 ? list.slice(0, max) : list;
  }
  function archived(state, opts) {
    state = norm(state);
    opts = opts || {};
    var studentStage = String(opts.studentStage || '');
    var keepPrev = !!opts.keepPrev;
    var n = 0;
    Object.keys(state.items).forEach(function (k) {
      var it = state.items[k];
      if (!it || it.status !== 'queued') return;
      if (!keepForTerm(it.term, studentStage, keepPrev)) n += 1;
    });
    return n;
  }
  /* 학기별 현황 — [{stage, label, rank, total, queued, cleared, archived, dueNow}] */
  function byTerm(state, studentStage, keepPrev) {
    state = norm(state);
    var map = {}, out = [], S = sessionOf();
    Object.keys(state.items).forEach(function (k) {
      var it = state.items[k];
      var p = stageParts(it.term);
      var sk = p ? p.stage : '';
      var row = map[sk];
      if (!row) {
        row = map[sk] = { stage: sk, label: sk || '학기 미정', rank: p ? p.rank : 9999,
                          total: 0, queued: 0, cleared: 0, archived: 0, dueNow: 0 };
      }
      row.total += 1;
      if (it.status === 'cleared') row.cleared += 1;
      else {
        row.queued += 1;
        if (!keepForTerm(it.term, studentStage, keepPrev)) row.archived += 1;
        else if (isDue(it, S)) row.dueNow += 1;
      }
    });
    Object.keys(map).forEach(function (k) { out.push(map[k]); });
    out.sort(function (a, b) { return a.rank - b.rank; });
    return out;
  }
  function summary(state) {
    state = norm(state);
    var s = { total: 0, queued: 0, cleared: 0, wrongs: 0, dueNow: 0 };
    var S = sessionOf();
    Object.keys(state.items).forEach(function (k) {
      var it = state.items[k];
      s.total += 1;
      s.wrongs += it.wrongs || 0;
      if (it.status === 'cleared') s.cleared += 1;
      else {
        s.queued += 1;
        if (isDue(it, S)) s.dueNow += 1;
      }
    });
    return s;
  }
  /* 기존 학습기록(오답)에서 큐를 한 번만 채운다 — 기능을 켜기 전에 틀린 문항도 복습에 나오게 */
  function seedFromAttempts(state, attempts, termOf) {
    state = norm(state);
    if (state.seeded) return state;
    (attempts || []).forEach(function (a) {
      if (!a || a.is_correct) return;
      var kind = kindOf(a.kind);
      if (!kind) return;
      var unitId = String(a.course_id || '');
      var itemId = String(a.item_id || '');
      if (!unitId || !itemId) return;
      var k = key(unitId, kind, itemId);
      if (state.items[k]) return;
      var at = ts(a.created_at) || Date.now();
      state.items[k] = {
        unitId: unitId, itemId: itemId, kind: kind,
        term: termOf ? termOf(unitId) : '', title: '', cat: unitCat(unitId) || '',
        cycle: normCycle(null, kind), twins: undefined,
        streak: 0, passes: 0, wrongs: 1, asks: 1, status: 'queued',
        nextSlot: 'main', lastSlot: '', lastSessionNo: null, nextSessionNo: 0,
        createdAt: iso(at), lastAt: iso(at), dueAt: iso(at), lastOk: false, clearedAt: null, cleared: []
      };
    });
    state.seeded = true;
    state.updatedAt = iso(Date.now());
    return state;
  }
  /* 학습기록 kind → 복습 문항 종류. 되묻기·쌍둥이·관련 OX 같은 하위 단계는 그 문항 자체가 아니다. */
  function kindOf(k) {
    k = String(k || '');
    if (k === 'blank') return 'blank';
    if (k === 'ox') return 'ox';
    if (k === 'mc') return 'mc';
    if (k === 'essay') return 'essay';
    return '';
  }
  /* 학습 채점 사건 하나가 큐의 어느 문항 · 어느 슬롯인가
       본문제(blank·ox·mc·essay) → 슬롯 main / 쌍둥이(twin·twin2·twin3, item_id '…-twin'·'…-twin2') → twin1·twin2·twin3 */
  function eventRef(unit, ev) {
    if (!unit || !ev) return null;
    var k = String(ev.kind || ''), id = String(ev.item_id || '');
    if (k === 'twin') {
      var m = id.match(/^(.*)-twin(\d*)$/);
      if (!m) return null;
      var n = Number(m[2] || 1) || 1;
      var main = itemOf(unit, 'mc', m[1]);
      if (!main) return null;
      return { kind: 'mc', itemId: m[1], slot: 'twin' + n, item: main };
    }
    var kk = kindOf(k);
    if (!kk) return null;
    var it = itemOf(unit, kk, id);
    if (!it) return null;
    return { kind: kk, itemId: id, slot: 'main', item: it };
  }
  /* 단원 안에서 그 문항을 찾는다 */
  function itemOf(unit, kind, itemId) {
    if (!unit) return null;
    var list = unit[kind === 'blank' ? 'blanks' : (kind === 'ox' ? 'ox' : (kind === 'mc' ? 'mc' : 'essay'))] || [];
    for (var i = 0; i < list.length; i++) if (String(list[i].id) === String(itemId)) return list[i];
    return null;
  }
  /* 화면에 보일 문항 이름 — 긴 지문은 잘라 쓴다 */
  function itemName(it, kind) {
    if (!it) return '';
    var t = kind === 'essay' ? it.prompt : (kind === 'ox' ? it.text : (kind === 'mc' ? it.stem : it.text));
    t = String(t || '').replace(/@@/g, '（　）').replace(/\s+/g, ' ').trim();
    return t.length > 60 ? t.slice(0, 60) + '…' : t;
  }

  /* ==================================================================
     폰 전체 화면 복습 · 테스트 UI
     openSession({ title, subtitle, mode:'review'|'final', items, onAnswer(it, ok), onDone(res), onSkip(res), brand })
     items = [{ unitId, unitTitle, kind, item, term, slot }]
       kind = blank | ox | mc | essay | multi | fill
     ================================================================== */
  var CSS_ID = 'rvStyle';
  function injectCss() {
    if (document.getElementById(CSS_ID)) return;
    var st = document.createElement('style');
    st.id = CSS_ID;
    st.textContent = [
      '.rv-wrap{position:fixed;inset:0;z-index:9000;background:#FFFDFB;display:flex;flex-direction:column;',
      'font-family:inherit;color:#1F2430}',
      '.rv-head{padding:14px 16px 10px;border-bottom:1px solid #EFE8DF;background:#fff;flex:0 0 auto}',
      '.rv-title{font-size:20px;font-weight:800;letter-spacing:-.3px}',
      '.rv-sub{font-size:13px;color:#7B8494;margin-top:3px}',
      '.rv-prog{display:flex;align-items:center;gap:8px;margin-top:10px}',
      '.rv-prog .bar{flex:1;height:8px;border-radius:8px;background:#F1ECE5;overflow:hidden}',
      '.rv-prog .bar i{display:block;height:100%;background:#E07A5F;border-radius:8px;transition:width .2s}',
      '.rv-prog .no{font-size:13px;font-weight:700;color:#A85A33}',
      '.rv-body{flex:1 1 auto;overflow:auto;-webkit-overflow-scrolling:touch;padding:16px 16px 24px}',
      '.rv-chip{display:inline-block;font-size:12px;font-weight:700;color:#A85A33;background:#FDEBDD;',
      'border-radius:8px;padding:4px 8px;margin:0 6px 8px 0}',
      '.rv-chip.k{color:#2F6E5B;background:#E4F4EE}',
      '.rv-chip.t{color:#2C4A6B;background:#E3EEFB}',
      '.rv-q{font-size:21px;line-height:1.55;font-weight:700;letter-spacing:-.2px;margin:6px 0 16px;word-break:keep-all}',
      '.rv-q .bk{display:inline-block;min-width:76px;border-bottom:3px solid #E07A5F;text-align:center;color:#A85A33}',
      '.rv-opt{display:block;width:100%;text-align:left;font-size:18px;line-height:1.45;padding:14px 14px;margin:0 0 10px;',
      'border:1.5px solid #E6DED3;background:#fff;border-radius:14px;color:#1F2430;font-weight:600}',
      '.rv-opt:active{background:#FBF5EF}',
      '.rv-opt.pick{border-color:#E07A5F;background:#FDF1EA}',
      '.rv-opt.ok{border-color:#2F9E77;background:#E9F8F1}',
      '.rv-opt.bad{border-color:#D64545;background:#FDECEC}',
      '.rv-opt[disabled]{opacity:.92}',
      '.rv-ox{display:flex;gap:14px;margin:6px 0 16px}',
      '.rv-ox button{flex:1;font-size:34px;font-weight:900;padding:22px 0;border-radius:18px;border:2px solid #E6DED3;background:#fff;color:#1F2430}',
      '.rv-ox button.o{border-color:#BFE6D8;color:#1F7A5A}',
      '.rv-ox button.x{border-color:#F3C9C9;color:#C0392B}',
      '.rv-ox button[disabled]{opacity:.9}',
      '.rv-ox button.ok{background:#E9F8F1;border-color:#2F9E77}',
      '.rv-ox button.bad{background:#FDECEC;border-color:#D64545}',
      '.rv-ta{width:100%;min-height:120px;font-size:17px;line-height:1.5;padding:12px;border:1.5px solid #E6DED3;',
      'border-radius:14px;background:#fff;font-family:inherit}',
      '.rv-cond{font-size:14px;color:#5C6577;background:#F7F3ED;border-radius:12px;padding:10px 12px;margin:0 0 10px;line-height:1.5}',
      '.rv-fill{font-size:18px;line-height:2.1;color:#1F2430;background:#fff;border:1.5px solid #E6DED3;border-radius:14px;padding:12px}',
      '.rv-cell{font-size:17px;padding:4px 8px;margin:0 2px;border:1.5px solid #D9CFC2;border-radius:8px;background:#FFFDF9;font-family:inherit;color:#1F2430;text-align:center}',
      '.rv-cell.ok{border-color:#2F9E77;background:#E9F8F1}',
      '.rv-cell.bad{border-color:#D64545;background:#FDECEC}',
      '.rv-go{width:100%;font-size:18px;font-weight:800;padding:15px;border:none;border-radius:16px;background:#E07A5F;color:#fff;margin-top:10px}',
      '.rv-fb{margin-top:14px;border-radius:16px;padding:14px;border:1.5px solid #E6DED3;background:#fff}',
      '.rv-fb.ok{border-color:#BFE6D8;background:#F2FBF7}',
      '.rv-fb.bad{border-color:#F3C9C9;background:#FFF6F6}',
      '.rv-fb h4{font-size:18px;margin:0 0 6px}',
      '.rv-fb .ans{font-size:18px;font-weight:800;color:#1F2430;margin:4px 0 8px}',
      '.rv-fb p{font-size:16px;line-height:1.6;color:#3A4252;margin:0 0 6px}',
      '.rv-fb .tip{font-size:15px;color:#8A5A2B;background:#FFF6E5;border-radius:10px;padding:8px 10px;margin-top:6px}',
      '.rv-fb .model{font-size:15px;line-height:1.6;color:#2C4A6B;background:#F1F7FD;border-radius:10px;padding:10px;margin-top:8px}',
      '.rv-kw{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}',
      '.rv-kw span{font-size:14px;font-weight:700;padding:4px 9px;border-radius:999px;background:#EEF1F5;color:#5C6577}',
      '.rv-kw span.hit{background:#E4F4EE;color:#1F7A5A}',
      '.rv-kw span.miss{background:#FDECEC;color:#B23B3B}',
      '.rv-foot{flex:0 0 auto;display:flex;gap:10px;padding:12px 16px calc(12px + env(safe-area-inset-bottom));',
      'border-top:1px solid #EFE8DF;background:#fff}',
      '.rv-foot button{flex:1;font-size:18px;font-weight:800;padding:15px 10px;border-radius:16px;border:none}',
      '.rv-foot .skip{flex:0 0 116px;background:#F1ECE5;color:#5C6577}',
      '.rv-foot .next{background:#E07A5F;color:#fff}',
      '.rv-foot .next[disabled]{opacity:.45}',
      '.rv-done{text-align:center;padding:30px 10px}',
      '.rv-done .big{font-size:44px;font-weight:900;color:#E07A5F;letter-spacing:-1px}',
      '.rv-done p{font-size:17px;color:#5C6577;margin:8px 0 0;line-height:1.6}'
    ].join('');
    document.head.appendChild(st);
  }

  var uid = 0;
  function openSession(opts) {
    opts = opts || {};
    var items = (opts.items || []).slice();
    var brand = opts.brand || '국어끝판왕';
    var mode = opts.mode === 'final' ? 'final' : 'review';
    var st = { idx: 0, ok: 0, done: 0, startedAt: Date.now(), answered: {} };
    if (!items.length) {
      if (opts.onDone) opts.onDone({ correct: 0, total: 0, skipped: true, empty: true });
      return null;
    }
    injectCss();
    var host = document.createElement('div');
    host.className = 'rv-wrap';
    host.id = 'rvOverlay';
    var n = (++uid);
    host.setAttribute('data-rv', String(n));
    document.body.appendChild(host);

    function close() {
      if (host && host.parentNode) host.parentNode.removeChild(host);
      if (document.body && document.body.style) document.body.style.overflow = '';
    }
    function res(skipped) {
      return { correct: st.ok, total: st.done, skipped: !!skipped, left: items.length - st.done };
    }
    function doneRes(skipped) { close(); if (opts.onDone) opts.onDone(res(skipped)); }
    function skip() { close(); if (opts.onSkip) opts.onSkip(res(true)); else if (opts.onDone) opts.onDone(res(true)); }

    function head() {
      var total = items.length, at = Math.min(st.idx + 1, total);
      var pct = Math.round(st.done / total * 100);
      return '<div class="rv-head">' +
        '<div class="rv-title">' + esc(opts.title || (mode === 'final' ? '🎯 마무리 오답 테스트' : '🔁 오늘의 누적 오답 복습')) + '</div>' +
        '<div class="rv-sub">' + esc(opts.subtitle || brand) + '</div>' +
        '<div class="rv-prog"><div class="bar"><i style="width:' + pct + '%"></i></div>' +
        '<span class="no">' + (st.done >= total ? total : at) + ' / ' + total + '</span></div></div>';
    }
    function foot() {
      if (st.done >= items.length) {
        return '<div class="rv-foot"><button type="button" class="next" data-rvdone="1">' +
          (mode === 'final' ? '결과 보기' : '오늘 학습 시작') + '</button></div>';
      }
      return '<div class="rv-foot">' +
        '<button type="button" class="skip" data-rvskip="1">' + (mode === 'final' ? '그만 보기' : '건너뛰기') + '</button>' +
        '<button type="button" class="next" data-rvnext="1" disabled>' +
        (st.idx + 1 >= items.length ? '결과 보기' : '다음 문항') + '</button></div>';
    }
    function render() {
      host.innerHTML = head() + '<div class="rv-body">' + body() + '</div>' + foot();
      bind();
      var b = host.querySelector('.rv-body');
      if (b && b.scrollTop) b.scrollTop = 0;
    }
    function body() {
      if (st.done >= items.length) {
        var pct = Math.round(st.ok / Math.max(1, st.done) * 100);
        return '<div class="rv-done"><div class="big">' + st.ok + ' / ' + st.done + '</div>' +
          '<p>정답률 ' + pct + '% · ' + (mode === 'final' ? '오늘 틀린 문항을 한 번 더 확인했어요.' : '오늘의 누적 오답 복습을 마쳤어요.') + '</p>' +
          '<p class="small">' + (mode === 'final' ? '학습 결과 화면으로 넘어갑니다.' : '이제 오늘 배울 단원으로 들어갑니다.') + '</p></div>';
      }
      var cur = items[st.idx] || {};
      var it = cur.item || {};
      var ans = st.answered[st.idx];
      var html = '<span class="rv-chip">' + esc(cur.unitTitle || cur.unitId || '') + '</span>' +
        '<span class="rv-chip k">' + esc(KINDS[cur.kind] || cur.kind || '문항') + '</span>';
      if (cur.slot && cur.slot !== 'main') html += '<span class="rv-chip t">' + esc(SLOT_NAME[cur.slot] || cur.slot) + '</span>';
      if (cur.term) html += '<span class="rv-chip">' + esc(stageLabel(cur.term)) + '</span>';
      if (cur.kind === 'blank') html += blankHtml(cur, it, ans);
      else if (cur.kind === 'ox') html += oxHtml(cur, it, ans);
      else if (cur.kind === 'mc') html += mcHtml(cur, it, ans);
      else if (cur.kind === 'multi') html += multiHtml(cur, it, ans);
      else if (cur.kind === 'fill') html += fillHtml(cur, it, ans);
      else if (cur.kind === 'essay') html += essayHtml(cur, it, ans);
      else html += '<p>이 문항은 복습 화면에서 보여 줄 수 없습니다.</p>';
      if (ans && ans.graded) html += fbHtml(cur, it, ans);
      return html;
    }

    /* ---------- 문항별 화면 ---------- */
    function blankHtml(cur, it, ans) {
      var text = String(it.text || '');
      var parts = text.split('@@');
      var q = '';
      for (var i = 0; i < parts.length; i++) {
        q += esc(parts[i]);
        if (i < parts.length - 1) q += '<span class="bk" id="rvBlank">' + (ans && ans.pick ? esc(ans.pick) : '　　') + '</span>';
      }
      var opts = (it.choices || []).slice();
      opts.push(it.answer);
      opts = shuffle(opts);
      var html = '<div class="rv-q">' + q + '</div>';
      html += opts.map(function (o, i) {
        var cls = 'rv-opt';
        if (ans) {
          if (norm2(o) === norm2(it.answer)) cls += ' ok';
          else if (ans.pick && norm2(o) === norm2(ans.pick)) cls += ' bad';
        }
        return '<button type="button" class="' + cls + '" data-rvblank="' + esc(o) + '"' + (ans ? ' disabled' : '') + '>' +
          (i + 1) + '. ' + esc(o) + '</button>';
      }).join('');
      return html;
    }
    function oxHtml(cur, it, ans) {
      var html = '<div class="rv-q">' + esc(it.text || '') + '</div><div class="rv-ox">';
      var ocls = 'o', xcls = 'x';
      if (ans) {
        if (it.answer) ocls += ' ok'; else xcls += ' ok';
        if (ans.pick === true && !ans.ok) ocls += ' bad';
        if (ans.pick === false && !ans.ok) xcls += ' bad';
      }
      html += '<button type="button" class="' + ocls + '" data-rvox="1"' + (ans ? ' disabled' : '') + '>O</button>';
      html += '<button type="button" class="' + xcls + '" data-rvox="0"' + (ans ? ' disabled' : '') + '>X</button></div>';
      return html;
    }
    function mcHtml(cur, it, ans) {
      var list = it.choices || [];
      var html = '<div class="rv-q">' + esc(it.stem || '') + '</div>';
      html += list.map(function (c, i) {
        var cls = 'rv-opt';
        if (ans) {
          if (i === Number(it.answerIndex)) cls += ' ok';
          else if (ans.pick === i) cls += ' bad';
        }
        return '<button type="button" class="' + cls + '" data-rvmc="' + i + '"' + (ans ? ' disabled' : '') + '>' +
          '<b>' + (i + 1) + '</b>. ' + esc(c) + '</button>';
      }).join('');
      return html;
    }
    /* 보기 고르기(복수 선택) — 쌍둥이·본문제 중 fmt 'multi' */
    function multiHtml(cur, it, ans) {
      var list = it.items || [];
      var sel = (ans && ans.pick && ans.pick.length) ? ans.pick.map(Number) : [];
      var want = (it.multi || []).map(Number);
      var html = '<div class="rv-q">' + esc(it.stem || '') + '</div>';
      html += list.map(function (x, i) {
        var cls = 'rv-opt';
        if (ans) {
          if (want.indexOf(i) >= 0) cls += ' ok';
          else if (sel.indexOf(i) >= 0) cls += ' bad';
        } else if (sel.indexOf(i) >= 0) cls += ' pick';
        return '<button type="button" class="' + cls + '" data-rvmulti="' + i + '"' + (ans ? ' disabled' : '') + '>' +
          esc(x.label || '') + '. ' + esc(x.text || '') + '</button>';
      }).join('');
      if (!ans) html += '<button type="button" class="rv-go" id="rvMultiGo">확인</button>';
      return html;
    }
    /* 빈칸 완성 — 모범답안에서 뚫어 놓은 낱말(blanks)을 채운다 (fmt 'essay' 쌍둥이·본문제) */
    function fillCellHtml(i, hint, val, ans) {
      var cls = 'rv-cell' + (ans ? (ans.cellOk && ans.cellOk[i] ? ' ok' : ' bad') : '');
      var w = Math.max(70, Math.min(240, String(hint || '').length * 22 + 26));
      return '<input type="text" class="' + cls + '" data-rvfill="' + i + '" value="' + esc(val || '') + '" ' +
        'style="width:' + w + 'px" aria-label="빈칸 ' + (i + 1) + '" autocomplete="off" spellcheck="false"' +
        (ans ? ' disabled' : '') + '>';
    }
    function fillHtml(cur, it, ans) {
      var blanks = it.blanks || [];
      var model = String(it.model || '');
      var spans = [], used = [];
      for (var i = 0; i < blanks.length; i++) {
        var word = String(blanks[i]);
        var from = 0, pos = -1;
        while (from <= model.length) {
          pos = model.indexOf(word, from);
          if (pos < 0) break;
          var clash = false;
          for (var u = 0; u < used.length; u++) if (pos < used[u][1] && pos + word.length > used[u][0]) { clash = true; break; }
          if (!clash) break;
          from = pos + 1;
        }
        if (pos >= 0) { used.push([pos, pos + word.length]); spans.push({ s: pos, e: pos + word.length, i: i }); }
        else spans.push({ s: -1, i: i });
      }
      var found = spans.filter(function (x) { return x.s >= 0; }).sort(function (a, b) { return a.s - b.s; });
      var vals = (ans && ans.pick) || [];
      var html = '<div class="rv-q">' + esc(it.stem || '') + '</div>';
      html += '<div class="rv-cond"><b>모범답안의 빈칸</b>을 채워 보세요.</div>';
      var bodyHtml = '', cur2 = 0;
      found.forEach(function (sp) {
        bodyHtml += esc(model.slice(cur2, sp.s)) + fillCellHtml(sp.i, blanks[sp.i], vals[sp.i], ans);
        cur2 = sp.e;
      });
      bodyHtml += esc(model.slice(cur2));
      spans.filter(function (x) { return x.s < 0; }).forEach(function (sp) {
        bodyHtml += '<div style="margin-top:6px;padding-left:8px">' + fillCellHtml(sp.i, blanks[sp.i], vals[sp.i], ans) + '</div>';
      });
      html += '<div class="rv-fill">' + bodyHtml + '</div>';
      if (!ans) html += '<button type="button" class="rv-go" id="rvFillGo">채점하기</button>';
      return html;
    }
    /* 🎤 마이크 닮은 소리 보정(js/ko-mic-fuzzy.js) — 서술형 핵심어만 문장 속에서 보정한다 */
    function rvKoKeywordsAttr(keywords) {
      var list = [];
      (keywords || []).forEach(function (k) {
        if (k && typeof k === 'object') {
          if (k.k) list.push(String(k.k));
          (k.aliases || []).forEach(function (a) { if (a) list.push(String(a)); });
        } else if (k) list.push(String(k));
      });
      return list.length ? ' data-ko-keywords="' + esc(JSON.stringify(list)) + '"' : '';
    }
    function essayHtml(cur, it, ans) {
      var html = '<div class="rv-q">' + esc(it.prompt || '') + '</div>';
      if (it.conditions && it.conditions.length) {
        html += '<div class="rv-cond"><b>조건</b><br>' + it.conditions.map(function (c) { return '· ' + esc(c); }).join('<br>') + '</div>';
      }
      html += '<textarea class="rv-ta" id="rvEssay" placeholder="답 쓰기"' + rvKoKeywordsAttr(it.keywords) + (ans ? ' disabled' : '') + '>' +
        esc(ans && ans.text ? ans.text : '') + '</textarea>';
      if (!ans) html += '<div style="margin-top:10px"><button type="button" class="rv-foot-next btn" id="rvGrade" ' +
        'style="width:100%;font-size:18px;font-weight:800;padding:15px;border:none;border-radius:16px;background:#E07A5F;color:#fff">채점하기</button></div>';
      return html;
    }
    function fbHtml(cur, it, ans) {
      var html = '<div class="rv-fb ' + (ans.ok ? 'ok' : 'bad') + '">';
      html += '<h4>' + (ans.ok ? '⭕ 정답!' : '❌ 오답') + (ans.skipped ? ' · 넘어감' : '') + '</h4>';
      var answer = '';
      if (cur.kind === 'blank') answer = it.answer;
      else if (cur.kind === 'ox') answer = it.answer ? 'O' : 'X';
      else if (cur.kind === 'mc') answer = (Number(it.answerIndex) + 1) + '번 ' + String((it.choices || [])[it.answerIndex] || '');
      else if (cur.kind === 'multi') answer = (it.items || []).filter(function (x, i) { return (it.multi || []).indexOf(i) >= 0; }).map(function (x) { return x.label; }).join(', ');
      else if (cur.kind === 'fill') answer = (it.blanks || []).join(' / ');
      if (answer) html += '<div class="ans">정답 · ' + esc(answer) + '</div>';
      var why = cur.kind === 'essay' ? '' : (it.sol || it.why || '');
      if (why) html += '<p>' + esc(why).replace(/\n/g, '<br>') + '</p>';
      if (it.tip) html += '<div class="tip">💡 ' + esc(it.tip) + '</div>';
      if (cur.kind === 'fill' && it.model) html += '<div class="model"><b>모범답안</b><br>' + esc(it.model) + '</div>';
      if (cur.kind === 'essay') {
        if (ans.matched && ans.matched.length) html += '<div class="rv-kw">' + ans.matched.map(function (k) { return '<span class="hit">' + esc(k) + '</span>'; }).join('') + '</div>';
        if (ans.missing && ans.missing.length) html += '<div class="rv-kw">' + ans.missing.map(function (k) { return '<span class="miss">' + esc(k.k || k) + '</span>'; }).join('') + '</div>';
        if (it.model) html += '<div class="model"><b>모범답안</b><br>' + esc(it.model) + '</div>';
      }
      html += '</div>';
      return html;
    }

    /* ---------- 채점 ---------- */
    function grade(cur, it, pick, text) {
      var ok = false, matched = [], missing = [], cellOk = null;
      if (cur.kind === 'blank') ok = sameAnswer(pick, it.answer, it.accept);
      else if (cur.kind === 'ox') ok = (pick === true) === (it.answer === true);
      else if (cur.kind === 'mc') ok = Number(pick) === Number(it.answerIndex);
      else if (cur.kind === 'multi') {
        var want = (it.multi || []).map(Number).sort(function (a, b) { return a - b; });
        var got = (Array.isArray(pick) ? pick : []).map(Number).sort(function (a, b) { return a - b; });
        ok = want.length > 0 && got.length === want.length && got.join(',') === want.join(',');
      } else if (cur.kind === 'fill') {
        var bs = it.blanks || [], vals = Array.isArray(pick) ? pick : [];
        cellOk = bs.map(function (b, i) { return cellMatch(vals[i], b); });
        ok = bs.length > 0 && cellOk.every(function (x) { return x === true; });
      } else if (cur.kind === 'essay') {
        var body = String(text || '').trim();
        var keys = it.keywords || [];
        keys.forEach(function (k) {
          if (hasKeyword(body, k.k, k.aliases)) matched.push(k.k); else missing.push(k);
        });
        var lenOk = body.length >= (Number(it.minLength) || 20);
        ok = missing.length === 0 && lenOk;
      }
      var ans = { pick: pick, text: text || '', ok: ok, graded: true, matched: matched, missing: missing };
      if (cellOk) ans.cellOk = cellOk;
      st.answered[st.idx] = ans;
      st.ok += ok ? 1 : 0;
      st.done += 1;
      if (opts.onAnswer) { try { opts.onAnswer(cur, ok); } catch (e) {} }
      render();
    }
    function next() {
      if (st.done >= items.length) { doneRes(false); return; }
      st.idx += 1;
      render();
    }
    function bind() {
      var b;
      if ((b = host.querySelector('[data-rvskip]'))) b.addEventListener('click', skip);
      if ((b = host.querySelector('[data-rvnext]'))) b.addEventListener('click', next);
      if ((b = host.querySelector('[data-rvdone]'))) b.addEventListener('click', function () { doneRes(false); });
      var cur = items[st.idx] || {};
      var it = cur.item || {};
      var ans = st.answered[st.idx];
      if (!ans) {
        if (cur.kind === 'blank') {
          host.querySelectorAll('[data-rvblank]').forEach(function (n) {
            n.addEventListener('click', function () { grade(cur, it, n.getAttribute('data-rvblank'), ''); });
          });
        } else if (cur.kind === 'ox') {
          host.querySelectorAll('[data-rvox]').forEach(function (n) {
            n.addEventListener('click', function () { grade(cur, it, n.getAttribute('data-rvox') === '1', ''); });
          });
        } else if (cur.kind === 'mc') {
          host.querySelectorAll('[data-rvmc]').forEach(function (n) {
            n.addEventListener('click', function () { grade(cur, it, Number(n.getAttribute('data-rvmc')), ''); });
          });
        } else if (cur.kind === 'multi') {
          host.querySelectorAll('[data-rvmulti]').forEach(function (n) {
            n.addEventListener('click', function () {
              if (n.className.indexOf('pick') >= 0) n.className = String(n.className).replace(/\s*pick/g, '');
              else n.className = String(n.className) + ' pick';
            });
          });
          var mg = host.querySelector('#rvMultiGo');
          if (mg) mg.addEventListener('click', function () {
            var pick = [];
            host.querySelectorAll('[data-rvmulti].pick').forEach(function (n) { pick.push(Number(n.getAttribute('data-rvmulti'))); });
            if (!pick.length) return;
            grade(cur, it, pick, '');
          });
        } else if (cur.kind === 'fill') {
          var fg = host.querySelector('#rvFillGo');
          if (fg) fg.addEventListener('click', function () {
            var vals = [];
            host.querySelectorAll('[data-rvfill]').forEach(function (n) { vals[Number(n.getAttribute('data-rvfill'))] = String(n.value || ''); });
            grade(cur, it, vals, '');
          });
        } else if (cur.kind === 'essay') {
          var g = host.querySelector('#rvGrade');
          if (g) g.addEventListener('click', function () {
            var ta = host.querySelector('#rvEssay');
            grade(cur, it, '', ta ? String(ta.value || '') : '');
          });
        }
      } else if (st.done < items.length) {
        var nx = host.querySelector('[data-rvnext]');
        if (nx) nx.removeAttribute('disabled');
      } else {
        var nx2 = host.querySelector('[data-rvnext]');
        if (nx2) nx2.removeAttribute('disabled');
      }
    }
    render();
    return { close: close, state: function () { return { idx: st.idx, done: st.done, ok: st.ok, total: items.length }; } };
  }

  /* ---------- 작은 도구 ---------- */
  function norm2(s) {
    return String(s === null || s === undefined ? '' : s).toLowerCase()
      .replace(/[\s\u00a0]+/g, '').replace(/[.,!?~'"`·ㆍ:;()[\]{}<>]/g, '');
  }
  function sameAnswer(input, answer, accept) {
    var v = norm2(input);
    if (!v) return false;
    var list = [answer].concat(accept || []);
    for (var i = 0; i < list.length; i++) if (v === norm2(list[i])) return true;
    return false;
  }
  /* 빈칸 완성 채점 — lesson.blankMatch 와 같은 규칙(공백·문장부호 무시, 네 글자 이상 답은 포함 허용) */
  function normAns(v) {
    return String(v === undefined || v === null ? '' : v)
      .replace(/[\s\u00a0]+/g, '').replace(/[()[\]{}（）·,.;:'"”’~…!?]/g, '').trim();
  }
  function cellMatch(said, answer) {
    var a = normAns(said), w = normAns(answer);
    if (!a || !w) return false;
    if (a === w) return true;
    return w.length >= 4 && a.indexOf(w) >= 0;
  }
  function hasKeyword(text, keyword, aliases) {
    var body = norm2(text);
    var list = [keyword].concat(aliases || []);
    for (var i = 0; i < list.length; i++) {
      var k = norm2(list[i]);
      if (k && body.indexOf(k) >= 0) return true;
    }
    return false;
  }
  function shuffle(arr) {
    var a = arr.filter(function (x, i, self) { return x !== undefined && x !== null && self.indexOf(x) === i; });
    var seed = 7;
    for (var i = a.length - 1; i > 0; i--) {
      seed = (seed * 9301 + 49297) % 233280;
      var j = Math.floor(seed / 233280 * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  return {
    V: V, CLEAR_STREAK: CLEAR_STREAK, MAX_FINAL: MAX_FINAL, LIMIT: LIMIT, SLOTS: SLOTS, SLOT_NAME: SLOT_NAME,
    KINDS: KINDS, KORDS: KORDS,
    GAP_WORKBOOK: GAP_WORKBOOK, GAP_TEXTBOOK: GAP_TEXTBOOK, CAT_GAP: CAT_GAP, gapOf: gapOf, nextGap: nextGap,
    CAT_NAMES: CAT_NAMES, DEFAULT_TARGETS: DEFAULT_TARGETS, targetsOf: targetsOf, unitCat: unitCat,
    targetAllowed: targetAllowed,
    empty: empty, norm: norm, key: key, parseKey: parseKey,
    sessionOf: sessionOf, curSession: curSession,
    twinsOf: twinsOf, twinAt: twinAt, cycleFromTwins: cycleFromTwins, afterSlot: afterSlot,
    fmtOf: fmtOf, slotQuestion: slotQuestion, attachTwins: attachTwins, ensureCycle: ensureCycle,
    observe: observe, answer: answer, due: due, finalPick: finalPick, isDue: isDue,
    archived: archived, byTerm: byTerm, summary: summary,
    seedFromAttempts: seedFromAttempts, kindOf: kindOf, eventRef: eventRef, itemOf: itemOf, itemName: itemName,
    stageParts: stageParts, stageLabel: stageLabel, gradeRank: gradeRank, termOfUnit: termOfUnit,
    keepForTerm: keepForTerm, dayKey: dayKey, openSession: openSession
  };
})();

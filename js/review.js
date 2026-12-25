/* 국어끝판왕 🔁 누적오답 — 수업 시작 복습 · 마칠 때 마무리 오답 테스트 · 이전 학기 오답 자동 보관
   (2026-12-07 사용자 지시 #33624 · #33660 1번 확정 · #34055 학기별 보관)

   ┌ 수업 시작 누적오답 ─ 하루 한 번, 그날 처음 단원을 열 때 망각곡선(1·3·7·14일) 복습 예정 문항을
   │                      **개수 제한 없이 전부** 먼저 풀고 오늘 학습으로 들어간다. 대상이 없으면 바로 학습.
   │                      (2026-12-07 원장님 지시 #34370 — 30일 단계 없이 최소 네 번, 20개 상한 없음)
   ├ 마칠 때 마무리 오답 테스트 ─ 오늘 이 단원에서 한 번이라도 틀린 문항을 한 번 더 확인한 뒤 결과 화면.
   └ 이전 학기 오답 자동 보관 ─ 오답마다 그 교재의 학기(중1-1 · 중2-2 · 고1-1 …)를 함께 저장하고,
                                학생의 현재 학기보다 이전 학기 오답은 기록은 남긴 채 시작 복습에서 뺀다.
                                원장님이 학생별로 '이전 학기 오답 이어 풀기'를 켜면 함께 낸다(기본 OFF).
   화면(DOM)과 저장소에 기대지 않는 순수 로직 + 폰 전체 화면 복습 UI. */
window.KorReview = (function () {
  'use strict';
  var V = 1;
  /* 2026-12-07 #34370 — 1·3·7·14일 최소 네 번(30일 없음), 개수 제한 없음 */
  var INTERVALS = [1, 3, 7, 14];              /* 망각곡선 복습 간격(일) — 1회 통과 다음날, 그 뒤 3·7·14일 */
  var WRONG_GAP = 7;                           /* 누적오답에서 틀리면 그다음 주(+7일)에 한 번 더 */
  var DAY = 86400000;
  var LIMIT = 0;                               /* 0 = 제한 없음 — 오늘 복습 예정 문항 전부 */
  var KINDS = { blank: '빈칸', ox: 'OX', mc: '5지선다', essay: '서술형' };
  var KORDS = { 1: 'Ⅰ', 2: 'Ⅱ', 3: 'Ⅲ', 4: 'Ⅳ', 5: 'Ⅴ', 6: 'Ⅵ', 7: 'Ⅶ', 8: 'Ⅷ', 9: 'Ⅸ', 10: 'Ⅹ' };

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

  /* ---------- 큐 ---------- */
  function empty() { return { v: V, items: {}, seeded: false, lastStartDay: '', updatedAt: iso(Date.now()) }; }
  function norm(st) {
    if (!st || typeof st !== 'object' || !st.items || typeof st.items !== 'object') return empty();
    st.v = V;
    if (!st.lastStartDay) st.lastStartDay = '';
    return st;
  }
  function key(unitId, kind, itemId) { return String(unitId) + '|' + String(kind) + '|' + String(itemId); }
  function parseKey(k) { var p = String(k).split('|'); return { unitId: p[0], kind: p[1], itemId: p[2] }; }

  /* 채점 한 건 반영 — 처음부터 맞힌 문항은 큐에 올리지 않고, 큐에 있던 문항을 맞히면 다음 복습일을 미룬다. */
  function answer(state, rec, opts) {
    state = norm(state);
    rec = rec || {};
    opts = opts || {};
    var unitId = String(rec.unitId || ''), itemId = String(rec.itemId || ''), kind = String(rec.kind || '');
    if (!unitId || !itemId || !kind) return state;
    var k = key(unitId, kind, itemId);
    var it = state.items[k];
    var now = Date.now();
    var advance = opts.advance !== false;      /* 마무리 오답 테스트는 advance:false — 일정은 그대로 두고 기록만 */
    if (!it) {
      if (rec.ok) return state;
      it = state.items[k] = {
        unitId: unitId, itemId: itemId, kind: kind, term: rec.term || '', title: rec.title || '',
        step: 0, wrongs: 1, asks: 0, status: 'queued',
        createdAt: iso(now), lastAt: iso(now), dueAt: iso(now + INTERVALS[0] * DAY), lastOk: false
      };
      state.updatedAt = iso(now);
      return state;
    }
    it.asks = (it.asks || 0) + 1;
    it.lastAt = iso(now);
    it.lastOk = !!rec.ok;
    if (rec.term) it.term = rec.term;
    if (rec.title) it.title = rec.title;
    if (rec.ok) {
      if (advance) {
        it.step = (it.step || 0) + 1;
        if (it.step >= INTERVALS.length) {
          /* 1·3·7·14 네 번을 통과하면 클리어 — 30일 단계는 없다 */
          it.step = INTERVALS.length;
          it.status = 'cleared';
          it.dueAt = null;
        } else {
          it.status = 'queued';
          it.dueAt = iso(now + INTERVALS[it.step] * DAY);
        }
      } else if (it.status !== 'cleared') {
        it.status = 'queued';
      }
    } else {
      it.wrongs = (it.wrongs || 0) + 1;
      it.status = 'queued';
      if (!advance) {
        /* 마무리 오답 테스트의 재확인 — 일정은 그대로 두고 기록만 (이 자리에서 다시 풀어 다 맞힌다) */
      } else if (opts.review) {
        /* 2026-12-07 #34370 — 누적오답(시작 복습)에서 틀리면 그 회차는 통과로 치지 않고
           그다음 주(+7일)에 한 번 더 낸다. step 은 그대로라 네 번을 채우려면 한 회차가 더 필요하다. */
        it.dueAt = iso(now + WRONG_GAP * DAY);
      } else {
        /* 학습 중 새로 틀린 문항 — 다음 날(1일)부터 복습 */
        it.step = 0;
        it.dueAt = iso(now + INTERVALS[0] * DAY);
      }
    }
    state.updatedAt = iso(now);
    return state;
  }
  function observe(state, rec) { return answer(state, rec, { advance: true }); }

  /* 지금 복습할 문항 — 학기 보관 규칙을 지키고, 많이 틀린 것 → 오래된 것 순서로 최대 limit */
  function due(state, opts) {
    state = norm(state);
    opts = opts || {};
    var nowMs = opts.now ? Date.parse(opts.now) : Date.now();
    var studentStage = String(opts.studentStage || '');
    var keepPrev = !!opts.keepPrev;
    var limit = opts.limit === undefined ? LIMIT : Math.max(0, Number(opts.limit) || 0);
    var out = [];
    Object.keys(state.items).forEach(function (k) {
      var it = state.items[k];
      if (!it || it.status !== 'queued') return;
      if (opts.subject && String(it.unitId).indexOf(String(opts.subject) + '-') !== 0) return;
      if (!keepForTerm(it.term, studentStage, keepPrev)) return;
      var d = ts(it.dueAt);
      if (d && d > nowMs) return;
      out.push({ unitId: it.unitId, itemId: it.itemId, kind: it.kind, term: it.term || '',
                 title: it.title || '', step: it.step || 0, wrongs: it.wrongs || 0, dueAt: it.dueAt || '' });
    });
    out.sort(function (a, b) {
      if (b.wrongs !== a.wrongs) return b.wrongs - a.wrongs;
      var da = ts(a.dueAt), db = ts(b.dueAt);
      if (da !== db) return da - db;
      return String(a.itemId).localeCompare(String(b.itemId));
    });
    return limit > 0 ? out.slice(0, limit) : out;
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
    var map = {}, out = [], nowMs = Date.now();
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
        else {
          var d = ts(it.dueAt);
          if (!d || d <= nowMs) row.dueNow += 1;
        }
      }
    });
    Object.keys(map).forEach(function (k) { out.push(map[k]); });
    out.sort(function (a, b) { return a.rank - b.rank; });
    return out;
  }
  function summary(state) {
    state = norm(state);
    var s = { total: 0, queued: 0, cleared: 0, wrongs: 0, dueNow: 0 };
    var nowMs = Date.now();
    Object.keys(state.items).forEach(function (k) {
      var it = state.items[k];
      s.total += 1;
      s.wrongs += it.wrongs || 0;
      if (it.status === 'cleared') s.cleared += 1;
      else {
        s.queued += 1;
        var d = ts(it.dueAt);
        if (!d || d <= nowMs) s.dueNow += 1;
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
        term: termOf ? termOf(unitId) : '', title: '',
        step: 0, wrongs: 1, asks: 1, status: 'queued',
        createdAt: iso(at), lastAt: iso(at), dueAt: iso(at), lastOk: false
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
     items = [{ unitId, unitTitle, kind, item, term }]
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
      if (cur.term) html += '<span class="rv-chip">' + esc(stageLabel(cur.term)) + '</span>';
      if (cur.kind === 'blank') html += blankHtml(cur, it, ans);
      else if (cur.kind === 'ox') html += oxHtml(cur, it, ans);
      else if (cur.kind === 'mc') html += mcHtml(cur, it, ans);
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
      if (answer) html += '<div class="ans">정답 · ' + esc(answer) + '</div>';
      var why = cur.kind === 'essay' ? '' : (it.sol || it.why || '');
      if (why) html += '<p>' + esc(why).replace(/\n/g, '<br>') + '</p>';
      if (it.tip) html += '<div class="tip">💡 ' + esc(it.tip) + '</div>';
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
      var ok = false, matched = [], missing = [];
      if (cur.kind === 'blank') ok = sameAnswer(pick, it.answer, it.accept);
      else if (cur.kind === 'ox') ok = (pick === true) === (it.answer === true);
      else if (cur.kind === 'mc') ok = Number(pick) === Number(it.answerIndex);
      else if (cur.kind === 'essay') {
        var body = String(text || '').trim();
        var keys = it.keywords || [];
        keys.forEach(function (k) {
          if (hasKeyword(body, k.k, k.aliases)) matched.push(k.k); else missing.push(k);
        });
        var lenOk = body.length >= (Number(it.minLength) || 20);
        ok = missing.length === 0 && lenOk;
      }
      var ans = { pick: pick, text: text || '', ok: ok, graded: true, matched: matched, missing: missing };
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
    V: V, INTERVALS: INTERVALS, WRONG_GAP: WRONG_GAP, LIMIT: LIMIT, KINDS: KINDS, KORDS: KORDS,
    empty: empty, norm: norm, key: key, parseKey: parseKey,
    observe: observe, answer: answer, due: due, archived: archived, byTerm: byTerm, summary: summary,
    seedFromAttempts: seedFromAttempts, kindOf: kindOf, itemOf: itemOf, itemName: itemName,
    stageParts: stageParts, stageLabel: stageLabel, gradeRank: gradeRank, termOfUnit: termOfUnit,
    keepForTerm: keepForTerm, dayKey: dayKey, openSession: openSession
  };
})();

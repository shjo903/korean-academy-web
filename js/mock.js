/* ==========================================================================
   국어끝판왕 · 모의고사 (고1·고2·고3 124회차 · 2023~2026 학평·모평·수능 + 2013~2016·2022~2023학년도 수능 학평·모평·수능 36회차)
   --------------------------------------------------------------------------
   · 홈 메뉴 ‘교과서 → 문제집 → 모의고사’ 차례의 ‘모의고사’ 한 줄에서 들어온다.
   · 회차 목록 → 회차(문항 선택·오답률) → 풀이(지문 · 발문 · 5지선다 · 채점 ·
     해설 · EBSi 해설강의 · 쌍둥이 1·2) 흐름.
   · 데이터: data/mock_kor_g1.js (window.KOR_MOCKS) · data/mock_kor_g2.js (window.KOR_MOCKS_G2) · data/mock_kor_g3.js (window.KOR_MOCKS_G3)
     — tools/build_mock_kor.py · tools/build_mock_kor_g2.py · tools/build_mock_kor_g3.py 생성. 고2·고3은 [고2]/[고3]을 누를 때 지연 로딩.
   · 목록 위 ‘학년 [고1] [고2] [고3]’ 칸으로 학년을 고른다(2026-12-19). 고3은 화법과 작문 / 언어와 매체 선택과목별 회차.
   · 기록은 이 기기에만(localStorage 'kor.mock.v1'), 회차별 문항 결과만 담는다.
   · 회차 화면(2026-12-18 원장님 #98017·#98035·#98109):
     평소 = [전체 풀기] [▦ 문항 선택] · 선택과목(고1 공통 / 고3 화법과 작문·언어와 매체)
            · 오답률 [상/중/하] TOP [□] · [선택한 문항 풀기 (N문항)]
     ▦ 를 누르면 1~45 번호판이 펼쳐져 번호를 복수 선택/해제한다.
     오답률 상/중/하 TOP N 을 고르면 번호판에서 그 조건에 맞는 번호들이 자동으로 체크된다
     (번호판이 닫혀 있어도 내부 선택에 반영 · 번호판을 열면 체크된 상태 · 거기서 손으로
     더 빼거나 추가). EBSi 오답률 TOP15 밖(wr 없음) 문항은 더 낮은 오답률로 본다.
     · 상 N = 많이 틀린 순 N문항 · 하 N = 적게 틀린 순 N문항
     · 중 N = 오답률 내림차순 정렬에서 양끝을 반반 제외한 가운데 N문항
              (skipTop = floor((M - N) / 2) → sorted.slice(skipTop, skipTop + N))
   ========================================================================== */
(function () {
  'use strict';

  var CIRC = ['①', '②', '③', '④', '⑤'];
  var KEY = 'kor.mock.v1';

  var mocks = [];           /* 지금 학년의 회차 배열 */
  var grade = 1;            /* 지금 보는 학년: 1 = 고1, 2 = 고2, 3 = 고3 */
  var gradeData = { 1: null, 2: null, 3: null };  /* 학년별 회차 배열 (고2·고3은 [고2]/[고3]를 누를 때 내려받는다) */
  var gradeLoading = { 2: false, 3: false };
  var gradeSrc = { 2: 'data/mock_kor_g2.js?v=20270102mk2', 3: 'data/mock_kor_g3.js?v=20270102mk2' };
  var gradeVar = { 2: 'KOR_MOCKS_G2', 3: 'KOR_MOCKS_G3' };
  var view = 'list';        /* list | exam | solve */
  var exam = null;          /* 지금 연 회차 */
  var no = 1;               /* 지금 문항 번호 */
  var twinMode = 0;         /* 0 = 원문제, 1·2 = 쌍둥이 */
  var twinPick = -1;        /* 쌍둥이에서 고른 선지 */
  var rec = {};             /* { examId: { no: {pick, ok, t1:{pick,ok}, t2:{pick,ok}} } } */
  var lectOpen = '';        /* 열려 있는 해설강의 키 ('v' | 'a') */

  /* 문항 선택 + 오답률 상/중/하 TOP (2026-12-18 원장님 #98017·#98035·#98109) */
  var sel = [];             /* 번호판에 체크된 문항 번호들 */
  var rateDir = '';         /* '' | 'up'(상) | 'mid'(중) | 'down'(하) */
  var rateN = 0;            /* TOP 숫자 (0 = 오답률 필터 없음) */
  var rateSeed = null;      /* 오답률이 순위를 매길 때 기준으로 삼은 번호 묶음 */
  var rateTouched = false;  /* 오답률 적용 뒤 번호판을 손으로 고쳤는지 */
  var boardOpen = false;    /* 번호판 펼침 */
  var pool = [];            /* 지금 풀이 중인(조건에 맞는) 문항 번호들 — 풀이 순서 */
  var poolFiltered = false; /* true = 번호판 선택으로 거른 묶음 */

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  /* 글 안의 <u>…</u> 밑줄 태그만 허용한다 — 나머지 태그는 글자 그대로 안전하게 이스케이프 (2026-12-25)
     (고1 쌍둥이의 <u>인정된다</u> 가 그대로 노출되던 버그) */
  function escRich(s) {
    return esc(s).replace(/&lt;(\/?)u&gt;/g, '<$1u>');
  }
  function loadAll() { try { rec = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { rec = {}; } }
  function saveAll() { try { localStorage.setItem(KEY, JSON.stringify(rec)); } catch (e) {} }
  function recOf(e) { return rec[e.id] || (rec[e.id] = {}); }
  /* ---------------------- 1단계 렌더 개편(2026-12-25) ----------------------
     · <보기> 글상자 — ‘<보기>’ 한 줄(또는 ‘< 보 기 > 내용’으로 시작하는 줄)부터 문장 끝까지를
       테두리 상자 + ‘보기’ 라벨로 그린다.
     · (가)/(나)/(다) 묶음 상자 — 지문의 (가)/(나)/(다) 라벨 블록마다 테두리 상자.
     · [A]~[E] 묶음 표시 — 독립 줄 [A]~[E] 로 시작하는 구간에 라벨 배지 + 왼쪽 세로선. */
  var RE_BOGI = /^<\s*보\s*기\s*(\d)?\s*>(.*)$/;
  var RE_PLABEL = /^\(\s*([가-힣])\s*\)$/;
  var RE_MARK = /^(?:…{1,}|\.{2,})?\s*\[\s*([A-E])\s*\]\s*([\s\S]*)$/;
  var RE_REF_PARTICLE = /^[를는의에와과로서도만을가]/;
  function bogiStart(line) {
    var m = String(line || '').match(RE_BOGI);
    if (!m) return null;
    var rest = m[2] || '';
    if (rest && !/^\s/.test(rest) && RE_REF_PARTICLE.test(rest)) return null;   /* <보기>는 · <보기>를 … = 본문 속 참조 */
    if (rest && !/^\s/.test(rest) && /^[가-힣]/.test(rest)) return null;
    return { label: m[1] ? ('보기 ' + m[1]) : '보기', rest: rest.trim() };
  }
  function paraHtml(text) {
    var lines = String(text || '').split('\n');
    var out = [], i = 0;
    while (i < lines.length) {
      var ln = lines[i];
      if (!ln.trim()) { i++; continue; }
      var bg = bogiStart(ln);
      if (bg) {
        var inner = [];
        if (bg.rest) inner.push('<p>' + escRich(bg.rest) + '</p>');
        i++;
        while (i < lines.length && !bogiStart(lines[i])) {
          if (lines[i].trim()) inner.push('<p>' + escRich(lines[i].trim()) + '</p>');
          i++;
        }
        out.push('<div class="mk-box"><span class="mk-box-tag">' + esc(bg.label) + '</span>' + inner.join('') + '</div>');
        continue;
      }
      out.push('<p>' + escRich(ln.trim()) + '</p>');
      i++;
    }
    return out.join('');
  }
  /* 지문 — (가)/(나)/(다) 묶음 상자 안에 [A]~[E] 표시 구간 */
  function passageHtml(text) {
    var lines = String(text || '').split('\n');
    var groups = [];
    var cur = null;
    function newGroup(label) { cur = { label: label, subs: [{ mark: '', lines: [] }] }; groups.push(cur); }
    newGroup('');
    lines.forEach(function (raw) {
      var s = raw.trim();
      if (!s) return;
      var ml = s.match(RE_PLABEL);
      if (ml) { newGroup(ml[1]); return; }
      var mm = s.match(RE_MARK);
      if (mm) { cur.subs.push({ mark: mm[1], lines: (mm[2] || '').trim() ? [mm[2].trim()] : [] }); return; }
      cur.subs[cur.subs.length - 1].lines.push(s);
    });
    var html = '';
    groups.forEach(function (g) {
      var body = '';
      g.subs.forEach(function (sub) {
        var inner = sub.lines.length ? paraHtml(sub.lines.join('\n')) : '';
        if (sub.mark) body += '<div class="mk-mark"><span class="mk-mark-tag">' + esc(sub.mark) + '</span>' + inner + '</div>';
        else body += inner;
      });
      if (g.label) html += '<div class="mk-pbox"><span class="mk-pbox-tag">(' + esc(g.label) + ')</span>' + body + '</div>';
      else html += body;
    });
    return html;
  }
  function examById(id) {
    var pools = [mocks, gradeData[1], gradeData[2], gradeData[3], window.KOR_MOCKS, window.KOR_MOCKS_G2, window.KOR_MOCKS_G3];
    for (var p = 0; p < pools.length; p++) {
      var arr = pools[p] || [];
      for (var i = 0; i < arr.length; i++) if (arr[i].id === id) return arr[i];
    }
    return null;
  }
  function gradeLabel(g) { return '고' + (g === 3 ? 3 : g === 2 ? 2 : 1); }
  function scrollTop() { try { window.scrollTo(0, 0); } catch (e) {} var b = $('mkBody'); if (b && b.scrollTop) b.scrollTop = 0; }

  /* ---------------------- 선택과목 (고3 화법과 작문 / 언어와 매체) ----------------------
     고1·고2 국어는 공통(선택과목 없음) → 칸에 ‘공통’만 보인다.
     고3 국어는 선택과목별로 회차가 따로 들어오고(examId 끝이 ‘화법과 작문’ / ‘언어와 매체’),
     같은 시험의 형제 회차를 선택과목 칸에서 바로 오갈 수 있다. */
  var ELECTIVES = ['화법과 작문', '언어와 매체', '화법과 언어', '독서와 작문', '문학'];
  function electiveName(e) {
    if (!e) return '';
    if (e.elective) return String(e.elective).replace(/\s+/g, ' ').trim();
    var seg = String(e.examId || e.id || '').split('-');
    var tail = (seg.length ? seg[seg.length - 1] : '').replace(/\s+/g, ' ').trim();
    for (var i = 0; i < ELECTIVES.length; i++) if (tail.indexOf(ELECTIVES[i]) >= 0) return ELECTIVES[i];
    return '';
  }
  function electiveKey(e) { return [e.year, e.monthNo, e.examName].join('|'); }
  function electiveSiblings(e) {
    if (!e || !electiveName(e)) return [];
    var k = electiveKey(e), seen = {}, out = [];
    mocks.forEach(function (x) {
      var nm = electiveName(x);
      if (!nm || electiveKey(x) !== k || seen[nm]) return;
      seen[nm] = true; out.push(x);
    });
    return out;
  }
  function electiveHtml() {
    var nm = electiveName(exam);
    var sibs = electiveSiblings(exam);
    var h = '<div class="mk-frow mk-erow" id="mkElectRow"><span class="mk-flabel">선택과목</span>' +
      '<div class="mk-etog" id="mkElect" role="group" aria-label="선택과목">';
    if (!nm) {
      h += '<span class="mk-echip on" id="mkElectCur" aria-current="true">공통</span>';
    } else if (sibs.length > 1) {
      sibs.forEach(function (x) {
        var on = x.id === exam.id;
        h += '<button class="mk-echip mk-ebtn' + (on ? ' on' : '') + '" type="button" data-eid="' + esc(x.id) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + esc(electiveName(x)) + '</button>';
      });
    } else {
      h += '<span class="mk-echip on" id="mkElectCur" aria-current="true">' + esc(nm) + '</span>';
    }
    return h + '</div></div>';
  }

  /* ---------------------- 문항 선택 · 오답률 순서 규칙 ---------------------- */
  function normPt(v) { return Math.round(Number(v) * 10) / 10; }
  function rateActive() { return !!rateDir && rateN > 0; }
  function allNos() { return exam ? exam.questions.map(function (q) { return q.no; }) : []; }

  /* 오답률 순서 — EBSi 오답률 TOP15 밖(wr 없음) 문항은 더 낮은 오답률로 본다.
     상: 공개 문항(높은 순) → TOP15 밖(배점 낮은 순·번호 순)
     하: TOP15 밖(배점 낮은 순·번호 순) → 공개 문항(낮은 순) */
  function rankByRate(qs, dir) {
    var pub = [], out = [];
    qs.forEach(function (q) { (q.wr != null ? pub : out).push(q); });
    function tie(a, b) { return (normPt(a.points) - normPt(b.points)) || (a.no - b.no); }
    if (dir === 'up') {
      pub.sort(function (a, b) { return (b.wr - a.wr) || tie(a, b); });
      out.sort(tie);
      return pub.concat(out);
    }
    out.sort(tie);
    pub.sort(function (a, b) { return (a.wr - b.wr) || tie(a, b); });
    return out.concat(pub);
  }

  /* 오답률 내림차순 정렬(상과 같은 순서)에서 양끝을 반반 제외한 가운데 N문항.
     예: 45문항 중 중 25 → 상위 10개·하위 10개를 빼고 가운데 25개.
     skipTop = floor((M - N) / 2) → sorted.slice(skipTop, skipTop + N) */
  function pickRate(qs, dir, n) {
    var sorted = rankByRate(qs, dir === 'mid' ? 'up' : dir);
    if (dir === 'mid') {
      var m = sorted.length;
      var skip = Math.floor((m - n) / 2);
      if (skip < 0) skip = 0;
      return sorted.slice(skip, skip + n);
    }
    return sorted.slice(0, n);
  }

  /* 오답률 상/중/하 TOP N 적용 — 조건에 맞는 번호를 번호판에 자동 체크한다 */
  function applyRate() {
    if (!exam) return;
    if (!rateActive()) { rateSeed = null; return; }
    var baseNos;
    if (rateTouched || !rateSeed) baseNos = sel.length ? sel.slice() : allNos();
    else baseNos = rateSeed.slice();
    var baseQs = exam.questions.filter(function (q) { return baseNos.indexOf(q.no) >= 0; });
    sel = pickRate(baseQs, rateDir, rateN).map(function (q) { return q.no; });
    rateSeed = baseNos;
    rateTouched = false;
  }

  /* 고른 문항의 풀이 순서 — 오답률이 켜져 있으면 오답률 내림차순 순서
     (상·중: 많이 틀린 순, 하: 적게 틀린 순), 아니면 번호 순. 고른 게 없으면 회차 전체. */
  function poolNos() {
    if (!exam) return [];
    if (!sel.length) return allNos();
    if (rateActive()) return rankByRate(exam.questions.slice(), rateDir === 'down' ? 'down' : 'up').filter(function (q) { return sel.indexOf(q.no) >= 0; }).map(function (q) { return q.no; });
    return exam.questions.filter(function (q) { return sel.indexOf(q.no) >= 0; }).map(function (q) { return q.no; });
  }
  function dirWord(d) { return d === 'up' ? '많이 틀린 순' : (d === 'down' ? '적게 틀린 순' : '가운데(상·하 제외)'); }
  function resetFilter() {
    sel = []; rateDir = ''; rateN = 0; rateSeed = null; rateTouched = false; boardOpen = false; pool = []; poolFiltered = false;
  }

  /* ------------------------------ 회차 목록 ------------------------------ */
  function renderList() {
    view = 'list'; exam = null;
    var gl = gradeLabel(grade);
    var yrs = []; mocks.forEach(function (e) { if (yrs.indexOf(e.year) < 0) yrs.push(e.year); });
    yrs.sort(function (a, b) { return a - b; });
    var yrTxt = yrs.length > 1 ? (yrs[0] + '~' + yrs[yrs.length - 1]) : String(yrs[0] || '');
    setHead('국어 모의고사', gl + ' · ' + yrTxt + (grade === 3 ? ' 학평·모평·수능 ' : ' 학평 ') + mocks.length + '회차 · ' + totalQs() + '문항');
    $('mkPrev').hidden = true; $('mkNext').hidden = true; $('mkScore').hidden = true;
    var years = [];
    mocks.forEach(function (e) { if (years.indexOf(e.year) < 0) years.push(e.year); });
    years.sort(function (a, b) { return b - a; });
    var html = '<div class="mk-frow mk-grow" id="mkGradeRow"><span class="mk-flabel">학년</span>' +
      '<div class="mk-etog" id="mkGrade" role="group" aria-label="학년">' +
      [1, 2, 3].map(function (g) {
        var on = grade === g;
        return '<button class="mk-echip mk-ebtn mk-gbtn' + (on ? ' on' : '') + '" type="button" data-grade="' + g + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + gradeLabel(g) + '</button>';
      }).join('') + '</div></div>' +
      '<div class="mk-intro card"><b>📝 ' + gl + ' 국어 모의고사</b>' +
      '<span>' + (grade === 3 ? '화법과 작문 · 언어와 매체 선택과목별 회차. ' : '') + 'EBSi 해설강의 · 쌍둥이 문제 2개씩 · 오답률 TOP15 포함. 회차를 골라 전체를 풀거나, 문항 선택과 오답률 상·하 TOP으로 원하는 문항만 골라 풀 수 있어요.' +
      (mocks.some(function (e) { return e.questions && e.questions[0] && !e.questions[0].t1; }) ? ' 2013~2016·2022 학평·모평·수능은 원문 그대로(쌍둥이·오답률 없음).' : '') + '</span></div>';
    years.forEach(function (y) {
      html += '<div class="mk-year"><span>' + y + '학년도</span><i></i><em>' + mocks.filter(function (e) { return e.year === y; }).length + '회차</em></div>';
      mocks.filter(function (e) { return e.year === y; }).forEach(function (e) {
        var r = recOf(e) || {};
        var done = 0, ok = 0;
        for (var k in r) { if (r[k] && r[k].ok !== undefined) { done++; if (r[k].ok) ok++; } }
        var areas = Object.keys(e.areas || {}).map(function (a) { return a + ' ' + e.areas[a]; }).join(' · ');
        var enm = electiveName(e);
        html += '<button class="mrow mk-row" type="button" data-exam="' + esc(e.id) + '">' +
          '<span class="ic">' + esc(e.month) + '</span>' +
          '<span class="mt"><b>' + esc(e.examName) + (enm ? ' · ' + esc(enm) : '') + '</b>' +
          '<span class="md">' + e.count + '문항 · ' + esc(areas) + (done ? ' · 풀이 ' + done + '/' + e.count + ' (정답 ' + ok + ')' : '') + '</span></span>' +
          (done ? '<span class="mk-badge">' + Math.round(ok / e.count * 100) + '%</span>' : '<span class="mk-go">→</span>') +
          '</button>';
      });
    });
    $('mkBody').innerHTML = html;
    Array.prototype.forEach.call($('mkBody').querySelectorAll('[data-exam]'), function (b) {
      b.addEventListener('click', function () { openExam(b.getAttribute('data-exam')); });
    });
    Array.prototype.forEach.call($('mkBody').querySelectorAll('#mkGrade [data-grade]'), function (b) {
      b.addEventListener('click', function () {
        var g = Number(b.getAttribute('data-grade'));
        if (g !== grade) switchGrade(g);
      });
    });
    $('mkBar').hidden = true;
    scrollTop();
  }

  /* 학년 바꾸기 — 고2·고3 회차는 [고2]/[고3]을 누를 때 data/mock_kor_g2.js · data/mock_kor_g3.js 를 처음 한 번만 불러온다 */
  function switchGrade(g, cb) {
    if (g !== 2 && g !== 3) {
      grade = 1; mocks = gradeData[1] || window.KOR_MOCKS || []; renderList(); if (cb) cb(); return;
    }
    if (gradeData[g] && gradeData[g].length) {
      grade = g; mocks = gradeData[g]; renderList(); if (cb) cb(); return;
    }
    if (gradeLoading[g]) return;
    gradeLoading[g] = true;
    $('mkBody').innerHTML = '<div class="mk-intro card"><b>📝 고' + g + ' 국어 모의고사</b><span>불러오는 중…</span></div>';
    var s = document.createElement('script');
    s.src = gradeSrc[g];
    s.onload = function () {
      gradeLoading[g] = false;
      gradeData[g] = window[gradeVar[g]] || [];
      grade = g; mocks = gradeData[g];
      renderList();
      if (cb) cb();
    };
    s.onerror = function () {
      gradeLoading[g] = false;
      grade = 1; mocks = gradeData[1] || window.KOR_MOCKS || [];
      renderList();
    };
    document.head.appendChild(s);
  }
  function totalQs() { var n = 0; mocks.forEach(function (e) { n += e.count; }); return n; }
  function setHead(title, sub) { $('mkTitle').textContent = title; $('mkSub').textContent = sub; }

  /* ------------------------------ 회차 화면 ------------------------------ */
  function openExam(id) {
    exam = examById(id);
    if (!exam) return;
    resetFilter();
    renderExam();
  }

  function filterHtml() {
    return '<div class="mk-filter" id="mkFilter">' +
      '<div class="mk-frow">' +
        '<span class="mk-flabel">오답률</span>' +
        '<div class="mk-rtog" role="group" aria-label="오답률 상·중·하">' +
          '<button class="mk-rbtn" type="button" data-dir="up" aria-pressed="false">상</button>' +
          '<button class="mk-rbtn" type="button" data-dir="mid" aria-pressed="false">중</button>' +
          '<button class="mk-rbtn" type="button" data-dir="down" aria-pressed="false">하</button>' +
        '</div>' +
        '<label class="mk-topwrap"><span>TOP</span><input class="mk-topn" id="mkTopN" type="text" inputmode="numeric" maxlength="2" placeholder="□" value="' + (rateN ? esc(String(rateN)) : '') + '" aria-label="오답률 상·하 문항 수"></label>' +
        '<span class="mk-fhint" id="mkFHint"></span>' +
      '</div>' +
      '<button class="btn soft lg mk-startsel" id="mkStartSel" type="button"' + (sel.length ? '' : ' disabled') + '>' + esc(selLabel()) + '</button>' +
    '</div>';
  }

  function selLabel() {
    return '선택한 문항 풀기 (' + sel.length + '문항)';
  }

  function paintBoard() {
    var box = $('mkWebBox'); if (!box) return;
    box.hidden = !boardOpen;
    var tg = $('mkSelToggle');
    if (tg) {
      tg.classList.toggle('on', boardOpen);
      tg.setAttribute('aria-expanded', boardOpen ? 'true' : 'false');
    }
    var hint = $('mkWebHint');
    if (hint) hint.textContent = sel.length ? (sel.length + '개 선택됨 · 초록 = 맞음 · 분홍 = 틀림 · 전체 ' + exam.count + '문항')
      : ('번호를 눌러 여러 개 고를 수 있어요 · 전체 ' + exam.count + '문항');
  }

  function paintCells() {
    Array.prototype.forEach.call($('mkBody').querySelectorAll('.mk-cell'), function (c) {
      var n = Number(c.getAttribute('data-no'));
      var chosen = sel.indexOf(n) >= 0;
      c.classList.toggle('sel', chosen);
      c.setAttribute('aria-pressed', chosen ? 'true' : 'false');
    });
    paintBoard();
  }

  function paintFilter() {
    var f = $('mkFilter'); if (!f) return;
    Array.prototype.forEach.call(f.querySelectorAll('[data-dir]'), function (b) {
      var on = rateActive() && rateDir === b.getAttribute('data-dir');
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    var hint = $('mkFHint');
    if (hint) hint.textContent = rateActive() ? (dirWord(rateDir) + ' ' + rateN + '문항' + (sel.length ? ' ✓' : '')) : '비워 두면 오답률 전체';
    var st = $('mkStartSel');
    if (st) { st.textContent = selLabel(); st.disabled = !sel.length; }
    paintCells();
  }

  function recalc() { pool = poolNos(); poolFiltered = sel.length > 0; paintFilter(); }

  function bindExamFilter() {
    var f = $('mkFilter'); if (!f) return;
    Array.prototype.forEach.call(f.querySelectorAll('[data-dir]'), function (b) {
      b.addEventListener('click', function () {
        var d = b.getAttribute('data-dir');
        rateDir = (rateDir === d) ? '' : d;
        if (!rateActive()) { rateSeed = null; }
        else applyRate();
        recalc();
      });
    });
    var inp = $('mkTopN');
    if (inp) inp.addEventListener('input', function () {
      var v = String(inp.value || '').replace(/[^0-9]/g, '').slice(0, 2);
      if (inp.value !== v) inp.value = v;
      rateN = v ? (parseInt(v, 10) || 0) : 0;
      if (rateActive()) applyRate(); else rateSeed = null;
      recalc();
    });
    var ss = $('mkStartSel');
    if (ss) ss.addEventListener('click', function () { startPool(true); });
    var tg = $('mkSelToggle');
    if (tg) tg.addEventListener('click', function () { boardOpen = !boardOpen; paintBoard(); });
    var sa = $('mkSelAll');
    if (sa) sa.addEventListener('click', function () { sel = allNos(); rateTouched = true; recalc(); });
    var sn = $('mkSelNone');
    if (sn) sn.addEventListener('click', function () { sel = []; rateTouched = true; recalc(); });
    Array.prototype.forEach.call($('mkBody').querySelectorAll('.mk-cell'), function (b) {
      b.addEventListener('click', function () {
        var n = Number(b.getAttribute('data-no'));
        var i = sel.indexOf(n);
        if (i >= 0) sel.splice(i, 1); else sel.push(n);
        rateTouched = true;
        recalc();
      });
    });
    /* 선택과목 칸 — 형제 회차(화법과 작문 ↔ 언어와 매체)가 있으면 눌러서 바로 오간다 */
    Array.prototype.forEach.call($('mkBody').querySelectorAll('#mkElect [data-eid]'), function (b) {
      b.addEventListener('click', function () {
        var id = b.getAttribute('data-eid');
        if (id && id !== exam.id) openExam(id);
      });
    });
  }

  function startPool(useSel) {
    if (!exam) return;
    if (useSel) {
      if (!sel.length) return;
      pool = poolNos(); poolFiltered = true;
    } else {
      pool = allNos(); poolFiltered = false;
    }
    var r = recOf(exam), pick = pool[0];
    for (var i = 0; i < pool.length; i++) { var x = r[pool[i]]; if (!x || x.ok === undefined) { pick = pool[i]; break; } }
    goSolve(pick);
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
    pool = poolNos(); poolFiltered = sel.length > 0;
    var cells = '';
    exam.questions.forEach(function (q) {
      var x = r[q.no];
      var cls = (x && x.ok === true) ? 'ok' : (x && x.ok === false ? 'no' : '');
      if (sel.indexOf(q.no) >= 0) cls += ' sel';
      cells += '<button class="mk-cell ' + cls + '" type="button" data-no="' + q.no + '" aria-pressed="' + (sel.indexOf(q.no) >= 0) + '">' + q.no + '</button>';
    });
    /* 해설강의 수는 데이터에서 센다 — 강의가 없는 문항이 있으면 ‘N/45’ 로, 하나도 없으면 ‘준비 중’ */
    var lecN = 0;
    (exam.questions || []).forEach(function (q) { if (q.lec && q.lec.mp4) lecN++; });
    var lecTxt = lecN ? ('EBSi 해설강의 ' + lecN + '/' + exam.count) : 'EBSi 해설강의 준비 중';
    var html = '<div class="card pad mk-examcard">' +
      '<div class="mk-examhead"><b>' + esc(exam.title) + '</b>' +
      '<span>' + exam.count + '문항 · ' + esc(exam.sourceLabel || '') + ' · ' + lecTxt + '</span></div>' +
      '<div class="mk-areachips">' + Object.keys(exam.areas || {}).map(function (a) { return '<span class="mk-chip">' + esc(a) + ' ' + exam.areas[a] + '</span>'; }).join('') + '</div>' +
      '<div class="mk-exambtns">' +
        '<button class="btn primary lg" id="mkStartAll" type="button">전체 풀기</button>' +
        '<button class="btn ghost lg mk-selbtn' + (boardOpen ? ' on' : '') + '" id="mkSelToggle" type="button" title="문항 선택" aria-label="문항 선택" aria-expanded="' + (boardOpen ? 'true' : 'false') + '"><span class="mk-selico" aria-hidden="true">▦</span></button>' +
      '</div>' +
      electiveHtml() +
      filterHtml() +
      (done ? '<div class="mk-restartrow"><button class="btn ghost sm" id="mkRestart" type="button">처음부터 다시</button></div>' : '') +
      '</div>' +
      '<div class="mk-webbox" id="mkWebBox"' + (boardOpen ? '' : ' hidden') + '>' +
        '<div class="mk-webh"><b>문항 선택</b><span id="mkWebHint"></span>' +
          '<div class="mk-webacts"><button class="btn ghost sm" id="mkSelAll" type="button">전체 선택</button><button class="btn ghost sm" id="mkSelNone" type="button">해제</button></div>' +
        '</div>' +
        '<div class="mk-grid">' + cells + '</div>' +
      '</div>';
    $('mkBody').innerHTML = html;
    $('mkBar').hidden = true;
    bindExamFilter();
    paintFilter();
    $('mkStartAll').addEventListener('click', function () { startPool(false); });
    var rs = $('mkRestart');
    if (rs) rs.addEventListener('click', function () {
      if (!window.confirm(exam.examName + ' 기록을 지우고 처음부터 풀까요?')) return;
      rec[exam.id] = {}; saveAll(); renderExam();
    });
    scrollTop();
  }

  /* ------------------------------ 풀이 화면 ------------------------------ */
  function goSolve(n) {
    n = Number(n);
    if (!exam) return;
    var okNo = false;
    for (var i = 0; i < exam.questions.length; i++) if (exam.questions[i].no === n) { okNo = true; break; }
    no = okNo ? n : (exam.questions[0] ? exam.questions[0].no : 1);
    twinMode = 0; twinPick = -1; lectOpen = '';
    renderSolve();
  }
  function stepPool(d) {
    if (!exam) return;
    var p = pool.length ? pool : allNos();
    var i = p.indexOf(no) + d;
    if (i >= 0 && i < p.length) goSolve(p[i]);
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
    var pi = pool.indexOf(no);
    if (pi < 0) { pool = allNos(); poolFiltered = false; pi = pool.indexOf(no); }
    var q = curQ();
    var r = recOf(exam);
    var x = r[q.no];
    setHead(exam.title, '국어 · ' + q.area + ' · ' + no + ' / ' + exam.count + (poolFiltered ? ' · 조건 ' + (pi + 1) + '/' + pool.length : ''));
    $('mkPrev').hidden = false; $('mkNext').hidden = false;
    $('mkPrev').disabled = (pi <= 0);
    $('mkNext').disabled = (pi >= pool.length - 1);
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
          '<div class="mk-ptext">' + passageHtml(p.text) + '</div>' +
          (p.figs && p.figs.length ? '<div class="mk-pfigs">' + p.figs.map(function (f) {
            return '<figure class="mk-pfig"><img src="' + esc(f) + '" alt="지문 자료" loading="lazy"></figure>';
          }).join('') + '</div>' : '') + '</section>';
      });
      html += renderQuestion(q, x, false);
      if (x && x.ok !== undefined) html += renderExplain(q, x);
    }
    $('mkBody').innerHTML = html;
    bindSolve(q);

    /* 하단 버튼줄 */
    $('mkBar').hidden = false;
    var bar = '<button class="btn ghost" id="mkBarList" type="button">문항 목록</button>' +
      '<button class="btn ghost" id="mkBarPrev" type="button"' + (pi <= 0 ? ' disabled' : '') + '>← 이전</button>' +
      '<button class="btn primary" id="mkBarNext" type="button"' + (pi >= pool.length - 1 ? ' disabled' : '') + '>' + (pi >= pool.length - 1 ? '마지막 문항' : '다음 문제 →') + '</button>';
    $('mkBarInner').innerHTML = bar;
    $('mkBarList').addEventListener('click', renderExam);
    $('mkBarPrev').addEventListener('click', function () { stepPool(-1); });
    $('mkBarNext').addEventListener('click', function () { stepPool(1); });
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
        '<span class="mk-num" aria-hidden="true">' + (i + 1) + '</span>' +
        '<span class="mk-ctext">' + paraHtml(c) + '</span></button>';
    });
    h += '</div>';
    if (graded) {
      h += '<div class="mk-fb ' + (x.ok ? 'ok' : 'no') + '">' +
        (x.ok ? '✅ 정답이에요! ' : '❌ 아쉬워요. 정답은 ' + CIRC[q.answer - 1] + '번이에요. ') +
        (x.ok || !(q.t1 || q.t2) ? '' : '해설을 읽고 쌍둥이 문제로 한 번 더 확인해 봐요.') + '</div>';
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
      (!L.mp4 && !L.mp3 ? '<span class="mk-lecna">해설강의 준비 중</span>' : '') +
      '</div>' +
      '<div class="mk-lec" id="mkLecBox" hidden></div>' +
      '</section>';
    /* 쌍둥이 — 없는 회차(2013~2016·2022 원문 그대로 탑재분)는 칸을 그리지 않는다 */
    if (q.t1 || q.t2) {
      h += '<section class="card pad mk-twins" id="mkTwins">' +
        '<div class="mk-expl-h"><b>👯 쌍둥이 문제</b><span>' + (x.ok ? '정답이어도 한 번 더 확인해 보세요.' : '틀렸어요 — 같은 개념의 쌍둥이로 바로 확인해요.') + '</span></div>' +
        '<div class="mk-twinbtns">' +
        (q.t1 ? '<button class="btn ' + (x.ok ? 'ghost' : 'primary') + '" id="mkTwin1" type="button">쌍둥이 1 풀기</button>' : '') +
        (q.t2 ? '<button class="btn ghost" id="mkTwin2" type="button">쌍둥이 2 풀기</button>' : '') +
        '</div></section>';
    }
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
        '<button class="btn ghost" id="mkTwinGoNext" type="button"' + (pool.indexOf(no) >= pool.length - 1 ? ' disabled' : '') + '>다음 문제 →</button>' +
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
      (t.qimg && !t.qimg_conflict ? '<figure class="qfig"><img src="' + esc(t.qimg) + '" alt="보기 자료" loading="lazy"></figure>' : '') +
      '<div class="mk-choices' + (graded ? ' graded' : '') + '" role="group" aria-label="쌍둥이 선지">';
    (t.choices || []).forEach(function (c, i) {
      var cls = 'mk-choice';
      if (graded) {
        if (i === t.answer - 1) cls += ' ok';
        if (i === pick) cls += (i === t.answer - 1 ? ' ok picked' : ' no picked');
        if (i !== pick && i !== t.answer - 1) cls += ' dim';
      }
      h += '<button class="' + cls + '" type="button" data-tpick="' + i + '"' + (graded ? ' disabled' : '') + '>' +
        '<span class="mk-num" aria-hidden="true">' + (i + 1) + '</span>' +
        '<span class="mk-ctext">' + paraHtml(c) + '</span></button>';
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
    if (gn) gn.addEventListener('click', function () { stepPool(1); });
  }
  /* 해설강의 화질 — 1M4 고화질(1.4Mbps) 기본 · 없는 자료는 500K(mp4) 폴백 */
  function lecHdSrc(L) {
    var u = L.mp4hd || L.mp4_1m4 || '';
    if (u) return u;
    var s = L.mp4 || '';
    return s.replace(/\/M45K(\d{4})\//, '/M41M$1/').replace('_500K_', '_1M4_');
  }
  function paintLec(q) {
    var box = $('mkLecBox'); if (!box) return;
    var L = q.lec || {};
    if (!lectOpen) { box.hidden = true; box.innerHTML = ''; return; }
    box.hidden = false;
    var sec = Number(L.sec || 0);
    if (lectOpen === 'v' && L.mp4) {
      var hd = lecHdSrc(L);
      box.innerHTML = '<div class="mk-lech">🎬 EBSi 해설강의 · ' + esc(L.label || (q.no + '번')) + (L.part ? ' (' + esc(L.part) + ')' : '') + '</div>' +
        '<video class="mk-video" controls playsinline preload="none" src="' + esc(hd) + '#t=' + sec + '"></video>' +
        '<a class="mk-leclink" href="' + esc(hd) + '#t=' + sec + '" target="_blank" rel="noopener">새 창에서 크게 보기 ↗</a>';
      try {
        var vv = box.querySelector('video');
        if (vv) {
          if (hd !== L.mp4) vv.onerror = function () {
            if (vv.getAttribute('data-fb') === '1') return;
            vv.setAttribute('data-fb', '1');
            try { vv.src = L.mp4 + '#t=' + sec; vv.load(); var p = vv.play(); if (p && p.catch) p.catch(function () {}); } catch (e) {}
          };
          vv.currentTime = sec;
        }
      } catch (e) {}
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
    if (window.KOR_MOCKS && window.KOR_MOCKS.length) {
      gradeData[1] = window.KOR_MOCKS;
      if (window.KOR_MOCKS_G2 && window.KOR_MOCKS_G2.length) gradeData[2] = window.KOR_MOCKS_G2;
      if (window.KOR_MOCKS_G3 && window.KOR_MOCKS_G3.length) gradeData[3] = window.KOR_MOCKS_G3;
      mocks = gradeData[grade] || gradeData[1];
      cb(); return;
    }
    if (dataLoading) return;
    dataLoading = true;
    var s = document.createElement('script');
    s.src = 'data/mock_kor_g1.js?v=20270102mk2';
    s.onload = function () {
      dataLoading = false;
      gradeData[1] = window.KOR_MOCKS || [];
      if (window.KOR_MOCKS_G2 && window.KOR_MOCKS_G2.length) gradeData[2] = window.KOR_MOCKS_G2;
      if (window.KOR_MOCKS_G3 && window.KOR_MOCKS_G3.length) gradeData[3] = window.KOR_MOCKS_G3;
      mocks = gradeData[grade] || gradeData[1];
      cb();
    };
    s.onerror = function () { dataLoading = false; if (window.KorApp && window.KorApp.setView) window.KorApp.setView('home'); };
    document.head.appendChild(s);
  }

  function open() {
    loadAll();
    if (window.KorApp && window.KorApp.setView) window.KorApp.setView('mock');
    $('mkBody').innerHTML = '<div class="mk-intro card"><b>📝 국어 모의고사</b><span>불러오는 중…</span></div>';
    ensureData(function () { renderList(); });
  }
  function close() {
    if (window.KorApp && window.KorApp.setView) window.KorApp.setView('home');
  }

  function init() {
    if (window.KOR_MOCKS) gradeData[1] = window.KOR_MOCKS;
    if (window.KOR_MOCKS_G2) gradeData[2] = window.KOR_MOCKS_G2;
    if (window.KOR_MOCKS_G3) gradeData[3] = window.KOR_MOCKS_G3;
    mocks = (gradeData[grade] || window.KOR_MOCKS || []);
    loadAll();
    var b = $('mkBack');
    if (b) b.addEventListener('click', function () {
      if (view === 'solve') { renderExam(); return; }
      if (view === 'exam') { renderList(); return; }
      close();
    });
    var p = $('mkPrev'), n = $('mkNext');
    if (p) p.addEventListener('click', function () { if (view === 'solve') stepPool(-1); });
    if (n) n.addEventListener('click', function () { if (view === 'solve') stepPool(1); });
  }

  window.KorMock = {
    open: open, close: close, switchGrade: function (g) { switchGrade(g); },
    isOpen: function () { return $('mockView') && !$('mockView').hidden; },
    state: function () { return { view: view, exam: exam ? exam.id : null, no: no, twin: twinMode, rec: rec, grade: grade,
      filter: { sel: sel.slice(), dir: rateDir, n: rateN, boardOpen: boardOpen, pool: pool.slice(), poolFiltered: poolFiltered,
        elective: exam ? (electiveName(exam) || '공통') : '' } }; },
    examCount: function () { return ((gradeData[1] || []).length + (gradeData[2] || []).length + (gradeData[3] || []).length); }
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();

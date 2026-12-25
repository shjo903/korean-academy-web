/* ================================================================
   js/reading.js — 📖 국어끝판왕 독서 (리드인 스타일 5단계 · 대표 5권) 2026-12-25

   책장  — 단계 필터 탭(전체 | 초등 저 | 초등 중 | 초등 고 | 중등 | 고등)
           + 자체로 그린 미니 양장 책표지 5권(책등 · 페이지 결 · 단계 배지 · 큰 이모지 ·
             제목/저자 · ✅ 완독) + 내 책장(완독 권수 · 별점 · 도장 · 퀴즈 평균)
     표지 탭 -> 4단계 루프(자유 이동 — 아무 단계나 언제든)
       ① 핵심 어휘  — 10개 · 품사 · 뜻풀이 · 자체 예문 · 탭하면 ko-KR 읽어 주기
       ② 독서 퀴즈  — 5문항 4지선다(사실·추론·어휘·주제) · 오답 즉시 재도전 안내 ·
                      정답 즉시 짧은 해설 · 완료 시 첫 시도 점수 저장
       ③ 독후감     — 육하원칙 + 내 생각 7장 · starter 미리 채움 · 읽기 전용 💡 힌트(span,
                      눌러도 절대 입력되지 않음) · 🎤 말하기(ko-KR 음성인식, 추임새 자동 정리) ·
                      입력 즉시 ✨ 내 독후감 완성! 한 문단 합체 · ▶ 읽어 주기 · 초안 자동 저장
       ④ 완독 기록  — ⭐ 1~5 · 완독 날짜 · 💾 내 책장에 저장 -> localStorage
                      kr.reading.v1.s.<학생> (ReadingStore)

   · 비용 0원: 새 음성 파일 0개 · 유료 API 0개 — 브라우저 Web Speech(speechSynthesis ·
     SpeechRecognition)만 쓴다.
   · 저작권 0원: 원문 문단·직접 인용구 0건, 공식 표지 이미지 0장. 자체 작성 소개·어휘·
     퀴즈·질문만 담았다.
   · 화면 100% 한국어.
   ================================================================ */
(function () {
  'use strict';

  var DATA = window.READING_BOOKS || null;
  var Store = window.ReadingStore;
  var STEPS = (DATA && DATA.steps) || [
    { id: 1, name: '핵심 어휘', icon: '🔑' },
    { id: 2, name: '독서 퀴즈', icon: '🧠' },
    { id: 3, name: '독후감', icon: '✍️' },
    { id: 4, name: '완독 기록', icon: '📖' }
  ];
  var ROLE_BADGE = { who: '누가', when: '언제', where: '어디서', what: '무엇을', how: '어떻게', why: '왜', opinion: '내 생각' };
  var KIND_LABEL = { fact: '사실 확인', infer: '추론', vocab: '어휘', theme: '주제' };
  var DOMAINS = (DATA && DATA.domains) || [
    { id: 'vocab', label: '어휘', icon: '🔑' },
    { id: 'fact', label: '사실', icon: '📌' },
    { id: 'inference', label: '추론', icon: '🔎' },
    { id: 'critical', label: '비판', icon: '⚖️' }
  ];
  var PASS = (DATA && DATA.pass) || { passScore: 60, noteScore: 70, passLabel: '60점↑ 통과', noteLabel: '70점↑ 독서노트 완성 추천' };
  var STAMP_LABEL = { best: '최고예요! 🌟', great: '잘했어요! 👍', nice: '멋진 도전! 💪' };

  var R = {
    view: 'shelf',          /* shelf | book */
    filter: 'all',
    bookId: '',
    step: 1,
    student: { id: 'guest', name: '친구' },
    guided: [],
    quiz: { idx: 0, solved: [false, false, false, false, false], firstTry: [null, null, null, null, null], picked: [null, null, null, null, null] },
    rating: 0,
    finishDate: '',
    entryId: '',
    draftSaved: false,
    justSaved: false,
    draftTimer: null,
    seq: null, seqTimer: null,
    speaking: null,
    mic: { rec: null, btn: null, idx: 0 }
  };

  function $(s) { return document.querySelector(s); }
  function $$(s) { return Array.prototype.slice.call(document.querySelectorAll(s)); }
  function esc(s) {
    return String(s === undefined || s === null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function todayISO() {
    var d = new Date();
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
  }
  function dateParts(iso) {
    var p = String(iso || todayISO()).split('-');
    return { y: Number(p[0]), m: Number(p[1]), d: Number(p[2]) };
  }
  function dateKo(iso) {
    var p = dateParts(iso);
    if (!p.y || !p.m || !p.d) return String(iso || '');
    return p.y + '년 ' + p.m + '월 ' + p.d + '일';
  }

  function bookById(id) {
    var list = (DATA && DATA.books) || [];
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  function curBook() { return bookById(R.bookId); }
  function reportItems() { var bk = curBook(); return (bk && bk.report) || []; }

  /* ---------- toast ---------- */
  var toastTimer = null;
  function toast(msg, ms) {
    var el = $('#rdToast');
    if (!el) return;
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.hidden = true; }, ms || 2200);
  }

  /* ---------- entries · stats ---------- */
  function entries() { return Store ? Store.listEntries(R.student.id) : []; }
  function doneIds() {
    var o = {};
    entries().forEach(function (e) { if (e && e.bookId) o[e.bookId] = e; });
    return o;
  }
  function firstTryScore() { return R.quiz.firstTry.filter(function (x) { return x === true; }).length; }
  function domainOf(q) { return (q && q.domain) || ''; }
  function domainLabel(id) {
    for (var i = 0; i < DOMAINS.length; i++) if (DOMAINS[i].id === id) return DOMAINS[i].label;
    return id;
  }
  function domainIcon(id) {
    for (var i = 0; i < DOMAINS.length; i++) if (DOMAINS[i].id === id) return DOMAINS[i].icon;
    return '•';
  }
  /* 4영역 점수 — 지금 퀴즈 상태(첫 시도 기준)에서 계산 */
  function domainBars(book) {
    var qs = (book && book.quiz) || [];
    var out = {};
    DOMAINS.forEach(function (d) { out[d.id] = { ok: 0, total: 0 }; });
    qs.forEach(function (q, i) {
      var id = domainOf(q);
      if (!id || !out[id]) return;
      out[id].total++;
      if (R.quiz.firstTry[i] === true) out[id].ok++;
    });
    return out;
  }
  function scorePct(first, total) { return total ? Math.round(first / total * 100) : 0; }

  /* 4영역 막대 — 점수·통과 기준과 함께 */
  function domainBarsHtml(stat, compact) {
    var rows = DOMAINS.map(function (d) {
      var s = stat[d.id] || { ok: 0, total: 0 };
      var pct = scorePct(s.ok, s.total);
      return '<div class="rd-dbar' + (compact ? ' sm' : '') + '" data-domain="' + esc(d.id) + '">' +
        '<span class="rd-db-lb">' + esc(d.icon) + ' ' + esc(d.label) + '</span>' +
        '<span class="rd-db-track"><i class="rd-db-fill" style="width:' + pct + '%"></i></span>' +
        '<span class="rd-db-val">' + (s.total ? pct + '%' : '–') + '<small>' + (s.total ? ' ' + s.ok + '/' + s.total : '') + '</small></span>' +
      '</div>';
    }).join('');
    return '<div class="rd-dbars">' + rows + '</div>';
  }
  function passBadgesHtml(first, total, withScore) {
    var pct = scorePct(first, total);
    var passed = pct >= PASS.passScore;
    var noted = pct >= PASS.noteScore;
    return '<div class="rd-passrow">' +
      (withScore ? '<span class="rd-score">🧠 첫 시도 ' + first + '/' + total + ' · <b>' + pct + '점</b></span>' : '') +
      '<span class="rd-pass' + (passed ? ' on' : '') + '">' + esc(PASS.passLabel) + (passed ? ' ✅' : '') + '</span>' +
      '<span class="rd-pass note' + (noted ? ' on' : '') + '">' + esc(PASS.noteLabel) + (noted ? ' ✅' : '') + '</span>' +
    '</div>';
  }
  function starStr(n) {
    var out = '';
    for (var i = 1; i <= 5; i++) out += (i <= n ? '★' : '☆');
    return out;
  }

  /* ================================================================
     머리글 · 단계 바 · 진행선
     ================================================================ */
  function paintChrome() {
    var nm = $('#rdName');
    if (nm) nm.textContent = R.student.name && R.student.name !== '친구' ? R.student.name + '님의 책장' : '내 책장';
    var back = $('#rdBack');
    if (back) back.textContent = (R.view === 'book') ? '← 책장' : '← 홈';
    var chip = $('#rdChip');
    if (chip) {
      var n = entries().length;
      chip.hidden = false;
      chip.textContent = '완독 ' + n + '권';
    }
    var nav = $('#rdSteps');
    var prog = $('#rdProg');
    if (nav) {
      nav.hidden = (R.view !== 'book');
      if (R.view === 'book') {
        nav.innerHTML = STEPS.map(function (s) {
          var cls = 'rd-step' + (R.step === s.id ? ' on' : '') + (R.step > s.id ? ' done' : '');
          return '<button type="button" class="' + cls + '" data-step="' + s.id + '" aria-current="' + (R.step === s.id ? 'step' : 'false') + '">' +
            '<i>' + s.id + '</i><span>' + esc(s.name) + '</span></button>';
        }).join('');
        $$('#rdSteps .rd-step').forEach(function (b) {
          b.onclick = function () { goStep(Number(b.getAttribute('data-step'))); };
        });
      } else {
        nav.innerHTML = '';
      }
    }
    if (prog) {
      prog.hidden = (R.view !== 'book');
      var pbar = $('#rdProgBar');
      if (pbar) pbar.style.width = (R.step / STEPS.length * 100) + '%';
    }
  }

  function goStep(n) {
    if (n < 1 || n > STEPS.length) return;
    stopAllSpeech();
    stopMic();
    R.step = n;
    saveDraftSoon();
    render();
    try { window.scrollTo(0, 0); } catch (e) {}
  }

  function backToShelf() {
    stopAllSpeech(); stopMic(); closeWarmup();
    flushDraft();
    R.view = 'shelf'; R.bookId = '';
    render();
    try { window.scrollTo(0, 0); } catch (e) {}
  }

  function onBack() {
    if (R.view === 'book') backToShelf();
    else { try { window.location.href = 'index.html'; } catch (e) {} }
  }

  /* ================================================================
     초안 자동 저장
     ================================================================ */
  function saveDraftSoon() {
    if (!Store || R.view !== 'book') return;
    if (R.justSaved) return;     /* 방금 내 책장에 저장했으면 초안을 다시 만들지 않는다 */
    if (R.draftTimer) clearTimeout(R.draftTimer);
    R.draftTimer = setTimeout(flushDraft, 350);
  }
  function flushDraft() {
    R.draftTimer = null;
    if (!Store || R.view !== 'book' || !curBook()) return;
    if (R.justSaved) return;
    Store.saveDraft(R.student.id, R.bookId, {
      guided: R.guided.slice(),
      quiz: { idx: R.quiz.idx, solved: R.quiz.solved.slice(), firstTry: R.quiz.firstTry.slice(), picked: R.quiz.picked.slice() },
      rating: R.rating, date: R.finishDate, step: R.step, at: Date.now()
    });
    R.draftSaved = true;
    var note = $('#rdDraftNote');
    if (note) note.textContent = '✓ 초안 저장됨';
  }

  /* ================================================================
     책장 — 필터 · 미니 책표지 · 내 책장
     ================================================================ */
  function coverHtml(book, done, small) {
    var cls = small ? 'rd-cover rd-cover-sm' : 'rd-cover';
    return '<span class="' + cls + '">' +
      '<span class="rd-spine" aria-hidden="true"></span>' +
      '<span class="rd-pages" aria-hidden="true"></span>' +
      '<span class="rd-lvl">' + esc(book.stepLabel) + '</span>' +
      (done ? '<span class="rd-done">✅ 완독</span>' : '') +
      '<span class="rd-cover-em" aria-hidden="true">' + esc(book.emoji) + (book.emoji2 ? '<small>' + esc(book.emoji2) + '</small>' : '') + '</span>' +
      '<span class="rd-cover-tx"><b class="rd-cover-title">' + esc(book.title) + '</b>' +
      '<span class="rd-cover-author">' + esc(book.author) + '</span></span>' +
    '</span>';
  }

  function shelfCardHtml(book, doneMap) {
    var done = !!doneMap[book.id];
    return '<button type="button" class="rd-card' + (done ? ' done' : '') + '" data-book="' + esc(book.id) + '" data-theme="' + esc(book.theme) + '" data-level="' + esc(book.level) + '"' +
      ' aria-label="' + esc(book.title) + ' 열기">' +
      coverHtml(book, done, false) +
      '<span class="rd-cardfoot">' +
        '<span class="rd-stepchip">' + esc(book.levelLabel + ' · ' + book.gradeText) + '</span>' +
        '<span class="rd-open">열기 ›</span>' +
      '</span>' +
    '</button>';
  }

  function shelfEntryHtml(e) {
    var approved = e.status === 'approved' && e.stamp;
    var foot = approved
      ? '<div class="rd-lc-foot"><span class="rd-stamp rd-st-' + esc(e.stamp) + '">' + esc(STAMP_LABEL[e.stamp] || e.stamp) + '</span>' +
        (e.comment ? '<span class="rd-comment">“' + esc(e.comment) + '”</span>' : '') + '</div>'
      : '<div class="rd-lc-foot"><span class="rd-wait">⏳ 선생님 도장을 기다리고 있어요</span></div>';
    var q = e.quiz || {};
    var dstat = q.domains || {};
    var inner = DOMAINS.map(function (d) { return '<span class="rd-lc-dom" data-domain="' + esc(d.id) + '">' + esc(d.icon + ' ' + d.label) + ' ' + (dstat[d.id] && dstat[d.id].total ? dstat[d.id].ok + '/' + dstat[d.id].total : '–') + '</span>'; }).join('');
    return '<article class="rd-logcard' + (approved ? ' approved' : '') + '" data-entry="' + esc(e.id) + '" data-book="' + esc(e.bookId) + '" data-status="' + esc(e.status || 'pending') + '">' +
      '<header class="rd-lc-head">' +
        '<span class="rd-lc-em" data-theme="' + esc(e.theme || 'cream') + '" aria-hidden="true">' + esc(e.emoji || '📖') + '</span>' +
        '<div class="rd-lc-title"><b>' + esc(e.title || '책') + '</b><small>' + esc(e.author || '') + '</small></div>' +
        '<span class="rd-lc-date">' + esc(dateKo(e.date)) + '</span>' +
      '</header>' +
      '<div class="rd-lc-meta">' +
        '<span class="rd-lc-stars" aria-label="별점 ' + Number(e.rating || 0) + '점(5점 만점)">' + starStr(Number(e.rating || 0)) + ' <b>' + Number(e.rating || 0) + '/5</b></span>' +
        '<span class="rd-lc-quiz">🧠 첫 시도 ' + Number(q.firstTry || 0) + '/' + Number(q.total || 5) + '</span>' +
        '<span class="rd-lc-lvl">' + esc(e.levelLabel || '') + '</span>' +
        '<span class="rd-lc-pass' + (scorePct(Number(q.firstTry || 0), Number(q.total || 5)) >= PASS.passScore ? ' on' : '') + '">' + esc(PASS.passLabel) + '</span>' +
      '</div>' +
      '<div class="rd-lc-doms">' + inner + '</div>' +
      (e.report ? '<p class="rd-lc-report">' + esc(e.report) + '</p>' : '') +
      '<div class="rd-lc-copy"><button type="button" class="rd-btn ghost sm" data-copy="' + esc(e.id) + '">📋 코카톡 리포트 복사</button></div>' +
      foot +
    '</article>';
  }

  function bookshelfHtml() {
    var list = entries().slice().sort(function (a, b) {
      if (a.date !== b.date) return a.date < b.date ? 1 : -1;
      return String(b.updatedAt || '').localeCompare(String(a.updatedAt || ''));
    });
    var st = Store ? Store.stats(list) : { total: 0, stars: 0, starAvg: 0, stampCount: 0, quizFirst: 0, quizTotal: 0, quizPct: 0 };
    /* 완독한 책들의 4영역 합계 */
    var agg = {};
    DOMAINS.forEach(function (d) { agg[d.id] = { ok: 0, total: 0 }; });
    list.forEach(function (e) {
      var dm = (e.quiz && e.quiz.domains) || {};
      DOMAINS.forEach(function (d) {
        var s = dm[d.id];
        if (!s) return;
        agg[d.id].ok += Number(s.ok || 0);
        agg[d.id].total += Number(s.total || 0);
      });
    });
    var cards = list.length
      ? '<div class="rd-loglist">' + list.map(shelfEntryHtml).join('') + '</div>'
      : '<div class="rd-empty"><span class="em">📖</span><b>아직 내 책장이 비어 있어요.</b><span>책을 골라 읽고, 독후감을 저장하면 첫 번째 책이 여기에 꽂혀요!</span></div>';
    return '<section class="rd-bookshelf" id="rdBookshelf">' +
      '<div class="rd-sechead">📚 내 책장 <small>' + list.length + '권</small></div>' +
      '<div class="rd-badges">' +
        '<span class="rd-badge rd-b-done">📚 완독 <b>' + st.total + '권</b></span>' +
        '<span class="rd-badge rd-b-star">⭐ 별점 <b>' + (st.total ? st.starAvg.toFixed(1) : '–') + '</b></span>' +
        '<span class="rd-badge rd-b-stamp">🏅 도장 <b>' + st.stampCount + '</b></span>' +
        '<span class="rd-badge rd-b-quiz">🧠 퀴즈 평균 <b>' + (st.quizTotal ? st.quizPct + '%' : '–') + '</b></span>' +
      '</div>' +
      (st.quizTotal ? '<div class="rd-myreport"><div class="rd-result-h">📊 내 4영역 점수 <small>완독한 책의 퀴즈 첫 시도 합계</small></div>' + domainBarsHtml(agg, true) +
        '<div class="rd-myreport-foot"><span class="rd-myline">' + esc(PASS.passLabel + ' · ' + PASS.noteLabel) + '</span></div></div>' : '') +
      cards +
    '</section>';
  }

  function renderShelf() {
    var books = (DATA && DATA.books) || [];
    var filters = (DATA && DATA.filters) || [{ id: 'all', label: '전체', level: '' }];
    var doneMap = doneIds();
    var cur = null;
    for (var i = 0; i < filters.length; i++) if (filters[i].id === R.filter) cur = filters[i];
    if (!cur) cur = filters[0];
    var shown = cur.level ? books.filter(function (b) { return b.level === cur.level; }) : books;

    var fbtn = filters.map(function (f) {
      var n = f.level ? books.filter(function (b) { return b.level === f.level; }).length : books.length;
      return '<button type="button" class="rd-filter' + (R.filter === f.id ? ' on' : '') + '" data-filter="' + esc(f.id) + '" role="tab" aria-selected="' + (R.filter === f.id ? 'true' : 'false') + '">' +
        esc(f.label) + ' ' + n + '</button>';
    }).join('');

    return '<div class="rd-shelfview">' +
      '<div class="rd-hero">' +
        '<b>📖 국어끝판왕 독서</b>' +
        '<span>리드인 스타일 5단계 필독서 5권 · 핵심 어휘 · 독서 퀴즈 · 독후감</span>' +
      '</div>' +
      '<button type="button" class="rd-warmup" id="rdEyeOpen">👀 1분 시선 워밍업 <small>읽기 전에 눈을 풀어요</small></button>' +
      '<div class="rd-filters" role="tablist" aria-label="단계 고르기">' + fbtn + '</div>' +
      '<p class="rd-levelnote">🎯 내 학년에 맞는 단계를 골라도 좋고, 관심 가는 책부터 읽어도 좋아요. 책을 펴면 ①어휘 → ②퀴즈 → ③독후감 → ④완독 기록 순서대로 언제든 오갈 수 있어요.</p>' +
      '<div class="rd-shelf" id="rdShelf">' + shown.map(function (b) { return shelfCardHtml(b, doneMap); }).join('') + '</div>' +
      (shown.length ? '' : '<div class="rd-empty"><span class="em">📭</span><b>이 단계에는 아직 책이 없어요.</b><span>전체를 눌러 다른 책도 구경해 보세요!</span></div>') +
      bookshelfHtml() +
    '</div>';
  }

  function bindShelf() {
    $$('.rd-filter').forEach(function (b) {
      b.onclick = function () {
        R.filter = b.getAttribute('data-filter');
        if (Store && Store.saveFilter) Store.saveFilter(R.filter);
        render();
        try { window.scrollTo(0, 0); } catch (e) {}
      };
    });
    $$('.rd-card').forEach(function (c) {
      c.onclick = function () { openBook(c.getAttribute('data-book')); };
    });
    bindCopyButtons();
    bindWarmup();
  }

  /* 📋 코카톡 리포트 복사 버튼 — 내 책장 기록마다 */
  function bindCopyButtons() {
    $$('#rdBookshelf [data-copy]').forEach(function (b) {
      b.onclick = function (ev) {
        if (ev && ev.stopPropagation) ev.stopPropagation();
        var id = b.getAttribute('data-copy');
        var list = entries();
        var e = null;
        for (var i = 0; i < list.length; i++) if (list[i].id === id) e = list[i];
        if (e) copyReport(e);
      };
    });
  }

  /* ================================================================
     👀 1분 시선 워밍업 — 좌우 30초 → 상하 30초로 부드럽게 움직이는 점
     · 리드인 수업 전 안구운동 느낌. CSS 애니메이션만 쓰고 소리·비용 0원.
     ================================================================ */
  var eye = { t: null, left: 60, phase: 'lr', running: false };
  function warmupHtml() {
    return '<div class="rd-eyemask" id="rdEyeMask" hidden role="dialog" aria-modal="true" aria-label="1분 시선 워밍업">' +
      '<div class="rd-eyebox">' +
        '<div class="rd-eyehead"><b>👀 1분 시선 워밍업</b><span class="rd-eyetime" id="rdEyeTime">60초</span></div>' +
        '<p class="rd-eyeguide" id="rdEyeGuide">눈으로 점을 천천히 따라가 보세요. <b>좌우 30초</b> → <b>상하 30초</b></p>' +
        '<div class="rd-eyestage" id="rdEyeStage"><span class="rd-eyedot" id="rdEyeDot"></span></div>' +
        '<div class="rd-eyebar"><i id="rdEyeBar"></i></div>' +
        '<div class="rd-eyenav">' +
          '<button type="button" class="rd-btn ghost" id="rdEyeRestart">↺ 처음부터</button>' +
          '<button type="button" class="rd-btn main" id="rdEyeClose">건너뛰기</button>' +
        '</div>' +
      '</div>' +
    '</div>';
  }
  function eyeClean() {
    eye.running = false;
    if (eye.t) { clearInterval(eye.t); eye.t = null; }
  }
  function eyePaint() {
    var timeEl = $('#rdEyeTime'), bar = $('#rdEyeBar'), guide = $('#rdEyeGuide');
    var left = Math.max(0, Math.round(eye.left));
    if (timeEl) timeEl.textContent = left + '초';
    if (bar) bar.style.width = ((60 - left) / 60 * 100) + '%';
    if (guide) {
      guide.innerHTML = eye.left > 30
        ? '눈으로 점을 천천히 따라가 보세요. <b>좌우 30초</b> → <b>상하 30초</b>'
        : '이제 <b>위아래</b>로 움직여요. 고개는 그대로 두고 눈만 움직여요.';
    }
  }
  function eyeStart() {
    eyeClean();
    eye.left = 60; eye.phase = 'lr'; eye.running = true;
    var dot = $('#rdEyeDot');
    if (dot) {
      dot.className = 'rd-eyedot lr';
      dot.style.animationDuration = '30s';
    }
    eyePaint();
    eye.t = setInterval(function () {
      if (!eye.running) return;
      eye.left -= 1;
      if (eye.left <= 30 && eye.phase === 'lr') {
        eye.phase = 'ud';
        var d = $('#rdEyeDot');
        if (d) { d.className = 'rd-eyedot ud'; d.style.animationDuration = '30s'; }
      }
      if (eye.left <= 0) {
        eye.left = 0; eyePaint(); eyeClean();
        toast('👀 시선 워밍업 끝! 이제 책을 펴 볼까요?', 2600);
        return;
      }
      eyePaint();
    }, 1000);
  }
  function openWarmup() {
    var mask = $('#rdEyeMask');
    if (!mask) return;
    mask.hidden = false;
    eyeStart();
  }
  function closeWarmup() {
    eyeClean();
    var mask = $('#rdEyeMask');
    if (mask) mask.hidden = true;
  }
  function bindWarmup() {
    var open = $('#rdEyeOpen');
    if (open) open.onclick = openWarmup;
    var close = $('#rdEyeClose');
    if (close) close.onclick = closeWarmup;
    var again = $('#rdEyeRestart');
    if (again) again.onclick = eyeStart;
    var mask = $('#rdEyeMask');
    if (mask) mask.onclick = function (ev) { if (ev.target === mask) closeWarmup(); };
  }

  /* ================================================================
     책 펴기 — 저장된 기록 · 초안 되살리기
     ================================================================ */
  function startersOf(book) {
    return ((book && book.report) || []).map(function (it) { return String(it.starter || ''); });
  }
  function openBook(id) {
    var book = bookById(id);
    if (!book) return;
    stopAllSpeech(); stopMic(); closeWarmup();
    R.view = 'book'; R.bookId = id; R.step = 1;
    R.quiz = { idx: 0, solved: [false, false, false, false, false], firstTry: [null, null, null, null, null], picked: [null, null, null, null, null] };
    R.guided = startersOf(book);
    R.rating = 0; R.finishDate = todayISO(); R.entryId = ''; R.draftSaved = false; R.justSaved = false;

    var saved = Store ? Store.findByBook(R.student.id, id) : null;
    if (saved) {
      R.entryId = saved.id;
      if (Array.isArray(saved.guided) && saved.guided.length) {
        R.guided = startersOf(book).map(function (st, i) {
          return (saved.guided[i] !== undefined && saved.guided[i] !== null && String(saved.guided[i]) !== '') ? String(saved.guided[i]) : st;
        });
      }
      R.rating = Number(saved.rating || 0);
      R.finishDate = saved.date || todayISO();
    }
    var d = Store ? Store.loadDraft(R.student.id, id) : null;
    if (d) {
      if (Array.isArray(d.guided)) {
        R.guided = startersOf(book).map(function (st, i) {
          return (d.guided[i] !== undefined && d.guided[i] !== null) ? String(d.guided[i]) : st;
        });
      }
      if (d.quiz && Array.isArray(d.quiz.solved)) {
        R.quiz.solved = [0, 1, 2, 3, 4].map(function (i) { return !!d.quiz.solved[i]; });
        R.quiz.firstTry = [0, 1, 2, 3, 4].map(function (i) {
          return (d.quiz.firstTry && d.quiz.firstTry[i] !== null && d.quiz.firstTry[i] !== undefined) ? !!d.quiz.firstTry[i] : null;
        });
        R.quiz.picked = [0, 1, 2, 3, 4].map(function (i) {
          return (d.quiz.picked && d.quiz.picked[i] !== undefined && d.quiz.picked[i] !== null) ? d.quiz.picked[i] : null;
        });
        var idx = (typeof d.quiz.idx === 'number') ? d.quiz.idx : 0;
        R.quiz.idx = Math.max(0, Math.min(4, idx));
      }
      if (d.rating) R.rating = Number(d.rating) || R.rating;
      if (d.date) R.finishDate = d.date;
    }
    render();
    try { window.scrollTo(0, 0); } catch (e) {}
  }

  /* ================================================================
     책 머리말
     ================================================================ */
  function heroHtml(book) {
    return '<section class="rd-herobook" data-theme="' + esc(book.theme) + '">' +
      '<div class="rd-hb-cover">' + coverHtml(book, false, true) + '</div>' +
      '<div class="rd-hb-tx">' +
        '<div class="rd-hb-top">' +
          '<span class="rd-hb-step">' + esc(book.stepLabel + ' · ' + book.levelLabel) + '</span>' +
          '<span class="rd-hb-lvl">' + esc(book.gradeText) + '</span>' +
        '</div>' +
        '<h1 class="rd-hb-title">' + esc(book.title) + '</h1>' +
        '<p class="rd-hb-author">' + esc(book.author) + ' · ' + esc(book.genre || '') + '</p>' +
        '<p class="rd-hb-blurb">' + esc(book.blurb) + '</p>' +
      '</div>' +
    '</section>';
  }

  /* ================================================================
     ① 핵심 어휘 (10개) — 탭하면 ko-KR로 읽어 주기
     ================================================================ */
  function renderWords(book) {
    var list = (book.keyWords || []).map(function (w, i) {
      return '<article class="rd-word" data-word="' + i + '">' +
        '<div class="rd-word-head">' +
          '<span class="rd-word-no" aria-hidden="true">' + (i + 1) + '</span>' +
          '<b class="rd-word-w" data-say-word="' + i + '" role="button" tabindex="0" title="눌러서 읽어 주기">' + esc(w.word) + ' 🔊</b>' +
          '<span class="rd-word-pos">' + esc(w.pos) + '</span>' +
        '</div>' +
        '<p class="rd-word-def">' + esc(w.def) + '</p>' +
        '<p class="rd-word-ex" data-say-ex="' + i + '" role="button" tabindex="0" title="눌러서 예문 읽어 주기">' + esc(w.example) + '</p>' +
      '</article>';
    }).join('');
    return '<div class="rd-step1">' +
      '<div class="rd-band"><span class="rd-band-t">🔑 핵심 어휘</span><small>' + (book.keyWords || []).length + '개 · 단어나 예문을 누르면 소리로 읽어 줘요</small></div>' +
      '<p class="rd-guide">단어의 <b>뜻</b>과 <b>예문</b>을 소리 내어 한 번 읽어 보세요. 🔊 단어를 누르면 뜻까지, 예문을 누르면 예문을 읽어 줘요.</p>' +
      '<div class="rd-wordlist" id="rdWordList">' + list + '</div>' +
      '<div class="rd-nav">' +
        '<button type="button" class="rd-btn ghost" id="rdWordsPrev">← 책장</button>' +
        '<button type="button" class="rd-btn main" id="rdWordsNext">독서 퀴즈 →</button>' +
      '</div>' +
    '</div>';
  }
  function bindWords() {
    var book = curBook();
    var words = (book && book.keyWords) || [];
    $$('[data-say-word]').forEach(function (el) {
      var i = Number(el.getAttribute('data-say-word'));
      var w = words[i];
      var go = function () { speakKo(w.word + '. ' + w.def, el); };
      el.onclick = go;
      el.onkeydown = function (e) { if (e.key === 'Enter' || e.key === ' ') { if (e.preventDefault) e.preventDefault(); go(); } };
    });
    $$('[data-say-ex]').forEach(function (el) {
      var i = Number(el.getAttribute('data-say-ex'));
      var w = words[i];
      var go = function () { speakKo(w.example, el); };
      el.onclick = go;
      el.onkeydown = function (e) { if (e.key === 'Enter' || e.key === ' ') { if (e.preventDefault) e.preventDefault(); go(); } };
    });
    var pv = $('#rdWordsPrev'); if (pv) pv.onclick = backToShelf;
    var nx = $('#rdWordsNext'); if (nx) nx.onclick = function () { goStep(2); };
  }

  /* ================================================================
     ② 독서 퀴즈 (5문항 4지선다 · 오답 즉시 재도전 · 정답 즉시 해설)
     ================================================================ */
  function quizDotsHtml() {
    return '<span class="dots">' + [0, 1, 2, 3, 4].map(function (i) {
      var cls = 'dot';
      if (R.quiz.solved[i]) cls += ' ok';
      else if (R.quiz.firstTry[i] === false) cls += ' no';
      if (i === R.quiz.idx && !R.quiz.solved[i]) cls += ' on';
      return '<span class="' + cls + '"></span>';
    }).join('') + '</span>';
  }

  function renderQuiz(book) {
    var qs = book.quiz || [];
    var q = qs[R.quiz.idx] || qs[0];
    var solved = !!R.quiz.solved[R.quiz.idx];
    var picked = R.quiz.picked[R.quiz.idx];
    if (!q) return '<div class="rd-empty"><span class="em">🧠</span><b>이 책에는 아직 퀴즈가 없어요.</b></div>';

    var opts = q.options.map(function (o, i) {
      var cls = 'rd-opt', dis = '';
      if (solved) {
        if (i === q.answer) cls += ' ok';
        dis = ' disabled';
      } else if (picked === i) {
        cls += ' no'; dis = ' disabled';
      }
      return '<button type="button" class="' + cls + '" data-opt="' + i + '"' + dis + '>' +
        '<span class="rd-ol">' + 'ABCD'.charAt(i) + '</span><span class="rd-optx">' + esc(o) + '</span></button>';
    }).join('');

    var feed;
    if (solved) {
      feed = '<div class="rd-qfeed ok" id="rdQFeed">✅ 정답이에요!' + (R.quiz.firstTry[R.quiz.idx] ? ' 첫 시도에 맞혔어요!' : ' 다시 해 보고 맞혔어요!') +
        '<small>' + esc(q.explain) + '</small></div>';
    } else if (picked !== null && picked !== undefined) {
      feed = '<div class="rd-qfeed no" id="rdQFeed">아쉬워요 — 다시 한 번 생각해 보세요!' +
        '<small>책의 장면을 떠올리며 다른 답을 골라 보세요. 맞힐 때까지 몇 번이든 다시 고를 수 있어요.</small></div>';
    } else {
      feed = '<div class="rd-qfeed" id="rdQFeed" hidden></div>';
    }

    var allSolved = qs.length > 0 && R.quiz.solved.slice(0, qs.length).every(Boolean);
    var lastQ = R.quiz.idx >= qs.length - 1;
    var nextLabel = lastQ ? '독후감 →' : '다음 문제 →';

    return '<div class="rd-quiz">' +
      '<div class="rd-qtag">문제 ' + (R.quiz.idx + 1) + ' / ' + qs.length + ' · 독서 퀴즈' + quizDotsHtml() + '</div>' +
      '<section class="rd-quizcard">' +
        '<div class="rd-qkind">🧠 ' + esc(KIND_LABEL[q.kind] || q.kind || '퀴즈') + ' · ' + esc(book.title) + '</div>' +
        (domainOf(q) ? '<div class="rd-qtags"><span class="rd-domain" data-domain="' + esc(domainOf(q)) + '">' + esc(domainIcon(domainOf(q))) + ' ' + esc(domainLabel(domainOf(q))) + '</span></div>' : '') +
        '<h2 class="rd-quizq">' + esc(q.q) + '</h2>' +
        '<div class="rd-opts" id="rdOpts">' + opts + '</div>' +
        feed +
        (allSolved ? '<div class="rd-qfeed ok rd-quizdone">🎉 퀴즈 완료 — 첫 시도에 ' + firstTryScore() + ' / ' + qs.length + '문항 맞혔어요!</div>' +
          '<div class="rd-result">' +
            passBadgesHtml(firstTryScore(), qs.length, true) +
            '<div class="rd-result-h">📊 4영역 점수 <small>첫 시도 기준</small></div>' +
            domainBarsHtml(domainBars(book), false) +
          '</div>' : '') +
      '</section>' +
      '<div class="rd-nav">' +
        '<button type="button" class="rd-btn ghost" id="rdQuizPrev">← 핵심 어휘</button>' +
        (solved ? '<button type="button" class="rd-btn main" id="rdQuizNext">' + nextLabel + '</button>' : '') +
      '</div>' +
    '</div>';
  }

  function bindQuiz() {
    var book = curBook();
    var qs = (book && book.quiz) || [];
    var q = qs[R.quiz.idx];
    if (!q) return;
    $$('#rdOpts .rd-opt').forEach(function (b) {
      b.onclick = function () {
        if (R.quiz.solved[R.quiz.idx]) return;
        var i = Number(b.getAttribute('data-opt'));
        var first = R.quiz.firstTry[R.quiz.idx] === null && R.quiz.picked[R.quiz.idx] === null;
        if (i === q.answer) {
          R.quiz.solved[R.quiz.idx] = true;
          R.quiz.picked[R.quiz.idx] = i;
          if (R.quiz.firstTry[R.quiz.idx] === null) R.quiz.firstTry[R.quiz.idx] = first;
          R.justSaved = false;
          saveDraftSoon();
          render();
          toast(R.quiz.firstTry[R.quiz.idx] ? '✅ 정답! 첫 시도에 맞혔어요!' : '✅ 정답이에요!', 1500);
        } else {
          if (first) R.quiz.firstTry[R.quiz.idx] = false;
          R.quiz.picked[R.quiz.idx] = i;
          R.justSaved = false;
          saveDraftSoon();
          render();
          toast('아쉬워요 — 다시 골라 보세요!', 1500);
        }
      };
    });
    var pv = $('#rdQuizPrev'); if (pv) pv.onclick = function () { goStep(1); };
    var nx = $('#rdQuizNext');
    if (nx) nx.onclick = function () {
      if (R.quiz.idx < qs.length - 1) {
        R.quiz.idx++;
        saveDraftSoon();
        render();
        try { window.scrollTo(0, 0); } catch (e) {}
      } else {
        goStep(3);
      }
    };
  }

  /* ================================================================
     ③ 독후감 — 육하원칙 + 내 생각 7장 -> 한 문단
     ================================================================ */
  function gNorm(s) { return String(s === undefined || s === null ? '' : s).replace(/\s+/g, ' ').trim(); }
  function gStripEnd(s) { return gNorm(s).replace(/[\s,;:.!?]+$/, ''); }
  function gEndDot(s) {
    s = gNorm(s);
    if (!s) return '';
    if (/[.!?]$/.test(s)) return s;
    return s.replace(/[,;:]+$/, '') + '.';
  }
  /* 답을 썼다 = starter 보다 더 썼다 */
  function gAnswered(i) {
    var it = reportItems()[i];
    if (!it) return '';
    var val = gNorm(R.guided[i]);
    if (!val || val === gNorm(it.starter)) return '';
    return val;
  }
  /* 합쳐진 내 독후감 — 질문 순서대로 한 문장씩 (누가. 언제. 어디서. 무엇을. 어떻게. 왜. 내 생각.) */
  function reportSents() {
    var out = [];
    for (var i = 0; i < 7; i++) {
      var a = gAnswered(i);
      if (!a) continue;
      out.push({ kind: i === 6 ? 'op' : 'sum', ko: gEndDot(gStripEnd(a)) });
    }
    return out;
  }
  function mergedText() { return reportSents().map(function (s) { return s.ko; }).join(' '); }

  function reportSpansHtml(sents) {
    if (!sents.length) {
      return '<span class="rd-report-empty">위 7가지 질문에 한 줄씩 답해 보세요. 답을 적는 대로 내 독후감이 여기에 저절로 완성돼요!</span>';
    }
    return sents.map(function (s, i) {
      return '<span class="rd-msent' + (s.kind === 'op' ? ' op' : '') + '" data-rd-seq="' + i + '">' + esc(s.ko) + '</span>';
    }).join(' ');
  }

  function reportBoxHtml() {
    var sents = reportSents();
    return '<section class="rd-report' + (sents.length ? '' : ' is-empty') + '" id="rdReportBox" aria-live="polite">' +
      '<div class="rd-report-head">' +
        '<span class="rd-rh-t">✨ 내 독후감 완성!</span>' +
        '<span class="rd-rh-sub">누가 · 언제 · 어디서 · 무엇을 · 어떻게 · 왜 · 내 생각</span>' +
      '</div>' +
      '<p class="rd-report-text" id="rdReportText">' + reportSpansHtml(sents) + '</p>' +
      '<div class="rd-report-tools">' +
        '<button type="button" class="rd-btn ghost" id="rdReportListen">▶ 읽어 주기</button>' +
        '<button type="button" class="rd-btn main" id="rdReportNext">완독 기록 →</button>' +
      '</div>' +
      '<div class="rd-report-foot"><span class="rd-draftnote" id="rdDraftNote">' + (R.draftSaved ? '✓ 초안 저장됨' : '') + '</span></div>' +
    '</section>';
  }

  function reportCardHtml(it, i) {
    var role = String(it.role || '');
    var label = ROLE_BADGE[role] || role;
    var val = (R.guided[i] === undefined || R.guided[i] === null) ? String(it.starter || '') : String(R.guided[i]);
    var hintWords = (it.hintWords || []).map(function (w) {
      /* 읽기 전용 힌트 낱말 — <span>, 누가 눌러도 절대 입력칸에 들어가지 않는다 */
      return '<span class="rd-hintword">' + esc(w) + '</span>';
    }).join('');
    var field = (i >= 4)
      ? '<textarea class="rd-ginput rd-garea" data-guided-input="' + i + '" rows="2" autocomplete="off" autocapitalize="off" spellcheck="false"' +
          ' placeholder="' + esc(it.starter || '') + '" aria-label="' + esc(it.prompt || label) + '" data-starter="' + esc(it.starter || '') + '">' + esc(val) + '</textarea>'
      : '<input class="rd-ginput" data-guided-input="' + i + '" type="text" autocomplete="off" autocapitalize="off" spellcheck="false"' +
          ' value="' + esc(val) + '" placeholder="' + esc(it.starter || '') + '" aria-label="' + esc(it.prompt || label) + '" data-starter="' + esc(it.starter || '') + '">';
    return '<section class="rd-qcard" data-qcard="' + i + '" data-role="' + esc(role) + '">' +
      '<div class="rd-qtop">' +
        '<span class="rd-qbadge rd-qb-' + esc(role) + '">' + esc(label) + '</span>' +
        '<b class="rd-qprompt">' + esc(it.prompt || '') + '</b>' +
        '<span class="rd-qnum" aria-hidden="true">' + (i + 1) + '</span>' +
      '</div>' +
      (it.hint ? '<p class="rd-qhint"><span class="rd-hint-ic" aria-hidden="true">💡 힌트</span> <span class="rd-hint-text">' + esc(it.hint) + '</span></p>' : '') +
      field +
      '<div class="rd-grow">' +
        '<button type="button" class="rd-mic" data-mic-idx="' + i + '">🎤 말하기</button>' +
        (hintWords ? '<span class="rd-hintwords" aria-label="힌트 낱말 — 읽기 전용">' + hintWords + '</span>' : '') +
      '</div>' +
    '</section>';
  }

  function renderReport(book) {
    var items = book.report || [];
    return '<div class="rd-reportview">' +
      '<div class="rd-band"><span class="rd-band-t">✍️ 육하원칙 + 내 생각 독후감</span><small>7장에 한 줄씩 답하면 하나의 독후감으로 합쳐져요!</small></div>' +
      '<p class="rd-guide">각 질문에 <b>한 줄</b>씩 답해 보세요. <b>starter</b>는 미리 채워져 있어요 — <b>🎤 말하기</b>로 말하거나 이어서 적으면 돼요. <b>💡 힌트</b>와 점선 낱말은 <b>읽기만</b> 하는 도움말이라 눌러도 입력되지 않아요. 아래 <b>내 독후감</b>이 저절로 완성돼요.</p>' +
      '<div class="rd-qcards" id="rdReportCards">' + items.map(reportCardHtml).join('') + '</div>' +
      reportBoxHtml() +
      '<div class="rd-nav">' +
        '<button type="button" class="rd-btn ghost" id="rdRepPrev">← 독서 퀴즈</button>' +
        '<button type="button" class="rd-btn main" id="rdRepNext">완독 기록 →</button>' +
      '</div>' +
    '</div>';
  }

  function updateReportPreview() {
    var sents = reportSents();
    var txt = $('#rdReportText');
    var box = $('#rdReportBox');
    if (txt) txt.innerHTML = reportSpansHtml(sents);
    if (box) box.classList.toggle('is-empty', !sents.length);
  }

  function bindReport() {
    var book = curBook();
    var items = (book && book.report) || [];
    for (var s = 0; s < items.length; s++) {
      if (R.guided[s] === undefined || R.guided[s] === null) R.guided[s] = String(items[s].starter || '');
    }
    $$('#rdReportCards .rd-ginput').forEach(function (inp) {
      var i = Number(inp.getAttribute('data-guided-input'));
      var starter = inp.getAttribute('data-starter') || '';
      inp.addEventListener('focus', function () {
        if (gNorm(inp.value) === '' && starter) {
          inp.value = starter; R.guided[i] = starter;
          updateReportPreview(); saveDraftSoon();
        }
      });
      inp.addEventListener('input', function () {
        R.guided[i] = inp.value;
        R.justSaved = false;
        updateReportPreview();
        saveDraftSoon();
      });
    });
    $$('#rdReportCards [data-mic-idx]').forEach(function (b) {
      b.onclick = function () { startMic(Number(b.getAttribute('data-mic-idx')), b); };
    });
    var ls = $('#rdReportListen');
    if (ls) ls.onclick = function () {
      var sents = reportSents();
      if (!sents.length) { toast('먼저 질문에 답해 주세요 — 그러면 내 독후감을 읽어 줄게요!'); return; }
      playSeq(sents.map(function (x) { return x.ko; }), '#rdReportText');
    };
    var nx1 = $('#rdReportNext'); if (nx1) nx1.onclick = function () { if (reportSents().length) flushDraft(); goStep(4); };
    var pv = $('#rdRepPrev'); if (pv) pv.onclick = function () { goStep(2); };
    var nx2 = $('#rdRepNext'); if (nx2) nx2.onclick = function () { goStep(4); };
  }

  /* ---------- 🎤 말하기 (SpeechRecognition ko-KR · 추임새 자동 정리) ---------- */
  var FILLER = /^(음+|으음+|어+|아+|오+|우+|그+|저+|저기|뭐|약간|좀|그니까|그러니까|이제|일단|있잖아|아니)$/;
  function cleanSpeech(raw) {
    var s = String(raw === undefined || raw === null ? '' : raw).replace(/[\u200b-\u200d\ufeff]/g, '').replace(/\s+/g, ' ').trim();
    if (!s) return '';
    var toks = s.split(' ');
    var guard = 0;
    while (toks.length > 1 && guard < 8 && FILLER.test(toks[0].replace(/[.,?!~]/g, ''))) { toks.shift(); guard++; }
    if (toks.length > 1) {
      toks = toks.filter(function (t) { return !FILLER.test(t.replace(/[.,?!~]/g, '')); });
    }
    return toks.join(' ').replace(/\s+/g, ' ').trim();
  }
  function SR() { return window.SpeechRecognition || window.webkitSpeechRecognition || null; }
  function stopMic() {
    var m = R.mic;
    if (m && m.rec) {
      try { m.rec.onresult = null; m.rec.onerror = null; m.rec.onend = null; } catch (e) {}
      try { m.rec.abort ? m.rec.abort() : m.rec.stop(); } catch (e) {}
    }
    if (m && m.btn && m.btn.classList) { m.btn.classList.remove('on'); m.btn.textContent = '🎤 말하기'; }
    R.mic = { rec: null, btn: null, idx: 0 };
  }
  function finishMic() {
    var m = R.mic;
    if (m && m.btn && m.btn.classList) { m.btn.classList.remove('on'); m.btn.textContent = '🎤 말하기'; }
    R.mic.rec = null;
  }
  function applyMicText(idx, raw) {
    var txt = cleanSpeech(raw);
    if (!txt) return;
    var it = reportItems()[idx] || {};
    var starter = gNorm(it.starter);
    var cur = gNorm(R.guided[idx]);
    var nv;
    if (!cur || cur === starter) {
      if (starter && txt.indexOf(starter) === 0) nv = txt;
      else nv = gNorm(starter + ' ' + txt);
    } else if (cur.indexOf(txt) < 0) {
      nv = cur + ' ' + txt;
    } else {
      nv = cur;
    }
    R.guided[idx] = nv;
    R.justSaved = false;
    var inp = document.querySelector('#rdReportCards .rd-ginput[data-guided-input="' + idx + '"]');
    if (inp) inp.value = nv;
    updateReportPreview();
    saveDraftSoon();
    toast('“' + txt + '” 넣었어요!', 2200);
  }
  function startMic(idx, btn) {
    var Rec = SR();
    if (!Rec) { toast('이 브라우저에서는 말하기를 쓸 수 없어요. 직접 적어 주세요.', 2800); return; }
    stopAllSpeech();
    stopMic();
    var rec;
    try { rec = new Rec(); } catch (e) { toast('마이크를 켤 수 없어요. 직접 적어 주세요.'); return; }
    rec.lang = 'ko-KR';
    rec.interimResults = false;
    rec.continuous = false;
    rec.maxAlternatives = 1;
    R.mic = { rec: rec, btn: btn, idx: idx };
    if (btn) { btn.classList.add('on'); btn.textContent = '🎙️ 듣는 중…'; }
    rec.onresult = function (ev) {
      var txt = '';
      try { txt = ev.results[0][0].transcript || ''; } catch (e) {}
      applyMicText(idx, txt);
    };
    rec.onerror = function (ev) {
      var er = ev && ev.error;
      if (er === 'not-allowed' || er === 'service-not-allowed' || er === 'audio-capture') toast('마이크를 허락해 주세요.', 2800);
      else if (er !== 'no-speech' && er !== 'aborted') toast('잘 듣지 못했어요. 다시 말해 보세요!', 2400);
      finishMic();
    };
    rec.onend = function () { finishMic(); };
    try { rec.start(); } catch (e) { finishMic(); }
  }

  /* ================================================================
     ④ 완독 기록 — 별점 · 완독 날짜 · 내 책장에 저장
     ================================================================ */
  function renderStars(n) {
    var out = '';
    for (var i = 1; i <= 5; i++) {
      out += '<button type="button" class="rd-star' + (i <= n ? ' on' : '') + '" data-star="' + i + '" aria-pressed="' + (i <= n ? 'true' : 'false') + '" aria-label="별 ' + i + '개">' + (i <= n ? '★' : '☆') + '</button>';
    }
    return out;
  }

  function renderLog(book) {
    var qs = book.quiz || [];
    var saved = Store ? Store.findByBook(R.student.id, book.id) : null;
    var note = saved
      ? '✅ 내 책장에 저장했어요 — ' + dateKo(saved.date) + '. 선생님이 도장을 찍어 줄 거예요!'
      : '';
    return '<div class="rd-logview">' +
      '<div class="rd-band"><span class="rd-band-t">📖 완독 기록</span><small>' + esc(book.title) + '</small></div>' +
      '<p class="rd-guide">이 책에 <b>별점</b>을 주고 <b>완독 날짜</b>를 확인한 뒤 <b>내 책장에 저장</b>하세요. 저장하면 책장에 ✅ 완독 표시가 붙어요.</p>' +
      '<section class="rd-panel rd-logpanel">' +
        '<div class="rd-lb">⭐ 내 별점 <small>별을 눌러 1~5점</small></div>' +
        '<div class="rd-stars" id="rdStars" role="group" aria-label="별점">' + renderStars(R.rating) + '</div>' +
        '<div class="rd-lbrate" id="rdStarNote">' + (R.rating ? starStr(R.rating) + ' ' + R.rating + ' / 5' : '별을 눌러 이 책을 평가해 주세요!') + '</div>' +
        '<div class="rd-lb rd-lb2">📅 완독한 날</div>' +
        '<input class="rd-dateinput" id="rdDate" type="date" value="' + esc(R.finishDate || todayISO()) + '" aria-label="완독한 날">' +
        '<div class="rd-logrows">' +
          '<span class="rd-logrow">🧠 퀴즈 첫 시도 <b id="rdLogQuiz">' + firstTryScore() + ' / ' + qs.length + '</b></span>' +
          '<span class="rd-logrow">📝 내 독후감 <b id="rdLogReport">' + (reportSents().length ? reportSents().length + ' / 7문장' : '아직 비어 있어요') + '</b></span>' +
        '</div>' +
        passBadgesHtml(firstTryScore(), qs.length, true) +
        '<div class="rd-result-h">📊 4영역 점수 <small>첫 시도 기준</small></div>' +
        domainBarsHtml(domainBars(book), false) +
        '<button type="button" class="rd-btn main block" id="rdSave" style="margin-top:12px">' + (saved ? '💾 내 책장에 다시 저장' : '💾 내 책장에 저장') + '</button>' +
        '<button type="button" class="rd-btn ghost block" id="rdCopy" style="margin-top:8px">📋 코카톡 리포트 복사</button>' +
        '<p class="rd-savednote" id="rdSavedNote"' + (note ? '' : ' hidden') + '>' + esc(note) + '</p>' +
      '</section>' +
      '<div class="rd-nav">' +
        '<button type="button" class="rd-btn ghost" id="rdLogPrev">← 독후감</button>' +
        '<button type="button" class="rd-btn ghost" id="rdLogShelf">📚 책장</button>' +
      '</div>' +
      bookshelfHtml() +
    '</div>';
  }

  function bindLog() {
    var book = curBook();
    var qs = (book && book.quiz) || [];
    $$('#rdStars .rd-star').forEach(function (b) {
      b.onclick = function () {
        R.rating = Number(b.getAttribute('data-star'));
        $$('#rdStars .rd-star').forEach(function (x) {
          var n = Number(x.getAttribute('data-star'));
          var on = n <= R.rating;
          x.classList.toggle('on', on);
          x.setAttribute('aria-pressed', on ? 'true' : 'false');
          x.textContent = on ? '★' : '☆';
        });
        var note = $('#rdStarNote');
        if (note) note.textContent = starStr(R.rating) + ' ' + R.rating + ' / 5';
        R.justSaved = false;
        saveDraftSoon();
      };
    });
    var dt = $('#rdDate');
    if (dt) dt.addEventListener('change', function () { R.finishDate = dt.value || todayISO(); R.justSaved = false; saveDraftSoon(); });
    var sv = $('#rdSave');
    if (sv) sv.onclick = function () { saveLog(book, qs); };
    var cp = $('#rdCopy');
    if (cp) cp.onclick = function () { copyReport(liveEntry(book, qs)); };
    var pv = $('#rdLogPrev'); if (pv) pv.onclick = function () { goStep(3); };
    var sh = $('#rdLogShelf'); if (sh) sh.onclick = backToShelf;
  }

  function saveLog(book, qs) {
    if (!R.rating) { toast('⭐ 별을 먼저 눌러 이 책을 평가해 주세요!', 2400); return; }
    var gAns = {};
    for (var i = 0; i < 7; i++) gAns['g' + i] = R.guided[i] || '';
    var saved = Store.saveEntry(R.student.id, {
      id: R.entryId || '',
      bookId: book.id, title: book.title, author: book.author,
      step: book.step, stepLabel: book.stepLabel, level: book.level, levelLabel: book.levelLabel, gradeText: book.gradeText,
      emoji: book.emoji, theme: book.theme,
      date: R.finishDate || todayISO(),
      rating: R.rating,
      guided: R.guided.slice(),
      answers: gAns,
      report: mergedText(),
      quiz: { total: qs.length || 5, firstTry: firstTryScore(), domains: domainBars(book), score: scorePct(firstTryScore(), qs.length || 5) },
      status: 'pending'
    });
    if (!saved) { toast('저장하지 못했어요. 한 번 더 눌러 주세요!'); return; }
    R.entryId = saved.id;
    if (R.draftTimer) { clearTimeout(R.draftTimer); R.draftTimer = null; }
    R.justSaved = true;
    Store.clearDraft(R.student.id, book.id);
    R.draftSaved = false;
    toast('내 책장에 저장했어요! 🎉', 2400);
    render();
    try { window.scrollTo(0, 0); } catch (e) {}
  }

 /* ================================================================
     읽어 주기 — Web Speech(speechSynthesis) ko-KR · 비용 0원
     ================================================================ */
  function domainSummary(stat) {
    return DOMAINS.map(function (d) {
      var s = stat[d.id] || { ok: 0, total: 0 };
      return s.total ? d.label + ' ' + s.ok + '/' + s.total : d.label + ' –';
    }).join(' · ');
  }
  /* 📋 코카톡 리포트 — 책·단계·퀴즈 점수·4영역·별점·완독일·독후감 미리보기 */
  function reportTextOf(e) {
    if (!e) return '';
    var q = e.quiz || {};
    var total = Number(q.total || 5), first = Number(q.firstTry || 0);
    var pct = scorePct(first, total);
    var lines = [];
    lines.push('[국어끝판왕 독서] ' + (e.studentName || '우리 아이') + ' · ' + dateKo(e.date));
    lines.push('📖 ' + (e.title || '') + ' (' + (e.author || '') + ') · ' + (e.stepLabel || '') + ' ' + (e.levelLabel || ''));
    lines.push('🧠 독서 퀴즈 첫 시도 ' + first + '/' + total + ' · ' + pct + '점 (' +
      (pct >= PASS.passScore ? '통과' : '통과까지 ' + (PASS.passScore - pct) + '점') + ')' +
      (pct >= PASS.noteScore ? ' · 독서노트 완성 추천' : ''));
    if (q.domains) lines.push('📊 4영역: ' + domainSummary(q.domains));
    lines.push('⭐ 별점 ' + Number(e.rating || 0) + '/5' + (e.stamp ? ' · 🏅 ' + (STAMP_LABEL[e.stamp] || e.stamp) : ''));
    if (e.comment) lines.push('💬 ' + e.comment);
    if (e.report) lines.push('📝 내 독후감: ' + e.report);
    lines.push('— 수학을풀다학원 · 국어끝판왕 독서');
    return lines.join('\n');
  }
  /* 아직 저장 전인 지금 화면 상태를 저장 기록 모양으로 */
  function liveEntry(book, qs) {
    var saved = Store ? Store.findByBook(R.student.id, book.id) : null;
    var base = saved || {};
    return {
      studentName: R.student.name, date: R.finishDate || todayISO(),
      title: book.title, author: book.author, stepLabel: book.stepLabel, levelLabel: book.levelLabel,
      rating: R.rating, report: mergedText(), stamp: base.stamp || '', comment: base.comment || '',
      quiz: { total: qs.length || 5, firstTry: firstTryScore(), domains: domainBars(book) }
    };
  }
  function copyText(txt, done) {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(txt).then(function () { done(true); }, function () { done(fallbackCopy(txt)); });
        return;
      }
    } catch (e) {}
    done(fallbackCopy(txt));
  }
  function fallbackCopy(txt) {
    try {
      var ta = document.createElement('textarea');
      ta.value = txt; ta.style.position = 'fixed'; ta.style.left = '-9999px';
      document.body.appendChild(ta); ta.select();
      var ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return !!ok;
    } catch (e) { return false; }
  }
  function copyReport(e) {
    if (!e) return;
    copyText(reportTextOf(e), function (ok) {
      toast(ok ? '📋 코카톡 리포트를 복사했어요!' : '복사하지 못했어요. 길게 눌러 직접 복사해 주세요.', 2400);
    });
  }

  /* ================================================================
     읽어 주기 — Web Speech(speechSynthesis) ko-KR · 비용 0원
     ================================================================ */
  function ttsSupported() {
    return !!(window.speechSynthesis && typeof window.SpeechSynthesisUtterance === 'function');
  }
  function pickKoVoice() {
    try {
      var vs = window.speechSynthesis.getVoices() || [];
      for (var i = 0; i < vs.length; i++) if (/^ko/i.test(vs[i].lang || '')) return vs[i];
    } catch (e) {}
    return null;
  }
  function clearSpeakMark() {
    if (R.speaking && R.speaking.classList) R.speaking.classList.remove('spk-on');
    R.speaking = null;
  }
  function stopAllSpeech() {
    R.seq = null;
    if (R.seqTimer) { clearInterval(R.seqTimer); R.seqTimer = null; }
    try { if (window.speechSynthesis) window.speechSynthesis.cancel(); } catch (e) {}
    clearSpeakMark();
  }
  function speakKo(text, el, onDone, keepSeq) {
    if (!ttsSupported()) { toast('이 기기에서는 소리를 읽어 줄 수 없어요.', 2400); return false; }
    var t = String(text || '').trim();
    if (!t) { if (onDone) onDone(); return false; }
    if (keepSeq) { try { window.speechSynthesis.cancel(); } catch (e) {} clearSpeakMark(); }
    else stopAllSpeech();
    var u = new window.SpeechSynthesisUtterance(t);
    u.lang = 'ko-KR';
    var v = pickKoVoice();
    if (v) u.voice = v;
    u.rate = 0.95; u.pitch = 1.0;
    if (el) { clearSpeakMark(); R.speaking = el; if (el.classList) el.classList.add('spk-on'); }
    var ended = false;
    function done() {
      if (ended) return; ended = true;
      if (R.speaking === el) clearSpeakMark();
      if (onDone) onDone();
    }
    u.onend = done;
    u.onerror = done;
    try { window.speechSynthesis.speak(u); } catch (e) { done(); return false; }
    return true;
  }
  function playSeq(list, containerSel) {
    if (!ttsSupported()) { toast('이 기기에서는 소리를 읽어 줄 수 없어요.', 2400); return; }
    if (!list || !list.length) return;
    stopAllSpeech();
    var token = Date.now();
    R.seq = token;
    playSeqAt(list, containerSel, 0, token);
  }
  function playSeqAt(list, containerSel, i, token) {
    if (R.seq !== token) return;
    if (i >= list.length) { R.seq = null; return; }
    var box = $(containerSel);
    var els = box ? box.querySelectorAll('[data-rd-seq]') : [];
    var el = els[i] || null;
    var ok = speakKo(list[i], el, function () {
      if (R.seq !== token) return;
      setTimeout(function () { if (R.seq === token) playSeqAt(list, containerSel, i + 1, token); }, 120);
    }, true);
    if (!ok) { if (R.seq === token) playSeqAt(list, containerSel, i + 1, token); }
  }

  /* ================================================================
     render · boot
     ================================================================ */
  function render() {
    paintChrome();
    var stage = $('#rdStage');
    if (!stage) return;
    if (!DATA) {
      stage.innerHTML = '<div class="rd-empty"><span class="em">📖</span><b>책 자료를 불러오지 못했어요.</b><span>화면을 새로고침해 주세요.</span></div>';
      return;
    }
    if (R.view === 'shelf') {
      stage.innerHTML = renderShelf();
      bindShelf();
    } else {
      var book = curBook();
      if (!book) { R.view = 'shelf'; render(); return; }
      var body = '';
      if (R.step === 1) body = renderWords(book);
      else if (R.step === 2) body = renderQuiz(book);
      else if (R.step === 3) body = renderReport(book);
      else body = renderLog(book);
      stage.innerHTML = heroHtml(book) + body;
      if (R.step === 1) bindWords();
      else if (R.step === 2) bindQuiz();
      else if (R.step === 3) bindReport();
      else bindLog();
    }
  }

  function boot() {
    if (!window.READING_BOOKS) {
      var stage0 = $('#rdStage');
      if (stage0) stage0.innerHTML = '<div class="rd-empty"><span class="em">📖</span><b>책 자료를 불러오지 못했어요.</b><span>화면을 새로고침해 주세요.</span></div>';
      return;
    }
    DATA = window.READING_BOOKS;
    if (!Store) { toast('저장소를 준비하지 못했어요. 화면을 새로고침해 주세요.'); }
    R.student = Store ? Store.currentStudent() : { id: 'guest', name: '친구' };
    if (Store && R.student.name && R.student.name !== '친구') Store.rememberName(R.student.name);
    R.filter = (Store && Store.loadFilter && Store.loadFilter()) || 'all';
    R.finishDate = todayISO();

    var back = $('#rdBack');
    if (back) back.onclick = function (e) { if (e && e.preventDefault) e.preventDefault(); onBack(); };
    bindWarmup();
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) { stopAllSpeech(); stopMic(); closeWarmup(); if (R.draftTimer) { clearTimeout(R.draftTimer); R.draftTimer = null; } flushDraft(); }
    });
    window.addEventListener('beforeunload', function () { try { stopAllSpeech(); } catch (e) {} try { flushDraft(); } catch (e) {} });
    if (ttsSupported()) { try { window.speechSynthesis.getVoices(); } catch (e) {} }

    /* 책 바로 열기: reading.html#<bookId> */
    try {
      var h = String(location.hash || '').replace(/^#/, '');
      if (h && bookById(h)) { openBook(h); return; }
    } catch (e) {}
    render();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();

  /* 검증용 — 화면 코드는 이 값을 쓰지 않는다 */
  window.ReadingApp = {
    state: R,
    render: render,
    openBook: openBook,
    goStep: goStep,
    backToShelf: backToShelf,
    setFilter: function (id) { R.filter = id; render(); },
    reportSents: reportSents,
    mergedText: mergedText,
    cleanSpeech: cleanSpeech,
    domainBars: domainBars,
    reportTextOf: reportTextOf,
    openWarmup: openWarmup,
    closeWarmup: closeWarmup,
    eye: eye,
    PASS: PASS,
    DOMAINS: DOMAINS,
    playSeq: playSeq,
    speakKo: speakKo,
    stopSpeech: stopAllSpeech,
    startMic: startMic,
    stopMic: stopMic,
    saveLog: saveLog,
    STAMP_LABEL: STAMP_LABEL
  };
})();

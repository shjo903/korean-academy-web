/* 학생 화면 — 로그인 · 과목/단원 · 5단계 학습 · 게임 · 리포트
   서버 저장/출석/알림은 KorStore 하나만 거친다. */
(function () {
  var U = window.KorUtil;
  var Store = window.KorStore;
  var cfg = window.KOR_CONFIG || {};
  var UNITS = window.KOR_UNITS || {};
  var SUBJECTS = window.KOR_SUBJECTS || [];
  var ENCY = window.KOR_ENCY || { sci: [], soc: [], his: [] };

  var view = 'login';
  var subject = 'ele';
  var unit = null;
  var engine = null;
  var last = null;              /* 마지막 채점 결과(feedback) */
  var pins = '';
  var startedAt = 0;
  var timerId = null;
  var elapsed = 0;
  var listLocked = false;
  var restUnlocked = false;
  var fsOptOut = false;
  var awayAt = 0;
  var awaySentAt = 0;
  var lastActivity = 0;
  var idleTimer = null;
  var game = null;
  var gameType = '';
  var gameTimer = null;
  var sprintLock = false;       /* 보기를 고른 뒤 채점 표시 중 — 타이머·터치 잠금 */
  var sprintFb = null;          /* { ok, pick, gain, timeout } — 0.5초 동안 보여 줄 채점 결과 */
  var sprintAdvanceId = null;
  var matchLock = false;        /* 맞춤·오답 반짝임 동안 터치·타이머 잠금 */
  var matchFlash = null;        /* { ok, left, right } — 0.32초 초록/빨강 표시 */
  var matchTimerId = null;
  var balloonRaf = null;        /* 🎈 풍선 낙하 requestAnimationFrame 핸들 — 화면을 떠날 때 반드시 취소 */
  var balloonLast = 0;          /* 직전 프레임 시각(ms) — 프레임 간 실제 경과 시간만큼 내려보낸다 */
  var balloonLock = false;      /* 정답을 터트린 뒤 펑 애니메이션 동안 다른 풍선 터치 잠금 */
  var balloonPoppedId = null;   /* 펑 애니메이션이 끝나면 하늘에서 지울 풍선 id */
  var balloonAdvanceId = null;
  /* 2026-12-03 새 게임 3종 — 카드 뒤집기 · 코카 간식 행맨 · 코카와 틱택토 */
  var memoryLock = false;       /* 맞춤 반짝임·오답 뒤집기 동안 터치 잠금 */
  var memoryWrong = null;       /* 잠깜 보여 줄 틀린 두 장의 자리 */
  var memoryTimerId = null;
  var hangLock = false;         /* 채점 표시 동안 칩 잠금 */
  var hangFb = null;            /* { ok, word, gain } — 1초 남짓 보여 줄 채점 결과 */
  var hangReveal = false;       /* 간식을 다 먹어 실패한 단어의 정답 공개 */
  var hangShake = -1;           /* 방금 틀린 칩 */
  var hangTimerId = null;
  var tttFb = null;             /* { ok, pick, answer, cell, quiz } — 칸 채점 표시 */
  var tttTimerId = null;
  var tlNextId = null;          /* 연표 — 한 판을 맞힌 뒤 다음 판으로 넘어가는 짧은 대기 */
  var tlPreviewId = null;       /* 연표 — 정답 순서를 보여 주는 5초 타이머 */
  var tlPrevStop = null;        /* 연표 — 남은 초 표시 갱신 정지 함수 */
  /* 2026-12-03 게임 공통 0.01초 제한시간 — 모든 게임에 적용(사용자 지정) */
  var gclk = { limit: 0, left: 0, active: false, paused: false, startAt: 0, label: '', firing: false, onTimeout: null, kind: '' };
  var gTickId = null, gPaintId = null;
  var gameMenuShown = false;    /* 게임 모음 화면에 있는지 — 나가기 버튼이 모음/홈을 가른다 */
  /* 2026-12-03 👑 게임 끝판왕 · 🔒 학생 진도 잠금 · 🙋 선생님 호출 */
  var finale = null;            /* { unit, stages[], idx, results[], startedAt, done } — 끝판왕 진행 상태 */
  var finaleTimerId = null;     /* 스테이지 요약 뒤 자동으로 다음 스테이지로 넘어가는 타이머 */
  /* 2026-12-03 🔁 개별 게임 2판 — 게임 모음에서 고른 게임은 2판을 이어서 한다 */
  var solo = null;              /* { type, unit, rounds:[{raw,total,…}], startedAt, done, blotted } */
  /* 2026-12-03 z7 사용자 지정 — "나가기 = 직전 화면, 🏠 = 홈".
     게임 묶음(모음)에 어디서 들어왔는지 기억해 두고 ← 나가기로 그 화면에 돌아간다. */
  var gameFrom = 'home';        /* 'home' | 'lesson' */
  var soloTimerId = null;       /* 1판 요약 뒤 2판을 자동으로 시작하는 타이머 */
  var assign = null;            /* 선생님이 배정한 진도 — 없으면 지금처럼 자유롭게 고른다 */
  var assignReady = false;      /* 배정 불러오기 끝 */
  var pendingUnit = '';         /* ?unit= 깊은 링크로 열려던 단원 — 배정을 확인한 뒤 연다 */
  var teacherOpenUntil = 0;     /* 🙋 선생님 인증으로 잠금이 풀린 시각(ms) */
  var teacherTimerId = null;
  var teacherWhy = '';          /* 인증 창이 뜬 이유(안내 문구) */
  var hangMsg = '';             /* 행맨 — 코카 말풍선 */
  var hangEat = false;          /* 행맨 — 방금 한 입 먹은 연출 */
  var hangEatCount = 0;         /* 행맨 — 이번 단어에서 먹은 간식 수 */
  var hangEatId = null;         /* 행맨 — 코카 냠냠 연출을 걷는 타이머 */
  var audioCtx = null;
  var essayDraft = '';
  var lastAct = '';             /* 마지막 채점을 만든 동작(hook·blank·ox·fix·mc·retry·twin·essay·timeout …) */
  var missKey = '';             /* 오각별 도장을 찍어 둔 문항 키 — 다음 문항으로 가면 지운다 */
  var customLimits = null;      /* 선생님이 학생 설정에 저장한 단계별 제한시간(kor:settings.limits) */
  var customGames = null;       /* 선생님이 저장한 게임 설정(kor:settings.games) — KorGames 에 그대로 적용 */
  var qTimer = { key: '', limit: 0, left: 0, active: false, firing: false, blocked: '', spec: null, startAt: 0 };
  var qInterval = null;
  var qPaint = null;            /* 40ms 마다 0.01초까지 다시 그리는 표시 타이머(2026-12-03) */
  var autoId = null;
  var autoDue = 0;
  var AUTO_NEXT_MS = 900;
  /* 해설·오답 풀이를 읽는 시간 — 글을 읽을 여유를 주고 넘어간다 (2026-12-06 사용자 지시) */
  var EXPLAIN_MS = 8000;
  /* ------------------------------------------------------------------
     2026-12-09 사용자 지시 — 프라이빗노트처럼 '찍기 방지'.
     4지·5지선다 문제가 화면에 뜨면 5초 동안 보기를 가리고,
     그동안 문제를 먼저 읽게 한다. 5초가 지나면 보기가 나타난다.
     OX·쪼개기·해설·결과 화면처럼 보기 고르기가 아닌 화면에는 쓰지 않는다.
     ------------------------------------------------------------------ */
  var HOLD_MS = 5000;
  var hold = { key: '', tkey: '', until: 0, id: null, done: {} };
  /* 2026-12-09 사용자 지시 — "풀이 읽기 시간 측정도 좋네"
     틀려서 해설·풀이가 열려 있던 시간(초)을 재서 학습 기록에 남긴다. */
  var explain = { at: 0, key: '' };
  var exLog = [];                 /* 이번 수업에서 해설을 읽은 시간들 */
  var EX_STORE = 'kor.explain.v1.';
  var exSyncTimer = null, exSyncValue = null;
  var highlights = [];
  var penMode = false;
  var myAttempts = [];
  var attendance = null;
  var attendanceReady = false;   /* 오늘 등원 기록 확인 끝 */
  var attemptsReady = false;     /* 오늘까지의 학습 기록 불러오기 끝 */
  var finished = false;
  var preview = false;          /* 원장님·선생님 계정으로 연 미리보기 — 기록·알림·출석 저장 안 함 */
  var previewStudent = { id: 'preview-admin', name: '원장님', login_id: 'admin', grade: '', class_name: '' };
  /* =====================================================================
     🧪 원장님 기기 (2026-12-14 원장님 #73770)
     · 로그인 없이 누구나 들어가던 ?demo=1 체험은 '원장님 기기'에서만 열린다.
     · 원장님이 로그인 화면 [원장님·선생님 계정으로 열기]에 원장님 번호(010-8157-2002)를
       한 번 넣으면 이 기기에 표시(localStorage kor.dir.v1)가 남고, 그 세션이 저장되어
       폰에서 앱을 다시 열어도 로그인 없이 체험모드(미리보기)로 바로 들어온다.
     · 홈 위 [🧪 체험모드] 한 줄로 켜고 끈다. */
  var DIR_KEY = 'kor.dir.v1';
  var DIR_CODE = '01081572002';                 /* 원장님 번호 — 하이픈·공백은 빼고 비교 */
  function dirDevice(){ try { return window.localStorage.getItem(DIR_KEY) === '1'; } catch (e) { return false; } }
  function setDirDevice(on){
    try { if (on) window.localStorage.setItem(DIR_KEY, '1'); else window.localStorage.removeItem(DIR_KEY); } catch (e) {}
  }
  function dirCodeOk(v){ return String(v || '').replace(/\D/g, '') === DIR_CODE; }
  function localDev(){
    try { return /^(localhost|127\.0\.0\.1|0\.0\.0\.0)$/.test(String((window.location && window.location.hostname) || '')); } catch (e) { return false; }
  }
  /* 🔁 누적오답 (2026-12-26 새 원칙 #127106·#127120·#127153) — 수업 차시 반복 · 연속 OOO · 순환 로테이션 · 마칠 때 마무리 오답 테스트(최대 10) */
  var RV = window.KorReview || null;
  var reviewState = null;       /* 서버(kor:review)에 저장하는 누적오답 큐 */
  var reviewSaveTimer = null;
  var reviewBusy = false;       /* 시작 복습을 확인하는 중 — openUnit 재진입을 막는다 */
  var wrongToday = [];          /* 이번 단원에서 한 번이라도 틀린 문항 — 마칠 때 마무리 오답 테스트 */
  var finalTest = null;         /* 마무리 오답 테스트 결과 { correct, total, skipped } */
  var finalTestDone = false;
  var finalTesting = false;     /* 마무리 오답 테스트 화면이 떠 있는 동안 결과 화면으로 넘어가지 않게 */
  var reviewTargets = null;     /* 누적오답 대상 ON/OFF — 교재·유형별 (#127188, 국어 기본 전부 OFF) */

  var ACTIVE_KEY = 'kor.active.v1';
  var BUILD = 'v1216-a';         /* 배포 버전 — 로그인·홈 화면에 표시해 최신 반영 여부를 눈으로 확인 */
  function snapKey(uid_) { return 'kor.snap.v1.' + (Store.session() && Store.session().student ? Store.session().student.id : 'anon') + '.' + uid_; }

  function $(id) { return document.getElementById(id); }
  /* 과목 테마 — 고른 과목 1색 계열로 화면 전체의 CSS 변수를 갈아끼운다(2026-12-03).
     홈의 과목 탭에서만 세 과목 색이 나란히 보이고, 학습·게임·대백과 화면은 그 과목 1색으로 통일된다. */
  var ACCENT_VARS = [
    ['--acc', 'color'], ['--acc-soft', 'soft'], ['--acc-soft2', 'soft2'], ['--acc-mid', 'mid'],
    ['--acc-deep', 'deep'], ['--acc-deep2', 'deep2'], ['--acc-tint', 'tint'], ['--acc-glow', 'glow'],
    ['--acc-ink', 'deep']
  ];
  function setAccent(s) {
    if (!s) return;
    try {
      var root = document.documentElement;
      if (root && root.style && root.style.setProperty) {
        for (var i = 0; i < ACCENT_VARS.length; i++) {
          var v = s[ACCENT_VARS[i][1]];
          if (v) root.style.setProperty(ACCENT_VARS[i][0], v);
        }
      }
      /* 폰 브라우저 상단 띠 색도 학년군 딥톤으로 — index.html 의 기본값(코랄)을 바꿔 둔다 */
      if (document.querySelector && document.querySelector('meta[name="theme-color"]')) {
        document.querySelector('meta[name="theme-color"]').setAttribute('content', s.deep || s.color || '#20594B');
      }
    } catch (e) {}
  }
  function show(id, on) { var n = $(id); if (n) n.hidden = !on; }

  /* =====================================================================
     2026-12-15 세븐 파스텔 — 화면마다 연한 파스텔 한 톤 (한 화면은 한 색)
     data-tone 이 seven.css 의 --tone/--tone-bg/--tone-ink 를 바꾸고, 화면 안의
     --acc 계열(버튼·칩·카드)도 같은 톤으로 따라온다.
     ===================================================================== */
  /* 학습 머리의 ⋯ 서랍 — 화면을 옮기면 저절로 접힌다 */
  function sevSheetPaint(btnId, sheetId, scrimId) {
    var s = $(sheetId), b = $(btnId), sc = $(scrimId);
    if (s) { s.hidden = true; s.setAttribute('aria-hidden', 'true'); }
    if (b) b.setAttribute('aria-expanded', 'false');
    if (sc) sc.hidden = true;
  }
  function lessonSheetPaint() {
    sevSheetPaint('lessonMoreBtn', 'lessonMoreSheet', 'lessonScrim');
    sevSheetPaint('gameMoreBtn', 'gameMoreSheet', 'gameScrim');
    sevSheetPaint('reportMoreBtn', 'reportMoreSheet', 'reportScrim');
  }

  var SEV_STAGE_TONE = { hook: 'lavender', concept: 'sky', blank: 'sage', ox: 'orange',
                         mc: 'blueberry', essay: 'rose', done: 'blueberry' };
  var SEV_VIEW_TONE = { loginView: 'lavender', homeView: 'blueberry', lessonView: 'blueberry',
                        reportView: 'sky', gameView: 'yellow', encyView: 'pink' };
  function sevTone(el, name) {
    if (!window.Seven || !el) return;
    Seven.setTone(el, name);
  }
  function sevPaintViews() {
    if (!window.Seven) return;
    Object.keys(SEV_VIEW_TONE).forEach(function (id) { sevTone($(id), SEV_VIEW_TONE[id]); });
  }
  function sevPaintLesson(cur) {
    if (!window.Seven || !cur) return;
    var v = $('lessonView');
    if (cur.stage === 'concept') { Seven.setTone(v, Seven.toneAt((cur.idx || 0) + 1)); return; }   /* 카드마다 9색 순환 */
    Seven.setTone(v, SEV_STAGE_TONE[cur.stage] || 'blueberry');
  }

  /* 지문은 마침표 뒤에서 줄을 바꿔 읽기 쉽게 (원칙 3).
     단원을 처음 열 때 한 번만 바꿈으로써 화면과 지그재그 구멍의 자리 계산이
     같은 글자를 쓰게 한다(buildCloze 는 인라인 <br>을 문단 경계로 본다). */
  function sevSentenceBreak(html) {
    var src = String(html == null ? '' : html);
    if (src.length < 24 || src.indexOf('<br') >= 0) return src;
    var out = '', i = 0, n = src.length, inTag = false;
    while (i < n) {
      var ch = src.charAt(i);
      if (ch === '<') { inTag = true; out += ch; i += 1; continue; }
      if (ch === '>') { inTag = false; out += ch; i += 1; continue; }
      if (!inTag && (ch === '.' || ch === '!' || ch === '?')) {
        var j = i + 1;
        while (j < n && '”’」』)'.indexOf(src.charAt(j)) >= 0) j += 1;
        var k = j;
        while (k < n && src.charAt(k) === ' ') k += 1;
        var nx = src.charAt(k), prev = src.charAt(i - 1);
        /* 숫자 뒤(1. 2.)·숫자 앞은 줄을 바꾸지 않는다 */
        if (k > j && nx && !/[0-9]/.test(nx) && !/[0-9]/.test(prev)) {
          out += src.slice(i, j) + '<br>';
          i = k;
          continue;
        }
      }
      out += ch; i += 1;
    }
    return out;
  }
  function sevFormatUnit(u) {
    if (!u || u.__sevFmt) return u;
    u.__sevFmt = 1;
    (u.concepts || []).forEach(function (c) { if (c && typeof c.b === 'string') c.b = sevSentenceBreak(c.b); });
    return u;
  }
  function esc(v) { return U.esc(v); }
  /* 🎤 마이크 닮은 소리 보정(js/ko-mic-fuzzy.js) — 정답 후보를 입력칸에 붙여 둔다(제출 전 직접 수정 가능) */
  function koTargetsAttr() {
    var list = [], i, j, s;
    for (i = 0; i < arguments.length; i++) {
      var v = arguments[i];
      if (v === null || v === undefined) continue;
      if (Object.prototype.toString.call(v) === '[object Array]') {
        for (j = 0; j < v.length; j++) { s = String(v[j] === null || v[j] === undefined ? '' : v[j]).trim(); if (s) list.push(s); }
      } else { s = String(v).trim(); if (s) list.push(s); }
    }
    return list.length ? ' data-ko-targets="' + esc(JSON.stringify(list)) + '"' : '';
  }
  function koKeywordsAttr(keywords) {
    var list = [];
    (keywords || []).forEach(function (k) {
      if (k && typeof k === 'object') {
        if (k.k) list.push(String(k.k));
        (k.aliases || []).forEach(function (a) { if (a) list.push(String(a)); });
      } else if (k) list.push(String(k));
    });
    return list.length ? ' data-ko-keywords="' + esc(JSON.stringify(list)) + '"' : '';
  }
  function toast(msg, kind) {
    var t = $('toast');
    if (!t) return;
    t.textContent = msg;
    t.className = 'toast on' + (kind ? ' ' + kind : '');
    if (window.setTimeout) window.setTimeout(function () { t.className = 'toast'; }, 2600);
  }
  function repeat(fn, ms) {
    if (!window.setInterval) return null;
    var id = window.setInterval(fn, ms);
    return function () { if (window.clearInterval) window.clearInterval(id); };
  }
  function sessionStudent() {
    if (preview) return previewStudent;
    var s = Store.session(); return s && s.student ? s.student : null;
  }
  function unitOf(id) { return UNITS[id] || null; }
  function subjectOf(id) {
    for (var i = 0; i < SUBJECTS.length; i++) if (SUBJECTS[i].id === id) return SUBJECTS[i];
    return SUBJECTS[0] || { id: 'ele', name: '초등', mark: '🌱', color: '#F2A26B', soft: '#FDEBDD', deep: '#A85A33' };
  }
  function itemCount(u) {
    return (u.blanks || []).length + (u.ox || []).length + (u.mc || []).length + (u.essay || []).length;
  }

  /* =====================================================================
     세션·화면 전환
     ===================================================================== */
  /* 2026-12-03 사용자 지시 — 게임을 하는 동안에는 상단 배너·체험 띠를 숨겨 게임 공간을 넓힌다 */
  function setGamePlaying(on) {
    try {
      if (document.body && document.body.classList) document.body.classList.toggle('game-playing', !!on);
    } catch (e) {}
  }

  function setView(v) {
    if (view === 'lesson' && v !== 'lesson') { explainClose(); holdClear(); }
    if (v !== 'game') gameMicStop();   /* 2026-12-26 — 게임 화면을 떠나면 단답 마이크 듣기도 멈춘다 */
    if (v !== 'lesson') clozeMicStop();   /* 2026-12-26 — 학습 화면을 떠나면 개념카드 빈칸 마이크 듣기도 멈춘다 */
    view = v;
    sevPaintViews();      /* 세븐 파스텔 — 화면마다 한 톤 */
    try { lessonSheetPaint(); } catch (e) {}   /* ⋯ 서랍은 화면을 옮기면 접힌다 */
    if (v !== 'game') setGamePlaying(false);
    show('loginView', v === 'login');
    show('homeView', v === 'home');
    show('lessonView', v === 'lesson');
    show('reportView', v === 'report');
    show('gameView', v === 'game');
    show('encyView', v === 'ency');
    show('mockView', v === 'mock');   /* 2026-12-18 모의고사 (js/mock.js) */
    show('elemView', v === 'elem');   /* 2026-12-31 알갱이 국어 6학년 (js/elem.js) */
    if (v === 'login') setAccent(SUBJECTS[0] || null);   /* 하원 뒤 로그인 화면은 과목 색을 걷어 내고 기본값으로 */
    /* 홈으로 돌아올 때는 탭·단원 카드를 지금 과목으로 다시 그린다.
       (학습·게임에서 나온 과목과 홈 탭이 어긋나면 색과 탭이 서로 다른 과목을 가리킨다 — 2026-12-03) */
    if (v === 'home') { renderSubjectTabs(); renderUnits(); renderPlan(); }
    if (v === 'login' || v === 'home') renderTrialPill();   /* 🧪 원장님 기기 — 체험모드 한 줄 (2026-12-14) */
    if (v !== 'game') stopGameTimer();      /* 게임을 떠나면 스피드 타이머가 남아 다른 화면을 건드리지 않게 */
    if (v !== 'lesson' && v !== 'game' && window.KorTTS) window.KorTTS.stop();
    if (window.scrollTo) window.scrollTo(0, 0);
  }

  function syncChip(text, bad) {
    ['syncChip', 'syncChip2'].forEach(function (id) {
      var n = $(id);
      if (!n) return;
      n.className = 'sync' + (bad ? ' err' : '');
      var t = n.querySelector ? n.querySelector('span') : null;
      if (t) t.textContent = text;
    });
  }
  function updateSync() {
    if (preview) { syncChip('원장님 미리보기 · 저장 안 함'); return; }
    var m = Store.mode();
    var q = Store.queuedCount ? Store.queuedCount() : 0;
    if (m === 'demo') syncChip('이 기기 저장(데모)');
    else if (q > 0) syncChip('전송 대기 ' + q + '건', true);
    else syncChip('서버 저장 중');
  }

  /* =====================================================================
     로그인
     ===================================================================== */
  function updateDots() {
    var dots = $('pinDots');
    if (dots) {
      var spans = dots.querySelectorAll('span');
      for (var i = 0; i < spans.length; i++) {
        if (pins.length > i) spans[i].classList.add('on'); else spans[i].classList.remove('on');
      }
    }
    var btn = $('loginBtn');
    var idv = $('loginId') ? String($('loginId').value || '').trim() : '';
    if (btn) btn.disabled = !(idv.length > 0 && pins.length === 4);
  }
  function loginError(msg) {
    var e = $('loginErr');
    if (!e) return;
    if (!msg) { e.hidden = true; e.textContent = ''; return; }
    e.hidden = false; e.textContent = msg;
  }
  function doLogin() {
    var idv = String($('loginId').value || '').trim();
    if (!idv || pins.length !== 4) return;
    var btn = $('loginBtn');
    if (btn) btn.disabled = true;
    loginError('');
    Store.loginStudent(idv, pins).then(function (r) {
      if (!r.ok) { loginError(r.message || '로그인하지 못했습니다.'); if (btn) btn.disabled = false; pins = ''; updateDots(); return; }
      enterHome();
    });
  }

  /* 등원: 로그인 순간을 실제 시각 -5분으로 보정해 기록 */
  function markAttendanceIn() {
    if (preview) { attendance = null; attendanceReady = true; renderAttLine(); return; }   /* 미리보기는 등원 기록을 만들지 않는다 */
    Store.attendanceToday().then(function (cur) {
      if (cur && cur.in) { attendance = cur; attendanceReady = true; renderAttLine(); maybeSendBriefing(); return; }
      var at = U.addMinutes(U.nowISO(), -5);
      Store.attendanceMark('in', at, { app: 'kor' }).then(function (r) {
        attendance = r && r.record ? r.record : { in: at };
        attendanceReady = true;
        renderAttLine();
        Store.alertPush({ kind: 'attendance_in', data: { at: at, app: 'kor', text: U.timeHM(at) + ' 등원(5분 보정)' } });
        maybeSendBriefing();
      });
    });
  }
  function renderAttLine() {
    var n = $('attLine');
    if (!n) return;
    if (!attendance || !attendance.in) { n.hidden = true; return; }
    n.hidden = false;
    var out = attendance.out ? U.timeHM(attendance.out) : null;
    n.innerHTML = '🟢 <b>오늘 등원 ' + U.timeHM(attendance.in) + '</b> <span class="tiny muted">(-5분 보정)</span>' +
      (out ? ' · 하원 ' + out + ' <span class="tiny muted">(+5분 보정)</span>' : '');
  }

  /* 하원: 실제 시각 +5분 보정 + 학습 요약 알림 */
  function doCheckout() {
    var sid = sessionStudent();
    if (!sid) return;
    if (preview) { endPreview(); return; }
    var at = U.addMinutes(U.nowISO(), 5);
    Store.attendanceMark('out', at, { app: 'kor' }).then(function () {
      if (attendance) attendance.out = at;
      var sum = '오늘 국어끝판왕 학습을 마쳤습니다.';
      Store.alertPush({ kind: 'attendance_out', data: { at: at, app: 'kor', text: U.timeHM(at) + ' 하원(5분 보정)', report: sum } });
      /* 📋 코카톡 학부모 방에 오늘의 수업 리포트 */
      return sendReport();
    }).then(function () {
      return Store.finishRun();
    }).then(function () {
      return Store.logout();
    }).then(function () {
      pins = ''; updateDots(); setView('login'); toast('하원 처리했어요. 수고했습니다!', 'ok');
    });
  }

  /* 📱 통합 학습 패드(study.html) — 과목을 바꾸거나 패드에서 나갈 때 부른다.
     ① 오늘 푼 문제가 있으면 수업 리포트를 학부모 코카톡 방으로 보내고(같은 날 중복은 서버가 막는다)
     ② 서버 세션을 닫고 ③ 로그인 화면으로 돌아간 뒤 결과를 알려 준다.
     하원(출결 +5분 기록)은 하지 않는다 — 다음 과목을 하러 가는 길이기 때문이다. */
  function padFinish() {
    if (preview) {
      endPreview();
      return Promise.resolve({ ok: true, loggedIn: true, report: 'none', preview: true });
    }
    var s = sessionStudent();
    if (!s) {
      pins = ''; updateDots(); setView('login');
      return Promise.resolve({ ok: true, loggedIn: false, report: 'none' });
    }
    var p = todayAttemptsList().length ? sendReport() : Promise.resolve(null);
    return p.then(function (r) {
      var status = 'none';
      if (r && r.ok) status = r.posted ? 'sent' : (r.skipped ? 'already' : 'skipped');
      else if (r && r.error) status = 'error';
      return Store.logout().then(function () {
        pins = ''; updateDots(); setView('login');
        return { ok: true, loggedIn: true, report: status };
      }, function () {
        pins = ''; updateDots(); setView('login');
        return { ok: true, loggedIn: true, report: status };
      });
    }, function () {
      return Store.logout().then(function () {
        pins = ''; updateDots(); setView('login');
        return { ok: true, loggedIn: true, report: 'error' };
      });
    });
  }

  /* =====================================================================
     홈
     ===================================================================== */
  /* 2027-01-01 — 상단 [초등][중등][고등] 탭: 학생 학년에 맞는 탭이 먼저 열린다.
     초1~6 → 초등 · 중1~3 → 중등 · 고1~3 → 고등.
     원장님 미리보기·체험(?demo=1)은 예전처럼 첫 탭(초등) 그대로,
     학년을 알 수 없는 체험 학생은 마지막으로 보던 탭(기억이 없으면 첫 탭). */
  var TAB_KEY = 'kor.tab.v1';
  function tabRemember(sb) { try { window.localStorage.setItem(TAB_KEY, sb); } catch (e) {} }
  function tabLast() {
    try { var v = window.localStorage.getItem(TAB_KEY); if (v === 'ele' || v === 'mid' || v === 'hig') return v; } catch (e) {}
    return '';
  }
  function tabForGrade(grade) {
    var g = String(grade || '').replace(/\s+/g, '');
    if (!g) return '';
    if (/^(중|중등|중학교)/.test(g)) return 'mid';
    if (/^(고|고등|고교)/.test(g)) return 'hig';
    if (/^(초|초등|초교)/.test(g)) return 'ele';
    return '';
  }
  function initialTab(st) {
    if (preview || window.KOR_DEMO_PREVIEW) return '';
    return tabForGrade(st && st.grade) || tabLast();
  }
  function enterHome() {
    var st = sessionStudent();
    if (!st) { setView('login'); return; }
    setView('home');
    if ($('homeName')) $('homeName').textContent = st.name;
    if ($('homeMeta')) $('homeMeta').textContent = [st.grade, st.class_name].filter(Boolean).join(' · ') || '학생';
    if ($('homeAvatar')) $('homeAvatar').textContent = String(st.name || '?').slice(0, 1);
    if ($('greet')) $('greet').textContent = '오늘의 공부를 골라요';   /* '원장님님' 방지 */
    subject = (SUBJECTS[0] && SUBJECTS[0].id) || 'ele';
    var _tab0 = initialTab(st);                        /* 2027-01-01 — 학생 학년 탭이 먼저 (초·중·고) */
    if (_tab0 && subjectOf(_tab0).id === _tab0) subject = _tab0;
    try {
      var qs = String((window.location && window.location.search) || '');
      var m = qs.match(/subject=(ele|mid|hig)/);
      if (m) subject = m[1];
    } catch (e) {}
    renderSubjectTabs();
    refreshHome();
    markAttendanceIn();
    loadLimits();
    loadAssign();          /* 🔒 선생님이 배정한 진도·잠금 설정 */
    renderTeacherChrome();
  }

  function refreshHome() {
    var st = sessionStudent();
    if (!st) return;
    Store.myAttempts(60).then(function (list) {
      myAttempts = list || [];
      attemptsReady = true;
      renderUnits();
      renderPlan();
      updateSync();
      maybeSendBriefing();
      /* 📘 과목별 수업 시작·전환 알림 — 지금 고른 과목으로 */
      Store.postClassEvent('국어');
    });
  }

  /* =====================================================================
     🎯 코카톡 등원 브리핑 · 📋 하원 리포트 (2026-12-02)
     로그인하면 오늘의 수업 목표·진도 계획을, 하원하면 오늘의 학습 리포트를
     학부모 4인 단톡방(코카톡)에 올린다. 실제 전송은 Store.postChatCards.
     원장님 미리보기에서는 저장소가 막아 아무것도 올라가지 않는다.
     ===================================================================== */
  function subjectUnits() {
    var s = subjectOf(subject);
    var ids = (s.units || []).filter(function (id) { return UNITS[id]; });
    if (!ids.length) ids = Object.keys(UNITS).filter(function (k) { return UNITS[k].subject === subject; });
    return ids.map(function (id) { return UNITS[id]; });
  }
  /* 오늘 아직 기록이 없는 첫 단원 — 없으면 첫 단원 (renderPlan 과 같은 기준) */
  function todayUnit() {
    var today = U.dayKey();
    var list = subjectUnits();
    for (var i = 0; i < list.length; i++) {
      var id = list[i].id;
      var has = myAttempts.some(function (a) {
        return a.course_id === id && !!a.created_at && U.dayKey(a.created_at) === today;
      });
      if (!has) return list[i];
    }
    return list[0] || null;
  }
  function todayAttemptsList() {
    var today = U.dayKey();
    return myAttempts.filter(function (a) { return !!a.created_at && U.dayKey(a.created_at) === today; });
  }
  function maybeSendBriefing() {
    if (preview || !window.KorKokaCards) return;
    if (!attendanceReady || !attemptsReady) return;      /* 등원 기록·학습 기록이 준비된 뒤 한 번 */
    var s = sessionStudent();
    if (!s) return;
    var u = todayUnit();
    if (!u) return;
    var day = U.dayKey();
    var key = 'kor.koka.briefing.' + s.id + '.' + day;
    try { if (window.localStorage.getItem(key)) return; } catch (e) {}
    var card = window.KorKokaCards.briefing({
      unit: u, subject: subjectOf(subject), attempts: todayAttemptsList(),
      inAt: attendance ? attendance.in : null, student: s
    });
    Store.postChatCards([card]).then(function (r) {
      if (r && r.ok && !r.error) { try { window.localStorage.setItem(key, '1'); } catch (e) {} }
    }, function () {});
  }
  function sendReport() {
    if (preview || !window.KorKokaCards) return Promise.resolve(null);
    var s = sessionStudent();
    if (!s) return Promise.resolve(null);
    var today = todayAttemptsList();
    if (!today.length) return Promise.resolve(null);     /* 오늘 푼 문제가 없으면 리포트를 올리지 않는다 */
    var unitsById = {};
    today.forEach(function (a) { if (UNITS[a.course_id]) unitsById[a.course_id] = UNITS[a.course_id]; });
    var card = window.KorKokaCards.report({
      unitsById: unitsById, attempts: today, subject: subjectOf(subject),
      inAt: attendance ? attendance.in : null, outAt: attendance ? attendance.out : null, student: s
    });
    return Store.postChatCards([card]).then(function (r) {
      if (r && r.ok && !r.skipped && r.posted) {
        toast('학부모 코카톡 📁 리포트 보관함에 오늘의 수업 리포트를 보냈습니다.', 'ok');
      }
      return r;
    }, function () { return null; });
  }

  function renderSubjectTabs() {
    var n = $('subjectTabs');
    if (!n) return;
    /* 🔒 잠금 중에는 선생님이 배정한 과목 하나만 열려 있다 */
    var forced = (lockedMode() && assign && assign.subject) ? assign.subject : '';
    if (forced && subjectOf(forced).id === forced && subject !== forced) subject = forced;
    /* 탭마다 그 과목의 파스텔(--sc·--sc-soft·--sc-deep)을 인라인으로 — 홈에서 세 색이 한눈에 구분된다 */
    n.innerHTML = SUBJECTS.map(function (s) {
      var lockedSub = !!forced && s.id !== forced;
      return '<button class="stab' + (s.id === subject ? ' on' : '') + (lockedSub ? ' locked' : '') + '" data-sub="' + s.id + '"' +
        ' style="--sc:' + s.color + ';--sc-soft:' + s.soft + ';--sc-deep:' + (s.deep || s.color) + '">' +
        '<span class="mk">' + (lockedSub ? '🔒' : (CG_SUB_ICON[s.id] ? cgIcon(CG_SUB_ICON[s.id]) : s.mark)) + '</span><span class="nm">' + esc(s.name) + '</span>' +
        '<span class="tg">' + esc(lockedSub ? '오늘 진도 아님' : (s.tagline || '')) + '</span></button>';
    }).join('');
    n.querySelectorAll('[data-sub]').forEach(function (b) {
      b.addEventListener('click', function () {
        var want = b.getAttribute('data-sub');
        if (forced && want !== forced) {
          openTeacherModal('오늘은 ' + subjectOf(forced).name + ' 진도만 배정되어 있어요. 선생님 비밀번호를 넣으면 다른 과목도 열 수 있어요.');
          return;
        }
        subject = want;
        tabRemember(subject);               /* 2027-01-01 — 마지막으로 보던 탭 기억(체험 학생 기본 탭) */
        setAccent(subjectOf(subject));      /* 화면 전체를 그 과목 1색으로 */
        renderSubjectTabs(); renderUnits(); renderPlan();
        /* 초·중·고 탭을 바꿔도 과목은 ‘국어’ 하나 — 수업 전환 알림은 보내지 않는다 */
      });
    });
    setAccent(subjectOf(subject));           /* 홈에 들어올 때도 고른 과목 색으로 맞춘다 */
    /* 2026-12-24 밝은 홈 — 지금 고른 학년군(data-sub)의 주색깔을 홈 타일에 은은하게 */
    var _hv = $('homeView');
    if (_hv && _hv.setAttribute) _hv.setAttribute('data-sub', subject);
  }

  function unitStats(id) {
    var list = myAttempts.filter(function (a) { return a.course_id === id; });
    var kinds = {};
    list.forEach(function (a) { kinds[a.kind] = true; });
    var stages = 0;
    if (kinds.blank || kinds.ox || kinds.mc) stages += 1;
    if (kinds.mc || kinds.step3 || kinds.twin) stages += 1;
    if (kinds.essay) stages += 1;
    return { attempts: list.length, correct: list.filter(function (a) { return a.is_correct; }).length, kinds: kinds };
  }

  /* ===== 🗂️ 교재·과정 카테고리 (2026-12-07 원장님 #34307) =====
     "과목마다 작업량이 많아지니 카테고리를 좀 여러 개로 나누고 터치터치로 복잡하지는 않게"
     - 학년군 탭(초·중·고) 아래에 교재 칩 한 줄. 중등은 지금 공통 단원 + 비상(박현숙) 2-1 두 묶음.
     - 교재가 하나뿐인 학년군(초등·고등)에는 줄을 만들지 않는다 — 빈 칩으로 화면을 채우지 않음.
     - 칩 한 번 + 단원 카드 한 번 = 두 번 터치. 안으로 파고드는 단계가 아니라 그 자리에서 거르는 필터. */
  var procSel = {};        /* 학년군별로 마지막에 고른 교재 칩('all' = 전체) */

  function procGroups(ids) {
    var out = [], byKey = {};
    ids.forEach(function (id) {
      var u = UNITS[id];
      if (!u) return;
      var key = String(u.book || '공통');
      if (!byKey[key]) { byKey[key] = { key: key, label: (u.book || '공통 단원'), units: [] }; out.push(byKey[key]); }
      byKey[key].units.push(id);
    });
    return out;
  }
  function procGradeHit(label, grade) {
    var g = String(grade || '').trim();
    if (!g) return false;
    return label === g || label.indexOf(g) === 0 || g.indexOf(label) === 0;   /* 중2 ↔ 중2-1 */
  }
  function defaultProc(groups, ids) {
    var st = sessionStudent() || {};
    var g = String(st.grade || '').trim();
    if (g) {
      /* 1순위: 학생 학년과 맞는 '교과서' 묶음(내신 진도), 2순위: 공통 단원, 없으면 전체 */
      for (var pass = 0; pass < 2; pass++) {
        for (var i = 0; i < groups.length; i++) {
          if (pass === 0 && groups[i].key === '공통') continue;
          for (var j = 0; j < groups[i].units.length; j++) {
            var u = UNITS[groups[i].units[j]];
            if (u && procGradeHit(String(u.grade || ''), g)) return groups[i].key;
          }
        }
      }
    }
    return 'all';
  }
  function renderProcBar(groups, cur, total) {
    var n = $('procBar');
    if (!n) return;
    if (!groups || groups.length < 2) { n.hidden = true; n.innerHTML = ''; return; }
    n.hidden = false;
    var list = [{ key: 'all', label: '전체', units: { length: total } }].concat(groups);
    n.innerHTML = list.map(function (g) {
      var on = g.key === cur;
      return '<button class="procchip' + (on ? ' on' : '') + '" data-proc="' + esc(g.key) + '" role="tab" aria-selected="' + on + '">' +
        '<span class="nm">' + esc(g.label) + '</span><b>' + g.units.length + '</b></button>';
    }).join('');
    n.querySelectorAll('[data-proc]').forEach(function (b) {
      b.addEventListener('click', function () {
        procSel[subject] = b.getAttribute('data-proc');
        renderUnits();
      });
    });
  }

  function renderUnits() {
    var n = $('unitList');
    if (!n) return;
    var s = subjectOf(subject);
    var locked = lockedMode() && !!assign;
    var ids = locked ? assign.units.slice() : (s.units || []);
    if (!ids.length) {
      var all = Object.keys(UNITS).filter(function (k) { return UNITS[k].subject === subject; });
      ids = all;
    }
    var curId = locked ? currentAssignUnit() : '';
    /* 교과서 묶음 — 같은 book(예: 비상(박현숙) 2-1) 단원을 한 덩어리로 */
    var groups = locked ? [] : procGroups(ids);
    var curProc = locked ? '' : procSel[subject];
    if (!locked && (!curProc || (curProc !== 'all' && !groups.some(function (g) { return g.key === curProc; })))) {
      curProc = defaultProc(groups, ids);
      procSel[subject] = curProc;
    }
    renderProcBar(groups, curProc, ids.length);
    var shown = ids;
    if (!locked && curProc !== 'all') {
      for (var gi = 0; gi < groups.length; gi++) {
        if (groups[gi].key === curProc) { shown = groups[gi].units; break; }
      }
    }
    /* 교재 머리 — 칩으로 하나만 고른 때는 필요 없다. '전체'에서만 교재별로 나눠 보여 준다 */
    var showGroups = !locked && curProc === 'all' && groups.length > 1;
    var curBook = null;
    n.innerHTML = shown.map(function (id) {
      var u = UNITS[id];
      if (!u) return '';
      var head = '';
      if (showGroups) {
        var bk = u.book || '';
        if (bk !== curBook) {
          curBook = bk;
          head = '<div class="unit-group"><span class="badge">' + (bk ? '📗 ' + esc(bk) + ' 교과서' : '공통 단원') +
            '</span><span class="line"></span></div>';
        }
      }
      var st = unitStats(id);
      var order = locked ? (assign.units.indexOf(id) + 1) : 0;
      var isCur = locked && id === curId;
      var isLocked = locked && !isCur;
      var doneP = locked && !!progOf(id) && !!progOf(id).lesson;
      var doneChip;
      if (locked) {
        doneChip = isCur
          ? '<span class="chip ok">지금 할 단원</span>'
          : (doneP ? '<span class="chip ok">✅ 5단계 완료</span>' : '<span class="chip">🔒 잠김</span>');
      } else {
        doneChip = st.attempts ? '<span class="chip ok">기록 ' + st.attempts + '문제</span>' : '<span class="chip">새 단원</span>';
      }
      var goLabel = isLocked ? '🔒' : (locked && isCur ? (doneP ? '다시 보기' : '이어서') : '학습 시작');
      return head + '<div class="unit-card' + (isLocked ? ' locked' : '') + '" style="--sc:' + esc(s.color) + '">' +
        '<div class="no">' + (order || esc(u.no)) + '</div>' +
        '<div class="grow"><h3>' + esc(u.title) + '</h3>' +
        '<div class="meta"><span class="chip">' + esc(u.grade) + '</span><span class="chip">' + esc(u.publisher) + '</span>' +
        '<span class="chip">' + itemCount(u) + '문항</span>' + doneChip + '</div></div>' +
        '<div class="go"><button class="btn primary sm" data-open="' + esc(id) + '">' + goLabel + '</button>' +
        '<button class="btn sm" data-game="' + esc(id) + '" style="margin-left:6px" title="게임으로 복습">' +
        (locked && !doneP ? '🔒' : '🎮') + '</button>' +
        '<button class="btn sm" data-print="' + esc(id) + '" style="margin-left:6px" title="이 단원 연습장 인쇄">🖨</button></div>' +
        '</div>';
    }).join('');
    n.querySelectorAll('[data-open]').forEach(function (b) {
      b.addEventListener('click', function () { openUnit(b.getAttribute('data-open')); });
    });
    n.querySelectorAll('[data-print]').forEach(function (b) {
      b.addEventListener('click', function () { printUnit(b.getAttribute('data-print')); });
    });
    n.querySelectorAll('[data-game]').forEach(function (b) {
      b.addEventListener('click', function () { openGameMenu(unitOf(b.getAttribute('data-game'))); });
    });    miniRender();            /* 한 줄 카드 홈 (2026-12-12 미니앱 스타일) */
  }

  function renderPlan() {
    var n = $('planCard');
    if (!n) return;
    /* 🔒 잠금 중 — 추천 카드 대신 "오늘의 진도" 카드 한 장 */
    if (lockedMode() && assign) {
      var curId = currentAssignUnit();
      var cu = UNITS[curId];
      if (!cu) { n.hidden = true; return; }
      var doneN = assign.units.filter(function (id) { return assignUnitDone(id); }).length;
      var p = progOf(curId) || {};
      n.hidden = false;
      n.innerHTML = '<div class="ico">🔒</div><div class="grow">' +
        '<b>오늘의 진도 · ' + (doneN + 1) + '/' + assign.units.length + '번째 · ' + esc(cu.title) + '</b>' +
        '<p>' + (p.lesson ? '5단계를 마쳤어요 — 이제 🎮 게임·👑 끝판왕 단계' : '진입 → 1차 → 2차 → 3차 → 4차 → 5차 순서로 이어져요') +
        ' · 단원 ' + doneN + '개 완료</p></div>' +
        '<div class="go" style="display:flex;gap:6px">' +
        (p.lesson ? '<button class="btn sm" data-plan-game="' + esc(curId) + '">🎮 게임</button>' : '') +
        '<button class="btn sm primary" data-plan="' + esc(curId) + '">' + (p.lesson ? '복습' : '이어서') + '</button></div>';
      var b0 = n.querySelector('[data-plan]');
      if (b0) b0.addEventListener('click', function () { openUnit(curId); });
      var b1 = n.querySelector('[data-plan-game]');
      if (b1) b1.addEventListener('click', function () { openGameMenu(UNITS[curId]); });
      return;
    }
    /* 오늘 아직 기록이 없는 단원 → 없으면 가장 기록이 적은 단원 */
    var s = subjectOf(subject);
    var ids = (s.units || []).filter(function (id) { return UNITS[id]; });
    var today = U.dayKey();
    var pick = null;
    for (var i = 0; i < ids.length; i++) {
      var has = myAttempts.some(function (a) { return a.course_id === ids[i] && !!a.created_at && U.dayKey(a.created_at) === today; });
      if (!has) { pick = UNITS[ids[i]]; break; }
    }
    if (!pick) pick = UNITS[ids[0]];
    if (!pick) { n.hidden = true; return; }
    n.hidden = false;
    var st = unitStats(pick.id);
    n.innerHTML = '<div class="ico">' + esc(s.mark) + '</div><div class="grow">' +
      '<b>오늘의 추천 · ' + esc(pick.title) + '</b>' +
      '<p>' + esc(pick.summary) + (st.attempts ? ' · 지금까지 ' + st.attempts + '문제 기록' : '') + '</p></div>' +
      '<button class="btn sm" data-plan="' + esc(pick.id) + '">바로 시작</button>';
    var b = n.querySelector('[data-plan]');
    if (b) b.addEventListener('click', function () { openUnit(pick.id); });
  }

  /* =====================================================================
     전체화면 · 뒤로가기 잠금 · 관찰 알림
     ===================================================================== */
  function fsEl() { return document.documentElement || null; }
  function fsActive() {
    return !!(document.fullscreenElement || document.webkitFullscreenElement ||
              document.mozFullScreenElement || document.msFullscreenElement || document.webkitIsFullScreen);
  }
  function fsEntry(el) {
    if (!el) return null;
    return el.requestFullscreen || el.webkitRequestFullscreen || el.mozRequestFullScreen || el.msRequestFullscreen || null;
  }
  function fsRequest() {
    var el = fsEl(), fn = fsEntry(el);
    if (!fn) return Promise.resolve(false);
    var out;
    try { out = fn.call(el, { navigationUI: 'hide' }); }
    catch (e) { try { out = fn.call(el); } catch (e2) { return Promise.resolve(false); } }
    if (out && typeof out.then === 'function') return out.then(function () { return true; }, function () { return false; });
    return Promise.resolve(true);
  }
  function fsExit() {
    var fn = document.exitFullscreen || document.webkitExitFullscreen || document.mozCancelFullScreen || document.msExitFullscreen || null;
    if (!fn) return Promise.resolve(false);
    var out;
    try { out = fn.call(document); } catch (e) { return Promise.resolve(false); }
    if (out && typeof out.then === 'function') return out.then(function () { return true; }, function () { return false; });
    return Promise.resolve(true);
  }
  function isStandalone() {
    try {
      if (window.matchMedia && (window.matchMedia('(display-mode: standalone)').matches || window.matchMedia('(display-mode: fullscreen)').matches)) return true;
    } catch (e) {}
    return !!(typeof navigator !== 'undefined' && navigator.standalone === true);
  }
  function syncFs() {
    var b = $('fsBtn');
    if (!b) return;
    var on = fsActive();
    b.innerHTML = (on ? '⤢' : '⛶') + '<span class="fsl"> ' + (on ? '나가기' : '전체화면') + '</span>';
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
    b.hidden = isStandalone();
  }
  function tryAutoFs() {
    if (fsOptOut || fsActive()) return;
    if (!fsEntry(fsEl())) return;
    fsRequest().then(syncFs, syncFs);
  }
  function toggleFs() {
    if (fsActive()) { fsOptOut = true; fsExit().then(syncFs, syncFs); return; }
    fsOptOut = false;
    if (!fsEntry(fsEl())) { toast('이 브라우저는 전체화면을 지원하지 않아요. 홈 화면에 추가하면 앱처럼 열립니다.', 'no'); return; }
    fsRequest().then(function (ok) { if (!ok) toast('전체화면 전환이 허용되지 않았어요.', 'no'); syncFs(); }, syncFs);
  }

  function raiseAlert(kind, data) {
    var s = Store.session();
    if (!s || !s.student) return null;
    var d = {};
    for (var k in (data || {})) d[k] = data[k];
    d.app = cfg.ALERT_APP || 'kor';
    d.unit = unit ? unit.id : (d.unit || '');
    d.at = d.at || U.nowISO();
    return Store.alertPush({ kind: kind, data: d });
  }
  function sendAway(reason) {
    if (view !== 'lesson') return false;
    var t = Date.now();
    if (t - awaySentAt < 8000) return false;
    awaySentAt = t;
    raiseAlert('away', { reason: reason || 'hidden', item: currentItemId() });
    return true;
  }
  function currentItemId() {
    if (!engine) return '';
    var c = engine.current();
    return c && c.item ? (c.item.id || '') : '';
  }
  function bindWatchers() {
    if (document.addEventListener) {
      document.addEventListener('visibilitychange', function () {
        if (view !== 'lesson') return;
        /* 화면을 벗어나면 "보던 시간"은 끝난 것으로 보고 풀이 읽기 시간을 기록한다 */
        if (document.hidden) { explainClose(); awayAt = Date.now(); sendAway('hidden'); }
        else if (awayAt) {
          var secs = Math.round((Date.now() - awayAt) / 1000);
          awayAt = 0;
          if (secs >= 3) raiseAlert('away', { secs: secs, reason: 'return', item: currentItemId() });
        }
      });
      ['fullscreenchange', 'webkitfullscreenchange', 'mozfullscreenchange', 'MSFullscreenChange'].forEach(function (ev) {
        document.addEventListener(ev, function () {
          syncFs();
          if (view === 'lesson' && !fsActive() && !fsOptOut) raiseAlert('fs_exit', { secs: 0, item: currentItemId() });
        });
      });
    }
    if (window.addEventListener) {
      window.addEventListener('pagehide', function () { explainClose(); sendAway('pagehide'); });
      window.addEventListener('popstate', function () {
        if (view === 'lesson' && listLocked) {
          armNavGuard();
          toast('학습 중에는 뒤로 가기로 나갈 수 없어요. 20분마다 열리는 숨고르기에서 나갈 수 있어요.', 'no');
        }
      });
      window.addEventListener('beforeunload', function (e) {
        if (view === 'lesson' && listLocked) { e.preventDefault(); e.returnValue = ''; return ''; }
      });
    }
    idleTimer = repeat(function () {
      if (view !== 'lesson' || last) return;
      var idle = Math.round((Date.now() - lastActivity) / 1000);
      if (idle >= 120) { lastActivity = Date.now(); raiseAlert('idle', { secs: idle, item: currentItemId() }); }
    }, 15000);
  }
  function touch() { lastActivity = Date.now(); }
  function armNavGuard() {
    if (preview) return;
    try {
      if (window.history && window.history.pushState) window.history.pushState({ korStudy: 1 }, '', window.location.href);
    } catch (e) {}
  }
  function setListLock(on) {
    if (preview) on = false;               /* 미리보기는 잠금 없이 자유롭게 */
    listLocked = !!on;
    var b = $('listBtn');
    if (b) {
      b.title = on ? '학습 중에는 학습 목록이 잠겨 있어요' : '학습 목록으로';
      b.style.opacity = on ? '.55' : '1';
      /* 세븐 파스텔 — 머리는 '←' 하나 (잠겨 있으면 자물쇠) */
      b.innerHTML = '<span class="ico">' + (on ? '🔒' : '←') + '</span><span class="fsl"> 목록</span>';
    }
  }
  function tryList() {
    if (listLocked && !restUnlocked && !preview) {
      toast('학습 중에는 목록으로 나갈 수 없어요. ' + (20 - Math.floor(elapsed / 60)) + '분 뒤 숨고르기에서 열려요.', 'no');
      return;
    }
    saveSnapshot();
    setListLock(false);
    clearActive();
    setView('home');
    refreshHome();
  }

  /* =====================================================================
     🔁 누적오답 — 수업 시작 복습 · 마칠 때 마무리 오답 테스트 (#33624·#34055)
     ===================================================================== */
  function rvStageOf(set) {
    var s = sessionStudent() || {};
    return String((set && set.term) || s.grade || '');
  }
  /* 학생의 현재 학기 설정 + 누적오답 큐 — 없으면 기존 학습기록(오답)에서 한 번만 채운다 */
  function rvCtx() {
    if (!RV) return Promise.resolve(null);
    return Store.settingsGet().then(function (set) {
      set = set || {};
      var ctx = { stage: rvStageOf(set), keepPrev: !!set.keepPrevGradeReview, targets: RV.targetsOf(set.reviewTargets) };
      reviewTargets = ctx.targets;                        /* 시작 복습·마무리 테스트 모두 이 대상만 낸다 */
      if (reviewState) return ctx;
      return Store.reviewGet().then(function (v) {
        reviewState = RV.norm(v);
        rvSyncTwins();                       /* 실제 쌍둥이 수로 순환 칸(main → twin1 → twin2)을 맞춘다 */
        if (reviewState.seeded) return ctx;
        return Store.myAttempts(60).then(function (list) {
          var memo = {};
          RV.seedFromAttempts(reviewState, list || [], function (uid) {
            if (!(uid in memo)) memo[uid] = RV.termOfUnit(UNITS[uid]);
            return memo[uid];
          });
          rvSyncTwins();
          rvSaveNow();
          return ctx;
        });
      });
    }).catch(function () { return null; });
  }
  function rvSaveNow() {
    if (!RV || !reviewState || preview) return Promise.resolve();
    reviewState.updatedAt = new Date().toISOString();
    return Store.reviewPut(reviewState).catch(function () {});
  }
  function rvSaveSoon() {
    if (reviewSaveTimer) return;
    reviewSaveTimer = window.setTimeout(function () { reviewSaveTimer = null; rvSaveNow(); }, 500);
  }
  /* 2026-12-26 — 차시(sessionNo)마다 한 번. 수업 일자(날짜)가 바뀌면 새 차시라 오늘의 시작 복습이 다시 열린다 */
  function rvMarkStartDay() {
    if (!RV) return;
    if (!reviewState) reviewState = RV.empty();
    reviewState.lastStartDay = RV.dayKey();
    reviewState.lastStartSession = RV.sessionOf();
    rvSaveNow();
  }
  /* 큐에 쌓인 문항마다 데이터의 실제 쌍둥이 수(0~3)를 읽어 순환 칸을 맞춘다 */
  function rvSyncTwins() {
    if (!RV || !reviewState) return;
    RV.attachTwins(reviewState, function (uid, kind, itemId) {
      var u = UNITS[uid];
      if (!u) return null;
      var it = RV.itemOf(u, kind, itemId);
      return it ? RV.twinsOf(it) : null;
    });
  }
  /* 누적오답 큐의 지금 순환 슬롯(nextSlot) 문제를 복습 화면용으로 — 본문제·쌍둥이 1·2·3 */
  function rvQuestionFor(ref) {
    if (!RV) return null;
    var u = UNITS[ref.unitId];
    if (!u) return null;
    var it = RV.itemOf(u, ref.kind, ref.itemId) || ref.item || null;
    if (!it) return null;
    var st = reviewState ? RV.ensureCycle(reviewState, ref.unitId, ref.kind, ref.itemId, RV.twinsOf(it)) : null;
    if (st && st.status === 'cleared') return null;
    var slot = (st && st.nextSlot) || 'main';
    var pres = RV.slotQuestion(it, ref.kind, slot);
    if (!pres) return null;
    return { unitId: ref.unitId, unitTitle: rvUnitTitle(u), kind: pres.kind, qkind: ref.kind, item: pres.item,
             itemId: ref.itemId, slot: pres.slot, twins: RV.twinsOf(it),
             term: ref.term || RV.termOfUnit(u) };
  }
  /* 지금 이번 차시 복습할 문항을 실제 문항 내용과 함께 — 없는 문항은 건너뛴다 */
  function rvDueItems(ctx) {
    if (!RV || !reviewState) return [];
    var list = RV.due(reviewState, { studentStage: ctx ? ctx.stage : '', keepPrev: !!(ctx && ctx.keepPrev), targets: reviewTargets || RV.targetsOf(null) });
    var out = [];
    for (var i = 0; i < list.length; i++) {
      var r = list[i];
      var u = UNITS[r.unitId];
      if (!u) continue;
      var it = RV.itemOf(u, r.kind, r.itemId);
      if (!it) continue;
      var st = RV.ensureCycle(reviewState, r.unitId, r.kind, r.itemId, RV.twinsOf(it));
      var slot = (st && st.nextSlot) || r.slot || 'main';
      var pres = RV.slotQuestion(it, r.kind, slot);
      if (!pres) continue;
      out.push({ unitId: r.unitId, unitTitle: rvUnitTitle(u), kind: pres.kind, qkind: r.kind, item: pres.item,
                 itemId: r.itemId, slot: pres.slot, twins: RV.twinsOf(it),
                 term: r.term || RV.termOfUnit(u) });
    }
    return out;
  }
  function rvUnitTitle(u) {
    var s = subjectOf(u.subject);
    return (s && s.mark ? s.mark + ' ' : '') + u.title;
  }
  /* advance !== false → 시작 누적오답 복습 / advance === false → 마무리 오답 테스트.
     어느 쪽이든 연속 O 3번(OOO)까지 세고, 출제 칸은 O·X 상관없이 늘 다음 순환 슬롯으로 간다 */
  function rvAnswer(it, ok, advance) {
    if (!RV || !it) return;
    if (!reviewState) reviewState = RV.empty();
    RV.answer(reviewState, { unitId: it.unitId, itemId: it.itemId, kind: it.qkind || it.kind, term: it.term,
                             title: it.unitTitle, ok: !!ok, slot: it.slot || 'main', twins: it.twins },
              { final: advance === false });
    rvSaveNow();
  }
  /* 채점 한 건을 누적오답 큐에 반영 — 본문제·쌍둥이(twin1·twin2·twin3) 모두.
     처음부터 맞힌 문항은 올리지 않고, 틀리면 다음 차시부터 OOO 될 때까지 낸다 */
  function rvNote(ev) {
    if (!RV || !unit || preview || !ev) return;
    var ref = RV.eventRef(unit, ev);
    if (!ref) return;
    if (!reviewState) reviewState = RV.empty();
    RV.observe(reviewState, { unitId: unit.id, itemId: ref.itemId, kind: ref.kind,
                              term: RV.termOfUnit(unit), title: unit.title, ok: !!ev.is_correct,
                              slot: ref.slot, twins: RV.twinsOf(ref.item) });
    rvSaveSoon();
    if (!ev.is_correct) rvRememberWrong(unit, ref.kind, ref.item);
  }
  function rvRememberWrong(u, kind, it) {
    for (var i = 0; i < wrongToday.length; i++) {
      if (wrongToday[i].unitId === u.id && wrongToday[i].kind === kind && wrongToday[i].itemId === it.id) return;
    }
    wrongToday.push({ unitId: u.id, unitTitle: rvUnitTitle(u), kind: kind, item: it, itemId: it.id,
                      term: RV ? RV.termOfUnit(u) : '' });
  }
  /* 그 차시(sessionNo) 처음 단원을 열 때 — 복습 예정 문항이 있으면 먼저 복습하고 오늘 학습으로 */
  function rvGateOpen(id, deep) {
    if (!RV || preview) return openUnitNow(id, deep);
    if (document.getElementById && document.getElementById('rvOverlay')) return;   /* 복습 화면이 이미 떠 있으면 겹쳐 열지 않는다 */
    if (reviewState && reviewState.lastStartSession === RV.sessionOf()) return openUnitNow(id, deep);
    reviewBusy = true;
    rvCtx().then(function (ctx) {
      reviewBusy = false;
      if (document.getElementById && document.getElementById('rvOverlay')) return;
      if (reviewState && reviewState.lastStartSession === RV.sessionOf()) { openUnitNow(id, deep); return; }
      var list = ctx ? rvDueItems(ctx) : [];
      if (!list.length) { openUnitNow(id, deep); return; }
      var s = sessionStudent() || {};
      RV.openSession({
        title: '🔁 오늘의 누적 오답 복습',
        subtitle: (s.name || '') + ' · ' + list.length + '문항 · 수업 차시마다 한 번',
        brand: '국어끝판왕', mode: 'review', items: list,
        onAnswer: function (it, ok) { rvAnswer(it, ok, true); },
        onDone: function (res) {
          rvMarkStartDay();
          if (res && res.total) toast('누적 오답 복습 완료 · ' + res.correct + '/' + res.total, 'ok');
          openUnitNow(id, deep);
        },
        onSkip: function () { rvMarkStartDay(); openUnitNow(id, deep); }
      });
    }).catch(function () { reviewBusy = false; openUnitNow(id, deep); });
  }
  /* 마칠 때 — 오늘 틀린 문항을 한 번 더 확인한 뒤 결과 화면 */
  function startFinalTest() {
    finalTestDone = true;
    if (!RV || !wrongToday.length) { finish(); return; }
    /* 2026-12-26 원장님 확정 (#127106 · #127120 · #127143 · #127153) — 마무리 오답 테스트
       · 최대 10문제(MAX_FINAL): 오답이 10개를 넘으면 많이 틀린 순(원문제+쌍둥이 오답 합산) 상위 10문제만
         · 0개(올백)는 패스 · 1~10개는 전부
       · 출제 칸은 누적오답 큐의 다음 순환 슬롯(본문제 → 쌍1 → 쌍2 …) 그대로
       · 테스트에서 틀린 문항은 다음 순환 슬롯으로 바꿔 다 맞을 때까지 이어서 본다 (O·X 상관없이 늘 다음 칸) */
    var round = 1;
    var total = { correct: 0, total: 0, rounds: 0 };
    var s0 = sessionStudent() || {};
    var name0 = s0.name || '';
    var again = [];

    function afterRound(res) {
      finalTesting = false;
      if (res && !res.empty) {
        total.correct += res.correct || 0;
        total.total += res.total || 0;
        total.rounds += 1;
      }
      if (again.length) {
        round += 1;
        var next = [];
        again.forEach(function (it) { var q = rvQuestionFor({ unitId: it.unitId, kind: it.qkind || it.kind, itemId: it.itemId, term: it.term }); if (q) next.push(q); });
        again = [];
        if (next.length) { runRound(next); return; }
      }
      finalTest = { correct: total.correct, total: total.total, rounds: total.rounds,
                    skipped: !!(res && res.skipped) };
      finish();
    }

    function runRound(items) {
      finalTesting = true;
      RV.openSession({
        title: '🎯 마무리 오답 테스트' + (round > 1 ? ' · ' + round + '차' : ''),
        subtitle: name0 + ' · ' + items.length + '문항' + (round > 1 ? ' · 틀린 문항 다시' : ' · 한 번 더 확인'),
        brand: '국어끝판왕', mode: 'final', items: items,
        onAnswer: function (it, ok) { rvAnswer(it, ok, false); if (!ok) again.push(it); },
        onDone: afterRound,
        onSkip: afterRound
      });
    }

    /* 오늘 틀린 문항 중 많이 틀린 순으로 최대 10문제 — 각 문항의 다음 순환 슬롯을 낸다 */
    var picks = RV.finalPick(reviewState, wrongToday, { max: RV.MAX_FINAL,
      targets: reviewTargets || RV.targetsOf(null) });
    var first = [];
    picks.forEach(function (p) {
      var q = rvQuestionFor({ unitId: p.unitId, kind: p.kind, itemId: p.itemId, term: p.term });
      if (q) first.push(q);
    });
    if (!first.length) { finish(); return; }             /* 누적오답 대상 OFF 인 유형은 마무리 오답 테스트도 패스 */
    runRound(first);
  }

  /* =====================================================================
     학습 시작 · 스냅샷
     ===================================================================== */
  function openUnit(id, deep) {
    if (reviewBusy) return;            /* 복습을 확인하는 중 — 같은 요청이 겹치지 않게 */
    return rvGateOpen(id, deep);
  }
  function openUnitNow(id, deep) {
    var u = unitOf(id);
    if (!u) { toast('단원 정보를 찾지 못했습니다.', 'no'); return; }
    var s = sessionStudent();
    if (!s) { setView('login'); return; }
    /* ?unit= 깊은 링크는 배정을 확인한 뒤에 연다 */
    if (deep && !assignReady && !preview) { pendingUnit = id; return; }
    /* 🔒 배정된 진도 밖의 단원 — 선생님 인증 없이는 열지 않는다 */
    if (lockedMode() && !isCurrentUnit(id)) {
      openTeacherModal('지금은 배정된 진도 순서대로 진행해요. 선생님 비밀번호를 넣으면 다른 단원도 열 수 있어요.');
      return;
    }
    unit = sevFormatUnit(u);
    engine = window.KorLesson(unit);
    cloze = null; clozeSeen = {}; clozePeekKey = ''; blankPeekOn = false; clearClozeStart();   /* 단원을 새로 열면 지그재그 구멍도 처음부터 */
    renderedKey = '';
    wrongToday = [];               /* 이 단원에서 틀린 문항 — 마칠 때 마무리 오답 테스트 */
    finalTest = null;
    finalTestDone = false;
    last = null;
    lastAct = '';
    missKey = '';
    cancelAutoNext();
    hideStamp();
    stopQTimer();
    qTimer.blocked = ''; qTimer.firing = false;
    essayDraft = '';
    subject = u.subject;
    elapsed = 0; startedAt = Date.now(); restUnlocked = false; finished = false;
    setView('lesson');
    setListLock(true);
    $('lessonTitle').textContent = u.title;
    $('lessonSub').textContent = u.label;
    $('lessonMark').textContent = subjectOf(u.subject).mark;
    setAccent(subjectOf(u.subject));

    var saved = readSnapshot(id);
    if (saved && saved.state && saved.state.stage && saved.state.stage !== 'done') {
      engine.start({ restore: saved.state });
      toast('풀던 단계로 이어서 돌아왔습니다.', 'ok');
    } else {
      engine.start();
    }
    writeActive(id);
    highlights = []; penMode = false;
    Store.stateGet('student', 'highlights:' + id).then(function (v) {
      if (v && v.items && v.items.length) { highlights = v.items.slice(0, 40); if (view === 'lesson') render(); }
    });
    Store.startRun(id, 'all');
    tryAutoFs();
    startTimer();
    loadLimits();
    touch();
    render();
    armNavGuard();
  }
  function snapshotKey() { return unit ? snapKey(unit.id) : ''; }
  function saveSnapshot() {
    if (!unit || !engine) return;
    try {
      window.localStorage.setItem(snapshotKey(), JSON.stringify({ state: engine.state(), at: Date.now() }));
    } catch (e) {}
  }
  function readSnapshot(id) {
    try {
      var raw = window.localStorage.getItem(snapKey(id));
      if (!raw) return null;
      var m = JSON.parse(raw);
      if (!m || !m.state) return null;
      if (Date.now() - Number(m.at || 0) > 8 * 3600 * 1000) return null;
      return m;
    } catch (e) { return null; }
  }
  function clearSnapshot() {
    try { window.localStorage.removeItem(snapshotKey()); } catch (e) {}
  }
  function writeActive(id) {
    try { window.localStorage.setItem(ACTIVE_KEY, JSON.stringify({ unitId: id, at: Date.now() })); } catch (e) {}
  }
  function clearActive() { try { window.localStorage.removeItem(ACTIVE_KEY); } catch (e) {} }
  function autoResume() {
    if (!sessionStudent()) return false;
    var raw = null;
    try { raw = window.localStorage.getItem(ACTIVE_KEY); } catch (e) { return false; }
    if (!raw) return false;
    var m;
    try { m = JSON.parse(raw); } catch (e) { return false; }
    if (!m || !m.unitId || !UNITS[m.unitId]) return false;
    if (Date.now() - Number(m.at || 0) > 8 * 3600 * 1000) return false;
    setView('home');
    openUnit(m.unitId);
    return true;
  }

  /* =====================================================================
     타이머 · 20분 숨고르기
     ===================================================================== */
  function fmt(sec) { return U.hhmmss(sec); }
  function startTimer() {
    stopTimer();
    timerId = repeat(function () {
      if (view !== 'lesson') return;
      elapsed += 1;
      var t = $('lessonTimer');
      if (t) t.textContent = '⏱ ' + fmt(elapsed);
      if (elapsed >= 1200 && !restUnlocked) {
        restUnlocked = true;
        setListLock(false);
        toast('20분 채웠어요. 잠시 숨고르기 — 학습 목록으로 나갈 수 있습니다.', 'ok');
      }
    }, 1000);
  }
  function stopTimer() { if (timerId) { timerId(); timerId = null; } }

  /* =====================================================================
     문제당 제한시간 · 정답 색연필 동그라미 · 자동 넘김
     수학 앱(academy-web/js/student.js)과 같은 규칙:
     · 단계/유형별 제한시간, 10초 이하 빨간 경고, 0초면 자동 오답(timed_out)
     · 남은 시간은 이 기기(localStorage)에 남겨 새로고침해도 이어진다.
       0초·다른 제한시간 기록은 버린다 — 다시 풀 때 1초 만에 또 시간 초과가 되는 버그 방지
     · 정답이면 큰 빨간 색연필 동그라미 → 0.9초 뒤 다음 문항/단계로 자동 넘김(멈추기 가능)
     ===================================================================== */
  function limits() {
    var d = cfg.TIME_LIMITS || {};
    var out = {}, k;
    for (k in d) if (Object.prototype.hasOwnProperty.call(d, k)) out[k] = Math.max(0, Math.round(Number(d[k]) || 0));
    var c = customLimits || {};
    for (k in c) {
      if (!Object.prototype.hasOwnProperty.call(c, k)) continue;
      var v = Math.round(Number(c[k]));
      if (v >= 5 && v <= 900) out[k] = v;
    }
    return out;
  }
  function loadLimits() {
    if (!Store.settingsGet) return;
    try {
      Store.settingsGet().then(function (v) {
        customLimits = (v && v.limits && typeof v.limits === 'object') ? v.limits : null;
        /* 2026-12-05 — 선생님이 저장한 게임 설정도 함께 받아 게임 엔진에 적용한다 */
        customGames = (v && v.games && typeof v.games === 'object') ? v.games : null;
        applyCustomGames();
        if (view === 'lesson' && engine) syncQTimer();
      }, function () {});
    } catch (e) {}
  }
  /* 게임 설정 적용 — 저장된 값이 있을 때만 덮어쓴다(없으면 이 기기에 저장된 값·기본값 그대로) */
  function applyCustomGames() {
    var G = window.KorGames;
    if (!G || !G.applyGameSettings || !customGames) return;
    var v = (customGames.values && typeof customGames.values === 'object') ? customGames.values : customGames;
    try { G.applyGameSettings(v); } catch (e) {}
  }

  var QTIMER_KEY = 'kor.qtimer.v1';
  function qStore() {
    try { return JSON.parse(window.localStorage.getItem(QTIMER_KEY) || '{}') || {}; } catch (e) { return {}; }
  }
  function qRecKey(k) {
    var s = sessionStudent();
    return (s ? s.id : 'anon') + '|' + (unit ? unit.id : '') + '|' + k;
  }
  function qRecLoad(k, limit) {
    var rec = qStore()[qRecKey(k)];
    if (!rec) return null;
    if (U.dayKey(rec.at) !== U.dayKey(new Date().toISOString())) return null;
    /* 0초·꽉 찬 시간·다른 제한시간 기록은 쓸모없다 — 새 제한시간으로 시작한다 */
    if (Number(rec.limit) !== Number(limit)) return null;
    if (!(Number(rec.left) > 0) || Number(rec.left) >= Number(limit)) return null;
    return { left: Math.floor(Number(rec.left)) };
  }
  function qRecSave() {
    if (!qTimer.key || !unit) return;
    try {
      var all = qStore();
      all[qRecKey(qTimer.key)] = { left: qTimer.left, limit: qTimer.limit, at: new Date().toISOString() };
      window.localStorage.setItem(QTIMER_KEY, JSON.stringify(all));
    } catch (e) {}
  }
  function qRecClear(k) {
    if (!k) return;
    try {
      var all = qStore();
      delete all[qRecKey(k)];
      window.localStorage.setItem(QTIMER_KEY, JSON.stringify(all));
    } catch (e) {}
  }

  /* 지금 화면이 '학생이 답해야 하는 문항'이면 타이머 정보를, 아니면 null 을 돌려준다.
     개념 카드·해설·쪼개기처럼 채점이 아닌 단계는 시간을 재지 않는다. */
  function markKeyOf(cur) {
    if (!cur || !unit) return '';
    if (cur.stage === 'hook') return unit.id + '|hook';
    if (cur.item && cur.item.id) return unit.id + '|' + cur.item.id;
    return '';
  }
  function timerSpec(cur) {
    if (!cur || !engine || !unit) return null;
    if (preview) return null;        /* 🧪 체험·미리보기 — 제한시간 타이머는 돌리지 않는다 (2026-12-14 #73770) */
    var S = engine.S(), L = limits(), id = unit.id;
    if (cur.stage === 'hook') {
      if (S.hook.answered || last) return null;
      return { key: id + '|hook', kind: 'hook', limit: L.hook };
    }
    if (cur.stage === 'blank') {
      if (!cur.item || last) return null;
      return { key: id + '|' + cur.item.id + '|blank', kind: 'blank', limit: L.blank };
    }
    if (cur.stage === 'ox') {
      if (!cur.item) return null;
      if (cur.phase === 'ask') {
        if (last) return null;
        return { key: id + '|' + cur.item.id + '|ox', kind: 'ox', limit: L.ox };
      }
      if (cur.phase === 'fix') {
        /* X 를 맞힌 직후(lastAct='ox')만 바른 답 입력에 40초를 새로 준다 */
        if (last && lastAct !== 'ox') return null;
        return { key: id + '|' + cur.item.id + '|fix', kind: 'oxFix', limit: L.oxFix };
      }
      return null;
    }
    if (cur.stage === 'mc') {
      if (!cur.item) return null;
      if (cur.phase === 'ask') {
        if (last) return null;
        return { key: id + '|' + cur.item.id + '|mc', kind: 'mc', limit: L.mc };
      }
      if (cur.phase === 'retry') {
        if (last && lastAct === 'retry') return null;
        return { key: id + '|' + cur.item.id + '|retry', kind: 'mc', limit: L.mc };
      }
      if (cur.phase === 'twin') {
        if (last && lastAct === 'twin') return null;
        return { key: id + '|' + cur.item.id + '|twin', kind: 'mc', limit: L.mc };
      }
      if (cur.phase === 'split') {
        /* 2026-12-02 사용자 제보(문제 풀 때 타이머가 안 보임) — 쪼개기에서도 5지선다 제한시간을 잰다 */
        return { key: id + '|' + cur.item.id + '|split', kind: 'mc', limit: L.mc };
      }
      return null;
    }
    if (cur.stage === 'essay') {
      if (!cur.item || last) return null;
      return { key: id + '|' + cur.item.id + '|essay', kind: 'essay', limit: L.essay };
    }
    return null;
  }

  /* 2026-12-06 사용자 지시 — "시계가 헤더에도 있고 바로 아래 줄에도 중복"
     본문 카드 안의 작은 시계는 지우고, 스크롤해도 보이는 헤더의 #qTimerTop 하나만 남긴다. */
  function qTimerChip() { return ''; }

  /* 오답·시간 초과 표시 — 원장님 빨간 색연필 손그림 별(assets/red_pencil_star.png). 문제를 가리지 않게 번호 옆에 작게 들어간다. (2026-12-20 손그림 교체) */
  function missStarHtml() {
    if (!unit || !engine || !missKey) return '';
    var cur = engine.current();
    if (markKeyOf(cur) !== missKey) return '';
    return '<span class="missstar" aria-hidden="true" title="다시 볼 문제"><img src="assets/red_pencil_star.png" alt="" draggable="false"></span>';
  }

  /* 2026-12-03 사용자 지정 — "타이머는 남은시간 글자는 빼고 폭을 줄여서 조금 위로 올리고
     0.01초까지 표시해서 긴박감을 주고 시간이 다되갈때 경고효과 시간은 좀더 앞당기고
     색상은 좀더 강렬한 파스텔 핑크로 반짝반짝 크고작게 재촉하듯이!"
     → 남은 시간을 0.01초까지 보여 주고(1초 칸의 지난 시간을 빼서 부드럽게 줄어든다),
       남은 시간이 30초 이하이거나 35% 이하면 파스텔 핑크로 반짝이며 두근거린다. */
  function qTimerLeft() {
    if (!qTimer.active) return 0;
    /* 보기를 가려 둔 5초는 문제를 읽는 시간 — 그 문항의 제한시간은 흐르지 않는다 */
    if (holdPausesTimer()) return qTimer.left;
    var passed = qTimer.startAt ? (Date.now() - qTimer.startAt) / 1000 : 0;
    passed = Math.max(0, Math.min(0.999, passed));      /* 다음 1초 칸이 오기 전까지만 */
    return Math.max(0, qTimer.left - passed);
  }
  function paintQTimer() {
    var el = $('qTimerChip');
    var top = $('qTimerTop');
    if (!qTimer.active) {
      if (el) el.hidden = true;
      if (top) top.hidden = true;
      return;
    }
    var s = qTimerLeft();
    if (s < 0.005) s = 0;
    var m = Math.floor(s / 60), sec = s - m * 60;
    var label = '⏱ ' + m + ':' + (sec < 10 ? '0' : '') + sec.toFixed(2);
    var ratio = qTimer.limit ? (s / qTimer.limit) : 1;
    var lvl = (s <= 10) ? 'danger' : ((ratio <= 0.35 || s <= 15) ? 'warn' : '');
    var lim = Math.round(qTimer.limit / 6) / 10;
    if (el) {
      el.hidden = false;
      el.textContent = label;
      el.className = 'chip timer' + (lvl ? ' ' + lvl : '');
      el.title = '제한시간 ' + lim + '분';
    }
    /* 상단 고정 헤더의 큰 타이머 — 문제 카드가 길어 스크롤해도 항상 보인다 */
    if (top) {
      top.hidden = view !== 'lesson';
      top.textContent = label;
      top.className = 'qtimer-top' + (lvl ? ' ' + lvl : '');
      top.title = '제한시간 ' + lim + '분';
    }
  }

  function stopQTimer() {
    qTimer.active = false; qTimer.left = 0; qTimer.key = ''; qTimer.limit = 0; qTimer.spec = null; qTimer.startAt = 0;
    if (qPaint) { qPaint(); qPaint = null; }
    paintQTimer();
  }
  function ensureQInterval() {
    if (!qInterval && window.setInterval) {
      qInterval = repeat(function () {
        if (qTimer.active && view === 'lesson') tickQTimer(1);
      }, 1000);
    }
    if (!qPaint && window.setInterval) {
      /* 0.01초까지 흐르는 표시 — 숫자가 끊겨 보이지 않게 40ms 마다 다시 그린다 */
      qPaint = repeat(function () {
        if (qTimer.active && view === 'lesson') paintQTimer();
      }, 40);
    }
  }
  function syncQTimer() {
    var cur = (view === 'lesson' && engine && unit) ? engine.current() : null;
    var spec = timerSpec(cur);
    if (!spec || !spec.limit) { stopQTimer(); return; }
    if (spec.key === qTimer.blocked) { stopQTimer(); return; }
    if (qTimer.key !== spec.key) {
      qTimer.key = spec.key; qTimer.limit = spec.limit; qTimer.spec = spec;
      var rec = qRecLoad(spec.key, spec.limit);
      qTimer.left = rec ? rec.left : spec.limit;
      qTimer.active = true; qTimer.firing = false;
      qTimer.startAt = Date.now();
      qRecSave();
    } else {
      if (qTimer.limit !== spec.limit) {
        qTimer.limit = spec.limit;
        var rec2 = qRecLoad(spec.key, spec.limit);
        qTimer.left = rec2 ? rec2.left : spec.limit;
        qTimer.startAt = Date.now();
      }
      qTimer.spec = spec;
      qTimer.active = true;
    }
    paintQTimer();
    ensureQInterval();
  }
  function tickQTimer(by) {
    if (!qTimer.active) return 0;
    if (holdPausesTimer()) { qTimer.startAt = Date.now(); return qTimer.left; }   /* 보기를 가리는 5초는 멈춤 */
    qTimer.left = Math.max(0, qTimer.left - (Number(by) || 1));
    qTimer.startAt = Date.now();          /* 0.01초 표시의 기준점을 새로 잡는다 */
    qRecSave();
    paintQTimer();
    if (qTimer.left === 0) qTimeout();
    return qTimer.left;
  }
  function qTimeout() {
    if (!qTimer.active || qTimer.firing) return;
    var key = qTimer.key, limit = qTimer.limit;
    qTimer.firing = true;
    qTimer.active = false; qTimer.left = 0; qTimer.key = '';
    qTimer.blocked = key;             /* 이 문항은 다시 굴리지 않는다(0초 재타임아웃 방지) */
    qRecClear(key);
    paintQTimer();
    var res = engine && engine.timeout ? engine.timeout(limit) : null;
    if (!res) { qTimer.firing = false; return; }
    cancelAutoNext();
    hideStamp();
    sendEvent(res);
    if (res.feedback) { res.feedback.okFlag = false; res.feedback.timedOut = true; }
    last = res; lastAct = 'timeout';
    missKey = markKeyOf(engine.current());
    saveSnapshot();
    render();
    toast('제한시간을 넘겨 자동으로 오답 처리했어요.', 'no');
    raiseAlert('timeout', { item: currentItemId(), unit: unit ? unit.id : '', limit: limit });
    qTimer.firing = false;
  }

  /* 정답 동그라미 — 선생님이 빨간 색연필로 그린 큰 손그림 */
  function showStamp(hold) {
    var el = $('stampMark');
    if (!el) return;
    el.hidden = false;
    el.className = 'stampmark';
    el.className = 'stampmark show' + (hold ? ' hold' : '');
  }
  function hideStamp() {
    var el = $('stampMark');
    if (!el) return;
    el.hidden = true;
    el.className = 'stampmark';
  }
  function holdStamp() {
    var el = $('stampMark');
    if (el && !el.hidden) el.className = 'stampmark show hold';
  }

  /* 단계·단원 만점 — 선생님 빨간펜 손글씨 100 */
  var hundredTimer = null;
  function showHundred(label) {
    var el = $('hundredMark');
    if (!el) return;
    var lb = $('hundredLabel');
    if (lb) lb.textContent = label || '';
    el.hidden = false;
    el.className = 'hundredmark';
    el.className = 'hundredmark show';
    if (hundredTimer && window.clearTimeout) window.clearTimeout(hundredTimer);
    if (window.setTimeout) hundredTimer = window.setTimeout(hideHundred, 5000);
  }
  function hideHundred() {
    var el = $('hundredMark');
    if (!el) return;
    el.hidden = true;
    el.className = 'hundredmark';
  }
  function checkCelebrate() {
    if (!engine || !engine.drainCelebrate) return;
    var cur = engine.current();
    if (cur && cur.stage === 'done') { engine.drainCelebrate(); return; }   /* 단원 만점은 finish가 알린다 */
    var list = engine.drainCelebrate();
    if (!list.length) return;
    var c = list[list.length - 1];
    showHundred(c.label + ' 올클리어!');
    raiseAlert('perfect_stage', { unit: unit ? unit.id : '', stage: c.stage, label: c.label });
  }

  /* 정답 → 0.9초 뒤 다음 문항/단계로 (오답은 넘기지 않는다) */
  var STAMP_ACTS = { hook: 1, blank: 1, ox: 1, fix: 1, mc: 1, retry: 1, twin: 1, essay: 1 };
  function stampable(act, cur) {
    if (!STAMP_ACTS[act]) return false;
    if (act === 'ox' && cur && cur.phase === 'fix') return false;  /* X 판단만 맞음 — 바른 답까지 채워야 */
    return true;
  }
  /* 2026-12-15 세븐 파스텔 — 채점 표시.
     5지선다·쌍둥이·1줄 인출·관련 OX 는 문제 카드 위에 크라우드픽 색연필
     동그라미(정답)/별표(오답)를 그리고 화면을 맨 위로 올린다.
     그 밖의 단계(훅·빈칸·OX·서술형)는 지금까지의 큰 빨간 동그라미를 그대로 둔다. */
  var SEV_MARK_ACTS = { mc: 1, retry: 1, twin: 1, recall: 1, related: 1, hint: 1, whatif: 1 };
  function sevMarkChoice(act, cur, ok, hold) {
    if (window.Seven && SEV_MARK_ACTS[act] && cur && cur.stage === 'mc') {
      var body = $('lessonBody');
      var host = (body && body.querySelector) ? body.querySelector('.card.pad') : null;
      if (host) {
        /* 정답이면 정답 선지 안, 오답이면 내가 고른 선지 위에 색연필 표시를 그린다 */
        var target = host.querySelector(ok ? '.choice.ok' : '.choice.no');
        Seven.pencilAt(host, !!ok, target);
        return;
      }
    }
    if (ok) showStamp(hold);
  }
  function canAutoNext(act, cur) {
    if (!stampable(act, cur) || !cur) return false;
    if (cur.stage === 'essay' && cur.pos >= cur.count) return false;  /* 단원 마지막은 리포트를 보여 준다 */
    return true;
  }
  function armAutoNext(ms) {
    cancelAutoNext();
    var wait = Number(ms) || AUTO_NEXT_MS;
    autoDue = Date.now() + wait;
    if (!window.setTimeout) return;
    autoId = window.setTimeout(function () {
      autoId = null;
      if (!autoDue) return;
      autoDue = 0;
      if (view === 'lesson') goNext();
    }, wait);
  }
  function cancelAutoNext() {
    if (autoId && window.clearTimeout) window.clearTimeout(autoId);
    autoId = null; autoDue = 0;
  }
  function autoPending() { return autoDue > 0; }
  function fireAutoNext() {
    if (!autoDue) return false;
    autoDue = 0;
    if (autoId && window.clearTimeout) window.clearTimeout(autoId);
    autoId = null;
    if (view !== 'lesson') return false;
    return goNext();
  }
  function goNext() {
    if (!engine) return false;
    explainClose();                       /* 해설을 닫고 넘어가면 읽은 시간 기록 */
    cancelAutoNext();
    cancelSplitAuto();
    var r = engine.next();
    if (!r || r.advance === 'stay') return false;
    last = null; lastAct = ''; essayDraft = '';
    missKey = '';
    hideStamp();
    saveSnapshot();
    render();
    /* 2026-12-07 사용자 지시 — 어느 단계든 다음 문제로 넘어가면 항상 맨 위로 */
    scrollLessonTop();
    scrollDocTop();
    checkCelebrate();
    return true;
  }

  /* =====================================================================
     렌더링 — 5단계
     ===================================================================== */
  var renderedKey = '';
  /* 모바일 브라우저는 고정 하단 버튼을 누른 뒤 스크롤을 되돌리는 경우가 있어 한 번 더 올린다 */
  function scrollDocTop() {
    try { if (window.scrollTo) window.scrollTo({ top: 0, left: 0, behavior: 'auto' }); } catch (e) {
      try { window.scrollTo(0, 0); } catch (e2) {}
    }
  }
  function scrollLessonTop() {
    /* 단계·국면·문항이 바뀌면 맨 위부터 보여 준다.
       모바일에서 1차 쪼개기로 들어올 때 본문제 카드가 상단 고정 헤더 뒤로 올라가 가려지던 문제(2026-12-02 제보) */
    try { if (window.scrollTo) window.scrollTo(0, 0); } catch (e) {}
    var v = $('lessonView');
    if (v && v.scrollTop) v.scrollTop = 0;
  }
  function render() {
    if (!engine || !unit) return;
    var cur = engine.current();
    if ((cur.stage !== 'concept' || !cloze || cloze.done || cloze.phase === 'review') && (clozeMic.rec || clozeMic.listening)) clozeMicStop();   /* 2026-12-26 — 개념카드 빈칸을 벗어나면 🎤 말로 채우기 듣기도 멈춘다 */
    sevPaintLesson(cur);      /* 세븐 파스텔 — 단계(카드)마다 한 톤 */
    if (blankPeekOn && cur.stage !== 'blank') blankPeekOn = false;   /* 단계를 벗어나면 본문 보기는 접는다 */
    if (clozePeekKey && cur.stage !== 'concept') clozePeekKey = '';
    if (termPopAt) closeTermPop();
    renderRail(cur);
    renderProgress();
    var b = $('lessonBody');
    if (!b) return;
    b.className = 'lesson-body' + ((cur.stage === 'hook' || cur.stage === 'concept' || cur.stage === 'ox') ? ' focus' : '');
    b.innerHTML = '';
    if (cur.stage === 'done') { finish(); return; }
    if (!last) hideStamp();
    if (cur.stage === 'hook') b.innerHTML = renderHook(cur.item);
    else if (cur.stage === 'concept') b.innerHTML = renderConcept(cur);
    else if (cur.stage === 'blank') b.innerHTML = renderBlank(cur);
    else if (cur.stage === 'ox') b.innerHTML = renderOx(cur);
    else if (cur.stage === 'mc') b.innerHTML = renderMc(cur);
    else if (cur.stage === 'essay') b.innerHTML = renderEssay(cur);
    bindActs(b);
    if (cur.stage === 'concept') startReveal(cur);
    renderActionBar(cur);
    syncQTimer();
    updateSync();
    touch();
    var key = cur.stage + '|' + (cur.phase || '') + '|' + ((cur.item && cur.item.id) || '') + '|' + (cur.idx || 0);
    if (key !== renderedKey) {
      renderedKey = key;
      scrollLessonTop();
    }
    /* 보기 타일 말풍선은 다 그린 뒤 빈칸 자리에 맞춰 앉힌다 */
    placeClozePop();
  }

  function renderRail(cur) {
    var n = $('stepRail');
    if (!n) return;
    /* 2026-12-06 꽉 찬 화면 — 5단계 글자(1차 지문·개념 | 2차 빈칸 …)를 지우고 3px 진행선만 남긴다.
       지금 몇 단계인지는 오른쪽 작은 1/5 칩(#stageNo)과 채워진 칸으로 충분하다. */
    var steps = [
      { k: 'concept', t: '1차 지문·개념' },
      { k: 'blank', t: '2차 빈칸' },
      { k: 'ox', t: '3차 OX' },
      { k: 'mc', t: '4차 실전' },
      { k: 'essay', t: '5차 서술형' }
    ];
    var order = { hook: 0, concept: 0, blank: 1, ox: 2, mc: 3, essay: 4, done: 5 };
    var curIdx = order[cur.stage] === undefined ? 0 : order[cur.stage];
    n.innerHTML = steps.map(function (s, i) {
      var cls = i < curIdx ? 'done' : (i === curIdx ? 'cur' : '');
      return '<div class="s ' + cls + '" title="' + s.t + '"><div class="bar"><i></i></div></div>';
    }).join('');
    var no = $('stageNo');
    if (no) no.textContent = Math.min(curIdx + 1, 5) + '/5';
  }
  function renderProgress() {
    var p = engine.progress();
    var bar = $('lessonProgress');
    if (bar) bar.style.width = p.pct + '%';
  }

  function fbHtml(f) {
    if (!f) return '';
    var cls = f.okFlag === false ? 'no' : (f.okFlag === true ? 'ok' : '');
    if (f.solution || f.timeout) cls = 'warn';
    var html = '<div class="feedback ' + cls + '">';
    html += '<h4>' + esc(f.title || '') + '</h4>';
    if (f.answer) html += '<div class="ans">정답 · ' + esc(f.answer) + '</div>';
    if (f.why) html += '<p class="why">' + f.why.replace(/\n/g, '<br>') + '</p>';
    if (f.tip) html += '<div class="tipcard">💡 ' + esc(f.tip) + '</div>';
    if (f.counter) html += '<p class="why" style="margin-top:8px">' + esc(f.counter) + '</p>';
    if (f.missing && f.missing.length) {
      html += '<div class="kwlist">' + f.missing.map(function (k) { return '<span class="kw miss">' + esc(k.k) + '</span>'; }).join('') + '</div>';
    }
    if (f.matched && f.matched.length) {
      html += '<div class="kwlist">' + f.matched.map(function (k) { return '<span class="kw hit">' + esc(k) + '</span>'; }).join('') + '</div>';
    }
    /* 모범답안 — 채점 핵심어를 진한 색·굵은 글씨로 강조(2026-12-02 사용자 지정: "밑줄보다 진하게 다른색으로") */
    if (f.model) {
      html += '<div class="model"><b>모범답안</b>' +
        (f.keywords && f.keywords.length ? '<span class="model-key">진한 파란 글씨 = 꼭 넣어야 할 핵심어</span>' : '') +
        '<br>' + U.emphasize(f.model, f.keywords || []) + '</div>';
    }
    if (f.autoNext) html += autoNextHtml(f.autoNextMs);
    html += '</div>';
    return html;
  }

  /* 자동 넘김 안내 — 몇 초 뒤 넘어가는지와 [멈추기] (2026-12-06 해설 화면 공통) */
  function autoNextHtml(ms) {
    var waitSec = Math.round((ms || AUTO_NEXT_MS) / 1000 * 10) / 10;
    return '<div class="autonext" id="autoNext">' + waitSec + '초 뒤 다음으로 넘어갑니다 · ' +
      '<button class="linkbtn" type="button" data-act="auto-stop">멈추기</button></div>';
  }

  function isOxChoice(o) {
    /* 보기 글자 자체가 O/X 기호인 경우 — ⭕ O 처럼 큰 기호와 작은 글자가 겹치지 않게 한 번만 보여 준다 */
    return /^(O|X|⭕|❌|○|×|ｘ|o|x)$/i.test(String(o === null || o === undefined ? '' : o).trim());
  }

  function renderHook(h) {
    var html = '<div class="hookbox"><div class="row" style="justify-content:space-between;align-items:center;margin-bottom:8px">' +
      '<div class="row" style="gap:8px;align-items:center;min-width:0">' + missStarHtml() +
      '<div class="who" style="margin:0">' + (unit.subject === 'ele' ? '헷갈리는 표기 깨기' : (unit.subject === 'mid' ? '문학·문법 함정 미리 보기' : '수능식 함정 미리 보기')) + '</div></div>' +
      qTimerChip() + '</div>' +
      '<div class="q">' + esc(h.q) + '</div>';
    if (last) {
      html += '<div style="margin-top:14px">' + fbHtml(last.feedback) + '</div>';
    } else if (engine.S().hook.answered) {
      /* 새로고침으로 돌아온 경우 — 이미 답한 훅은 다시 고르지 않고 다음으로 이어 간다 */
      html += '<p class="small" style="margin-top:12px;opacity:.8">이미 답한 질문이에요. 아래 버튼으로 개념 카드를 이어서 보세요.</p>';
    } else {
      html += '<div class="opt">' + (h.options || ['O', 'X']).map(function (o, i) {
        /* 2026-12-02 제보(보기 OX 큰것·작은것 중복) — 이미 O/X 기호인 보기에는 ⭕/❌를 붙이지 않는다 */
        var ox = isOxChoice(o);
        var pre = (!ox && h.options && h.options.length === 2) ? (i === 0 ? '⭕ ' : '❌ ') : '';
        return '<button data-act="hook" data-v="' + (i === 0 ? '1' : '0') + '"' + (ox ? ' class="oxpick"' : '') + '>' +
          pre + esc(ox ? String(o).trim().toUpperCase() : o) + '</button>';
      }).join('') + '</div>';
      /* 2026-12-15 세븐 파스텔 — O/X 설명 줄은 오늘도 보는 화면이라 뺐다(버튼만 크게) */
    }
    html += '</div>';
    return html;
  }

  /* 🎯 근거 문장 터치 — 고른 문장이 근거인지 확인하고, 틀리면 1:1 비교 카드를 보여 준다 */
  var evPick = null, evKey = '', evSeen = {};
  /* 2026-12-06 사용자 지시 — "선지 안 읽고 다다닥 넘어갈 수 있으니까 하나당 2~3초 틈을 둬야"
     새 선지를 열면 2.5초 동안 다른 새 선지는 열리지 않는다(이미 연 선지는 다시 볼 수 있다). */
  var EV_COOLDOWN_MS = 2500;
  function evCooldownMs() { return window.KOR_NO_EV_COOLDOWN ? 0 : EV_COOLDOWN_MS; }   /* 테스트용 끄기 스위치 */
  var evLockUntil = 0, evLockId = 0;
  function evClearLock() {
    if (evLockId && window.clearTimeout) { try { window.clearTimeout(evLockId); } catch (e) {} }
    evLockId = 0; evLockUntil = 0;
  }
  /* 2026-12-06 사용자 지시 — "선지 다섯개 다 터치해봐야 넘어가면 좋겠고 설명도 선지 바로 아래" */
  function evSeenCount(cur) {
    var ev = cur && cur.item && cur.item.evidence;
    if (!ev || !ev.passage || !ev.passage.length) return { n: 0, seen: 0 };
    var n = ev.passage.length, s = 0;
    for (var i = 0; i < n; i++) if (evSeen[i]) s += 1;
    return { n: n, seen: s };
  }
  /* 2026-12-06 사용자 지시 — "선지 ox 한번에 나오면 안되고"
     1차 쪼개기는 한 번에 선지 하나만 보여 주고, 맞히면 해설을 잠깐 보여 준 뒤 다음 선지로 자동으로 넘어간다. */
  var splitAt = 0, splitKey = '', splitAutoId = 0;
  function splitKeyOf(cur) { return (unit ? unit.id : '') + '#' + (cur ? cur.idx : 0) + '#' + (cur && cur.item ? cur.item.id : ''); }
  function splitShownIndex(cur, n) {
    var k = splitKeyOf(cur);
    if (k !== splitKey) { splitKey = k; splitAt = 0; }
    if (splitAt >= n || splitAt < 0) splitAt = 0;
    return splitAt;
  }
  function cancelSplitAuto() {
    if (splitAutoId && window.clearTimeout) { try { window.clearTimeout(splitAutoId); } catch (e) {} }
    splitAutoId = 0;
  }
  /* 맞힌 선지 다음의 아직 안 맞힌 선지로 — 없으면 그대로(엔진이 다음 단계로 넘길 것) */
  function advanceSplitAfter(solved) {
    var c2 = engine && engine.current();
    if (!c2 || c2.stage !== 'mc' || c2.phase !== 'split') return false;
    var n2 = (c2.item.choices || []).length, sp = engine.S().mc.split || {}, nextAt = -1, k3;
    for (k3 = solved + 1; k3 < n2; k3++) if (!(sp[k3] && sp[k3].ok)) { nextAt = k3; break; }
    if (nextAt < 0) for (k3 = 0; k3 < n2; k3++) if (!(sp[k3] && sp[k3].ok)) { nextAt = k3; break; }
    if (nextAt < 0) return false;
    splitAt = nextAt;
    last = null; lastAct = '';
    render();
    return true;
  }
  function evDiff(a, b) {
    /* 두 문장에서 앞뒤가 같은 부분은 그대로 두고, 가운데 달라진 부분만 <em>으로 감싼다 */
    a = String(a || ''); b = String(b || '');
    var i = 0, j = 0;
    while (i < a.length && i < b.length && a.charAt(i) === b.charAt(i)) i++;
    while (j < a.length - i && j < b.length - i && a.charAt(a.length - 1 - j) === b.charAt(b.length - 1 - j)) j++;
    var mid = a.slice(i, a.length - j);
    if (!mid) return esc(a);
    return esc(a.slice(0, i)) + '<em class="ev-diff">' + esc(mid) + '</em>' + esc(a.slice(a.length - j));
  }
  function renderEvidence(c, cur) {
    var ev = c.evidence;
    var key = unit.id + '|' + c.h + '|' + cur.idx;
    if (key !== evKey) { evKey = key; evPick = null; evSeen = {}; evClearLock(); }
    var n = ev.passage.length, seenN = 0, k;
    for (k = 0; k < n; k++) if (evSeen[k]) seenN += 1;
    var nowTs = Date.now();
    var locked = nowTs < evLockUntil;
    if (locked && window.setTimeout) {
      if (evLockId) { try { window.clearTimeout(evLockId); } catch (e) {} }
      evLockId = window.setTimeout(function () { evLockId = 0; if (Date.now() >= evLockUntil) render(); }, Math.max(80, evLockUntil - nowTs));
    }
    var html = '<div class="ev-box">' +
      '<div class="ev-ask">🎯 근거 문장 터치 — ' + esc(ev.ask) + '</div>' +
      '<div class="ev-count">' + seenN + ' / ' + n + ' 문장 확인' +
      (locked && seenN < n ? ' · ⏳ ' + Math.ceil((evLockUntil - nowTs) / 1000) + '초 뒤 다음 선지' : '') + '</div>' +
      '<div class="ev-passage">' + ev.passage.map(function (t, i) {
        var seen = !!evSeen[i], isAns = (i === ev.answer);
        var cls = 'ev-sent' + (seen ? (isAns ? ' ok' : ' no') : (locked ? ' wait' : ''));
        var out = '<div class="ev-item">' +
          '<button class="' + cls + '" type="button" data-act="ev" data-i="' + i + '"' + (!seen && locked ? ' disabled' : '') + '>' +
          '<span class="ev-no">' + (i + 1) + '</span><span class="ev-t">' + esc(t) + '</span>' +
          (seen ? '<span class="ev-mark">' + (isAns ? '🎯 근거' : '근거 아님') + '</span>' : '') +
          '</button>';
        if (seen) {
          out += '<div class="ev-inl ' + (isAns ? 'ok' : 'no') + '">' +
            (isAns
              ? '<b>🎯 정확해요 — 이 문장이 근거예요.</b><p>' + esc(ev.why) + '</p>'
              : '<b>이 문장은 근거가 아니에요.</b><p>' +
                esc((ev.trap && (ev.trap[String(i)] || ev.trap[i])) || '질문이 묻는 것과 바로 이어지는 문장을 다시 찾아보세요.') + '</p>') +
            '</div>';
        }
        return out + '</div>';
      }).join('') + '</div>';
    if (seenN >= n) {
      html += '<div class="ev-fb ok"><b>👍 ' + n + '개 문장을 모두 확인했어요.</b></div>';
    }
    return html + '</div>';
  }

  /* ---------------- 📖 줄글 지그재그 구멍 (2026-12-06 사용자 지시 "국어도 구멍 지그재그") -------------
     과사역(과학사회끝판왕) 1차 개념카드의 '줄글 그대로 한 자리씩 뚫리는 빈칸'을 국어 지문에도 붙인다.
     · 지문은 그대로 두고 핵심 개념어(<b>핵심어</b>·카드의 개념어) 자리만 □ 네모칸으로 뚫는다.
     · 한 번에 한 자리만 — 맞히면 글자로 돌아가고 다음 자리가 뚫린다. 순서는 문단을 위·아래로
       오가는 지그재그(첫째 줄 → 끝 줄 → 다시 첫째 줄)라 지문을 계속 읽으며 맥락으로 유추한다.
     · 틀린 자리는 정답을 붙여 두고, 한 바퀴 뒤 [틀린 칸만 다시 풀기]로 한 번 더 푼다.
     · 다 채우면 같은 카드의 🎯 근거 문장 터치로 이어진다(구멍 → 근거 확인 → 다음 카드). */
  var cloze = null, clozeSeen = {}, clozeStartId = 0;
  var clozePeekKey = '';        /* 2026-12-11 — '본문 보기'를 눌러 원문을 페쳐 둔 카드 키 */
  var blankPeekOn = false;      /* 2026-12-11 — 2차 빈칸에서 [본문 보기]를 열어 둔 상태 */
  function clozeWord(raw, minLen) {
    var t = String(raw == null ? '' : raw).replace(/<[^>]*>/g, '').replace(/^[\s\u00a0]+|[\s\u00a0]+$/g, '');
    var l = t.replace(/\s+/g, '');
    var lo = minLen == null ? 2 : minLen;
    if (l.length < lo || l.length > 8) return null;
    if (!/^[가-힣0-9A-Za-z]+$/.test(l)) return null;
    return { term: t, letters: l };
  }
  /* 이 카드의 개념어만 (다른 단원·사전 낱말은 구멍으로 뚫지 않는다) — 긴 말부터 */
  function coreTermsOf(c) {
    var out = [], seen = {};
    ((c && c.terms) || []).forEach(function (t) {
      if (!t || !t.t || seen[t.t]) return;
      if (!/[가-힣A-Za-z]/.test(String(t.t))) return;
      seen[t.t] = 1;
      out.push({ t: String(t.t), hanja: t.hanja || '', mean: t.mean || '', key: 1 });
    });
    out.sort(function (a, b) { return String(b.t).length - String(a.t).length; });
    return out;
  }
  /* 구멍 후보 — <b>핵심어와 카드의 개념어, 겹치지 않게, 같은 말은 한 번만 */
  /* 2026-12-07 사용자 지시 — "구멍은 다다익선: 한 지문의 핵심 개념어·핵심 어휘를 가능한 한 많이"
     · <b>핵심어 안의 긴 말('물과 이산화탄소')은 낱말마다 따로 뚫고,
     · 같은 말이 여러 번 나오면 두 번까지 자리를 달리해 뚫는다(그 문단을 다시 읽게). */
  var CLOZE_MAX_SAME = 2;
  function clozeTargets(html, core) {
    var pieces = bodyPieces(html), cands = [];
    function addCand(piece, para, s, e, w, inB) {
      cands.push({ piece: piece, para: para, s: s, e: e, term: w.term, letters: w.letters, inB: !!inB });
    }
    /* 글자 뭉치 안의 낱말마다 후보 — 굵은 말이 통째로 8자를 넘어도 안에 낱말을 뚫는다 */
    function addWords(piece, para, text, base, inB) {
      var re = /[가-힣0-9A-Za-z]+/g, m;
      while ((m = re.exec(text))) {
        var w = clozeWord(m[0], 1);
        if (!w) continue;
        if (w.letters.length < 2 && termIndexOf(core, w.term) < 0) continue;   /* 한 글자는 카드 개념어만 */
        addCand(piece, para, base + m.index, base + m.index + m[0].length, w, inB);
      }
    }
    for (var k = 0; k < pieces.length; k++) {
      var pc = pieces[k], para = (pc.para == null ? 0 : pc.para);
      if (!pc.text) continue;
      var hits = findTermHits(pc.text, core);
      for (var h = 0; h < hits.length; h++) {
        var w0 = clozeWord(core[hits[h].ti].t);
        if (w0) addCand(k, para, hits[h].s, hits[h].e, w0, pc.b);
      }
      if (pc.b) addWords(k, para, pc.text, 0, true);   /* 용어 목록에 없는 <b>핵심어 */
    }
    /* 굵은 핵심어·긴 낱말을 먼저 자리에 앉히고, 겹치는 후보는 버린다 */
    cands.sort(function (a, b) {
      if (a.inB !== b.inB) return a.inB ? -1 : 1;
      if (a.letters.length !== b.letters.length) return b.letters.length - a.letters.length;
      return a.piece - b.piece || a.s - b.s;
    });
    var out = [], usedSpan = {}, wordN = {};
    for (var i = 0; i < cands.length; i++) {
      var c1 = cands[i], keep = true;
      var span = c1.piece + ':' + c1.s + ':' + c1.e;
      if (usedSpan[span]) continue;
      if ((wordN[c1.letters] || 0) >= CLOZE_MAX_SAME) continue;
      for (var j = 0; j < out.length; j++) {
        if (out[j].piece !== c1.piece) continue;
        if (c1.s < out[j].e && out[j].s < c1.e) { keep = false; break; }
      }
      if (!keep) continue;
      usedSpan[span] = 1;
      wordN[c1.letters] = (wordN[c1.letters] || 0) + 1;
      out.push(c1);
    }
    out.sort(function (a, b) { return a.piece - b.piece || a.s - b.s; });   /* 읽는 순서대로 */
    return out;
  }
  /* 빈칸 하나의 가나다순 보기 10글자 — 정답 글자 + 같은 단원·사전 개념어 글자로 채운다 */
  function clozeTiles(letters, seed) {
    var want = Math.max(10, letters.length), have = {}, out = [], i;
    for (i = 0; i < letters.length; i++) {
      out.push(letters.charAt(i));
      have[letters.charAt(i)] = (have[letters.charAt(i)] || 0) + 1;
    }
    var extra = [];
    function addChars(s) {
      s = String(s || '').replace(/\s+/g, '');
      for (var k = 0; k < s.length; k++) {
        var ch = s.charAt(k);
        if (!/[가-힣0-9A-Za-z]/.test(ch)) continue;
        if (extra.indexOf(ch) < 0) extra.push(ch);
      }
    }
    ((unit && unit.concepts) || []).forEach(function (c2) { (c2.terms || []).forEach(function (t) { addChars(t && t.t); }); });
    ((window.KOR_GLOSSARY) || []).forEach(function (g) { addChars(g && g.t); });
    var start = (seed || 0) * 3;                 /* 빈칸마다 다른 글자에서 시작해 지겹지 않게 */
    var pick = [];
    for (i = 0; i < extra.length && out.length + pick.length < want; i++) {
      var e1 = extra[(i + start) % extra.length];
      if (have[e1] || pick.indexOf(e1) >= 0) continue;
      pick.push(e1);
    }
    var FILL = '가나다라마바사아자차카타파하거너더러머버서어저처커터퍼허고노도로모보소오조초코토포호구누두루무부수우주추쿠투푸후기니디리미비시이지치키티피히';
    for (i = 0; i < FILL.length && out.length + pick.length < want; i++) {
      var ch2 = FILL.charAt((i + start) % FILL.length);
      if (have[ch2] || pick.indexOf(ch2) >= 0) continue;
      pick.push(ch2);
    }
    for (i = 0; out.length + pick.length < want; i++) pick.push(FILL.charAt(i % FILL.length));
    out = out.concat(pick).slice(0, want);
    out.sort(function (a, b) { return a < b ? -1 : (a > b ? 1 : 0); });   /* 가나다순 */
    return out;
  }
  /* 2026-12-11 원장님 지시 — "빈칸넣기 보기가 하나씩 빠지던데 그러니까 나중에는 읽어보지도 않고
     선택하네 선택하면 다른 보기가 추가되어 전체수가 유지되면 어떨까요?"
     → 글자를 하나 놓을 때마다 그 보기 자리를 '예비 보기' 글자로 갈아 끼워 보기 수를 처음 그대로 둔다.
     예비 글자는 같은 단원의 개념어·빈칸 정답 글자에서 가져오고, 모자라면 기본 글자로 채운다. */
  var CLOZE_FILL = '가나다라마바사아자차카타파하거너더러머버서어저처커터퍼허고노도로모보소오조초코토포호구누두루무부수우주추쿠투푸후기니디리미비시이지치키티피히';
  function clozeReserve(letters, seed) {
    var have = {}, extra = [], i, out = [];
    for (i = 0; i < String(letters || '').length; i++) have[letters.charAt(i)] = 1;
    function addText(s) {
      var t = String(s === null || s === undefined ? '' : s).replace(/<[^>]*>/g, ' ').replace(/\s+/g, '');
      for (var k = 0; k < t.length; k++) {
        var ch = t.charAt(k);
        if (!/[가-힣0-9A-Za-z]/.test(ch) || have[ch] || extra.indexOf(ch) >= 0) continue;
        extra.push(ch);
      }
    }
    ((unit && unit.concepts) || []).forEach(function (c) {
      (c.terms || []).forEach(function (t) { addText(t && t.t); });
    });
    ((unit && unit.blanks) || []).forEach(function (b) { addText(b.answer); });
    var start = ((seed || 0) * 7) % Math.max(1, CLOZE_FILL.length);
    for (i = 0; i < CLOZE_FILL.length && out.length < 24; i++) {
      var ch2 = CLOZE_FILL.charAt((i + start) % CLOZE_FILL.length);
      if (have[ch2] || extra.indexOf(ch2) >= 0) continue;
      extra.push(ch2);
    }
    for (i = 0; i < extra.length && out.length < 24; i++) out.push(extra[(i + start) % extra.length]);
    return out;
  }
  /* 빈칸 출제 순서 (2026-12-07 사용자 지시)
     "지문 전체를 위아래로 멀리 건너뛰지 말고 한 문단 안에서 앞→뒤→중간→앞… 로,
      문단별로 묶어 그 문단을 여러 번 자연스럽게 다시 읽게"
     → 문단은 읽는 순서대로 이어서 가고, 그 문단 안의 빈칸만 앞·뒤를 번갈아 오간다. */
  function clozeZigzag(blanks) {
    var byPara = {}, keys = [];
    (blanks || []).forEach(function (b) {
      var p = (b.para == null ? b.piece : b.para);
      if (!byPara[p]) { byPara[p] = []; keys.push(p); }
      byPara[p].push(b.no);
    });
    keys.sort(function (a, b) { return a - b; });
    var out = [];
    keys.forEach(function (p) {
      var arr = byPara[p].slice().sort(function (a, b) { return a - b; });   /* 그 문단의 읽는 순서 */
      var lo = 0, hi = arr.length - 1;
      while (lo <= hi) {          /* 앞 → 뒤 → 앞 → 뒤 … (가운데에서 만난다) */
        out.push(arr[lo]);
        if (lo !== hi) out.push(arr[hi]);
        lo += 1; hi -= 1;
      }
    });
    return out;
  }
  function buildCloze(c, cur) {
    var core = coreTermsOf(c);
    var targets = clozeTargets(c.b, core);
    if (!targets.length) return null;
    var z = { key: cardKeyOf(cur), targets: targets, blanks: targets, letters: '', tiles: [], used: [],
              queue: [], qi: 0, phase: 'first', round: 1, active: 0, done: false, ok: false, tries: 0, wrong: 0 };
    for (var i = 0; i < targets.length; i++) {
      var t = targets[i];
      t.no = i;
      t.base = z.letters.length;
      t.chars = []; t.srcTile = []; t.tiles = clozeTiles(t.letters, i); t.used = [];
      t.want = t.tiles.length;
      t.reserve = clozeReserve(t.letters, i);      /* 쓴 보기 자리를 채울 예비 글자 */
      t.state = 'todo'; t.attempts = 0;
      for (var k = 0; k < t.letters.length; k++) { t.chars.push(''); t.srcTile.push(-1); }
      z.letters += t.letters;
    }
    z.queue = clozeZigzag(z.blanks);
    z.qi = 0;
    z.active = z.queue.length ? z.queue[0] : 0;
    return z;
  }
  function startCloze(cur) {
    var card = cur && cur.item;
    if (!card || !cur || cur.stage !== 'concept') return false;
    var key = cardKeyOf(cur);
    if (clozeSeen[key]) return false;
    var z = buildCloze(card, cur);
    if (!z) { clozeSeen[key] = true; return false; }
    if (clozeMic.rec || clozeMic.listening) clozeMicStop();   /* 2026-12-26 — 구멍을 새로 시작하면 듣던 말은 멈춘다 */
    cloze = z;
    return true;
  }
  function clearClozeStart() {
    if (clozeStartId) { try { window.clearTimeout(clozeStartId); } catch (e) { } }
    clozeStartId = 0;
  }
  /* 지문이 다 나타난 뒤 잠깐(1.1초) 뒤 자동으로 구멍이 뚫린다 — 원장님 미리보기에서는 안 한다 */
  function armClozeStart(key) {
    clearClozeStart();
    if (preview || clozeSeen[key]) return;
    clozeStartId = window.setTimeout(function () {
      clozeStartId = 0;
      var cur = engine && engine.current();
      if (!cur || cur.stage !== 'concept' || cardKeyOf(cur) !== key) return;
      if (cloze && cloze.key === key) return;
      if (clozeSeen[key]) return;
      if (startCloze(cur)) { last = null; lastAct = ''; render(); }
      else if (clozeSeen[key]) render();   /* 구멍이 없는 카드는 곧 근거 문장으로 */
    }, 1100);
  }
  /* 빈칸 하나(개념어 한 낱말)의 글자 칸 — 채점이 끝난 빈칸은 초록/빨강으로 남고, 틀린 자리엔 정답 */
  function clozeCellsHtml(blank) {
    var active = !!(cloze && !cloze.done && cloze.blanks[cloze.active] === blank);
    var out = '<span class="cb-group' + (blank.state === 'ok' ? ' ok' : (blank.state === 'bad' ? ' bad' : '')) +
      (active ? ' active' : '') + '" data-b="' + blank.no + '">';
    for (var k = 0; k < blank.letters.length; k++) {
      var ch = blank.chars[k] || '';
      out += '<button type="button" class="cb-cell' + (ch ? ' filled' : '') +
        (blank.state === 'ok' ? ' ok' : '') + (blank.state === 'bad' ? ' bad' : '') +
        '" data-act="cb-cell" data-i="' + (blank.base + k) + '">' + (ch ? esc(ch) : '□') + '</button>';
    }
    out += '</span>';
    if (blank.state === 'bad') out += '<span class="cb-ans">정답 ' + esc(blank.term) + '</span>';
    return out;
  }
  function clozeShown(blank) {
    if (!cloze || cloze.done) return false;
    if (blank.state === 'bad') return true;                 /* 틀린 자리는 정답을 붙여 두고 넘어간다 */
    return blank.state === 'todo' && blank.no === cloze.active;
  }
  function termIndexOf(pool, txt) {
    for (var p = 0; p < pool.length; p++) if (pool[p] && pool[p].t === txt) return p;
    return -1;
  }
  function termLinkHtml(pool, ti) {
    var t = pool[ti] || {};
    return '<span class="tw u" data-act="term" data-i="' + ti + '"' + (t.key ? '' : ' data-auto="1"') +
      ' role="button" tabindex="0">' + esc(t.t) + '</span>';
  }
  /* 지문 HTML — 개념어 링크 + 지금 뚫린 그 한 자리만 □ 네모칸 */
  function decorateConceptBody(html, pool, blanks) {
    var pieces = bodyPieces(html), out = '', used = {};
    for (var k = 0; k < pieces.length; k++) {
      var pc = pieces[k];
      if (pc.tag) { out += pc.tag; continue; }
      var text = pc.text || '';
      if (!text) continue;
      var hits = findTermHits(text, pool);
      var spot = {};
      (blanks || []).forEach(function (b) { if (b.piece === k) spot[b.s] = b; });
      var i = 0, plain = '';
      function flush() { if (plain) { out += esc(plain); plain = ''; } }
      while (i < text.length) {
        if (spot[i]) {
          var bl = spot[i];
          flush();
          if (clozeShown(bl)) out += clozeCellsHtml(bl);
          else {
            var ti = termIndexOf(pool, bl.term);
            if (ti >= 0 && !used[ti]) { used[ti] = 1; out += termLinkHtml(pool, ti); }
            else out += esc(bl.term);
          }
          i = bl.e;
          continue;
        }
        var hit = null;
        for (var h = 0; h < hits.length; h++) if (hits[h].s === i) { hit = hits[h]; break; }
        if (hit) {
          /* 2026-12-07 — 개념어 안에 빈칸이 있으면 통째로 링크하지 않고 한 글자씩 넘겨
             그 자리에서 □가 뚫리게 한다(굵은 말을 낱말로 쪼갠 뒤 링크가 앞지르던 문제) */
          var inside = false;
          for (var q = hit.s + 1; q < hit.e; q++) if (spot[q]) { inside = true; break; }
          if (inside) { plain += text.charAt(i); i += 1; continue; }
          flush();
          if (pc.b || !used[hit.ti]) { used[hit.ti] = 1; out += termLinkHtml(pool, hit.ti); }
          else out += esc(text.slice(hit.s, hit.e));
          i = hit.e;
          continue;
        }
        plain += text.charAt(i);
        i += 1;
      }
      flush();
    }
    return out;
  }
  function cellAt(gi) {
    if (!cloze) return null;
    for (var i = 0; i < cloze.blanks.length; i++) {
      var b = cloze.blanks[i];
      if (gi >= b.base && gi < b.base + b.letters.length) return { b: b, k: gi - b.base };
    }
    return null;
  }
  function checkActiveBlank() {
    var z = cloze;
    if (!z || z.done) return;
    var b = z.blanks[z.active];
    if (!b) return;
    if (b.chars.indexOf('') >= 0) return;
    b.attempts += 1; z.tries += 1;
    if (b.chars.join('') === b.letters) {
      b.state = 'ok';
      toast('맞았어요! 「' + b.term + '」', 'ok');
    } else {
      b.state = 'bad'; z.wrong += 1;
      toast('정답은 「' + b.term + '」 — 칸 옆에 보여 줬어요.', 'no');
    }
    /* 2026-12-11 원장님 지시 — "빈칸넣기 오답이 여러번이면 그때는 자동으로 본문 다시보기"
       → 오답이 3회 쌓이면(3·6·9…) 본문 전체를 페치고 구멍은 처음부터 다시 시작한다. */
    if (b.state === 'bad' && autoPeekAfterWrong()) return;
    advanceCloze();
  }
  function autoPeekAfterWrong() {
    var z = cloze;
    if (!z || z.done || !z.wrong || z.wrong % 3 !== 0) return false;
    var cur = engine && engine.current();
    if (!cur || cur.stage !== 'concept') return false;
    var key = cardKeyOf(cur);
    delete clozeSeen[key];
    if (!startCloze(cur)) return false;      /* 구멍이 처음(0번)부터 다시 시작된다 */
    clozePeekKey = key;
    last = null; lastAct = '';
    toast('틀린 횟수가 많아 본문을 다시 읽고 처음부터 시작해요!', 'no');
    render();
    return true;
  }
  function advanceCloze() {
    var z = cloze, i;
    if (!z) return;
    z.qi += 1;
    while (z.qi < z.queue.length) {
      var nb = z.blanks[z.queue[z.qi]];
      if (nb && nb.state === 'todo') { z.active = z.queue[z.qi]; cbScrollNext = true; return; }
      z.qi += 1;
    }
    var bad = 0;
    for (i = 0; i < z.blanks.length; i++) if (z.blanks[i].state === 'bad') bad += 1;
    if (!bad) {
      z.done = true; z.ok = true; z.phase = 'done';
      clozeSeen[z.key] = true;
      toast('정확해요! 지문의 구멍 ' + z.blanks.length + '개를 다 채웠어요. 이제 근거 문장을 찾아봐요.', 'ok');
      render();                 /* 같은 카드에 🎯 근거 문장 터치가 이어진다 */
      return;
    }
    z.phase = 'review'; z.active = -1; cbScrollNext = false;
    toast('구멍을 다 채웠어요 — 틀린 ' + bad + '개는 정답을 봤으니 다시 풀어 봐요.', 'no');
    render();
  }
  function startClozeRetry() {
    var z = cloze, i, n = 0;
    if (!z) return;
    if (clozeMic.rec || clozeMic.listening) clozeMicStop();
    z.phase = 'retry'; z.round += 1;
    for (i = 0; i < z.blanks.length; i++) {
      var b = z.blanks[i];
      if (b.state !== 'bad') continue;
      n += 1; b.state = 'todo';
      for (var k = 0; k < b.chars.length; k++) { b.chars[k] = ''; b.srcTile[k] = -1; }
      b.tiles = clozeTiles(b.letters, b.no);      /* 보기도 처음 그대로 */
      b.want = b.tiles.length;
      b.reserve = clozeReserve(b.letters, b.no);
    }
    var todo = [];
    for (i = 0; i < z.blanks.length; i++) if (z.blanks[i].state === 'todo') todo.push(z.blanks[i]);
    z.queue = clozeZigzag(todo); z.qi = 0;
    z.active = z.queue.length ? z.queue[0] : -1;
    cbScrollNext = true;
    toast('틀린 구멍 ' + n + '개만 □로 비웠어요 — 한 번 더 풀어 볼까요?', 'no');
  }
  /* 2026-12-11 — 보기 글자 하나를 쓰면 그 자리를 예비 글자로 갈아 끼워 보기 수를 유지한다 */
  function refillTile(b, slot) {
    var empty = false, i;
    for (i = 0; i < b.chars.length; i++) if (!b.chars[i]) { empty = true; break; }
    if (!empty) return false;                       /* 이 빈칸을 다 채웠으면 그대로 채점 */
    if (!b.reserve || !b.reserve.length) b.reserve = clozeReserve(b.letters, b.no);
    if (!b.reserve || !b.reserve.length) return false;
    b.tiles[slot] = b.reserve.shift();
    return true;
  }
  /* 채운 칸의 글자를 보기로 되돌린다 — 그 칸을 채울 때 썼던 보기 자리에 그대로 돌려놓고,
     그 자리에 있던 예비 글자는 다시 예비로 돌린다(보기 수는 그대로). */
  function returnTileLetter(b, k) {
    var ch = b.chars[k], slot = (b.srcTile && b.srcTile[k] >= 0) ? b.srcTile[k] : -1;
    b.chars[k] = '';
    if (b.srcTile) b.srcTile[k] = -1;
    if (!ch || slot < 0) return;
    if (!b.reserve) b.reserve = [];
    b.reserve.unshift(b.tiles[slot]);
    b.tiles[slot] = ch;
  }
  function placeClozeTile(tileIdx, cellIdx) {
    var z = cloze;
    if (!z || z.done) return;
    var b = z.blanks[z.active];
    if (!b) return;
    if (tileIdx < 0 || tileIdx >= b.tiles.length || !b.tiles[tileIdx]) return;
    var at = -1;
    if (cellIdx == null || cellIdx < 0) at = b.chars.indexOf('');
    else {
      var loc = cellAt(cellIdx);
      if (!loc || loc.b !== b) return;          /* 지금 빈칸의 칸에만 놓는다 */
      at = loc.k;
    }
    if (at < 0 || at >= b.chars.length) return;
    if (b.chars[at]) returnTileLetter(b, at);   /* 있던 글자는 타일로 돌아간다 */
    b.chars[at] = b.tiles[tileIdx];
    b.srcTile[at] = tileIdx;
    refillTile(b, tileIdx);                     /* 보기 수 유지 */
    if (b.chars.indexOf('') < 0) checkActiveBlank();
    render();
    if (cbScrollNext) { cbScrollNext = false; scrollActiveBlank(); }
  }
  function returnClozeCell(i) {
    var z = cloze;
    if (!z || z.done) return;
    var loc = cellAt(i);
    if (!loc) return;
    var b = loc.b, k = loc.k;
    if (b.state !== 'todo') return;
    if (!b.chars[k]) return;
    returnTileLetter(b, k);
    if (z.blanks[z.active] !== b) z.active = b.no;
    render();
  }
  /* 다음 구멍이 화면 밖으로 밀렸으면 가운데로 — 긴 줄글에서 손이 따라가게 */
  function scrollActiveBlank() {
    try {
      var body = $('lessonBody');
      if (!body || !body.querySelector) return;
      var g = body.querySelector('.cb-group.active');
      if (g && g.scrollIntoView) g.scrollIntoView({ block: 'center', behavior: 'smooth' });
    } catch (e) { }
  }
  var cbScrollNext = false;
  /* 2026-12-14 원장님 #74928 — "개념이 길 때는 개념에 넣을 단어 찾느라 올렸다 내렸다 하는데
     이것도 빈칸 바로 아래에 말풍선이 오면 안 되나?"
     → 보기 타일 상자를 화면 아래에 붙여 두지 않고, 지금 뚫린 빈칸(.cb-group.active) 바로 아래에
       뜨는 말풍선(#clozeBox.pop)으로 붙인다. 화면 밖으로 넘치면 위로 뒤집고 좌우는 안쪽으로 당긴다. */
  var clozePopRaf = 0;
  function activeClozeGroup() {
    var body = $('lessonBody');
    if (!body || !body.querySelector) return null;
    return body.querySelector('.cb-group.active');
  }
  function clearClozePop(box) {
    box.classList.remove('pop');
    box.style.width = ''; box.style.left = ''; box.style.top = '';
    box.removeAttribute('data-arrow');
  }
  function placeClozePop() {
    var box = $('clozeBox'), g = activeClozeGroup();
    if (!box || !box.className) return;
    if (!g) { clearClozePop(box); return; }
    var r = g.getBoundingClientRect ? g.getBoundingClientRect() : null;
    if (!r) return;
    var vw = window.innerWidth || 390, vh = window.innerHeight || 844, pad = 10;
    var w = Math.min(380, vw - pad * 2);
    var h = (box.offsetHeight || 150) + 12;
    /* ① 지문이 한 화면에 다 들어오는 카드 — 타일 상자는 카드 안 본문 '바로 아래' 제자리에 둔다.
       (가리지 않고, 빈칸과도 한눈에 이어진다. 카드가 짧으면 이게 곧 '빈칸 아래'다.) */
    var block = g.closest ? (g.closest('.concept-card .body') || g.closest('.concept-card')) : null;
    var br2 = block && block.getBoundingClientRect ? block.getBoundingClientRect() : null;
    if (br2 && br2.top < vh - pad && br2.bottom + 8 + h <= vh - pad) { clearClozePop(box); return; }
    /* ② 지문이 길어 본문이 화면을 넘어가면, 지금 뚫린 빈칸 바로 아래 말풍선으로 붙인다 */
    box.classList.add('pop');
    box.style.width = w + 'px';
    h = box.offsetHeight || 150;                 /* 말풍선 크기로 다시 잰다 */
    var left = r.left + (r.width || 0) / 2 - w / 2;
    if (left < pad) left = pad;
    if (left + w > vw - pad) left = vw - pad - w;
    var top = r.bottom + 8, arrow = 'up';
    if (top + h > vh - pad) { top = r.top - h - 8; arrow = 'down'; }        /* 아래가 모자라면 위로 */
    if (top < pad) { top = Math.max(pad, Math.min(vh - pad - h, r.bottom + 8)); arrow = top >= r.bottom ? 'up' : 'down'; }
    box.style.left = Math.round(left) + 'px';
    box.style.top = Math.round(top) + 'px';
    box.setAttribute('data-arrow', arrow);
    var ax = Math.round(Math.min(Math.max(18, r.left + (r.width || 0) / 2 - left), w - 18));
    box.style.setProperty('--pop-x', ax + 'px');
  }

  /* 스크롤·화면 크기가 바뀌어도 말풍선이 빈칸을 계속 따라간다 */
  function followClozePop() {
    var box = $('clozeBox');
    if (!box || !box.className || box.className.indexOf('pop') < 0) return;
    if (clozePopRaf) return;
    if (!window.requestAnimationFrame) { placeClozePop(); return; }
    clozePopRaf = window.requestAnimationFrame(function () { clozePopRaf = 0; placeClozePop(); });
  }
  document.addEventListener('scroll', followClozePop, true);
  window.addEventListener('resize', followClozePop);
  function clozeAreaHtml() {
    var z = cloze;
    if (!z || z.done) return '';
    var total = z.blanks.length, okN = 0, badN = 0, badList = [];
    for (var i = 0; i < total; i++) {
      if (z.blanks[i].state === 'ok') okN += 1;
      else if (z.blanks[i].state === 'bad') { badN += 1; badList.push(z.blanks[i].term); }
    }
    if (z.phase === 'review') {
      return '<div class="cb-wrap review" id="clozeBox">' +
        '<div class="cb-hint">🎯 구멍 ' + total + '개 중 ' + okN + '개를 맞혔어요' +
        '<span class="cb-sub">틀린 칸: ' + esc(badList.join(' · ')) + '</span></div></div>';
    }
    var b = z.blanks[z.active];
    if (!b) return '';
    var head, todoN = 0, doneN = 0;
    for (i = 0; i < total; i++) {
      if (z.blanks[i].state === 'todo') todoN += 1;
      else doneN += 1;
    }
    if (z.phase === 'retry') {
      head = '🔁 틀린 칸만 다시 — ' + todoN + '개 남았어요';
    } else {
      head = '📖 구멍 ' + Math.min(doneN + 1, total) + ' / ' + total +
        (badN ? ' · 틀린 칸 ' + badN + '개' : '');
    }
    var tiles = b.tiles.map(function (ch, i) {
      return '<button type="button" class="cb-tile" data-act="cb-tile" data-i="' + i + '"' +
        ' aria-label="' + esc(ch) + '글자">' + esc(ch) + '</button>';
    }).join('');
    var full = b.chars.indexOf('') < 0;         /* 다 찼는데 아직 채점 전 — 🎤 말로 채운 경우 [확인]을 눌러 제출한다 */
    return '<div class="cb-wrap' + (z.phase === 'retry' ? ' retry' : '') + '" id="clozeBox">' +
      '<div class="cb-hint">' + esc(head) + '</div>' +
      '<div class="cb-tiles">' + tiles + '</div>' +
      clozeMicRowHtml(full) +
      '<div class="cb-peekrow"><button class="cb-peek" type="button" data-act="cloze-peek">👀 본문 보기</button></div></div>';
  }

  /* =====================================================================
     🎤 2026-12-26 — 1차 개념카드 지그재그 구멍(cloze) 말로 채우기
     · 🎤 마이크 모드 ON 일 때 보기 말풍선 안에 [🎤 말로 채우기] 배지 1개.
     · 말한 낱말은 KoMicFuzzy.match 로 닮은 소리만 보정(뙤어→되어)하고 개념 오답은 그대로 둔다.
       정답이 숫자·숫자+단위면 수사(십구→19개)도 숫자로 바꾼다.
     · 채운 글자는 보기 타일을 누른 것과 똑같이 차례로 놓지만 **바로 채점하지 않는다** —
       칸을 눌러 고치거나 [확인]을 눌러야 채점된다(자동 제출 금지 · 힌트·정답 미리 보기 금지).
     ===================================================================== */
  var clozeMic = { rec: null, listening: false, key: '', done: false };
  function clozeMicOn() { return !!(window.MicMode && window.MicMode.isOn && window.MicMode.isOn()); }
  function clozeMicStop() {
    var r = clozeMic.rec; clozeMic.rec = null; clozeMic.listening = false;
    if (r) {
      try { r.onresult = null; r.onerror = null; r.onend = null; r.onstart = null; } catch (e) { }
      try { if (r.abort) r.abort(); else if (r.stop) r.stop(); } catch (e) { }
    }
  }
  function clozeMicBadgeHtml() {
    if (!clozeMicOn()) return '';
    var z = cloze;
    if (!z || z.done || z.phase === 'review') return '';
    var b = z.blanks[z.active];
    if (!b || b.state !== 'todo') return '';
    var on = !!clozeMic.listening;
    return '<button type="button" class="cb-mic' + (on ? ' on' : '') + '" data-act="cloze-mic" aria-pressed="' +
      (on ? 'true' : 'false') + '">' + (on ? '🎤 듣는 중…' : '🎤 말로 채우기') + '</button>';
  }
  /* 말풍선 안 한 줄 — [🎤 말로 채우기](마이크 모드 ON) 와 [확인](다 채웠는데 채점 전일 때) */
  function clozeMicRowHtml(full) {
    var mic = clozeMicBadgeHtml();
    if (!mic && !full) return '';
    return '<div class="cb-mic-row">' + mic +
      (full ? '<button type="button" class="cb-check" data-act="cloze-check">확인</button>' : '') + '</div>';
  }
  function fillClozeByVoice(voice) {
    var z = cloze;
    if (!z || z.done) return false;
    var b = z.blanks[z.active];
    if (!b || b.state !== 'todo') return false;
    var spoken = String(voice == null ? '' : voice).trim();
    if (!spoken) return false;
    /* 🎤 닮은 소리 보정 — '뙤어'라고 들려도 정답 '되어'가 있으면 그 글자로 (개념 오답은 그대로 · 수사→숫자 유지) */
    if (window.KoMicFuzzy && window.KoMicFuzzy.match) {
      var mv = window.KoMicFuzzy.match(spoken, [b.term]);
      if (mv && mv.changed && mv.text) {
        toast('🎤 소리를 보정했어요: “' + spoken + '” → “' + mv.text + '” · 칸을 눌러 고친 뒤 [확인]을 눌러요', 'ok');
        spoken = mv.text;
      }
    }
    var said = spoken.replace(/[\s\u00a0]+/g, '');
    if (!said) return false;
    /* 쓰던 글자가 있으면 보기 타일로 돌려놓고 처음부터 다시 놓는다 */
    for (var q = 0; q < b.chars.length; q++) if (b.chars[q]) returnTileLetter(b, q);
    var chars = said.split('');
    var n = Math.min(chars.length, b.letters.length);
    for (var i = 0; i < n; i++) {
      var ch = chars[i], at = -1;
      for (var j = 0; j < b.tiles.length; j++) if (b.tiles[j] === ch) { at = j; break; }
      b.chars[i] = ch; b.srcTile[i] = at;
      if (at >= 0) {
        refillTile(b, at);
        if (b.tiles[at] === ch) {         /* 마지막 칸을 채우면 refillTile 이 멈춘다 — 예비 글자로 갈아 끼워 수정이 어긋나지 않게 */
          if (!b.reserve || !b.reserve.length) b.reserve = clozeReserve(b.letters, b.no);
          if (b.reserve && b.reserve.length) b.tiles[at] = b.reserve.shift();
        }
      }
    }
    /* 바로 채점하지 않는다 — 다 차면 [확인]이 뜨고, 학생이 칸을 고친 뒤 확인을 누른다 */
    render();
    return true;
  }
  function startClozeMic() {
    if (!clozeMicOn()) { toast('🎤 마이크 모드를 먼저 켜 주세요.', 'no'); return; }
    var z = cloze;
    if (!z || z.done) return;
    var b = z.blanks[z.active];
    if (!b || b.state !== 'todo') return;
    if (clozeMic.listening) { clozeMicStop(); render(); return; }   /* 듣는 중에 다시 누르면 멈춘다 */
    var Rec = window.SpeechRecognition || window.webkitSpeechRecognition || null;
    if (!Rec) { toast('이 브라우저는 음성 인식을 지원하지 않아요. 보기를 눌러 주세요.', 'no'); return; }
    clozeMicStop();
    var rec;
    try { rec = new Rec(); } catch (e) { return; }
    rec.lang = 'ko-KR'; rec.interimResults = true; rec.continuous = false; rec.maxAlternatives = 1;
    clozeMic.rec = rec; clozeMic.key = z.key + '|' + b.no + '|' + b.chars.join(''); clozeMic.done = false;
    rec.onstart = function () {
      if (clozeMic.rec !== rec) return;
      clozeMic.listening = true;
      render();
    };
    rec.onresult = function (ev) {
      if (clozeMic.rec !== rec || clozeMic.done) return;
      var fin = [], inter = [], anyFinal = false;
      try {
        for (var i = 0; i < ev.results.length; i++) {
          var r = ev.results[i], t = (r && r[0] && r[0].transcript) || '';
          if (r && r.isFinal) { anyFinal = true; fin.push(t); } else inter.push(t);
        }
      } catch (e) { }
      if (!anyFinal) return;                       /* 듣는 중인 말은 마지막 결과가 확정되면 한 번에 채운다 */
      clozeMic.done = true;
      var raw = fin.concat(inter).join(' ');
      var voice = (window.MicMode && window.MicMode.cleanVoice) ? window.MicMode.cleanVoice(raw) : raw;
      clozeMic.listening = false; clozeMic.rec = null;
      try { rec.onresult = null; rec.onerror = null; rec.onend = null; rec.onstart = null; } catch (e2) { }
      try { if (rec.abort) rec.abort(); else if (rec.stop) rec.stop(); } catch (e3) { }
      if (cloze === z && !z.done && z.blanks[z.active] === b) fillClozeByVoice(voice);
      else render();
    };
    rec.onerror = function (ev) {
      if (clozeMic.rec !== rec) return;
      var er = ev && ev.error;
      clozeMic.listening = false;
      if (er === 'not-allowed' || er === 'service-not-allowed' || er === 'audio-capture') toast('마이크 권한을 허용해 주세요. (주소창의 마이크 설정)');
      else if (er === 'language-not-supported') toast('이 브라우저에서는 한국어 음성 인식을 쓸 수 없어요.');
      clozeMicStop();
      render();
    };
    rec.onend = function () {
      if (clozeMic.rec !== rec) return;
      clozeMic.listening = false; clozeMic.rec = null;
      render();
    };
    clozeMic.listening = true;
    try { rec.start(); } catch (e) {
      clozeMic.rec = null; clozeMic.listening = false;
      toast('마이크를 시작하지 못했어요. [🎤 말로 채우기]를 다시 눌러 주세요.', 'no');
      return;
    }
    render();
  }
  /* [확인] — 말로 채운 칸을 학생이 고친 뒤 제출한다(다 찼을 때만 채점) */
  function submitClozeVoice() {
    var z = cloze;
    if (!z || z.done) return;
    var b = z.blanks[z.active];
    if (!b || b.state !== 'todo' || b.chars.indexOf('') >= 0) return;
    if (clozeMic.rec || clozeMic.listening) clozeMicStop();
    checkActiveBlank();
    render();
    if (cbScrollNext) { cbScrollNext = false; scrollActiveBlank(); }
  }
  /* 2026-12-11 원장님 지시 — "국과사도 그렇게 가도 되겠네 단 단원이 너무 짧으면 안됨".
     구멍을 채우다 모르면 [본문 보기]로 지문을 통째로 다시 보고, 그 대신 구멍은 0번부터 다시 시작한다. */
  function clozePeekHtml() {
    return '<div class="cb-wrap peek" id="clozeBox">' +
      '<div class="cb-hint">👀 본문 전체 — 구멍은 처음부터 다시 시작해요</div>' +
      '<div class="cb-peekrow"><button class="cb-peek on" type="button" data-act="cloze-back">구멍 다시 풀기</button></div></div>';
  }
  function openClozePeek() {
    var cur = engine && engine.current();
    if (!cur || cur.stage !== 'concept') return;
    var key = cardKeyOf(cur);
    delete clozeSeen[key];
    if (clozeMic.rec || clozeMic.listening) clozeMicStop();
    if (!startCloze(cur)) { toast('이 카드에는 구멍이 없어요.', 'no'); return; }
    clozePeekKey = key;
    last = null; lastAct = '';
    toast('지문 전체를 보여 줄게요. 본문을 보면 구멍은 처음부터 다시 시작해요.', 'ok');
    render();
  }
  function closeClozePeek() {
    clozePeekKey = '';
    render();
    scrollActiveBlank();
  }
  /* 검사·화면 확인용 — 지금 빈칸부터 차례로 바른 글자를 넣어 끝까지 통과시킨다 */
  function clozeSolve() {
    var guard = 0;
    while (cloze && !cloze.done && guard++ < 600) {
      if (cloze.phase === 'review') { startClozeRetry(); continue; }
      var b = cloze.blanks[cloze.active];
      if (!b) return false;
      for (var i = 0; i < b.letters.length; i++) {
        if (b.chars[i]) continue;
        var want = b.letters.charAt(i), pick = -1;
        for (var k = 0; k < b.tiles.length; k++) {
          if (b.tiles[k] === want) { pick = k; break; }
        }
        if (pick < 0) return false;
        b.chars[i] = want; b.srcTile[i] = pick;
        if (!refillTile(b, pick)) b.tiles[pick] = want;   /* 예비가 없으면 그대로 */
      }
      checkActiveBlank();
    }
    render();
    return !!(cloze && cloze.done);
  }

  /* ---------------- 본문 개념어 클릭 → 한자 뜻·풀이 (2026-12-06) ----------------
     본문 글자 속에서 이 카드의 개념어를 찾아 점선 밑줄로 만든다. 누르면 말풍선 하나가 뜨고,
     다른 단어를 누르면 이전 말풍선은 닫힌다(한 번에 1개). */
  var termPool = [];
  /* 2026-12-06 사용자 지시 — "그럼 더 많은 단어 뜻 설명할수 있겠네 몇배로 / 최대한 많이"
     카드의 개념어 3~5개만 링크하던 것을 ① 같은 단원 다른 카드의 개념어 ② 같은 단원 빈칸의 정답·풀이
     ③ 전 단원 개념어 사전 ④ 공통 한자어 사전(data/glossary.js)까지 끌어와 본문에서 최대한 많이 링크한다.
     앞쪽 core(카드 개념어)는 그대로 두어 팝업 인덱스가 어긋나지 않게 한다. */
  var ALL_TERMS = null;
  function allUnitTerms() {
    if (ALL_TERMS) return ALL_TERMS;
    var seen = {}, out = [];
    function add(t) {
      if (!t || !t.t || seen[t.t]) return;
      seen[t.t] = 1;
      out.push({ t: t.t, hanja: t.hanja || '', mean: t.mean || '' });
    }
    ((window.KOR_GLOSSARY) || []).forEach(add);
    for (var uid in UNITS) {
      (((UNITS[uid] || {}).concepts) || []).forEach(function (c) { (c.terms || []).forEach(add); });
    }
    out.sort(function (a, b) { return String(b.t).length - String(a.t).length; });
    ALL_TERMS = out;
    return out;
  }
  function termPoolOf(c) {
    var core = [], extra = [], seen = {};
    ((c && c.terms) || []).forEach(function (t) {
      if (!t || !t.t || seen[t.t]) return;
      if (!/[가-힣A-Za-z]/.test(String(t.t))) return;   /* 숫자만인 개념어는 링크하지 않는다 */
      seen[t.t] = 1;
      core.push({ t: t.t, hanja: t.hanja || '', mean: t.mean || '', key: 1 });
    });
    core.sort(function (a, b) { return String(b.t).length - String(a.t).length; });
    function addX(t) {
      if (!t || !t.t || seen[t.t]) return;
      if (String(t.t).length < 2) return;          /* 한 글자는 오탐이 많아 core만 */
      if (!/[가-힣A-Za-z]/.test(String(t.t))) return;   /* 숫자·기호만은 낱말이 아니다 */
      seen[t.t] = 1;
      extra.push({ t: t.t, hanja: t.hanja || '', mean: t.mean || '', key: 0 });
    }
    ((unit && unit.concepts) || []).forEach(function (x) { if (x !== c) (x.terms || []).forEach(addX); });
    allUnitTerms().forEach(addX);
    extra.sort(function (a, b) { return String(b.t).length - String(a.t).length; });
    return core.concat(extra);
  }
  function bodyPieces(html) {
    var src = String(html == null ? '' : html), out = [], i = 0, m, bDepth = 0, para = 0;
    var tagRe = /<[^>]*>/g;
    while (i < src.length) {
      tagRe.lastIndex = i;
      m = tagRe.exec(src);
      if (!m) { out.push({ text: src.slice(i), tag: '', b: bDepth > 0, para: para }); break; }
      if (m.index > i) out.push({ text: src.slice(i, m.index), tag: '', b: bDepth > 0, para: para });
      var tg = m[0];
      if (/^<\/\s*b\s*>/i.test(tg)) bDepth = Math.max(0, bDepth - 1);
      else if (/^<\s*b(\s[^>]*)?>$/i.test(tg)) bDepth += 1;
      /* 문단 경계 — 줄글 빈칸의 지그재그가 '한 문단 안에서' 돌도록 묶는 단위 (2026-12-07) */
      if (/^<\s*(p|div|li|br|h[1-6]|tr)\b/i.test(tg) || /^<\/\s*(p|div|li|h[1-6]|tr)\s*>/i.test(tg)) para += 1;
      out.push({ text: '', tag: tg, b: bDepth > 0, para: para });
      i = tagRe.lastIndex;
    }
    return out;
  }
  function isWordChar(ch) { return /[가-힣A-Za-z0-9]/.test(ch || ''); }
  function termFits(text, i, len) {
    if (i > 0 && isWordChar(text.charAt(i - 1))) return false;
    if (i + len >= text.length) return true;
    if (len >= 2) return true;
    return !isWordChar(text.charAt(i + len));
  }
  function termBuckets(pool) {
    var b = pool.__buckets;
    if (b) return b;
    b = {};
    for (var p = 0; p < pool.length; p++) {
      var k = String(pool[p] && pool[p].t || '').charAt(0);
      if (!k) continue;
      (b[k] || (b[k] = [])).push(p);
    }
    try { Object.defineProperty(pool, '__buckets', { value: b, enumerable: false }); } catch (e) { }
    return b;
  }
  function findTermHits(text, pool) {
    var hits = [], i = 0, bk = termBuckets(pool);
    while (i < text.length) {
      var hit = null, cand = bk[text.charAt(i)];
      if (cand) {
        for (var c = 0; c < cand.length; c++) {
          var p = cand[c], t = pool[p].t;
          if (!t || text.substr(i, t.length) !== t) continue;
          if (!termFits(text, i, t.length)) continue;
          hit = { s: i, e: i + t.length, ti: p };
          break;
        }
      }
      if (hit) { hits.push(hit); i = hit.e; } else i += 1;
    }
    return hits;
  }
  function decorateTerms(html, pool) {
    if (!pool || !pool.length) return html;
    var pieces = bodyPieces(html), out = '', used = {};
    for (var k = 0; k < pieces.length; k++) {
      var pc = pieces[k];
      if (pc.tag) { out += pc.tag; continue; }
      var hits = findTermHits(pc.text, pool), last = 0;
      for (var h = 0; h < hits.length; h++) {
        var it = hits[h];
        if (used[it.ti]) continue;                     /* 같은 개념어는 첫 자리만 */
        used[it.ti] = 1;
        out += esc(pc.text.slice(last, it.s));
        var tE = pool[it.ti] || {};
        out += '<span class="tw" data-act="term" data-i="' + it.ti + '"' + (tE.key ? '' : ' data-auto="1"') +
          ' role="button" tabindex="0">' + esc(pc.text.slice(it.s, it.e)) + '</span>';
        last = it.e;
      }
      out += esc(pc.text.slice(last));
    }
    return out;
  }
  /* 2026-12-06 사용자 지시 — "국어도 단어가 하나씩 나오게" (과사역과 같은 방식)
     개념 카드를 처음 열면 본문 낱말이 하나씩 나타난다. 한 번 본 카드는 바로 다 보인다. */
  var revealDone = {}, revealStarted = {}, revealUnderDone = {}, revealTimer = 0, revealUnderTimer = 0;
  function cardKeyOf(cur) { return (unit ? unit.id : '') + '#' + (cur ? cur.idx : 0); }
  function conceptBodyEl() {
    return $('lessonBody') && $('lessonBody').querySelector ? $('lessonBody').querySelector('.concept-card .body') : null;
  }
  function wordWrapHtml(html) {
    var pieces = bodyPieces(html), out = '', tw = 0;
    for (var i = 0; i < pieces.length; i++) {
      var pc = pieces[i];
      if (pc.tag) {
        var tg = String(pc.tag);
        if (/^<span\b[^>]*class="tw"/.test(tg)) {           /* 개념어 링크는 자기 자신이 rv — 밑줄이 먼저 보이지 않게 */
          tw += 1;
          out += tg.replace(/class="tw"/, 'class="tw rv"');
          continue;
        }
        if (tw > 0 && /^<\/span>/.test(tg)) tw -= 1;
        out += tg; continue;
      }
      if (tw > 0) { out += pc.text; continue; }
      out += String(pc.text).replace(/[^\s]+/g, function (w) { return '<span class="rv">' + w + '</span>'; });
    }
    return out;
  }
  /* 2026-12-06 사용자 지시 — "지문이 너무 빨리 지나가네 글 읽는 속도를 맞춰야지"
     50낱말 3.5초(낱말당 70ms)는 눈으로 따라갈 수 없어, 낱말 길이(글자 수)에 비례해
     낱말당 170~470ms(2글자 약 240ms · 3글자 약 310ms)로 늦춘다 — 초당 3~4글자 수준. */
  function wordMs(w) {
    var n = (String(w == null ? '' : w).match(/[가-힣A-Za-z0-9]/g) || []).length;
    if (!n) n = 1;
    var ms = 95 + 72 * n;
    if (ms < 170) ms = 170;
    if (ms > 470) ms = 470;
    return ms;
  }
  function clearRevealTimers() {
    if (revealTimer) { try { window.clearTimeout(revealTimer); } catch (e) {} revealTimer = 0; }
    if (revealUnderTimer) { try { window.clearTimeout(revealUnderTimer); } catch (e) {} revealUnderTimer = 0; }
  }
  function allOf(el, sel) {
    return (el && el.querySelectorAll) ? el.querySelectorAll(sel) : [];
  }
  /* 2026-12-06 사용자 지시 — "글자도 없는데 밑줄이 나와 글이 다 작성되면 하나씩 차례로 밑줄"
     본문 글자가 전부 나타난 뒤에야 개념어 밑줄이 위에서 아래로(읽는 순서대로) 하나씩 그어진다.
     낱말을 한 번에 다 보여 줄 때(instant)는 밑줄도 한꺼번에 긋는다. */
  function drawUnderlines(bodyEl, key, instant) {
    if (!bodyEl || !bodyEl.querySelectorAll) return 0;
    var terms = bodyEl.querySelectorAll('.tw'), i = 0;
    revealUnderDone[key] = 1;
    if (revealUnderTimer) { try { window.clearTimeout(revealUnderTimer); } catch (e) {} revealUnderTimer = 0; }
    if (instant) {
      for (; i < terms.length; i++) if (terms[i] && terms[i].classList) terms[i].classList.add('u');
      return 0;
    }
    function tick() {
      revealUnderTimer = 0;
      if (conceptBodyEl() !== bodyEl) return;        /* 다른 카드로 넘어갔으면 멈춘다 */
      if (i >= terms.length) return;
      var t = terms[i++];
      if (t && t.classList) t.classList.add('u');
      revealUnderTimer = window.setTimeout(tick, 150);
    }
    revealUnderTimer = window.setTimeout(tick, 340);   /* 글자가 다 나온 뒤 숨 고르고 첫 밑줄 */
    return 340 + terms.length * 150;
  }
  function finishReveal(key, spans, bodyEl, instant) {
    clearRevealTimers();
    /* 글자가 다 나왔으니 형광 강조(굵은 글씨 배경)를 다시 켠다 — 애니메이션 중에는 밑줄·형광이 먼저 보이지 않게 꺼 둔다 */
    try { var card = bodyEl && bodyEl.parentNode; if (card && card.classList) card.classList.remove('rv-run'); } catch (e) {}
    for (var i = 0; i < spans.length; i++) if (spans[i] && spans[i].classList) spans[i].classList.add('on');
    revealDone[key] = 1;
    drawUnderlines(bodyEl, key, instant);
    armClozeStart(key);            /* 2026-12-06 — 지문을 다 읽었으니 잠깐 뒤 지그재그 구멍이 뚫린다 */
  }
  /* 밑줄까지 다 그어진 카드를 다시 열면 그 상태 그대로 */
  function markUnderlined(bodyEl) {
    var terms = allOf(bodyEl, '.tw');
    for (var i = 0; i < terms.length; i++) if (terms[i] && terms[i].classList) terms[i].classList.add('u');
  }
  function startReveal(cur) {
    if (!cur || cur.stage !== 'concept') return;
    var key = cardKeyOf(cur);
    var bodyEl = conceptBodyEl();
    if (!bodyEl || !bodyEl.querySelectorAll) return;
    if (revealDone[key] || revealStarted[key]) {
      /* 이미 다 나온 카드(또는 애니메이션 도중 다시 그린 카드) — 글자·밑줄을 바로 완성 */
      revealDone[key] = 1;
      markUnderlined(bodyEl);
      var rs = allOf(bodyEl, '.rv');
      for (var r = 0; r < rs.length; r++) if (rs[r] && rs[r].classList) rs[r].classList.add('on');
      if (!cloze && !clozeSeen[key]) armClozeStart(key);   /* 구멍이 아직이면 이어서 */
      return;
    }
    var spans = bodyEl.querySelectorAll('.rv');
    if (!spans.length) { revealDone[key] = 1; return; }
    revealStarted[key] = 1;
    clearRevealTimers();
    var i = 0;
    (function tick() {
      if (i >= spans.length) { finishReveal(key, spans, bodyEl, false); return; }
      var sp = spans[i++];
      if (sp && sp.classList) sp.classList.add('on');
      if (i >= spans.length) {
        revealTimer = window.setTimeout(function () { finishReveal(key, spans, bodyEl, false); }, 240);
        return;
      }
      revealTimer = window.setTimeout(tick, wordMs(sp ? sp.textContent : ''));
    })();
  }
  /* 카드를 한 번 탭하면 글자·밑줄 모두 즉시 완료(2026-12-06 사용자 지시 유지) */
  function skipReveal() {
    var cur = engine && engine.current();
    if (!cur || cur.stage !== 'concept') return false;
    var key = cardKeyOf(cur);
    if (revealDone[key]) return false;
    var bodyEl = conceptBodyEl();
    if (!bodyEl) return false;
    finishReveal(key, allOf(bodyEl, '.rv'), bodyEl, true);
    return true;
  }
  /* 말풍선 — 한 번에 하나만. 카드 빈 곳/같은 단어를 다시 누르면 닫힌다. */
  var termPopAt = '';
  function closeTermPop() {
    var p = $('termPop'), b = $('termBack');
    if (p) p.hidden = true;
    if (b) b.hidden = true;
    termPopAt = '';
    var body = $('lessonBody');
    if (body && body.querySelectorAll) {
      var on = body.querySelectorAll('.tw.on');
      for (var i = 0; i < on.length; i++) on[i].classList.remove('on');
    }
  }
  function placeTermPop(n) {
    var p = $('termPop');
    if (!p) return;
    var r = null;
    try { r = n.getBoundingClientRect ? n.getBoundingClientRect() : null; } catch (e) { r = null; }
    if (!r) r = { left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0 };
    var vw = window.innerWidth || 390, vh = window.innerHeight || 844, pad = 12;
    var w = Math.min(320, vw - pad * 2);
    p.style.width = w + 'px';
    p.style.left = '0px'; p.style.top = '0px';
    var ph = p.offsetHeight || 110;
    var left = (r.left + (r.width || 0) / 2) - w / 2;
    if (left < pad) left = pad;
    if (left + w > vw - pad) left = vw - pad - w;
    var MIN_TOP = 56;                        /* 상단 헤더(42px)·진행선 아래로 — 헤더를 가리지 않게 */
    var top = r.top - ph - 10, below = false;
    if (top < MIN_TOP) { top = r.bottom + 10; below = true; }
    if (top + ph > vh - pad) { top = Math.max(MIN_TOP, vh - pad - ph); below = top >= r.bottom; }
    p.style.left = Math.round(left) + 'px';
    p.style.top = Math.round(top) + 'px';
    p.setAttribute('data-arrow', below ? 'up' : 'down');
    p.setAttribute('data-mode', 'one');
  }
  function openTermPop(n, ti) {
    var t = termPool[ti];
    if (!t || !t.t) return;
    var p = $('termPop');
    if (!p) { toast(t.t + ' — ' + (t.hanja ? t.hanja + ' · ' : '') + (t.mean || ''), 'ok'); return; }
    var key = String(t.t) + '#' + ti;
    if (termPopAt === key && !p.hidden) { closeTermPop(); return; }   /* 같은 단어 다시 누르면 닫힘 */
    closeTermPop();                                                   /* 다른 단어 → 이전 말풍선 닫기 */
    termPopAt = key;
    if (n && n.classList) n.classList.add('on');
    var te = $('termT'), he = $('termH'), me = $('termM'), le = $('termList');
    if (te) te.textContent = t.t;
    if (he) he.textContent = t.hanja || '';
    if (me) me.textContent = t.mean || '';
    if (le) { le.innerHTML = ''; le.hidden = true; }
    p.hidden = false;
    var bk = $('termBack'); if (bk) bk.hidden = false;
    placeTermPop(n);
  }
  /* 漢 버튼 — 카드의 개념어 전체를 한 번에(칩 줄을 지운 자리를 대신한다) */
  function openTermList() {
    var p = $('termPop');
    if (!p) return;
    if (!termPool.length) return;
    var key = 'list';
    if (termPopAt === key && !p.hidden) { closeTermPop(); return; }
    closeTermPop();
    termPopAt = key;
    var te = $('termT'), he = $('termH'), me = $('termM'), le = $('termList');
    if (te) te.textContent = '이 카드의 단어';
    if (he) he.textContent = '';
    if (me) me.textContent = '';
    if (le) {
      le.hidden = false;
      var coreOnly = termPool.filter(function (t) { return t.key !== 0; });
      le.innerHTML = (coreOnly.length ? coreOnly : termPool).map(function (t) {
        return '<div class="tl-row"><b>' + esc(t.t) + '</b>' +
          (t.hanja ? '<span class="tl-h">' + esc(t.hanja) + '</span>' : '') +
          '<div class="tl-m">' + esc(t.mean || '') + '</div></div>';
      }).join('');
    }
    p.setAttribute('data-mode', 'list');
    p.style.width = '';
    p.style.left = ''; p.style.right = ''; p.style.top = ''; p.style.bottom = '';
    p.hidden = false;
    var bk = $('termBack'); if (bk) bk.hidden = false;
  }

  function renderConcept(cur) {
    var c = cur.item;
    if (!c) return '';
    var s = subjectOf(unit.subject);
    var isLast = (cur.idx + 1) >= cur.count;
    var ck = cardKeyOf(cur);
    if (cloze && cloze.key !== ck) cloze = null;
    if (clozePeekKey && clozePeekKey !== ck) clozePeekKey = '';
    var cactive = (cloze && cloze.key === ck && !cloze.done) ? cloze : null;
    /* 2026-12-11 — [본문 보기]를 눌러 지문을 페쳐 둔 카드면, 구멍 없이 지문을 그대로 보여 준다 */
    var peekOn = !!(cactive && clozePeekKey === ck);
    var html = '';   /* 2026-12-06 꽉 찬 화면 — 단계 배지는 진행선과 겹쳐 지운다 */
    /* 2026-12-06 사용자 지시 — "본문에 단어 클릭하면 뜻이 나오게 하면 더좋고 그럼 두줄 확보"
       단어 칩 줄(독서 상황 | 독서 수준 | 난이도)과 '단어를 누르면…' 안내 줄을 지우고,
       본문 속 개념어를 직접 눌러 뜻을 본다. 칩 줄이 없던 정보는 제목 옆 [漢] 버튼으로 모은다. */
    termPool = termPoolOf(c);
    html += '<div class="concept-card' + (revealDone[cardKeyOf(cur)] ? '' : ' rv-run') + '" style="border-top:4px solid ' + s.color + '">' +
      '<div class="row" style="justify-content:space-between;gap:8px"><h3>' + esc(c.h) + '</h3>' +
      '<span class="row" style="gap:6px;flex:0 0 auto;align-items:center">' +
      (termPool.length ? '<button class="term-btn" type="button" data-act="term-list" title="이 카드의 단어 · 한자 풀이" aria-label="단어 뜻 보기">漢</button>' : '') +
      '<span class="qno">' + (cur.idx + 1) + ' / ' + cur.count + '</span></span></div>' +
      '<div class="body">' + (cactive ? decorateConceptBody(c.b, termPool, peekOn ? null : cactive.targets)
        : (revealDone[ck] ? decorateTerms(c.b, termPool) : wordWrapHtml(decorateTerms(c.b, termPool)))) + '</div>';
    /* 📖 지그재그 구멍 — 지문은 그대로 두고 지금 한 자리만 □ */
    if (cactive) html += peekOn ? clozePeekHtml() : clozeAreaHtml();
    if (c.tip) html += '<div class="tipcard">💡 1초 암기 팁 · ' + esc(c.tip) + '</div>';
    /* 🎯 근거 문장 터치 — 지문 속 정답 근거 문장을 손가락으로 직접 고른다.
       틀리면 고른 문장과 근거 문장을 1:1로 나란히 놓고 달라진 말만 빨갛게 보여 준다.
       2026-12-06 — 지그재그 구멍을 다 채운(또는 건너뛰기로 끝낸) 뒤에야 근거 문장으로 이어진다. */
    if (c.evidence && c.evidence.passage && c.evidence.passage.length && clozeSeen[ck]) html += renderEvidence(c, cur);
    if (isLast && unit.compare) {
      html += '<div class="compare"><div class="col"><h4>' + esc(unit.compare.a.name) + '</h4><ul>' +
        unit.compare.a.points.map(function (p) { return '<li>' + esc(p) + '</li>'; }).join('') + '</ul></div>' +
        '<div class="col"><h4>' + esc(unit.compare.b.name) + '</h4><ul>' +
        unit.compare.b.points.map(function (p) { return '<li>' + esc(p) + '</li>'; }).join('') + '</ul></div></div>' +
        '<div class="diff">' + esc(unit.compare.diff) + '</div>';
    }
    html += '<div class="dualview">' +
      '<button class="btn sm' + (penMode ? ' primary' : ' soft') + '" data-act="pen">🖍️ 형광펜 ' + (penMode ? '켜짐' : '켜기') + '</button>' +
      '<button class="btn sm soft" data-act="speak">🎙️ 자체 음성 + 전자펜 판서</button>' +
      '<button class="btn sm" data-act="video">▶️ 추천 유튜브 강의</button>' +
      '<button class="btn sm" data-act="memo">💡 암기법 보기</button></div>';
    html += '<div class="dualmain" id="dualmain" hidden><div class="line" id="dualline">' +
      esc(c.h) + ' — ' + esc(String(c.b).replace(/<[^>]+>/g, '').slice(0, 120)) + '</div>' +
      '<svg class="pen" viewBox="0 0 300 100" preserveAspectRatio="none" id="penSvg"></svg></div>';
    html += '<div class="concept-nav"><span class="dot-nav">' +
      (function () { var out = ''; for (var i = 0; i < cur.count; i++) out += '<i class="' + (i <= cur.idx ? 'on' : '') + '"></i>'; return out; })() +
      '</span></div>';
    html += '</div>';
    if (penMode) html += '';
    if (highlights.length) {
      html += '<div class="card pad" style="margin-top:10px"><b>🖍️ 내 형광펜 노트</b>' +
        highlights.map(function (h) { return '<div class="hl-item">' + esc(h) + '</div>'; }).join('') + '</div>';
    }
    if (last) html += fbHtml(last.feedback);
    return html;
  }

  /* 2차 빈칸·3차 X 바른 답 — 번호 없는 개념어 단어 상자(최대 10개) */
  function wordBankHtml(it, act, answerOverride, disabled) {
    var bank = U.wordBank(unit, it, answerOverride);
    if (!bank.length) return '';
    return '<div class="wordbank-wrap' + (disabled ? ' lock' : '') + '">' +
      '<div class="wordbank">' + bank.map(function (c) {
        return '<button class="wb-chip" data-act="' + act + '" data-v="' + esc(c) + '"' + (disabled ? ' disabled' : '') + '>' + esc(c) + '</button>';
      }).join('') + '</div></div>';
  }

  function renderBlank(cur) {
    var it = cur.item;
    if (!it) return '';
    /* 2026-12-11 — [본문 보기]를 열었으면 빈칸 대신 단원 본문(개념카드 원문)을 보여 준다 */
    if (blankPeekOn) return blankPeekHtml();
    var text = esc(it.text).replace('@@', '<span class="blank-slot' + (last && last.ok ? ' filled' : '') + '">' +
      (last && last.ok ? esc(it.answer) : '　　　') + '</span>');
    var html = '' +
      '<div class="qhead">' + missStarHtml() + '<span class="qno">' + Math.min(cur.pos, (unit.blanks || []).length) + ' / ' + (unit.blanks || []).length + '</span>' +
      /* 2026-12-15 세븐 파스텔 — 단원 제목·타이머는 머리에 있으니 문제 위에서는 빼고 번호만 */
      '</div>' +
      '<div class="card pad"><div class="blank-sentence">' + text + '</div>';
    /* 2026-12-06 사용자 지시 — "설명이 밑에있으니 잘 안읽게되고 ... 단어들을 밀어내고
       문제 아래서 설명". 정답·설명을 틀린 순간 문제 문장 바로 아래에 크게 놓고,
       보기 단어들은 그 아래로 밀어 둔다(다시 볼 수 있게 비활성으로 남긴다). */
    if (last) {
      var fb = last.feedback || {};
      html += '<div class="blank-explain ' + (last.ok ? 'ok' : 'no') + '">' +
        '<div class="be-title">' + esc(fb.title || (last.ok ? '정답!' : '한 번 더 볼 문장이에요')) + '</div>' +
        (fb.answer ? '<div class="be-ans">정답 · <b>' + esc(fb.answer) + '</b></div>' : '') +
        (fb.why ? '<p class="be-why">' + esc(fb.why) + '</p>' : '') +
        (fb.tip ? '<p class="be-tip">💡 ' + esc(fb.tip) + '</p>' : '') +
        (fb.autoNext ? autoNextHtml(fb.autoNextMs) : '') +
        '</div>';
    }
    if (!last) {
      html += '<div class="blank-input"><input class="input" id="blankInput" type="text" autocomplete="off" placeholder="답"' +
        koTargetsAttr(it.answer, it.accept) + '>' +
        '<button class="btn primary" data-act="blank-submit">확인</button></div>' +
        wordBankHtml(it, 'blank-pick') +
        /* 2026-12-11 원장님 지시 — 모르는 게 있으면 [본문 보기]: 원문을 보고, 빈칸은 처음부터 다시 */
        '<div class="cb-peekrow"><button class="cb-peek" type="button" data-act="blank-peek">👀 본문 보기</button></div>';
    } else {
      html += wordBankHtml(it, 'blank-pick', null, true);   /* 채점 뒤에도 보기는 아래에 그대로 — 정답과 견줘 보게 */
    }
    html += '</div>';
    void cur;
    return html;
  }
  /* 2차 빈칸의 본문 보기 — 이 단원 개념카드 원문을 그대로 펼쳐 보여 준다 */
  function blankPeekHtml() {
    var cards = (unit.concepts || []).map(function (c) {
      return '<div class="peek-card"><div class="peek-h">' + esc(c.h || '') + '</div>' +
        '<div class="peek-b">' + String(c.b || '') + '</div></div>';
    }).join('');
    return '<div class="cb-wrap peek" id="clozeBox">' +
      '<div class="cb-hint">👀 본문 전체 — 빈칸은 처음부터 다시 시작해요</div>' +
      '<div class="cb-peekrow"><button class="cb-peek on" type="button" data-act="blank-back">빈칸 다시 풀기</button></div></div>' +
      '<div class="peek-body">' + cards + '</div>';
  }
  /* 본문 보기를 열고 빈칸을 0번으로 되돌린다 — 손으로 눌렀을 때(auto=false)·오답 3회로 자동으로(auto=true) */
  function openBlankPeek(auto) {
    var cur = engine && engine.current();
    if (!cur || cur.stage !== 'blank') return;
    cancelAutoNext();
    blankPeekOn = true;
    last = null; lastAct = '';
    if (engine.resetBlank) engine.resetBlank();     /* 빈칸은 처음(0번)부터 */
    saveSnapshot();
    toast(auto ? '틀린 횟수가 많아 본문을 다시 읽고 처음부터 시작해요!'
               : '본문 전체를 보여 줄게요. 빈칸은 처음부터 다시 시작해요.', auto ? 'no' : 'ok');
    render();
  }
  function maybeAutoBlankPeek() {
    var st = engine && engine.S();
    if (!st || st.stage !== 'blank') return false;
    if (!st.blank || !st.blank.wrong || st.blank.wrong % 3 !== 0) return false;
    openBlankPeek(true);
    return true;
  }

  function renderOx(cur) {
    var it = cur.item;
    if (!it) return '';
    var html = '' +
      '<div class="qhead">' + missStarHtml() + '<span class="qno">' + cur.pos + ' / ' + cur.count + '</span>' +
      '<span class="chip ' + (cur.phase === 'fix' ? 'warn' : 'acc') + '">' +
      (cur.phase === 'fix' ? 'X → 바른 답 확인' : '') + '</span>' + qTimerChip() + '</div>' +
      '<div class="card pad"><div class="qtext">' + esc(it.text) + '</div>';
    if (cur.phase === 'ask' && !last) {
      html += '<div class="oxrow"><button class="oxbtn o" data-act="ox" data-v="1">O</button>' +
        '<button class="oxbtn x" data-act="ox" data-v="0">X</button></div>';
    }
    if (cur.phase === 'fix') {
      var fix = it.fix || {};
      html += '<div class="fixbox"><div class="fixq">' + esc(fix.text || '').replace('@@', '<span class="blank-slot">　　　</span>') + '</div>' +
        '<div class="blank-input"><input class="input" id="fixInput" type="text" placeholder="바른 답을 채워요"' +
        koTargetsAttr(fix.answer, fix.accept) + '>' +
        '<button class="btn primary" data-act="fix-submit">확인</button></div>' +
        wordBankHtml(it, 'fix-pick', fix.answer) + '</div>';
    }
    html += '</div>';
    if (last) html += fbHtml(last.feedback);
    return html;
  }

  /* ---------------- 찍기 방지 — 5초 뒤 보기 표시 (2026-12-09) ---------------- */
  function holdKeyOf(phase, item) {
    if (!unit || !item || !item.id) return '';
    return unit.id + '|' + item.id + '|' + phase;
  }
  /* 지금 이 문제의 보기를 가려 둘 차례인가? 처음 여는 문제만 5초 가린다. */
  function holdGate(key, tkey) {
    if (!key) return false;
    if (preview) return false;       /* 🧪 체험·미리보기 — 5초 보기 대기도 없이 바로 보기를 연다 (2026-12-14 #73770) */
    if (hold.key === key) return holdActive() ? (holdStart(), true) : false;
    if (hold.done[key]) return false;
    hold.key = key; hold.tkey = tkey || ''; hold.until = Date.now() + HOLD_MS; hold.done[key] = 1;
    holdStart();
    return true;
  }
  /* 지금 가리고 있는 문제의 제한시간인가 — 다른 문항·단계의 시계는 멈추지 않는다 */
  function holdPausesTimer() { return holdActive() && !!hold.tkey && hold.tkey === qTimer.key; }
  /* 보기를 가리고 있는 동안만 참 — 화면에 가림 상자가 떠 있을 때만 제한시간을 멈춘다 */
  function holdActive() { return !!hold.key && Date.now() < hold.until && !!$('holdSec'); }
  function holdStart() {
    if (hold.id || !window.setInterval) return;
    hold.id = repeat(function () {
      var secEl = $('holdSec'), barEl = $('holdBar');
      if (!secEl) { holdClear(); return; }              /* 다른 화면으로 넘어갔으면 그만 */
      var left = hold.until - Date.now();
      if (left <= 0) { holdClear(); render(); return; } /* 5초가 지나면 보기를 보여 준다 */
      secEl.textContent = String(Math.max(1, Math.ceil(left / 1000)));
      if (barEl) barEl.style.width = Math.min(100, Math.round((1 - left / HOLD_MS) * 100)) + '%';
    }, 100);
  }
  function holdClear() {
    if (hold.id) { try { hold.id(); } catch (e) {} hold.id = null; }
    hold.key = ''; hold.tkey = ''; hold.until = 0;
  }
  function holdHtml() {
    var left = holdActive() ? Math.ceil((hold.until - Date.now()) / 1000) : Math.ceil(HOLD_MS / 1000);
    return '<div class="hold-box" id="holdBox">' +
      '<div class="hold-count"><b id="holdSec">' + Math.max(1, left) + '</b>초</div>' +
      '<div class="hold-bar"><i id="holdBar"></i></div>' +
      '<div class="hold-ghost"><i></i><i></i><i></i><i></i></div>' +
      '</div>';
  }

  /* ---------------- 풀이 읽기 시간 (2026-12-09 사용자 지시) --------------
     틀려서 해설·풀이 화면이 열린 순간부터 닫힐 때까지(다음 문제·단계·나가기)를
     초 단위로 재서 학습 기록에 남긴다. 단원 리포트와 선생님 화면에서 볼 수 있다. */
  function exStoreKey() { return EX_STORE + ((sessionStudent() && sessionStudent().id) || 'anon'); }
  function exRead() { try { return JSON.parse(window.localStorage.getItem(exStoreKey()) || '{}') || {}; } catch (e) { return {}; } }
  function exWrite(d) {
    /* 기록은 최근 항목 400개·날짜 60일만 남긴다(저장소가 계속 커지지 않게) */
    try {
      var ks = Object.keys(d.items || {});
      if (ks.length > 400) ks.slice(0, ks.length - 400).forEach(function (k) { delete d.items[k]; });
      var ds = Object.keys(d.days || {}).sort();
      if (ds.length > 60) ds.slice(0, ds.length - 60).forEach(function (k) { delete d.days[k]; });
      window.localStorage.setItem(exStoreKey(), JSON.stringify(d));
    } catch (e) {}
  }
  function exPush(d) {
    /* 선생님 화면(관리자·통합 허브)이 읽을 수 있게 app_state 'explain' 에도 남긴다 — 1.5초 모아서 한 번 */
    exSyncValue = d;
    if (exSyncTimer || !window.setTimeout || !Store.statePut) return;
    exSyncTimer = window.setTimeout(function () {
      exSyncTimer = null;
      var v = exSyncValue; exSyncValue = null;
      if (!v) return;
      try {
        Store.statePut('student', 'explain', { items: v.items || {}, days: v.days || {}, updatedAt: v.updatedAt || '' });
      } catch (e) {}
    }, 1500);
  }
  function explainOpen(cur) {
    if (preview || explain.at) return;
    explain.at = Date.now();
    explain.key = (unit ? unit.id : '') + '|' + ((cur && cur.item && cur.item.id) || '');
  }
  function explainClose() {
    if (!explain.at) return 0;
    var sec = Math.round((Date.now() - explain.at) / 100) / 10;
    var key = explain.key;
    explain.at = 0; explain.key = '';
    /* 0.5초 미만(스쳐 지나감)·30분 초과(자리를 비움)는 기록하지 않는다 */
    if (!key || !(sec >= 0.5) || sec > 1800) return 0;
    exLog.push({ key: key, sec: sec });
    var d = exRead();
    d.items = d.items || {}; d.days = d.days || {};
    var rec = d.items[key] || { sec: 0, n: 0 };
    rec.sec = Math.round((Number(rec.sec || 0) + sec) * 10) / 10;
    rec.n = Number(rec.n || 0) + 1;
    d.items[key] = rec;
    var day = U.dayKey(new Date().toISOString());
    d.days[day] = Math.round((Number(d.days[day] || 0) + sec) * 10) / 10;
    d.updatedAt = new Date().toISOString();
    exWrite(d);
    exPush(d);
    return sec;
  }
  function exSession() {
    var sum = 0;
    for (var i = 0; i < exLog.length; i++) sum += exLog[i].sec;
    return { n: exLog.length, sec: Math.round(sum * 10) / 10, avg: exLog.length ? Math.round((sum / exLog.length) * 10) / 10 : 0 };
  }

  /* 2026-12-15 세븐 파스텔 — 마지막으로 누른 선지와 채점 결과.
     채점 뒤에만 선지 번호 뱃지가 보이고, 정답은 초록·오답은 로즈로 남는다. */
  var lastPick = null;
  function sevGradeFor(it, act) {
    if (!last || !lastAct || String(lastAct) !== String(act)) return null;
    var pick = (lastPick && lastPick.act === act) ? lastPick.i : -1;
    var raw = (it && it.answerIndex !== undefined) ? it.answerIndex : (it && it.answer);
    var ans = Number(raw);
    if (isNaN(ans)) ans = -1;
    return { ok: !!last.ok, pick: pick, answer: ans };
  }

  function mcChoices(it, act, disabled, grade) {
    /* 본문제·쌍둥이는 choices, 1줄 인출(recall)은 options 를 쓴다 */
    var list = (it && it.choices) || (it && it.options) || [];
    return '<div class="choice-grid' + (grade ? ' graded' : '') + '">' + list.map(function (c, i) {
      var cls = 'choice';
      if (grade) {
        if (i === grade.answer) cls += ' ok';
        else if (i === grade.pick) cls += ' no';
        else cls += ' dim';
      }
      return '<button class="' + cls + '" data-act="' + act + '" data-i="' + i + '"' + (disabled ? ' disabled' : '') + '>' +
        '<span class="num">' + (i + 1) + '</span>' + esc(c) + '</button>';
    }).join('') + '</div>';
  }

  function renderMc(cur) {
    var it = cur.item;
    if (!it) return '';
    var ph = cur.phase;
    var html = '' +
      '<div class="qhead">' + missStarHtml() + '<span class="qno">' + cur.pos + ' / ' + cur.count + '</span>' +
      '<span class="chip">난이도 ' + esc(it.level || '중') + '</span>' +
      (ph === 'hint' ? '<span class="chip warn">역질문 1</span>' : '') +
      (ph === 'split' ? '<span class="chip warn">1차 쪼개기</span>' : '') +
      (ph === 'cause' || ph === 'whatif' ? '<span class="chip warn">2차 오답 원인</span>' : '') +
      (ph === 'retry' ? '<span class="chip acc">3차 다시 풀기</span>' : '') +
      (ph === 'twin' ? '<span class="chip acc">4차 쌍둥이</span>' : '') +
      (ph === 'related' ? '<span class="chip acc">관련 OX</span>' : '') +
      (ph === 'recall' ? '<span class="chip acc">1줄 인출</span>' : '') + qTimerChip() + '</div>';

    if (ph === 'twin' && it.twin) {
      html += '<div class="card pad">' +
        '<div class="qtext">' + esc(it.twin.stem) + '</div>' +
        (holdGate(holdKeyOf('twin', it), unit ? unit.id + '|' + it.id + '|twin' : '') ?
          holdHtml() : mcChoices(it.twin, 'twin', false, sevGradeFor(it.twin, 'twin'))) + '</div>';
      if (last) html += fbHtml(last.feedback);
      return html;
    }
    if (ph === 'related') {
      var q = engine.S().mc.related[engine.S().mc.rqi];
      html += '<div class="card pad"><div class="row" style="justify-content:space-between"><b>관련 OX로 굳히기</b>' +
        '<span class="related-count">' + (engine.S().mc.rqi + 1) + ' / ' + engine.S().mc.related.length + '</span></div>' +
        '<div class="qtext" style="margin-top:10px">' + esc(q.text) + '</div>' +
        '<div class="oxrow"><button class="oxbtn o" data-act="related" data-v="1">O</button>' +
        '<button class="oxbtn x" data-act="related" data-v="0">X</button></div></div>';
      if (last) html += fbHtml(last.feedback);
      return html;
    }
    if (ph === 'recall' && it.recall) {
      html += '<div class="card pad">' +
        '<div class="qtext">' + esc(it.recall.q) + '</div>' + mcChoices(it.recall, 'recall', false, sevGradeFor(it.recall, 'recall')) + '</div>';
      if (last) html += fbHtml(last.feedback);
      return html;
    }
    if (ph === 'solution') {
      html += '<div class="card pad"><div class="qtext">' + esc(it.stem) + '</div>' +
        '<div class="feedback warn" style="margin-top:12px"><h4>15초 핵심 해설</h4>' +
        '<div class="ans">정답 · ' + (Number(it.answerIndex) + 1) + '번 ' + esc(it.choices[it.answerIndex]) + '</div>' +
        '<p class="why">' + esc(it.sol) + '</p>' + (it.tip ? '<div class="tipcard">💡 ' + esc(it.tip) + '</div>' : '') + '</div></div>';
      if (last) html += fbHtml(last.feedback);
      return html;
    }
    if (ph === 'hint') {
      var h = engine.S().mc.hint === 0 ? it.hint1 : (it.hint2 || it.hint1);
      html += '<div class="card pad"><div class="qtext">' + esc(it.stem) + '</div>' +
        '<div class="fixbox" style="margin-top:14px"><div class="fixq">🤔 ' + esc(h.q) + '</div>' +
        '<div class="choice-grid">' + (h.options || []).map(function (o, i) {
          return '<button class="choice" data-act="hint" data-i="' + i + '"><span class="num">' + (i + 1) + '</span>' + esc(o) + '</button>';
        }).join('') + '</div></div></div>';
      return html;
    }
    if (ph === 'split') {
      var S = engine.S();
      var neg = engine.splitNegative ? engine.splitNegative(it) : false;
      /* ①번부터 선지 하나씩 — 맞히면 그 선지의 해설을 잠깐 보여 주고 다음 선지로 넘어간다. */
      var list = it.choices || [];
      var at = splitShownIndex(cur, list.length);
      var st = S.mc.split[at] || {};
      var why = st.ok ? ((it.optionWhy || {})[at] || '') : '';
      var redo = st.ok === false ? '<div class="why redo">한 번 더 — 이 선지가 옳은 설명인지 틀린 설명인지 다시 봐요.</div>' : '';
      var going = st.ok ? '<div class="why go">맞혔어요. 잠시 뒤 ' + (at + 1 < list.length ? (at + 2) + '번 선지로' : '다음 단계로') + ' 넘어가요.</div>' : '';
      /* 누른 버튼은 맞든 틀리든 바로 표시한다 — 틀렸을 때 아무 반응이 없어 '먹통'으로 보이던 문제(2026-12-02 제보) */
      var oCls = 'o', xCls = 'x';
      if (st.picked === true) oCls += st.ok ? ' on' : ' bad';
      if (st.picked === false) xCls += st.ok ? ' on' : ' bad';
      html += '<div class="card pad split-card">' +
        '<div class="split-stem"><div class="split-chips"><span class="chip warn">본문제</span>' +
        (neg ? '<span class="chip neg">부정형 · 틀린 것 고르기</span>' : '') +
        '<span class="split-step">선지 <b>' + (at + 1) + '</b> / ' + list.length + '</span></div>' +
        '<div class="qtext">' + esc(it.stem) + '</div></div>' +
        '<div class="split-one"><div class="grow"><div class="txt">' + (at + 1) + '. ' + esc(list[at] || '') + '</div>' +
        (why ? '<div class="why">' + esc(why) + '</div>' : '') + redo + going + '</div>' +
        '<div class="btns"><button class="' + oCls + '" data-act="split" data-i="' + at + '" data-v="1"' + (st.ok ? ' disabled' : '') + '>O</button>' +
        '<button class="' + xCls + '" data-act="split" data-i="' + at + '" data-v="0"' + (st.ok ? ' disabled' : '') + '>X</button></div></div>' +
        '<div class="split-dots">' + list.map(function (c, i) {
          var s2 = S.mc.split[i] || {};
          return '<i class="' + (i === at ? 'cur ' : '') + (s2.ok ? 'ok' : (s2.picked === false || s2.picked === true ? 'miss' : '')) + '">' + (i + 1) + '</i>';
        }).join('') + '</div></div>';
      return html;
    }
    if (ph === 'cause') {
      html += '<div class="card pad"><div class="qtext">' + esc(it.stem) + '</div>' +
        '<p class="small muted" style="margin-top:10px">왜 틀렸을까요? 가장 가까운 원인을 골라 봐요.</p>' +
        '<div class="choice-grid">' + (window.KOR_CAUSES || []).map(function (c) {
          return '<button class="choice" data-act="cause" data-c="' + esc(c.id) + '">' + esc(c.label) +
            '<span class="tiny muted" style="margin-left:auto">' + esc(c.hint) + '</span></button>';
        }).join('') + '</div></div>';
      if (last) html += fbHtml(last.feedback);
      return html;
    }
    if (ph === 'whatif' && it.whatIf) {
      html += '<div class="card pad"><div class="fixbox"><div class="fixq">🔁 ' + esc(it.whatIf.q) + '</div>' +
        '<div class="choice-grid">' + (it.whatIf.options || []).map(function (o, i) {
          return '<button class="choice" data-act="whatif" data-i="' + i + '"><span class="num">' + (i + 1) + '</span>' + esc(o) + '</button>';
        }).join('') + '</div></div></div>';
      if (last) html += fbHtml(last.feedback);
      return html;
    }
    /* ask / retry */
    var holding = (ph === 'ask' && !last) ? holdGate(holdKeyOf('ask', it), unit ? unit.id + '|' + it.id + '|mc' : '') : false;
    html += '<div class="card pad"><div class="qtext">' + esc(it.stem) + '</div>' +
      (holding ? holdHtml() : mcChoices(it, 'mc', false, sevGradeFor(it, 'mc'))) + '</div>';
    if (last) html += fbHtml(last.feedback);
    return html;
  }

  function renderEssay(cur) {
    var it = cur.item;
    if (!it) return '';
    var html = '' +
      '<div class="qhead">' + missStarHtml() + '<span class="qno">' + cur.pos + ' / ' + cur.count + '</span>' + qTimerChip() + '</div>' +
      '<div class="card pad"><div class="qtext">' + esc(it.prompt) + '</div>' +
      '<div class="essay-cond"><b>조건</b><br>' + (it.conditions || []).map(function (c) { return '· ' + esc(c); }).join('<br>') +
      '<div class="kwlist">' + (it.keywords || []).map(function (k) { return '<span class="kw">' + esc(k.k) + '</span>'; }).join('') + '</div></div>' +
      '<textarea class="input" id="essayInput" placeholder="답 쓰기"' + koKeywordsAttr(it.keywords) + '>' + esc(essayDraft) + '</textarea>' +
      '<div class="row" style="margin-top:10px"><button class="btn primary grow" data-act="essay-submit">채점하기</button></div>';
    if (last) html += fbHtml(last.feedback);
    html += '</div>';
    return html;
  }

  /* =====================================================================
     액션 바
     ===================================================================== */
  function renderActionBar(cur) {
    var n = $('actionInner');
    if (!n) return;
    var btns = [];
    if (cur.stage === 'hook') {
      /* 2026-12-07 사용자 지시 — "하나를 골라 주세요" 같은 안내 줄은 지운다(선지가 이미 보인다) */
      if (last || engine.S().hook.answered) btns.push('<button class="btn primary" data-act="next">개념 카드로</button>');
    } else if (cur.stage === 'concept') {
      var nxt = (cur.idx + 1 >= cur.count) ? '2차 빈칸으로' : '다음 카드';
      var cbz = (cloze && cloze.key === cardKeyOf(cur)) ? cloze : null;
      var evc = evSeenCount(cur);
      if (cbz && !cbz.done && cbz.phase === 'review') {
        var rbad = 0;
        for (var ri = 0; ri < cbz.blanks.length; ri++) if (cbz.blanks[ri].state === 'bad') rbad += 1;
        btns.push('<button class="btn primary" data-act="cloze-retry">틀린 칸 ' + rbad + '개만 다시 풀기</button>');
      } else if (cbz && !cbz.done) {
        var bzn = cbz.blanks.length, bokN = 0, bbadN = 0;
        for (var bi = 0; bi < bzn; bi++) {
          if (cbz.blanks[bi].state === 'ok') bokN += 1;
          else if (cbz.blanks[bi].state === 'bad') bbadN += 1;
        }
        btns.push('<button class="btn primary" data-act="concept-next">구멍 건너뛰고 계속</button>');
        btns.push('<span class="keyhint">📖 구멍 ' + bokN + ' / ' + bzn + ' 완료' +
          (bbadN ? ' · 틀린 ' + bbadN + '개는 다시 풀어요' : '') + '</span>');
      } else if (clozeSeen[cardKeyOf(cur)] && evc.n && evc.seen < evc.n) {
        btns.push('<span class="keyhint">🎯 근거 문장 ' + (evc.n - evc.seen) + '개 남음</span>' +
          '<button class="btn" data-act="concept-next" disabled>' + nxt + '</button>');
      } else {
        btns.push('<button class="btn primary" data-act="concept-next">' + nxt + '</button>');
      }
    } else if (cur.stage === 'blank') {
      if (blankPeekOn) btns.push('<button class="btn primary" data-act="blank-back">빈칸 다시 풀기</button>');
      else if (last) btns.push('<button class="btn primary" data-act="next">' + (last.ok ? '다음 빈칸' : '넘어가기') + '</button>');
    } else if (cur.stage === 'ox') {
      if (cur.phase === 'ask' && last && last.feedback && last.feedback.retry) btns.push('<button class="btn primary" data-act="retry">한 번 더 풀기</button>');
      else if (cur.phase === 'fail' || cur.phase === 'done' || (last && !last.ok && !last.feedback.retry)) btns.push('<button class="btn primary" data-act="next">다음 선지</button>');
    } else if (cur.stage === 'mc') {
      var ph = cur.phase;
      if (ph === 'ask' && last && last.feedback && last.feedback.retry) btns.push('<button class="btn primary" data-act="retry">다시 풀기</button>');
      else if (ph === 'solution') btns.push('<button class="btn primary" data-act="next">' + (cur.item && cur.item.recall ? '한 줄 인출' : '다음 문제') + '</button>');
      else if (ph === 'done' || ph === 'fail') btns.push('<button class="btn primary" data-act="next">다음 문제</button>');
      else if (ph === 'split') {
        var sSplit = engine.S().mc.split || {};
        var nCh = (cur.item && cur.item.choices || []).length;
        var atS = splitShownIndex(cur, nCh);
        if (sSplit[atS] && sSplit[atS].ok) {
          btns.push('<button class="btn primary" data-act="split-next">' + (atS + 1 < nCh ? '다음 선지' : '다음 단계') + '</button>');
        }
      }
      else if (ph === 'recall' && last) btns.push('<button class="btn primary" data-act="next">다음 문제</button>');
    } else if (cur.stage === 'essay') {
      if (last && last.ok) btns.push('<button class="btn primary" data-act="next">다음 서술형</button>');
    }
    n.innerHTML = btns.join('');
    /* 2026-12-07 — 버튼이 하나도 없는 빈 액션바는 화면을 차지하지 않게 숨긴다 */
    var hasAct = btns.some(function (x) { return !!x; });
    var bar = $('actionBar');
    if (bar && bar.classList) bar.classList[hasAct ? 'remove' : 'add']('empty');
    if (document.body && document.body.classList) document.body.classList[hasAct ? 'remove' : 'add']('no-actions');
    bindActs(n);
  }

  /* =====================================================================
     이벤트 처리
     ===================================================================== */
  function bindActs(root) {
    if (!root || !root.querySelectorAll) return;
    var nodes = root.querySelectorAll('[data-act]');
    for (var i = 0; i < nodes.length; i++) {
      (function (n) {
        n.addEventListener('click', function (ev) {
          var act = n.getAttribute('data-act');
          handleAct(act, n, ev);
        });
      })(nodes[i]);
    }
    if (root === $('lessonBody') && engine && engine.current().stage === 'concept') {
      var grab = function () {
        if (!penMode) return;
        var sel = '';
        try { sel = String(window.getSelection ? window.getSelection().toString() : ''); } catch (e) { sel = ''; }
        sel = sel.replace(/\s+/g, ' ').trim();
        if (sel.length < 5 || sel.length > 220) return;
        if (highlights.indexOf(sel) >= 0) return;
        highlights.unshift(sel);
        highlights = highlights.slice(0, 30);
        render();
        Store.statePut('student', 'highlights:' + unit.id, { unit: unit.id, items: highlights }).then(function () { updateSync(); });
      };
      root.addEventListener('mouseup', grab);
      root.addEventListener('touchend', grab);
      /* 애니메이션 중 본문을 한 번 탭하면 글자·밑줄을 즉시 완성한다(개념어 탭은 말풍선) */
      var cbBody = root.querySelector('.concept-card .body');
      if (cbBody) cbBody.addEventListener('click', function (ev) {
        var tg = ev && ev.target;
        try { if (tg && tg.closest && tg.closest('.tw')) return; } catch (e) {}
        skipReveal();
      });
    }
    var es = root.querySelector('#essayInput');
    if (es) es.addEventListener('input', function () { essayDraft = String(es.value || ''); });
    var inp = root.querySelector('#blankInput');
    if (inp) inp.addEventListener('keydown', function (e) { if (e.key === 'Enter') submitBlank(); });
    var fx = root.querySelector('#fixInput');
    if (fx) fx.addEventListener('keydown', function (e) { if (e.key === 'Enter') submitFix(); });
  }

  function sendEvent(res) {
    if (!res || !res.event) return;
    var ev = res.event;
    rvNote(ev);                    /* 🔁 누적오답 큐 · 마칠 때 마무리 오답 테스트 대상 */
    Store.submitAttempt(unit.id, ev).then(function (r) {
      /* 저장된 채점은 곧바로 오늘 기록에도 넣는다 — 하원 리포트가 방금 푼 문제까지 센다(2026-12-02) */
      if (r && r.saved !== false){
        myAttempts.push({ course_id: unit.id, type_id: ev.type_id || unit.id,
                          item_id: ev.item_id || (unit.id + '-' + (ev.kind || 'item')),
                          kind: ev.kind || 'main', is_correct: !!ev.is_correct,
                          seconds: Number(ev.seconds || 0), timed_out: !!ev.timed_out,
                          level: ev.level || '', created_at: new Date().toISOString() });
      }
      updateSync();
    });
    var alerts = engine.drainAlerts();
    alerts.forEach(function (a) { raiseAlert(a.kind, a.data); });
  }
  function after(res, act) {
    if (!res) return;
    explainClose();                       /* 앞선 해설을 닫은 시간을 먼저 기록 */
    cancelAutoNext();
    sendEvent(res);
    if (res.feedback) res.feedback.okFlag = res.ok;
    last = res.feedback ? res : null;
    lastAct = last ? String(act || '') : '';
    var cur = engine ? engine.current() : null;
    var mk = markKeyOf(cur);
    if (mk && res.ok === false) missKey = mk;                 /* 오답·시간 초과 → 오각별 */
    else if (mk && missKey === mk) missKey = '';
    /* 다음 단계 문항으로 넘어가면 직전 피드백은 지운다 — 1줄 인출에 옛 '정확해요' 카드가 남지 않게 */
    if (cur && cur.stage === 'mc' && cur.phase === 'recall' && act === 'related') { last = null; lastAct = ''; }
    var auto = !!(last && res.ok && canAutoNext(act, cur));
    /* 2026-12-11 — 2차 빈칸에서 오답이 3회 쌓이면 스스로 본문 보기로 넘어가고 빈칸은 처음부터 다시 */
    if (act === 'blank' && res.ok === false && maybeAutoBlankPeek()) return;
    /* 2026-12-06 사용자 지시 — "자동넘김 안되는것도 있고 해설볼때도 자동 넘김되어야됨"
       해설을 보는 화면(오답 풀이·정답 풀이)도 충분히 읽을 시간을 주고 자동으로 넘어간다.
       다시 풀어야 하는 화면(재시도)은 engine.canNext()가 false라 그대로 머문다. */
    var explain = !auto && !(cur && cur.stage === 'essay' && res.ok === false) &&   /* 서술형은 고쳐 써야 한다 */
      !!(last && last.feedback && engine.canNext && engine.canNext() &&
      (last.feedback.solution || last.feedback.why || last.feedback.model || last.feedback.answer || last.feedback.tip));
    if (auto && last.feedback) last.feedback.autoNext = true;
    if (explain) { last.feedback.autoNext = true; last.feedback.autoNextMs = EXPLAIN_MS; }
    if (auto) armAutoNext();
    else if (explain) armAutoNext(EXPLAIN_MS);
    saveSnapshot();
    render();
    /* 틀려서 핵심 해설·시간 초과 해설이 열렸으면 그 화면을 읽기 시작한 시각을 잡는다 */
    if (res.ok === false && last && last.feedback &&
        (last.feedback.solution || last.feedback.timeout || last.feedback.timedOut)) explainOpen(cur);
    if (last && stampable(act, cur)) sevMarkChoice(act, cur, !!res.ok, !auto);
  }

  function submitBlank() {
    var inp = $('blankInput');
    if (!inp) return;
    after(engine.answerBlank(inp.value), 'blank');
  }
  function submitFix() {
    var inp = $('fixInput');
    if (!inp) return;
    after(engine.answerFix(inp.value), 'fix');
  }

  function handleAct(act, n, ev) {
    touch();
    if (act === 'hook') { after(engine.answerHook(n.getAttribute('data-v') === '1'), 'hook'); return; }
    if (act === 'next') { goNext(); return; }
    if (act === 'auto-stop') {
      cancelAutoNext();
      if (last && last.feedback) last.feedback.autoNext = false;
      holdStamp();
      var an = $('autoNext');
      if (an) an.innerHTML = '자동 넘김을 멈췄어요 · 아래 버튼으로 넘어가세요.';
      return;
    }
    if (act === 'concept-next') {
      var cur0 = engine.current();
      var ck0 = cardKeyOf(cur0);
      /* 2026-12-06 — 지문을 읽은 뒤 [다음]을 누르면 그 카드의 지그재그 구멍이 먼저 뚫린다.
         구멍이 도는 중에 누르면 구멍만 건너뛰고 같은 카드의 🎯 근거 문장으로 넘어간다. */
      if (cloze && cloze.key === ck0 && !cloze.done) {
        clozeSeen[ck0] = true;
        cloze = null;
        cbScrollNext = false;
        last = null; lastAct = '';
        render();
        return;
      }
      if (cloze && cloze.key === ck0 && cloze.done) cloze = null;   /* 구멍을 다 채운 카드는 그대로 넘어간다 */
      if (!clozeSeen[ck0]) {
        var started0 = startCloze(cur0);
        if (started0 || clozeSeen[ck0]) {      /* 구멍이 없으면 바로 근거 문장으로 */
          last = null; lastAct = '';
          render();
          return;
        }
      }
      var c = engine.nextConcept();
      last = null; lastAct = '';
      saveSnapshot();
      if (c && c.stage === 'done') render(); else render();
      /* 2026-12-06 사용자 지시 — "다음카드를 클릭하면 그다음카드 본문으로 올라가게"
         카드를 넘기면 스크롤이 아래에 남지 않고 새 카드 맨 위에서 시작한다. */
      scrollLessonTop();
      scrollDocTop();
      return;
    }
    if (act === 'ev') {
      if (!unit || engine.current().stage !== 'concept') return;
      var ei = Number(n.getAttribute('data-i'));
      var isNew = !evSeen[ei];
      if (isNew && Date.now() < evLockUntil) return;      /* 설명을 읽는 2.5초 동안은 새 선지를 열지 않는다 */
      evPick = ei; evSeen[ei] = 1;
      if (isNew) evLockUntil = Date.now() + evCooldownMs();
      render();
      return;
    }
    if (act === 'ev-reset') { evPick = null; evSeen = {}; evClearLock(); render(); return; }
    if (act === 'cb-tile') { placeClozeTile(Number(n.getAttribute('data-i')), null); return; }
    if (act === 'cb-cell') { returnClozeCell(Number(n.getAttribute('data-i'))); return; }
    if (act === 'cloze-retry') {
      if (cloze && cloze.phase === 'review') { startClozeRetry(); render(); scrollActiveBlank(); }
      return;
    }
    if (act === 'cloze-peek') { openClozePeek(); return; }
    if (act === 'cloze-back') { closeClozePeek(); return; }
    if (act === 'cloze-mic') { startClozeMic(); return; }
    if (act === 'cloze-check') { submitClozeVoice(); return; }
    if (act === 'term') { openTermPop(n, Number(n.getAttribute('data-i'))); return; }
    if (act === 'term-list') { openTermList(); return; }
    if (act === 'term-close') { closeTermPop(); return; }
    if (act === 'pen') { penMode = !penMode; render(); return; }
    if (act === 'speak') { speakConcept(); return; }
    if (act === 'video') { openVideo(); return; }
    if (act === 'video-close') { closeVideo(); return; }
    if (act === 'memo') { openEncy(unit.subject); return; }
    if (act === 'blank-submit') { submitBlank(); return; }
    if (act === 'blank-pick') {
      var v = n.getAttribute('data-v');
      after(engine.answerBlank(v), 'blank');
      return;
    }
    if (act === 'blank-peek') { openBlankPeek(false); return; }
    if (act === 'blank-back') { blankPeekOn = false; render(); return; }
    if (act === 'ox') { after(engine.answerOx(n.getAttribute('data-v') === '1'), 'ox'); return; }
    if (act === 'fix-submit') { submitFix(); return; }
    if (act === 'fix-pick') { after(engine.answerFix(n.getAttribute('data-v')), 'fix'); return; }
    if (act === 'retry') { last = null; lastAct = ''; render(); return; }
    if (act === 'mc') {
      var mi = Number(n.getAttribute('data-i'));
      /* 3차 다시 풀기 단계는 쌍둥이 전용 채점(answerStep3)을 거쳐야 한다 */
      if (engine.S().mc.phase === 'retry') { lastPick = { act: 'retry', i: mi }; after(engine.answerStep3(mi), 'retry'); }
      else { lastPick = { act: 'mc', i: mi }; after(engine.answerMc(mi), 'mc'); }
      return;
    }
    if (act === 'hint') { after(engine.answerHint(Number(n.getAttribute('data-i'))), 'hint'); return; }
    if (act === 'split') {
      var iSplit = Number(n.getAttribute('data-i'));
      var r2 = engine.answerSplit(iSplit, n.getAttribute('data-v') === '1');
      if (r2.feedback) r2.feedback.okFlag = r2.ok;
      last = r2.feedback ? r2 : null;
      lastAct = 'split';
      saveSnapshot();
      /* 2026-12-06 사용자 지시 — 맞히면 그 선지의 해설을 잠깐 보여 주고 다음 선지로 자동으로 */
      if (r2.ok && !r2.locked) {
        cancelSplitAuto();
        splitAutoId = window.setTimeout(function () {
          splitAutoId = 0;
          advanceSplitAfter(iSplit);
        }, 1600);
      }
      render();
      return;
    }
    if (act === 'split-next') { cancelSplitAuto(); advanceSplitAfter(splitAt); return; }
    if (act === 'cause') { after(engine.answerCause(n.getAttribute('data-c')), 'cause'); return; }
    if (act === 'whatif') { after(engine.answerWhatIf(Number(n.getAttribute('data-i'))), 'whatif'); return; }
    if (act === 'twin') { lastPick = { act: 'twin', i: Number(n.getAttribute('data-i')) }; after(engine.answerTwin(Number(n.getAttribute('data-i'))), 'twin'); return; }
    if (act === 'related') { after(engine.answerRelated(n.getAttribute('data-v') === '1'), 'related'); return; }
    if (act === 'recall') { lastPick = { act: 'recall', i: Number(n.getAttribute('data-i')) }; after(engine.answerRecall(Number(n.getAttribute('data-i'))), 'recall'); return; }
    if (act === 'essay-submit') {
      var ta = $('essayInput');
      if (!ta) return;
      essayDraft = String(ta.value || '');
      after(engine.answerEssay(essayDraft), 'essay');
      return;
    }
    void ev;
  }

  function speakConcept() {
    var cur = engine.current();
    var c = cur && cur.item;
    if (!c) return;
    var main = $('dualmain');
    if (main) main.hidden = false;
    var svg = $('penSvg');
    if (svg) {
      var kinds = ['underline', 'circle', 'arrow'];
      svg.innerHTML = kinds.map(function (k, i) {
        return window.KorTTS.strokes(k).map(function (d) {
          return '<path d="' + d + '" style="animation-delay:' + (i * 0.9) + 's"></path>';
        }).join('');
      }).join('');
    }
    var text = c.h + '. ' + String(c.b).replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
    var ok = window.KorTTS.speak(text);
    if (!ok) toast('이 브라우저는 음성 읽기를 지원하지 않아요. 화면의 판서를 봐 주세요.', 'no');
  }

  /* =====================================================================
     완료 · 리포트
     ===================================================================== */
  function finish() {
    if (finished || finalTesting) return;
    explainClose();
    /* 🎯 마칠 때 마무리 오답 테스트 — 오늘 이 단원에서 틀린 문항을 한 번 더 확인한 뒤 결과 화면 */
    if (!finalTestDone && RV && !preview && wrongToday.length) { startFinalTest(); return; }
    finished = true;
    /* 🔒 배정 진도 — 이 단원 5단계를 마쳤다고 기록(다음 단원·게임 단계로 이어진다) */
    if (unit && !preview && isCurrentUnit(unit.id)) setProg(unit.id, { lesson: true });
    var rep = engine.report();
    clearSnapshot();
    clearActive();
    setListLock(false);
    stopTimer();
    stopQTimer();
    cancelAutoNext();
    cancelSplitAuto();
    hideStamp();
    Store.finishRun().then(function () { updateSync(); });
    raiseAlert('lesson_done', { correct: rep.correct, wrong: rep.wrong, seconds: rep.seconds });
    renderReport(rep);
    if (rep.perfect && rep.perfect.unit) showHundred('단원 100점 만점!');
  }

  function renderReport(rep) {
    setView('report');
    $('reportTitle').textContent = unit.title + ' · 학습 리포트';
    var acc = rep.accuracy;
    var grade = acc >= 90 ? '완벽에 가까워요!' : acc >= 75 ? '좋아요, 조금만 더!' : '오답을 다시 보면 금방 올라요';
    var html = '<div class="report-hero"><h2>' + esc(unit.title) + '</h2>' +
      '<p>' + esc(grade) + ' · ' + esc(unit.grade) + ' ' + esc(subjectOf(unit.subject).name) + '</p>' +
      '<div class="stat-grid"><div class="stat"><b>' + acc + '%</b><span>정답률</span></div>' +
      '<div class="stat"><b>' + U.mmssMin(rep.seconds) + '</b><span>학습 시간</span></div>' +
      '<div class="stat"><b>' + (rep.mc.solved) + '/' + rep.mc.total + '</b><span>실전 문제</span></div></div></div>';
    html += '<div class="stack" style="margin-top:14px">' +
      rowReport('2차 빈칸', rep.blank.passed + ' / ' + rep.blank.total, rep.blank.wrong ? '오답 ' + rep.blank.wrong : '') +
      rowReport('3차 OX', rep.ox.passed + ' / ' + rep.ox.total, rep.ox.wrong ? '오답 ' + rep.ox.wrong : '') +
      rowReport('4차 5지선다', rep.mc.solved + ' / ' + rep.mc.total, rep.mainWrong ? '오답 ' + rep.mainWrong : '') +
      rowReport('5차 서술형', rep.essay.passed + ' / ' + rep.essay.total, rep.essay.wrong ? '다시 쓴 횟수 ' + rep.essay.wrong : '') +
      (exSession().n ? rowReport('🧠 오답 풀이 읽기', '평균 ' + exSession().avg + '초',
        exSession().n + '번 · 모두 ' + exSession().sec + '초') : '') +
      (finalTest ? rowReport('🎯 마무리 오답 테스트', finalTest.skipped ? '건너뜀' : (finalTest.correct + ' / ' + finalTest.total),
                             finalTest.skipped ? '' : '오늘 틀린 문항 다시 확인') : '') +
      '</div>';
    html += '<div class="card pad" style="margin-top:14px"><b>🎮 게임으로 오늘 배운 것 굳히기</b>' +
      '<div class="gm-grid compact-grid" style="margin-top:10px">' +
      gameList(unit).map(function (t) { return gameCardHtml(t, unit, true); }).join('') +
      '</div>' + finaleCardHtml(unit) + '</div>';
    /* 🔒 잠금 중 — 배정 순서의 마지막 단계(게임/끝판왕)로 안내 */
    if (lockedMode() && assign && isCurrentUnit(unit.id)) {
      html += '<div class="card pad" style="margin-top:12px"><b>🔒 선생님 진도 — 다음은 🎮 게임 단계</b>' +
        '<button class="btn primary block" data-next="game" style="margin-top:10px">🎮 게임·끝판왕 열기</button></div>';
    }
    html += '<div class="row" style="margin-top:16px;gap:8px;flex-wrap:wrap">' +
      '<button class="btn primary grow" data-rep="home">학습 목록으로</button>' +
      '<button class="btn grow" data-rep="again">이 단원 다시</button>' +
      '<button class="btn grow" data-rep="ency">💡 암기법</button></div>';
    var b = $('reportBody');
    b.innerHTML = html;
    b.querySelectorAll('[data-rep]').forEach(function (n) {
      n.addEventListener('click', function () {
        var a = n.getAttribute('data-rep');
        if (a === 'home') { setView('home'); refreshHome(); }
        else if (a === 'again') { openUnit(unit.id); }
        else if (a === 'ency') openEncy(unit.subject);
      });
    });
    b.querySelectorAll('[data-game]').forEach(function (n) {
      n.addEventListener('click', function () { beginSolo(n.getAttribute('data-game'), unit); });
    });
    b.querySelectorAll('[data-finale]').forEach(function (n) {
      n.addEventListener('click', function () { startFinale(unit); });
    });
    b.querySelectorAll('[data-next]').forEach(function (n) {
      n.addEventListener('click', function () {
        if (n.getAttribute('data-next') === 'game') openGameMenu(unit);
      });
    });
  }
  function rowReport(label, value, extra) {
    return '<div class="report-row"><b>' + esc(label) + '</b><span>' + esc(value) + (extra ? ' · ' + esc(extra) : '') + '</span></div>';
  }

  /* =====================================================================
     게임
     ===================================================================== */
  /* 게임 고르기 — 2026-12-03 파스텔 세이지그린 개편.
     사용자가 보낸 참고 화면(영단어 게임 8종 카드 그리드)처럼 게임마다 파스텔 카드 하나 + 미리보기 그림 +
     PLAY! 버튼으로 보여 준다. 카드마다 포인트 색은 1가지뿐이고, 바탕은 흰색·미스트 화이트로 정갈하게. */
  /* 2026-12-03 — 게임 이름·색·아이콘을 games.js 레지스트리에서 가져온다.
     그래야 게임을 하나 더할 때 메뉴·끝판왕 목록을 두 곳에서 고치지 않는다. */
  function gameMeta(t) {
    var m = (window.KorGames && window.KorGames.metaOf) ? window.KorGames.metaOf(t) : null;
    return m || { type: t, tone: 'sage', ico: '🎮', name: '게임', desc: '' };
  }
  /* 단원에서 바로 놀 수 있는 게임 목록 — games.js 레지스트리 순서 그대로 */
  function gameList(u) {
    if (window.KorGames && window.KorGames.gamesFor) return window.KorGames.gamesFor(u || {});
    return ['match', 'sprint', 'balloon', 'memory', 'hangman', 'tictactoe'];
  }
  /* 카드 안 미리보기 — 그림 대신 CSS 모양으로 가볍게 그린다(폰에서도 선명) */
  function gameArt(t) {
    if (t === 'memory') return '<span class="ga ga-mem"><i>?</i><i class="on">?</i><i>?</i><i>?</i><i>?</i><i>?</i></span>';
    if (t === 'hangman') return '<span class="ga ga-hang"><em>▢ ▢ ▢</em><u><i></i><i></i><i></i><i></i><i></i><i></i></u></span>';
    if (t === 'tictactoe') return '<span class="ga ga-ttt"><i>⭕</i><i></i><i>❌</i><i></i><i>⭕</i><i></i><i></i><i>❌</i><i></i></span>';
    if (t === 'match') return '<span class="ga ga-tiles"><i></i><i></i><i></i><i></i></span>';
    if (t === 'sprint') return '<span class="ga ga-chip"><i></i><i></i><i></i><i></i><i></i><i></i></span>';
    if (t === 'timeline') return '<span class="ga ga-bars"><i></i><i></i><i></i><i></i></span>';
    return '<span class="ga ga-balloon"><i></i><i></i><i></i></span>';
  }
  function gameCardHtml(type, u, compact) {
    var m = gameMeta(type);
    var best = window.KorGames.bestOf(u.id + ':' + type);
    return '<button type="button" class="gm-card tone-' + m.tone + (compact ? ' compact' : '') + '" data-game="' + type + '">' +
      '<span class="gm-band"><span class="gm-ico" aria-hidden="true">' + m.ico + '</span><b>' + esc(m.name) + '</b></span>' +
      (compact ? '' : '<span class="gm-art" aria-hidden="true">' + gameArt(type) + '</span>') +
      '<span class="gm-desc">' + esc(m.desc) + '</span>' +
      '<span class="gm-play">PLAY!</span>' +
      '<span class="gm-best">' + (best > 0 ? '최고 ' + best + '점' : '첫 도전!') + '</span></button>';
  }

  /* 게임 화면 아래 코카 한마디 — 폰에서 남는 아래 공간을 코카로 채운다 */
  function gameFoot(tip) {
    return '<div class="game-foot">' + kokaImg('gf-koka') + '<span>' + esc(tip) + '</span></div>';
  }

  function openGameMenu(u) {
    if (!u) return;
    /* 들어온 화면을 기억 — 홈(단원 카드 🎮)에서 왔으면 홈으로, 학습 중이면 학습 화면으로 돌아간다 */
    if (view === 'lesson') gameFrom = 'lesson';
    else if (view === 'home') gameFrom = 'home';
    clearSolo();                     /* 모음으로 나오면 2판 진행은 끝난 것으로 본다 */
    if (finale && finale.done) clearFinale();
    /* 🔒 배정 진도 잠금 — 5단계를 마치기 전에는 게임을 열지 않는다(선생님 인증으로만) */
    if (lockedMode() && !gameAllowed(u)) {
      openTeacherModal('게임은 그 단원의 5단계를 마친 뒤에 열려요. 선생님 비밀번호를 넣으면 지금도 열 수 있어요.');
      return;
    }
    stopGameTimer();
    gameMenuShown = true;          /* 게임 모음 화면 — 여기서 '나가기'를 누르면 홈으로 */
    unit = u;
    var s = subjectOf(u.subject);
    var list = gameList(u);
    setView('game');
    setGamePlaying(false);
    if ($('gameBack')) $('gameBack').innerHTML = '<span class="ico">←</span><span class="fsl"> 나가기</span>';
    $('gameTitle').textContent = u.title + ' · 게임';
    $('gameSub').textContent = '오늘 배운 내용으로 ' + list.length + '가지 중 골라요';
    $('gameMark').textContent = '🎮';
    setAccent(s);
    $('gameBody').innerHTML = '<div class="game-menu">' +
      '<div class="gm-head"><img src="' + KOKA_SRC + '" alt="" aria-hidden="true">' +
        '<div class="gm-t"><b>' + esc(u.title) + '</b>' +
        '<span>' + esc(s.name) + ' 놀이터 · 오늘 배운 ' + list.length + '가지 게임</span></div></div>' +
      '<div class="gm-grid">' + list.map(function (t) { return gameCardHtml(t, u); }).join('') + '</div>' +
      finaleCardHtml(u) +
      '</div>';
    $('gameBody').querySelectorAll('[data-game]').forEach(function (n) {
      n.addEventListener('click', function () { beginSolo(n.getAttribute('data-game'), u); });
    });
    var fb = $('gameBody').querySelector('[data-finale]');
    if (fb) fb.addEventListener('click', function () { startFinale(u); });
    if ($('gameScore')) $('gameScore').hidden = true;      /* 고르는 화면에는 점수 칩을 감춘다 */
  }

  /* =====================================================================
     👑 국어 끝판왕 — 등록된 게임을 1번부터 끝까지 연속 플레이 (2026-12-03)
     · 스테이지 목록은 games.js 레지스트리에서 자동으로 온다(finaleStages) — 게임을 더하면 자동 삽입
     · 스테이지마다 1,000점 만점(정확도 700 · 속도 200 · 콤보 100)으로 정규화해 총점을 낸다
     · 각 스테이지가 끝나면 점수 요약을 잓간 보여 주고 바로 다음 스테이지로
     · 마지막에 총점·클리어 스테이지·소요 시간을 단원별 랭킹(localStorage)에 남긴다
     ===================================================================== */
  var FINALE_SUMMARY_MS = 1800;
  function comma(n) {
    var s = String(Math.round(Number(n) || 0)), out = '', i;
    for (i = 0; i < s.length; i++) {
      if (i && (s.length - i) % 3 === 0) out += ',';
      out += s.charAt(i);
    }
    return out;
  }
  function finaleStages(u) {
    if (window.KorGames && window.KorGames.finaleStages) return window.KorGames.finaleStages(u || {});
    return gameList(u || {});
  }
  function finaleCardHtml(u) {
    var list = finaleStages(u);
    var sid = sessionStudent() ? sessionStudent().id : '';
    var mine = (window.KorGames && window.KorGames.rankMine) ? window.KorGames.rankMine(u.id, sid) : null;
    return '<button type="button" class="gm-finale" data-finale="1">' +
      '<span class="gf-ico" aria-hidden="true">👑</span>' +
      '<span class="gf-t"><b>👑 국어 끝판왕</b><i>' + list.length + '개 스테이지 연속 돌파 · ' + comma(list.length * 1000) + '점 만점</i></span>' +
      '<span class="gf-go">' + (mine ? '내 최고 ' + comma(mine.total) : '도전!') + '</span></button>';
  }
  function finaleActive() { return !!(finale && !finale.done); }
  function finaleStageActive(type) { return !!(finale && !finale.done && gameType === type); }

  /* =====================================================================
     🔁 개별 게임 2판 — 2026-12-03 사용자 지정
     "개별 게임을 선택해 시작하면 1판으로 끝나지 않고 2판 이어서 플레이"
     · 1판이 끝나면 잠깐(1.8초) 요약을 보여 주고 2판을 자동으로 시작한다(바로 시작 버튼도 있음).
     · 2판까지 끝나면 게임 결과 화면 아래에 두 판 점수·합계·평균(1,000점 환산)을 붙인다.
     · 👑 끝판왕은 레지스트리 게임을 각 1판씩 도는 판이라 이 흐름을 타지 않는다.
     ===================================================================== */
  /* 2026-12-04 사용자 지정 — "개별 게임은 총 2분(120초). 2분씩 2판이 아니다"
     → 개별 게임은 한 판(120초)만 한다. (끝판왕은 스테이지마다 60초) */
  var SOLO_ROUNDS = 1;
  var FINALE_STAGE_SEC = 60;   /* 기본값 — 선생님이 게임 설정에서 바꾸면 그 값(finaleLimit)을 쓴다 */
  var SOLO_SUMMARY_MS = 1800;
  function clearSolo() {
    if (soloTimerId && window.clearTimeout) window.clearTimeout(soloTimerId);
    soloTimerId = null;
    solo = null;
  }
  /* 게임 모음 카드·「한 번 더」에서 시작 — 2판짜리 새 판을 연다 */
  function beginSolo(type, u) {
    clearSolo();
    solo = { type: type, unit: u, rounds: [], startedAt: Date.now(), done: false, blotted: false, prev: null };
    startGame(type, u);
  }
  function soloOf(type) { return (solo && solo.type === type) ? solo : null; }
  /* 1판 · 2판이 끝나는 순간 — 그 판의 점수를 모은다.
     true 를 돌려주면 게임 자체 결과 화면 대신 1판 요약을 그린다. */
  function soloRoundGate(type, g, reason) {
    var s = soloOf(type);
    if (!s || finaleActive()) return false;
    if (s.rounds.length >= SOLO_ROUNDS) return false;      /* 이미 두 판을 다 셌다 */
    finishEngine(type, g, reason);                          /* 엔진을 먼저 마감해 지표를 확정 */
    var sc = window.KorGames.stageResult(type, g);
    sc.raw = Math.max(0, Math.round(Number(g && g.score ? g.score() : 0) || 0));
    s.rounds.push(sc);
    if (s.rounds.length < SOLO_ROUNDS) { renderSoloSummary(s, sc); return true; }
    s.done = true;
    return false;      /* 2판은 게임 자체 결과 화면 + bindGameEnd 가 두 판 합계를 덧붙인다 */
  }
  function renderSoloSummary(s, sc) {
    stopGameTimer();
    var body = $('gameBody');
    if (!body) return;
    var done = s.rounds.length, n = SOLO_ROUNDS;
    if ($('gameScore')) { $('gameScore').hidden = false; $('gameScore').textContent = comma(sc.raw) + '점'; }
    body.innerHTML = '<div class="card pad center solo-sum">' +
      '<div class="ss-top"><span class="ss-round">' + done + ' / ' + n + '판</span>' +
        '<span class="ss-name">' + esc(sc.name || gameMeta(s.type).name) + '</span></div>' +
      '<div class="ss-big">' + comma(sc.raw) + '<i>점</i></div>' +
      '<p class="ss-norm">1,000점 환산 <b>' + sc.total + '</b>점 · ' + (sc.cleared ? '✅ 클리어' : '아쉬움') + '</p>' +
      '<p class="small muted">잠깐! 이어서 ' + (done + 1) + '판이 시작돼요</p>' +
      '<button type="button" class="btn primary block" data-solonext="1">' + (done + 1) + '판 바로 시작 ▶</button></div>';
    body.querySelectorAll('[data-solonext]').forEach(function (b) {
      b.addEventListener('click', function () { soloNextRound(); });
    });
    if (soloTimerId && window.clearTimeout) window.clearTimeout(soloTimerId);
    if (window.setTimeout) soloTimerId = window.setTimeout(soloNextRound, SOLO_SUMMARY_MS);
  }
  function soloNextRound() {
    if (soloTimerId && window.clearTimeout) window.clearTimeout(soloTimerId);
    soloTimerId = null;
    if (!solo || solo.done) return;
    /* 2판은 1판과 같은 순서로 나오지 않게 — 1판 순서 키를 넘겨 새로 섞는다 */
    startGame(solo.type, solo.unit, solo.prev ? { prev: solo.prev } : null);
  }
  /* 2판까지 끝났을 때 결과 화면 아래에 붙는 두 판 요약 */
  function soloBlockHtml(s) {
    var a = s.rounds[0] || {}, b2 = s.rounds[1] || {};
    var sum = (a.raw || 0) + (b2.raw || 0);
    var avg = Math.round(((a.total || 0) + (b2.total || 0)) / 2);
    function row(lab, r) {
      return '<div class="st-row"><span>' + lab + '</span><b>' + comma(r.raw || 0) + '점</b>' +
        '<i>1,000점 환산 ' + (r.total || 0) + '</i></div>';
    }
    return '<div class="card pad solo-two">' +
      '<div class="st-h">🔁 ' + SOLO_ROUNDS + '판 결과</div>' +
      row('1판', a) + row('2판', b2) +
      '<div class="st-sum">합계 <b>' + comma(sum) + '점</b> · 평균 환산 <b>' + avg + '점</b> / 1,000</div></div>';
  }
  function startFinale(u) {
    if (!u) return;
    if (lockedMode() && !gameAllowed(u)) {
      openTeacherModal('끝판왕은 그 단원의 5단계를 마친 뒤에 열려요. 선생님 비밀번호를 넣으면 지금도 열 수 있어요.');
      return;
    }
    var stages = finaleStages(u);
    if (stages.length < 2) { toast('끝판왕을 열려면 게임이 두 가지 이상 필요해요.', 'no'); return; }
    clearFinale();
    clearSolo();                      /* 끝판왕은 게임마다 1판씩 — 개별 2판 진행과 섞지 않는다 */
    finale = { unit: u, stages: stages, idx: 0, results: [], startedAt: Date.now(), done: false };
    startGame(stages[0], u);
    finaleHeader();
    toast('👑 국어 끝판왕 시작! ' + stages.length + '개 스테이지를 연속으로 통과해요.', 'ok');
  }
  function clearFinale() {
    if (finaleTimerId && window.clearTimeout) window.clearTimeout(finaleTimerId);
    finaleTimerId = null;
    finale = null;
  }
  function finaleHeader() {
    if (!finale) return;
    var i = Math.min(finale.idx, finale.stages.length - 1) + 1;
    if ($('gameTitle')) $('gameTitle').textContent = '👑 국어 끝판왕 ' + i + '/' + finale.stages.length;
    if ($('gameSub')) $('gameSub').textContent = finale.unit ? finale.unit.title : '';
    if ($('gameMark')) $('gameMark').textContent = '👑';
  }
  /* 게임마다 끝내는 방식이 달라 한 곳에 모은다(이미 끝난 엔진은 그대로 둔다) */
  function finishEngine(type, g, reason) {
    if (!g) return;
    try {
      if (type === 'timeline') { if (reason === 'time' && !g.isDone()) g.timeout(); return; }
      if (type === 'memory') { if (reason === 'time' && !g.isDone()) g.timeout(); else if (!g.isDone()) g.finish('clear'); return; }
      if (type === 'tictactoe') return;              /* 엔진이 수를 둘 때 이미 판정 */
      if (g.finish && !g.isDone()) g.finish(reason || 'clear');
    } catch (e) {}
  }
  function finaleStageEnd(type, g, reason) {
    if (!finale || finale.done) return;
    finishEngine(type, g, reason);
    var sc = window.KorGames.stageResult(type, g);
    finale.results.push(sc);
    renderFinaleSummary();
  }
  /* 시작할 수 없는 스테이지 — 0점으로 건너뛴다 */
  function finaleSkipStage() {
    if (!finale || finale.done) return;
    var t = finale.stages[finale.idx];
    var m = gameMeta(t);
    finale.results.push({ type: t, name: m.name, accuracy: 0, speed: 0, combo: 0, total: 0, cleared: false, skipped: true });
    renderFinaleSummary();
  }
  function fsBar(label, got, full) {
    var pct = full ? Math.max(0, Math.min(100, (got / full) * 100)) : 0;
    return '<div class="fs-row"><span class="fs-lb">' + label + '</span>' +
      '<span class="fs-bar"><i style="width:' + pct.toFixed(1) + '%"></i></span>' +
      '<span class="fs-num">' + got + '<i>/' + full + '</i></span></div>';
  }
  function renderFinaleSummary() {
    if (!finale) return;
    stopGameTimer();
    var body = $('gameBody');
    if (!body) return;
    var n = finale.stages.length, done = finale.results.length;
    var sc = finale.results[done - 1] || { name: '게임', accuracy: 0, speed: 0, combo: 0, total: 0 };
    var sum = 0;
    finale.results.forEach(function (r) { sum += r.total; });
    if ($('gameScore')) { $('gameScore').hidden = false; $('gameScore').textContent = sum + '점'; }
    body.innerHTML = '<div class="card pad center finale-sum">' +
      '<div class="fs-head"><span class="fs-no">스테이지 ' + done + ' / ' + n + '</span>' +
        '<span class="fs-name">' + esc(sc.name) + '</span></div>' +
      '<div class="fs-big">' + comma(sc.total) + '<i> / 1,000</i></div>' +
      fsBar('정확도', sc.accuracy, 700) + fsBar('속도', sc.speed, 200) + fsBar('콤보', sc.combo, 100) +
      '<p class="fs-note">' + (sc.cleared ? '✅ 클리어!' : '아쉬워요 — 다음 스테이지로 넘어가요') +
        ' · 지금까지 <b>' + comma(sum) + '점</b></p>' +
      '<button type="button" class="btn primary block" data-fnext="1">' +
        (done >= n ? '🏁 결과 보기' : '다음 스테이지 ▶') + '</button></div>';
    body.querySelectorAll('[data-fnext]').forEach(function (b) {
      b.addEventListener('click', function () { finaleNext(); });
    });
    if (finaleTimerId && window.clearTimeout) window.clearTimeout(finaleTimerId);
    if (window.setTimeout) finaleTimerId = window.setTimeout(finaleNext, FINALE_SUMMARY_MS);
  }
  function finaleNext() {
    if (finaleTimerId && window.clearTimeout) window.clearTimeout(finaleTimerId);
    finaleTimerId = null;
    if (!finale || finale.done) return;
    if (finale.results.length >= finale.stages.length) { finaleFinish('done'); return; }
    finale.idx = finale.results.length;
    var t = finale.stages[finale.idx];
    startGame(t, finale.unit);
    finaleHeader();
  }
  function syncRankRemote(unitId, entry) {
    if (preview || !Store.statePut || !entry) return;
    try { Store.statePut('student', 'rank:' + unitId, entry); } catch (e) {}
  }
  /* 끝판왕 한 판의 기록(총점·클리어 스테이지·소요 시간)을 랭킹에 남긴다 */
  function finaleRecord(quiet) {
    var u = finale.unit, n = finale.stages.length;
    var total = 0, cleared = 0;
    finale.results.forEach(function (r) { total += r.total; if (r.cleared) cleared += 1; });
    var seconds = Math.max(0, Math.round((Date.now() - finale.startedAt) / 1000));
    var st = sessionStudent();
    var entry = { sid: st ? String(st.id) : 'anon', name: st ? st.name : '학생',
                  total: total, cleared: cleared, stages: n, seconds: seconds, at: new Date().toISOString() };
    var saved = null;
    try { saved = window.KorGames.rankSave(u.id, entry); } catch (e) {}
    syncRankRemote(u.id, saved || entry);
    if (!quiet && !preview && st) {
      Store.submitAttempt(u.id, { item_id: u.id + '-finale', kind: 'game', fmt: 'finale',
        is_correct: cleared === n, answer_value: String(total), seconds: seconds });
    }
    return { total: total, max: n * 1000, cleared: cleared, n: n, seconds: seconds };
  }
  function finaleFinish() {
    if (!finale || finale.done) return;
    finale.done = true;
    stopGameTimer();
    var u = finale.unit;
    var r = finaleRecord(false);
    if (!preview) setProg(u.id, { game: true, finale: true });
    renderFinaleResult(r);
  }
  /* 2026-12-03 z7 사용자 지정 — "나가기 할 때 게임 모음으로 나가는 것" — 끝판왕도 예외 없이
     지금까지 점수만 기록하고 **게임 모음 메뉴**로 돌아간다(홈으로 튕기지 않는다). */
  function finaleQuit() {
    var u = finale ? finale.unit : unit;
    var r = { total: 0 };
    if (finale && finale.results.length) { try { r = finaleRecord(true); } catch (e) {} }
    clearFinale();
    clearSolo();
    if (u) openGameMenu(u);
    else { setView('home'); refreshHome(); return; }
    toast(r.total ? '끝판왕을 그만뒀어요. 지금까지 ' + comma(r.total) + '점으로 기록했어요.' : '끝판왕을 그만뒀어요.', 'ok');
  }
  function rankRowsHtml(unitId) {
    var st = sessionStudent();
    var top = (window.KorGames && window.KorGames.rankTop) ? window.KorGames.rankTop(unitId, 5) : [];
    var mine = (window.KorGames && window.KorGames.rankMine) ? window.KorGames.rankMine(unitId, st ? st.id : '') : null;
    var rank = (window.KorGames && window.KorGames.rankRankOf) ? window.KorGames.rankRankOf(unitId, st ? st.id : '') : 0;
    if (!top.length) return '';
    return '<div class="rank-board"><div class="rank-h"><b>🏆 ' + esc(unit ? unit.title : '') + ' 랭킹</b>' +
      (rank ? '<span>내 순위 ' + rank + '위</span>' : '') + '</div>' +
      top.map(function (r, i) {
        var me = mine && r.sid === mine.sid;
        return '<div class="rank-row' + (me ? ' me' : '') + '"><span class="rk">' + (i + 1) + '</span>' +
          '<span class="nm">' + esc(r.name) + '</span>' +
          '<span class="pt">' + comma(r.total) + '점</span>' +
          '<span class="cs">' + r.cleared + '/' + r.stages + ' · ' + U.mmssMin(r.seconds) + '</span></div>';
      }).join('') + '</div>';
  }
  function renderFinaleResult(r) {
    var u = finale.unit;
    var body = $('gameBody');
    if (!body) return;
    if ($('gameScore')) { $('gameScore').hidden = false; $('gameScore').textContent = comma(r.total) + '점'; }
    var stages = finale.results.map(function (sc, i) {
      return '<div class="rank-row' + (sc.cleared ? '' : ' weak') + '"><span class="rk">' + (i + 1) + '</span>' +
        '<span class="nm">' + esc(sc.name) + '</span><span class="pt">' + comma(sc.total) + '</span>' +
        '<span class="cs">' + (sc.cleared ? '클리어' : '아쉬움') + '</span></div>';
    }).join('');
    body.innerHTML = '<div class="card pad center finale-result">' +
      '<div style="font-size:42px;line-height:1">👑</div>' +
      '<h2 style="margin:6px 0">' + comma(r.total) + ' <span class="small muted">/ ' + comma(r.max) + '점</span></h2>' +
      '<p class="muted">클리어 ' + r.cleared + ' / ' + r.n + ' 스테이지 · ' + U.mmssMin(r.seconds) + '</p>' +
      '<div class="finale-rows">' + stages + '</div>' +
      rankRowsHtml(u.id) +
      '<div class="row" style="justify-content:center;margin-top:16px;gap:8px;flex-wrap:wrap">' +
      '<button class="btn primary" data-fagain="1">한 판 더</button>' +
      '<button class="btn" data-g="menu">게임 목록</button><button class="btn" data-g="home">학습 목록</button></div></div>';
    body.querySelectorAll('[data-fagain]').forEach(function (b) {
      b.addEventListener('click', function () { var uu = finale ? finale.unit : unit; clearFinale(); startFinale(uu); });
    });
    bindGameEnd(body);
  }

  /* ✕ / ← 나가기 — 2026-12-03 z7 사용자 지정: "나가기하면 그 직전화면으로".
     · 게임 플레이·결과 화면 → 게임 모음 메뉴
     · 게임 모음 → 그 모음에 들어온 직전 화면(단원 학습 또는 홈)
     · 끝판왕 중 → 지금까지 점수를 기록하고 게임 모음으로 */
  function leaveGame() {
    stopGameTimer();
    if (finale && !finale.done) { return finaleQuit(); }
    if (gameMenuShown || !unit) {
      clearFinale(); clearSolo();
      if (gameFrom === 'lesson' && engine && unit) return backToLesson();
      setView('home'); refreshHome(); return;
    }
    openGameMenu(unit);
  }

  /* 게임 모음에서 ← 나가기 — 들어왔던 단원 학습 화면으로(풀던 단계 그대로) */
  function backToLesson() {
    if (!engine || !unit) { setView('home'); refreshHome(); return; }
    cancelWaitNext();
    gameMenuShown = false;
    setView('lesson');
    if ($('lessonTitle')) $('lessonTitle').textContent = unit.title;
    if ($('lessonSub')) $('lessonSub').textContent = unit.label;
    if ($('lessonMark')) $('lessonMark').textContent = subjectOf(unit.subject).mark;
    setAccent(subjectOf(unit.subject));
    render();                       /* 엔진 상태(단계·문항)는 그대로 — 이어서 푼다 */
    scrollLessonTop();
  }

  /* 🏠 — 어디서든(게임·끝판왕·게임 모음·대백과) 홈으로. 학습 중에는 ← 목록과 같은 잠금 규칙을 따른다. */
  function goHomeNow() {
    if (view === 'lesson') { return tryList(); }        /* 학습 중 잠금·스냅샷 저장 규칙 그대로 */
    stopGameTimer();
    if (finale && !finale.done) { try { if (finale.results.length) finaleRecord(true); } catch (e) {} }
    clearFinale(); clearSolo();
    gameMenuShown = false;
    setView('home'); refreshHome();
  }

  function stopGameTimer() {
    if (gameTimer && window.clearInterval) window.clearInterval(gameTimer);
    gameTimer = null;
    stopGClock();
    if (sprintAdvanceId && window.clearTimeout) window.clearTimeout(sprintAdvanceId);
    sprintAdvanceId = null;
    if (matchTimerId && window.clearTimeout) window.clearTimeout(matchTimerId);
    matchTimerId = null;
    stopBalloonLoop();
    if (balloonAdvanceId && window.clearTimeout) window.clearTimeout(balloonAdvanceId);
    balloonAdvanceId = null;
    if (memoryTimerId && window.clearTimeout) window.clearTimeout(memoryTimerId);
    memoryTimerId = null;
    if (hangTimerId && window.clearTimeout) window.clearTimeout(hangTimerId);
    hangTimerId = null;
    if (tttTimerId && window.clearTimeout) window.clearTimeout(tttTimerId);
    tttTimerId = null;
    if (tlNextId && window.clearTimeout) window.clearTimeout(tlNextId);
    tlNextId = null;
    if (tlPreviewId && window.clearTimeout) window.clearTimeout(tlPreviewId);
    tlPreviewId = null;
    if (tlPrevStop) { tlPrevStop(); tlPrevStop = null; }
    memoryLock = false; memoryWrong = null;
    hangLock = false; hangFb = null; hangReveal = false; hangShake = -1;
    hangMsg = ''; hangEat = false; hangEatCount = 0;
    if (hangEatId && window.clearTimeout) window.clearTimeout(hangEatId);
    hangEatId = null;
    tttFb = null;
  }

  /* =====================================================================
     게임 공통 0.01초 제한시간 (2026-12-03 사용자 지정)
     "모든 게임에 시간제한 타이머(라벨 없이 0.01초 단위, 마감 가까워지면 강렬한 파스텔 핑크
      #FF4D8D로 반짝반짝·두근두근 맥박)를 적용하고, 시간 오버 시 해당 문항/판은 오답(실패)으로 처리."
     · left 는 초 정수, startAt 부터 흐른 시간을 빼 0.01초까지 줄어드는 숫자로 보여 준다
       (학습 화면 문제 타이머와 같은 방식 — 1초 칸이 바뀌어도 숫자가 끊기지 않는다).
     · 화면의 모든 [data-gclk] 요소에 같은 숫자를 그린다 — 게임마다 자기 자리에 타이머를 둔다.
     · 0 이 되면 그 게임의 onTimeout()을 딱 한 번 부른다(그 문항·판은 오답/실패).
     ===================================================================== */
  /* 2026-12-06 사용자 지시 — "읽는 글자수에 따라 시간 조절".
     다음 판이 깔리면 그 판 6쌍의 글자를 읽는 시간(games.js 가 계산한 boardExtra)만큼 시계에 더한다. */
  function gClockAdd(sec) {
    sec = Math.max(0, Number(sec) || 0);
    if (!sec || !gclk.active) return 0;
    gclk.left = gClockLeft() + sec;
    gclk.limit = (gclk.limit || 0) + sec;
    gclk.startAt = Date.now();
    paintGClock();
    return gclk.left;
  }
  function gClockLeft() {
    if (!gclk.active) return 0;
    var passed = gclk.startAt ? Math.max(0, Math.min(0.999, (Date.now() - gclk.startAt) / 1000)) : 0;
    return Math.max(0, gclk.left - passed);
  }
  function gClockText() {
    var s = gClockLeft();
    if (s < 0.005) s = 0;
    var out;
    if (s >= 60 || gclk.limit >= 60) {
      var m = Math.floor(s / 60), sec = Math.round((s - m * 60) * 100) / 100;
      if (sec >= 60) { sec = 0; m += 1; }              /* 1:60.00 으로 보이지 않게 */
      out = m + ':' + (sec < 10 ? '0' : '') + sec.toFixed(2);
    } else {
      out = s.toFixed(2);
    }
    return (gclk.label ? gclk.label + ' ' : '') + out;
  }
  function gClockLevel() {
    if (!gclk.active) return '';
    var s = gClockLeft();
    var ratio = gclk.limit ? s / gclk.limit : 1;
    if (ratio <= 0.25 || s <= 3) return 'danger';
    if (ratio <= 0.5 || s <= 6) return 'warn';
    return '';
  }
  function clockChip(extra, id) {
    var lvl = gClockLevel();
    var cls = 'gclock' + (extra ? ' ' + extra : '');
    return '<span class="' + cls + (lvl ? ' ' + lvl : '') + '"' + (id ? ' id="' + id + '"' : '') +
      ' data-gclk="' + cls + '">' + esc(gClockText()) + '</span>';
  }
  function paintGClock() {
    var txt = gClockText(), lvl = gClockLevel();
    if (document.querySelectorAll) {
      var nodes = document.querySelectorAll('[data-gclk]');
      for (var i = 0; i < nodes.length; i++) {
        var base = nodes[i].getAttribute('data-gclk') || 'gclock';
        nodes[i].textContent = txt;
        nodes[i].className = base + (lvl ? ' ' + lvl : '');
      }
      var bars = document.querySelectorAll('[data-gbar]');
      var pct = gclk.limit ? Math.max(0, Math.min(100, (gClockLeft() / gclk.limit) * 100)) : 0;
      for (var j = 0; j < bars.length; j++) bars[j].style.width = pct.toFixed(1) + '%';
    }
  }
  function ensureGClock() {
    if (!gTickId && window.setInterval) {
      gTickId = repeat(function () {
        if (gclk.active && !gclk.paused && view === 'game') gClockTick(1);
      }, 1000);
    }
    if (!gPaintId && window.setInterval) {
      /* 0.01초까지 흐르는 숫자 — 40ms 마다 다시 그린다 */
      gPaintId = repeat(function () { if (gclk.active && view === 'game') paintGClock(); }, 40);
    }
  }
  function startGClock(limit, onTimeout, label, kind) {
    gclk.limit = Math.max(0, Number(limit) || 0);
    gclk.left = gclk.limit;
    gclk.active = gclk.limit > 0;
    gclk.paused = false;
    gclk.startAt = Date.now();
    gclk.label = label || '';
    gclk.kind = kind || gameType || '';
    gclk.firing = false;
    gclk.onTimeout = onTimeout || null;
    paintGClock();
    ensureGClock();
    return gclk.left;
  }
  function stopGClock() {
    gclk.active = false; gclk.paused = false;
    gclk.label = ''; gclk.onTimeout = null; gclk.firing = false;
    /* 마지막 숫자는 화면에 남겨 둔다 — 채점 표시 동안 0.00으로 튀지 않게. 다음 판은 startGClock이 새로 건다. */
    paintGClock();
  }
  /* 채점 표시·애니메이션 동안 시간을 멈춘다(그 사이 시간이 흐르지 않게) */
  function gClockPause(on) {
    if (!gclk.active) { gclk.paused = !!on; return; }
    if (on) {
      if (!gclk.paused) gclk.left = gClockLeft();
      gclk.startAt = 0; gclk.paused = true;
    } else {
      gclk.startAt = Date.now(); gclk.paused = false;
    }
  }
  /* 테스트·화면 타이머가 부르는 1초(또는 임의 초) 감소 */
  function gClockTick(by) {
    if (!gclk.active) return 0;
    if (!gclk.paused) {
      gclk.left = Math.max(0, gclk.left - (Number(by) || 1));
      gclk.startAt = Date.now();
    }
    paintGClock();
    if (gclk.left === 0) gClockFire();
    return gclk.left;
  }
  function gClockFire() {
    if (!gclk.active || gclk.firing) return;
    gclk.firing = true;
    gclk.active = false; gclk.left = 0;
    paintGClock();
    var fn = gclk.onTimeout;
    if (fn) fn();
    gclk.firing = false;
  }

  /* 짧은 성공·오답 효과음 — Web Audio 가 없거나 막혀도 게임은 그대로 돌아간다 */
  function beep(ok) {
    try {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      if (!audioCtx) audioCtx = new AC();
      if (audioCtx.state === 'suspended' && audioCtx.resume) audioCtx.resume();
      var o = audioCtx.createOscillator(), g = audioCtx.createGain();
      o.type = 'sine';
      o.frequency.value = ok ? 880 : 220;
      var t = audioCtx.currentTime;
      g.gain.setValueAtTime(0.05, t);
      g.gain.exponentialRampToValueAtTime(0.001, t + (ok ? 0.12 : 0.18));
      o.connect(g); g.connect(audioCtx.destination);
      o.start(t); o.stop(t + (ok ? 0.14 : 0.2));
    } catch (e) {}
  }

  /* ==========================================================================
     🎮 3D 파스텔 연출 (2026-12-16 원장님 #86175 · #86180)
     정답·콤보·판 클리어·결과 화면의 파티클·점수 팝업·축하 리본은 js/gamefx.js 가 맡는다.
     화면 코드는 fx('ok', 점수, 콤보) 처럼 한 줄만 부르고, 연출이 없거나 줄어든 움직임이면
     gamefx 쪽에서 조용히 넘어간다(게임 진행·점수 계산에는 아무 영향이 없다).
     ========================================================================== */
  function fx(how) {
    var F = window.GameFX;
    if (!F || !F[how]) return;
    try { F[how].apply(F, Array.prototype.slice.call(arguments, 1)); } catch (e) {}
  }

  /* opts.prev — 개별 게임 2판째에 1판 순서 키를 넘겨 같은 순서가 나오지 않게 한다(games.js roundPick) */
  /* 👑 끝판왕 스테이지 제한시간 — 게임 설정(finaleLimit)이 있으면 그 값(2026-12-05) */
  function finaleStageSec() {
    var G = window.KorGames;
    try {
      if (G && G.gameSettings) return Number(G.gameSettings().finaleLimit) || FINALE_STAGE_SEC;
    } catch (e) {}
    return FINALE_STAGE_SEC;
  }

  function startGame(type, u, opts) {
    if (finale && finale.done) clearFinale();
    stopGameTimer();
    gameMicStop();               /* 2026-12-26 — 새 게임을 시작하면 앞 게임의 단답 마이크는 멈춘다 */
    applyCustomGames();          /* 선생님이 바꾼 게임 설정을 게임을 열 때마다 다시 적용(2026-12-05) */
    var gopt = (opts && opts.prev && opts.prev.length) ? { prev: opts.prev } : {};
    /* 👑 끝판왕 스테이지 — 게임마다 60초로 줄인다(7게임을 도는 구조) */
    if (finale && !finale.done) gopt.limit = finaleStageSec();
    unit = u;
    gameType = type;
    gameMenuShown = false;
    setView('game');
    setGamePlaying(true);
    /* 슬림 1줄 헤더 — [← 게임목록] 게임 이름 점수 [⛶] 만 남긴다(2026-12-03 사용자 지시) */
    var gname = gameMeta(type).name || '게임';
    if ($('gameBack')) $('gameBack').innerHTML = '<span class="ico">←</span><span class="fsl"> 게임목록</span>';
    if ($('gameTitle')) $('gameTitle').textContent = gname;
    if ($('gameSub')) $('gameSub').textContent = u.title;   /* 좁은 화면에서는 숨김 */
    if ($('gameMark')) $('gameMark').textContent = '🎮';
    setAccent(subjectOf(u.subject));
    var body = $('gameBody');
    if ($('gameScore')) $('gameScore').hidden = false;
    if (type === 'match') {
      game = window.KorGames.match(u, gopt);
      if (!game) return gameFail('이 단원에는 짝이 없어요.');
      matchLock = false;
      matchFlash = null;
      renderMatch(body);
      startGClock(game.limit, function () { finishMatchUI('time'); }, '', 'match');
    } else if (type === 'timeline') {
      game = window.KorGames.timeline(u, gopt);
      if (!game) return gameFail('이 단원에는 연표가 없어요.');
      renderTimeline(body);
      startGClock(game.limit, timelineTimeout, '', 'timeline');      /* 전체 2분 */
    } else if (type === 'balloon') {
      game = window.KorGames.balloon(u, gopt);
      if (!game) return gameFail('이 단원에는 풍선 문제가 없어요.');
      balloonLock = false;
      balloonPoppedId = null;
      renderBalloon(body);
      startBalloonLoop();
      startGClock(game.state.limit, function () { finishBalloonUI('time'); }, '', 'balloon');   /* 전체 2분 */
    } else if (type === 'memory') {
      game = window.KorGames.memory(u, gopt);
      if (!game) return gameFail('이 단원에는 짝지을 카드가 모자라요.');
      memoryLock = false; memoryWrong = null;
      renderMemory(body);
      /* 시작하면 20초 외우기 → 그 뒤 본 게임 2분(세트는 제한시간 안에서 계속) */
      startGClock(game.previewLimit, memoryPreviewDone, '', 'memory');
    } else if (type === 'hangman') {
      game = window.KorGames.hangman(u, gopt);
      if (!game) return gameFail('이 단원에는 행맨 단어가 모자라요.');
      hangLock = false; hangFb = null; hangReveal = false; hangShake = -1;
      hangMsg = ''; hangEat = false; hangEatCount = 0;
      renderHangman(body);
      startGClock(game.limit, hangmanTimeout, '', 'hangman');        /* 전체 2분 */
    } else if (type === 'tictactoe') {
      game = window.KorGames.tictactoe(u, gopt);
      if (!game) return gameFail('이 단원에는 칸 문제가 모자라요.');
      tttFb = null;
      renderTtt(body);
      startGClock(game.limit, tttTimeout, '', 'tictactoe');          /* 전체 2분 — 칸마다 새로 걸지 않는다 */
    } else {
      game = window.KorGames.sprint(u, gopt);
      if (!game) return gameFail('이 단원에는 스피드 문항이 없어요.');
      sprintLock = false;
      sprintFb = null;
      renderSprint(body);
      startGClock(game.state.limit, finishSprintUI, '', 'sprint');   /* 전체 2분 */
    }
    $('gameScore').textContent = game ? (game.score ? game.score() : 0) + '점' : '0점';
    /* 🔁 2판째 순서 섞기 — 이번 판의 순서를 기억해 두었다가 다음 판(2판)에 넘긴다 */
    var soloNow = soloOf(type);
    if (soloNow && game && window.KorGames.orderKeys) {
      try { soloNow.prev = window.KorGames.orderKeys(type, game); } catch (e) { soloNow.prev = null; }
    }
  }

  /* 게임을 시작할 수 없을 때 — 끝판왕 중이면 그 스테이지만 0점으로 건너뛰고, 아니면 모음으로 돌아간다 */
  function gameFail(msg) {
    if (finale && !finale.done) { toast(msg, 'no'); return finaleSkipStage(); }
    toast(msg, 'no');
    openGameMenu(unit);
    return null;
  }

  /* =====================================================================
     ⚡ 짝짓기 게임 (2026-12-05 6쌍 확장)
     사용자 지정 — "한 판에 왼쪽 ↔ 오른쪽이 모두 1:1 짝이 되게. 왼쪽과 오른쪽을
     차례로 클릭하면 실제 선(SVG)이 이어지게. 잘못 짝지으면 감점과 잠깐 빨간 흔들림만 하고
     그 판을 포기하지 않고 여러 번 다시 시도. 짝을 다 맞추면 즉시 다음 판이 생겨,
     제한 시간(90초) 안에 빨리 맞출수록 더 많은 판을 깨워 점수가 더 올라간다."
     2026-12-05 사용자 지시 — "짝짓기게임은 4대4 보다 더 늘리면 좋겠다 5대5나 6대6"
     → 한 판을 좌 6 ↔ 우 6 = 12장으로. 카드가 1.5배가 되어 제한시간도 60초 → 90초(한 쌍 15초).
     · 타이머는 공통 0.01초 시계(.gclock) — 막판에는 파스텔 핑크 맥박(기존 그대로).
     · 맞힌 두 장은 초록으로 남고, 두 장 사이에 초록 선이 그어진다(누를 때마다 다시 그린다).
     ===================================================================== */
  function renderMatch(body) {
    var st = game.state;
    var sel = st.selected || { side: '', idx: -1 };
    function cls(side, idx) {
      var item = (side === 'a' ? st.left : st.right)[idx];
      var c = 'mm';
      if (item && item.matched) c += ' on';
      if (sel.side === side && sel.idx === idx) c += ' pick';
      if (matchFlash) {
        var slot = side === 'a' ? matchFlash.left : matchFlash.right;
        if (slot === idx) c += matchFlash.ok ? ' hit' : ' bad';
      }
      return c;
    }
    function col(side) {
      var arr = side === 'a' ? st.left : st.right, out = '';
      for (var i = 0; i < arr.length; i++) {
        var it = arr[i];
        out += '<button type="button" class="' + cls(side, i) + '" data-mm="' + side + '" data-mi="' + i + '"' +
          ((matchLock || (it && it.matched)) ? ' disabled' : '') + '>' + esc(it ? it.text : '') + '</button>';
      }
      return out;
    }
    var badge = '';
    if (matchFlash && matchFlash.clear) {
      /* 판 클리어 사실은 아래 'N판 클리어 · 6/6짝' 줄이 이미 알려 준다 — 배지는 받은 점수만 크게 */
      badge = '<span class="mz-badge ok">🎉 +' + matchFlash.bonus + '</span>';
    } else if (matchFlash && !matchFlash.ok) {
      badge = '<span class="mz-badge no">😣 짝이 아니에요 −' + matchFlash.penalty + '</span>';
    } else if (matchFlash && matchFlash.ok && matchFlash.combo >= 2) {
      badge = '<span class="mz-badge ok">🔥 ' + matchFlash.combo + '연속 ×' + matchFlash.mult + '</span>';
    } else if (st.combo >= 2) {
      badge = '<span class="combo-badge">🔥 ' + st.combo + '연속 ×' + matchMult(st.combo) + '</span>';
    }
    var left = (st.left || []).length;
    var dots = '';
    for (var d = 0; d < left; d++) dots += '<i class="' + (d < st.boardMatched ? 'on' : '') + '"></i>';
    body.innerHTML = '<div class="game-top"><div><b>🔗 짝짓기 게임 · ' + Math.round(st.limit || game.limit || 90) + '초</b> <span class="best">최고 ' + game.best + '점</span></div>' +
      '<div class="gt-right">' + clockChip('gt-clock', 'matchTimer') + '<div class="game-score" id="gScore">' + game.score() + '점</div></div></div>' +
      '<div class="timerbar"><span class="bar"><i id="matchBar" data-gbar="1" style="width:' +
      Math.max(0, Math.min(100, (gClockLeft() / (gclk.limit || 90)) * 100)).toFixed(1) + '%"></i></span>' +
      badge + '<span class="tiny">' + st.boards + '판 클리어 · <b class="mz-dots">' + dots + '</b>' + st.boardMatched + '/' + left + '쌍' +
      (st.boardExtra ? ' · 📖 ' + st.boardChars + '자 +' + st.boardExtra + '초' : '') + '</span></div>' +
      '<div class="mz-board" id="mzBoard"><svg class="mz-lines" aria-hidden="true"></svg>' +
      '<div class="mz-col">' + col('a') + '</div><div class="mz-col">' + col('b') + '</div></div>';
    if (!matchLock) {
      body.querySelectorAll('[data-mm]').forEach(function (n) {
        n.addEventListener('click', function () { pickMatch(n.getAttribute('data-mm'), Number(n.getAttribute('data-mi'))); });
      });
    }
    mzDrawLines();
    if ($('gameScore')) $('gameScore').textContent = game.score() + '점';
  }

  /* 선 그리기 — 왼쪽 카드 오른쪽 끝에서 오른쪽 카드 왼쪽 끝까지 SVG 선을 긋는다.
     레이아웃을 못 읽는 환경(테스트)에서는 자리 순서로 계산해 선은 그대로 남긴다. */
  function mzDrawLines() {
    var host = document.getElementById ? document.getElementById('mzBoard') : null;
    if (!host || !game || gameType !== 'match') return 0;
    var svg = host.querySelector('.mz-lines');
    if (!svg) return 0;
    var st = game.state, links = st.links || [];
    var hb = host.getBoundingClientRect ? host.getBoundingClientRect() : null;
    var w = (hb && hb.width) || host.offsetWidth || 0;
    var h = (hb && hb.height) || host.offsetHeight || 0;
    var out = '', drawn = 0;
    for (var i = 0; i < links.length; i++) {
      var lk = links[i];
      var le = host.querySelector('[data-mm="a"][data-mi="' + lk.l + '"]');
      var re = host.querySelector('[data-mm="b"][data-mi="' + lk.r + '"]');
      if (!le || !re) continue;
      var lb = le.getBoundingClientRect ? le.getBoundingClientRect() : null;
      var rb = re.getBoundingClientRect ? re.getBoundingClientRect() : null;
      var x1, y1, x2, y2, laid = !!(lb && rb && hb && w > 0 &&
        (lb.right !== rb.right || lb.top !== rb.top || lb.left !== hb.left));
      if (laid) {
        x1 = lb.right - hb.left; y1 = lb.top + lb.height / 2 - hb.top;
        x2 = rb.left - hb.left; y2 = rb.top + rb.height / 2 - hb.top;
      } else {
        x1 = w ? w * 0.30 : 60; x2 = w ? w * 0.36 : 74;
        y1 = ((lk.l + 0.5) / Math.max(1, st.left.length)) * (h || 240);
        y2 = ((lk.r + 0.5) / Math.max(1, st.right.length)) * (h || 240);
      }
      out += '<line class="mz-line' + (lk.n === links.length && matchFlash && matchFlash.ok ? ' new' : '') + '"' +
        ' x1="' + x1.toFixed(1) + '" y1="' + y1.toFixed(1) + '" x2="' + x2.toFixed(1) + '" y2="' + y2.toFixed(1) + '"' +
        ' data-l="' + lk.l + '" data-r="' + lk.r + '" />';
      out += '<circle class="mz-dot" cx="' + x1.toFixed(1) + '" cy="' + y1.toFixed(1) + '" r="3.4" />' +
        '<circle class="mz-dot" cx="' + x2.toFixed(1) + '" cy="' + y2.toFixed(1) + '" r="3.4" />';
      drawn += 1;
    }
    svg.innerHTML = out;
    return drawn;
  }

  /* 연속 콤보 배수 — 1연속 ×1 · 2연속 ×2 · 3연속 ×4 · 4연속부터 ×8(상한) */
  function matchMult(combo) {
    var m = 1;
    for (var i = 1; i < combo && m < 8; i++) m *= 2;
    return Math.min(m, 8);
  }

  function pickMatch(side, idx) {
    if (!game || gameType !== 'match' || matchLock || game.isDone()) return;
    var r = game.pick(side, idx);
    if (r.state === 'pick' || r.state === 'unpick' || r.state === 'none' || r.state === 'taken') {
      renderMatch($('gameBody'));
      return;
    }
    if ($('gameScore')) $('gameScore').textContent = game.score() + '점';
    if (r.state === 'match' || r.state === 'clear') {
      matchFlash = { ok: true, left: r.left, right: r.right, combo: r.combo, mult: r.mult, gain: r.gain,
                     clear: r.state === 'clear', board: r.boards, bonus: r.bonus, speedBonus: r.speedBonus };
      beep(true);
      fx('ok', r.gain, r.combo);
      if (r.state === 'clear') {
        matchLock = true;                       /* 판이 바뀌는 0.9초만 잠근다 */
        renderMatch($('gameBody'));
        fx('boardClear', r.bonus);
        if (window.setTimeout) matchTimerId = window.setTimeout(afterMatch, 900);
        else afterMatch();
        return;
      }
      renderMatch($('gameBody'));               /* 맞힌 선은 그대로 — 바로 다음 짝을 이어 갈 수 있다 */
      return;
    }
    /* 오답 — 빨간 흔들림 + 감점, 그 판은 계속(재시도 무제한). 시간은 멈추지 않는다 */
    matchFlash = { ok: false, left: r.left, right: r.right, penalty: r.penalty };
    beep(false);
    fx('no');
    matchLock = true;
    renderMatch($('gameBody'));
    if (window.setTimeout) matchTimerId = window.setTimeout(clearMatchFlash, 420);
    else clearMatchFlash();
  }
  function clearMatchFlash() {
    matchTimerId = null;
    if (!game || gameType !== 'match') return;
    matchFlash = null; matchLock = false;
    renderMatch($('gameBody'));
  }
  /* 판을 다 이은 뒤 — 다음 판을 깐다(남은 시간이 있으면 계속). 시간이 다 되면 종료 화면 */
  function afterMatch() {
    matchTimerId = null;
    if (!game || gameType !== 'match') return;
    matchFlash = null; matchLock = false;
    var r = game.advance();
    if (game.isDone()) { finishMatchUI('time'); return; }
    var extra = (game.state && game.state.boardExtra) || 0;
    if (extra) {
      gClockAdd(extra);
      toast('📖 이 판은 글자가 ' + game.state.boardChars + '자 — 읽는 시간 +' + extra + '초', 'ok');
    }
    renderMatch($('gameBody'));
    return r;
  }

  function finishMatchUI(reason) {
    if (soloRoundGate('match', game, reason || 'time')) return;
    if (finaleStageActive('match')) return finaleStageEnd('match', game, reason || 'time');
    stopGameTimer();
    if (!game || gameType !== 'match') return;
    game.finish(reason || 'time');
    var st = game.state;
    var body = $('gameBody');
    Store.submitAttempt(unit.id, { item_id: unit.id + '-match', kind: 'game', fmt: 'game', is_correct: true,
      answer_value: String(st.score), seconds: Math.round(game.elapsed()) });
    var bestNow = window.KorGames.bestOf(unit.id + ':match');
    var head = '⏱ ' + (game.limit || 90) + '초 종료';
    body.innerHTML = '<div class="card pad center" style="padding:30px"><div style="font-size:40px">🏆</div>' +
      '<h2 style="margin:8px 0">' + st.score + '점!</h2><p class="muted">' + head +
      ' · 판 클리어 <b>' + st.boards + '판</b> · 맞힌 쌍 ' + st.matched + ' · 최대 콤보 🔥 ' + st.maxCombo + ' (×' + matchMult(st.maxCombo) + ')' +
      (st.misses ? ' · 틀린 짝 ' + st.misses + '번' : '') + '</p>' +
      '<p class="small muted">최고 기록 ' + bestNow + '점</p>' +
      (st.score >= bestNow && st.score > 0 ? '<p class="small" style="color:var(--ok);font-weight:900">🎉 개인 최고 기록!</p>' : '') +
      '<div class="row" style="justify-content:center;margin-top:16px;gap:8px">' +
      '<button class="btn primary" data-g="again">한 번 더</button><button class="btn" data-g="menu">게임 목록</button>' +
      '<button class="btn" data-g="home">학습 목록</button></div></div>';
    bindGameEnd(body);
  }

  function renderTimeline(body) {
    var st = game.state;
    var preview = st.phase === 'preview';        /* 판마다 정답 순서를 5초 먼저 보여 준다 */
    var head = preview
      ? '<div class="tl-prev">👀 <b>정답 순서</b> · <span id="tlPrevLeft">' + Math.ceil(game.previewLeft()) + '</span>초 뒤 섞여요</div>'
      : '';
    body.innerHTML = '<div class="game-top"><div><b>📜 연표 순서</b> <span class="best">' + (st.round || 1) + '판 · 최고 ' + game.best + '점</span></div>' +
      '<div class="gt-right">' + clockChip('gt-clock', 'tlTimer') + '<div class="game-score" id="gScore">' + game.score() + '점</div></div></div>' +
      head +
      '<div class="order-list' + (preview ? ' preview' : '') + '">' + game.items.map(function (t, i) {
        return '<button class="order-item' + (preview ? ' fixed' : (st.picks.indexOf(i) >= 0 ? ' pick' : '')) + '" data-tl="' + i + '"' +
          (preview ? ' disabled' : '') + '>' +
          '<span class="idx">' + (i + 1) + '</span><span class="grow">' + esc(t.event) + '</span>' +
          (preview ? '<span class="tl-year">' + esc(t.year) + '</span>' : '') + '</button>';
      }).join('') + '</div>' +
      '<div class="row" style="margin-top:14px"><button class="btn primary grow" data-g="' + (preview ? 'shuffle' : 'check') + '">' +
        (preview ? '바로 시작 ▶' : '순서 확인') + '</button></div>';
    body.querySelectorAll('[data-tl]').forEach(function (n) {
      n.addEventListener('click', function () { game.tap(Number(n.getAttribute('data-tl'))); renderTimeline(body); });
    });
    var ck = body.querySelector('[data-g="check"]');
    if (ck) ck.addEventListener('click', function () {
      var r = game.check();
      /* 2026-12-04 — 위쪽 점수 칩이 연표에서 0점에 머물던 것: 채점할 때마다 함께 고친다 */
      if ($('gameScore')) $('gameScore').textContent = game.score() + '점';
      if (r.ok) {                                  /* 판을 맞혔어요 — +300, 곧바로 다음 판 */
        toast('🎉 정답! +300점', 'ok');
        fx('ok', 300);
        if (window.setTimeout) tlNextId = window.setTimeout(timelineNextRound, 700);
        else timelineNextRound();
        return;
      }
      toast('아쉬워요 −' + (game.penalty || 20) + '점', 'no');
      fx('no');
      renderTimeline(body);
    });
    var sh = body.querySelector('[data-g="shuffle"]');
    if (sh) sh.addEventListener('click', timelineShuffle);
    if (preview) scheduleTimelineShuffle();
  }
  /* 정답 순서를 5초 보여 준 뒤 자동으로 섞는다(두 번째 판부터도 같다) */
  function scheduleTimelineShuffle() {
    if (tlPrevStop) { tlPrevStop(); tlPrevStop = null; }
    if (!window.setTimeout) { timelineShuffle(); return; }
    if (!tlPreviewId) {
      var wait = Math.max(300, Math.round(game.previewLeft() * 1000));
      tlPreviewId = window.setTimeout(timelineShuffle, wait);
    }
    tlPrevStop = repeat(function () {
      var el = $('tlPrevLeft');
      if (el) el.textContent = String(Math.max(0, Math.ceil(game.previewLeft())));
      if (game.state.phase !== 'preview') { if (tlPrevStop) tlPrevStop(); tlPrevStop = null; }
    }, 200);
  }
  function timelineShuffle() {
    if (tlPreviewId && window.clearTimeout) window.clearTimeout(tlPreviewId);
    tlPreviewId = null;
    if (tlPrevStop) { tlPrevStop(); tlPrevStop = null; }
    if (!game || gameType !== 'timeline') return;
    if (game.state.phase !== 'preview') return;
    game.shuffleNow();
    renderTimeline($('gameBody'));
    toast('순서를 섞었어요!', 'ok');
  }
  /* 한 판을 맞힌 뒤 — 2분이 남아 있으면 다음 연표 판(같은 순서가 다시 나오지 않게) */
  function timelineNextRound() {
    tlNextId = null;
    if (!game || gameType !== 'timeline') return;
    if (game.isDone()) { finishTimelineUI('time'); return; }
    var r = game.nextRound();
    if (r.state !== 'next') return;
    renderTimeline($('gameBody'));
  }
  function timelineDone() { finishTimelineUI('clear'); }
  /* 전체 2분 종료 */
  function timelineTimeout() { finishTimelineUI('time'); }
  function finishTimelineUI(reason) {
    if (soloRoundGate('timeline', game, reason || 'time')) return;
    if (finaleStageActive('timeline')) return finaleStageEnd('timeline', game, reason || 'time');
    stopGameTimer();
    if (!game || gameType !== 'timeline') return;
    if (tlNextId && window.clearTimeout) window.clearTimeout(tlNextId);
    tlNextId = null;
    if (tlPreviewId && window.clearTimeout) window.clearTimeout(tlPreviewId);
    tlPreviewId = null;
    if (tlPrevStop) { tlPrevStop(); tlPrevStop = null; }
    game.finish(reason || 'time');
    var st = game.state, body = $('gameBody');
    if (unit) Store.submitAttempt(unit.id, { item_id: unit.id + '-timeline', kind: 'game', fmt: 'game',
      is_correct: st.solvedRounds > 0, answer_value: String(game.score()), seconds: Math.round(game.elapsed()) });
    var bestNow = window.KorGames.bestOf(unit.id + ':timeline');
    body.innerHTML = '<div class="card pad center" style="padding:30px"><div style="font-size:40px">⏳</div>' +
      '<h2 style="margin:8px 0">' + game.score() + '점!</h2>' +
      '<p class="muted">2분 동안 연표 ' + st.solvedRounds + '판 완성 · 확인 ' + (st.solvedRounds + st.missedChecks) + '번(틀린 확인 ' + st.missedChecks + '번)</p>' +
      '<p class="small muted">최고 기록 ' + bestNow + '점</p>' +
      (game.score() >= bestNow && game.score() > 0 ? '<p class="small" style="color:var(--ok);font-weight:900">🎉 개인 최고 기록!</p>' : '') +
      '<div class="row" style="justify-content:center;margin-top:16px;gap:8px">' +
      '<button class="btn primary" data-g="again">한 번 더</button><button class="btn" data-g="menu">게임 목록</button>' +
      '<button class="btn" data-g="home">학습 목록</button></div></div>';
    bindGameEnd(body);
  }

  /* 2026-12-02 개편 — 텍스트 입력·자동 포커스(가상 키보드) 없이 개념어 보기 10개를 터치로 고른다.
     한 번 누르면 바로 채점(초록/빨강 + 정답 안내)하고 0.5초 뒤 다음 문항으로 넘어간다.
     2026-12-03 — 문항당 제한시간은 공통 게임 시계(0.01초·핑크 재촉)가 잰다.
     2026-12-03 z7 — 문항당 10초 → 7초, 힌트(tip) 표시 제거. */
  function renderSprint(body) {
    var it = game.current();
    if (!it) return;
    var locked = !!(sprintLock || sprintFb);
    var bank = game.bank(it);
    if (!bank || !bank.length) bank = [it.a];
    /* 2차 빈칸 문장을 그대로 문제로 쓰므로 '@@' 자리를 밑줄 칸으로 그린다 */
    var qHtml = esc(it.q).replace(/@@/g, '<span class="bl">　</span>');
    var fb = '';
    if (sprintFb) {
      fb = sprintFb.ok
        ? '<div class="sprint-fb ok">✅ 정답! +' + sprintFb.gain + '점' + (game.state.streak > 1 ? ' · ' + game.state.streak + '연속' : '') + '</div>'
        : '<div class="sprint-fb no">' + (sprintFb.timeout ? '⏱ 시간 초과' : '❌ 아쉬워요') + ' · 정답은 <b>' + esc(it.a) + '</b>' +
          (it.tip ? '<span class="sprint-tip">💡 ' + esc(it.tip) + '</span>' : '') + '</div>';
    }
    body.innerHTML = '<div class="game-top"><div><b>⚡ 암기 스피드</b> <span class="best">최고 ' + game.best + '점</span></div>' +
      '<div class="gt-right">' + clockChip('gt-clock', 'sprintTimer') + '<div class="game-score" id="gScore">' + game.score() + '점</div></div></div>' +
      '<div class="timerbar"><span class="bar"><i id="sprintBar" data-gbar="1" style="width:' +
      Math.max(0, Math.min(100, (gClockLeft() / (gclk.limit || game.state.limit || 120)) * 100)).toFixed(1) + '%"></i></span>' +
      '<span class="tiny">' + (game.state.idx + 1) + '번째 · 맞힌 <b>' + (game.state.correct || 0) + '</b> · 틀린 <b>' + (game.state.misses || 0) + '</b></span></div>' +
      '<div class="card pad sprint-card"><div class="sprint-q">' + qHtml + '</div>' + fb +
      '<div class="wordbank sprint-bank">' + bank.map(function (c) {
        var cls = 'wb-chip';
        if (locked) {
          if (U.norm(c) === U.norm(it.a)) cls += ' ok';
          else if (sprintFb && U.norm(c) === U.norm(sprintFb.pick)) cls += ' no';
        }
        return '<button type="button" class="' + cls + '" data-sp="' + esc(c) + '"' + (locked ? ' disabled' : '') + '>' + esc(c) + '</button>';
      }).join('') + '</div>' +
      '</div>';        /* 2026-12-06 사용자 지시 — 채점 결과·정답·설명은 문제 바로 아래, 보기 단어는 그 아래 */
    if (!locked) {
      body.querySelectorAll('[data-sp]').forEach(function (n) {
        n.addEventListener('click', function () { pickSprint(n.getAttribute('data-sp')); });
      });
    }
  }

  function pickSprint(v) {
    if (!game || gameType !== 'sprint' || sprintLock || sprintFb) return;
    var it = game.current();
    if (!it || game.isDone()) return;
    var r = game.answer(v);
    sprintLock = true;
    sprintFb = { ok: r.ok, pick: v, gain: r.gain };      /* +100 / −100 */
    if (r.ok) fx('ok', r.gain, game.state.streak); else fx('no');
    $('gameScore').textContent = game.score() + '점';
    renderSprint($('gameBody'));
    scheduleSprintAdvance();
  }
  /* (2026-12-04) 문항별 7초 제한은 없앴다 — 전체 2분 시계 하나가 시간을 잰다 */
  function failSprint() {
    finishSprintUI('time');
  }
  function scheduleSprintAdvance() {
    /* 2026-12-06 사용자 지시 — 틀렸을 때는 정답·설명을 읽을 시간을 더 준다(맞히면 바로 다음) */
    var ms = (sprintFb && sprintFb.ok === false) ? 1800 : 500;
    if (window.setTimeout) sprintAdvanceId = window.setTimeout(advanceSprint, ms);
    else advanceSprint();
  }
  /* 채점 표시 0.5초 뒤 — 다음 보기로. 테스트는 이 함수를 직접 불러 확인한다. */
  function advanceSprint() {
    sprintAdvanceId = null;
    if (!game || gameType !== 'sprint') return;
    sprintFb = null; sprintLock = false;
    game.next();                      /* 문항이 떨어지면 엔진이 같은 단원 문항을 이어 붙인다(2분 계속) */
    if (game.isDone()) { finishSprintUI('time'); return; }
    renderSprint($('gameBody'));
  }
  /* 전체 2분 종료 — 결과 화면 */
  function finishSprintUI(reason) {
    if (soloRoundGate('sprint', game, reason || 'time')) return;
    if (finaleStageActive('sprint')) return finaleStageEnd('sprint', game, reason || 'time');
    stopGameTimer();
    if (!game || gameType !== 'sprint') return;
    game.finish(reason || 'time');
    var st = game.state, body = $('gameBody');
    Store.submitAttempt(unit.id, { item_id: unit.id + '-sprint', kind: 'game', fmt: 'game', is_correct: st.correct > 0,
      answer_value: String(game.score()), seconds: Math.round(game.elapsed()) });
    var bestNow = window.KorGames.bestOf(unit.id + ':sprint');
    body.innerHTML = '<div class="card pad center" style="padding:30px"><div style="font-size:40px">💨</div>' +
      '<h2 style="margin:8px 0">' + game.score() + '점!</h2>' +
      '<p class="muted">2분 동안 ' + (st.correct + st.misses) + '문제 · 맞힌 ' + st.correct + ' · 틀린 ' + st.misses + ' · 최고 ' + bestNow + '점</p>' +
      '<div class="row" style="justify-content:center;margin-top:16px;gap:8px">' +
      '<button class="btn primary" data-g="again">한 번 더</button><button class="btn" data-g="menu">게임 목록</button>' +
      '<button class="btn" data-g="home">학습 목록</button></div></div>';
    bindGameEnd(body);
  }
  /* =====================================================================
     🎈 풍선 터트리기 (2026-12-02 z11 — 화면 맨 위까지 하늘 · 코카 오프닝 · 역동적 상승)
     · 무대: 헤더·카드 여백 없이 화면 전체를 하늘로 채운다(고정 레이어, 스크롤 없음).
       점수·진행·나가기는 하늘 위쪽 모서리의 반투명 칩으로만, 문제는 아래 얇은 띠 하나에.
     · 오프닝: 코카가 줄에 매단 풍선을 쥐고 있다가 손을 놓는다(1초) → 풍선이 아래에서 위로.
     · 상승: 풍선마다 다른 레인·좌우 흔들림·기울기·끈 흔들림으로 둥실둥실. 하늘에는 늘 5개.
     · 하나를 터트리면 그 풍선만 펑 사라지고 나머지는 리셋 없이 계속 올라간다.
     낙하·상승 계산은 엔진(KorGames.balloon)에 있다.
     ===================================================================== */

  /* 코카 — 앱 아이콘·로그인 화면에 쓰는 마스코트 그림을 그대로 쓴다(2026-12-02 사용자 지정:
     "코카가 아이콘의 그림이랑 좀 다르네 똑같이 그려줘").
     assets/mascot-coka-cut.png 는 assets/mascot-coka.png 에서 흰 배경만 지운 얼굴이다
     (tools/make_mascot_cut.py). 하늘 위에서 네모 배경 없이 아이콘과 똑같은 얼굴이 보인다. */
  var KOKA_SRC = 'assets/mascot-coka-cut.png';
  function kokaImg(cls) {
    return '<img class="' + cls + '" src="' + KOKA_SRC + '" alt="" aria-hidden="true" draggable="false">';
  }
  /* 오프닝 장면 — 코카가 줄에 매단 풍선 여섯 개를 쥐고 있다가(1초) 손을 놓는다.
     얼굴은 아이콘과 같은 그림을 그대로 올리고, 줄은 얼굴 뒤(머리 안쪽)로 모이게 그려
     '코카가 쥐고 있는' 것으로 읽히게 한다. */
  function kokaIntro() {
    var balls = [
      { x: 34, y: 74, c: '#ffb3c8' }, { x: 70, y: 44, c: '#8fd0ff' },
      { x: 108, y: 26, c: '#ffd88a' }, { x: 146, y: 34, c: '#a9e5c1' },
      { x: 184, y: 58, c: '#c9c3ff' }, { x: 212, y: 96, c: '#9fe7e0' }
    ];
    var grip = { x: 120, y: 226 };          /* 줄이 모이는 곳 — 얼굴 뒤(머리 안쪽) */
    var strings = '', balloons = '';
    balls.forEach(function (b) {
      var cy = b.y + 26;                    /* 풍선 매듭 아래에서 줄이 시작 */
      strings += '<path d="M' + b.x + ',' + cy + ' Q' + Math.round((b.x + grip.x) / 2) + ',' +
        Math.round(cy + (grip.y - cy) * 0.42) + ' ' + grip.x + ',' + grip.y + '"/>';
      balloons += '<g class="bi-b"><ellipse cx="' + b.x + '" cy="' + b.y + '" rx="20" ry="24" fill="' + b.c + '"/>' +
        '<ellipse cx="' + (b.x - 6) + '" cy="' + (b.y - 8) + '" rx="5.5" ry="7.5" fill="#fff" opacity=".6"/>' +
        '<path d="M' + (b.x - 4) + ',' + (b.y + 24) + 'l4 7 4-7z" fill="' + b.c + '"/></g>';
    });
    return '<div class="bi-wrap"><svg class="bi-svg" viewBox="0 0 240 312" aria-hidden="true" focusable="false">' +
      '<g class="bi-strings">' + strings + '</g>' +
      '<g class="bi-bunch">' + balloons + '</g>' +
      '</svg>' + kokaImg('bi-coka') + '<span class="bi-msg">놓쳤다!</span></div>';
  }

  function renderBalloon(body) {
    var it = game ? game.current() : null;
    if (!it) return;
    var n = game.state.n;
    body.innerHTML =
      '<div class="balloon-stage" id="bStage">' +
        '<div class="balloon-sky" id="bSky">' +
          '<span class="bsun" aria-hidden="true"></span>' +
          '<span class="bcloud c1"></span><span class="bcloud c2"></span><span class="bcloud c3"></span>' +
          '<div class="bhud">' +
            '<span class="bhud-chip" id="bProg">🎈 <b>1</b>/' + n + '</span>' +
            clockChip('bhud-chip', 'bTotal') +
            '<span class="bhud-chip clock" id="bClock">0.00</span>' +
            '<span class="bhud-chip score" id="bScore">0점</span>' +
            '<button type="button" class="bhud-x" id="bExit" aria-label="그만하기">✕</button>' +
          '</div>' +
          '<div class="blive" id="bLive"></div>' +
          '<div class="bkoka" id="bKoka" aria-hidden="true">' + kokaImg('koka-img') + '</div>' +
          '<div class="bintro" id="bIntro">' + kokaIntro() + '</div>' +
        '</div>' +
        '<div class="balloon-q" id="bQ"></div>' +
      '</div>';
    renderBalloonQ();
    var ex = $('bExit');
    if (ex) ex.addEventListener('click', leaveGame);
    if ($('gameScore')) $('gameScore').textContent = '0점';
  }

  /* 아래 문제 띠 + 위쪽 진행 칩 — 풍선은 건드리지 않고 글자만 바꾼다 */
  function renderBalloonQ() {
    var q = $('bQ');
    var it = game ? game.current() : null;
    if (!q || !it) return;
    q.innerHTML = '<div class="bq-head"><span class="bq-no">문제 ' + (game.state.idx + 1) + ' / ' + game.state.n + '</span>' +
      '<span class="bq-hint">정답 <b>+' + game.hit + '</b> · 오답 <b>−' + Math.abs(game.penalty) + '</b> · 남은 문제 <b>' +
      game.remaining() + '</b></span></div>' +
      '<p>' + esc(it.q).replace(/@@/g, '<span class="bl">　</span>') + '</p>';
    var prog = $('bProg');
    if (prog) prog.innerHTML = '🎈 <b>' + (game.state.idx + 1) + '</b>/' + game.state.n;
  }

  /* 풍선 하나를 화면 요소로 — 폭·자리·기울기·끈 길이는 엔진이 정한 값 그대로 */
  function balloonNode(b) {
    var bw = game.width();
    var el = document.createElement('button');
    el.setAttribute('type', 'button');
    el.setAttribute('data-bn', String(b.id));
    el.className = 'balloon bc' + (b.q % 6) + (String(b.text).length >= 5 ? ' long' : '');
    el.style.width = bw + '%';
    el.style.left = (b.x - bw / 2).toFixed(1) + '%';
    el.style.top = b.y.toFixed(2) + '%';
    el.style.transform = 'rotate(' + b.rot.toFixed(1) + 'deg)';
    el.innerHTML = '<span class="bbody"><span class="bt">' + esc(b.text) + '</span><span class="bknot"></span></span>' +
      '<span class="bstr" style="height:' + b.str + 'px;animation-delay:-' + b.phase.toFixed(2) + 's"></span>';
    el.addEventListener('click', function () { pickBalloon(el.getAttribute('data-bn')); });
    return el;
  }

  /* 프레임마다 위치만 옮긴다(전체를 다시 그리지 않는다). 새로 올라온 풍선만 요소를 만든다 */
  function paintBalloons() {
    if (!game || gameType !== 'balloon') return;
    var live = $('bLive');
    if (!live) return;
    var bw = game.width();
    game.state.set.forEach(function (b) {
      var n = live.querySelector('[data-bn="' + b.id + '"]');
      if (!n) {
        if (!b.alive || b.popped) return;
        live.appendChild(balloonNode(b));
        return;
      }
      if (!b.alive) {
        if (!b.popped && n.style.display !== 'none') n.style.display = 'none';
        return;
      }
      if (n.style.display === 'none') n.style.display = '';
      n.style.left = (b.x - bw / 2).toFixed(1) + '%';
      n.style.top = b.y.toFixed(2) + '%';
      n.style.transform = 'rotate(' + b.rot.toFixed(1) + 'deg)';
    });
  }

  /* 코카가 손을 놓는 순간 — 오프닝 장면을 걷는다 */
  function introOff() {
    var s = $('bIntro');
    if (s) s.classList.add('out');
  }

  /* 하늘 위 풍선 타이머 — 남은 시간(초)을 0.01초까지. 6초 이하 핑크 경고, 3초 이하 강한 핑크 맥박 */
  function paintBalloonClock() {
    var el = $('bClock');
    if (!el) return;
    if (!game || gameType !== 'balloon' || game.state.phase !== 'play' || game.isDone()) {
      el.textContent = '0.00';
      el.className = 'bhud-chip clock';
      return;
    }
    var left = game.timeLeft ? game.timeLeft() : 0;
    if (left < 0.005) left = 0;
    el.textContent = left.toFixed(2);
    el.className = 'bhud-chip clock' + (left <= 3 ? ' danger' : (left <= 6 ? ' warn' : ''));
  }

  function balloonTick(sec) {
    if (!game || gameType !== 'balloon' || game.isDone()) return { state: 'done' };
    /* 2026-12-03 — 지금 문제의 풍선이 하늘 끝까지 올라가기까지 남은 시간이 0이 되면
       그 문제는 놓친 것(오답)으로 처리하고 다음 문제로 넘어간다. 풍선을 움직이기 전에 잰다. */
    if (game.state.phase === 'play' && !game.state.pendingAdvance) {
      var left = game.timeLeft ? game.timeLeft() : 99;
      if (left <= 0.02) {
        var rl = game.loseCurrent();
        if (rl.state === 'gone') { finishBalloonUI('gone'); return rl; }
        if (rl.state === 'lost') {
          renderBalloonQ(); paintBalloons();
          if (window.setTimeout) toast('⏱ 시간 초과!', 'no');
        }
      }
    }
    var r = game.tick(sec);
    if (r.state === 'start') introOff();
    paintBalloons();
    paintBalloonClock();
    /* 지금 문제의 풍선을 놓치면 다음 문제로 넘어간다 — 아래 문제 띠와 진행 칩도 함께 바꾼다 */
    if (r.state === 'escaped') {
      renderBalloonQ();
      if (window.setTimeout) toast('🌤 놓쳤어요!', 'no');
    }
    if (r.state === 'gone') { finishBalloonUI('gone'); return r; }
    return r;
  }

  function balloonLoop(ts) {
    balloonRaf = null;
    if (view !== 'game' || gameType !== 'balloon' || !game || game.isDone()) return;   /* 화면을 떠나면 루프 종료 */
    var dt = balloonLast ? Math.min(0.25, Math.max(0, (ts - balloonLast) / 1000)) : 0;
    balloonLast = ts;
    var r = balloonTick(dt);
    if (r.state === 'gone' || r.state === 'done') return;
    if (window.requestAnimationFrame) balloonRaf = window.requestAnimationFrame(balloonLoop);
  }
  function startBalloonLoop() {
    stopBalloonLoop();
    balloonLast = 0;
    if (window.requestAnimationFrame) balloonRaf = window.requestAnimationFrame(balloonLoop);
  }
  function stopBalloonLoop() {
    if (balloonRaf && window.cancelAnimationFrame) window.cancelAnimationFrame(balloonRaf);
    balloonRaf = null;
    balloonLast = 0;
  }

  function pickBalloon(id) {
    if (!game || gameType !== 'balloon' || balloonLock || game.isDone()) return;
    var r = game.pop(id);
    if (r.state === 'none' || r.state === 'done' || r.state === 'intro' || r.state === 'wait') return;
    var n = $('gameBody').querySelector('[data-bn="' + id + '"]');
    if (n) {
      if (r.state === 'hit') { n.classList.add('pop'); n.classList.add('good'); n.disabled = true; }
      else n.classList.add('bad');                    /* 오답은 흔들리기만 — 풍선은 그대로 계속 올라간다 */
    }
    beep(r.state === 'hit');
    if (r.state === 'hit') fx('ok', game.hit, 0, n); else fx('no', n);
    var sc = $('bScore');
    if (sc) {
      sc.textContent = game.score() + '점';
      sc.classList.toggle('down', r.state === 'wrong');
    }
    if ($('gameScore')) $('gameScore').textContent = game.score() + '점';
    if (r.state === 'hit') {
      balloonLock = true;                                  /* 펑 애니메이션 동안 다른 풍선 막기 */
      balloonPoppedId = id;
      if (window.setTimeout) balloonAdvanceId = window.setTimeout(afterBalloon, 620);
    } else if (window.setTimeout) {
      window.setTimeout(function () { if (sc) sc.classList.remove('down'); }, 620);
      window.setTimeout(function () {                    /* 흔들림이 끝나면 다시 누를 수 있게 */
        var w = $('gameBody') && $('gameBody').querySelector('[data-bn="' + id + '"]');
        if (w) w.classList.remove('bad');
      }, 520);
    }
  }

  /* 정답을 터트린 뒤 — 터진 풍선만 하늘에서 지우고 문제만 다음 것으로. 다른 풍선은 그대로 계속 올라간다. */
  function afterBalloon() {
    balloonAdvanceId = null;
    balloonLock = false;
    if (!game || gameType !== 'balloon') return;
    if (balloonPoppedId != null) {
      var dead = $('gameBody') && $('gameBody').querySelector('[data-bn="' + balloonPoppedId + '"]');
      if (dead) {
        if (dead.parentNode && dead.parentNode.removeChild) dead.parentNode.removeChild(dead);
        else dead.style.display = 'none';
      }
      balloonPoppedId = null;
    }
    if (game.isDone()) { finishBalloonUI(game.state.finishReason || 'clear'); return; }
    var r = game.advance();
    if (r.state === 'done') { finishBalloonUI(game.state.finishReason || 'clear'); return; }
    renderBalloonQ();
    paintBalloons();
    if (!balloonRaf) startBalloonLoop();                 /* 계속 올라가는 중이면 루프를 끊지 않는다 */
  }

  function finishBalloonUI(reason) {
    if (soloRoundGate('balloon', game, reason || 'clear')) return;
    if (finaleStageActive('balloon')) return finaleStageEnd('balloon', game, reason || 'clear');
    stopGameTimer();
    if (!game || gameType !== 'balloon') return;
    game.finish(reason || 'clear');
    var st = game.state;
    if (unit) Store.submitAttempt(unit.id, { item_id: unit.id + '-balloon', kind: 'game', fmt: 'game',
      is_correct: st.finishReason === 'clear', answer_value: String(st.score), seconds: Math.round(game.elapsed()) });
    var bestNow = window.KorGames.bestOf(unit.id + ':balloon');
    var clear = st.finishReason === 'clear';
    var body = $('gameBody');
    body.innerHTML = '<div class="card pad center" style="padding:30px"><div style="font-size:40px">🎈</div>' +
      '<h2 style="margin:8px 0">' + st.score + '점</h2>' +
      '<p class="muted">' + (clear ? '🎈 문제를 모두 맞혔어요!' : '2분 종료 — ' + st.hits + '문제를 맞혔어요') + '</p>' +
      '<p class="small muted">터트린 정답 ' + st.hits + ' · 오답 ' + st.wrongs + '개 · 놓친 풍선 ' + st.lost + '개 · 최고 기록 ' + bestNow + '점</p>' +
      (st.score >= bestNow && st.score > 0 ? '<p class="small" style="color:var(--ok);font-weight:900">🎉 개인 최고 기록!</p>' : '') +
      '<div class="row" style="justify-content:center;margin-top:16px;gap:8px">' +
      '<button class="btn primary" data-g="again">한 번 더</button><button class="btn" data-g="menu">게임 목록</button>' +
      '<button class="btn" data-g="home">학습 목록</button></div></div>';
    bindGameEnd(body);
  }

  /* =====================================================================
     🃏 카드 뒤집기 (2026-12-03 z7) — 한 판에 2세트 = 12문제
     · 1세트: 20초 외우기 → 6쌍(12장) → 모두 맞히면 2세트로
     · 2세트: 8초 외우기(바로 시작 가능) → 6쌍(12장, 1세트에서 안 나온 쌍 우선) → 끝
     · 뒤집은 두 장이 짝이면 파스텔 세이지 하이라이트로 남고, 틀리면 0.8초 보여 준 뒤 다시 뒤집힌다.
     · 본 게임은 세트당 45초(외우는 시간은 빼고 센다). 시도·시간·점수를 기록한다.
     ===================================================================== */
  function renderMemory(body) {
    if (!game || gameType !== 'memory') return;
    var st = game.state;
    var preview = st.phase === 'preview';
    var open = st.open || [];
    function shown(i) {
      var c = st.cards[i];
      if (preview) return true;          /* 외우기 20초 — 모두 앞면 */
      return !!c.matched || open.indexOf(i) >= 0 || !!(memoryWrong && memoryWrong.indexOf(i) >= 0);
    }
    function cls(i) {
      var c = st.cards[i];
      var k = 'mem-card';
      if (preview) return k + ' up preview';
      if (c.matched) return k + ' matched';
      if (memoryWrong && memoryWrong.indexOf(i) >= 0) return k + ' bad';
      if (open.indexOf(i) >= 0) return k + ' up' + (open.length >= 2 ? ' on' : '');
      return k;
    }
    var lock = memoryLock || st.done || preview;
    var setNo = (st.setIdx || 0) + 1;
    var setN = (st.sets && st.sets.length) || 2;
    var prevBanner = preview
      ? '<div class="mem-prev"><div class="mp-line"><b>외우기</b>' + clockChip('mp-num', 'memPrev') + '<b>초</b>' +
        (setNo > 1 ? '<span class="mp-set">' + setNo + '세트</span>' : '') +
        '<button type="button" class="btn primary sm" data-memgo="1">바로 시작 ▶</button></div></div>'
      : '';
    body.innerHTML = '<div class="game-top"><div><b>🃏 카드 뒤집기</b> <span class="best">최고 ' + game.best + '점</span></div>' +
      '<div class="gt-right">' + (preview ? '' : clockChip('gt-clock', 'memClock')) +
      '<div class="game-score" id="gScore">' + game.score() + '점</div></div></div>' +
      prevBanner +
      '<div class="mem-stats"><span class="mem-set">' + setNo + '세트 <b>' + st.matched + ' / ' + st.n + '</b></span><span>·</span>' +
        '<span>맞힌 짝 ' + st.solved + '</span>' +
        '<span>·</span><span>시도 ' + st.tries + '번</span>' +
        '<span>·</span><span id="memTime">' + game.elapsed().toFixed(0) + '초</span></div>' +
      '<div class="mem-board">' + st.cards.map(function (c, i) {
        return '<button type="button" class="' + cls(i) + '" data-mem="' + i + '"' +
          (lock || c.matched ? ' disabled' : '') + '>' + (shown(i) ? esc(c.text) : '?') + '</button>';
      }).join('') + '</div>';
    body.querySelectorAll('[data-mem]').forEach(function (n) {
      n.addEventListener('click', function () { pickMemory(Number(n.getAttribute('data-mem'))); });
    });
    var go = body.querySelector('[data-memgo]');
    if (go) go.addEventListener('click', function () { memoryStartPlay(); });
    if ($('gameScore')) $('gameScore').textContent = game.score() + '점';
  }
  /* 외우기가 다 되었거나 「바로 시작 ▶」 — 카드를 뒤집고 본 게임 시계를 건다(세트당 45초). */
  function memoryPreviewDone() { memoryStartPlay(); }
  function memoryStartPlay() {
    if (!game || gameType !== 'memory' || game.isDone()) return;
    if (game.state.phase !== 'preview') return;
    game.beginPlay();
    renderMemory($('gameBody'));
    /* 2026-12-04 — 본 게임 2분 시계는 한 번만 건다. 외우기(20초/8초) 시계가 걸려 있으면 갈아 끼운다 */
    if (!gclk.active || gclk.limit !== game.limit) startGClock(game.limit, memoryTimeout, '', 'memory');
  }
  /* 한 세트를 다 맞히면 다음 세트 — 짧게 외우고(전체 시계는 계속 흐른다) 이어서 */
  function memoryNextSet() {
    memoryLock = false; memoryWrong = null;
    renderMemory($('gameBody'));
    toast('세트 클리어! 다음 세트', 'ok');
    if (window.setTimeout) memoryTimerId = window.setTimeout(memoryPreviewDone, (game.preview2Limit || 8) * 1000);
    else memoryPreviewDone();
  }
  /* 제한시간(두 세트 합계 180초) 초과 — 그 판은 오답(실패) */
  function memoryTimeout() {
    if (!game || gameType !== 'memory') return;
    game.timeout();
    finishMemoryUI('time');
  }
  function pickMemory(idx) {
    if (!game || gameType !== 'memory' || memoryLock || game.isDone()) return;
    var r = game.flip(idx);
    if (r.state === 'none' || r.state === 'wait') return;
    if (r.state === 'done') { finishMemoryUI(); return; }
    if (r.state === 'set') {         /* 1세트를 다 맞힘 — 잠깐 맞춤을 보여 주고 2세트로 */
      memoryLock = true;
      beep(true);
      fx('boardClear');
      renderMemory($('gameBody'));
      if (window.setTimeout) memoryTimerId = window.setTimeout(memoryNextSet, 420);
      else memoryNextSet();
      return;
    }
    if (r.state === 'match') {
      memoryLock = true;
      beep(true);
      fx('ok');
      renderMemory($('gameBody'));
      if (r.done) { finishMemoryUI(); return; }
      if (window.setTimeout) memoryTimerId = window.setTimeout(memoryUnlock, 320);
      else memoryUnlock();
      return;
    }
    if (r.state === 'wrong') {
      memoryWrong = r.pair;
      memoryLock = true;
      beep(false);
      fx('no');
      renderMemory($('gameBody'));
      if (window.setTimeout) memoryTimerId = window.setTimeout(memoryResolveWrong, 780);
      else memoryResolveWrong();
      return;
    }
    renderMemory($('gameBody'));
  }
  /* 맞춤 반짝임이 끝나면 터치를 다시 연다(테스트는 직접 호출) */
  function memoryUnlock() {
    memoryTimerId = null;
    memoryLock = false;
    if (game && gameType === 'memory') renderMemory($('gameBody'));
  }
  /* 틀린 두 장을 다시 뒤집고 터치를 연다(테스트는 직접 호출) */
  function memoryResolveWrong() {
    memoryTimerId = null;
    if (!game || gameType !== 'memory') return;
    game.settle();
    memoryWrong = null;
    memoryLock = false;
    renderMemory($('gameBody'));
  }
  function finishMemoryUI(reason) {
    if (soloRoundGate('memory', game, reason || 'clear')) return;
    if (finaleStageActive('memory')) return finaleStageEnd('memory', game, reason || 'clear');
    stopGameTimer();
    if (!game || gameType !== 'memory') return;
    game.finish(reason || 'time');
    var st = game.state;
    if (unit) Store.submitAttempt(unit.id, { item_id: unit.id + '-memory', kind: 'game', fmt: 'game', is_correct: (st.solved || 0) > 0,
      answer_value: String(game.score()), seconds: Math.round(game.elapsed()) });
    var bestNow = window.KorGames.bestOf(unit.id + ':memory');
    var body = $('gameBody');
    body.innerHTML = '<div class="card pad center" style="padding:30px"><div style="font-size:40px">🃏</div>' +
      '<h2 style="margin:8px 0">' + game.score() + '점!</h2>' +
      '<p class="muted">2분 동안 ' + ((st.sets && st.sets.length) || 1) + '세트 · 맞힌 짝 ' + st.solved + ' · 헛짚음 ' + st.misses + '번</p>' +
      '<p class="small muted">최고 기록 ' + bestNow + '점</p>' +
      (game.score() >= bestNow && game.score() > 0 ? '<p class="small" style="color:var(--ok);font-weight:900">🎉 개인 최고 기록!</p>' : '') +
      '<div class="row" style="justify-content:center;margin-top:16px;gap:8px">' +
      '<button class="btn primary" data-g="again">한 번 더</button><button class="btn" data-g="menu">게임 목록</button>' +
      '<button class="btn" data-g="home">학습 목록</button></div></div>';
    bindGameEnd(body);
  }

  /* =====================================================================
     🎤 2026-12-26 — 게임 단답(행맨 단어 완성 · 틱택토 초성) 말로 답하기
     · 터치 선택 게임(암기 스피드·풍선·짝짓기·카드 뒤집기·연표)에는 넣지 않는다 — 단답을 직접 말해 답하는 두 게임에만.
     · 말한 낱말은 KoMicFuzzy.match 로 닮은 소리만 보정한다(항문→학문). 개념 오답(증가↔감소)은 그대로 두어
       다른 낱말이면 채우지 않는다.
     · 행맨: 맞는 단어를 말하면 맞는 글자 칩을 차례로 누른 것과 똑같이 채운다(간식·점수·연출 그대로).
     · 틱택토: 말한 낱말의 초성을 자음 키로 하나씩 친다 — [확인]은 학생이 누른다(⌫·자음 키로 고칠 수 있음).
     ===================================================================== */
  var gameMic = { rec: null, listening: false, type: '', done: false };
  var TTT_CHO19 = ['ㄱ', 'ㄲ', 'ㄴ', 'ㄷ', 'ㄸ', 'ㄹ', 'ㅁ', 'ㅂ', 'ㅃ', 'ㅅ', 'ㅆ', 'ㅇ', 'ㅈ', 'ㅉ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ'];
  function koChoOf(ch) {
    var c = String(ch || '').charCodeAt(0);
    if (!c || c < 0xAC00 || c > 0xD7A3) return '';
    return TTT_CHO19[Math.floor((c - 0xAC00) / 588)] || '';
  }
  function gameMicStop() {
    var r = gameMic.rec; gameMic.rec = null; gameMic.listening = false;
    if (r) {
      try { r.onresult = null; r.onerror = null; r.onend = null; r.onstart = null; } catch (e) {}
      try { if (r.abort) r.abort(); else if (r.stop) r.stop(); } catch (e) {}
    }
  }
  function rerenderGameView() {
    if (!game) return;
    if (gameType === 'hangman') renderHangman($('gameBody'));
    else if (gameType === 'tictactoe') renderTtt($('gameBody'));
  }
  function gameMicBtnHtml(type) {
    var on = !!(gameMic.listening && gameMic.type === type);
    return '<div class="game-mic-row"><button type="button" class="game-mic' + (on ? ' on' : '') +
      '" data-gmic="' + type + '" aria-pressed="' + (on ? 'true' : 'false') + '">' +
      (on ? '🎤 듣는 중…' : '🎤 말로 답하기') + '</button></div>';
  }
  function tttMicKeyHtml(disabled) {
    var on = !!(gameMic.listening && gameMic.type === 'tictactoe') && !disabled;
    return '<button type="button" class="ttt-key mic' + (on ? ' on' : '') + '" data-gmic="tictactoe"' + (disabled ? ' disabled' : '') +
      ' aria-pressed="' + (on ? 'true' : 'false') + '" aria-label="말로 답하기" title="말로 답하기">' +
      (on ? '🎤듣는중' : '🎤말로') + '</button>';
  }
  function startGameMic(type) {
    if (!game || gameType !== type || game.isDone()) return;
    if (gameMic.listening && gameMic.type === type) { gameMicStop(); rerenderGameView(); return; }   /* 듣는 중에 다시 누르면 멈춘다 */
    var Rec = window.SpeechRecognition || window.webkitSpeechRecognition || null;
    if (!Rec) { toast('이 브라우저는 음성 인식을 지원하지 않아요. 화면의 보기로 답해 주세요.', 'no'); return; }
    gameMicStop();
    var rec;
    try { rec = new Rec(); } catch (e) { return; }
    rec.lang = 'ko-KR'; rec.interimResults = true; rec.continuous = false; rec.maxAlternatives = 1;
    gameMic.rec = rec; gameMic.type = type; gameMic.done = false;
    rec.onstart = function () {
      if (gameMic.rec !== rec) return;
      gameMic.listening = true;
      rerenderGameView();
    };
    rec.onresult = function (ev) {
      if (gameMic.rec !== rec || gameMic.done) return;
      var fin = [], inter = [], anyFinal = false;
      try {
        for (var i = 0; i < ev.results.length; i++) {
          var r = ev.results[i], t = (r && r[0] && r[0].transcript) || '';
          if (r && r.isFinal) { anyFinal = true; fin.push(t); } else inter.push(t);
        }
      } catch (e) {}
      if (!anyFinal) return;
      gameMic.done = true;
      var raw = fin.concat(inter).join(' ');
      var voice = (window.MicMode && window.MicMode.cleanVoice) ? window.MicMode.cleanVoice(raw) : raw;
      gameMic.rec = null; gameMic.listening = false;
      try { rec.onresult = null; rec.onerror = null; rec.onend = null; rec.onstart = null; } catch (e2) {}
      try { if (rec.abort) rec.abort(); else if (rec.stop) rec.stop(); } catch (e3) {}
      if (type === 'hangman') hangmanVoiceAnswer(voice);
      else if (type === 'tictactoe') tttVoiceAnswer(voice);
    };
    rec.onerror = function (ev) {
      if (gameMic.rec !== rec) return;
      var er = ev && ev.error;
      gameMic.listening = false;
      if (er === 'not-allowed' || er === 'service-not-allowed' || er === 'audio-capture') toast('마이크 권한을 허용해 주세요. (주소창의 마이크 설정)');
      else if (er === 'language-not-supported') toast('이 브라우저에서는 한국어 음성 인식을 쓸 수 없어요.');
      gameMicStop();
      rerenderGameView();
    };
    rec.onend = function () {
      if (gameMic.rec !== rec) return;
      gameMic.listening = false; gameMic.rec = null;
      rerenderGameView();
    };
    gameMic.listening = true;
    try { rec.start(); } catch (e) {
      gameMic.rec = null; gameMic.listening = false;
      toast('마이크를 시작하지 못했어요. [🎤 말로 답하기]를 다시 눌러 주세요.', 'no');
      return;
    }
    rerenderGameView();
  }
  /* 말한 낱말 → 닮은 소리 보정(개념 오답 금지). 고친 것이 있으면 1줄 안내 */
  function gameVoiceFuzzy(spoken, target) {
    var raw = String(spoken == null ? '' : spoken).trim();
    var F = window.KoMicFuzzy;
    var mv = (F && F.match) ? F.match(raw, [target]) : null;
    var said = (mv && mv.text) ? String(mv.text) : raw;
    if (mv && mv.changed && mv.matched) toast('🎤 소리를 보정했어요: “' + raw + '” → “' + mv.matched + '”');
    return said.replace(/[\s\u00a0]+/g, '');
  }
  function hangmanVoiceAnswer(voice) {
    if (!game || gameType !== 'hangman' || hangLock || game.isDone()) return;
    var it = game.current();
    if (!it) return;
    var spoken = String(voice == null ? '' : voice).trim();
    if (!spoken) { renderHangman($('gameBody')); return; }
    var said = gameVoiceFuzzy(spoken, it.word);
    var rest = it.letters.slice(game.state.filled.length).join('');
    if (said !== it.word && said !== rest) {
      /* 개념 오답·다른 낱말은 보정하지 않고 채우지도 않는다 — 간식을 잃지 않게 다시 말하게 한다 */
      toast('다시 말해 보세요 — 들린 말: “' + said + '”', 'no');
      renderHangman($('gameBody'));
      return;
    }
    fillHangmanByWord(rest);
  }
  /* 단어의 남은 글자를 기존 칩 누르기와 똑같이 차례로 채운다 */
  function fillHangmanByWord(word) {
    var guard = 0;
    while (word.length && guard++ < 12) {
      if (!game || gameType !== 'hangman' || hangLock || hangFb || game.isDone()) break;
      var it = game.current();
      if (!it) break;
      var pos = game.state.filled.length;
      var ch = it.letters[pos];
      if (!ch) break;
      var chips = game.chips(), at = -1;
      for (var i = 0; i < chips.length; i++) {
        var c = chips[i];
        var spent = !!c.used;
        if (c.ch === ch && !spent) { at = (c.i == null ? i : c.i); break; }
      }
      if (at < 0) break;
      tapHangmanChip(at);
      if (hangLock || hangFb) break;
      word = word.slice(1);
    }
  }
  function tttVoiceAnswer(voice) {
    if (!game || gameType !== 'tictactoe' || tttFb || game.isDone()) return;
    var st = game.state;
    if (st.phase !== 'quiz' || st.cell < 0) { renderTtt($('gameBody')); return; }
    var q = game.quizzes[st.cell];
    if (!q) return;
    var spoken = String(voice == null ? '' : voice).trim();
    if (!spoken) { renderTtt($('gameBody')); return; }
    var said = gameVoiceFuzzy(spoken, q.a);
    var cho = [], i;
    for (i = 0; i < said.length; i++) { var j = koChoOf(said.charAt(i)); if (j) cho.push(j); }
    if (!cho.length) { toast('한글 낱말로 말해 주세요.', 'no'); renderTtt($('gameBody')); return; }
    /* 지금 친 초성을 지우고 말한 낱말의 초성을 자음 키로 하나씩 친다 — [확인]은 학생이 누른다 */
    var back = 0;
    while (game.state.typed && game.state.typed.length && back++ < 20) game.backJamo();
    var n = Math.min(cho.length, q.letters.length);
    for (i = 0; i < n; i++) game.typeJamo(cho[i]);
    renderTtt($('gameBody'));
  }

  /* =====================================================================
     🍫 코카 간식 행맨 (2026-12-03) — 초성 + 글자 수 힘트 + 음절 칩
     · 한 달 입력 없이 칩만 누른다. 틀리면 코카 간식(ulis 6조각)이 하나씩 줄고,
       0이 되면 그 단어는 실패(정답 공개) 후 다음 단어로 넘어간다.
     ===================================================================== */
  function renderHangman(body) {
    if (!game || gameType !== 'hangman') return;
    var it = game.current();
    if (!it) return;
    var st = game.state;
    /* 2026-12-03 사용자 지정 — 초성 힌트를 완전히 뺀다. 글자 수 빈칸(□)과 뜻 설명만 보고
       아래 음절 칩을 골라 맞힌다(칩에 초성이 없으니 대조할 힌트가 없다). */
    var word = it.letters.map(function (l, i) {
      var filled = i < st.filled.length;
      var cls = 'hw' + (filled ? ' filled' : '') + (!filled && i === st.filled.length ? ' cur' : '') + (hangReveal ? ' reveal' : '');
      return '<i class="' + cls + '">' + esc(filled ? st.filled[i] : (hangReveal ? it.letters[i] : '□')) + '</i>';
    }).join('');
    var snacks = '';
    for (var s = 0; s < game.snacks; s++) snacks += '<span class="hs' + (s >= st.snacks ? ' gone' : '') + '">🍫</span>';
    var fb = '';
    if (hangFb) {
      fb = hangFb.ok
        ? '<div class="hang-fb ok">✅ 맞혔어요! <b>' + esc(hangFb.word) + '</b> · +' + hangFb.gain + '점</div>'
        : '<div class="hang-fb no">' + (hangFb.timeout ? '⏱ 시간 초과' : '🍽 간식을 다 먹었어요') + ' · 정답은 <b>' + esc(hangFb.word) + '</b></div>';
    }
    var lock = hangLock || st.done;
    var msg = hangMsg || (st.wrongs ? '냠냠… 이건 내 간식이야!' : '간식은 내가 지킬게!');
    body.innerHTML = '<div class="game-top"><div><b>🍪 코카 간식 게임</b> <span class="best">' + (st.idx + 1) + ' / ' + st.words.length + '</span></div>' +
      '<div class="gt-right">' + clockChip('gt-clock', 'hangTimer') + '<div class="game-score" id="gScore">' + game.score() + '점</div></div></div>' +
      '<div class="card pad hang-card">' +
      '<div class="hang-stage">' +
        '<div class="hang-koka' + (hangEat ? ' eat' : '') + '">' + kokaImg('hk-img') +
          (hangEat ? '<span class="hk-heart">💗</span>' : '') +
          '<span class="hk-bubble">' + esc(msg) + '</span></div>' +
        '<div class="hang-snackbox"><div class="hang-snacks" aria-label="남은 간식">' + snacks + '</div>' +
          '<span class="hang-snacklab">남은 간식 <b>' + st.snacks + '</b> / ' + game.snacks + '</span></div>' +
      '</div>' +
      '<div class="hang-word">' + word + '</div>' +
      '<p class="hang-mean">' + esc(it.mean || it.tip || '') + '</p>' +
      (lock ? '' : gameMicBtnHtml('hangman')) +
      '<div class="hang-chips">' + game.chips().map(function (c) {
        var cls = 'hang-chip' + (c.used ? ' used' : '') + (hangShake === c.i ? ' bad' : '');
        return '<button type="button" class="' + cls + '" data-hc="' + c.i + '"' + (lock || c.used ? ' disabled' : '') + '>' + esc(c.ch) + '</button>';
      }).join('') + '</div>' + fb +
      '</div>';
    body.querySelectorAll('[data-hc]').forEach(function (n) {
      n.addEventListener('click', function () { tapHangmanChip(Number(n.getAttribute('data-hc'))); });
    });
    var gmh = body.querySelector('[data-gmic="hangman"]');
    if (gmh) gmh.addEventListener('click', function () { startGameMic('hangman'); });
    if ($('gameScore')) $('gameScore').textContent = game.score() + '점';
  }
  /* 코카가 간식을 한 입 먹는 말풍선 — 틀릴 때마다 바뀐다 */
  var HANG_EAT_MSG = ['냠냠! 맛있다냥!', '고마워, 하나 더!', '이건 내 거야~ 냠!', '달콤하다냥~ 💗', '간식이 줄어든다냥!'];
  function hangEatMe() {
    hangEat = true;
    hangEatCount += 1;
    hangMsg = HANG_EAT_MSG[hangEatCount % HANG_EAT_MSG.length];
    if (hangEatId && window.clearTimeout) window.clearTimeout(hangEatId);
    if (window.setTimeout) hangEatId = window.setTimeout(function () {
      hangEatId = null; hangEat = false; hangMsg = '';
      if (game && gameType === 'hangman' && !game.isDone()) renderHangman($('gameBody'));
    }, 1500);
  }
  function tapHangmanChip(i) {
    if (!game || gameType !== 'hangman' || hangLock || game.isDone()) return;
    var r = game.tap(i);
    if (r.state === 'none' || r.state === 'wait' || r.state === 'full') return;
    if (r.state === 'fill') {
      hangShake = -1; beep(true);
      fx('burstAt', null, 'ok', 7);
      hangMsg = '오… 맞는 글자다냥!';
      renderHangman($('gameBody'));
      return;
    }
    if (r.state === 'wrong') {
      hangShake = i; beep(false);
      fx('no');
      hangEatMe();                        /* 코카가 간식을 한 입 먹는다 */
      renderHangman($('gameBody'));
      if (window.setTimeout) hangTimerId = window.setTimeout(function () {
        hangTimerId = null; hangShake = -1;
        if (game && gameType === 'hangman') renderHangman($('gameBody'));
      }, 420);
      return;
    }
    if (r.state === 'solved') {
      hangLock = true; hangFb = { ok: true, word: r.word, gain: r.gain }; beep(true);
      fx('ok', r.gain);
      gClockPause(true);
      hangMsg = '딩동댕! 간식은 내가 지켰다냥!';
      renderHangman($('gameBody'));
      scheduleHangNext(900);
      return;
    }
    if (r.state === 'failed') {
      hangLock = true; hangReveal = true; hangFb = { ok: false, word: r.word }; beep(false);
      fx('no');
      hangEat = true; hangEatCount += 1; hangMsg = '냠냠! 간식은 다 내 거다냥~';
      renderHangman($('gameBody'));
      /* 2026-12-04 — 간식을 다 먹으면 2분이 남아도 즉시 종료 */
      if (r.done) scheduleHangFinish(1200);
      else scheduleHangNext(1400);
    }
  }
  /* 단어 제한시간(10초) 초과 — 그 단어는 실패(정답 공개)하고 코카가 간식을 다 먹는다 */
  /* 전체 2분 종료 */
  function hangmanTimeout() {
    if (!game || gameType !== 'hangman' || game.isDone()) return;
    finishHangmanUI('time');
  }
  function scheduleHangFinish(ms) {
    if (window.setTimeout) hangTimerId = window.setTimeout(function () { hangTimerId = null; finishHangmanUI('eaten'); }, ms);
    else finishHangmanUI('eaten');
  }
  function scheduleHangNext(ms) {
    if (window.setTimeout) hangTimerId = window.setTimeout(hangNextWord, ms);
    else hangNextWord();
  }
  function hangNextWord() {
    hangTimerId = null;
    if (!game || gameType !== 'hangman') return;
    gameMicStop();               /* 2026-12-26 — 다음 단어로 넘어가면 듣던 마이크를 멈춘다 */
    hangLock = false; hangFb = null; hangReveal = false; hangShake = -1;
    hangMsg = ''; hangEat = false; hangEatCount = 0;
    var r = game.next();
    if (r.state === 'done' || game.isDone()) { finishHangmanUI(game.state.finishReason || 'time'); return; }
    /* 2026-12-05 버그 수정 — 정답을 맞혀 gClockPause(true) 로 멈춘 시계를 다음 단어에서 다시 건다.
       이 줄이 없어서 2번 문제부터 2분 시계가 흐르지 않았다. */
    gClockPause(false);
    renderHangman($('gameBody'));
  }
  function finishHangmanUI(reason) {
    gameMicStop();
    if (soloRoundGate('hangman', game, reason || 'time')) return;
    if (finaleStageActive('hangman')) return finaleStageEnd('hangman', game, reason || 'time');
    stopGameTimer();
    if (!game || gameType !== 'hangman') return;
    game.finish(reason || 'time');
    var st = game.state;
    if (unit) Store.submitAttempt(unit.id, { item_id: unit.id + '-hangman', kind: 'game', fmt: 'game', is_correct: st.failed === 0,
      answer_value: String(game.score()), seconds: Math.round(game.elapsed()) });
    var bestNow = window.KorGames.bestOf(unit.id + ':hangman');
    var body = $('gameBody');
    body.innerHTML = '<div class="card pad center" style="padding:30px"><div style="font-size:40px">🍫</div>' +
      '<h2 style="margin:8px 0">' + game.score() + '점!</h2>' +
      '<p class="muted">' + (st.finishReason === 'eaten' ? '간식을 다 먹어서 끝났어요' : '2분 종료') +
      ' · 단어 ' + st.solved + '개 맞힘 · 아쉬운 단어 ' + st.failed + '개</p>' +
      '<p class="small muted">남은 간식 ' + st.snacks + ' / ' + (st.snacksTotal || game.snacks) + '개</p>' +
      '<p class="small muted">최고 기록 ' + bestNow + '점</p>' +
      '<div class="row" style="justify-content:center;margin-top:16px;gap:8px">' +
      '<button class="btn primary" data-g="again">한 번 더</button><button class="btn" data-g="menu">게임 목록</button>' +
      '<button class="btn" data-g="home">학습 목록</button></div></div>';
    bindGameEnd(body);
  }

  /* =====================================================================
     ⭕❌ 3×3 코카와 틱타토 (2026-12-03) — 턴제 대결
     · 빈 칸을 누르면 그 칸의 개념 문제(설명)가 나온다.
     · 2026-12-03 사용자 지정 — 긴 4지선다 보기 대신 **정답 개념어의 초성만** 자음 14버튼으로 친다
       (폰 시스템 키보드 없이 한 화면에 쏙). 맞히면 ⭕, 틀리거나 시간 초과면 **그 칸에 바로 ❌(코카)**가 놓인다
       (2026-12-04 사용자 지시 — 빈칸으로 남기지 않고 코카의 추가 턴 없이 바로 다음 턴).
     · 판 위쪽 코카 — 내가 ⭕를 얻으면 만세(🙌), 틀리거나 시간 초과면 고개 숙여 실망(😢).
     · 칸 문제 하나당 14초(2026-12-03 z7). 먼저 3줄을 완성하면 승리(+300), 판이 꽉 차면 무승부(+50).
     ===================================================================== */
  function tttKokaHtml() {
    var st = (game && game.state) || {};
    /* 2026-12-04 — 3판 2선승: 위 한 줄의 [⭕ 나][❌ 코카] 칩에 현재 승수를 함께 보여 준다 */
    var mood = (tttFb && st.mood) ? st.mood : '';
    var msg = (tttFb && st.moodMsg) ? st.moodMsg : tttStatusText(st);
    var face = mood === 'cheer' ? '🙌' : (mood === 'sad' ? '😢' : '🐾');
    var w = st.wins || { o: 0, x: 0 };
    return '<div class="ttt-koka' + (mood ? ' ' + mood : '') + '">' +
      '<span class="tk-face" aria-hidden="true">' + face + '</span>' + kokaImg('tk-img') +
      '<span class="who">⭕ 나 <b>' + (w.o || 0) + '</b></span><span class="who">❌ 코카 <b>' + (w.x || 0) + '</b></span>' +
      '<span class="tk-msg">' + esc(msg) + '</span>' +
      clockChip('tk-clock', 'tttTimer') + '</div>';
  }
  /* 한 줄 상태 문구 — 3판 2선승이라 지금 몇 판째인지 늘 함께 보여 준다 */
  function tttStatusText(st) {
    var rd = (st.round || 1) + '/3판';
    if (st.done) return st.result === 'win' ? '🏆 2선승 — 네가 이겼어요!' : (st.result === 'lose' ? '😼 코카가 먼저 2승을 챙겼어요' : '🤝 무승부예요');
    if (st.phase === 'roundEnd') return st.result === 'win' ? '🏆 회차 승리! 다음 회차 준비…' : (st.result === 'lose' ? '😼 회차 패배…' : '🤝 회차 무승부');
    if (st.phase === 'between') return st.boardResult === 'win' ? '⭕ 이 판 승리!' : (st.boardResult === 'lose' ? '❌ 코카가 이 판을 가져감' : '🤝 이 판 무승부');
    var quiz = (st.phase === 'quiz' && game) ? game.quizzes[st.cell] : null;
    if (quiz) return rd + ' · 칸 ' + (st.cell + 1) + ' · 초성 ' + quiz.letters.length + '글자';
    return rd + ' · 3판 2선승 · 빈 칸을 눌러요';
  }
  /* 판이 끝난 뒤 결과 한 줄 — 몇 대 몇인지, 다음에 무슨 일이 생기는지 */
  function tttBoardMsg(st) {
    var w = st.wins || { o: 0, x: 0 };
    var head = st.boardResult === 'win' ? '⭕ 이 판은 내 승리!' : (st.boardResult === 'lose' ? '❌ 코카가 이 판을 가져갔어요' : '🤝 이 판은 무승부');
    return head + ' (' + (w.o || 0) + ' : ' + (w.x || 0) + ') · 다음 판 준비…';
  }
  /* 회차(3판 2선승) 결과 한 줄 */
  function tttRoundMsg(st) {
    var w = st.wins || { o: 0, x: 0 };
    var head = st.result === 'win' ? '🏆 회차 승리! (+500)' : (st.result === 'lose' ? '😼 코카가 회차를 가져갔어요' : '🤝 회차 무승부');
    return head + ' (' + (w.o || 0) + ' : ' + (w.x || 0) + ') · 다음 회차 준비…';
  }
  function renderTtt(body) {
    if (!game || gameType !== 'tictactoe') return;
    var st = game.state;
    var quiz = st.phase === 'quiz' ? game.quizzes[st.cell] : (tttFb && tttFb.quiz ? tttFb.quiz : null);
    var winning = st.winLine || [];
    var cells = st.board.map(function (m, i) {
      var cls = 'ttt-cell' + (m === 'o' ? ' o' : m === 'x' ? ' x' : '') + (winning.indexOf(i) >= 0 ? ' win' : '');
      return '<button type="button" class="' + cls + '" data-ttt="' + i + '"' +
        (m || quiz || st.done || st.phase === 'between' ? ' disabled' : '') + '>' + (m === 'o' ? '⭕' : m === 'x' ? '❌' : '') + '</button>';
    }).join('');
    var panel = '';
    if (st.done) {
      panel = '<div class="ttt-quiz"><div class="ttt-empty">' + esc(tttStatusText(st)) + '</div></div>';
    } else if (st.phase === 'between' || st.phase === 'roundEnd') {
      var nxt = st.phase === 'roundEnd' ? '다음 회차 ▶' : '다음 판 ▶';
      panel = '<div class="ttt-quiz"><div class="ttt-empty">' + esc(st.phase === 'roundEnd' ? tttRoundMsg(st) : tttBoardMsg(st)) + '</div>' +
        '<div class="ttt-keys"><button type="button" class="ttt-key go" data-ttn="1" style="grid-column:span 6">' + nxt + '</button></div></div>';
    } else if (quiz) {
      /* 초성 입력 칸을 문제 문장의 빈칸(@@) 자리에 **그대로** 넣는다 → 「2글자」 줄과
         큰 빈칸 박스 줄이 사라져 문제 높이가 절반으로 줄었다(2026-12-03 사용자 지정). */
      /* 채점 직후에는 정답 글자를 빈칸에 그대로 채워 보여 준다(맞힌 글자·정답 모두 학습) */
      var typed = tttFb ? quiz.letters : (st.typed || []);
      var slotHtml = '';
      for (var s = 0; s < quiz.letters.length; s++) {
        slotHtml += '<i class="ttt-slot' + (typed[s] ? ' on' : (s === typed.length ? ' cur' : '')) + '">' + esc(typed[s] || '') + '</i>';
      }
      var slotSpan = '<span class="ttt-slots">' + slotHtml + '</span>';
      var parts = String(quiz.q || '').split('@@');
      var qHtml = parts.length > 1
        ? esc(parts[0]) + slotSpan + esc(parts.slice(1).join(' '))
        : esc(quiz.q || '') + ' ' + slotSpan;
      var keys = game.jamo.map(function (j) {
        return '<button type="button" class="ttt-key" data-ttj="' + j + '"' + (tttFb ? ' disabled' : '') + '>' + j + '</button>';
      }).join('');
      panel = '<div class="ttt-quiz"><div class="ttt-q">' + qHtml + '</div>' +
        '<p class="ttt-fb' + (tttFb ? (tttFb.ok ? ' ok' : ' no') : ' quiet') + '">' + (tttFb
          ? (tttFb.ok ? '✅ 정답! ⭕를 놓았어요 (+100)'
            : (tttFb.timeout ? '⏱ 시간 초과' : '❌ 아쉬워요') + ' · 정답은 <b>' + esc(quiz.a) + '</b> — 코카가 그 칸을 가져갔어요')
          : '&nbsp;') + '</p>' +
        '<div class="ttt-keys">' + keys +
          tttMicKeyHtml(!!tttFb) +
          '<button type="button" class="ttt-key del" data-ttb="1"' + (tttFb ? ' disabled' : '') + '>⌫</button>' +
          '<button type="button" class="ttt-key go" data-ttgo="1"' + (tttFb ? ' disabled' : '') + '>확인</button>' +
        '</div></div>';
    }
    body.innerHTML = tttKokaHtml() +
      '<div class="ttt-board">' + cells + '</div>' + panel;
    body.querySelectorAll('[data-ttt]').forEach(function (n) {
      n.addEventListener('click', function () { pickTttCell(Number(n.getAttribute('data-ttt'))); });
    });
    body.querySelectorAll('[data-ttj]').forEach(function (n) {
      n.addEventListener('click', function () { typeTttJamo(n.getAttribute('data-ttj')); });
    });
    var gmt = body.querySelector('[data-gmic="tictactoe"]');
    if (gmt) gmt.addEventListener('click', function () { startGameMic('tictactoe'); });
    var bk = body.querySelector('[data-ttb]');
    if (bk) bk.addEventListener('click', function () { backTttJamo(); });
    var go = body.querySelector('[data-ttgo]');
    if (go) go.addEventListener('click', function () { submitTtt(); });
    var nx = body.querySelector('[data-ttn]');
    if (nx) nx.addEventListener('click', function () { tttNextBoard(); });
    if ($('gameScore')) $('gameScore').textContent = game.score() + '점';
  }
  function pickTttCell(i) {
    if (!game || gameType !== 'tictactoe' || game.isDone() || tttFb) return;
    if (game.open(i).state !== 'quiz') return;
    gameMicStop();               /* 2026-12-26 — 새 칸 문제를 열면 듣던 마이크를 멈춘다 */
    renderTtt($('gameBody'));
    /* 2026-12-04 — 칸마다 시계를 새로 걸지 않는다. 게임 전체 2분 시계 하나가 계속 흐른다 */
  }
  /* 자음 버튼 — 초성 한 글자 */
  function typeTttJamo(j) {
    if (!game || gameType !== 'tictactoe' || tttFb || game.isDone()) return;
    var r = game.typeJamo(j);
    if (r.state === 'type' || r.state === 'full') renderTtt($('gameBody'));
  }
  function backTttJamo() {
    if (!game || gameType !== 'tictactoe' || tttFb || game.isDone()) return;
    if (game.backJamo().state === 'back') renderTtt($('gameBody'));
  }
  /* 확인 — 친 초성을 채점하고, 맞으면 ⭕·틀리면 코카가 한 수 */
  function submitTtt() {
    if (!game || gameType !== 'tictactoe' || tttFb || game.isDone()) return;
    var r = game.submitJamo();
    if (r.state === 'short') { toast('초성 ' + r.slots + '개를 다 채워요', 'no'); return; }
    if (r.state !== 'ok' && r.state !== 'no') return;
    afterTttTurn(r);
  }
  function afterTttTurn(r) {
    gameMicStop();
    var q = game.quizzes[r.cell];
    tttFb = { ok: r.correct, timeout: !!r.timeout, cell: r.cell, quiz: q };
    beep(r.correct);
    if (r.correct) fx('ok', 100, game.state.combo); else fx('no');
    renderTtt($('gameBody'));
    if (game.isDone()) {
      if (window.setTimeout) tttTimerId = window.setTimeout(function () { finishTttUI('time'); }, 1300);
      else finishTttUI('time');
      return;
    }
    if (r.boardDone) {           /* 판(또는 회차)이 끝났다 — 결과를 잠깐 보여 준 뒤 다음 판/회차 */
      var wait = r.phase === 'roundEnd' ? 1800 : 1500;
      if (window.setTimeout) tttTimerId = window.setTimeout(tttNextBoard, wait);
      else tttNextBoard();
      return;
    }
    if (window.setTimeout) tttTimerId = window.setTimeout(tttSettle, 1200);
    else tttSettle();
  }
  /* 판 결과를 본 뒤 다음 판 — 2선승이 끝났으면 결과 화면으로 */
  function tttNextBoard() {
    tttTimerId = null;
    tttFb = null;
    gameMicStop();
    if (!game || gameType !== 'tictactoe') return;
    if (game.isDone()) { finishTttUI(); return; }
    var r = game.nextBoard();
    if (r.state !== 'next') { renderTtt($('gameBody')); return; }
    renderTtt($('gameBody'));
  }
  /* 칸 문제 제한시간(14초) 초과 — 틀린 것(❌)으로 친다 */
  /* 전체 2분 종료 — 게임 끝(칸 문제 시간 초과는 이제 없다: 전체 시계 하나가 시간을 잰다) */
  function tttTimeout() {
    if (!game || gameType !== 'tictactoe' || game.isDone()) return;
    game.finish('time');
    finishTttUI('time');
  }
  /* 채점 표시를 걷고 다음 수를 둘 수 있게 한다(테스트는 직접 호출) */
  function tttSettle() {
    tttTimerId = null;
    tttFb = null;
    gameMicStop();
    if (game && gameType === 'tictactoe') renderTtt($('gameBody'));
  }
  function finishTttUI(reason) {
    gameMicStop();
    if (soloRoundGate('tictactoe', game, reason || 'time')) return;
    if (finaleStageActive('tictactoe')) return finaleStageEnd('tictactoe', game, reason || 'time');
    stopGameTimer();
    if (!game || gameType !== 'tictactoe') return;
    tttFb = null;
    if (!game.isDone()) game.finish(reason || 'time');
    var st = game.state, w = st.wins || { o: 0, x: 0 };
    if (unit) Store.submitAttempt(unit.id, { item_id: unit.id + '-tictactoe', kind: 'game', fmt: 'game',
      is_correct: st.result === 'win', answer_value: String(game.score()), seconds: Math.round(game.elapsed()) });
    var bestNow = window.KorGames.bestOf(unit.id + ':tictactoe');
    var face = st.result === 'win' ? '🏆' : (st.result === 'lose' ? '😼' : '🤝');
    var msg = st.result === 'win' ? '2선승! 한 줄 완성 — 코카를 이겼어요' : (st.result === 'lose' ? '코카가 먼저 2승을 챙겼어요' : '무승부 — 다음엔 이길 수 있어요');
    var body = $('gameBody');
    body.innerHTML = '<div class="card pad center" style="padding:30px"><div style="font-size:40px">' + face + '</div>' +
      '<h2 style="margin:8px 0">' + game.score() + '점</h2>' +
      '<p class="muted">' + esc(msg) + '</p>' +
      '<p class="muted small">2분 동안 ' + (st.series || 1) + '회차 · 회차 <b>' + (st.matchWins || 0) + '승 ' + (st.matchLosses || 0) + '패</b>' +
        ' · 판 ' + (st.boardWins || 0) + '승 ' + (st.boardLosses || 0) + '패' + (st.draws ? ' · 무승부 ' + st.draws : '') + '</p>' +
      '<p class="small muted">정답 ' + st.correct + '개 · 아쉬운 답 ' + st.wrong + '개' + (st.timeouts ? ' (시간 초과 ' + st.timeouts + ')' : '') + ' · 최고 기록 ' + bestNow + '점</p>' +
      (game.score() >= bestNow && game.score() > 0 ? '<p class="small" style="color:var(--ok);font-weight:900">🎉 개인 최고 기록!</p>' : '') +
      '<div class="row" style="justify-content:center;margin-top:16px;gap:8px">' +
      '<button class="btn primary" data-g="again">한 번 더</button><button class="btn" data-g="menu">게임 목록</button>' +
      '<button class="btn" data-g="home">학습 목록</button></div></div>';
    bindGameEnd(body);
  }
  function bindGameEnd(body) {
    /* 🎮 결과 화면 3D 축하 — 색종이 + 리본. 점수는 머리의 점수 칩, 개인 최고는 화면 문구로 판정한다 */
    var bestLine = !!(body && body.textContent && /개인 최고 기록/.test(body.textContent));
    var scNow = 0;
    if ($('gameScore')) scNow = Number(String($('gameScore').textContent || '').replace(/[^0-9]/g, '')) || 0;
    fx('result', scNow, bestLine);
    /* 2판까지 끝난 개별 게임 — 결과 카드 아래에 두 판 점수·평균을 붙인다 */
    if (SOLO_ROUNDS > 1 && solo && solo.done && !solo.blotted && solo.rounds.length >= SOLO_ROUNDS && body) {
      solo.blotted = true;
      body.innerHTML = body.innerHTML + soloBlockHtml(solo);
      var sum = 0;
      solo.rounds.forEach(function (r) { sum += (r.raw || 0); });
      if ($('gameScore')) { $('gameScore').hidden = false; $('gameScore').textContent = comma(sum) + '점'; }
    }
    body.querySelectorAll('[data-g]').forEach(function (n) {
      n.addEventListener('click', function () {
        var a = n.getAttribute('data-g');
        if (a === 'again') beginSolo(gameType, unit);
        else if (a === 'menu') openGameMenu(unit);
        else if (a === 'home') { setView('home'); refreshHome(); }
      });
    });
  }

  /* =====================================================================
     🔒 학생 진도 잠금 + 🙋 선생님 호출 (2026-12-03)
     사용자 지정: "학생이 로그인하면 원장님이 설정해 둔 배정 단원·진도 순서(진입 → 1차 → 2차
     → 3차 → 4차 → 5차 → 게임/끝판왕)대로 자동 진행되도록 하고, 학생이 임의로 다른 단원/단계/
     설정을 고르거나 건너뛰는 선택 UI는 잠그세요. 상단에 🙋 선생님 호출 버튼을 두고, 누르면
     선생님 인증 창이 떠서 성공 시에만 단원/단계 이동·게임 열기·설정 변경이 잠강 열리게."
     · 배정은 선생님 화면의 '📚 진도 배정' 탭이 학생 설정(kor:settings.assign)에 넣는다.
       배정이 없으면 예전처럼 자유롭게 고른다(설정 전 학생·다른 반을 막지 않는다).
     · 진행 상황은 이 기기에 남긴다(kor.assign.progress.v1) — 같은 폰에서 이어서 하기.
     ===================================================================== */
  var PROG_KEY = 'kor.assign.progress.v1';
  var ASSIGN_STAGES = ['hook', 'concept', 'blank', 'ox', 'mc', 'essay', 'game'];
  var TEACHER_OPEN_MS = 8 * 60 * 1000;      /* 🙋 선생님 허가로 열리는 시간(8분) */
  function sidNow() { var s = sessionStudent(); return s ? String(s.id) : 'anon'; }
  function progAll() {
    try { return JSON.parse(window.localStorage.getItem(PROG_KEY) || '{}') || {}; } catch (e) { return {}; }
  }
  function progOf(uid) {
    var mine = progAll()[sidNow()] || {};
    return mine[uid] || null;
  }
  function setProg(uid, patch) {
    if (!uid) return null;
    var all = progAll(), mine = all[sidNow()] || {};
    var rec = mine[uid] || { lesson: false, game: false, finale: false };
    for (var k in (patch || {})) rec[k] = patch[k];
    rec.at = new Date().toISOString();
    mine[uid] = rec; all[sidNow()] = mine;
    try { window.localStorage.setItem(PROG_KEY, JSON.stringify(all)); } catch (e) {}
    return rec;
  }
  /* 선생님이 저장한 배정을 화면이 쓸 수 있는 모양으로 다듬는다 */
  function normalizeAssign(a) {
    if (!a || !a.units || !a.units.length) return null;
    var units = a.units.filter(function (id) { return !!UNITS[id]; });
    if (!units.length) return null;
    var stages = (a.stages && a.stages.length ? a.stages : ASSIGN_STAGES.slice())
      .filter(function (s) { return ASSIGN_STAGES.indexOf(s) >= 0; });
    if (!stages.length) stages = ASSIGN_STAGES.slice();
    return {
      subject: (a.subject && a.subject !== 'all') ? a.subject : (UNITS[units[0]] || {}).subject,
      units: units, stages: stages,
      finale: a.finale !== false,
      locked: a.locked !== false,
      title: String(a.title || '').slice(0, 30)
    };
  }
  function loadAssign() {
    if (!Store.settingsGet || !sessionStudent()) { assign = null; assignReady = true; return; }
    try {
      Store.settingsGet().then(function (v) {
        assign = normalizeAssign(v && v.assign);
        assignReady = true;
        renderTeacherChrome();
        if (pendingUnit) { var p = pendingUnit; pendingUnit = ''; openUnit(p); return; }
        if (view === 'home') { renderSubjectTabs(); renderUnits(); renderPlan(); }
      }, function () { assignReady = true; });
    } catch (e) { assignReady = true; }
  }
  function teacherOpen() { return teacherOpenUntil > Date.now(); }
  /* 잠금이 실제로 켜져 있는가 — 미리보기·배정 없음·선생님 허가 중에는 잠그지 않는다 */
  function lockedMode() { return !preview && !!assign && assign.locked !== false && !teacherOpen(); }
  function assignUnitDone(uid) { var p = progOf(uid); return !!(p && p.lesson); }
  function currentAssignUnit() {
    if (!assign) return '';
    for (var i = 0; i < assign.units.length; i++) if (!assignUnitDone(assign.units[i])) return assign.units[i];
    return assign.units[assign.units.length - 1] || '';
  }
  function isCurrentUnit(uid) { return !lockedMode() || !assign || uid === currentAssignUnit(); }
  /* 5단계를 마친 단원이면 게임/끝판왕은 배정 순서의 마지막 단계 — 잠그지 않는다 */
  function gameAllowed(u) {
    if (!lockedMode()) return true;
    if (!u) return false;
    var p = progOf(u.id);
    return !!(p && p.lesson);
  }
  function openTeacherModal(why) {
    teacherWhy = String(why || '선생님 비밀번호를 넣으면 단원·단계·게임을 잠시 열 수 있어요.');
    var p = $('teacherWhy'); if (p) p.textContent = teacherWhy;
    var e = $('teacherErr'); if (e) { e.hidden = true; e.textContent = ''; }
    var pw = $('teacherPw'); if (pw) pw.value = '';
    openModal('teacherModal');
    if (pw && pw.focus) { try { pw.focus(); } catch (x) {} }
  }
  function teacherFailCount() {
    try { return Number(window.localStorage.getItem('kor.teacher.fail.v1') || 0) || 0; } catch (e) { return 0; }
  }
  function teacherFailSet(n) { try { window.localStorage.setItem('kor.teacher.fail.v1', String(n)); } catch (e) {} }
  function showTeacherErr(msg) {
    var e = $('teacherErr');
    if (!e) return;
    e.hidden = false; e.textContent = msg || '';
  }
  function doTeacherUnlock() {
    var pw = $('teacherPw') ? String($('teacherPw').value || '').trim() : '';
    if (!pw) { showTeacherErr('선생님 비밀번호를 입력하세요.'); return; }
    if (teacherFailCount() >= 3) { showTeacherErr('비밀번호를 여러 번 틀렸어요. 선생님께 직접 말해 주세요.'); return; }
    var btn = $('teacherOk'); if (btn) btn.disabled = true;
    /* 원장(admin)·부원장(vice) 비밀번호를 차례로 확인 — 둘 중 하나만 맞으면 열린다 */
    var logins = (window.KOR_CONFIG && window.KOR_CONFIG.TEACHER_LOGINS) || ['admin', 'vice'];
    function tryLogin(i, lastErr) {
      if (i >= logins.length) {
        if (btn) btn.disabled = false;
        teacherFailSet(teacherFailCount() + 1);
        showTeacherErr((lastErr && lastErr.message) || '비밀번호가 맞지 않습니다.');
        return;
      }
      Store.unlockStaff(logins[i], pw).then(function (r) {
        if (!r || !r.ok) { tryLogin(i + 1, r); return; }
        if (btn) btn.disabled = false;
        teacherFailSet(0);
        teacherOpenUntil = Date.now() + TEACHER_OPEN_MS;
        var e = $('teacherErr'); if (e) { e.hidden = true; e.textContent = ''; }
        closeModal('teacherModal');
        renderTeacherChrome();
        if (view === 'home') { renderSubjectTabs(); renderUnits(); renderPlan(); }
        else if (view === 'game' && gameMenuShown && unit) openGameMenu(unit);
        toast('🔓 선생님 허가 — 8분 동안 단원·게임을 자유롭게 열 수 있어요.', 'ok');
        ensureTeacherTimer();
      }, function () {
        if (btn) btn.disabled = false;
        showTeacherErr('인증하지 못했어요. 잠시 뒤에 다시 해 주세요.');
      });
    }
    tryLogin(0, null);
  }
  function lockAgain() {
    teacherOpenUntil = 0;
    renderTeacherChrome();
    /* 잠글 때 배정 밖 단원을 공부 중이었으면 배정된 진도로 돌려보낸다 */
    var stepOut = (view === 'lesson' || view === 'game' || view === 'report') && !!unit &&
                  !isCurrentUnit(unit.id) && !gameAllowed(unit);
    if (stepOut) {
      saveSnapshot(); setListLock(false); clearActive();
      setView('home'); refreshHome();
    } else if (view === 'home') {
      renderSubjectTabs(); renderUnits(); renderPlan();
    }
    toast(stepOut ? '선생님 허가가 끝나 배정된 진도로 돌아왔어요.' : '학생 모드 잠금으로 돌아왔어요.', 'ok');
  }
  /* 🙋 버튼 — 잠금이 켜져 있으면 "선생님 호출", 허가 중이면 "잠그기" */
  function renderTeacherChrome() {
    var open = teacherOpen();
    ['teacherBtn', 'teacherBtn2', 'teacherBtn3'].forEach(function (id) {
      var n = $(id);
      if (!n) return;
      n.hidden = preview;            /* 원장님 미리보기는 잠금이 없어 호출 버튼도 숨긴다 */
      /* 세븐 파스텔 — ⋯ 서랍 안의 줄(data-row)은 mactrow 모양을 지킨다 */
      var row = n.hasAttribute && n.hasAttribute('data-row');
      n.className = (row ? 'mactrow teacher-btn' : 'btn ghost sm teacher-btn') + (open ? ' open' : '');
      n.innerHTML = row
        ? (open ? '🔓 선생님 허가 중 <span>누르면 다시 잠가요</span>' : '🙋 선생님 호출 <span>비밀번호 필요</span>')
        : (open ? '🔓<span class="fsl"> 잠그기</span>' : '🙋<span class="fsl"> 선생님</span>');
      n.title = open ? '선생님 허가 중 — 누르면 다시 잠가요' : '선생님 호출(비밀번호 필요)';
    });
  }  function ensureTeacherTimer() {
    if (teacherTimerId) { teacherTimerId(); teacherTimerId = null; }
    if (!teacherOpen()) return;
    teacherTimerId = repeat(function () {
      if (!teacherOpen()) {
        if (teacherTimerId) { teacherTimerId(); teacherTimerId = null; }
        renderTeacherChrome();
        if (view === 'home') { renderSubjectTabs(); renderUnits(); renderPlan(); }
        toast('선생님 허가 시간이 끝나 잠금이 다시 켜졌어요.', 'no');
      } else if (view === 'home' || view === 'lesson' || view === 'game') {
        renderTeacherChrome();
      }
    }, 5000);
  }
  function bindTeacher() {
    ['teacherBtn', 'teacherBtn2', 'teacherBtn3'].forEach(function (id) {
      var n = $(id);
      if (!n) return;
      n.addEventListener('click', function () {
        if (teacherOpen()) return lockAgain();
        openTeacherModal('');
      });
    });
    var ok = $('teacherOk');
    if (ok) ok.addEventListener('click', doTeacherUnlock);
    var pw = $('teacherPw');
    if (pw) pw.addEventListener('keydown', function (e) { if (e.key === 'Enter') doTeacherUnlock(); });
    renderTeacherChrome();
  }

  /* =====================================================================
     암기법 대백과
     ===================================================================== */
  function openEncy(sub) {
    var s = subjectOf(sub || subject);
    setView('ency');
    setAccent(s);                        /* 대백과도 그 과목 1색으로 */
    var list = ENCY[s.id] || [];
    $('encyBody').innerHTML = '<div class="subject-tabs">' + SUBJECTS.map(function (x) {
      return '<button class="stab' + (x.id === s.id ? ' on' : '') + '" data-es="' + x.id + '" style="--sc:' + x.color + ';--sc-soft:' + x.soft + ';--sc-deep:' + (x.deep || x.color) + '">' +
        '<span class="mk">' + x.mark + '</span><span class="nm">' + esc(x.name) + '</span></button>';
    }).join('') + '</div>' +
      list.map(function (e) {
        return '<div class="ency-item"><h4>' + esc(e.title) + '</h4><div class="key">' + esc(e.key) + '</div><p>' + esc(e.body) + '</p>' +
          '<p class="tiny muted" style="margin-top:4px">💡 ' + esc(e.tip) + '</p></div>';
      }).join('') +
      '<div class="card pad" style="margin-top:14px"><b>초1~고3 5단계 커리큘럼</b><div class="stack" style="margin-top:8px">' +
      (window.KOR_CURRICULUM || []).map(function (c) {
        return '<div class="report-row"><b>' + c.step + '단계 · ' + esc(c.grade) + '</b><span>' + esc(c.title) + '</span></div>' +
          '<p class="tiny muted" style="margin:-4px 0 6px 4px">' + esc(c.desc) + '</p>';
      }).join('') + '</div></div>';
    $('encyBody').querySelectorAll('[data-es]').forEach(function (n) {
      n.addEventListener('click', function () { openEncy(n.getAttribute('data-es')); });
    });
  }

  /* =====================================================================
     모달
     ===================================================================== */
  function openModal(id) { var m = $(id); if (m) m.hidden = false; }
  function closeModal(id) { var m = $(id); if (m) m.hidden = true; }
  function bindModals() {
    document.querySelectorAll('[data-close]').forEach(function (n) {
      n.addEventListener('click', function () { closeModal(n.getAttribute('data-close')); });
    });
    var ask = $('askSend');
    if (ask) ask.addEventListener('click', function () {
      var t = $('askText');
      var text = t ? String(t.value || '').trim() : '';
      if (!text) { toast('질문 내용을 적어 주세요.', 'no'); return; }
      raiseAlert('question', { text: text.slice(0, 300), item: currentItemId() });
      if (t) t.value = '';
      closeModal('askModal');
      toast('선생님 화면에 질문을 보냈어요.', 'ok');
    });
    var reasons = [];
    document.querySelectorAll('#errReasons [data-r]').forEach(function (n) {
      n.addEventListener('click', function () {
        var r = n.getAttribute('data-r');
        var i = reasons.indexOf(r);
        if (i >= 0) { reasons.splice(i, 1); n.classList.remove('on'); }
        else { reasons.push(r); n.classList.add('on'); }
      });
    });
    var send = $('errSend');
    if (send) send.addEventListener('click', function () {
      var t = $('errText');
      raiseAlert('problem_error', {
        item: currentItemId(), unit: unit ? unit.id : '',
        reasons: reasons.slice(), note: t ? String(t.value || '').slice(0, 300) : ''
      });
      reasons = [];
      document.querySelectorAll('#errReasons [data-r]').forEach(function (n) { n.classList.remove('on'); });
      if (t) t.value = '';
      closeModal('errModal');
      toast('오류 신고를 보냈어요. 확인 후 고칠게요.', 'ok');
    });
  }

  /* =====================================================================
     부트
     ===================================================================== */
  /* =====================================================================
     원장님·선생님 미리보기 — 자유 이동, 기록·알림·출석 저장 안 함
     ===================================================================== */
  function startPreview(staff) {
    Store.setPreview(true);
    preview = true;
    previewStudent = {
      id: 'preview-admin',
      name: (staff && staff.login_id === 'admin') ? '원장님' : ((staff && staff.name) || '원장님'),
      login_id: (staff && staff.login_id) || 'admin', grade: '', class_name: '미리보기'
    };
    pins = '';
    applyPreviewChrome();
    enterHome();
    toast('원장님·선생님 계정이라 미리보기로 열었어요. 모든 기록은 저장되지 않습니다.', 'ok');
  }
  function endPreview() {
    Store.setPreview(false);
    preview = false;
    hideStamp();
    stopQTimer();
    cancelAutoNext();
    Store.logout().then(function () {
      pins = '';
      if ($('staffPw')) $('staffPw').value = '';
      var box = $('staffLogin'); if (box) box.hidden = true;
      var bn = $('demoBanner'); if (bn) bn.hidden = true;
      ['previewChip', 'previewChip2'].forEach(function (id) { var n = $(id); if (n) n.hidden = true; });
      ['previewJumpBtn', 'gamePrevBtn'].forEach(function (id) { var n = $(id); if (n) n.hidden = true; });
      var out = $('outBtn'); if (out) out.textContent = '하원';
      updateDots(); setView('login');
      toast('미리보기를 끝냈습니다.', 'ok');
    });
  }
  /* =====================================================================
     ▶️ 추천 유튜브 — 2026-12-06 사용자 지시
       "추천유튜브 꽉찬 화면으로 해당 설명으로 넘어가게 / 처음 인트로는 건너뛰고
        강의가 끝나면 바로 본창으로 복귀 (국과사역 마찬가지)"
     · 화면 전체(100vw×100dvh) 오버레이에서 유튜브를 재생한다
     · unit.video.start(초)가 있으면 playerVars.start로 그 지점부터 — 인트로를 건너뛴다
     · unit.video.id가 없으면 그 단원의 검색어(listType=search)로 관련 강의를 바로 띄운다
     · 영상이 끝나면(IFrame API ENDED 또는 postMessage playerState 0) 오버레이를 닫고 본창으로
     ===================================================================== */
  var ytPlayer = null, ytOpen = false, ytApiWait = 0;
  function videoInfo() {
    var v = (unit && unit.video) || {};
    /* data/videos.js — 검색으로 찾아 둔 단원별 실제 강의(없으면 단원 검색어로) */
    var saved = (window.KOR_VIDEOS && unit && window.KOR_VIDEOS[unit.id]) || {};
    return {
      id: String(v.id || v.videoId || saved.id || '').trim(),
      title: v.title || saved.title || '',
      q: String(v.query || (unit && unit.title) || '중학 국어'),
      channel: v.channel || saved.channel || 'YouTube',
      start: Math.max(0, Number(v.start || v.startSec || saved.start || 0) || 0),
      end: Math.max(0, Number(v.end || v.endSec || saved.end || 0) || 0)
    };
  }
  function videoSrc() {
    var v = videoInfo();
    var p = ['autoplay=1', 'playsinline=1', 'rel=0', 'enablejsapi=1', 'modestbranding=1'];
    if (v.start) p.push('start=' + v.start);
    if (v.end) p.push('end=' + v.end);
    try { if (window.location && window.location.origin) p.push('origin=' + encodeURIComponent(window.location.origin)); } catch (e) {}
    if (v.id) return 'https://www.youtube.com/embed/' + encodeURIComponent(v.id) + '?' + p.join('&');
    return 'https://www.youtube.com/embed?' + p.join('&') + '&listType=search&list=' + encodeURIComponent(v.q);
  }
  function ytFullEl() { return $('ytFull'); }
  function closeVideo() {
    var box = ytFullEl(), holder = $('ytFrame');
    if (ytPlayer && ytPlayer.stopVideo) { try { ytPlayer.stopVideo(); } catch (e) {} }
    ytPlayer = null;
    if (holder) holder.innerHTML = '';
    if (box) box.hidden = true;
    ytOpen = false;
    try { document.body.classList.remove('yt-open'); } catch (e) {}
  }
  function ytState(code) {           /* 0 = ENDED → 본창으로 바로 복귀 */
    if (Number(code) === 0 && ytOpen) closeVideo();
  }
  function ensureYtApi(cb) {
    if (window.YT && window.YT.Player) { cb(true); return; }
    if (ytApiWait) return;
    var done = false;
    var prev = window.onYouTubeIframeAPIReady;
    window.onYouTubeIframeAPIReady = function () {
      if (typeof prev === 'function') { try { prev(); } catch (e) {} }
      if (done) return; done = true; cb(true);
    };
    try {
      var sc = document.createElement('script');
      sc.src = 'https://www.youtube.com/iframe_api';
      document.head.appendChild(sc);
    } catch (e) {}
    ytApiWait = window.setTimeout(function () {
      ytApiWait = 0;
      if (done) return; done = true;
      cb(!!(window.YT && window.YT.Player));      /* 4초 안에 안 오면 iframe 폴백 */
    }, 4000);
  }
  function openVideo() {
    var box = ytFullEl(), holder = $('ytFrame'), fail = $('ytFail');
    if (!box || !holder) return;
    closeVideo();
    box.hidden = false;
    ytOpen = true;
    try { document.body.classList.add('yt-open'); } catch (e) {}
    if (fail) fail.hidden = true;
    var v = videoInfo();
    var src = videoSrc();
    var link = $('ytLink');
    if (link) link.href = v.id ? ('https://www.youtube.com/watch?v=' + encodeURIComponent(v.id)) :
      ('https://www.youtube.com/results?search_query=' + encodeURIComponent(v.q));
    /* ① IFrame API — 끝(ENDED)을 정확히 잡는다 */
    ensureYtApi(function (ready) {
      if (!ytOpen) return;
      if (ready && window.YT && window.YT.Player) {
        holder.innerHTML = '';
        var d = document.createElement('div');
        d.id = 'ytPlayerBox';
        holder.appendChild(d);
        var pv = { autoplay: 1, playsinline: 1, rel: 0, modestbranding: 1, enablejsapi: 1 };
        if (v.start) pv.start = v.start;
        if (v.end) pv.end = v.end;
        if (!v.id) { pv.listType = 'search'; pv.list = v.q; }
        try {
          ytPlayer = new window.YT.Player(d, {
            videoId: v.id || undefined,
            playerVars: pv,
            events: {
              onReady: function (e) { try { e.target.playVideo(); } catch (er) {} },
              onStateChange: function (e) { ytState(e && e.data); },
              onError: function () { if (fail) fail.hidden = false; }
            }
          });
          return;
        } catch (e) { ytPlayer = null; }
      }
      /* ② 폴백 — API가 없어도 전체 화면 재생은 된다 */
      holder.innerHTML = '<iframe id="ytPlain" title="추천 유튜브 강의" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" src="' + src + '"></iframe>';
    });
  }
  /* API 없이도 끝을 알 수 있게 — 유튜브가 보내는 정보 메시지(playerState 0)를 받는다 */
  if (window.addEventListener) window.addEventListener('message', function (e) {
    if (!ytOpen) return;
    try { if (String(e.origin || '').indexOf('youtube') < 0) return; } catch (er) { return; }
    var d = e.data;
    try { if (typeof d === 'string') d = JSON.parse(d); } catch (er) { return; }
    if (!d) return;
    var st = (d.info && d.info.playerState !== undefined) ? d.info.playerState : d.playerState;
    if (Number(st) === 0) ytState(0);
  });

  /* 🧪 체험·미리보기 띠 — 2026-12-06 "꽉 찬 화면": 늘 떠 있던 띠를 접고, 👨‍🏫 칩을 눌렀을 때만 연다 */
  function pvMode() { return !!preview || !!window.KOR_DEMO_PREVIEW; }
  function pvBarOpen() { var n = $('demoBanner'); return !!(n && !n.hidden); }
  function pvBarSet(open) {
    var n = $('demoBanner');
    if (n) n.hidden = !open;
    try { document.body.classList.toggle('pv-open', !!open); } catch (e) {}
    var chip = $('previewChip');
    if (chip) chip.textContent = open ? '👨‍🏫 미리보기 ▴' : '👨‍🏫 미리보기 ▾';
  }
  function renderTrialPill() {
    var el = $('trialPill');
    var login = $('dirTrialBtn');
    if (login) login.hidden = !dirDevice();
    if (!el) return;
    if (!dirDevice()) { el.hidden = true; el.innerHTML = ''; return; }
    el.hidden = false;
    el.innerHTML = '<button class="trial-pill' + (preview ? ' on' : '') + '" id="trialPillBtn" type="button" ' +
      'title="원장님 기기 — 누르면 체험모드를 켜고 골니다">🧪 체험모드 ' + (preview ? '켜짐' : '꺼짐') +
      ' <small>' + (preview ? '누르면 끄고 로그인 화면으로' : '누르면 바로 켜기') + '</small></button>';
    var b = $('trialPillBtn');
    if (b) b.addEventListener('click', toggleTrial);
  }
  function toggleTrial() {
    if (preview) { endPreview(); return; }        /* 끄기 — 로그인 화면으로(학생에게 건네기) */
    setDirDevice(true);
    Store.saveDirectorSession({ login_id: 'admin', name: '원장님', role: 'owner' });
    startPreview({ login_id: 'admin', name: '원장님' });
  }
  function applyPreviewChrome() {
    var pv = pvMode();
    ['previewChip', 'previewChip2'].forEach(function (id) { var n = $(id); if (n) n.hidden = !pv; });
    ['previewJumpBtn', 'gamePrevBtn'].forEach(function (id) { var n = $(id); if (n) n.hidden = !pv; });
    pvBarSet(false);
    var out = $('outBtn');
    if (out) out.textContent = preview ? '미리보기 끝내기' : '하원';
    var tx = $('demoText');
    if (tx) tx.textContent = preview ? '👨‍🏫 원장님 미리보기 · 채점·알림·출석 모두 저장되지 않아요.' : '🧪 체험용 화면 · 기록은 이 기기에만 저장돼요.';
    var g = $('demoGame'); if (g) g.hidden = !preview;
    var ex = $('demoExit'); if (ex) ex.textContent = preview ? '미리보기 끝내기' : '체험 끝내기';
    updateSync();
  }
  function menuOpen(){ return pvBarOpen(); }
  function doStaffLogin() {
    var idv = String(($('loginId') && $('loginId').value) || '').trim() || 'admin';
    var pw = String(($('staffPw') && $('staffPw').value) || '').trim();
    if (!pw) { loginError('선생님 비밀번호를 입력하세요.'); return; }
    var btn = $('staffOpen');
    if (btn) btn.disabled = true;
    loginError('');
    /* 🧪 원장님 번호(010-8157-2002)면 서버 계정 없이 이 기기를 '원장님 기기'로 열고
       체험모드 세션을 남긴다 — 폰에서 다시 로그인하지 않는다 (2026-12-14 #73770) */
    if (dirCodeOk(pw)) {
      setDirDevice(true);
      Store.saveDirectorSession({ login_id: 'admin', name: '원장님', role: 'owner' });
      if (btn) btn.disabled = false;
      var box0 = $('staffLogin'); if (box0) box0.hidden = true;
      if ($('staffPw')) $('staffPw').value = '';
      startPreview({ login_id: 'admin', name: '원장님' });
      toast('🧪 원장님 기기로 열었어요. 이제 로그인 없이 체험모드로 바로 들어옵니다.', 'ok');
      return;
    }
    Store.loginStaff(idv, pw).then(function (r) {
      if (!r.ok) { loginError(r.message || '선생님 계정으로 로그인하지 못했습니다.'); if (btn) btn.disabled = false; return; }
      if (btn) btn.disabled = false;
      setDirDevice(true);          /* 선생님 계정으로 연 기기는 원장님 기기로 둔다(?demo=1·한 번에 체험 허용) */
      var box = $('staffLogin'); if (box) box.hidden = true;
      startPreview(r.staff);
    });
  }

  /* =====================================================================
     🧪 처음 온 학생 체험 입장 (2026-12-08 원장님 지시 — 수학·과사역과 같은 규칙)
     로그인 화면 이름 칸에 이름을 쓰고, 전화번호 칸 위 학교 한 칸('부흥중')을 적은 뒤
     한 칸에서 ① 학생 본인 번호 8자리 → ② 엄마(보호자) 번호 8자리를 차례로 받는다.
     · ①을 다 채우면 칸이 비워지고 위에 '학생 010-1234-5678 [수정]' 배지가 생기며 안내가 ②로 바뀐다.
     · 둘 다 채우면 [체험으로 들어가기]가 열린다 — 이름·학교·두 번호로 서버에 체험 학생을 만들고,
       이미 다른 과목에서 체험한 학생이면 같은 기록에 '국어'만 더해진다.
     · 학년·학기는 묻지 않는다(체험에서 연 교재로 선생님 화면 [등록]이 자동으로 잡는다). */
  var tpStu = '';                /* ①에서 받은 학생 본인 번호 8자리 */
  var tpMom = '';                /* ②에서 받은 엄마(보호자) 번호 8자리 */
  function tsSchoolName(){
    var el = $('tsName');
    if (!el) return '';
    /* '해운대초등학교'·'부흥중학교'처럼 길게 써도 '해운대초'·'부흥중'으로 줄인다 */
    return String(el.value || '').replace(/\s+/g, '')
      .replace(/(초등학교|중학교|고등학교)$/, function (m) { return m.charAt(0); })
      .slice(0, 20);
  }
  function tsTidySchool(){
    var el = $('tsName');
    if (!el) return;
    var v = tsSchoolName();
    if (v !== el.value) el.value = v;
  }
  function tsReset(){ if ($('tsName')) $('tsName').value = ''; }
  function tpStage2(){ return !!tpStu; }
  function tpNumEl(){ return $('tpNum'); }
  function tpNarrow(){
    var el = tpNumEl(), w = 0;
    try { w = Number((el && (el.clientWidth || el.offsetWidth)) || 0); } catch (e) { w = 0; }
    if (!w) { try { w = Number(window.innerWidth || 0); } catch (e2) { w = 0; } }
    return !!w && w < 260;
  }
  function tpPlaceholder(){
    var el = tpNumEl();
    if (!el || !el.setAttribute) return;
    var narrow = tpNarrow();
    el.setAttribute('placeholder', tpStage2()
      ? (narrow ? '엄마 번호 8자리' : '엄마(보호자) 번호 뒤 8자리')
      : (narrow ? '본인 번호 8자리' : '학생 본인 번호 뒤 8자리'));
  }
  function trialReady(){
    var name = $('loginId') ? String($('loginId').value || '').trim() : '';
    return !!name && /^\d{8}$/.test(tpStu) && /^\d{8}$/.test(tpMom);
  }
  function trialPaint(){
    var done = $('tpDone'), num = $('tpDoneNum'), step = $('tpStep'), go = $('trialGo');
    var stage2 = tpStage2();
    if (done) done.hidden = !stage2;
    if (num) num.textContent = stage2 ? ('010-' + tpStu.slice(0, 4) + '-' + tpStu.slice(4)) : '';
    if (step){
      step.textContent = stage2 ? '② 엄마' : '① 학생';
      step.className = 'tp-step' + (stage2 ? ' mom' : '');
    }
    tpPlaceholder();
    if (go) go.disabled = !trialReady();
  }
  function tpReset(){
    tpStu = ''; tpMom = '';
    var el = tpNumEl();
    if (el) el.value = '';
    trialPaint();
  }
  function trialGoBtn(busy){
    var go = $('trialGo');
    if (!go) return;
    go.textContent = busy ? '확인 중…' : '체험으로 들어가기';
    go.disabled = busy ? true : !trialReady();
  }
  function trialEnter(){
    var name = $('loginId') ? String($('loginId').value || '').trim() : '';
    if (!name){ loginError('이름을 먼저 입력하세요.'); if ($('loginId')) $('loginId').focus && $('loginId').focus(); return; }
    var school = tsSchoolName();
    if (!school){ loginError('학교 이름을 적어 주세요. (예: 부흥중)'); if ($('tsName')) $('tsName').focus && $('tsName').focus(); return; }
    if (!/^\d{8}$/.test(tpStu)){ loginError('학생 본인 전화번호를 010-1234-5678 처럼 모두 입력하세요.'); return; }
    if (!/^\d{8}$/.test(tpMom)){ loginError('엄마(보호자) 전화번호까지 모두 입력하세요.'); return; }
    trialGoBtn(true);
    loginError('');
    /* 학교·과목 — 입장에 성공하면 학생 설정에 적힌다(학년·학기는 체험 교재로 자동 추론). */
    var prof = { school: school, grade: '', subject: '국어' };
    function afterTrial(res){
      if (res && res.ok){
        var who = (res.student && res.student.name) || name;
        tpReset(); tsReset(); pins = ''; updateDots();
        enterHome();
        toast(who + '님, 국어 체험을 시작합니다!', 'ok');
        return;
      }
      /* 서버가 '한 번 더'를 요청해도 이미 두 번호를 받았으니 같은 번호로 그대로 이어 간다 */
      if (res && res.need_confirm){
        Store.trialLogin(name, tpStu, true, tpMom, prof).then(afterTrial, function () {
          trialGoBtn(false); loginError('로그인하지 못했습니다.');
        });
        return;
      }
      trialGoBtn(false);
      loginError((res && res.message) || '체험 입장을 하지 못했습니다.');
    }
    Store.trialLogin(name, tpStu, true, tpMom, prof).then(afterTrial, function () {
      trialGoBtn(false);
      loginError('로그인하지 못했습니다.');
    });
  }
  function bindTrialEntry(){
    var el = tpNumEl(), go = $('trialGo'), edit = $('tpEdit');
    if (!el) return;
    el.addEventListener('input', function (){
      var v = String(el.value || '').replace(/\D/g, '').slice(0, 8);
      if (el.value !== v) el.value = v;
      if (!tpStage2()){
        if (v.length === 8){                 /* ① 학생 번호를 다 채우면 ② 엄마 번호로 넘어간다 */
          tpStu = v; tpMom = ''; el.value = '';
          trialPaint();
          return;
        }
      } else {
        tpMom = (v.length === 8) ? v : '';
      }
      trialPaint();
    });
    el.addEventListener('keydown', function (e){
      if (e.key === 'Enter' && trialReady()) trialEnter();
    });
    if (edit) edit.addEventListener('click', function (){
      tpReset();
      if (el.focus) el.focus();
    });
    if (go) go.addEventListener('click', trialEnter);
    /* 학교 — 한 칸. 칸을 떠날 때 '해운대초등학교' → '해운대초'로 다듬는다 */
    var sEl = $('tsName');
    if (sEl){
      sEl.addEventListener('change', tsTidySchool);
      sEl.addEventListener('blur', tsTidySchool);
    }
    trialPaint();
    if (window.addEventListener) window.addEventListener('resize', trialPaint);
    var idEl = $('loginId');
    if (idEl) idEl.addEventListener('input', trialPaint);
  }

  /* =====================================================================
     🖨 단원 연습장 인쇄 (2026-12-09 — 원장님 "국어·한자 전용 인쇄 버튼")
     단원 카드의 🖨 를 누르면 그 단원의 개념 정리·빈칸·OX·5지선다·서술형을
     A4 연습장 한 장으로 그려 window.print() 로 바로 인쇄한다.
     · @media print 에서 화면의 다른 요소는 모두 숨기고(#printSheet 만 남긴다)
     · 정답은 맨 뒤 새 장(break-before:page)에 모아 두어 학생용/선생님용으로 같이 쓴다
     · 머리에 이름 쓰는 빈칸과 날짜가 있다 */
  var PRINT_CIRC = ['①', '②', '③', '④', '⑤', '⑥', '⑦', '⑧', '⑨', '⑩'];
  function printDate(){
    var d = new Date();
    return d.getFullYear() + '.' + (d.getMonth() + 1) + '.' + d.getDate();
  }
  function printBlankText(t){
    return String(t === null || t === undefined ? '' : t)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/@@/g, '<span class="pgap"></span>');
  }
  function printUnit(id){
    var u = UNITS[id];
    if (!u) return;
    var old = document.getElementById('printSheet');
    if (old && old.parentNode) old.parentNode.removeChild(old);
    var h = [];
    h.push('<div class="printbar noprint">' +
      '<button class="btn primary sm" id="printGo" type="button">🖨 인쇄하기</button>' +
      '<button class="btn sm" id="printClose" type="button">닫기</button>' +
      '<span>인쇄 대화상자에서 용지를 A4·여백 기본으로 두면 그대로 나옵니다.</span></div>');
    h.push('<div class="psheet-head"><div class="psheet-brand">국어끝판왕</div>' +
      '<h1>' + esc((u.no ? u.no + ' ' : '') + u.title) + '</h1>' +
      '<p>' + esc([u.grade, u.publisher].filter(Boolean).join(' · ')) +
      ' · ' + printDate() + '</p>' +
      '<p class="pname">이름 <span class="pline"></span></p></div>');
    var cons = u.concepts || [];
    if (cons.length){
      h.push('<div class="psec"><h2>① 개념 정리</h2>');
      cons.forEach(function (c){
        h.push('<h3>' + esc(c.h) + '</h3><div class="pbody">' + String(c.b || '') + '</div>');
      });
      h.push('</div>');
    }
    var bl = u.blanks || [];
    if (bl.length){
      h.push('<div class="psec"><h2>② 빈칸 넣기</h2><p class="pnote">㉠ 안에 알맞은 말을 쓰세요.</p><ol class="pqs">');
      bl.forEach(function (b){
        h.push('<li>' + printBlankText(b.text) + '</li>');
      });
      h.push('</ol></div>');
    }
    var ox = u.ox || [];
    if (ox.length){
      h.push('<div class="psec"><h2>③ OX 판단</h2><p class="pnote">맞으면 O, 틀리면 X에 표시하고, 틀린 것은 바르게 고쳐 쓰세요.</p><ul class="pox">');
      ox.forEach(function (o){
        h.push('<li><span class="pmark">O / X</span>' + esc(o.text) + '</li>');
      });
      h.push('</ul></div>');
    }
    var mc = u.mc || [];
    if (mc.length){
      h.push('<div class="psec"><h2>④ 5지선다</h2><ol class="pqs">');
      mc.forEach(function (m){
        h.push('<li>' + esc(m.stem) + '<div class="pch">' +
          (m.choices || []).map(function (c, i){
            return '<span>' + (PRINT_CIRC[i] || (i + 1) + '.') + ' ' + esc(c) + '</span>';
          }).join('') + '</div></li>');
      });
      h.push('</ol></div>');
    }
    var es = u.essay || [];
    if (es.length){
      h.push('<div class="psec"><h2>⑤ 서술형</h2><ol class="pqs">');
      es.forEach(function (e){
        h.push('<li>' + esc(e.prompt) +
          ((e.conditions || []).length ? '<div class="pcond">조건: ' + (e.conditions || []).map(esc).join(' / ') + '</div>' : '') +
          '<div class="pwrite"></div></li>');
      });
      h.push('</ol></div>');
    }
    /* 정답 — 맨 뒤 새 장 */
    h.push('<div class="pans"><h2>정답</h2>');
    if (bl.length){
      h.push('<h3>② 빈칸</h3><ol class="pkey">' + bl.map(function (b){ return '<li>' + esc(b.answer) + '</li>'; }).join('') + '</ol>');
    }
    if (ox.length){
      h.push('<h3>③ OX</h3><ol class="pkey">' + ox.map(function (o){
        return '<li>' + (o.answer ? 'O' : 'X') + (o.why ? ' — ' + esc(o.why) : '') + '</li>';
      }).join('') + '</ol>');
    }
    if (mc.length){
      h.push('<h3>④ 5지선다</h3><ol class="pkey">' + mc.map(function (m){
        return '<li>' + (PRINT_CIRC[m.answerIndex] || ((Number(m.answerIndex) || 0) + 1) + '.') + ' — ' + esc(m.sol || '') + '</li>';
      }).join('') + '</ol>');
    }
    if (es.length){
      h.push('<h3>⑤ 서술형 모범답안</h3><ol class="pkey">' + es.map(function (e){
        return '<li>' + esc(e.model || '') + '</li>';
      }).join('') + '</ol>');
    }
    h.push('</div>');
    var box = document.createElement('div');
    box.id = 'printSheet';
    box.className = 'printsheet';
    box.innerHTML = h.join('');
    document.body.appendChild(box);
    document.body.classList.add('cp-print');
    var go = document.getElementById('printGo');
    var cl = document.getElementById('printClose');
    if (go) go.addEventListener('click', function () { try { window.print(); } catch (e) {} });
    if (cl) cl.addEventListener('click', closePrint);
  }
  function closePrint(){
    var box = document.getElementById('printSheet');
    if (box && box.parentNode) box.parentNode.removeChild(box);
    document.body.classList.remove('cp-print');
  }

  function bindLogin() {
    var pad = $('pinPad');
    /* 2026-12-15 세븐 파스텔 — PIN 숫자 칸을 눌렀을 때만 숫자판이 올라온다(평소 숨김) */
    var dotsBox = $('pinDots'), loginV = $('loginView');
    function padShow(on) {
      if (pad) pad.classList.toggle('on', !!on);
      if (loginV) loginV.classList.toggle('pin-open', !!on);
    }
    if (dotsBox) {
      dotsBox.addEventListener('click', function () { padShow(true); });
      dotsBox.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); padShow(true); }
      });
    }
    /* 처음 온 학생 — 휴대폰 번호 뒤 8자리도 누를 때만 숫자판이 뜨게 */
    if (window.Seven) { var tpEl = $('tpNum'); if (tpEl) Seven.attachNumPad(tpEl); }
    if (pad) pad.querySelectorAll('.key').forEach(function (k) {
      k.addEventListener('click', function () {
        var v = k.getAttribute('data-k');
        if (v === 'clr') pins = '';
        else if (v === 'del') pins = pins.slice(0, -1);
        else if (pins.length < 4) pins += v;
        updateDots();
        if (pins.length === 4) setTimeout(function () { if (pins.length === 4) doLogin(); }, 120);
      });
    });
    var idEl = $('loginId');
    if (idEl) {
      idEl.addEventListener('input', updateDots);
      idEl.addEventListener('keydown', function (e) { if (e.key === 'Enter') { var b = $('loginBtn'); if (b && !b.disabled) doLogin(); } });
    }
    var lb = $('loginBtn');
    if (lb) lb.addEventListener('click', doLogin);
    var tg = $('staffToggle');
    if (tg) tg.addEventListener('click', function () {
      var box = $('staffLogin');
      if (!box) return;
      box.hidden = !box.hidden;
      if (!box.hidden && $('staffPw') && $('staffPw').focus) $('staffPw').focus();
    });
    var so = $('staffOpen');
    if (so) so.addEventListener('click', doStaffLogin);
    var sp = $('staffPw');
    if (sp) sp.addEventListener('keydown', function (e) { if (e.key === 'Enter') doStaffLogin(); });
    /* 🧪 원장님 기기 — 로그인 없이 한 번에 체험모드 (2026-12-14 #73770) */
    var dt = $('dirTrialBtn');
    if (dt) dt.addEventListener('click', function () {
      if (dt.hidden) return;
      setDirDevice(true);
      Store.saveDirectorSession({ login_id: 'admin', name: '원장님', role: 'owner' });
      startPreview({ login_id: 'admin', name: '원장님' });
    });
    renderTrialPill();
  }

  function bindChrome() {
    var b;
    if ((b = $('listBtn'))) b.addEventListener('click', tryList);
    if ((b = $('askBtn'))) b.addEventListener('click', function () { openModal('askModal'); });
    if ((b = $('reportBtn'))) b.addEventListener('click', function () { openModal('errModal'); });
    /* ? 도움말 — 화면마다 같은 모달 하나 (2026-12-09 원장님 지시) */
    ['helpBtn', 'helpBtn2', 'helpBtn3'].forEach(function (id) {
      var h = $(id);
      if (h) h.addEventListener('click', function () { openModal('helpModal'); });
    });
    if ((b = $('fsBtn'))) b.addEventListener('click', toggleFs);
    if ((b = $('gameFs'))) b.addEventListener('click', toggleFs);
    if ((b = $('outBtn'))) b.addEventListener('click', function () {
      if (window.confirm) {
        if (!window.confirm('하원 처리하고 로그아웃할까요? 오늘 학습 기록은 선생님께 전달됩니다.')) return;
      }
      doCheckout();
    });
    if ((b = $('encyBtn'))) b.addEventListener('click', function () { openEncy(subject); });
    if ((b = $('encyBack'))) b.addEventListener('click', function () { setView('home'); refreshHome(); });
    if ((b = $('gameBack'))) b.addEventListener('click', leaveGame);
    document.querySelectorAll('[data-home]').forEach(function (n) { n.addEventListener('click', goHomeNow); });
    if ((b = $('reportHomeTop'))) b.addEventListener('click', function () { setView('home'); refreshHome(); });
    /* 📖 개념어 말풍선 — 바깥(배경)을 누르거나 ✕를 누르면 닫힌다 */
    if ((b = $('termBack'))) b.addEventListener('click', function () { closeTermPop(); });
    if ((b = $('ytClose'))) b.addEventListener('click', function () { closeVideo(); });
    if ((b = $('termPop'))) {
      var tx = b.querySelector('.term-x');
      if (tx) tx.addEventListener('click', function (e) { e.stopPropagation(); closeTermPop(); });
    }
    bindTeacher();          /* 🙋 선생님 호출 버튼 */
    bindModals();
    document.querySelectorAll('#demoBanner [data-jump], .pv-jumps [data-jump]').forEach(function (n) {
      n.addEventListener('click', function () {
        pvBarSet(false);
        if (view !== 'lesson') { toast('단원을 먼저 열어 주세요.', 'no'); return; }
        previewJump(n.getAttribute('data-jump'));
      });
    });
    /* 👨‍🏫 칩 — 미리보기 띠 열기/닫기 */
    document.querySelectorAll('.pv-open').forEach(function (n) {
      n.addEventListener('click', function (e) { e.stopPropagation(); pvBarSet(!pvBarOpen()); });
    });
    if ((b = $('pvClose'))) b.addEventListener('click', function () { pvBarSet(false); });
    var pvj = $('previewJumpBtn');
    if (pvj) pvj.addEventListener('click', function (e) { e.stopPropagation(); pvBarSet(!pvBarOpen()); });
    var pvg = $('gamePrevBtn');
    if (pvg) pvg.addEventListener('click', function (e) { e.stopPropagation(); pvBarSet(!pvBarOpen()); });
    if (document.addEventListener) document.addEventListener('click', function (e) {
      if (!pvBarOpen()) return;
      var t = e.target;
      if (t && t.closest && (t.closest('#demoBanner') || t.closest('.pv-open') || t.closest('#previewJumpBtn') || t.closest('#gamePrevBtn'))) return;
      pvBarSet(false);
    });
    /* 2026-12-26 — 🎤 마이크 모드 토글을 누르면 개념카드 빈칸 말풍선의 [🎤 말로 채우기] 배지도 바로 따라 바뀐다 */
    if (document.addEventListener) document.addEventListener('click', function (e) {
      var t = e && e.target;
      if (!t || !t.closest || !t.closest('#micModeBtn')) return;
      setTimeout(function () {
        if (view !== 'lesson' || !engine || !engine.current) return;
        var st0 = engine.current().stage;
        if (st0 === 'concept' && cloze && !cloze.done) {
          if (!clozeMicOn() && (clozeMic.rec || clozeMic.listening)) clozeMicStop();
          render();
        }
      }, 0);
    }, true);
    if ((b = $('demoGame'))) b.addEventListener('click', function () {
      var gu = unit;
      if (!gu) { for (var uid in UNITS) { if (UNITS[uid].subject === subject) { gu = UNITS[uid]; break; } } }
      if (!gu) { toast('단원 정보를 찾지 못했습니다.', 'no'); return; }
      openGameMenu(gu);
    });
    if ((b = $('demoExit'))) b.addEventListener('click', function (e) {
      if (!preview) return;
      e.preventDefault();
      endPreview();
    });
    var db = $('demoHome');
    if (db) db.addEventListener('click', function () {
      setListLock(false); clearActive(); setView('home'); refreshHome();
    });
  }

  function boot() {
    Store.init();
    /* 배포 버전 표시 — 사용자가 폰에서 최신 버전이 반영됐는지 바로 확인할 수 있게 */
    ['verLogin', 'verHome', 'verGame'].forEach(function (id) { var n = $(id); if (n) n.textContent = BUILD; });
    var m = Store.mode();
    var badge = $('modeBadge');
    if (badge) badge.textContent = m === 'demo' ? '데모 모드(이 기기 저장)' : '서버 연결 · 수학 앱 계정 공유';
    bindLogin();
    bindTrialEntry();
    bindChrome();
    bindWatchers();
    document.querySelectorAll('.modal').forEach(function (mm) {
      mm.addEventListener('click', function (e) { if (e.target === mm) mm.hidden = true; });
    });
    /* 👑 원장 통합 허브 미리보기 — 허브가 ?hub=admin / ?hub=vice 로 이 앱을 열면
       비밀번호 없이 그 자리에서 미리보기로 연다(기록·알림·출석은 저장하지 않는다).
       2026-12-14 #73770 — 허브(koka-parent) 안에서 열렸거나 원장님 기기일 때만 받는다.
       허브 밖에서 주소만 바꿔 넣은 외부인은 로그인 화면으로 간다. */
    var hubRole = '';
    try {
      var hm = String((window.location && window.location.search) || '').match(/[?&]hub=(admin|vice)/);
      if (hm) hubRole = hm[1];
    } catch (e) {}
    function fromHubFrame() {
      try {
        if (window.self === window.top) return false;
        var rf = String((window.document && window.document.referrer) || '');
        return /koka-parent\.vercel\.app|gongbu-hub\.vercel\.app|localhost|127\.0\.0\.1/.test(rf);
      } catch (e) { return false; }
    }
    if (hubRole && !(dirDevice() || localDev() || fromHubFrame())) hubRole = '';
    if (hubRole) {
      startPreview({ login_id: hubRole, name: hubRole === 'vice' ? '부원장님' : '원장님' });
      var wantU0 = '';
      try {
        var mu = String((window.location && window.location.search) || '').match(/unit=([a-z0-9-]+)/);
        if (mu && UNITS[mu[1]]) wantU0 = mu[1];
      } catch (e) {}
      if (wantU0) openUnit(wantU0);
      updateSync();
      return;
    }
    /* 🧪 ?demo=1 — 원장님 기기면 원장님 이름으로 바로 체험모드,
       이 기기 데모(개발·시연)면 예전처럼 데모 학생 minjun 으로 연다. */
    if (window.KOR_DEMO_PREVIEW) {
      if (dirDevice()) {
        var ds0 = Store.session();
        startPreview((ds0 && ds0.staff) || { login_id: 'admin', name: '원장님' });
        try {
          var md0 = String((window.location && window.location.search) || '').match(/unit=([a-z0-9-]+)/);
          if (md0 && UNITS[md0[1]]) openUnit(md0[1]);
        } catch (e) {}
        updateSync();
        return;
      }
      applyPreviewChrome();   /* 띠는 접힌 채, 👨‍🏫 칩으로만 연다 */
      if (!Store.session()) {
        Store.loginStudent('minjun', '1234').then(function (r) {
          if (r && r.ok) {
            enterHome();
            try {
              var mm = String((window.location && window.location.search) || '').match(/unit=([a-z0-9-]+)/);
              if (mm && UNITS[mm[1]]) openUnit(mm[1]);
            } catch (e) {}
          }
        });
        return;
      }
    }
    var wantUnit = '';
    try {
      var mm0 = String((window.location && window.location.search) || '').match(/unit=([a-z0-9-]+)/);
      if (mm0 && UNITS[mm0[1]]) wantUnit = mm0[1];
    } catch (e) {}
    var sess = Store.restoreSession();
    if (sess && sess.role === 'student') {
      enterHome();
      if (wantUnit) openUnit(wantUnit, true);
      else if (!autoResume()) { /* 홈 유지 */ }
    } else if (sess && sess.role === 'staff') {
      /* 선생님·원장님 계정으로 이미 들어와 있으면 미리보기로 바로 연다 */
      startPreview(sess.staff);
      if (wantUnit) openUnit(wantUnit);
    } else {
      setView('login');
      if (window.matchMedia) {
        try { if (window.matchMedia('(display-mode: standalone)').matches) toast('홈 화면에 추가된 앱으로 열렸어요.', 'ok'); } catch (e) {}
      }
    }
    updateSync();
  }

  /* 체험(?demo=1) 화면에서만 — 단계를 바로 열어 보는 안내용 도구 */
  function previewJump(stage) {
    if (!engine || !(window.KOR_DEMO_PREVIEW || preview)) return false;
    var S2 = engine.S();
    if (stage === 'concept') { S2.concept.idx = 0; }
    if (stage === 'blank') { S2.blank.queue = (unit.blanks || []).map(function (x) { return x.id; }); S2.blank.pos = 0; }
    if (stage === 'ox') { S2.ox.idx = 0; S2.ox.phase = 'ask'; S2.ox.tries = 0; S2.ox.fixTries = 0; }
    if (stage === 'mc') { S2.mc.idx = 0; S2.mc.phase = 'ask'; S2.mc.tries = 0; S2.mc.hint = 0; S2.mc.hintMiss = 0;
      S2.mc.split = {}; S2.mc.splitMiss = 0; S2.mc.cause = ''; S2.mc.whatIfOk = false; S2.mc.related = []; S2.mc.rqi = 0; S2.mc.recallOk = false; S2.mc.solvedBy = ''; }
    if (stage === 'essay') { S2.essay.idx = 0; }
    S2.stage = stage;
    last = null; lastAct = ''; essayDraft = ''; missKey = '';
    cancelAutoNext(); hideStamp(); stopQTimer(); qTimer.blocked = '';
    saveSnapshot(); render();
    return true;
  }

  if (document.readyState === 'loading' && document.addEventListener) {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }

  /* 테스트·디버그용 최소 노출 */
  window.KorApp = {
    state: function () { return { view: view, subject: subject, unit: unit ? unit.id : null, elapsed: elapsed, listLocked: listLocked }; },
    setView: setView,   /* 2026-12-18 모의고사 화면 전환 (js/mock.js) */
    openUnit: openUnit, home: function () { setView('home'); refreshHome(); },
    render: render, tryList: tryList, doCheckout: doCheckout, answer: handleAct,
    engine: function () { return engine; }, setSubject: function (s) { subject = s; renderSubjectTabs(); renderUnits(); },
    login: doLogin, pins: function (p) { pins = p; updateDots(); },
    staffLogin: doStaffLogin, endPreview: endPreview,
    previewOn: function () { return preview; },
    openEncy: openEncy, startGame: startGame, restore: autoResume, previewJump: previewJump,
    /* 🔁 누적오답 — 화면·전수 확인용 (2026-12-07) */
    review: function () { return RV && reviewState ? RV.summary(reviewState) : null; },
    reviewState: function () { return reviewState; },
    reviewDueList: function (stage, keepPrev) { return rvDueItems({ stage: stage || '', keepPrev: !!keepPrev }); },
    reviewArchived: function (stage, keepPrev) { return RV && reviewState ? RV.archived(reviewState, { studentStage: stage || '', keepPrev: !!keepPrev }) : 0; },
    reviewTerms: function (stage, keepPrev) { return RV && reviewState ? RV.byTerm(reviewState, stage || '', !!keepPrev) : []; },
    finish: finish, wrongToday: function () { return wrongToday.slice(); },
    /* 2026-12-09 — 풀이 읽기 시간 확인용 */
    after: function (res, act) { return after(res, act); }, goNext: goNext,
    explainLog: function () { return exLog.slice(); }, hold: function () { return { key: hold.key, active: holdActive() }; },
    finalTest: function () { return finalTest; },
    /* 📖 지그재그 구멍 — 화면·전수 확인용 (2026-12-06) */
    cloze: function () {
      if (!cloze) return null;
      var b = cloze.blanks[cloze.active] || null, bad = [];
      cloze.blanks.forEach(function (x) { if (x.state === 'bad') bad.push(x.term); });
      return { key: cloze.key, letters: cloze.letters, done: cloze.done, ok: cloze.ok,
               targets: cloze.blanks.map(function (t) { return t.term; }),
               active: cloze.active, phase: cloze.phase, round: cloze.round, wrong: cloze.wrong,
               queue: cloze.queue.slice(), qi: cloze.qi, bad: bad,
               tiles: b ? b.tiles.slice() : [], used: b ? b.tiles.map(function () { return false; }) : [],
               cells: b ? b.chars.slice() : [],
               blanks: cloze.blanks.map(function (x) {
                 return { no: x.no, term: x.term, letters: x.letters, base: x.base, chars: x.chars.slice(),
                          tiles: x.tiles.slice(), used: x.tiles.map(function () { return false; }), state: x.state, piece: x.piece,
                          para: (x.para == null ? x.piece : x.para), s: x.s, e: x.e };
               }) };
    },
    clozeSolve: clozeSolve, clozePlace: placeClozeTile, clozeReturn: returnClozeCell,
    clozeMic: function () { return { on: clozeMicOn(), listening: !!clozeMic.listening, hasRec: !!clozeMic.rec }; },
    clozeStart: function () { var c = engine && engine.current(); var ok2 = startCloze(c); if (ok2) render(); return ok2; },
    clozeTargetsFor: function (id, idx) {
      var u = unitOf(id);
      if (!u || !u.concepts || !u.concepts[idx]) return null;
      var core = coreTermsOf(u.concepts[idx]);
      return clozeTargets(u.concepts[idx].b, core).map(function (t) {
        return { term: t.term, letters: t.letters, inB: t.inB, para: t.para, piece: t.piece, s: t.s, e: t.e };
      });
    },
    /* 근거 문장 상태 — 화면·전수 확인용 */
    evidence: function () {
      var cu = engine && engine.current();
      if (!cu || cu.stage !== 'concept' || !cu.item || !cu.item.evidence) return null;
      var ev = cu.item.evidence, n = ev.passage.length, s = 0, i;
      for (i = 0; i < n; i++) if (evSeen[i]) s += 1;
      return { n: n, seen: s, left: n - s, locked: Date.now() < evLockUntil, cooldown: evCooldownMs() };
    },
    evidenceTouch: function (i) {
      var cu = engine && engine.current();
      if (!cu || cu.stage !== 'concept') return false;
      var node = { getAttribute: function () { return String(i); } };
      handleAct('ev', node, null);
      return true;
    },
    /* ▶️ 추천 유튜브 전체 화면 — 테스트가 열기·주소·끝(ENDED) 복귀를 직접 확인한다 */
    video: function () { return { open: ytOpen, src: ytOpen ? videoSrc() : '', info: videoInfo() }; },
    openVideo: openVideo, closeVideo: closeVideo, videoState: ytState,
    /* 게임 고르기 화면 — 테스트가 메뉴 카드(6~7종)를 직접 확인할 수 있게 노출 */
    openGameMenu: openGameMenu, gameList: function (u) { return gameList(u || unit || {}); },
    goHome: goHomeNow, backToLesson: backToLesson, gameFrom: function () { return gameFrom; },
    /* 게임 확인용 — 스피드 보기 선택·채점 표시·다음 문항을 테스트가 직접 돌려 볼 수 있게 노출 */
    game: function () { return game; }, gameType: function () { return gameType; },
    advanceSprint: advanceSprint,
    sprintFeedback: function () { return sprintFb ? { ok: sprintFb.ok, pick: sprintFb.pick, timeout: !!sprintFb.timeout } : null; },
    matchAdvance: afterMatch, matchFinish: finishMatchUI, matchClear: clearMatchFlash, matchLines: mzDrawLines,
    matchFlash: function () { return matchFlash ? { ok: matchFlash.ok, left: matchFlash.left, right: matchFlash.right } : null; },
    /* 2026-12-03 새 게임 3종 — 반짝임·채점 표시를 걷는 타이머를 테스트가 직접 돌린다 */
    memoryUnlock: memoryUnlock, memoryResolveWrong: memoryResolveWrong,
    hangNext: hangNextWord, tttSettle: tttSettle, tttFinish: finishTttUI, tttNextBoard: tttNextBoard,
    timelineShuffle: timelineShuffle, timelineNextRound: timelineNextRound,
    sprintFinish: finishSprintUI, hangFinish: finishHangmanUI,
    /* 2026-12-03 개선 5종 — 20초 외우기 · 공통 0.01초 시계 · 초성 입력 · 나가기 */
    memoryStartPlay: memoryStartPlay, memoryPreviewDone: memoryPreviewDone, memoryTimeout: memoryTimeout,
    memoryNextSet: memoryNextSet,
    gClockTick: gClockTick, gClockFire: gClockFire, gClockAdd: gClockAdd,
    gClockState: function () { return { left: gClockLeft(), leftInt: gclk.left, active: gclk.active, limit: gclk.limit, label: gclk.label, paused: gclk.paused, kind: gclk.kind }; },
    gClockText: gClockText,
    typeTttJamo: typeTttJamo, backTttJamo: backTttJamo, submitTtt: submitTtt, tttTimeout: tttTimeout,
    timelineTimeout: timelineTimeout, hangTimeout: hangmanTimeout,
    hangEatState: function () { return { eat: hangEat, msg: hangMsg, count: hangEatCount }; },
    leaveGame: leaveGame,
    /* 🎈 풍선 터트리기 — 상승(rAF) 대신 테스트가 직접 시간을 넘기고 다음 문제로 넘긴다 */
    balloonTick: balloonTick, balloonAdvance: afterBalloon, balloonFinish: finishBalloonUI,
    balloonLooping: function () { return !!balloonRaf; },
    balloonIntroOut: function () { var el = $('bIntro'); return !!(el && el.classList.contains('out')); },
    /* 제한시간·자동 넘김 — 화면 확인과 테스트가 직접 돌려 볼 수 있게 노출 */
    tickQuestionTimer: function (by) { return tickQTimer(by); },
    timerState: function () { return { key: qTimer.key, left: qTimer.left, limit: qTimer.limit, active: qTimer.active, shown: qTimerLeft() }; },
    timerText: function () { var el = $('qTimerTop'); return el ? el.textContent : ''; },
    timerPaint: paintQTimer,
    timerLimits: limits, loadLimits: loadLimits,
    autoPending: autoPending, fireAutoNext: fireAutoNext,
    autoDelay: function () { return AUTO_NEXT_MS; },
    stampShown: function () { var el = $('stampMark'); return !!(el && !el.hidden && String(el.className).indexOf('show') >= 0); },
    hundredShown: function () { var el = $('hundredMark'); return !!(el && !el.hidden); },
    hundredText: function () { var el = $('hundredLabel'); return el ? el.textContent : ''; },
    hideHundred: hideHundred,
    missStarShown: function () { return !!$('lessonBody').querySelector('.missstar'); },
    lastAct: function () { return lastAct; },
    attempts: function () { return myAttempts.slice(); },   /* 검사용 — 오늘 기록까지 포함한 학생 기록 */
    briefing: maybeSendBriefing, report: sendReport,
    padFinish: padFinish,
    /* 👑 끝판왕 · 🔒 진도 잠금 · 🙋 선생님 호출 — 화면 확인과 테스트가 직접 돌려 볼 수 있게 */
    startFinale: startFinale, finaleNext: finaleNext, finaleQuit: finaleQuit, clearFinale: clearFinale,
    /* 🔁 개별 게임 2판 — 화면 확인·테스트용 */
    beginSolo: beginSolo, soloNext: soloNextRound, soloClear: clearSolo, soloSummaryMs: function () { return SOLO_SUMMARY_MS; },
    soloState: function () {
      return solo ? { type: solo.type, round: solo.rounds.length, rounds: solo.rounds.map(function (r) { return { raw: r.raw, total: r.total }; }),
                      done: solo.done, unit: solo.unit ? solo.unit.id : '', prev: solo.prev ? solo.prev.slice() : null } : null;
    },
    finaleStages: function (u) { return finaleStages(u || unit || {}); },
    finaleState: function () {
      return finale ? { idx: finale.idx, stages: finale.stages.slice(), results: finale.results.map(function (r) { return r.total; }),
                        done: finale.done, unit: finale.unit ? finale.unit.id : '' } : null;
    },
    finaleResult: function () { return finale && finale.done ? { results: finale.results.slice() } : null; },
    assign: function () { return assign; }, assignReady: function () { return assignReady; },
    loadAssign: loadAssign, locked: lockedMode, currentUnit: currentAssignUnit,
    gameAllowed: function (u) { return gameAllowed(u || unit); },
    teacherOpen: teacherOpen, openTeacher: openTeacherModal, teacherUnlock: doTeacherUnlock, teacherLock: lockAgain,
    setProg: setProg, progOf: progOf,
    rankOf: function (uid) { return window.KorGames.rankTop(uid || (unit ? unit.id : ''), 5); },
    comma: comma
  };

  /* ================================================================
     🎨 미니앱 스타일 홈 — 한 줄 카드 · 계층 드릴다운 (2026-12-12 원장님 지시)
       수학 앱(work/academy-web)과 같은 구성: ≡ · ⋯ · {이름}의 오늘의 학습 ·
       [− 교재 +] 스테퍼 · 한 줄 메뉴 · 드릴다운 · [나가기]는 직전 카테고리로.
     ================================================================ */
  var mini = { lv: '', cat: '', area: '', due: -1, grade: '' };

  /* 영역별 — 초·중·고를 가로지르는 국어 갈래 7개 */
  var MINI_AREAS = [
    { key: 'word', name: '어휘·맞춤법', icon: '📝', ids: ['ele-vocab'],
      desc: '헷갈리는 맞춤법과 기초 어휘' },
    { key: 'gram', name: '문법', icon: '🧩', ids: ['mid-grammar', 'mid-bs-2-1'],
      desc: '음운·품사, 피동·인용 표현' },
    { key: 'lit', name: '문학', icon: '📚', ids: ['mid-lit', 'mid-bs-1-2'],
      desc: '표현법·시점·갈등, 작품 감상' },
    { key: 'read', name: '읽기·독해', icon: '📖', ids: ['ele-read', 'mid-bs-1-1', 'hig-reading'],
      desc: '중심 문장·근거 찾기, 구조 독해' },
    { key: 'write', name: '쓰기', icon: '✏️', ids: ['mid-bs-3-1', 'mid-bs-3-2'],
      desc: '설명·논증 방법과 글쓰기' },
    { key: 'talk', name: '듣기·말하기', icon: '🗣️', ids: ['mid-bs-4-1', 'mid-bs-4-2'],
      desc: '듣기·말하기 점검, 발표' },
    { key: 'media', name: '매체', icon: '📺', ids: ['mid-bs-2-2'],
      desc: '매체 자료의 재현 방식' }
  ];

  function miniHasBatchim(w) {
    var s = String(w || '').replace(/\\s+/g, '');
    if (!s) return null;
    var c = s.charCodeAt(s.length - 1);
    if (c < 0xAC00 || c > 0xD7A3) return null;
    return (c - 0xAC00) % 28 !== 0;
  }
  function miniVocative(name) {
    var n = String(name || '').trim();
    if (!/^[가-힣]+$/.test(n)) return n || '친구';
    if (n.length === 3) n = n.slice(1);
    else if (n.length === 4 && ['남궁', '황보', '제갈', '선우', '독고', '사공'].indexOf(n.slice(0, 2)) >= 0) n = n.slice(2);
    var b = miniHasBatchim(n);
    return b === null ? n : n + (b ? '아' : '야');
  }
  function $all(sel) { return Array.prototype.slice.call(document.querySelectorAll(sel)); }
  /* 2026-12-24 차콜×골드 홈 — 픽사풍 3D 아이콘 (assets/cg-icons/*.webp · 320px 투명 WebP) */
  function cgIcon(name) {
    return '<img class="cg3d" src="assets/cg-icons/' + name + '.webp?v=20261224a" alt="" aria-hidden="true" draggable="false">';
  }
  var CG_SUB_ICON = { ele: 'sprout', mid: 'notebook', hig: 'trophy' };
  function miniRow(o) {
    var tag = o.tag || 'button';
    return '<' + tag + ' class="mrow' + (o.cls ? ' ' + o.cls : '') + '" ' + (o.attr || '') +
      (tag === 'button' ? ' type="button"' : '') + (o.style ? ' style="' + o.style + '"' : '') + '>' +
      '<span class="ic' + (o.ic2 ? ' ' + o.ic2 : '') + '">' + (o.icon || '📘') + '</span>' +
      '<span class="mt"><b>' + o.title + '</b>' +
        (o.desc ? '<span class="md">' + o.desc + '</span>' : '') + '</span>' +
      (o.extra || '') +
    '</' + tag + '>';
  }
  function miniCrumb(parts) {
    return parts.map(function (p, i) {
      return i === parts.length - 1 ? '<span class="cur">' + esc(p) + '</span>' : esc(p);
    }).join('<span class="sep">·</span>');
  }
  function miniUnitsOf(sb) {
    var s = subjectOf(sb);
    var ids = (s.units || []).filter(function (id) { return UNITS[id]; });
    if (!ids.length) ids = Object.keys(UNITS).filter(function (k) { return UNITS[k].subject === sb; });
    return ids;
  }
  function miniBookOf(id) {
    var u = UNITS[id];
    return String((u && u.book) || '공통');
  }
  function miniGradeRank(g) {
    var s = String(g || '');
    var m = s.match(/^중\\s*(\\d)/); if (m) return 10 + Number(m[1]);
    m = s.match(/^고\\s*(\\d)/); if (m) return 20 + Number(m[1]);
    m = s.match(/^초\\s*(\\d)/); if (m) return Number(m[1]);
    return 5;
  }
  function miniOrdered(ids) {
    return ids.slice().sort(function (a, b) {
      var ua = UNITS[a], ub = UNITS[b];
      if (!ua || !ub) return 0;
      var d = miniGradeRank(ua.grade) - miniGradeRank(ub.grade);
      if (d) return d;
      return String(ua.no || '').localeCompare(String(ub.no || ''));
    });
  }
  /* 2026-12-12 #62611 — 스테퍼는 학년 하나만 (교재 칩 대신 학년으로 거른다) */
  function miniGradeRank(g) {
    var x = String(g || '');
    var m = x.match(/^초\s*(\d)/); if (m) return Number(m[1]);
    m = x.match(/^중\s*(\d)(?:\s*-\s*(\d))?/); if (m) return 10 + Number(m[1]) + (m[2] ? Number(m[2]) / 10 : 0);
    m = x.match(/^고\s*(\d)/); if (m) return 20 + Number(m[1]);
    return 30;
  }
  function miniGradeHit(label, grade) {
    var a = String(label || ''), b = String(grade || '');
    if (!a || !b) return false;
    if (a === b) return true;
    var ra = a.match(/^([초중고])(\d)\s*~\s*(\d)?/);
    if (ra) {
      var base = ra[1], from = Number(ra[2]), to = Number(ra[3] || ra[2]);
      for (var i = from; i <= to; i++) if (b === base + i) return true;
      return false;
    }
    return false;
  }
  function miniGradeList(sb) {
    var ids = miniUnitsOf(sb);
    var out = [], seen = {};
    ids.forEach(function (id) {
      var g = String(UNITS[id] && UNITS[id].grade || '');
      if (!g || seen[g]) return;
      seen[g] = 1; out.push(g);
    });
    out.sort(function (a, b) { return miniGradeRank(a) - miniGradeRank(b); });
    return out.length ? out : ['중1'];
  }
  function miniGradeDefault(sb) {
    var st = sessionStudent() || {};
    var g = String(st.grade || '').trim();
    var list = miniGradeList(sb);
    if (g) {
      for (var i = 0; i < list.length; i++) if (miniGradeHit(list[i], g)) return list[i];
    }
    return list[0];
  }
  function miniIdsForGrade(sb) {
    var g = mini.grade || miniGradeDefault(sb);
    var all = miniUnitsOf(sb);
    var hit = all.filter(function (id) { return miniGradeHit(String(UNITS[id] && UNITS[id].grade || ''), g); });
    return hit.length ? hit : all;
  }
  function miniCurProc(sb) {
    var groups = procGroups(miniUnitsOf(sb));
    var cur = procSel[sb];
    if (!cur || (cur !== 'all' && !groups.some(function (x) { return x.key === cur; }))) {
      cur = defaultProc(groups, miniUnitsOf(sb));
      procSel[sb] = cur;
    }
    return cur;
  }
  function miniIdsForProc(sb) {
    var groups = procGroups(miniUnitsOf(sb));
    var cur = miniCurProc(sb);
    if (cur === 'all') return miniUnitsOf(sb);
    for (var i = 0; i < groups.length; i++) if (groups[i].key === cur) return groups[i].units;
    return miniUnitsOf(sb);
  }
  function miniProgressOf(id) {
    var st = unitStats(id);
    var p = progOf(id);
    if (p && p.lesson) return '5단계 완료';
    if (st.attempts) return '기록 ' + st.attempts + '문제';
    return '새 단원';
  }
  /* ================= 2026-12-24 영어끝판왕식 단원 카드 =================
     원장님: "카드 디자인은 영어가 좋네 수학과 다른 과목들 영어처럼 바꿔줘"
     · 왼쪽 학년군 주색 세로 띠 + 연한 번호 박스(Ⅰ · 01 …) + 진한 제목/부제 + 오른쪽 알약(시작 · N% · 완료)
     · 진행률 = 이 단원의 본문 문항(빈칸·OX·객관식·서술형) 중 한 번이라도 푼 문항 비율 */
  function miniDonePctOf(id) {
    var u = UNITS[id];
    if (!u) return 0;
    var total = itemCount(u);
    if (!total) return 0;
    var mine = {};
    myAttempts.forEach(function (a) { if (a.course_id === id && a.item_id) mine[a.item_id] = 1; });
    var n = 0;
    ['blanks', 'ox', 'mc', 'essay'].forEach(function (k) {
      (u[k] || []).forEach(function (it) { if (it && mine[it.id]) n += 1; });
    });
    return Math.min(100, Math.round(n * 100 / total));
  }
  function miniGoOf(id) {
    var p = progOf(id);
    if (p && p.lesson) return { text: '완료', done: true };
    var pct = miniDonePctOf(id);
    if (pct <= 0) return { text: '시작', done: false };
    return { text: pct + '%', done: pct >= 100 };
  }
  function miniUnitRow(id) {
    var u = UNITS[id];
    if (!u) return '';
    var s = subjectOf(u.subject);
    var badge = u.no || '·';
    var long = String(badge).length > 2;
    var go = miniGoOf(id);
    /* 줄 전체가 누르는 자리(div) — 안에 인쇄 단추를 따로 둘 수 있게 버튼 대신 div */
    return miniRow({
      tag: 'div', cls: 'cg-unit',
      attr: 'data-unit="' + esc(id) + '"',
      icon: esc(badge), ic2: 'badge' + (long ? ' long' : ''),
      style: '--sc:' + esc(s.color || '#2C4478'),
      title: esc(u.title),
      desc: esc(u.grade || '') + ' · ' + itemCount(u) + '문항' + (miniBookOf(id) !== '공통' ? ' · ' + esc(miniBookOf(id)) : ''),
      extra: '<span class="cg-go' + (go.done ? ' done' : '') + '">' + go.text + '</span>' +
        '<button class="mprint" type="button" data-print="' + esc(id) + '" title="이 단원 연습장 인쇄" aria-label="연습장 인쇄">🖨</button>'
    });
  }
  function miniBindUnits(mode) {
    $all('#courseGrid [data-unit]').forEach(function (b) {
      b.addEventListener('click', function (e) {
        var t = e.target;
        if (t && t.closest && t.closest('[data-print]')) return;
        var id = b.getAttribute('data-unit');
        if (mode === 'game') { if (UNITS[id]) openGameMenu(UNITS[id]); return; }
        openUnit(id);
      });
    });
    $all('#courseGrid [data-print]').forEach(function (b) {
      b.addEventListener('click', function (e) {
        if (e && e.stopPropagation) e.stopPropagation();
        printUnit(b.getAttribute('data-print'));
      });
    });
  }

  /* ① 환영 카드 */
  function miniWelcome() {
    var el = $('welcomeCard');
    if (!el) return;
    var st = sessionStudent();
    if (!st) { el.hidden = true; el.innerHTML = ''; return; }
    var name = String(st.name || '학생');
    var hello = preview
      ? '안녕하세요 ' + name + '! 오늘 하루도 열심히 공부해보자~ 화이팅'
      : '안녕 ' + miniVocative(name) + ' 오늘 하루도 열심히 공부해보자~ 화이팅';
    var pick = miniPlanUnit();
    if (mini.due < 0) miniDueCount();
    function flow(label, sub, on, act) {
      return '<button class="fb' + (on ? ' on' : '') + '" type="button" data-flow="' + act + '">' +
        '<b>' + label + '</b><small>' + sub + '</small></button>';
    }
    var dueN = mini.due < 0 ? 0 : mini.due;
    el.innerHTML = '<div class="wcard">' +
        '<div class="wc-h"><span class="wc-ic">🌱</span><b>' + esc(name) + '의 오늘의 학습</b></div>' +
        '<div class="wc-hello">' + esc(hello) + '</div>' +
        '<div class="wc-flow">' +
          flow('누적오답', mini.due < 0 ? '확인 중' : (dueN ? dueN + '문항' : '없음'), dueN > 0, 'due') +
          '<span class="fa">→</span>' +
          flow('본학습', pick ? '오늘의 단원' : '단원 고르기', !!pick, 'study') +
          '<span class="fa">→</span>' +
          flow('게임', pick ? '그 단원으로' : '단원 고르기', false, 'game') +
        '</div>' +
      '</div>';
    el.hidden = (mini.lv !== '');
    $all('#welcomeCard [data-flow]').forEach(function (b) {
      b.addEventListener('click', function () {
        var a = b.getAttribute('data-flow');
        var u = miniPlanUnit();
        if (a === 'due') { miniReviewStart(); return; }
        if (!u) { toast('단원 목록에서 단원을 먼저 골라 주세요.', 'ok'); return; }
        if (a === 'study') openUnit(u.id);
        else if (a === 'game') openGameMenu(UNITS[u.id] || u);
      });
    });
  }
  function miniPlanUnit() {
    if (lockedMode() && assign) {
      var cur = currentAssignUnit();
      return UNITS[cur] || null;
    }
    var ids = miniUnitsOf(subject).filter(function (id) { return UNITS[id]; });
    var today = U.dayKey();
    for (var i = 0; i < ids.length; i++) {
      var has = myAttempts.some(function (a) { return a.course_id === ids[i] && !!a.created_at && U.dayKey(a.created_at) === today; });
      if (!has) return UNITS[ids[i]];
    }
    return UNITS[ids[0]] || null;
  }
  function miniDueCount() {
    if (!RV) { mini.due = 0; return; }
    rvCtx().then(function (ctx) {
      var list = ctx ? rvDueItems(ctx) : [];
      var changed = (mini.due !== list.length);
      mini.due = list.length;
      if (changed && view === 'home') miniRender();
    }).catch(function () { mini.due = 0; });
  }
  function miniReviewStart() {
    if (!RV) { toast('복습을 불러오지 못했어요.', 'no'); return; }
    rvCtx().then(function (ctx) {
      var list = ctx ? rvDueItems(ctx) : [];
      if (!list.length) { toast('지금 복습할 누적 오답이 없어요.', 'ok'); return; }
      var s = sessionStudent() || {};
      RV.openSession({
        title: '🔁 오늘의 누적 오답 복습',
        subtitle: (s.name || '') + ' · ' + list.length + '문항',
        brand: '국어끝판왕', mode: 'review', items: list,
        onAnswer: function (it, ok) { rvAnswer(it, ok, true); },
        onDone: function (res) {
          rvMarkStartDay(); mini.due = 0;
          if (res && res.total) toast('누적 오답 복습 완료 · ' + res.correct + '/' + res.total, 'ok');
          if (view === 'home') miniRender();
        },
        onSkip: function () { rvMarkStartDay(); mini.due = 0; if (view === 'home') miniRender(); }
      });
    }).catch(function () { toast('복습을 열지 못했어요.', 'no'); });
  }

  /* ② 교재 스테퍼 [− 공통 +] */
  function miniTermStep() {
    var el = $('termStep');
    if (!el) return;
    if (mini.lv === 'area' || mini.lv === 'areaUnits' || mini.lv === 'due') { el.hidden = true; el.innerHTML = ''; return; }
    var list = miniGradeList(subject);
    if (!list.length) { el.hidden = true; el.innerHTML = ''; return; }
    if (!mini.grade || list.indexOf(mini.grade) < 0) mini.grade = miniGradeDefault(subject);
    var i = list.indexOf(mini.grade);
    if (i < 0) { mini.grade = list[0]; i = 0; }
    el.innerHTML = '<div class="termstep">' +
      '<button class="tsb" id="termPrev" type="button"' + (i <= 0 ? ' disabled' : '') + ' aria-label="이전 학년">−</button>' +
      '<div class="tsv"><b>' + esc(mini.grade) + '</b></div>' +
      '<button class="tsb" id="termNext" type="button"' + (i >= list.length - 1 ? ' disabled' : '') + ' aria-label="다음 학년">+</button>' +
    '</div>';
    el.hidden = false;
    function go(d) {
      var j = i + d;
      if (j < 0 || j >= list.length) return;
      mini.grade = list[j];
      mini.lv = ''; mini.cat = '';
      miniRender();
    }
    var pv = $('termPrev'), nx = $('termNext');
    if (pv) pv.addEventListener('click', function () { go(-1); });
    if (nx) nx.addEventListener('click', function () { go(1); });
  }

  /* ③ 그리기 */
  function miniRender() {
    var grid = $('courseGrid');
    if (!grid) return;
    /* 2027-01-01 — 홈 뿌리일 때만 5카드 그리드(문제집 와이드 + 2열: 교과서|모의고사, 중간기말기출|학교 학습지) */
    try { if (grid.classList) grid.classList.toggle('cg-home-grid', mini.lv === '' && view === 'home'); } catch (e) {}
    /* 2026-12-24 — 목록을 바꾸면 맨 위부터 (큰 가로 타일 홈에서 아래 타일을 누르면 새 목록도 맨 위부터) */
    var _rk = [mini.lv, mini.cat || '', mini.book || '', mini.area || '', mini.grade || '', subject].join('|');
    if (mini._rk !== _rk) { mini._rk = _rk; if (window.scrollTo) window.scrollTo(0, 0); }
    if (!mini.grade) mini.grade = miniGradeDefault(subject);
    miniWelcome();
    miniTermStep();
    var box = $('pickBox'), back = $('pickBack'), crumbs = $('pickCrumbs'), cnt = $('pickCnt');
    if (box) box.hidden = (mini.lv === '');
    if (cnt) cnt.textContent = '';
    if (back && !back.__mini) { back.__mini = 1; back.addEventListener('click', miniBack); }

    var sb = subject;
    var ids = miniIdsForGrade(sb);
    var s = subjectOf(sb);
    /* 2027-01-01 — 5카드 설명은 학년 스테퍼와 상관없이 이 탭(초·중·고)의 모든 단원으로 센다 */
    var allIds = miniUnitsOf(sb);
    var bookIds = allIds.filter(function (id) { return miniBookOf(id) !== '공통'; });
    var commonIds = allIds.filter(function (id) { return miniBookOf(id) === '공통'; });
    var bookNames = [];
    bookIds.forEach(function (id) { var bk = miniBookOf(id); if (bookNames.indexOf(bk) < 0) bookNames.push(bk); });
    var nBook = bookIds.length;
    var nCommon = commonIds.length;

    /* ---------- 홈 뿌리 ----------
       2027-01-01 — 수학끝판왕과 같은 5카드 배치
         1행(가로 전체 1칸) 문제집 · 2행(2열) 교과서 | 모의고사 · 3행(2열) 중간기말기출 | 학교 학습지
       (그 아래 전체 단원 · 영역별 · 독서 · 누적오답 · 암기법 대백과 · 게임은 그대로 보존) */
    if (mini.lv === '') {
      if (crumbs) crumbs.innerHTML = '';
      var due = mini.due < 0 ? 0 : mini.due;
      var hasMock = sb === 'hig';
      var packDesc = sb === 'ele'
        ? ('알갱이 국어 5·6학년' + (nCommon ? ' · 개념·유형 ' + nCommon + '단원' : ''))
        : (nCommon ? '개념·유형 ' + nCommon + '단원 · ' + (sb === 'hig' ? '고전 어휘·비문학 독해' : '문법·문학·독해')
                   : '이 과정에는 문제집 단원이 없습니다');
      grid.innerHTML =
        /* 1행 — 문제집 (가로 전체 1칸 · 큰 와이드 카드) */
        miniRow({ cls: 'cg-big cg-first', ic2: 'cg-ic', attr: 'data-cat="workbook"', icon: cgIcon('workbook'), title: '문제집',
          desc: packDesc }) +
        /* 2행 — 교과서 | 모의고사 */
        miniRow({ cls: 'cg-big', ic2: 'cg-ic', attr: 'data-cat="book"', icon: cgIcon('textbook'), title: '교과서',
          desc: nBook ? nBook + '단원 · ' + esc(bookNames.join(' · ') || '교과서')
                      : '이 과정에는 교과서 단원이 없습니다' }) +
        miniRow({ cls: 'cg-big', ic2: 'cg-ic', attr: 'data-cat="mock"' + (hasMock ? '' : ' data-none="1"'), icon: cgIcon('mock'), title: '모의고사',
          desc: hasMock ? '고1·고2·고3 124회차 · 학평·모평·수능' : '이 과정에는 모의고사가 없습니다' }) +
        /* 3행 — 중간기말기출 | 학교 학습지 */
        miniRow({ cls: 'cg-big', ic2: 'cg-ic', attr: 'data-cat="exam"', icon: cgIcon('exam'), title: '중간기말기출',
          desc: '이 과정에는 기출이 없습니다' }) +
        miniRow({ cls: 'cg-big', ic2: 'cg-ic', attr: 'data-cat="school"', icon: cgIcon('school'), title: '학교 학습지',
          desc: '이 과정에는 학습지가 없습니다' }) +
        miniRow({ cls: 'cg-big cg-wide', ic2: 'cg-ic', attr: 'data-cat="all"', icon: cgIcon('all'), title: '전체 단원',
          desc: allIds.length + '단원 · 교과서·개념 한자리' }) +
        miniRow({ cls: 'cg-big cg-wide', ic2: 'cg-ic', attr: 'data-cat="area"', icon: cgIcon('area'), title: '영역별',
          desc: MINI_AREAS.length + '영역 · 어휘·문법·문학·읽기·쓰기·듣기말하기·매체' }) +
        /* 2026-12-25 — 📖 독서 (리드인 스타일 5단계 필독서 · reading.html 전용 화면) — 2027-01-01 5카드 아래에 보존 */
        miniRow({ cls: 'cg-big cg-wide', ic2: 'cg-emoji', attr: 'data-cat="reading"', icon: '📖', title: '독서',
          style: '--tc-bg:#FFF7E6;--tc-line:#FBDDA8;--tc-rim:#F8E3B8;--tc-sub:#A16207;--tc-a:#FBBF24',
          desc: '리드인 스타일 필독서 · 퀴즈 · 독후감' }) +
        '<div class="cg-gap" style="height:4px"></div>' +
        miniRow({ cls: 'cg-sub', ic2: 'cg-ic', attr: 'data-cat="due"', icon: cgIcon('due'), title: '누적오답',
          desc: mini.due < 0 ? '확인 중…' : (due ? '오늘 복습 ' + due + '문항' : '오늘 복습할 오답이 없어요') }) +
        miniRow({ cls: 'cg-sub', ic2: 'cg-ic', attr: 'data-cat="ency"', icon: cgIcon('ency'), title: '암기법 대백과',
          desc: '두문자 · 연상 · 비교표로 한 번에' }) +
        miniRow({ cls: 'cg-sub', ic2: 'cg-ic', attr: 'data-cat="game"', icon: cgIcon('game'), title: '게임',
          desc: '단원을 골라 ' + esc(s.name) + ' 게임으로 복습' });
      $all('#courseGrid [data-cat]').forEach(function (b) {
        b.addEventListener('click', function () {
          var c = b.getAttribute('data-cat');
          if (c === 'ency') { openEncy(subject); return; }
          if (c === 'mock') {
            if (sb === 'hig') { if (window.KorMock) window.KorMock.open(); }
            else { mini.lv = 'mockNone'; mini.cat = 'mock'; miniRender(); }
            return;
          }
          if (c === 'reading') { window.location.href = 'reading.html'; return; }
          mini.lv = c; mini.cat = c;
          miniRender();
        });
      });
      return;
    }

    /* ---------- 문제집 — 알갱이 국어(초등) + 개념·유형 단원 ---------- */
    if (mini.lv === 'workbook') {
      if (crumbs) crumbs.innerHTML = miniCrumb(['문제집', mini.grade]);
      if (cnt) cnt.textContent = nCommon ? ('개념·유형 ' + nCommon + '단원') : '';
      var wRows = '';
      if (sb === 'ele') {
        wRows += miniRow({ cls: 'cg-big', ic2: 'cg-emoji', attr: 'data-elem="5"', icon: '🌱', title: '알갱이 국어 5학년',
          style: '--tc-bg:#EDF8F1;--tc-line:#CBEBD8;--tc-rim:#B3E0C8;--tc-sub:#2E7D5A;--tc-a:#2FAE78',
          desc: '5-1 · 5-2 · 12단원 · 1,296문항 · 쌍둥이 · 문자강의' }) +
          miniRow({ cls: 'cg-big', ic2: 'cg-emoji', attr: 'data-elem="6"', icon: '📚', title: '알갱이 국어 6학년',
          style: '--tc-bg:#FFF3EB;--tc-line:#FBD9C2;--tc-rim:#F8C9A8;--tc-sub:#A85A33;--tc-a:#FF922B',
          desc: '6-1 · 6-2 · 12단원 · 1,300문항 · 쌍둥이 · 문자강의' });
      }
      wRows += miniRow({ cls: 'cg-big', ic2: 'cg-ic', attr: 'data-cat="common"', icon: cgIcon('concept'), title: '개념·유형 단원',
        desc: nCommon ? nCommon + '단원 · 맞춤법·문법·문학·독해' : '이 과정에는 개념·유형 단원이 없습니다' });
      grid.innerHTML = wRows;
      $all('#courseGrid [data-elem]').forEach(function (b) {
        b.addEventListener('click', function () { if (window.KorElem) window.KorElem.open(b.getAttribute('data-elem')); });
      });
      $all('#courseGrid [data-cat="common"]').forEach(function (b) {
        b.addEventListener('click', function () { mini.lv = 'common'; mini.cat = 'common'; miniRender(); });
      });
      return;
    }

    /* ---------- 중간기말기출 · 학교 학습지 — 아직 자료가 없다 (과·사와 같은 톤의 안내) ---------- */
    if (mini.lv === 'exam' || mini.lv === 'school') {
      var emptyNm = mini.lv === 'exam' ? '중간기말기출' : '학교 학습지';
      if (crumbs) crumbs.innerHTML = miniCrumb([emptyNm, mini.grade]);
      if (cnt) cnt.textContent = '';
      grid.innerHTML = '<div class="catemptybox"><div class="ceb-i">' + (mini.lv === 'exam' ? '📄' : '📋') + '</div>' +
        '<div class="ceb-t">' + (mini.lv === 'exam' ? '이 과정에는 기출이 없습니다' : '이 과정에는 학습지가 없습니다') + '</div>' +
        '<div class="ceb-d">' + esc(s.name) + ' 자료가 들어오면 이 자리에 열립니다.</div></div>';
      return;
    }

    /* ---------- 모의고사 — 고1·고2·고3 전용 (초등·중등 탭은 안내 + 고등 모의고사로 가는 길) ---------- */
    if (mini.lv === 'mockNone') {
      if (crumbs) crumbs.innerHTML = miniCrumb(['모의고사', mini.grade]);
      if (cnt) cnt.textContent = '';
      grid.innerHTML = '<div class="catemptybox"><div class="ceb-i">📝</div>' +
        '<div class="ceb-t">이 과정에는 모의고사가 없습니다</div>' +
        '<div class="ceb-d">모의고사는 고1·고2·고3 전용이에요. 고등 탭에서 볼 수 있어요.</div></div>' +
        miniRow({ cls: 'cg-big', ic2: 'cg-ic', attr: 'data-goto="mock"', icon: cgIcon('mock'), title: '고등 모의고사 보기',
          desc: '고1·고2·고3 124회차 · 학평·모평·수능' });
      $all('#courseGrid [data-goto="mock"]').forEach(function (b) {
        b.addEventListener('click', function () {
          subject = 'hig'; tabRemember(subject);
          setAccent(subjectOf(subject)); renderSubjectTabs(); renderUnits(); renderPlan();
          mini.lv = ''; mini.cat = ''; mini.grade = '';
          if (window.KorMock) window.KorMock.open();
        });
      });
      return;
    }

    /* ---------- 교과서 · 개념·유형 · 전체 · 게임 ---------- */
    if (mini.lv === 'book' || mini.lv === 'common' || mini.lv === 'all' || mini.lv === 'game') {
      var names = { book: '교과서', common: '개념·유형 단원', all: '전체 단원', game: '게임' };
      var kindAll;
      if (mini.lv === 'book') kindAll = bookIds;
      else if (mini.lv === 'common') kindAll = commonIds;
      else kindAll = allIds;
      /* 2027-01-01 — 학년 스테퍼의 학년으로 거르되, 그 학년에 그 종류 단원이 없으면 숨기지 않고 이 과정 전체를 보여 준다 */
      var list = (mini.lv === 'all' || mini.lv === 'game') ? kindAll : kindAll.filter(function (id) {
        var g0 = mini.grade || miniGradeDefault(sb);
        return miniGradeHit(String((UNITS[id] && UNITS[id].grade) || ''), g0);
      });
      if (!list.length) list = kindAll;
      if (crumbs) crumbs.innerHTML = miniCrumb([names[mini.lv], mini.grade]);
      if (cnt) cnt.textContent = list.length + '단원';
      if (!list.length) {
        grid.innerHTML = '<div class="catemptybox"><div class="ceb-i">' + s.mark + '</div>' +
          '<div class="ceb-t">이 과정에는 ' + esc(names[mini.lv]) + '이 없습니다</div>' +
          '<div class="ceb-d">자료가 들어오면 이 자리에 열립니다.</div></div>';
        return;
      }
      grid.innerHTML = miniOrdered(list).map(miniUnitRow).join('');
      miniBindUnits(mini.lv === 'game' ? 'game' : '');
      return;
    }

    /* ---------- 영역별 ---------- */
    if (mini.lv === 'area') {
      if (crumbs) crumbs.innerHTML = miniCrumb(['영역별']);
      if (cnt) cnt.textContent = MINI_AREAS.length + '영역';
      grid.innerHTML = MINI_AREAS.map(function (a) {
        var n = a.ids.filter(function (id) { return UNITS[id]; }).length;
        var sb0 = subjectOf(UNITS[a.ids[0]] ? UNITS[a.ids[0]].subject : subject);
        return miniRow({ cls: 'cg-big', attr: 'data-area="' + a.key + '"', icon: a.icon, ic2: 'cg-emoji',
          style: '--sc:' + esc(sb0.color || '#2C4478'),
          title: a.name, desc: esc(a.desc || '') + ' · ' + n + '단원' });
      }).join('');
      $all('#courseGrid [data-area]').forEach(function (b) {
        b.addEventListener('click', function () {
          mini.area = b.getAttribute('data-area');
          mini.lv = 'areaUnits';
          miniRender();
        });
      });
      return;
    }
    if (mini.lv === 'areaUnits') {
      var area = null;
      MINI_AREAS.forEach(function (a) { if (a.key === mini.area) area = a; });
      var uids = area ? miniOrdered(area.ids.filter(function (id) { return UNITS[id]; })) : [];
      if (crumbs) crumbs.innerHTML = miniCrumb(['영역별', area ? area.name : '']);
      if (cnt) cnt.textContent = uids.length + '단원';
      if (!uids.length) {
        grid.innerHTML = '<div class="catemptybox"><div class="ceb-i">🧭</div><div class="ceb-t">이 영역에는 아직 단원이 없습니다</div>' +
          '<div class="ceb-d">자료가 들어오면 교육과정 순서대로 이 자리에 이어집니다.</div></div>';
        return;
      }
      grid.innerHTML = uids.map(miniUnitRow).join('');
      miniBindUnits('');
      return;
    }

    /* ---------- 누적오답 ---------- */
    if (mini.lv === 'due') {
      if (crumbs) crumbs.innerHTML = miniCrumb(['누적오답']);
      if (cnt) cnt.textContent = mini.due < 0 ? '' : mini.due + '문항';
      grid.innerHTML =
        miniRow({ cls: 'cg-big' + ((mini.due > 0) ? '' : ' off'), ic2: 'cg-ic', attr: 'data-due="start"', icon: cgIcon('due'), title: '오늘 복습 시작',
          desc: '수업 차시마다 — 연속 O 3번(OOO)까지 · 문제집·교과서 모두 1·2·3차시 · 쌍둥이 순환 로테이션' }) +
        miniRow({ tag: 'div', icon: '📅', title: mini.due < 0 ? '확인 중…' : '지금 복습할 문항 ' + mini.due + '개',
          desc: '수업을 시작할 때도 같은 복습이 먼저 나옵니다' });
      $all('#courseGrid [data-due]').forEach(function (b) {
        b.addEventListener('click', function () { miniReviewStart(); });
      });
      if (mini.due < 0) miniDueCount();
      return;
    }

    mini.lv = '';
    miniRender();
  }

  function miniBack() {
    if (mini.lv === 'areaUnits') { mini.lv = 'area'; mini.area = ''; }
    else { mini.lv = ''; mini.cat = ''; mini.area = ''; }
    miniRender();
    if (window.scrollTo) window.scrollTo(0, 0);
  }

  /* ≡ · ⋯ 서랍 */
  function miniSheets() {
    var scrim = $('sheetScrim'), menuB = $('homeMenuBtn'), moreB = $('homeMoreBtn');
    var menuS = $('menuSheet'), moreS = $('moreSheet');
    if (!menuB || !menuS) return;
    function paint() {
      if (scrim) scrim.hidden = true;
      menuS.hidden = true; menuS.setAttribute('aria-hidden', 'true'); menuB.setAttribute('aria-expanded', 'false');
      if (moreS) { moreS.hidden = true; moreS.setAttribute('aria-hidden', 'true'); }
      if (moreB) moreB.setAttribute('aria-expanded', 'false');
    }
    function toggle(sheet, btn) {
      var open = sheet.hidden;
      paint();
      if (!open) return;
      sheet.hidden = false; sheet.setAttribute('aria-hidden', 'false'); btn.setAttribute('aria-expanded', 'true');
      if (scrim) scrim.hidden = false;
    }
    menuB.addEventListener('click', function (e) { if (e && e.stopPropagation) e.stopPropagation(); toggle(menuS, menuB); });
    if (moreB) moreB.addEventListener('click', function (e) { if (e && e.stopPropagation) e.stopPropagation(); toggle(moreS, moreB); });
    if (scrim) scrim.addEventListener('click', paint);
    var mc = $('menuClose'); if (mc) mc.addEventListener('click', paint);
    var xc = $('moreClose'); if (xc) xc.addEventListener('click', paint);
    [menuS, moreS].forEach(function (sheet) {
      if (!sheet) return;
      sheet.addEventListener('click', function (e) {
        var t = e.target;
        if (t && t.closest && t.closest('a,button')) paint();
      });
    });
    var trow = $('teacherRow');
    if (trow) trow.addEventListener('click', function () {
      paint();
      var tb = $('teacherBtn');
      if (tb) tb.click(); else openTeacherModal('');
    });
    var orow = $('outRow');
    if (orow) orow.addEventListener('click', function () {
      paint();
      var ob = $('outBtn');
      if (ob) ob.click();
    });
    document.addEventListener('keydown', function (e) { if (e && e.key === 'Escape') paint(); });
  }

  /* ⋯ 서랍 — 질문·신고·선생님·도움말·전체화면·홈·저장 상태가 여기 모인다 */
  function viewSheet(btnId, sheetId, scrimId, closeId) {
    var btn = $(btnId), sheet = $(sheetId), scrim = $(scrimId), x = $(closeId);
    if (!btn || !sheet) return;
    function paint() { sevSheetPaint(btnId, sheetId, scrimId); }
    btn.addEventListener('click', function (e) {
      if (e && e.stopPropagation) e.stopPropagation();
      var open = sheet.hidden;
      paint();
      if (!open) return;
      sheet.hidden = false; sheet.setAttribute('aria-hidden', 'false');
      btn.setAttribute('aria-expanded', 'true');
      if (scrim) scrim.hidden = false;
    });
    if (scrim) scrim.addEventListener('click', paint);
    if (x) x.addEventListener('click', paint);
    sheet.addEventListener('click', function (e) {
      var t = e.target;
      if (t && t.closest && t.closest('a,button')) paint();   /* 한 가지를 누르면 서랍을 접는다 */
    });
    document.addEventListener('keydown', function (e) { if (e && e.key === 'Escape') paint(); });
  }
  function lessonSheet() {
    viewSheet('lessonMoreBtn', 'lessonMoreSheet', 'lessonScrim', 'lessonMoreClose');
    viewSheet('gameMoreBtn', 'gameMoreSheet', 'gameScrim', 'gameMoreClose');
    viewSheet('reportMoreBtn', 'reportMoreSheet', 'reportScrim', 'reportMoreClose');
  }

  try { miniSheets(); } catch (e) {}
  try { lessonSheet(); } catch (e) {}

  window.KorPadTarget = { finish: padFinish };   /* 📱 통합 학습 패드 다리(js/pad-bridge.js)가 부른다 */
})();

/* 게임 학습 엔진 — 화면과 분리된 순수 로직 (짝짓기 게임 · 연표 순서 배틀 · 암기 빈칸 스피드 · 풍선 터트리기) */
window.KorGames = (function () {
  var U = window.KorUtil;
  var BEST_KEY = 'kor.game.best.v1';

  function best() {
    try { return JSON.parse(window.localStorage.getItem(BEST_KEY) || '{}') || {}; } catch (e) { return {}; }
  }
  function bestOf(key) { return Number(best()[key] || 0); }
  function saveBest(key, score) {
    var b = best();
    if (Number(score) > Number(b[key] || 0)) { b[key] = Math.round(score); try { window.localStorage.setItem(BEST_KEY, JSON.stringify(b)); } catch (e) {} }
    return b[key] || 0;
  }

  /* =====================================================================
     💯 2026-12-04 사용자 지정 — 전 게임 공통 점수·시간 규칙
     "모든 게임 기본 제한시간 2분(120초) · 정답 점수만큼 오답도 같은 크기로 감점 ·
      승패가 있는 게임은 승리 보너스 · 끝판왕 1,000점 정규화/랭킹도 같은 구조로."
     → 정답 1개 +100 · 오답 1개 −100 · 점수 바닥은 0점(어느 게임도 음수로 내려가지 않는다).
       예외 — 시행착오가 구조적으로 나오는 게임은 감점을 줄인다(2026-12-04 사용자 지시):
       🃏 카드 뒤집기 −10 · 📜 연표 순서 −20 · 🍪 간식 헛짚음 −20.
       제한시간이 끝날 때까지 문항·판이 계속 이어진다(빨리 풀수록 더 많이 풀어 점수가 오른다).
     ===================================================================== */
  /* =====================================================================
     ⚙️ 게임 설정 (2026-12-05 사용자 지시)
     "게임 관리자 설정할수 있게해줘 지금 세팅한건 기본값으로 하고 시간 횟수, 점수,감점등"
     → 지금까지 코드에 박혀 있던 값을 **그대로 기본값(GAME_DEFAULTS)** 으로 옮기고,
       선생님 화면(admin.html · 🎮 게임 설정 탭)에서 항목별로 고쳐 저장하면
       이 파일의 값이 바뀌어 학생 화면에 바로 적용된다.
       저장은 두 곳 — localStorage(이 기기) + 학생 설정(kor:settings.games · Supabase app_state).
     아래 GAME_SETTING_ROWS 가 곧 선생님 화면의 입력 칸 목록이다(기본값 = 지금 세팅).
     ===================================================================== */
  var GAME_DEFAULTS = {
    /* 공통 */
    hit: 100, miss: 100, comboMax: 8,
    /* ⚡ 암기 스피드 */
    sprintLimit: 120, sprintQuestions: 8, sprintChoices: 6,
    /* 🍪 코카 간식(행맨) */
    hangmanLimit: 120, hangmanRound: 10, hangmanSnacks: 10, hangmanChips: 10, hangmanMiss: 20,
    /* 🎈 풍선 터뜨리기 */
    balloonLimit: 120, balloonStage: 5, balloonCross: 17, balloonIntro: 1,
    balloonMaxQ: 20, balloonFillTo: 16, balloonWidth: 17, balloonHit: 100, balloonWrong: 100,
    /* 🔗 짝짓기 */
    matchLimit: 90, matchPairs: 6, matchPairScore: 100, matchClear: 300,
    matchSpeed: 600, matchFast: 30, matchPenalty: 100,
    matchRead: 8,          /* 읽는 글자 수 → 시간 조절(2026-12-06 사용자 지시) — 이 속도(자/초)로 읽는 시간만큼 판마다 더 준다 */
    /* 🃏 카드 뒤집기 */
    memoryLimit: 120, memoryPairs: 6, memorySets: 2, memoryPreview: 20, memoryPreview2: 8, memoryMiss: 10,
    /* 📜 연표 순서 */
    timelineLimit: 120, timelineSolve: 300, timelinePreview: 5, timelineItems: 5, timelineMiss: 20,
    /* ⭕ 코카와 틱택토 */
    tttLimit: 120, tttBoards: 3, tttWins: 2, tttBoardBonus: 300, tttMatchBonus: 500,
    /* 👑 게임 끝판왕 */
    finaleLimit: 60, stageMax: 1000, clearMin: 500
  };
  /* 선생님 화면이 그리는 입력 칸 — g(묶음) · k(키) · label · hint · unit · min/max/step */
  var GAME_SETTING_ROWS = [
    { g: '공통', k: 'hit', label: '정답 1개 점수', hint: '모든 게임 공통 — 맞히면 오르는 점수', unit: '점', min: 0, max: 2000, step: 10 },
    { g: '공통', k: 'miss', label: '오답 1개 감점', hint: '모든 게임 공통 — 틀리면 깎이는 점수(0점 아래로는 안 내려감)', unit: '점', min: 0, max: 2000, step: 10 },
    { g: '공통', k: 'comboMax', label: '콤보 배수 최대', hint: '짝짓기 연속 콤보에 곱해지는 최대 배수', unit: '배', min: 1, max: 16, step: 1 },

    { g: '⚡ 암기 스피드', k: 'sprintLimit', label: '제한시간', hint: '이 시간 동안 문항이 계속 이어짐', unit: '초', min: 30, max: 600, step: 10 },
    { g: '⚡ 암기 스피드', k: 'sprintQuestions', label: '한 번에 내는 문항 수', hint: '한 바퀴 문항 수 — 다 풀면 다시 섞여 이어짐', unit: '문항', min: 3, max: 30, step: 1 },
    { g: '⚡ 암기 스피드', k: 'sprintChoices', label: '보기 개수', hint: '정답 포함 — 한 화면에 보이는 보기 수', unit: '개', min: 3, max: 10, step: 1 },

    { g: '🍪 코카 간식 게임', k: 'hangmanLimit', label: '제한시간', hint: '이 시간 동안 단어가 계속 이어짐', unit: '초', min: 30, max: 600, step: 10 },
    { g: '🍪 코카 간식 게임', k: 'hangmanRound', label: '한 번에 내는 단어 수', hint: '한 바퀴 단어 수 — 다 풀면 다시 섞여 이어짐', unit: '단어', min: 1, max: 30, step: 1 },
    { g: '🍪 코카 간식 게임', k: 'hangmanSnacks', label: '간식(목숨)', hint: '한 판 전체가 함께 씀 — 다 먹으면 즉시 종료', unit: '개', min: 1, max: 20, step: 1 },
    { g: '🍪 코카 간식 게임', k: 'hangmanChips', label: '보기 글자 수', hint: '한 단어에 보여 주는 글자 칩 수', unit: '글자', min: 4, max: 20, step: 1 },
    { g: '🍪 코카 간식 게임', k: 'hangmanMiss', label: '헛짚음 감점', hint: '간식 하나를 잃는 것과 함께 깎이는 점수', unit: '점', min: 0, max: 500, step: 5 },

    { g: '🎈 풍선 터뜨리기', k: 'balloonLimit', label: '제한시간', hint: '이 시간 동안 풍선이 계속 올라옴', unit: '초', min: 30, max: 600, step: 10 },
    { g: '🎈 풍선 터뜨리기', k: 'balloonStage', label: '동시에 뜨는 풍선', hint: '하늘에 늘 떠 있는 풍선 수(가로 줄 수)', unit: '개', min: 2, max: 8, step: 1 },
    { g: '🎈 풍선 터뜨리기', k: 'balloonCross', label: '끝까지 오르는 시간', hint: '풍선 하나가 하늘 끝까지 올라가는 시간', unit: '초', min: 5, max: 40, step: 1 },
    { g: '🎈 풍선 터뜨리기', k: 'balloonIntro', label: '코카 오프닝', hint: '코카가 줄을 쥐고 있다 놓치는 시간', unit: '초', min: 0, max: 5, step: 1 },
    { g: '🎈 풍선 터뜨리기', k: 'balloonMaxQ', label: '한 판 최대 문항', hint: '이 단원에서 낼 수 있는 문제의 최대 수', unit: '문항', min: 4, max: 40, step: 1 },
    { g: '🎈 풍선 터뜨리기', k: 'balloonFillTo', label: '처음 올리는 문항', hint: '처음에 하늘로 올리는 문제 수(모자라면 암기 퀴즈로 채움)', unit: '문항', min: 4, max: 40, step: 1 },
    { g: '🎈 풍선 터뜨리기', k: 'balloonWidth', label: '풍선 크기', hint: '하늘 폭에 대한 풍선 폭', unit: '%', min: 8, max: 40, step: 1 },
    { g: '🎈 풍선 터뜨리기', k: 'balloonHit', label: '정답 점수', hint: '지금 문제의 풍선을 터뜨리면', unit: '점', min: 0, max: 2000, step: 10 },
    { g: '🎈 풍선 터뜨리기', k: 'balloonWrong', label: '오답 감점', hint: '다른 풍선을 터뜨리면', unit: '점', min: 0, max: 2000, step: 10 },

    { g: '🔗 짝짓기 게임', k: 'matchLimit', label: '제한시간', hint: '한 판 6쌍 기준 — 시간 안에 판이 계속 새로 깔림', unit: '초', min: 30, max: 300, step: 5 },
    { g: '🔗 짝짓기 게임', k: 'matchPairs', label: '한 판 쌍 수', hint: '좌우 6쌍 = 카드 12장', unit: '쌍', min: 3, max: 10, step: 1 },
    { g: '🔗 짝짓기 게임', k: 'matchPairScore', label: '쌍당 점수', hint: '짝 하나를 이을 때마다', unit: '점', min: 0, max: 1000, step: 10 },
    { g: '🔗 짝짓기 게임', k: 'matchClear', label: '판 클리어 보너스', hint: '한 판의 짝을 다 이으면', unit: '점', min: 0, max: 2000, step: 50 },
    { g: '🔗 짝짓기 게임', k: 'matchSpeed', label: '빠른 클리어 최대 보너스', hint: '기준 시간보다 빨리 깰수록 커지는 추가 보너스', unit: '점', min: 0, max: 2000, step: 50 },
    { g: '🔗 짝짓기 게임', k: 'matchFast', label: '빠른 클리어 기준', hint: '이 시간 안에 깨면 추가 보너스 시작', unit: '초', min: 5, max: 90, step: 5 },
    { g: '🔗 짝짓기 게임', k: 'matchPenalty', label: '오답 감점', hint: '짝이 아닌 두 장을 이으면', unit: '점', min: 0, max: 1000, step: 10 },
    { g: '🔗 짝짓기 게임', k: 'matchRead', label: '읽기 시간 기준', hint: '한 판 6쌍의 글자 수를 이 속도로 읽는 시간만큼 제한시간을 더한다', unit: '자/초', min: 3, max: 20, step: 1 },

    { g: '🃏 카드 뒤집기', k: 'memoryLimit', label: '제한시간', hint: '외우기 시간은 빼고 본 게임 시간', unit: '초', min: 30, max: 600, step: 10 },
    { g: '🃏 카드 뒤집기', k: 'memoryPairs', label: '한 세트 쌍 수', hint: '6쌍 = 카드 12장', unit: '쌍', min: 3, max: 10, step: 1 },
    { g: '🃏 카드 뒤집기', k: 'memorySets', label: '처음 세트 수', hint: '한 판에 시작하는 세트 수', unit: '세트', min: 1, max: 4, step: 1 },
    { g: '🃏 카드 뒤집기', k: 'memoryPreview', label: '첫 세트 외우기', hint: '첫 세트를 시작하기 전에 다 보여 주는 시간', unit: '초', min: 3, max: 60, step: 1 },
    { g: '🃏 카드 뒤집기', k: 'memoryPreview2', label: '다음 세트 외우기', hint: '세트를 바꿀 때 짧게 보여 주는 시간', unit: '초', min: 0, max: 30, step: 1 },
    { g: '🃏 카드 뒤집기', k: 'memoryMiss', label: '헛짚음 감점', hint: '짝이 아닌 두 장을 뒤집으면', unit: '점', min: 0, max: 500, step: 5 },

    { g: '📜 연표 순서', k: 'timelineLimit', label: '제한시간', hint: '이 시간 동안 연표 판이 계속 이어짐', unit: '초', min: 30, max: 600, step: 10 },
    { g: '📜 연표 순서', k: 'timelineSolve', label: '판 클리어 보너스', hint: '순서를 모두 맞히면', unit: '점', min: 0, max: 2000, step: 50 },
    { g: '📜 연표 순서', k: 'timelinePreview', label: '정답 순서 보여 주기', hint: '판마다 정답 순서를 미리 보여 주는 시간', unit: '초', min: 0, max: 20, step: 1 },
    { g: '📜 연표 순서', k: 'timelineItems', label: '한 판 사건 수', hint: '5개 = 5!가지 · 많을수록 어려움', unit: '개', min: 3, max: 8, step: 1 },
    { g: '📜 연표 순서', k: 'timelineMiss', label: '확인 오답 감점', hint: '확인을 눌렀는데 순서가 틀리면', unit: '점', min: 0, max: 500, step: 5 },

    { g: '⭕ 코카와 틱택토', k: 'tttLimit', label: '제한시간', hint: '이 시간 동안 회차가 계속 이어짐', unit: '초', min: 30, max: 600, step: 10 },
    { g: '⭕ 코카와 틱택토', k: 'tttBoards', label: '한 회차 판 수', hint: '3판 2선승', unit: '판', min: 1, max: 5, step: 1 },
    { g: '⭕ 코카와 틱택토', k: 'tttWins', label: '회차 승리 필요 승', hint: '몇 판을 먼저 이겨야 회차 승리인지', unit: '승', min: 1, max: 3, step: 1 },
    { g: '⭕ 코카와 틱택토', k: 'tttBoardBonus', label: '판 승리 보너스', hint: '한 판을 이기면', unit: '점', min: 0, max: 2000, step: 50 },
    { g: '⭕ 코카와 틱택토', k: 'tttMatchBonus', label: '회차 승리 보너스', hint: '3판 2선승 회차를 이기면', unit: '점', min: 0, max: 3000, step: 50 },

    { g: '👑 게임 끝판왕', k: 'finaleLimit', label: '스테이지당 제한시간', hint: '게임 하나(스테이지)를 도는 시간', unit: '초', min: 30, max: 300, step: 5 },
    { g: '👑 게임 끝판왕', k: 'stageMax', label: '스테이지 만점', hint: '모든 게임을 이 점수로 정규화', unit: '점', min: 100, max: 5000, step: 100 },
    { g: '👑 게임 끝판왕', k: 'clearMin', label: '클리어 기준', hint: '이 점수 이상이면 그 스테이지 클리어', unit: '점', min: 0, max: 5000, step: 50 }
  ];

  var GAME_LIMIT = 120;   /* 게임별 제한시간을 못 받았을 때의 기본값(초) — 실제 값은 GAME_DEFAULTS 의 게임별 항목 */
  var FINALE_STAGE_LIMIT = GAME_DEFAULTS.finaleLimit;   /* 👑 끝판왕은 게임(스테이지)마다 1분 — 7게임을 도는 구조 */
  function limitOf(opts, fallback) {
    var v = opts && Number(opts.limit);
    return (v > 0) ? v : (fallback || GAME_LIMIT);
  }
  var SCORE_HIT = GAME_DEFAULTS.hit;                  /* 정답 1개 */
  var SCORE_MISS = GAME_DEFAULTS.miss;                 /* 오답 1개 — 정답과 같은 크기로 감점 */
  function addScore(st, delta) {
    st.score = Math.max(0, Math.round((Number(st.score) || 0) + (Number(delta) || 0)));
    return st.score;
  }

  /* =====================================================================
     🎴 문항 덱 — 2026-12-04 사용자 지정
     "2분이면 스피드는 중복될 수밖에 없다. 그런 경우에도 최대한 한 바퀴를 다 돌고
      중복 문제가 나오게 해 달라."
     → 모든 게임의 문항은 **덱 소진 방식**으로 낸다. 그 단원 문항을 한 번 섞어
       앞에서부터 하나씩 꺼내고, 한 바퀴를 전부 쓴 뒤에야 다시 섞는다.
       새 바퀴의 첫 문제는 앞 바퀴 마지막 문제와 겹치지 않게 자리를 바꾼다.
     ===================================================================== */
  function makeDeck(list, keyOf) {
    var src = (list || []).slice();
    var key = keyOf || function (x) { return String(x); };
    var deck = [], round = 0, lastKey = null;
    function shuffle() {
      var a = src.slice(), i, j, t;
      for (i = a.length - 1; i > 0; i--) {
        j = Math.floor(Math.random() * (i + 1));
        t = a[i]; a[i] = a[j]; a[j] = t;
      }
      if (a.length > 1 && lastKey !== null && key(a[0]) === lastKey) {
        t = a[0]; a[0] = a[1]; a[1] = t;
      }
      deck = a; round += 1;
      return deck.length;
    }
    shuffle();
    deck = src.slice();          /* 첫 바퀴는 부른 쪽이 이미 섞어 둔 순서 그대로 */
    function next() {
      if (!src.length) return null;
      if (!deck.length) shuffle();
      var it = deck.shift();
      lastKey = key(it);
      return it;
    }
    function take(n) { var out = [], i; for (i = 0; i < n; i++) { var x = next(); if (x === null) break; out.push(x); } return out; }
    return { next: next, take: take, size: function () { return src.length; },
             left: function () { return deck.length; }, round: function () { return round; },
             reset: shuffle };
  }

  /* =====================================================================
     🔁 2판째 순서 섞기 — 2026-12-03 z7 사용자 지정
     "개별 게임 2판 연속 플레이 시 2판째는 1판과 같은 순서로 나오지 않도록 문제·카드·보기 순서를
      새로 셔플해서 출제" → 엔진마다 opts.prev(1판에서 플레이어가 만난 순서의 키 배열)를 받아
      ① 목록에서 n개만 고를 때는 **1판에 안 쓴 문제를 먼저** 쓰고(가능하면 다른 문제가 나오게),
      ② 새로 섞은 순서가 1판과 **똑같으면 한 칸 돌려** 반드시 다른 순서로 만든다.
     opts.prev 가 없으면(1판·끝판왕) 지금까지처럼 그냥 섞는다.
     ===================================================================== */
  function prevKeys(opts) { return (opts && opts.prev && opts.prev.length) ? opts.prev : null; }
  /* 새 순서가 1판 순서와 같으면 한 칸 회전 — 같은 순서가 다시 나올 수 없다 */
  function noSameOrder(list, keyOf, prev) {
    if (!prev || prev.length < 2 || !list || list.length < 2) return list;
    var n = Math.min(list.length, prev.length), same = true;
    for (var i = 0; i < n; i++) if (keyOf(list[i]) !== prev[i]) { same = false; break; }
    if (same) list.push(list.shift());
    return list;
  }
  /* 목록을 섞어 n개(0이면 전부) 고른다 — 1판에 쓴 것은 뒤로 밀고, 순서가 같으면 돌린다 */
  function roundPick(list, n, keyOf, prev) {
    var pool = U.shuffle(list || []);
    if (!prev || !prev.length) return n ? pool.slice(0, n) : pool;
    var used = {}, i;
    for (i = 0; i < prev.length; i++) used[String(prev[i])] = 1;
    var fresh = [], again = [];
    for (i = 0; i < pool.length; i++) (used[keyOf(pool[i])] ? again : fresh).push(pool[i]);
    var out = fresh.concat(again);
    if (n) out = out.slice(0, n);
    return noSameOrder(out, keyOf, prev);
  }
  /* 그 판에서 플레이어가 만난 순서의 키 — 다음 판(2판)의 opts.prev 로 넘긴다 */
  function orderKeys(type, g) {
    var st = (g && g.state) || {}, out = [];
    if (type === 'match') {
      (st.left || []).forEach(function (it) { out.push(U.norm(it.text)); });
      (st.right || []).forEach(function (it) { out.push(U.norm(it.text)); });
    } else if (type === 'timeline') {
      /* 아직 섞이기 전(정답 순서 미리보기)이면 이번 판에 섞일 순서를 키로 쓴다 */
      var tl = (st.playOrder && st.playOrder.length) ? st.playOrder : ((g && g.items) || st.items || []);
      tl.forEach(function (it) { out.push(U.norm(it.event)); });
    } else if (type === 'sprint') {
      (st.items || []).forEach(function (it) { out.push(U.norm(it.a)); });
    } else if (type === 'balloon') {
      (st.items || []).forEach(function (it) { out.push(U.norm(it.q)); });
    } else if (type === 'memory') {
      var sets = st.sets || [];
      for (var s = 0; s < sets.length; s++) {
        (sets[s].list || []).forEach(function (p) { out.push(U.norm(p.a)); });
      }
    } else if (type === 'hangman') {
      (st.words || []).forEach(function (w) { out.push(U.norm(w.word)); });
    } else if (type === 'tictactoe') {
      /* 3판 회차 — 이번 회차에 낸 문제 전체(정답 키)를 순서 키로 넘긴다 */
      if (st.used && st.used.length) out = st.used.slice();
      else ((g && g.quizzes) || []).forEach(function (q) { out.push(U.norm(q.a)); });
    }
    return out;
  }

  /* ---------------- 1. ⚡ 짝짓기 게임 (90초 타임어택 · 6쌍 선잇기) ----------------
     2026-12-04 사용자 지정 — "이름을 짝짓기 게임으로. 한 판은 왼쪽 ↔ 오른쪽이 1:1 짝이 되게 하고,
     왼쪽·오른쪽을 차례로 누르면 실제 선(SVG)이 이어지게. 틀리면 감점과 빨간 흔들림만 하고 그 판을
     포기하지 않고 여러 번 다시 시도. 전체 제한시간을 타이트하게 두고 짝을 다 맞추면 즉시 다음 판이
     생겨, 시간 안에 판을 많이 깨울수록 점수가 더 오른다."
     2026-12-05 사용자 지시 — "짝짓기게임은 4대4 보다 더 늘리면 좋겠다 5대5나 6대6" → 한 판을
     **6쌍(좌 6 ↔ 우 6 = 12장)**으로 늘렸다. 카드가 4쌍의 1.5배라 제한시간도 60초 → 90초로
     같은 호흡(한 쌍에 15초)을 유지했고, 빠른 보너스 기준도 20초 → 30초로 함께 옮겼다.
     · 배점 — 정답 1쌍 100점 × 연속 콤보 배수(×1 → ×2 → ×4 → ×8)
              · 판 클리어 보너스 300 → 500 → 700 → 900 … (판마다 +200, 최대 900)
              · 오답 −100점(0점 아래로는 내려가지 않음) · 연속 콤보 리셋 · 재시도 무제한
     · 한 판의 왼쪽 6장과 오른쪽 6장은 서로 다른 순서로 섞어(같은 자리에 같은 쌍이 놓이지 않게)
       위치로 찍는 꼼수를 막는다. 맞힌 두 장은 초록으로 남고 그 사이에 선이 그어진다.
     · 한 판 안에 같은 쌍이 두 번 올라오지 않는다 — 쌍이 6개보다 적은 단원은 있는 만큼만,
       쌍이 8개처럼 6의 배수가 아닌 단원은 덱이 한 바퀴 돈 뒤 남은 쌍부터 다시 채운다.
     2026-12-06 사용자 지시 — "문제에 해당하는 부분이 왼쪽, 답에 해당하는 부분이 오른쪽으로"
     → 왼쪽 열 = 문제(설명·정의), 오른쪽 열 = 답(핵심 개념어·단어)으로 고정한다(qaSides).
     ===================================================================== */
  var COMBO_MULT_MAX = GAME_DEFAULTS.comboMax;
  function comboMult(combo) {
    var m = 1;
    for (var i = 1; i < combo && m < COMBO_MULT_MAX; i++) m *= 2;
    return Math.min(m, COMBO_MULT_MAX);
  }
  /* 2026-12-04 사용자 재지시 — "짝짓기는 4쌍이 다 짝이면 되니 시간을 지금의 반으로 줄여도 될 것 같다.
     시간 안에 짝을 다 맞추면 추가 점수." → 4쌍이던 때는 60초(다른 게임 2분의 절반)로 타이트하게,
     판을 빨리 깰수록 클리어 보너스가 커진다.
     2026-12-05 6쌍 확장 — 카드가 1.5배가 됐으니 제한시간도 60초 → 90초(2분의 3/4)로 옮겨
     한 쌍에 쓰는 시간(15초)과 압박감을 4쌍 때와 같게 맞췄다. 빠른 보너스 기준도 30초로. */
  var MATCH_LIMIT = GAME_DEFAULTS.matchLimit;                 /* 전체 제한시간 90초 — 6쌍 × 15초 */
  var MATCH_PER_BOARD = GAME_DEFAULTS.matchPairs;              /* 한 판 좌우 6쌍(12장) */
  var MATCH_PAIR_SCORE = GAME_DEFAULTS.matchPairScore;
  var MATCH_CLEAR_BONUS = GAME_DEFAULTS.matchClear;          /* 판을 깨면 기본 보너스 */
  var MATCH_SPEED_BONUS = GAME_DEFAULTS.matchSpeed;          /* 6쌍을 빨리 다 맞출수록 커지는 추가 보너스(최대 600) */
  var MATCH_FAST_SEC = GAME_DEFAULTS.matchFast;              /* 30초 안에 깨면 추가 보너스 시작 — 1초 빠를수록 +20 */
  var MATCH_PENALTY = GAME_DEFAULTS.matchPenalty;       /* 오답도 정답(100)과 같은 크기로 감점 */
  var MATCH_READ = GAME_DEFAULTS.matchRead;      /* 읽는 글자 수 → 시간 조절 — 1초에 읽는 글자 수(자/초) */
  var MATCH_TARGET_PAIRS = 30;          /* 👑 끝판왕 정규화 — 2분에 30쌍(6쌍 5판)이면 진행량 만점 */
  var MATCH_BOARD_TARGET_SEC = 15;      /* 한 판(6쌍)을 15초에 깨우는 속도면 속도 보너스 만점 */

  /* 2026-12-06 사용자 지시 — "문제에 해당하는 부분이 왼쪽, 답에 해당하는 부분이 오른쪽으로"
     왼쪽 열 = 문제(설명·정의), 오른쪽 열 = 답(핵심 개념어·단어)으로 고정한다.
     단원마다 pairs의 a·b 순서가 달라(어떤 단원은 a가 개념어, 어떤 단원은 a가 설명) 짝마다
     따로 판단하면 한 판 안에서 좌·우 역할이 섞이므로, **단원 전체를 한 방향으로 통일**한다.
     단원의 짝들을 보고 긴 쪽이 b인 짝이 많으면 그 단원은 b=문제(왼쪽)로, a가 많으면 a=문제로.
     (길이 차 3자 미만인 짝은 투표에서 빼고, 동수면 지은 그대로 둔다) */
  function qaSides(list) {
    var voteB = 0, voteA = 0, i, p, la, lb;
    for (i = 0; i < list.length; i++) {
      p = list[i] || {};
      if (p.a === undefined || p.b === undefined) continue;
      la = U.norm(p.a).length; lb = U.norm(p.b).length;
      if (lb >= la + 3) voteB += 1;          /* b가 더 길다 = b가 설명(문제) */
      else if (la >= lb + 3) voteA += 1;     /* a가 더 길다 = a가 설명(문제) */
    }
    return voteB > voteA;                    /* true면 이 단원은 왼쪽에 b */
  }

  function match(unit, opts) {
    /* 단원 짝 — 같은 문제나 같은 답이 두 번 나오면 어느 카드가 짝인지 모호해지므로 먼저 지운다 */
    var src = (unit && unit.pairs) || [], seen = {}, pool = [];
    var swap = qaSides(src);
    for (var i = 0; i < src.length; i++) {
      var p = src[i] || {};
      if (p.a === undefined || p.b === undefined) continue;
      var q = swap ? String(p.b) : String(p.a), k = swap ? String(p.a) : String(p.b);
      var kq = U.norm(q), kk = U.norm(k);
      if (!kq || !kk || seen[kq] || seen[kk]) continue;
      seen[kq] = 1; seen[kk] = 1;
      pool.push({ q: q, k: k });             /* q = 문제(왼쪽) · k = 답(오른쪽) */
    }
    if (!pool.length) return null;
    var per = Math.min(MATCH_PER_BOARD, pool.length);
    pool = roundPick(pool, pool.length, function (p) { return U.norm(p.k); }, prevKeys(opts));
    var pairDeck = makeDeck(pool.map(function (p, i) { return i; }), function (i) { return U.norm(pool[i].k); });
    var state = {
      pool: pool, perBoard: per, limit: limitOf(opts, MATCH_LIMIT),
      startedAt: Date.now(), finishedAt: 0, done: false, finishReason: '',
      usedAll: {},                    /* 이번 회차에 이미 쓴 쌍 — 새 판은 안 쓴 쌍을 먼저 */
      left: [], right: [], links: [],
      matched: 0, boardMatched: 0, boards: 0,
      selected: { side: '', idx: -1 }, misses: 0, combo: 0, maxCombo: 0,
      score: 0, phase: 'play', lastBoard: null, lastMiss: null,
      boardStartedAt: Date.now(), lastRefill: null,
      /* 2026-12-04 — 나중에 '학생 평균 풀이 시간'으로 제한시간을 자동 조정할 수 있게
         판마다 소요 시간·실수·점수를 깨끗한 기록으로 남긴다 */
      records: [], boardMisses: 0,
      /* 2026-12-06 사용자 지시 — "읽는 글자수에 따라 시간 조절"
         판마다 6쌍의 글자 수를 세어, 그 글자를 읽는 시간(자/초)만큼 제한시간을 더한다.
         짧은 어휘는 거의 그대로(타이트), 긴 설명형 뜻은 읽는 만큼 넉넉하게. */
      boardChars: 0, boardExtra: 0, readExtra: 0
    };
    function elapsed() { return Math.max(0, ((state.finishedAt || Date.now()) - state.startedAt) / 1000); }
    function remaining() { return Math.max(0, state.limit - elapsed()); }
    /* 왼쪽(side 'a') = 문제, 오른쪽(side 'b') = 답 — 2026-12-06 사용자 지시 */
    function item(side, pid) {
      var p = pool[pid];
      return { pid: pid, side: side, text: side === 'a' ? p.q : p.k, matched: false };
    }
    /* 한 판에 올릴 쌍 — 덱에서 앞에서부터 꺼낸다(한 바퀴를 다 쓴 뒤에야 다시 섞인다).
       단원 쌍이 6개보다 적으면 있는 만큼만 올린다(per = min(6, pool.length)).
       2026-12-05 6쌍 확장 — 덱이 한 바퀴 돌아 다시 섞였을 때 이번 판에 이미 오른 쌍이 또 나오면
       같은 단어가 좌우에 두 번 깔려 짝이 꼬이므로, 이번 판에 오른 쌍은 건너뛰고 다음 쌍을 꺼낸다. */
    function drawPids(n) {
      var out = [], onBoard = {}, guard = 0, j;
      while (out.length < n && guard++ < 400) {
        var x = pairDeck.next();
        if (x === null) break;
        if (onBoard[x]) continue;               /* 이번 판에 이미 오른 쌍 — 같은 판 중복 금지 */
        onBoard[x] = 1;
        out.push(x);
      }
      for (j = 0; j < out.length; j++) state.usedAll[out[j]] = 1;
      return out;
    }
    /* 새 판 — 왼쪽·오른쪽을 각각 섞고, 같은 자리에 같은 쌍이 놓이지 않게 오른쪽을 한 번 더 돌린다 */
    function makeBoard() {
      var prev = {}, j;
      for (j = 0; j < state.left.length; j++) if (state.left[j]) prev[state.left[j].pid] = 1;
      var pids = drawPids(per);
      var leftPids = U.shuffle(pids.slice());
      var rightPids = U.shuffle(pids.slice());
      /* 같은 자리에 같은 쌍이 놓이면 위치로 찍는 꼼수가 통한다 — 어긋난(derangement) 순서가 나올 때까지 다시 섞는다 */
      for (var tries = 0; tries < 40 && rightPids.length > 1; tries++) {
        var same = 0;
        for (j = 0; j < rightPids.length; j++) if (rightPids[j] === leftPids[j]) same += 1;
        if (!same) break;
        rightPids = U.shuffle(pids.slice());
      }
      state.left.length = 0;
      for (j = 0; j < leftPids.length; j++) state.left.push(item('a', leftPids[j]));
      state.right.length = 0;
      for (j = 0; j < rightPids.length; j++) state.right.push(item('b', rightPids[j]));
      /* 읽는 글자 수 → 이 판에 더 줄 시간(초). 판을 깔 때마다 제한시간에 더한다. */
      var chars = 0;
      for (j = 0; j < leftPids.length; j++) {
        var pp = pool[leftPids[j]] || {};
        chars += String(pp.q || '').length + String(pp.k || '').length;
      }
      state.boardChars = chars;
      state.boardExtra = Math.ceil(chars / Math.max(1, MATCH_READ));
      state.readExtra = (state.readExtra || 0) + state.boardExtra;
      state.limit = Math.round((state.limit + state.boardExtra) * 10) / 10;
      state.boardMatched = 0;
      state.boardMisses = 0;
      state.links.length = 0;
      state.selected = { side: '', idx: -1 };
      state.phase = 'play';
      state.boardStartedAt = Date.now();
      return state.left.length;
    }
    makeBoard();
    function finish(reason) {
      if (state.done) return { state: 'done', score: state.score };
      state.done = true; state.finishedAt = Date.now();
      state.finishReason = reason || 'time';
      saveBest((unit.id || 'unit') + ':match', state.score);
      return { state: 'done', score: state.score };
    }
    function pick(side, idx) {
      if (state.done) return { state: 'done' };
      if (state.phase !== 'play') return { state: 'wait' };        /* 판을 다 이은 뒤 다음 판 준비 중 */
      var arr = side === 'a' ? state.left : state.right;
      var it = arr[idx];
      if (!it) return { state: 'none' };
      if (it.matched) return { state: 'taken', side: side, idx: idx };
      var sel = state.selected;
      if (!sel.side) { state.selected = { side: side, idx: idx }; return { state: 'pick', side: side, idx: idx }; }
      if (sel.side === side) {
        if (sel.idx === idx) { state.selected = { side: '', idx: -1 }; return { state: 'unpick' }; }
        state.selected = { side: side, idx: idx }; return { state: 'pick', side: side, idx: idx };
      }
      var otherArr = sel.side === 'a' ? state.left : state.right;
      var other = otherArr[sel.idx];
      var l = sel.side === 'a' ? sel.idx : idx;
      var r = sel.side === 'b' ? sel.idx : idx;
      state.selected = { side: '', idx: -1 };
      if (other && !other.matched && other.pid === it.pid) {
        other.matched = true; it.matched = true;
        state.boardMatched += 1; state.matched += 1;
        state.combo += 1;
        if (state.combo > state.maxCombo) state.maxCombo = state.combo;
        var mult = comboMult(state.combo), gain = MATCH_PAIR_SCORE;   /* 콤보는 연출만 — 점수는 정답 1쌍당 +100 */
        addScore(state, gain);
        var link = { l: l, r: r, pid: it.pid, n: state.links.length + 1 };
        state.links.push(link);
        if (state.boardMatched >= state.left.length) {
          state.boards += 1;
          var boardSec = Math.max(0, Math.round((Date.now() - state.boardStartedAt) / 10) / 100);
          /* 시간 안에 6쌍을 다 맞춘 추가 점수 — 빠를수록 크다(30초 기준 · 초당 20점 · 최대 600) */
          var fastSec = MATCH_FAST_SEC + state.boardExtra;     /* 긴 글 판은 빨리 깨는 기준도 그만큼 늦춘다 */
          var speedBonus = Math.max(0, Math.min(MATCH_SPEED_BONUS,
            Math.round((fastSec - boardSec) * (MATCH_SPEED_BONUS / fastSec))));
          var bonus = MATCH_CLEAR_BONUS + speedBonus;
          addScore(state, bonus);
          state.phase = 'board';
          state.lastBoard = { board: state.boards, bonus: bonus, speedBonus: speedBonus, score: state.score,
                              combo: state.combo, pairs: state.left.length, seconds: boardSec };
          state.records.push({ board: state.boards, pairs: state.left.length, seconds: boardSec,
                               misses: state.boardMisses, bonus: bonus, speedBonus: speedBonus, score: state.score });
          return { state: 'clear', gain: gain, mult: mult, combo: state.combo, bonus: bonus,
                   speedBonus: speedBonus, seconds: boardSec,
                   boards: state.boards, link: link, links: state.links.length,
                   score: state.score, left: l, right: r };
        }
        return { state: 'match', gain: gain, mult: mult, combo: state.combo, maxCombo: state.maxCombo,
                 link: link, links: state.links.length, left: l, right: r, matched: state.matched,
                 score: state.score };
      }
      /* 오답 — 감점만 하고 그 판은 계속(재시도 무제한) */
      state.misses += 1; state.boardMisses += 1; state.combo = 0;
      var pen = Math.min(state.score, MATCH_PENALTY);
      addScore(state, -pen);                    /* 정답과 같은 크기(−100)로 감점, 바닥 0점 */
      state.lastMiss = { left: l, right: r, penalty: pen };
      return { state: 'miss', left: l, right: r, penalty: pen, misses: state.misses, combo: 0, score: state.score };
    }
    /* 판을 다 이은 뒤 화면이 부른다 — 새 판을 깐다(남은 시간이 있으면 계속) */
    function advance() {
      if (state.done) return { state: 'done' };
      if (state.phase !== 'board') return { state: 'none' };
      makeBoard();
      return { state: 'next', board: state.boards + 1, left: state.left.length, right: state.right.length };
    }
    return { type: 'match', state: state, left: state.left, right: state.right,
             pick: pick, advance: advance, finish: finish, score: function () { return state.score; },
             elapsed: elapsed, remaining: remaining, limit: state.limit,
             links: function () { return state.links; },
             records: function () { return state.records.slice(); },
             isDone: function () { return state.done; }, best: bestOf((unit.id || 'unit') + ':match') };
  }

  /* ---------------- 2. 연표 순서 배틀 (2분 연속) ----------------
     2026-12-04 사용자 지정 — "모든 게임 기본 2분, 제한시간 안에 판이 계속 이어지고 빨리 풀수록
     더 많은 판을 풀어 점수가 오른다. 정답 점수만큼 오답도 같은 크기로 감점."
     → 한 판(연표 한 줄)을 맞히면 +300(판 클리어 보너스)하고 즉시 다음 판이 깔린다.
       확인을 눌렀는데 순서가 틀리면 −20. 2분이 끝나면 종료.
     2026-12-04 사용자 지시 — "연표는 6개라 너무 어렵고 불필요한 항목도 있다. 5개(5! = 120가지)로 줄여라."
     → 한 판은 **5개**(단원 연표가 5개보다 적으면 그 수만큼). 판마다 덱에서 다른 사건을 골라
       여러 판을 풀어도 매번 다른 5개가 나온다(고른 5개는 늘 연대순으로 rank를 매긴다).
     기존 '정답이면 그 판 끝'·'40초 한 판' 구조를 2분 연속 구조로 바꿨다.
     2026-12-04 사용자 재지시 — "역사 순서문제는 처음에 올바른 순서를 몇 초간 보여 주고 순서를 섞으면
     되겠다. 두 판째도 마찬가지." → 판마다 phase 'preview'로 **정답 순서를 5초** 보여 준 뒤
     shuffleNow()가 카드를 섞고 'play'가 된다(두 번째 판부터도 같다). */
  var TIMELINE_LIMIT = GAME_DEFAULTS.timelineLimit;   /* 연표 게임 전체 제한시간(초) */
  var TIMELINE_SOLVE_BONUS = GAME_DEFAULTS.timelineSolve;
  var TIMELINE_PREVIEW = GAME_DEFAULTS.timelinePreview;             /* 판마다 정답 순서를 보여 주는 시간(초) */
  var TIMELINE_ITEMS = GAME_DEFAULTS.timelineItems;               /* 한 판 사건 수 — 6!(720)은 너무 어려워 5!(120)로 */
  /* 2026-12-04 사용자 지시 — "연표는 5개 배열이라 시행착오가 생긴다. 오답 감점을−20으로 완화."
     (짝짓기는 사용자 정정으로 −100 그대로, 카드 뒤집기만 −10) */
  var TIMELINE_MISS_PENALTY = GAME_DEFAULTS.timelineMiss;
  /* 연도 표기 — 기원전은 음수로 들어오므로 화면에는 '기원전 3500년'으로 보여 준다(2026-12-04 세계사). */
  function yearText(y) {
    var n = Number(y);
    if (y === null || y === undefined || String(y).trim() === '' || !isFinite(n)) return String(y === null || y === undefined ? '' : y);
    if (n < 0) return '기원전 ' + (-n) + '년';
    return n + '년';
  }
  function timeline(unit, opts) {
    /* 기원전(음수)~기원후가 섞인 연표도 언제나 연대순이 되도록 연도로 한 번 정렬한다.
       (rank는 이 정렬된 순서로 매긴다 — JSON 파일 순서에 기대지 않는다) */
    var src = (unit.timeline || []).slice().sort(function (a, b) {
      var ya = Number(a && a.year), yb = Number(b && b.year);
      if (!isFinite(ya)) ya = 0;
      if (!isFinite(yb)) yb = 0;
      return ya - yb;
    });
    if (src.length < 3) return null;
    var pool = src.map(function (t, i) { return { year: t.year, event: t.event, order: i }; });
    var perRound = Math.min(TIMELINE_ITEMS, pool.length);
    var deck = makeDeck(pool, function (t) { return U.norm(t.event); });
    var ordered = [];                   /* 이번 판에 낼 사건 — 연대순으로 rank를 매긴다 */
    var keyOf = function (t) { return U.norm(t.event); };
    var state = {
      items: [], picks: [], tries: 0, round: 0, solvedRounds: 0, missedChecks: 0,
      score: 0, limit: limitOf(opts, TIMELINE_LIMIT), startedAt: Date.now(), finishedAt: 0,
      roundStartedAt: Date.now(), records: [], done: false, finishReason: '',
      failed: false, solved: false,
      phase: 'preview', previewLimit: TIMELINE_PREVIEW, previewAt: Date.now()
    };
    function elapsed() { return Math.max(0, ((state.finishedAt || Date.now()) - state.startedAt) / 1000); }
    function firstWrong() {
      for (var i = 0; i < state.items.length; i++) if (state.items[i].rank !== i) return i;
      return -1;
    }
    /* 한 판 깔기 — 5개를 덱에서 골라 연대순으로 rank를 매긴 뒤 정답 순서대로 보여 주고(preview)
       5초 뒤 섞는다(play). 두 번째 판부터도 똑같이 정답 순서를 먼저 보여 준다. */
    function deal() {
      var picks = [], guard = 0, it, d, dup, i;
      if (pool.length <= perRound) picks = pool.slice();
      else {
        while (picks.length < perRound && guard++ < perRound * 4) {
          it = deck.next();
          if (!it) break;
          dup = false;
          for (d = 0; d < picks.length; d++) if (picks[d].order === it.order) { dup = true; break; }
          if (dup) continue;                        /* 같은 판에 같은 사건 두 번 금지 */
          picks.push(it);
        }
      }
      picks.sort(function (a, b) { return a.order - b.order; });
      ordered = picks.map(function (t, idx) { return { year: yearText(t.year), event: t.event, rank: idx }; });
      state.items.length = 0;
      for (i = 0; i < ordered.length; i++) state.items.push(ordered[i]);
      state.picks = []; state.tries = 0; state.round += 1;
      state.roundStartedAt = Date.now();
      state.failed = false; state.solved = false;
      state.phase = 'preview';
      state.previewAt = Date.now();
      state.previewLimit = TIMELINE_PREVIEW;
      /* 이번 판에 섞일 순서 — 2판째는 앞 판과 같은 순서가 나오지 않게 미리 정해 둔다 */
      state.playOrder = noSameOrder(U.shuffle(ordered.slice()), keyOf, prevKeys(opts));
      return state.items.length;
    }
    /* 정답 순서를 보여 준 시간이 끝났을 때(또는 '바로 시작') — 카드를 섞어 본 게임으로 */
    function shuffleNow() {
      if (state.done) return { state: 'done', score: state.score };
      if (state.phase !== 'preview') return { state: 'none' };
      var sh = (state.playOrder && state.playOrder.length ? state.playOrder.slice() : U.shuffle(state.items.slice()));
      var same = true, i;
      for (i = 0; i < sh.length; i++) if (sh[i].rank !== i) { same = false; break; }
      if (same) sh.push(sh.shift());                      /* 섞었는데 그대로면 한 칸 돌린다 */
      state.playOrder = null;
      state.items.length = 0;
      for (i = 0; i < sh.length; i++) state.items.push(sh[i]);
      state.phase = 'play';
      state.picks = [];
      return { state: 'play', items: state.items.length };
    }
    /* 남은 외우기 시간(초) — 화면이 0.01초 단위로 보여 준다 */
    function previewLeft() {
      if (state.phase !== 'preview') return 0;
      return Math.max(0, state.previewLimit - (Date.now() - state.previewAt) / 1000);
    }
    function finish(reason) {
      if (state.done) return { state: 'done', score: state.score };
      state.done = true; state.finishedAt = Date.now(); state.finishReason = reason || 'time';
      saveBest((unit.id || 'unit') + ':timeline', state.score);
      return { state: 'done', score: state.score };
    }
    function tap(idx) {
      if (state.done || state.solved) return { state: 'done' };
      if (state.phase !== 'play') return { state: 'preview' };
      var pos = state.picks.indexOf(idx);
      if (pos >= 0) { state.picks.splice(pos, 1); return { state: 'unpick', idx: idx }; }
      state.picks.push(idx);
      if (state.picks.length < 2) return { state: 'pick', idx: idx };
      var a = state.picks[0], b = state.picks[1];
      var tmp = state.items[a]; state.items[a] = state.items[b]; state.items[b] = tmp;
      state.picks = [];
      return { state: 'swap', a: a, b: b };
    }
    function check() {
      if (state.done) return { ok: false, state: 'done', tries: state.tries, score: state.score, wrongAt: -1 };
      if (state.phase !== 'play') return { ok: false, state: 'preview', tries: state.tries, score: state.score, wrongAt: -1 };
      state.tries += 1;
      var ok = true;
      for (var i = 0; i < state.items.length; i++) if (state.items[i].rank !== i) { ok = false; break; }
      if (ok) {
        state.solved = true; state.solvedRounds += 1;
        addScore(state, TIMELINE_SOLVE_BONUS);
        state.records.push({ round: state.round, seconds: Math.max(0, Math.round((Date.now() - state.roundStartedAt) / 10) / 100),
                             tries: state.tries, bonus: TIMELINE_SOLVE_BONUS, score: state.score });
        saveBest((unit.id || 'unit') + ':timeline', state.score);
        return { ok: true, state: 'solved', tries: state.tries, score: state.score, round: state.round, wrongAt: -1 };
      }
      state.missedChecks += 1;
      addScore(state, -TIMELINE_MISS_PENALTY);
      return { ok: false, state: 'miss', tries: state.tries, score: state.score, wrongAt: firstWrong(), penalty: TIMELINE_MISS_PENALTY };
    }
    /* 정답을 본 뒤 화면이 부른다 — 다음 연표 판 */
    function nextRound() {
      if (state.done) return { state: 'done', score: state.score };
      deal();
      return { state: 'next', round: state.round, score: state.score };
    }
    /* 제한시간 초과 = 게임 종료(2분) */
    function timeout() {
      return finish('time');
    }
    deal();
    return { type: 'timeline', state: state, items: state.items, tap: tap, check: check, score: function () { return state.score; },
             yearText: yearText,
             nextRound: nextRound, shuffleNow: shuffleNow, previewLeft: previewLeft,
             previewLimit: TIMELINE_PREVIEW, finish: finish, timeout: timeout, limit: state.limit,
             perRound: perRound, penalty: TIMELINE_MISS_PENALTY,
             records: function () { return state.records.slice(); },
             elapsed: elapsed, isDone: function () { return state.done; },
             best: bestOf((unit.id || 'unit') + ':timeline') };
  }

  /* ---------------- 3. 암기 빈칸 스피드 (2분 연속) ----------------
     2026-12-02 개편 — 보기를 6개로 줄이고 2차 빈칸의 짧은 개념어를 정답으로.
     2026-12-04 사용자 지정 — "2분 동안 문항이 계속 이어지고, 정답 +100 · 오답 −100."
     → 한 바퀴(8문항)를 다 풀면 같은 단원 문항을 다시 섞어 이어 붙인다(방금 푼 문항은 뒤로).
       제한시간은 전체 2분 하나뿐이고, 문항별 7초 제한은 없앴다(전체 시간이 자연스러운 압박). */
  var SPRINT_LIMIT = GAME_DEFAULTS.sprintLimit;    /* 암기 스피드 전체 제한시간(초) */
  var SPRINT_MAX = GAME_DEFAULTS.sprintChoices;            /* 보기(정답 포함) 최대 6개 */
  var SPRINT_ANS_MAX = 8;        /* 보기·풍선에 넣을 수 있는 답 길이 */
  var SPRINT_QUESTIONS = GAME_DEFAULTS.sprintQuestions;      /* 한 판 문항 수 */

  /* 괄호·대괄호 부연을 떼어 핵심어만 남긴다 — '영고 (12월)' → '영고', '밀도[g/mL]' → '밀도' */
  function sprintAnswer(raw) {
    var t = (raw === null || raw === undefined) ? '' : String(raw).trim();
    t = t.replace(/\([^)]*\)/g, ' ').replace(/\[[^\]]*\]/g, ' ');
    return t.replace(/\s+/g, ' ').trim();
  }
  /* 2026-12-04 사용자 지정 — "전 게임 문제 지문은 최대한 간결하게".
     화면에 보이는 문제 문장을 다듬는다 — 태그·중복 공백을 지우고, 70자를 넘으면 문장 경계에서 자른다.
     `@@` 빈칸이 있는 문장은 빈칸 뒤까지는 반드시 남긴다(빈칸이 잘리면 문제가 안 된다). */
  var Q_BRIEF_MAX = 70;
  function briefQ(raw, max) {
    var t = String(raw === null || raw === undefined ? '' : raw)
      .replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
    max = Math.max(20, Number(max) || Q_BRIEF_MAX);
    if (t.length <= max) return t;
    var cut = -1, at = t.indexOf('@@');
    if (at >= 0 && at + 2 <= max) cut = at + 2;
    if (cut < 0) {
      var dot = t.lastIndexOf('. ', max);
      if (dot > max * 0.35) cut = dot + 1;
    }
    if (cut < 0) cut = max;
    t = t.slice(0, cut).replace(/[\s,·]+$/, '');
    return /[.!?…]$/.test(t) ? t : t + '…';
  }
  /* 2026-12-04 사용자 지정 — "풍선·스피드·짝짓기·카드처럼 훑어보며 푸는 게임은 질문을 최대한 짧게.
     간식(행맨)·틱택토는 문제가 길어도 된다(원문 유지)."
     → 문장을 절(마침표·쉼표·가운뎃점)로 나눠 **@@ 빈칸을 품은 절**만 남기고, 그래도 길면
       빈칸을 중심으로 잘라 한눈에 읽히는 질문으로 만든다. */
  function coreQ(raw, max) {
    var t = String(raw === null || raw === undefined ? '' : raw).replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
    max = Math.max(12, Number(max) || 26);
    if (!t) return '';
    var parts = [], cur = '';
    for (var i = 0; i < t.length; i++) {
      cur += t.charAt(i);
      if ('.?!,·'.indexOf(t.charAt(i)) >= 0) { if (cur.trim()) parts.push(cur.trim()); cur = ''; }
    }
    if (cur.trim()) parts.push(cur.trim());
    var pick = parts[0] || t;
    for (var j = 0; j < parts.length; j++) if (parts[j].indexOf('@@') >= 0) { pick = parts[j]; break; }
    pick = pick.replace(/[,·]$/, '').trim();
    if (pick.length <= max) return pick;
    var at = pick.indexOf('@@');
    var start = 0;
    if (at >= 0) start = Math.max(0, Math.min(pick.length - max, at - Math.floor((max - 4) / 2)));
    var out = pick.slice(start, start + max).trim();
    if (start > 0) out = '…' + out;
    if (start + max < pick.length) out = out + '…';
    if (at >= 0 && out.indexOf('@@') < 0) out = out + ' @@"'.replace('"', '');
    return out;
  }
  /* 스피드·풍선 답으로 쓸 만한 '짧은 핵심어'인지 — 길고 여러 개념을 늘어놓은 답은 뺀다 */
  function sprintShort(raw) {
    var t = sprintAnswer(raw);
    if (!t || t.length > SPRINT_ANS_MAX) return '';
    if (/[·,]/.test(t)) return '';          /* '가족·또래 집단·학교·대중 매체' 같은 나열 답 */
    if (/→/.test(t)) return '';             /* '고구려 → 백제 → 신라' 같은 순서 답 */
    return t;
  }

  /* 스피드·풍선 문항 — 1순위 2차 빈칸(문장 + 짧은 개념어 + 검증된 오답 보기),
     빈칸이 모자란 단원만 암기 퀴즈에서 괄호를 떼고 짧은 핵심어로 채운다. */
  function sprintItems(unit) {
    var out = [], seen = {};
    function push(q, a, tip, id, choices) {
      var ans = sprintShort(a);
      if (!ans) return false;
      var k = U.norm(ans);
      if (!k || seen[k]) return false;
      seen[k] = 1;
      /* 2026-12-04 사용자 재지정 — 암기 스피드는 문제를 원문 그대로 보여 준다(짧게 자르지 않는다) */
      out.push({ i: out.length, id: id || ('sprint-' + out.length), q: String(q || '').replace(/\s+/g, ' ').trim(),
                 a: ans, tip: tip || '', choices: (choices || []).slice() });
      return true;
    }
    /* 짧은 답부터 — 한 화면 보기에서 10초 안에 읽히는 핵심어 위주로 */
    var bl = U.shuffle((unit.blanks || []).slice());
    bl.sort(function (x, y) { return sprintAnswer(x.answer).length - sprintAnswer(y.answer).length; });
    for (var i = 0; i < bl.length && out.length < SPRINT_QUESTIONS; i++) {
      push(bl[i].text, bl[i].answer, bl[i].sol || bl[i].tip, bl[i].id, bl[i].choices);
    }
    var ms = U.shuffle((unit.memorize || []).slice());
    for (var j = 0; j < ms.length && out.length < SPRINT_QUESTIONS; j++) {
      push(ms[j].q, ms[j].a, ms[j].tip, 'memo-' + j, []);
    }
    return out;
  }

  /* 보기 6개 — 정답 + 그 문항의 오답 3개 + 같은 결의 다른 개념어. 가나다순. */
  function sprintBank(unit, it) {
    var ansNorm = U.norm(it.a);
    /* '영고'가 '영고 (12월)' 옆에 있으면 길이만 보고 찍는다 — 정답을 품은 말(또는 정답이 품은 말)은 뺀다 */
    function far(w) {
      var k = U.norm(w);
      if (!k) return false;
      if (k === ansNorm) return true;
      return !(ansNorm && (ansNorm.indexOf(k) >= 0 || k.indexOf(ansNorm) >= 0));
    }
    var pseudo = { id: it.id || ('sprint-' + it.i), answer: it.a, choices: it.choices || [] };
    var bank = (U.wordBank ? U.wordBank(unit, pseudo, null, SPRINT_MAX) : []).filter(far);
    var seen = {};
    bank.forEach(function (w) { seen[U.norm(w)] = 1; });
    function add(w) {
      var t = (w === null || w === undefined) ? '' : String(w).trim();
      if (!t || !far(t)) return false;
      var k = U.norm(t);
      if (!k || seen[k]) return false;
      seen[k] = 1; bank.push(t); return true;
    }
    if (bank.length < SPRINT_MAX) {
      var kind = U.wordKind(it.a), pool = [];
      (unit.blanks || []).forEach(function (b) {
        pool.push(sprintAnswer(b.answer));
        (b.choices || []).forEach(function (c) { pool.push(c); });
      });
      (unit.memorize || []).forEach(function (m) { pool.push(sprintAnswer(m.a)); });
      (unit.concepts || []).forEach(function (c) { (c.terms || []).forEach(function (t) { pool.push(t.t); }); });
      pool = pool.filter(function (w) {
        var t = sprintAnswer(w);
        return t && t.length <= SPRINT_ANS_MAX + 2 && far(t);
      });
      /* 2026-12-06 사용자 지시 — 숫자를 묻는 문항은 보기도 숫자만(개념어를 섞지 않는다) */
      if (kind === 'num') pool = pool.filter(function (w) { return U.wordKind(sprintAnswer(w)) === 'num'; });
      pool.sort(function (x, y) {
        var kx = U.wordKind(x) === kind ? 0 : 1, ky = U.wordKind(y) === kind ? 0 : 1;
        return kx - ky || Math.abs(String(x).length - it.a.length) - Math.abs(String(y).length - it.a.length);
      });
      pool.forEach(add);
    }
    return bank.slice(0, SPRINT_MAX).sort(U.koCompare);      /* 가나다순 — 위치로 답을 찍지 못하게 */
  }

  function sprint(unit, opts) {
    var src = sprintItems(unit);
    if (!src.length) return null;
    var items = src.map(function (it) { it.bank = sprintBank(unit, it); return it; })
      .filter(function (it) { return it.bank.length >= 3; });      /* 보기가 하나뿐이면 고를 수가 없다 */
    if (!items.length) return null;
    /* 2026-12-04 — 2분(120초) 동안 문항이 계속 이어진다. 정답 +100 · 오답 −100(바닥 0점)
       문항은 **덱 소진** — 한 바퀴를 다 쓴 뒤에야 다시 섞여 2바퀴째가 나온다. */
    var order = roundPick(items, 0, function (it) { return U.norm(it.a); }, prevKeys(opts));
    var deck = makeDeck(order, function (it) { return U.norm(it.a); });
    var state = { items: deck.take(SPRINT_QUESTIONS), idx: 0, score: 0, streak: 0, maxStreak: 0,
                  answered: 0, correct: 0, misses: 0, limit: limitOf(opts, SPRINT_LIMIT),
                  startedAt: Date.now(), finishedAt: 0, done: false, finishReason: '' };
    function current() { return state.items[state.idx] || null; }
    function elapsed() { return Math.max(0, ((state.finishedAt || Date.now()) - state.startedAt) / 1000); }
    /* 문제가 떨어지면 덱에서 이어서 꺼낸다 — 한 바퀴를 다 쓴 뒤에야 다시 섞인다 */
    function extend() {
      var batch = deck.take(Math.max(SPRINT_QUESTIONS, deck.size()));
      for (var i = 0; i < batch.length; i++) state.items.push(batch[i]);
    }
    function answer(v) {
      var it = current();
      if (!it || state.done) return { state: 'done', score: state.score };
      var ok = U.answerMatch(v, it.a, []);
      state.answered += 1;
      if (ok) {
        state.correct += 1; state.streak += 1;
        if (state.streak > state.maxStreak) state.maxStreak = state.streak;
        addScore(state, SCORE_HIT);
      } else { state.misses += 1; state.streak = 0; addScore(state, -SCORE_MISS); }
      return { ok: ok, state: ok ? 'hit' : 'miss', answer: it.a, gain: ok ? SCORE_HIT : -SCORE_MISS,
               score: state.score, streak: state.streak };
    }
    function next() {
      if (state.done) return { state: 'done', score: state.score };
      state.idx += 1;
      if (state.idx >= state.items.length) extend();
      return { state: 'next', score: state.score, idx: state.idx };
    }
    function finish(reason) {
      if (state.done) return { state: 'done', score: state.score };
      state.done = true; state.finishedAt = Date.now(); state.finishReason = reason || 'time';
      saveBest((unit.id || 'unit') + ':sprint', state.score);
      return { state: 'done', score: state.score };
    }
    return { type: 'sprint', state: state, current: current, answer: answer, next: next, finish: finish,
             elapsed: elapsed, isDone: function () { return state.done; }, score: function () { return state.score; },
             bank: function (it) { return (it && it.bank) ? it.bank : []; },
             best: bestOf((unit.id || 'unit') + ':sprint') };
  }

  /* ---------------- 4. 🎈 풍선 터트리기 ---------------- */
  /* 2026-12-02 z11 전면 개편 — 사용자 지시 그대로:
     "풍선내려오는 면적이 작네 위에 모두 없애고 상단 맨위까지 하늘로 하고 풍선크기는 더 줄이고
      문제수는 빈칸넣기 정도로 늘리고 일렬로 내려오는것보다는 코카가 줄에 매달린 풍선을 잡고 있다가
      게임시작하면 놓치고 하늘로 좌우로 역동적으로 움직이면서 올라갔으면 좋겠어"
     · 무대 — 게임 화면의 헤더·카드 여백을 없애고 화면 맨 위부터 맨 아래까지 하늘로 채운다(화면은 student.js,
       이 파일은 하늘 안에서 풍선이 움직이는 계산만 맡는다). 문제는 아래 얇은 띠 하나에만 둔다.
     · 오프닝 — 코카가 줄에 매단 풍선을 쥐고 있다가(BALLOON_INTRO초) 손을 놓는다. 그때부터 풍선이
       아래(문제 띠 뒤)에서 위(하늘 끝)로 올라간다. → 내려오던 것을 올라가는 방식으로 뒤집었다.
     · 상승 — 한 줄로 줄 세우지 않는다. 풍선마다 다른 가로 레인, 큰 사인파 + 작은 두 번째 물결의 좌우 흔들림,
       기울기, 끈 흔들림, 오르는 속도 편차를 주어 둥실둥실 역동적으로 올라간다.
     · 크기·문제 수 — 풍선 폭 17%(예전 4열 21%보다 작다). 문제는 그 단원 2차 빈칸 **전부**(12개)를 쓰고,
       모자라면 암기 퀴즈의 짧은 핵심어로 16문항까지 채운다(BALLOON_FILL_TO).
     · 흐름 — 하늘에는 늘 5개가 떠 있다. 하나를 터트리거나 하나가 하늘 끝으로 날아가면 그 자리에 다음
       풍선이 바로 올라온다(전체 리셋 없음). 지금 문제의 풍선이 **가장 먼저 떠난 풍선**이라 늘 긴장감이 있다.
     · 점수 — 정답 +100(펑), 오답 −100(빨간 흔들림, 풍선은 그대로라 여러 번 누를 수 있다).
     · 종료 — 모든 문제를 맞히면 클리어, 풍선이 모두 하늘 끝으로 날아가면 종료.
     레인·사인파·상승 계산은 모두 여기(tick)에 있어 화면 없이 검증한다. */
  var BALLOON_LIMIT = GAME_DEFAULTS.balloonLimit;   /* 풍선 게임 전체 제한시간(초) */
  var BALLOON_MAX_Q = GAME_DEFAULTS.balloonMaxQ;        /* 한 판 최대 문항 */
  var BALLOON_FILL_TO = GAME_DEFAULTS.balloonFillTo;      /* 빈칸이 모자란 단원은 암기 퀴즈로 이만큼까지 채운다 */
  var BALLOON_STAGE = GAME_DEFAULTS.balloonStage;         /* 하늘에 동시에 떠 있는 풍선 수 = 가로 레인 수 */
  var BALLOON_INTRO = GAME_DEFAULTS.balloonIntro;         /* 코카가 줄을 쥐고 있다 놓치는 오프닝(초) */
  var BALLOON_CROSS = GAME_DEFAULTS.balloonCross;        /* 풍선 하나가 하늘 아래에서 끝까지 올라가는 시간(초)
                                    2026-12-03 z7 18→13초로 빨라졌다가, 2026-12-04 사용자 지정
                                    "올라가서 없어지는 시간 조금 늘리기 — 적당히 읽고 터뜨릴 수 있게"로 13→17초. */
  var BALLOON_BOTTOM = 104;      /* 출발 높이(%) — 하늘 아래(문제 띠 뒤) */
  var BALLOON_TOP = -12;         /* 이 위로 올라가면 하늘 끝 — 날아간 것 */
  var BALLOON_FAN = 7;           /* 오프닝에서 첫 풍선들이 계단처럼 흩어지는 간격(%p) */
  var BALLOON_WIDTH = GAME_DEFAULTS.balloonWidth;        /* 풍선 폭(하늘 폭 %) — 예전 4열 21%보다 더 작다 */
  var BALLOON_HIT = GAME_DEFAULTS.balloonHit;          /* 정답 +100 */
  var BALLOON_WRONG = -GAME_DEFAULTS.balloonWrong;      /* 오답 −100 — 정답과 같은 크기 */

  /* 이 단원의 풍선 문항 — 2차 빈칸(문장 + 짧은 개념어)을 **빠짐없이**, 모자라면 암기 퀴즈의
     짧은 핵심어로 16문항까지 채운다. 같은 답(정규화)은 한 번만 — 풍선 글자가 겹치면 안 된다. */
  function balloonQuestions(unit, opts) {
    var out = [], seen = {};
    function push(q, a, tip, id) {
      var ans = sprintShort(a);
      if (!ans) return false;
      var k = U.norm(ans);
      if (!k || seen[k]) return false;
      seen[k] = 1;
      out.push({ i: out.length, id: id || ('balloon-' + out.length), q: coreQ(q, 22), a: ans, tip: tip || '' });
      return true;
    }
    /* 2026-12-03 z7 — 2판째는 1판에 안 나온 문제를 먼저 */
    var bl = roundPick((unit.blanks || []).slice(), 0, function (b) { return U.norm(b.text); }, prevKeys(opts));
    for (var i = 0; i < bl.length && out.length < BALLOON_MAX_Q; i++) {
      push(bl[i].text, bl[i].answer, bl[i].sol || bl[i].tip, bl[i].id);
    }
    var ms = U.shuffle((unit.memorize || []).slice());
    for (var j = 0; j < ms.length && out.length < BALLOON_FILL_TO; j++) {
      push(ms[j].q, ms[j].a, ms[j].tip, 'memo-' + j);
    }
    return out;
  }

  function balloon(unit, opts) {
    var base = balloonQuestions(unit, opts);
    var deck = makeDeck(base, function (it) { return U.norm(it.a); });   /* 덱 소진 방식 */
    var items = deck.take(Math.min(BALLOON_FILL_TO, base.length));
    if (items.length < 4) return null;                 /* 풍선 4개보다 적으면 게임이 안 된다 */
    var stage = Math.min(BALLOON_STAGE, items.length);
    var laneOrder = [];
    for (var l = 0; l < stage; l++) laneOrder.push(l);
    laneOrder = U.shuffle(laneOrder);                   /* 레인 순서도 섞어 매번 다른 그림 */
    var state = {
      items: items, n: items.length, idx: 0,
      set: [], nextId: 1, launched: 0,
      score: 0, hits: 0, wrongs: 0, lost: 0, recycled: 0, hitStreak: 0, bestStreak: 0,
      stage: stage, width: BALLOON_WIDTH, laneOrder: laneOrder,
      t: 0, introT: 0, phase: 'intro', limit: limitOf(opts, BALLOON_LIMIT),
      startedAt: Date.now(), releasedAt: 0, finishedAt: 0,
      done: false, finishReason: '', pendingAdvance: false, rounds: 1
    };
    function elapsed() { return state.releasedAt ? Math.max(0, ((state.finishedAt || Date.now()) - state.releasedAt) / 1000) : 0; }
    function current() { return state.items[state.idx] || null; }
    /* 2026-12-04 — 2분 동안 문제가 계속 이어진다: 문항을 다 쓰면 같은 단원 문제를 다시 섞어
       이어 붙인다. 지금 하늘에 떠 있는 풍선과 같은 답은 넣지 않는다(같은 글자 두 개가 뜨면 헷갈린다). */
    function extendItems() {
      /* 덱에서 이어서 꺼내되, 지금 하늘에 떠 있는 풍선과 같은 답은 넣지 않는다
         (같은 글자 두 개가 동시에 뜨면 어느 쪽이 정답인지 헷갈린다) */
      var aliveAns = {}, i;
      for (i = 0; i < state.set.length; i++) if (state.set[i].alive) aliveAns[U.norm(state.set[i].text)] = 1;
      var added = 0, guard = 0;
      while (added < BALLOON_FILL_TO && guard++ < BALLOON_FILL_TO * 3) {
        var it = deck.next();
        if (!it) break;
        var k = U.norm(it.a);
        if (!k || aliveAns[k]) continue;
        aliveAns[k] = 1;
        state.items.push({ i: state.items.length, id: 'r' + state.rounds + '-' + added,
                           q: it.q, a: it.a, tip: it.tip });
        added += 1;
      }
      state.n = state.items.length;
      state.rounds += 1;
      return state.n;
    }
    function find(id) {
      var k = Number(id);
      for (var i = 0; i < state.set.length; i++) if (state.set[i].id === k) return state.set[i];
      return null;
    }
    function balloonOf(qi) {
      for (var i = 0; i < state.set.length; i++) if (state.set[i].q === qi) return state.set[i];
      return null;
    }
    /* 지금 문제의 정답 풍선 — 문제가 바뀌면 이 풍선이 바뀐다(위치는 그대로) */
    function currentBalloon() {
      var b = balloonOf(state.idx);
      return (b && b.alive) ? b : null;
    }
    function alive() {
      var out = [];
      for (var i = 0; i < state.set.length; i++) if (state.set[i].alive) out.push(state.set[i]);
      return out;
    }
    function aliveCount() { return alive().length; }

    /* 풍선 하나 만들기 — 레인·흔들림·기울기·속도·끈 길이를 모두 다르게 */
    function makeBalloon(qi) {
      var lane = state.laneOrder[qi % state.stage];
      var laneW = 100 / state.stage;
      var base = laneW * (lane + 0.5) + (Math.random() - 0.5) * laneW * 0.16;
      var b = {
        id: state.nextId++, q: qi, order: qi, text: state.items[qi].a, correct: false,
        lane: lane, base: base, x: base, y: BALLOON_BOTTOM, rot: 0,
        sway: 5.5 + Math.random() * 3.5,             /* 좌우 흔들림 폭(%p) — 2.4~5.0에서 키워 눈에 띄게 */
        swayDur: 2.8 + Math.random() * 2.0,          /* 흔들림 한 주기(초) */
        phase: Math.random() * Math.PI * 2,
        tilt: 5 + Math.random() * 6,                /* 기울기 폭(도) — 흔들림에 맞춰 조금 더 크게 */
        tiltDur: 2.6 + Math.random() * 2,           /* 기울기 한 주기(초) */
        speed: 0.92 + Math.random() * 0.16,         /* 오르는 속도 편차 */
        vy: (BALLOON_BOTTOM - BALLOON_TOP) / BALLOON_CROSS,
        str: 28 + Math.round(Math.random() * 34),   /* 끈 길이(px) */
        alive: true, popped: false
      };
      b.x = swayX(b, b.phase);
      b.rot = Math.sin(b.phase * 1.3) * b.tilt;
      state.set.push(b);
      state.launched += 1;
      return b;
    }
    /* 좌우 흔들림 — 큰 사인파에 작은 두 번째 물결을 겹쳐 '살랑살랑' 올라가게 한다.
       두 계수의 합이 1이라 |x − base| ≤ sway(테스트·레이 계산이 이 값을 그대로 믿는다).
       하늘 밖으로 나가지 않게 폭의 절반만큼 안쪽으로 자른다. */
    function swayX(b, ph) {
      var half = state.width / 2 + 0.5;
      var x = b.base + (Math.sin(ph) * 0.72 + Math.sin(ph * 1.7 + b.phase * 0.6) * 0.28) * b.sway;
      return Math.max(half, Math.min(100 - half, x));
    }
    /* 하늘에 다음 풍선을 올린다 — startY를 주면 그 높이에서(오프닝의 첫 무리) */
    function launchNext(startY) {
      if (state.launched >= state.n) return null;
      var b = makeBalloon(state.launched);
      if (typeof startY === 'number') b.y = startY;
      return b;
    }
    function refill() {
      var guard = 0;
      while (guard++ < 40) {
        var needNext = state.idx < state.n && !balloonOf(state.idx);   /* 지금 문제의 풍선은 반드시 있어야 한다 */
        if (!(aliveCount() < state.stage || needNext)) break;
        if (state.launched >= state.n) break;
        launchNext(BALLOON_BOTTOM + (Math.random() - 0.5) * 5);
      }
    }
    /* 문제의 풍선이 이미 날아갔으면 다음 문제로 — 놓친 문제는 다시 나오지 않는다 */
    function normalizeIdx() {
      while (state.idx < state.n) {
        var b = balloonOf(state.idx);
        if (b && !b.alive) { state.idx += 1; continue; }
        break;
      }
    }
    function syncCorrect() {
      for (var i = 0; i < state.set.length; i++) {
        state.set[i].correct = state.set[i].alive && state.set[i].q === state.idx;
      }
    }
    /* 코카가 손을 놓는 순간 — 첫 무리가 계단처럼 흩어져 올라간다 */
    function release() {
      if (state.phase === 'play') return false;
      state.phase = 'play';
      state.releasedAt = Date.now();
      state.t = 0;
      /* 1번 문제의 풍선을 가장 위에 — 가장 먼저 떠날 풍선이 지금 문제가 되게(놓치면 바로 다음 문제) */
      for (var k = 0; k < state.stage && state.launched < state.n; k++) {
        launchNext(BALLOON_BOTTOM - (state.stage - 1 - k) * BALLOON_FAN);
      }
      syncCorrect();
      return true;
    }
    function finish(reason) {
      if (state.done) return { state: 'done', score: state.score };
      state.done = true; state.finishedAt = Date.now();
      state.finishReason = reason || 'clear';
      saveBest((unit.id || 'unit') + ':balloon', state.score);
      return { state: 'done', score: state.score, reason: state.finishReason };
    }
    /* 화면 애니메이션(rAF)이 부르는 계산 — dt초만큼 풍선이 위로 올라간다 */
    function tick(dt) {
      if (state.done) return { state: 'done' };
      var sec = Math.max(0, Math.min(2, Number(dt) || 0));      /* 탭 전환으로 크게 건너뛰지 않게 */
      if (state.phase === 'intro') {
        state.introT += sec;
        if (state.introT + 1e-6 < BALLOON_INTRO) return { state: 'intro', left: BALLOON_INTRO - state.introT };
        release();
        return { state: 'start', balloons: aliveCount() };
      }
      state.t += sec;
      var escaped = [], i, b, ph;
      for (i = 0; i < state.set.length; i++) {
        b = state.set[i];
        if (!b.alive) continue;
        b.y -= b.vy * b.speed * sec;
        ph = (state.t / b.swayDur) * Math.PI * 2 + b.phase;
        b.x = swayX(b, ph);
        b.rot = Math.sin((state.t / b.tiltDur) * Math.PI * 2 + b.phase * 1.3) * b.tilt;
        if (b.y <= BALLOON_TOP) {                     /* 하늘 끝 */
          if (b.q === state.idx) {                    /* 지금 문제의 풍선을 놓쳤다 — 그 문제는 못 푼다 */
            b.alive = false; b.escaped = true;
            escaped.push(b.id);
            state.lost += 1;
          } else {
            /* 아직 묻지도 않은 문제의 풍선 — 놓친 것으로 치지 않고 하늘 아래에서 다시 올라오게 한다.
               (속도 편차로 뒤 풍선이 앞서 끝까지 올라가도 그 문제를 잃지 않는다) */
            b.y = BALLOON_BOTTOM + (Math.random() - 0.5) * 5;
            b.x = b.base;
            state.recycled = (state.recycled || 0) + 1;
          }
        }
      }
      if (escaped.length && !state.pendingAdvance) normalizeIdx();
      if (state.idx >= state.n) extendItems();          /* 문항을 다 썼으면 이어 붙인다(2분 계속) */
      refill();
      syncCorrect();
      return { state: escaped.length ? 'escaped' : 'move', escaped: escaped, score: state.score };
    }
    /* 풍선 터트리기 — 지금 문제의 정답 풍선만 +100(펑). 다른 풍선은 −100(빨간 흔들림, 그대로 남는다) */
    function pop(id) {
      if (state.done) return { state: 'done' };
      if (state.phase !== 'play') return { state: 'intro' };
      var b = find(id), cb = currentBalloon();
      if (!b || !b.alive) return { state: 'none' };
      if (state.pendingAdvance || !cb) return { state: 'wait' };
      if (b.id === cb.id) {
        b.alive = false; b.popped = true;
        state.hits += 1; addScore(state, BALLOON_HIT); state.pendingAdvance = true;
        state.hitStreak += 1;
        if (state.hitStreak > state.bestStreak) state.bestStreak = state.hitStreak;
        return { state: 'hit', id: b.id, gain: BALLOON_HIT, score: state.score, answer: current().a };
      }
      state.wrongs += 1; state.hitStreak = 0; addScore(state, BALLOON_WRONG);
      return { state: 'wrong', id: b.id, gain: BALLOON_WRONG, score: state.score, answer: current().a };
    }
    /* 정답을 터트린 뒤(펑 애니메이션) — 풍선은 그 자리에 두고 문제만 다음 것으로 */
    function advance() {      if (state.done) return { state: 'done', score: state.score };
      if (!state.pendingAdvance) return { state: 'none', score: state.score };
      state.pendingAdvance = false;
      state.idx += 1;
      normalizeIdx();
      if (state.idx >= state.n) extendItems();          /* 2분이 끝날 때까지 계속 — 문제를 먼저 늘리고 */
      refill();                                          /* 그 다음 새 문제의 풍선을 올린다 */
      syncCorrect();
      return { state: 'next', idx: state.idx, score: state.score, balloons: aliveCount() };
    }
    /* 지금 문제의 풍선이 하늘 끝까지 올라가기까지 남은 시간(초) — 2026-12-03 사용자 지정
       "모든 게임에 제한시간"에 따른 풍선 게임의 남은 시간. 화면의 0.01초 타이머가 이 값을 읽고,
       0이 되면 그 문제는 놓친 것(오답)으로 처리된다(이미 떠난 풍선은 다시 묻지 않는다). */
    function currentTimeLeft() {
      var b = currentBalloon();
      if (!b || state.phase !== 'play') return 0;
      var vy = b.vy * (b.speed || 1);
      if (!(vy > 0)) return 0;
      return Math.max(0, (b.y - BALLOON_TOP) / vy);
    }
    /* 시간 초과 — 지금 문제의 풍선을 놓친 것으로 치고 다음 문제로 */
    function loseCurrent() {
      if (state.done) return { state: 'done', score: state.score };
      if (state.phase !== 'play' || state.pendingAdvance) return { state: 'none' };
      var b = currentBalloon();
      if (!b) return { state: 'none' };
      b.alive = false; b.escaped = true;
      state.lost += 1; state.timeouts = (state.timeouts || 0) + 1;
      state.idx += 1;
      normalizeIdx();
      refill();
      if (state.idx >= state.n) extendItems();
      syncCorrect();
      return { state: 'lost', idx: state.idx, score: state.score, escaped: [b.id] };
    }
    return { type: 'balloon', state: state, items: state.items, current: current, currentBalloon: currentBalloon,
             timeLeft: currentTimeLeft, loseCurrent: loseCurrent,
             balloons: alive, tick: tick, release: release, pop: pop, advance: advance, finish: finish,
             score: function () { return state.score; }, elapsed: elapsed, isDone: function () { return state.done; },
             best: bestOf((unit.id || 'unit') + ':balloon'),
             hit: BALLOON_HIT, penalty: BALLOON_WRONG, top: BALLOON_TOP, bottom: BALLOON_BOTTOM,
             width: function () { return state.width; }, stage: function () { return state.stage; },
             cross: function () { return BALLOON_CROSS; }, intro: function () { return BALLOON_INTRO; },
             remaining: function () { return Math.max(0, state.n - state.idx); } };
  }

  /* =====================================================================
     5. 🃏 카드 뒤집기 (Memory) — 2026-12-03 추가
     사용자 지정: "개념어 카드와 뜻/설명 카드를 뒤집어 짝을 기억해 맞추는 게임.
     짝이 맞으면 파스텔 하이라이트로 유지, 틀리면 잠깜 보여 준 뒤 다시 뒤집힘.
     시도 횟수·시간·점수 기록." → 단원 pairs(개념어 ↔ 뜻)를 그대로 쓴다.
     점수 = 맞힌 짝 × 100 − 헛질은 횟수 × 10 (최소 0). 시도·시간은 결과 화면에 기록.
     ===================================================================== */
  var MEMORY_PAIRS = GAME_DEFAULTS.memoryPairs;                 /* 한 세트 6쌍(12장) */
  var MEMORY_SETS = GAME_DEFAULTS.memorySets;                  /* 2026-12-03 z7 사용자 지정 — 한 판에 2세트 = 12문제 */
  var MEMORY_PREVIEW = GAME_DEFAULTS.memoryPreview;              /* 2026-12-03 사용자 지정 — 1세트 시작 전 20초 외우기 */
  var MEMORY_PREVIEW2 = GAME_DEFAULTS.memoryPreview2;              /* 2세트 시작 전 8초 외우기 — 짧게 보고 바로 시작 */
  var MEMORY_LIMIT = GAME_DEFAULTS.memoryLimit;        /* 2026-12-04 — 본 게임 전체 2분(외우기 시간은 빼고) 동안 세트가 계속 */
  var MEMORY_MIN_PAIRS = 4;             /* 4쌍(8장)보다 적으면 게임이 안 된다 */
  /* 2026-12-04 사용자 지정 — "뒤집기는 오답이 많을수밖에 없어서 오답시에 감점은 최소화해야되겠어"
     → 카드 뒤집기는 짝을 외워야 해서 헛짚음이 구조적으로 나온다. 그래서 오답 감점만
       정답(+100)의 1/10인 −10으로 낮춘다(다른 게임의 −100은 그대로 — SCORE_MISS). */
  var MEMORY_MISS_PENALTY = GAME_DEFAULTS.memoryMiss;
  /* 2026-12-03 z7 사용자 지정 — "한 판에 1세트(6쌍) + 2세트(6쌍) = 총 2회(12문제)".
     1세트는 단원 쌍에서 6쌍, 2세트는 **아직 안 나온 쌍을 먼저** 넣고 부족분은 기존 쌍에서 중복 허용해 채운다.
     (한 세트 안에서 같은 쌍이 두 번 나오면 어느 카드가 짝인지 모호해지므로 세트 안 중복은 두지 않는다.)
     타이머·1,000점 정규화도 12문제 기준(limit 180초·pairsTotal 12)으로 맞췄다. */
  function memory(unit, opts) {
    var prev = prevKeys(opts);
    var all = (unit.pairs || []).filter(function (p) { return p && p.a !== undefined && p.b !== undefined; });
    if (all.length < MEMORY_MIN_PAIRS) return null;
    var keyOf = function (p) { return U.norm(p.a); };
    var pool = roundPick(all, 0, keyOf, prev);          /* 2판째는 1판에 안 쓴 쌍을 먼저 */
    var pairDeck = makeDeck(pool, keyOf);                /* 덱 소진 — 한 바퀴 다 쓴 뒤 다시 섞인다 */
    var perSet = Math.min(MEMORY_PAIRS, pool.length);
    function makeCards(list) {
      var cs = [];
      list.forEach(function (p, i) {
        cs.push({ pid: i, side: 'a', text: p.a, matched: false });
        cs.push({ pid: i, side: 'b', text: p.b, matched: false });
      });
      return U.shuffle(cs).map(function (c, i) { c.id = i; return c; });
    }
    var sets = [], cursor = 0, si, k, j;
    /* 2026-12-04 — 2분 동안 세트가 계속 이어진다. 다음 세트는 그때그때 새로 만든다 */
    function makeSet(no) {
      /* 덱에서 6쌍 — 한 세트 안에서 같은 쌍이 두 번 나오면 안 되므로 중복은 건너뛰고 다시 뽑는다 */
      var out = [], seen = {}, guard = 0;
      while (out.length < perSet && guard++ < perSet * 6) {
        var p = pairDeck.next();
        if (!p) break;
        if (seen[keyOf(p)]) continue;
        seen[keyOf(p)] = 1; out.push(p);
      }
      return { no: no, list: out, cards: makeCards(out) };
    }
    for (si = 0; si < MEMORY_SETS; si++) {
      var list = [], seen = {};
      k = cursor;
      while (list.length < perSet && k < pool.length) { list.push(pool[k]); seen[keyOf(pool[k])] = 1; k += 1; }
      cursor = k;
      j = 0;
      while (list.length < perSet && j < pool.length) {   /* 부족분 — 기존 쌍에서 중복 허용 */
        var cand = pool[j]; j += 1;
        if (!seen[keyOf(cand)]) { list.push(cand); seen[keyOf(cand)] = 1; }
      }
      sets.push({ no: si + 1, list: list, cards: makeCards(list) });
    }
    var state = {
      sets: sets, setIdx: 0,
      cards: [],                                          /* 지금 세트의 카드 — 세트가 바뀌면 같은 배열을 갈아 끼운다 */
      n: sets[0].list.length, total: sets[0].cards.length,
      pairsTotal: sets.reduce(function (a, s) { return a + s.list.length; }, 0),
      open: [], matched: 0, solved: 0, tries: 0, misses: 0, pending: null, score: 0,
      /* 2026-12-03 사용자 지정 — "게임 시작 시 처음 20초 동안 모든 카드의 앞면을 먼저 보여 주어
         위치를 외울 수 있게" → phase 'preview'(세트마다) → 'play' 본 게임.
         점수·시간 기록은 미리보기가 끝난 뒤부터 잰다(외우는 시간은 기록에 넣지 않는다).
         본 게임 시간은 두 세트를 합쳐 180초 — 세트 사이 외우기 시간은 빼고 센다. */
      phase: 'preview', previewLimit: MEMORY_PREVIEW, previewLeft: MEMORY_PREVIEW,
      previewAt: Date.now(), preview2Limit: MEMORY_PREVIEW2,
      limit: limitOf(opts, MEMORY_LIMIT), limitTotal: limitOf(opts, MEMORY_LIMIT), playMs: 0, playAt: 0,
      done: false, startedAt: 0, finishedAt: 0, finishReason: ''
    };
    function loadSet(idx) {
      var s = sets[idx];
      state.pairsTotal = sets.reduce(function (a, x) { return a + x.list.length; }, 0);
      state.cards.length = 0;
      for (var i = 0; i < s.cards.length; i++) state.cards.push(s.cards[i]);
      state.n = s.list.length;
      state.total = state.cards.length;
    }
    loadSet(0);
    /* 실제로 플레이한 시간만 — 외우기(미리보기)는 빼고 두 세트 본 게임 시간을 더한다 */
    function elapsed() {
      var ms = state.playMs || 0;
      if (state.playAt) ms += Math.max(0, ((state.finishedAt || Date.now()) - state.playAt));
      return ms / 1000;
    }
    /* 남은 외우기 시간 — 1초 칸에서 지난 시간을 빼서 0.01초까지 부드럽게 줄어든다 */
    function previewLeft() {
      if (state.phase !== 'preview') return 0;
      var passed = Math.max(0, Math.min(0.999, (Date.now() - state.previewAt) / 1000));
      return Math.max(0, state.previewLeft - passed);
    }
    /* 외우기 카운트다운 — 테스트·화면 타이머가 1초씩(또는 임의 초) 부른다. 0이 되면 자동으로 본 게임 시작 */
    function previewTick(by) {
      if (state.phase !== 'preview') return 0;
      state.previewLeft = Math.max(0, state.previewLeft - (Number(by) || 0));
      state.previewAt = Date.now();
      if (state.previewLeft <= 0) beginPlay();
      return state.previewLeft;
    }
    /* 본 게임 시작 — "바로 시작 ▶" 버튼이나 외우기 시간이 다 되었을 때 */
    function beginPlay() {
      if (state.phase === 'play' || state.done) return false;
      state.phase = 'play';
      state.previewLeft = 0;
      state.playAt = Date.now();
      if (!state.startedAt) state.startedAt = state.playAt;
      return true;
    }
    function scoreNow() { return Math.max(0, state.score || 0); }
    function stopPlayClock() {
      if (state.playAt) { state.playMs = (state.playMs || 0) + Math.max(0, Date.now() - state.playAt); state.playAt = 0; }
    }
    function finish(reason) {
      if (state.done) return { state: 'done', score: scoreNow() };
      stopPlayClock();
      state.done = true; state.finishedAt = Date.now(); state.finishReason = reason || 'clear';
      if (!state.startedAt) state.startedAt = state.finishedAt;
      saveBest((unit.id || 'unit') + ':memory', scoreNow());
      return { state: 'done', score: scoreNow() };
    }
    /* 제한시간 초과 — 그 판은 실패(오답). 더 이상 뒤집지 못한다 */
    function timeout() {
      if (state.done) return { state: 'done', score: scoreNow() };
      return finish('time');
    }
    /* 다음 세트로 — 본 게임 시간을 멈추고, 짧은 외우기(8초) 화면부터 */
    function nextSet() {
      stopPlayClock();
      state.setIdx += 1;
      if (state.setIdx >= sets.length) sets.push(makeSet(state.setIdx + 1));   /* 2분 계속 — 새 세트 */
      loadSet(state.setIdx);
      state.open = []; state.matched = 0; state.pending = null;
      state.phase = 'preview';
      state.previewLimit = MEMORY_PREVIEW2;
      state.previewLeft = MEMORY_PREVIEW2;
      state.previewAt = Date.now();
      return state.setIdx;
    }
    /* 카드 한 장 뒤집기 — 두 번째 카드가 짝이면 matched, 아니면 pending(잠시 보여 준 뒤 settle) */
    function flip(idx) {
      if (state.done) return { state: 'done', score: scoreNow() };
      if (state.phase === 'preview') return { state: 'preview' };   /* 외우는 동안에는 뒤집기 없음 — 이미 다 보인다 */
      if (state.pending) return { state: 'wait' };
      var c = state.cards[idx];
      if (!c || c.matched) return { state: 'none' };
      var at = state.open.indexOf(idx);
      if (at >= 0) { state.open.splice(at, 1); return { state: 'unflip', idx: idx }; }
      state.open.push(idx);
      if (state.open.length === 1) return { state: 'flip', idx: idx, open: state.open.slice() };
      state.tries += 1;
      var a = state.cards[state.open[0]], b = state.cards[state.open[1]];
      if (a.pid === b.pid && a.side !== b.side) {
        a.matched = true; b.matched = true;
        state.matched += 1;
        state.solved += 1;
        addScore(state, SCORE_HIT);
        state.open = [];
        if (state.matched >= state.n) {
          var pair = [a.id, b.id];
          var next = nextSet();                    /* 세트를 깼으면 곧바로 다음 세트(2분 계속) */
          return { state: 'set', pair: pair, matched: state.n, n: state.n, set: next, sets: sets.length,
                   solved: state.solved, score: scoreNow(), done: false };
        }
        return { state: 'match', pair: [a.id, b.id], matched: state.matched, n: state.n, score: scoreNow(), done: false };
      }
      state.misses += 1;
      addScore(state, -MEMORY_MISS_PENALTY);        /* 헛짚음 −10 — 최소 감점(정답 +100의 1/10) */
      state.pending = [state.open[0], state.open[1]];
      return { state: 'wrong', pair: state.pending.slice(), misses: state.misses, score: scoreNow() };
    }
    /* 틀린 두 장을 잠깜 보여 준 뒤(UI 타이밍) 다시 뒤집도록 상태를 비운다 */
    function settle() {
      if (!state.pending) return { state: 'none' };
      var p = state.pending;
      state.pending = null;
      state.open = [];
      return { state: 'settle', pair: p };
    }
    return { type: 'memory', state: state, cards: state.cards,
             flip: flip, settle: settle, finish: finish, elapsed: elapsed, timeout: timeout,
             beginPlay: beginPlay, previewLeft: previewLeft, previewTick: previewTick,
             limit: state.limit, limitTotal: state.limit,
             previewLimit: MEMORY_PREVIEW, preview2Limit: MEMORY_PREVIEW2,
             score: function () { return scoreNow(); }, isDone: function () { return state.done; },
             best: bestOf((unit.id || 'unit') + ':memory'),
             missPenalty: MEMORY_MISS_PENALTY,
             pairs: state.pairsTotal, setPairs: MEMORY_PAIRS, sets: MEMORY_SETS };
  }

  /* =====================================================================
     6. 🍫 코카 간식 행맨 — 2026-12-03 추가
     사용자 지정: "단원 핵심 개념어의 초성 + 글자 수 힘트와 설명을 보고, 아래 섞어 나온
     한글 음절 칩(8~10개)을 눌러 단어를 완성. 틀릴 때마다 코카 간식 6조각이 한 입씩 줄어들고
     다 먹기 전에 맞히면 클리어! (가상 키보드 타이핑 없이 탭만으로)"
     → 키보드 입력 없이 음절 칩만 누른다. 한 단어당 간식 6개, 한 판 5단어.
     점수 = (100 + 남은 간식 × 20) 합계. 틀린 글자는 칩이 남아 있으므로 다시 고를 수 있다.
     ===================================================================== */
  /* 2026-12-03 z7 사용자 지정 — "문항당 시간 단축 + 문제 수 확대".
     · 단어 하나 25초 → **10초**(스피드 게임처럼 짧게, 긴장감)
     · 한 판 5단어 → **최대 10단어**(단원에서 쓸 수 있는 단어가 그보다 적으면 풀 전체)
     · 간식은 6 → **5조각**: 문항이 두 배로 늘고 한 단어에 쓸 수 있는 시간이 절반이 된 만큼
       간식을 조금 줄여 판 전체 템포에 맞췄다(한 단어 최고 100 + 5×20 = 200점). */
  var HANGMAN_ROUND = GAME_DEFAULTS.hangmanRound;
  /* 2026-12-04 사용자 지정 — "간식은 문제마다 리셋하지 말고 한 회차 전체에서 함께 줄어들게,
     다 먹으면 2분이 남아도 즉시 종료". 한 단어마다 5개씩 리셋되던 것을 회차 전체 공유 10개로 바꿨다
     (2분 동안 단어가 계속 이어지므로 5개로는 너무 일찍 끝난다 — 판 전체 목숨 10개). */
  var HANGMAN_SNACKS = GAME_DEFAULTS.hangmanSnacks;
  /* 2026-12-03 z11 사용자 지정 — "코카 게임도 보기는 10글자로"
     단어 길이와 상관없이 보기 칩은 언제나 10개(5×2)로 고정한다. */
  var HANGMAN_CHIP_MIN = GAME_DEFAULTS.hangmanChips;
  var HANGMAN_CHIP_MAX = GAME_DEFAULTS.hangmanChips;
  var HANGMAN_LIMIT = GAME_DEFAULTS.hangmanLimit;       /* 2026-12-04 — 단어별 제한 대신 게임 전체 2분 */
  /* 2026-12-04 사용자 지시 — "코카 간식도 글자 1개 헛짚음은 감점 소지가 있으니 적정히"
     → 헛짚음은 이미 간식을 하나 잃고(10개를 다 먹으면 즉시 종료) 벌점까지 겹쳐 무거웠다.
       점수 감점만 −20으로 낮춰 '간식 하나'라는 벌점은 그대로 둔다. */
  var HANGMAN_MISS_PENALTY = GAME_DEFAULTS.hangmanMiss;
  var HANGUL_CHO = ['ㄱ', 'ㄲ', 'ㄴ', 'ㄷ', 'ㄸ', 'ㄹ', 'ㅁ', 'ㅂ', 'ㅃ', 'ㅅ', 'ㅆ', 'ㅇ', 'ㅈ', 'ㅉ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ'];
  /* 한글 음절 하나의 초성 — '움' → 'ㅇ'. 한글이 아니면 '' */
  function hangulCho(ch) {
    var code = String(ch || '').charCodeAt(0);
    if (!code || code < 0xAC00 || code > 0xD7A3) return '';
    return HANGUL_CHO[Math.floor((code - 0xAC00) / 588)] || '';
  }
  /* 행맨 단어 — 개념어 용어(뜻 설명 포함) → 짝맞추기 개념어 → 빈칸·암기 핵심어 순.
     두 글자 이상 다섯 글자 이하의 순한글만 쓴다(초성 힘트가 깔끔하게 보이게). */
  function hangmanItems(unit) {
    var out = [], seen = {};
    function push(word, mean, tip) {
      var w = String(word === null || word === undefined ? '' : word).trim();
      if (!/^[가-힣]{2,5}$/.test(w)) return false;
      var k = U.norm(w);
      if (!k || seen[k]) return false;
      var letters = w.split(''), cho = [];
      for (var i = 0; i < letters.length; i++) {
        var c = hangulCho(letters[i]);
        if (!c) return false;
        cho.push(c);
      }
      seen[k] = 1;
      out.push({ i: out.length, word: w, letters: letters, cho: cho,
                 mean: String(mean || '').trim(), tip: String(tip || '').trim() });
      return true;
    }
    (unit.concepts || []).forEach(function (c) {
      (c.terms || []).forEach(function (t) { push(t.t, t.mean || c.h, t.hanja ? ('한자 ' + t.hanja) : ''); });
    });
    (unit.pairs || []).forEach(function (p) { push(p.a, p.b, ''); });
    (unit.blanks || []).forEach(function (b) { push(sprintAnswer(b.answer), b.sol || b.tip, ''); });
    (unit.memorize || []).forEach(function (m) { push(sprintAnswer(m.a), m.tip, ''); });
    return out;
  }
  /* 음절 칩 — 정답 글자는 모두 포함하고, 단원의 다른 글자로 **언제나 10개**를 채운다.
     정답 글자는 중복해서 넣지 않아 '어느 칩이 맞는지'가 모호하지 않게 하고,
     2026-12-04 사용자 지정 — "보기 10글자는 무작위가 아니라 가나다순으로" → localeCompare('ko') 정렬. */
  function hangChips(item, pool) {
    var have = {}, out = [];
    function add(ch) {
      ch = String(ch || '');
      if (!ch || have[ch]) return;
      have[ch] = 1; out.push(ch);
    }
    item.letters.forEach(add);
    var want = Math.max(HANGMAN_CHIP_MAX, item.letters.length);   /* 2026-12-03 z11 — 보기 10글자 고정 */
    var cand = (pool || []).slice();
    for (var i = 0; i < cand.length && out.length < want; i++) add(cand[i]);
    out.sort(function (a, b) {
      try { return a.localeCompare(b, 'ko'); } catch (e) { return a < b ? -1 : (a > b ? 1 : 0); }
    });
    return out;
  }
  /* 단원 설명글에서 보기 칩을 채울 글자를 모은다(단어 글자만으로 10개가 안 될 때 보탠다) */
  function unitSyllables(unit) {
    var text = [], seen = {}, out = [];
    function addText(s) { if (s !== null && s !== undefined) text.push(String(s)); }
    (unit.concepts || []).forEach(function (c) {
      addText(c.h); addText(c.b); addText(c.tip);
      (c.terms || []).forEach(function (t) { addText(t.t); addText(t.mean); });
    });
    (unit.blanks || []).forEach(function (b) {
      addText(b.text); addText(b.answer); addText(b.sol);
      (b.choices || []).forEach(addText);
    });
    (unit.ox || []).forEach(function (o) {
      addText(o.text);
      if (o.fix) { addText(o.fix.text); addText(o.fix.answer); (o.fix.choices || []).forEach(addText); }
    });
    (unit.memorize || []).forEach(function (m) { addText(m.a); addText(m.tip); });
    (unit.pairs || []).forEach(function (p) { addText(p.a); addText(p.b); });
    var body = text.join(' ').replace(/<[^>]*>/g, ' ');
    for (var i = 0; i < body.length; i++) {
      var ch = body.charAt(i);
      if (!/[가-힣]/.test(ch) || seen[ch]) continue;
      seen[ch] = 1; out.push(ch);
    }
    return out;
  }
  function hangman(unit, opts) {
    var all = hangmanItems(unit);
    if (all.length < 4) return null;              /* 단어가 4개보다 적으면 게임이 안 된다 */
    var poolSet = {}, pool = [];
    all.forEach(function (it) { it.letters.forEach(function (l) { if (!poolSet[l]) { poolSet[l] = 1; pool.push(l); } }); });
    unitSyllables(unit).forEach(function (l) { if (!poolSet[l]) { poolSet[l] = 1; pool.push(l); } });   /* 2026-12-03 z11 — 10글자 채우기 */
    var wordOrder = roundPick(all, all.length, function (w) { return U.norm(w.word); }, prevKeys(opts));
    var wordDeck = makeDeck(wordOrder, function (w) { return U.norm(w.word); });
    var state = {
      /* 한 판 10단어부터 시작 — 덱을 다 쓰면 다시 섞여 이어진다(한 바퀴 다 돈 뒤 중복) */
      words: wordDeck.take(Math.min(HANGMAN_ROUND, all.length)),
      idx: 0, filled: [], snacks: HANGMAN_SNACKS, snacksTotal: HANGMAN_SNACKS, wrongs: 0, cleanWords: 0,
      limitUsed: limitOf(opts),
      solved: 0, failed: 0, score: 0, chips: [], pending: '',
      eaten: 0, timeouts: 0, limit: limitOf(opts, HANGMAN_LIMIT),
      done: false, startedAt: Date.now(), finishedAt: 0, finishReason: ''
    };
    function current() { return state.words[state.idx] || null; }
    function elapsed() { return Math.max(0, ((state.finishedAt || Date.now()) - state.startedAt) / 1000); }
    function startWord() {
      var it = current();
      if (!it) return null;
      state.filled = [];
      state.wrongs = 0;                     /* 간식은 회차 전체 공유 — 단어마다 채우지 않는다 */
      state.pending = '';
      state.chips = hangChips(it, pool).map(function (ch, i) { return { i: i, ch: ch, used: false }; });
      return it;
    }
    /* 제한시간(2분) 초과 — 그대로 종료 */
    function wordTimeout() {
      if (state.done) return { state: 'done', score: state.score };
      state.timeouts += 1;
      finish('time');
      var it = current();
      return { state: 'failed', word: it ? it.word : '', score: state.score, snacks: state.snacks, timeout: true, done: true };
    }
    function finish(reason) {
      if (state.done) return { state: 'done', score: state.score };
      state.done = true; state.finishedAt = Date.now(); state.finishReason = reason || 'clear';
      saveBest((unit.id || 'unit') + ':hangman', state.score);
      return { state: 'done', score: state.score };
    }
    /* 칩을 누를 때 — 지금 자리(pos)의 글자와 같으면 채우고, 다르면 간식 하나를 잃는다 */
    function tap(chipIdx) {
      if (state.done) return { state: 'done', score: state.score };
      if (state.pending) return { state: 'wait' };
      var it = current();
      if (!it) return { state: 'done', score: state.score };
      var c = state.chips[chipIdx];
      if (!c || c.used) return { state: 'none' };
      var pos = state.filled.length;
      if (pos >= it.letters.length) return { state: 'full' };
      if (c.ch === it.letters[pos]) {
        c.used = true;
        state.filled.push(c.ch);
        if (state.filled.length >= it.letters.length) {
          var gain = SCORE_HIT;                    /* 정답 1단어 +100 (모든 게임 공통) */
          addScore(state, gain); state.solved += 1; state.pending = 'solved';
          if (state.wrongs === 0) state.cleanWords += 1;      /* 한 번도 안 틀린 단어 — 연속 보너스 지표 */
          return { state: 'solved', gain: gain, score: state.score, word: it.word, snacks: state.snacks };
        }
        return { state: 'fill', pos: pos, ch: c.ch, filled: state.filled.slice() };
      }
      state.wrongs += 1;
      state.snacks = Math.max(0, state.snacks - 1);
      state.eaten += 1;                          /* 코카가 간식을 한 입 먹은 횟수 — 화면 연출용 */
      addScore(state, -HANGMAN_MISS_PENALTY);   /* 헛짚음 −20 — 간식 하나를 잃는 벌점은 그대로 */
      if (state.snacks <= 0) {
        /* 2026-12-04 — 간식을 다 먹으면 2분이 남아도 즉시 종료 */
        state.failed += 1; state.pending = 'failed';
        finish('eaten');
        return { state: 'failed', word: it.word, score: state.score, snacks: 0, done: true, reason: 'eaten' };
      }
      return { state: 'wrong', chip: chipIdx, snacks: state.snacks, score: state.score };
    }
    /* 단어가 떨어지면 같은 단원 단어를 다시 섞어 이어 붙인다(2분 계속) */
    function extendWords() {
      var batch = wordDeck.take(Math.max(HANGMAN_ROUND, wordDeck.size()));
      for (var i = 0; i < batch.length; i++) state.words.push(batch[i]);
    }
    function next() {
      if (state.done) return { state: 'done', score: state.score };
      if (!state.pending) return { state: 'none' };
      state.pending = '';
      state.idx += 1;
      if (state.idx >= state.words.length) extendWords();
      startWord();
      return { state: 'next', idx: state.idx, score: state.score };
    }
    startWord();
    return { type: 'hangman', state: state, items: state.words, current: current,
             tap: tap, next: next, finish: finish, elapsed: elapsed, wordTimeout: wordTimeout,
             limit: HANGMAN_LIMIT,
             missPenalty: HANGMAN_MISS_PENALTY,
             chips: function () { return state.chips; },
             cho: function () { return current() ? current().cho.join(' ') : ''; },
             score: function () { return state.score; }, isDone: function () { return state.done; },
             best: bestOf((unit.id || 'unit') + ':hangman'),
             snacks: HANGMAN_SNACKS, snacksLeft: function () { return state.snacks; },
             records: function () { return state.records || []; }, total: state.words.length };
  }

  /* =====================================================================
     7. ⭕❌ 3×3 코카와 틱타토 — 2026-12-03 추가
     사용자 지정: "3×3 빙고판의 번 칸을 누르면 해당 칸의 개념 퀴즈(4지선다)가 나오고,
     맞히면 내 말(⭕) 획득! 이어서 코카(❌)가 자동으로 한 칸을 두며 3줄을 먼저 완성하면 승리".
     → 칸마다 퀴즈가 하나(단원 빈칸·암기의 짧은 핵심어 + 검증된 보기 4개). 맞히면 ⭕,
       틀리면 그 칸은 비고 코카만 둔다. 코카는 번 칸에서 자동으로 한 수. 먼저 3줄 = 승리.
     점수 = 정답 100점 × 개수 + 승리 300 · 무승부 50.
     ===================================================================== */
  var TTT_LINES = [[0, 1, 2], [3, 4, 5], [6, 7, 8], [0, 3, 6], [1, 4, 7], [2, 5, 8], [0, 4, 8], [2, 4, 6]];
  var TTT_LIMIT = GAME_DEFAULTS.tttLimit;           /* 2026-12-04 — 칸별 제한 대신 게임 전체 2분(그 안에 회차가 계속) */
  var TTT_BOARD_BONUS = GAME_DEFAULTS.tttBoardBonus;            /* 판 승리 보너스 */
  var TTT_MATCH_BONUS = GAME_DEFAULTS.tttMatchBonus;            /* 3판 2선승 회차 승리 보너스 */
  var HANGUL_JAMO = ['ㄱ', 'ㄴ', 'ㄷ', 'ㄹ', 'ㅁ', 'ㅂ', 'ㅅ', 'ㅇ', 'ㅈ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ'];
  /* 틱택토 칸 퀴즈 — 빈칸 문장(문제) + 짧은 핵심어 정답 + 정답의 초성.
     2026-12-03 사용자 지정 — "긴 4지선다 보기 때문에 한 화면에 안 담기던 문제를 해결하기 위해,
     칸을 선택하면 개념 설명(문제)이 나오고 정답 개념어의 초성만 입력해도 정답 처리"
     → 보기 없이 **자음 14개 버튼으로 초성만** 친다(폰 시스템 키보드도 필요 없다).
     초성으로 칠 수 있도록 순한글 2~6자 정답만 쓴다.
     2026-12-24 사용자 지시 — "게임을 하면 배운(방금 학습한) 단원의 문제가 나와야 되는데 다른 단원의
     게임 문제가 나온다. 배운 단원의 문제들 안에서 게임 문제를 만들어야 된다."
     → 틱택토 문제는 **그 단원 자료 안에서만** 만든다. 다른 단원에서 가져오지 않는다.
       단원의 OX 고치기·암기·짝짓기·빈칸에 모자라면 그 단원의 실전 문제(mc)·힌트·개념어 뜻풀이에서
       초성으로 답할 수 있는 짧은 개념어를 더 모아(tttItems), 그래도 9칸(한 판)을 못 채우면
       게임을 열지 않고 메뉴에서 뺀다(tictactoe → null). */
  function tttItems(unit, seen, out, from) {
    seen = seen || {};
    out = out || [];
    function push(q, a) {
      var ans = sprintShort(a);
      if (!ans) return false;
      if (!/^[가-힣]{2,6}$/.test(ans)) return false;
      var k = U.norm(ans);
      if (!k || seen[k]) return false;
      var letters = ans.split(''), cho = [];
      for (var i = 0; i < letters.length; i++) {
        var c = hangulCho(letters[i]);
        if (!c) return false;
        /* 자음 14버튼(ㄱ ㄴ ㄷ ㄹ ㅁ ㅂ ㅅ ㅇ ㅈ ㅊ ㅋ ㅌ ㅍ ㅎ)에 없는 된소리는 칠 수 없다 */
        if ('ㄲㄸㅃㅆㅉ'.indexOf(c) >= 0) return false;
        cho.push(c);
      }
      /* 초성이 같은 답('있었다'·'없었다' = ㅇㅇㄷ)이 둘 다 들어오면 어느 쪽을 쳐도 하나는 오답이 된다 — 먼저 온 하나만 쓴다 */
      var ck = 'cho:' + cho.join('');
      if (seen[ck]) return false;
      seen[k] = 1; seen[ck] = 1;
      out.push({ i: out.length, q: String(q || '').replace(/\s+/g, ' ').trim(), a: ans, letters: letters, cho: cho, from: String(from || '') });
      return true;
    }
    unit = unit || {};
    (unit.ox || []).forEach(function (o) { if (o && o.fix) push(o.fix.text, o.fix.answer); });
    (unit.memorize || []).forEach(function (m) { push(m.q, m.a); });
    /* 짝짓기 데이터도 칸 문제로 — 뜻 설명을 문제로, 개념어를 정답으로 */
    (unit.pairs || []).forEach(function (p) { push(p.b, p.a); });
    /* 2026-12-04 사용자 지정 — "문제 지문은 최대한 간결하게".
       긴 「다음 설명에 해당하는 개념어는? …」 같은 뜻풀이 문제는 넣지 않는다.
       칸 문제는 단원의 빈칸 문장(가장 짧고 익숙한 문장)을 먼저 쓴다. */
    (unit.blanks || []).slice().sort(function (a, b) { return String(a.text || '').length - String(b.text || '').length; })
      .forEach(function (b) { push(b.text, b.answer); });
    /* 2026-12-24 — 위 자료만으로 9칸이 모자라면 **이 단원의** 실전 문제·힌트·개념어 뜻풀이에서
       초성으로 답할 수 있는 짧은 개념어를 더 모은다(다른 단원은 쓰지 않는다). */
    (unit.mc || []).forEach(function (m) {
      if (!m) return;
      if (m.choices && m.choices[m.answerIndex] !== undefined) push(m.stem, m.choices[m.answerIndex]);
      if (m.twin && m.twin.choices && m.twin.choices[m.twin.answerIndex] !== undefined) push(m.twin.stem, m.twin.choices[m.twin.answerIndex]);
      ['hint1', 'hint2', 'whatIf', 'recall'].forEach(function (hk) {
        var h = m[hk];
        if (h && h.options && h.options[h.answer] !== undefined) push(h.q, h.options[h.answer]);
      });
    });
    (unit.concepts || []).forEach(function (c) {
      (c.terms || []).forEach(function (t) { if (t && t.mean) push(t.mean, t.t); });
    });
    return out;
  }
  var TTT_BOARDS = GAME_DEFAULTS.tttBoards;                  /* 2026-12-04 사용자 지정 — 3판 2선승 */
  var TTT_WINS = GAME_DEFAULTS.tttWins;
  var TTT_CELLS = 9;
  var TTT_NEED = TTT_BOARDS * TTT_CELLS;
  /* 회차 문제 풀 — **그 단원 자료 안에서만** 만든다(다른 단원에서 끌어오지 않는다) */
  function tttPool(unit) {
    var out = [], seen = {};
    tttItems(unit, seen, out, '');
    return out;
  }
  function tictactoe(unit, opts) {
    var pool = tttPool(unit);
    /* 한 판 9칸을 이 단원 문제로만(같은 답 없이) 채울 수 없으면 게임을 열지 않는다 — 메뉴에서도 빠진다 */
    if (pool.length < TTT_CELLS) return null;
    /* 2026-12-03 z7 — 개별 2판째는 1판에 쓴 문제를 뒤로. 회차(3판) 안에서는 이 단원 문제를
       한 바퀴 다 쓸 때까지 같은 문제를 다시 내지 않는다. */
    var keyOf = function (q) { return U.norm(q.a); };
    var order = roundPick(pool, pool.length, keyOf, prevKeys(opts));
    var state = {
      board: ['', '', '', '', '', '', '', '', ''],
      quizzes: [], used: [], quizKeys: {},
      round: 1, series: 1, wins: { o: 0, x: 0 }, draws: 0, boardsDone: 0,
      boardWins: 0, boardLosses: 0, matchWins: 0, matchLosses: 0, matchDraws: 0, lastRound: null,
      cell: -1, phase: 'pick', result: '', boardResult: '', winLine: [], lastKoka: -1,
      typed: [], mood: '', moodMsg: '', limit: limitOf(opts, TTT_LIMIT), timeouts: 0,
      score: 0, correct: 0, wrong: 0, rounds: 0,
      done: false, startedAt: Date.now(), finishedAt: 0,
      /* 2026-12-04 — 판·칸마다 걸린 시간을 남긴다(나중에 제한시간 자동 조정의 근거 자료) */
      cellStartAt: 0, boardStartedAt: Date.now(), records: [], cellTimes: []
    };
    /* 한 바퀴(회차 안에서 이 단원 문제를 한 번씩) — 다 쓰면 이 단원 문제를 다시 섞어 새 바퀴.
       다른 단원 문제는 절대 넣지 않는다. */
    var cycle = order.slice(), cycleAt = 0;
    /* 다음 판 9문제 — 한 판(9칸) 안에는 같은 답을 두 번 넣지 않고, 같은 회차 안에서는
       이 단원 문제를 한 바퀴 다 쓸 때까지 같은 문제를 다시 내지 않는다. */
    function deal() {
      var picks = [], have = {}, i, k, guard = 0;
      while (picks.length < TTT_CELLS && guard++ < pool.length * 4 + TTT_CELLS * 2) {
        if (cycleAt >= cycle.length) {
          cycle = roundPick(pool, pool.length, keyOf, null);     /* 이 단원 문제로 새 바퀴 */
          cycleAt = 0;
          state.quizKeys = {};
        }
        var q = cycle[cycleAt++];
        k = U.norm(q.a);
        if (have[k] || state.quizKeys[k]) continue;
        have[k] = 1;
        picks.push(q);
      }
      state.quizzes.length = 0;
      for (i = 0; i < picks.length; i++) {
        var q = picks[i];
        state.quizzes.push({ i: q.i, q: q.q, a: q.a, letters: q.letters.slice(), cho: q.cho.slice(), from: q.from || '' });
        k = U.norm(q.a);
        if (!state.quizKeys[k]) { state.quizKeys[k] = 1; state.used.push(k); }
      }
      return state.quizzes.length;
    }
    deal();
    function elapsed() { return Math.max(0, ((state.finishedAt || Date.now()) - state.startedAt) / 1000); }
    function judge(board) {
      for (var i = 0; i < TTT_LINES.length; i++) {
        var l = TTT_LINES[i];
        if (board[l[0]] && board[l[0]] === board[l[1]] && board[l[1]] === board[l[2]]) return { mark: board[l[0]], line: l.slice() };
      }
      var full = true;
      for (var j = 0; j < 9; j++) if (!board[j]) { full = false; break; }
      return { mark: full ? 'draw' : '', line: [] };
    }
    function finish(reason) {
      if (state.done) return;
      state.done = true; state.finishedAt = Date.now();
      state.result = state.result || reason || '';
      saveBest((unit.id || 'unit') + ':tictactoe', state.score);
    }
    function decided() {
      return state.wins.o >= TTT_WINS || state.wins.x >= TTT_WINS || state.boardsDone >= TTT_BOARDS;
    }
    /* 판이 끝났을 때 — 2승이 먼저 나오면 회차 종료, 아니면 3판째까지 이어 간다 */
    function settleBoard(mark, line) {
      state.winLine = (line || []).slice();
      state.boardsDone += 1;
      state.records.push({ series: state.series, round: state.round, result: mark,
                           seconds: Math.max(0, Math.round((Date.now() - state.boardStartedAt) / 10) / 100),
                           correct: state.correct, wrong: state.wrong, score: state.score });
      if (mark === 'o') { state.boardResult = 'win'; state.wins.o += 1; state.boardWins += 1; addScore(state, TTT_BOARD_BONUS); }
      else if (mark === 'x') { state.boardResult = 'lose'; state.wins.x += 1; state.boardLosses += 1; }
      else { state.boardResult = 'draw'; state.draws += 1; }
      if (decided()) {
        /* 3판 2선승 회차 종료 — 승리 보너스를 주고, 2분이 남아 있으면 곧바로 다음 회차 */
        state.result = state.wins.o > state.wins.x ? 'win' : (state.wins.x > state.wins.o ? 'lose' : 'draw');
        if (state.result === 'win') { addScore(state, TTT_MATCH_BONUS); state.matchWins += 1; }
        else if (state.result === 'lose') state.matchLosses += 1;
        else state.matchDraws += 1;
        state.lastRound = { series: state.series, result: state.result, wins: { o: state.wins.o, x: state.wins.x },
                            boards: state.boardsDone, score: state.score };
        saveBest((unit.id || 'unit') + ':tictactoe', state.score);
        state.phase = 'roundEnd';      /* 화면이 회차 결과를 보여 준 뒤 nextBoard() */
      } else {
        state.phase = 'between';       /* 화면이 판 결과를 잠깐 보여 준 뒤 nextBoard() */
      }
    }
    function openCell(cell) {
      if (state.done) return { state: 'done', result: state.result };
      if (state.phase !== 'pick') return { state: 'busy' };
      var c = Number(cell);
      if (!(c >= 0 && c < 9)) return { state: 'none' };
      if (state.board[c]) return { state: 'taken', cell: c };
      state.phase = 'quiz'; state.cell = c; state.typed = [];
      state.cellStartAt = Date.now();
      return { state: 'quiz', cell: c, quiz: state.quizzes[c], round: state.round };
    }
    function emptyCells() {
      var out = [];
      for (var i = 0; i < 9; i++) if (!state.board[i]) out.push(i);
      return out;
    }
    /* 코카의 한 수 — 빈 칸 중 하나에 자동으로 ❌(내가 맞혔을 때).
       2026-12-04 사용자 지시 — "틀린 칸은 비워 두지 말고 학생이 틀린 그 칸에 바로 코카(❌)를 놓고,
       코카의 추가 턴 없이 다음 턴으로." → 틀린 칸은 turn()에서 바로 ❌가 되므로 여기서는
       맞혔을 때만 코카가 빈 칸 하나를 가져간다(avoid 인자는 예전 호환용). */
    function kokaMove(avoid) {
      var e = emptyCells();
      if (!e.length) return -1;
      var pick = e;
      if (e.length > 1 && typeof avoid === 'number' && avoid >= 0) {
        pick = e.filter(function (c) { return c !== avoid; });
        if (!pick.length) pick = e;
      }
      var at = pick[Math.floor(Math.random() * pick.length)];
      state.board[at] = 'x';
      state.lastKoka = at;
      return at;
    }
    /* 한 수 채점 — 맞으면 ⭕, 틀리거나 시간 초과면 **그 칸에 바로 ❌(코카)**가 놓인다.
       맞히면 코카가 좋아하며 만세, 틀리면(시간 초과 포함) 코카가 고개 숙이고 실망한다. */
    function turn(ok, isTimeout, typed) {
      var cell = state.cell;
      var q = state.quizzes[cell];
      state.cell = -1; state.phase = 'pick'; state.typed = [];
      state.rounds += 1;
      state.cellTimes.push({ cell: cell, seconds: Math.max(0, Math.round((Date.now() - state.cellStartAt) / 10) / 100),
                             ok: !!ok, timeout: !!isTimeout });
      if (isTimeout) state.timeouts += 1;
      if (ok) {
        state.board[cell] = 'o'; state.correct += 1; addScore(state, SCORE_HIT);
        state.mood = 'cheer'; state.moodMsg = ['만세! 최고다냥!', '딩동댕! 코카도 신난다냥!', '정답! 코카가 응원해요!'][state.correct % 3];
      } else {
        state.wrong += 1; addScore(state, -SCORE_MISS);      /* 오답도 정답과 같은 크기로 감점 */
        state.board[cell] = 'x'; state.lastKoka = cell;      /* 틀린 그 칸을 코카가 바로 가져간다 */
        state.mood = 'sad';
        state.moodMsg = isTimeout ? '시간이 다 됐다냥… 코카가 그 칸을 가져갈게' : '아쉽다냥… 코카가 그 칸을 가져갈게';
      }
      var v = judge(state.board);
      var koka = ok ? -1 : cell, boardDone = false;
      if (v.mark === 'o') { settleBoard('o', v.line); boardDone = true; }
      else if (v.mark === 'x') { settleBoard('x', v.line); boardDone = true; }
      else if (v.mark === 'draw') { settleBoard('draw', []); boardDone = true; }
      else if (ok) {
        koka = kokaMove(-1);                           /* 내가 맞힌 틀에만 코카가 한 수 */
        if (koka >= 0) {
          v = judge(state.board);
          if (v.mark === 'x') { settleBoard('x', v.line); boardDone = true; }
          else if (v.mark === 'draw') { settleBoard('draw', []); boardDone = true; }
        }
      }
      return { state: ok ? 'ok' : 'no', correct: ok, timeout: !!isTimeout, cell: cell, answer: q.a,
               typed: typed || '', cho: q.cho.join(' '), koka: koka, board: state.board.slice(), result: state.result,
               winLine: (state.winLine || []).slice(), score: state.score, done: state.done,
               boardDone: boardDone, boardResult: state.boardResult, round: state.round,
               series: state.series, phase: state.phase,
               wins: { o: state.wins.o, x: state.wins.x },
               mood: state.mood, moodMsg: state.moodMsg };
    }
    /* 판 결과를 본 뒤 다음 판 — 새 9문제로 판을 새로 깐다(이미 쓴 문제는 다시 나오지 않는다) */
    function nextBoard() {
      if (state.done) return { state: 'done', result: state.result };
      if (state.phase !== 'between' && state.phase !== 'roundEnd') return { state: 'none' };
      if (state.phase === 'roundEnd') {       /* 새 회차 — 1판부터 다시 */
        state.series += 1;
        state.round = 1;
        state.wins = { o: 0, x: 0 };
        state.boardsDone = 0;
        state.result = '';
        state.quizKeys = {};                  /* 회차가 바뀌면 문제를 다시 쓸 수 있다(회차 안에서만 중복 금지) */
        cycle = roundPick(pool, pool.length, keyOf, null);
        cycleAt = 0;
      } else {
        state.round += 1;
      }
      state.board = ['', '', '', '', '', '', '', '', ''];
      state.winLine = []; state.boardResult = ''; state.lastKoka = -1;
      state.cell = -1; state.typed = []; state.mood = ''; state.moodMsg = '';
      state.phase = 'pick';
      state.boardStartedAt = Date.now();
      deal();
      return { state: 'next', round: state.round, series: state.series,
               wins: { o: state.wins.o, x: state.wins.x }, quizzes: state.quizzes };
    }
    /* 초성 입력 — 자음 버튼(ㄱ~ㅎ) 한 글자. 정답 글자 수만큼만 받는다 */
    function typeJamo(j) {
      if (state.done) return { state: 'done' };
      if (state.phase !== 'quiz' || state.cell < 0) return { state: 'none' };
      var q = state.quizzes[state.cell];
      if (state.typed.length >= q.letters.length) return { state: 'full', typed: state.typed.slice() };
      state.typed.push(String(j || '').slice(0, 1));
      return { state: 'type', typed: state.typed.slice(), slots: q.letters.length };
    }
    function backJamo() {
      if (state.done) return { state: 'done' };
      if (state.phase !== 'quiz' || state.cell < 0) return { state: 'none' };
      state.typed.pop();
      return { state: 'back', typed: state.typed.slice() };
    }
    /* 확인 — 지금까지 친 초성을 정답 초성과 맞춘다. 다 안 쳤으면 'short' */
    function submitJamo() {
      if (state.done) return { state: 'done', result: state.result };
      if (state.phase !== 'quiz' || state.cell < 0) return { state: 'none' };
      var q = state.quizzes[state.cell];
      if (state.typed.length < q.letters.length) return { state: 'short', typed: state.typed.slice(), slots: q.letters.length };
      return turn(state.typed.join('') === q.cho.join(''), false, state.typed.join(''));
    }
    /* 초성 문자열을 바로 채점(테스트·디버그용) */
    function answer(input) {
      if (state.done) return { state: 'done', result: state.result };
      if (state.phase !== 'quiz' || state.cell < 0) return { state: 'none' };
      var typed = Array.isArray(input) ? input.join('') : String(input || '');
      typed = typed.replace(/\s+/g, '');
      var q = state.quizzes[state.cell];
      return turn(typed === q.cho.join(''), false, typed);
    }
    /* 제한시간 초과 — 틀린 것(❌, 코카 칸)으로 처리 */
    function timeout() {
      if (state.done) return { state: 'done', result: state.result };
      if (state.phase !== 'quiz' || state.cell < 0) return { state: 'none' };
      return turn(false, true, state.typed.join(''));
    }
    return { type: 'tictactoe', state: state, board: state.board, quizzes: state.quizzes,
             open: openCell, answer: answer, judge: judge, koka: kokaMove, nextBoard: nextBoard, finish: finish,
             typeJamo: typeJamo, backJamo: backJamo, submitJamo: submitJamo, timeout: timeout,
             jamo: HANGUL_JAMO, limit: TTT_LIMIT, boards: TTT_BOARDS, winsNeeded: TTT_WINS,
             records: function () { return state.records.slice(); },
             cellTimes: function () { return state.cellTimes.slice(); },
             score: function () { return state.score; }, elapsed: elapsed,
             isDone: function () { return state.done; }, best: bestOf((unit.id || 'unit') + ':tictactoe') };
  }

  /* =====================================================================
     ⚙️ 게임 설정 — 저장·적용 (2026-12-05)
     · 기본값 = GAME_DEFAULTS (지금까지 세팅 그대로)
     · 선생님이 저장한 값(raw)은 기본값 위에 덮어쓸 뿐이라, 빠진 항목은 늘 기본값이 된다.
     · 값은 범위(min~max)를 벗어나면 잘라서 받는다 — 0초·마이너스 같은 값이 들어오지 않게.
     ===================================================================== */
  var SETTINGS_KEY = 'kor.gameSettings.v1';
  var CURRENT_SETTINGS = null;
  var MATCH_META = { limit: MATCH_LIMIT, perBoard: MATCH_PER_BOARD, pair: MATCH_PAIR_SCORE,
                     clear: MATCH_CLEAR_BONUS, speed: MATCH_SPEED_BONUS, fast: MATCH_FAST_SEC,
                     penalty: MATCH_PENALTY, targetPairs: MATCH_TARGET_PAIRS, boardTargetSec: MATCH_BOARD_TARGET_SEC };
  var TIMING_META = { memorySets: MEMORY_SETS, memoryLimit: MEMORY_LIMIT, memoryLimitTotal: MEMORY_LIMIT * MEMORY_SETS,
                      memoryPreview: MEMORY_PREVIEW, memoryPreview2: MEMORY_PREVIEW2,
                      hangmanRound: HANGMAN_ROUND, hangmanLimit: HANGMAN_LIMIT, hangmanSnacks: HANGMAN_SNACKS,
                      gameLimit: GAME_LIMIT, hit: SCORE_HIT, miss: SCORE_MISS,
                      memoryMiss: MEMORY_MISS_PENALTY, timelineMiss: TIMELINE_MISS_PENALTY,
                      hangmanMiss: HANGMAN_MISS_PENALTY,
                      matchLimit: MATCH_LIMIT, matchPerBoard: MATCH_PER_BOARD, matchPenalty: MATCH_PENALTY,
                      matchRead: MATCH_READ,
                      timelineLimit: TIMELINE_LIMIT, sprintLimit: SPRINT_LIMIT, tttLimit: TTT_LIMIT,
                      tttBoards: TTT_BOARDS, tttWins: TTT_WINS, tttBoardBonus: TTT_BOARD_BONUS, tttMatchBonus: TTT_MATCH_BONUS,
                      balloonCross: BALLOON_CROSS, finaleLimit: FINALE_STAGE_LIMIT,
                      stageMax: STAGE_MAX, clearMin: CLEAR_MIN, progressTarget: PROGRESS_TARGET };
  /* 설정이 바뀌면 밖으로 내보내는 값 묶음도 같이 맞춘다(학생 화면·검사가 읽는 값) */
  function syncMeta() {
    MATCH_META.limit = MATCH_LIMIT; MATCH_META.perBoard = MATCH_PER_BOARD; MATCH_META.pair = MATCH_PAIR_SCORE;
    MATCH_META.clear = MATCH_CLEAR_BONUS; MATCH_META.speed = MATCH_SPEED_BONUS; MATCH_META.fast = MATCH_FAST_SEC;
    MATCH_META.penalty = MATCH_PENALTY; MATCH_META.read = MATCH_READ;
    TIMING_META.memorySets = MEMORY_SETS; TIMING_META.memoryLimit = MEMORY_LIMIT;
    TIMING_META.memoryLimitTotal = MEMORY_LIMIT * MEMORY_SETS;
    TIMING_META.memoryPreview = MEMORY_PREVIEW; TIMING_META.memoryPreview2 = MEMORY_PREVIEW2;
    TIMING_META.hangmanRound = HANGMAN_ROUND; TIMING_META.hangmanLimit = HANGMAN_LIMIT;
    TIMING_META.hangmanSnacks = HANGMAN_SNACKS;
    TIMING_META.hit = SCORE_HIT; TIMING_META.miss = SCORE_MISS;
    TIMING_META.memoryMiss = MEMORY_MISS_PENALTY; TIMING_META.timelineMiss = TIMELINE_MISS_PENALTY;
    TIMING_META.hangmanMiss = HANGMAN_MISS_PENALTY;
    TIMING_META.matchLimit = MATCH_LIMIT; TIMING_META.matchPerBoard = MATCH_PER_BOARD;
    TIMING_META.matchRead = MATCH_READ;
    TIMING_META.matchPenalty = MATCH_PENALTY;
    TIMING_META.timelineLimit = TIMELINE_LIMIT; TIMING_META.sprintLimit = SPRINT_LIMIT; TIMING_META.tttLimit = TTT_LIMIT;
    TIMING_META.tttBoards = TTT_BOARDS; TIMING_META.tttWins = TTT_WINS;
    TIMING_META.tttBoardBonus = TTT_BOARD_BONUS; TIMING_META.tttMatchBonus = TTT_MATCH_BONUS;
    TIMING_META.balloonCross = BALLOON_CROSS; TIMING_META.finaleLimit = FINALE_STAGE_LIMIT;
    TIMING_META.stageMax = STAGE_MAX; TIMING_META.clearMin = CLEAR_MIN;
  }
  function gameDefaults() {
    var o = {}, k;
    for (k in GAME_DEFAULTS) if (Object.prototype.hasOwnProperty.call(GAME_DEFAULTS, k)) o[k] = GAME_DEFAULTS[k];
    return o;
  }
  /* 저장된 값 → 항목별 범위 안으로 자른 실제 값(기본값 위에 덮어쓰기) */
  function normalizeGameSettings(raw) {
    var out = gameDefaults(), src = null, i, r, v;
    if (raw && typeof raw === 'object') src = (raw.values && typeof raw.values === 'object') ? raw.values : raw;
    for (i = 0; i < GAME_SETTING_ROWS.length; i++) {
      r = GAME_SETTING_ROWS[i];
      if (!src || src[r.k] === undefined || src[r.k] === null || src[r.k] === '') continue;
      v = Math.round(Number(src[r.k]));
      if (!isFinite(v)) continue;
      out[r.k] = Math.max(r.min, Math.min(r.max, v));
    }
    return out;
  }
  function applyGameSettings(raw) {
    var s = normalizeGameSettings(raw);
    SCORE_HIT = s.hit; SCORE_MISS = s.miss; COMBO_MULT_MAX = s.comboMax;
    SPRINT_LIMIT = s.sprintLimit; SPRINT_QUESTIONS = s.sprintQuestions; SPRINT_MAX = s.sprintChoices;
    HANGMAN_LIMIT = s.hangmanLimit; HANGMAN_ROUND = s.hangmanRound; HANGMAN_SNACKS = s.hangmanSnacks;
    HANGMAN_CHIP_MIN = s.hangmanChips; HANGMAN_CHIP_MAX = s.hangmanChips; HANGMAN_MISS_PENALTY = s.hangmanMiss;
    BALLOON_LIMIT = s.balloonLimit; BALLOON_STAGE = s.balloonStage; BALLOON_CROSS = s.balloonCross;
    BALLOON_INTRO = s.balloonIntro; BALLOON_MAX_Q = s.balloonMaxQ; BALLOON_FILL_TO = s.balloonFillTo;
    BALLOON_WIDTH = s.balloonWidth; BALLOON_HIT = s.balloonHit; BALLOON_WRONG = -s.balloonWrong;
    MATCH_LIMIT = s.matchLimit; MATCH_PER_BOARD = s.matchPairs; MATCH_PAIR_SCORE = s.matchPairScore;
    MATCH_CLEAR_BONUS = s.matchClear; MATCH_SPEED_BONUS = s.matchSpeed; MATCH_FAST_SEC = s.matchFast;
    MATCH_PENALTY = s.matchPenalty;
    MATCH_READ = s.matchRead;
    MEMORY_LIMIT = s.memoryLimit; MEMORY_PAIRS = s.memoryPairs; MEMORY_SETS = s.memorySets;
    MEMORY_PREVIEW = s.memoryPreview; MEMORY_PREVIEW2 = s.memoryPreview2; MEMORY_MISS_PENALTY = s.memoryMiss;
    TIMELINE_LIMIT = s.timelineLimit; TIMELINE_SOLVE_BONUS = s.timelineSolve; TIMELINE_PREVIEW = s.timelinePreview;
    TIMELINE_ITEMS = s.timelineItems; TIMELINE_MISS_PENALTY = s.timelineMiss;
    TTT_LIMIT = s.tttLimit; TTT_BOARDS = s.tttBoards; TTT_WINS = s.tttWins;
    TTT_BOARD_BONUS = s.tttBoardBonus; TTT_MATCH_BONUS = s.tttMatchBonus;
    FINALE_STAGE_LIMIT = s.finaleLimit; STAGE_MAX = s.stageMax; CLEAR_MIN = s.clearMin;
    CURRENT_SETTINGS = s;
    syncMeta();
    return normalizeGameSettings(s);
  }
  /* 지금 적용되고 있는 값(사본) */
  function gameSettings() { return normalizeGameSettings(CURRENT_SETTINGS || GAME_DEFAULTS); }
  function readStoredSettings() {
    try {
      var v = JSON.parse(window.localStorage.getItem(SETTINGS_KEY) || 'null');
      return (v && typeof v === 'object') ? v : null;
    } catch (e) { return null; }
  }
  /* 이 기기에 저장 + 바로 적용 (선생님 화면이 저장할 때) */
  function saveGameSettings(raw) {
    var s = applyGameSettings(raw);
    try { window.localStorage.setItem(SETTINGS_KEY, JSON.stringify({ values: s, updatedAt: new Date().toISOString() })); } catch (e) {}
    return s;
  }
  /* 앱을 열 때 이 기기에 저장해 둔 설정을 먼저 적용한다 */
  function loadGameSettings() { return applyGameSettings(readStoredSettings()); }

  /* =====================================================================
     8. 🗂 게임 레지스트리 — 게임 모음 메뉴와 👑 끝판왕이 **같은 목록**을 본다
     2026-12-03 사용자 지정: "끝판왕 스테이지 목록을 하드코딩하지 말고 단원에 등록된
     개별 게임 레지스트리에서 자동으로 순서대로 불러오고, 개별 게임을 추가할 때마다
     끝판왕에 자동 삽입되게".
     → 새 게임은 이 배열에 한 줄만 더하면 메뉴 카드 · 끝판왕 스테이지 · 점수 정규화가
       한꺼번에 따라온다(따로 목록을 고칠 곳이 없다).
     · need(u)  : 그 단원에서 이 게임을 보여 줄지(지금은 연표만 조건이 있다 — 나머지는
                  데이터가 모자라면 게임 안에서 안내하고 메뉴에는 그대로 둔다)
     · build(u) : 게임 엔진을 만든다(모자라면 null)
     · stats(st) / combo(st) : 끝판왕 1,000점 정규화에 쓰는 지표
     ===================================================================== */
  var REGISTRY = [
    /* 2026-12-04 사용자 확정 순서(최종) — 메뉴 카드와 👑 끝판왕 스테이지가 이 순서 그대로 */
    { type: 'sprint', ico: '⚡', tone: 'sky', name: '암기 스피드', desc: '2분 동안 빈칸을 골라요',
      need: function (u) { return true; }, build: function (u, o) { return sprint(u, o); } },
    { type: 'hangman', ico: '🍪', tone: 'mint', name: '코카 간식 게임', desc: '간식을 지키며 단어 완성',
      need: function (u) { return true; }, build: function (u, o) { return hangman(u, o); } },
    { type: 'balloon', ico: '🎈', tone: 'blush', name: '풍선 터뜨리기', desc: '떠오르는 풍선을 터트려요',
      need: function (u) { return true; }, build: function (u, o) { return balloon(u, o); } },
    { type: 'match', ico: '🔗', tone: 'butter', name: '짝짓기 게임', desc: '6쌍을 선으로 이어요',
      need: function (u) { return true; }, build: function (u, o) { return match(u, o); } },
    { type: 'memory', ico: '🃏', tone: 'lilac', name: '카드 뒤집기', desc: '외우고 짝 맞히기 · 2분',
      need: function (u) { return true; }, build: function (u, o) { return memory(u, o); } },
    { type: 'timeline', ico: '📜', tone: 'sand', name: '연표 순서', desc: '사건을 시간 순서로',
      need: function (u) { return (u.timeline || []).length >= 3; }, build: function (u, o) { return timeline(u, o); } },
    { type: 'tictactoe', ico: '⭕', tone: 'sage', name: '코카와 틱택토', desc: '3판 2선승 초성 대결',
      need: function (u) { return tttPool(u).length >= TTT_CELLS; }, build: function (u, o) { return tictactoe(u, o); } }
  ];


  function metaOf(type) {
    for (var i = 0; i < REGISTRY.length; i++) if (REGISTRY[i].type === type) return REGISTRY[i];
    return null;
  }
  /* 메뉴·끝판왕 공통 순서 — 데이터가 있는 게임만.
     2026-12-24 — 그 단원 자료만으로 실제로 만들 수 있는 게임만 싣는다(자료가 모자란 게임은 메뉴에서 뺀다). */
  function gamesFor(unit) {
    var out = [];
    unit = unit || {};
    for (var i = 0; i < REGISTRY.length; i++) {
      if (!REGISTRY[i].need(unit)) continue;
      var g = null;
      try { g = REGISTRY[i].build(unit); } catch (e) { g = null; }
      if (g) out.push(REGISTRY[i].type);
    }
    return out;
  }
  /* 끝판왕 스테이지 — 실제로 시작할 수 있는 게임만(엔진이 null 이면 뺀다) */
  function finaleStageList(unit) {
    var list = gamesFor(unit), out = [];
    for (var i = 0; i < list.length; i++) {
      var m = metaOf(list[i]), g = null;
      try { g = m ? m.build(unit) : null; } catch (e) { g = null; }
      if (g) out.push(list[i]);
    }
    return out;
  }
  /* Fisher-Yates 셔플 — 원본은 건드리지 않고 새 배열을 돌려준다 */
  function shuffleStages(list) {
    var a = (list || []).slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  /* 👑 끝판왕 스테이지 — 2026-12-04 사용자 확정: 메뉴 순서(⚡→🎈→🔗→🃏→📜→🍪→⭕) 그대로,
     게임(스테이지)마다 1분씩 진행한다. (예전의 매번 랜덤 순서는 없앴다.) */
  function finaleStages(unit, opts) {
    return finaleStageList(unit);
  }

  /* =====================================================================
     9. 👑 끝판왕 점수 밸런스 — 모든 게임을 1,000점 만점으로 정규화
     사용자 지정(2026-12-03):
       정확도 70%(최대 700점) · 속도 보너스 20%(최대 200점) · 연속 콤보/노미스 10%(최대 100점)
       · 속도 보너스는 정확도 60% 이상일 때만 온전히 반영 — 대충 빨리 틀리는 꼼수 차단
       · 총점 만점 = 스테이지 수 × 1,000점 (과학·사회 6,000 / 역사 7,000)
     게임마다 다른 점수판(짝 수·콤보·남은 간식…)을 그대로 쓰지 않고, 공통 지표로 바꿔 계산한다.
     ===================================================================== */
  var STAGE_MAX = GAME_DEFAULTS.stageMax;
  var CLEAR_MIN = GAME_DEFAULTS.clearMin;                  /* 스테이지 만점의 절반 이상이면 '클리어' */
  function clamp01(v) { v = Number(v) || 0; return v < 0 ? 0 : (v > 1 ? 1 : v); }

  /* 게임 하나의 결과를 공통 지표로 — asked/correct/wrong/limit/seconds/progress(0~1)/combo(0~1)
     2026-12-04 사용자 지정 — "모든 게임 2분 · 정답 +100/−100 · 판이 계속 이어지는 구조"에 맞춰
     속도 보너스를 '남은 시간'이 아니라 **2분 동안 얼마나 많이 풀었는가(진행량)**로 바꿨다.
     (제한시간이 모두 120초라 '1 − 걸린시간/제한시간'은 항상 0에 가까워 의미가 없었다.)
     TARGET[type] = 2분에 이만큼 풀면 진행량 만점 — 게임마다 문항 크기가 달라 값만 다르다. */
  var PROGRESS_TARGET = { match: 30, tictactoe: 18, sprint: 16, balloon: 16, memory: 18, hangman: 10, timeline: 6 };
  function stageStats(type, g) {
    var st = (g && g.state) || {};
    var sec = Math.max(0, Number(g && g.elapsed ? g.elapsed() : 0) || 0);
    var o = { type: type, asked: 1, correct: 0, wrong: 0, timeouts: 0, limit: 0, seconds: sec,
              items: 0, progress: 0, combo: 0, target: PROGRESS_TARGET[type] || 1 };
    if (type === 'match') {
      /* 한 판 6쌍을 다 이어야 다음 판 — 맞힌 쌍·틀린 짝으로 정확도, 진행량은 맞힌 쌍 수 */
      o.correct = st.matched || 0; o.wrong = st.misses || 0;
      o.asked = Math.max(1, o.correct + o.wrong);
      o.limit = st.limit || MATCH_LIMIT;
      o.boards = st.boards || 0;
      o.items = o.correct;
      o.combo = clamp01((st.maxCombo || 0) / COMBO_MULT_MAX);
    } else if (type === 'timeline') {
      o.correct = st.solvedRounds || 0;
      o.wrong = st.missedChecks || 0;
      o.asked = Math.max(1, o.correct + o.wrong);
      o.limit = st.limit || GAME_LIMIT;
      o.items = o.correct;
      o.combo = o.correct + o.wrong > 0 ? clamp01(o.correct / (o.correct + o.wrong)) : 0;
    } else if (type === 'sprint') {
      o.correct = st.correct || Math.max(0, (st.answered || 0) - (st.misses || 0));
      o.wrong = st.misses || 0;
      o.asked = Math.max(1, o.correct + o.wrong);
      o.limit = st.limit || GAME_LIMIT;
      o.items = o.correct + o.wrong;
      o.combo = clamp01((st.maxStreak || 0) / 8);
    } else if (type === 'balloon') {
      o.correct = st.hits || 0; o.wrong = st.wrongs || 0; o.timeouts = st.lost || 0;
      o.asked = Math.max(1, o.correct + o.wrong + o.timeouts);
      o.limit = st.limit || GAME_LIMIT;
      o.items = o.correct + o.wrong + o.timeouts;
      o.combo = clamp01((st.bestStreak || 0) / 6);
    } else if (type === 'memory') {
      o.correct = st.solved || st.matched || 0;
      o.wrong = st.misses || 0;
      o.asked = Math.max(1, o.correct + o.wrong);
      o.limit = st.limit || MEMORY_LIMIT;
      o.items = o.correct + o.wrong;
      o.combo = o.correct ? ((st.misses || 0) === 0 ? 1 : clamp01(1 - (st.misses || 0) / (2 * o.correct))) : 0;
    } else if (type === 'hangman') {
      o.correct = st.solved || 0; o.wrong = st.failed || 0;
      o.asked = Math.max(1, o.correct + o.wrong);
      o.limit = st.limit || GAME_LIMIT;
      o.items = o.correct + o.wrong;
      o.combo = o.asked ? clamp01((st.cleanWords || 0) / o.asked) : 0;
    } else if (type === 'tictactoe') {
      /* 3판 2선승 회차가 2분 동안 계속 — 회차 승률로 연속/승리 보너스 */
      o.correct = st.correct || 0; o.wrong = st.wrong || 0;
      o.asked = Math.max(1, o.correct + o.wrong);
      o.limit = st.limit || GAME_LIMIT;
      o.items = o.correct + o.wrong;
      var mw = st.matchWins || 0, ml = st.matchLosses || 0;
      o.combo = mw + ml > 0 ? clamp01(mw / (mw + ml)) : (st.result === 'draw' ? 0.25 : 0);
    }
    var items = Math.max(0, o.items || 0);
    o.progress = clamp01(items / Math.max(1, o.target));
    return o;
  }

  /* 공통 지표 → 1,000점 만점 점수
     정확도 70% · 진행량(2분 동안 얼마나 많이 풀었나) 20% · 연속/승리 10% */
  function stageScore(stats) {
    stats = stats || {};
    var asked = Math.max(1, stats.asked || 0);
    var acc = clamp01((stats.correct || 0) / asked);
    var accuracy = Math.round(700 * acc);
    var ratio = (stats.speedRatio !== undefined && stats.speedRatio !== null)
      ? clamp01(stats.speedRatio)
      : clamp01(stats.progress || 0);
    var gate = acc >= 0.6 ? 1 : acc / 0.6;          /* 정확도 60% 미만이면 진행 보너스도 비례해 줄인다 */
    var speed = Math.round(200 * ratio * gate);
    var combo = Math.round(100 * clamp01(stats.combo || 0));
    var total = Math.min(STAGE_MAX, accuracy + speed + combo);
    return { accuracy: accuracy, speed: speed, combo: combo, total: total,
             accuracyRate: acc, progressRate: ratio, cleared: total >= CLEAR_MIN };
  }

  /* 게임 → 바로 점수(끝판왕 스테이지 요약용) */
  function stageResult(type, g) {
    var s = stageStats(type, g);
    var sc = stageScore(s);
    sc.type = type; sc.stats = s;
    sc.name = (metaOf(type) || {}).name || type;
    return sc;
  }

  /* =====================================================================
     10. 🏆 단원별 랭킹 — 이 기기(localStorage)에 TOP 20을 남긴다
     서버 모드는 학생 화면이 자기 기록만 읽을 수 있으므로(남의 기록은 비공개),
     자기 최고 기록을 app_state `rank:<단원>` 에도 올려 두고 **선생님 화면**이 전 학생 기록을
     모아 반 전체 TOP을 보여 준다(admin.js 랭킹 탭).
     ===================================================================== */
  var RANK_KEY = 'kor.rank.v1';
  var RANK_TOP = 20;
  function rankAll() {
    try { return JSON.parse(window.localStorage.getItem(RANK_KEY) || '{}') || {}; } catch (e) { return {}; }
  }
  function rankSort(a, b) {
    return (b.total - a.total) || ((a.seconds || 0) - (b.seconds || 0)) || String(b.at || '').localeCompare(String(a.at || ''));
  }
  /* 기록 1건 저장 — 같은 학생은 최고 기록만 남긴다 */
  function rankSave(unitId, entry) {
    if (!unitId || !entry) return null;
    var all = rankAll();
    var list = all[unitId] || [];
    var rec = {
      sid: String(entry.sid || ''), name: String(entry.name || '학생').slice(0, 20),
      total: Math.max(0, Math.round(Number(entry.total) || 0)),
      cleared: Math.max(0, Math.round(Number(entry.cleared) || 0)),
      stages: Math.max(0, Math.round(Number(entry.stages) || 0)),
      seconds: Math.max(0, Math.round(Number(entry.seconds) || 0)),
      at: entry.at || new Date().toISOString()
    };
    var replaced = false;
    for (var i = 0; i < list.length; i++) {
      if (list[i].sid !== rec.sid) continue;
      if (rankSort(rec, list[i]) < 0) list[i] = rec;      /* 새 기록이 더 좋으면 바꾼다 */
      replaced = true;
      break;
    }
    if (!replaced) list.push(rec);
    list.sort(rankSort);
    all[unitId] = list.slice(0, RANK_TOP);
    try { window.localStorage.setItem(RANK_KEY, JSON.stringify(all)); } catch (e) {}
    return rec;
  }
  function rankTop(unitId, n) { return (rankAll()[unitId] || []).slice(0, n || 5); }
  function rankMine(unitId, sid) {
    var list = rankAll()[unitId] || [];
    for (var i = 0; i < list.length; i++) if (list[i].sid === String(sid || '')) return list[i];
    return null;
  }
  function rankRankOf(unitId, sid) {
    var list = rankAll()[unitId] || [];
    for (var i = 0; i < list.length; i++) if (list[i].sid === String(sid || '')) return i + 1;
    return 0;
  }

  return { match: match, timeline: timeline, sprint: sprint, balloon: balloon,
           memory: memory, hangman: hangman, tictactoe: tictactoe,
           sprintAnswer: sprintAnswer, balloonQuestions: balloonQuestions, bestOf: bestOf, saveBest: saveBest,
           briefQ: briefQ, coreQ: coreQ, tttPool: tttPool, tttItems: tttItems, MATCH: MATCH_META,
           /* 🔁 2판째 순서 섞기 — 화면(개별 2판)이 판마다 순서 키를 넘기고 받는다 */
           orderKeys: orderKeys, roundPick: roundPick, noSameOrder: noSameOrder,
           TIMING: TIMING_META,
           /* 🗂 레지스트리 · 👑 끝판왕 점수 · 🏆 랭킹 */
           registry: REGISTRY, metaOf: metaOf, gamesFor: gamesFor,
           finaleStages: finaleStages, finaleStageList: finaleStageList, shuffleStages: shuffleStages,
           stageStats: stageStats, stageScore: stageScore, stageResult: stageResult,
           STAGE_MAX: STAGE_MAX, CLEAR_MIN: CLEAR_MIN,
           rankSave: rankSave, rankTop: rankTop, rankMine: rankMine, rankRankOf: rankRankOf, rankAll: rankAll,
           /* ⚙️ 게임 설정 — 선생님 화면(admin.js)과 학생 화면(student.js)이 함께 쓴다 */
           GAME_DEFAULTS: GAME_DEFAULTS, gameSettingRows: GAME_SETTING_ROWS, gameDefaults: gameDefaults,
           gameSettings: gameSettings, applyGameSettings: applyGameSettings, saveGameSettings: saveGameSettings,
           loadGameSettings: loadGameSettings, normalizeGameSettings: normalizeGameSettings };
})();

/* 이 기기에 저장해 둔 선생님 게임 설정을 앱을 열 때 바로 적용한다 */
if (window.KorGames && window.KorGames.loadGameSettings) {
  try { window.KorGames.loadGameSettings(); } catch (e) {}
}

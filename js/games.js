/* 게임 학습 엔진 — 화면과 분리된 순수 로직 (0.1초 짝맞추기 · 연표 순서 배틀 · 암기 빈칸 스피드 · 풍선 터트리기) */
window.KorGames = (function () {
  var U = window.KorUtil;
  var BEST_KEY = 'tamsa.game.best.v1';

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
      ((g && g.items) || st.items || []).forEach(function (it) { out.push(U.norm(it.event)); });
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
      ((g && g.quizzes) || []).forEach(function (q) { out.push(U.norm(q.a)); });
    }
    return out;
  }

  /* ---------------- 1. 짝맞추기 (40초 타임어택) ---------------- */
  /* 2026-12-02 리뉴얼 — 한 판에 16장을 다 맞혀야 끝나는 방식은 너무 루즈했다.
     클래스카드 매칭처럼 좌우 4쌍을 고정으로 보여 주고, 맞히는 즉시 그 자리에 새 쌍을 채워
     제한시간이 끝날 때까지 항상 4쌍을 유지한다(풀을 다 쓰면 다시 섞어 순환 리필).
     점수: 1연속 100점 → 2연속 200(×2) → 3연속 400(×4) → 4연속부터 800(×8, 상한).
     오답은 점수를 깎지 않고 콤보만 0으로 돌린다(사용자 지정 2026-12-02). */
  var COMBO_MULT_MAX = 8;
  function comboMult(combo) {
    var m = 1;
    for (var i = 1; i < combo && m < COMBO_MULT_MAX; i++) m *= 2;
    return Math.min(m, COMBO_MULT_MAX);
  }

  /* 2026-12-02 교차 리필 — 사용자 지정: "1쌍이 짝이 맞고 3쌍이 달라야 되지".
     보드에는 언제나 **완전한 정답 1쌍(A_L, A_R)** + **보드에 짝이 없는 왼쪽 카드 M장** +
     **보드에 짝이 없는 오른쪽 카드 M장**만 둔다. 그래서 보드에서 맞출 수 있는 짝은 오직 1쌍이고,
     새로 들어오는 왼쪽 카드와 오른쪽 카드가 서로 짝이 되는 일이 없다.
     M = min(3, floor((단원 쌍 - 1) / 2)) → 7쌍 이상은 좌우 4장(외톨이 3+3), 5~6쌍은 좌우 3장(외톨이 2+2).
     한 쌍을 맞히면 남아 있던 외톨이 하나의 짝을 채워 완성하고, 새 쌍은 반대쪽 한 장만 들여보낸다. */
  function match(unit, opts) {
    /* 2026-12-03 z7 — 2판째는 1판에 안 쓴 쌍을 먼저 쓴다 */
    var pairs = roundPick(unit.pairs || [], 8, function (p) { return U.norm(p.a); }, prevKeys(opts));
    if (!pairs.length) return null;
    var VISIBLE = 4;
    var CROSS = pairs.length >= 5;                 /* 5쌍 미만(테스트용 작은 단원)만 기존 완전 4쌍 순환 모드 */
    var M = CROSS ? Math.min(3, Math.floor((pairs.length - 1) / 2)) : 0;
    var state = {
      pairs: pairs, visible: CROSS ? 1 + M : Math.min(VISIBLE, pairs.length),
      mode: CROSS ? 'cross' : 'cycle',
      left: [], right: [], pool: [], nextId: 1,
      selected: { side: '', idx: -1 },
      matched: 0, misses: 0, combo: 0, maxCombo: 0, score: 0,
      limit: 40, startedAt: Date.now(), finishedAt: 0, done: false,
      finishReason: '', timeBonus: 0, pending: null, lastRefill: null,
      nextCase: Math.random() < 0.5 ? 1 : 2        /* 다음 리필에서 오른쪽 외톨이(1)/왼쪽 외톨이(2) 중 어느 쪽을 완성할지 — 번갈아 */
    };
    function makeItem(pid, side) {
      var p = pairs[pid];
      return { pid: pid, side: side, text: side === 'a' ? p.a : p.b, id: state.nextId++ };
    }
    function allIds() {
      var ids = [];
      for (var k = 0; k < pairs.length; k++) ids.push(k);
      return ids;
    }
    /* 보드에 올라 있는 쌍(빈 자리는 건너뛴다) */
    function boardPids(skipL, skipR) {
      var on = {}, k;
      for (k = 0; k < state.left.length; k++) if (k !== skipL && state.left[k]) on[state.left[k].pid] = 1;
      for (k = 0; k < state.right.length; k++) if (k !== skipR && state.right[k]) on[state.right[k].pid] = 1;
      return on;
    }
    /* 교차 모드 시작 배치 — 정답 1쌍 + 왼쪽 외톨이 M + 오른쪽 외톨이 M (일곱/다섯 쌍 모두 서로 다른 쌍) */
    function seedCross() {
      var ids = U.shuffle(allIds()), left = [], right = [], k;
      left.push(makeItem(ids[0], 'a'));
      right.push(makeItem(ids[0], 'b'));
      for (k = 0; k < M; k++) {
        left.push(makeItem(ids[1 + k], 'a'));           /* 짝이 보드에 없는 왼쪽 외톨이 */
        right.push(makeItem(ids[1 + M + k], 'b'));      /* 짝이 보드에 없는 오른쪽 외톨이 */
      }
      state.left = U.shuffle(left);
      state.right = U.shuffle(right);
      state.pool = U.shuffle(ids.slice(1 + 2 * M));     /* 아직 보드에 안 나온 쌍 — 새로 들일 K 후보 */
    }
    function shufflePool() {
      var ids = [];
      for (var i = 0; i < pairs.length; i++) ids.push(i);
      return U.shuffle(ids);
    }
    /* 풀이 비면 다시 섞어 순환 — 단, 보드에 아직 있는 쌍(방금 맞춘 두 자리는 빼고)은 넣지 않는다.
       같은 쌍이 보드에 두 장씩 생기면 짝이 꼬이기 때문. */
    function refillPool(pd) {
      var on = {}, i;
      for (i = 0; i < state.left.length; i++) if (state.left[i] && (!pd || i !== pd.left)) on[state.left[i].pid] = 1;
      for (i = 0; i < state.right.length; i++) if (state.right[i] && (!pd || i !== pd.right)) on[state.right[i].pid] = 1;
      var ids = [];
      for (i = 0; i < pairs.length; i++) if (!on[i]) ids.push(i);
      state.pool = U.shuffle(ids);
    }
    function draw(pd) {
      if (!state.pool.length) refillPool(pd);
      return state.pool.length ? state.pool.shift() : null;
    }
    if (CROSS) {
      seedCross();
    } else {
      state.pool = shufflePool();
      for (var i = 0; i < state.visible; i++) {
        var pid = state.pool.shift();
        state.left.push(makeItem(pid, 'a'));
        state.right.push(makeItem(pid, 'b'));
      }
      state.left = U.shuffle(state.left);
      state.right = U.shuffle(state.right);
    }

    function elapsed() { return Math.max(0, ((state.finishedAt || Date.now()) - state.startedAt) / 1000); }
    function remaining() { return Math.max(0, state.limit - elapsed()); }
    function finish(reason) {
      if (state.done) return { state: 'done', score: state.score };
      state.done = true; state.finishedAt = Date.now();
      state.finishReason = reason || 'time';
      saveBest(unit.id + ':match', state.score);
      return { state: 'done', score: state.score };
    }
    function pick(side, idx) {
      if (state.done) return { state: 'done' };
      if (state.pending) return { ok: false, state: 'wait' };      /* 앞 짝을 리필하기 전에는 새로 고르지 않는다 */
      var arr = side === 'a' ? state.left : state.right;
      var it = arr[idx];
      if (!it) return { ok: false, state: 'none' };
      var sel = state.selected;
      if (!sel.side) { state.selected = { side: side, idx: idx }; return { ok: true, state: 'pick', side: side, idx: idx }; }
      if (sel.side === side) {
        if (sel.idx === idx) { state.selected = { side: '', idx: -1 }; return { ok: true, state: 'unpick' }; }
        state.selected = { side: side, idx: idx }; return { ok: true, state: 'pick', side: side, idx: idx };
      }
      var otherArr = sel.side === 'a' ? state.left : state.right;
      var other = otherArr[sel.idx];
      state.selected = { side: '', idx: -1 };
      if (other && other.pid === it.pid) {
        state.matched += 1;
        state.combo += 1;
        if (state.combo > state.maxCombo) state.maxCombo = state.combo;
        var mult = comboMult(state.combo);
        var gain = 100 * mult;
        state.score += gain;
        state.pending = {
          left: sel.side === 'a' ? sel.idx : idx,
          right: sel.side === 'b' ? sel.idx : idx
        };
        return { ok: true, state: 'match', gain: gain, mult: mult, combo: state.combo, maxCombo: state.maxCombo,
                 left: state.pending.left, right: state.pending.right, matched: state.matched };
      }
      state.misses += 1;
      state.combo = 0;                        /* 감점 없음 — 콤보만 끊긴다 */
      return { ok: false, state: 'miss', misses: state.misses,
               left: sel.side === 'a' ? sel.idx : idx, right: sel.side === 'b' ? sel.idx : idx };
    }
    /* 맞춤 두 자리를 초록으로 반짝인 뒤(UI) 부른다 — 새 쌍을 채워 항상 4쌍 유지.
       위치 패턴 방지(2026-12-02 사용자 지정): 방금 사라진 왼쪽·오른쪽 자리에 그대로 꽂지 않고,
       왼쪽·오른쪽을 각각 독립적으로 무작위 자리를 골라 그 자리의 기존 카드와 자리를 맞바꿔 넣는다.
       그래서 '방금 사라진 두 칸만 계속 누르기' 같은 꼼수가 통하지 않는다. */
    function pickSlot(len, avoid) {
      if (len <= 1) return 0;
      var k = Math.floor(Math.random() * len);
      if (k === avoid) k = (k + 1 + Math.floor(Math.random() * (len - 1))) % len;
      return k;
    }
    /* 교차 리필용 새 쌍 K 뽑기 — 아직 보드에 없는 쌍. 방금 맞힌 쌍은 다른 후보가 있으면 바로 되돌리지 않는다. */
    function drawCross(skipL, skipR, avoidPid) {
      if (!state.pool.length) {
        var on = boardPids(skipL, skipR), ids = [], k;
        for (k = 0; k < pairs.length; k++) if (!on[k] && k !== avoidPid) ids.push(k);
        if (!ids.length) for (k = 0; k < pairs.length; k++) if (!on[k]) ids.push(k);
        if (!ids.length) ids.push(avoidPid);           /* 단원 쌍이 아주 적을 때만 방금 쌍을 다시 쓴다 */
        state.pool = U.shuffle(ids);
      }
      return state.pool.length ? state.pool.shift() : null;
    }
    /* 반대편에 짝이 없는(=외톨이) 카드의 자리들 */
    function orphanSlots(side) {
      var arr = side === 'a' ? state.left : state.right;
      var other = side === 'a' ? state.right : state.left;
      var out = [], i, j, hit;
      for (i = 0; i < arr.length; i++) {
        if (!arr[i]) continue;
        hit = false;
        for (j = 0; j < other.length; j++) if (other[j] && other[j].pid === arr[i].pid) { hit = true; break; }
        if (!hit) out.push(i);
      }
      return out;
    }
    function advance() {
      if (state.done) return { state: 'done' };
      var pd = state.pending;
      state.pending = null;
      if (!pd) return { state: 'none' };
      if (state.mode !== 'cross') {
        var pid0 = draw(pd);
        if (pid0 === null || pid0 === undefined) return { state: 'refill', empty: true };
        var lp0 = pickSlot(state.left.length, pd.left);
        var rp0 = pickSlot(state.right.length, pd.right);
        var lOld0 = state.left[lp0], rOld0 = state.right[rp0];
        state.left[lp0] = makeItem(pid0, 'a');
        state.right[rp0] = makeItem(pid0, 'b');
        state.left[pd.left] = lOld0;
        state.right[pd.right] = rOld0;
        state.lastRefill = { pid: pid0, left: lp0, right: rp0, newLeftPid: pid0, newRightPid: pid0, caseNo: 0 };
        return { state: 'refill', left: lp0, right: rp0 };
      }
      var matchedPid = state.left[pd.left] ? state.left[pd.left].pid : -1;
      var leftOrphans = orphanSlots('a'), rightOrphans = orphanSlots('b');
      if (!leftOrphans.length || !rightOrphans.length) {   /* 이론상 없음 — 안전하게 보드를 새로 깐다 */
        seedCross();
        state.lastRefill = { pid: -1, left: pd.left, right: pd.right, newLeftPid: -1, newRightPid: -1, caseNo: 0, reseed: true };
        return { state: 'refill', left: pd.left, right: pd.right, reseed: true };
      }
      var k = drawCross(pd.left, pd.right, matchedPid);
      var caseNo = state.nextCase;
      state.nextCase = caseNo === 1 ? 2 : 1;
      var newL, newR, completedPid;
      if (caseNo === 1) {
        /* 경우 1 — 남아 있던 오른쪽 외톨이의 짝(P_L)을 왼쪽에 넣어 완성, 오른쪽에는 새 쌍의 K_R */
        var ri = rightOrphans[Math.floor(Math.random() * rightOrphans.length)];
        completedPid = state.right[ri].pid;
        newL = makeItem(completedPid, 'a');
        newR = makeItem(k, 'b');
      } else {
        /* 경우 2 — 남아 있던 왼쪽 외톨이의 짝(X_R)을 오른쪽에 넣어 완성, 왼쪽에는 새 쌍의 K_L */
        var li = leftOrphans[Math.floor(Math.random() * leftOrphans.length)];
        completedPid = state.left[li].pid;
        newL = makeItem(k, 'a');
        newR = makeItem(completedPid, 'b');
      }
      var lp = pickSlot(state.left.length, pd.left);
      var rp = pickSlot(state.right.length, pd.right);
      var lOld = state.left[lp], rOld = state.right[rp];
      state.left[lp] = newL;
      state.right[rp] = newR;
      state.left[pd.left] = lOld;
      state.right[pd.right] = rOld;
      state.lastRefill = { pid: k, left: lp, right: rp, newLeftPid: newL.pid, newRightPid: newR.pid, completed: completedPid, caseNo: caseNo };
      return { state: 'refill', left: lp, right: rp, caseNo: caseNo, newLeftPid: newL.pid, newRightPid: newR.pid, completed: completedPid };
    }
    return { type: 'match', state: state, left: state.left, right: state.right,
             pick: pick, advance: advance, finish: finish, score: function () { return state.score; },
             elapsed: elapsed, remaining: remaining, limit: state.limit,
             isDone: function () { return state.done; }, best: bestOf(unit.id + ':match') };
  }

  /* ---------------- 2. 연표 순서 배틀 ---------------- */
  function timeline(unit, opts) {
    var src = (unit.timeline || []).slice();
    if (src.length < 3) return null;
    var ordered = src.map(function (t, i) { return { year: t.year, event: t.event, rank: i }; });
    /* 2026-12-03 z7 — 2판째는 1판과 같은 순서가 나오지 않게 한 번 더 돌린다 */
    var items = noSameOrder(U.shuffle(ordered.slice()), function (t) { return U.norm(t.event); }, prevKeys(opts));
    /* 2026-12-03 사용자 지정 — 모든 게임에 제한시간, 시간 오버는 그 판 오답(실패) 처리.
       연표는 한 판(카드 줄 세우기)에 40초(2026-12-03 z7 — 더 타이트하게). */
    var state = { items: items, picks: [], tries: 0, startedAt: Date.now(), finishedAt: 0, solved: false,
                  failed: false, limit: 40 };
    function elapsed() { return Math.max(0, ((state.finishedAt || Date.now()) - state.startedAt) / 1000); }
    function score() { return state.solved ? Math.max(0, 400 - Math.round(elapsed() * 4) - state.tries * 30) : 0; }
    function timeout() {
      if (state.solved || state.failed) return { state: 'done' };
      state.failed = true; state.finishedAt = Date.now();
      return { state: 'timeout', score: 0 };
    }
    function tap(idx) {
      if (state.solved || state.failed) return { state: 'done' };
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
      if (state.failed) return { ok: false, state: 'done', tries: state.tries, score: 0, wrongAt: -1 };
      state.tries += 1;
      var ok = true;
      for (var i = 0; i < state.items.length; i++) if (state.items[i].rank !== i) { ok = false; break; }
      if (ok) { state.solved = true; state.finishedAt = Date.now(); saveBest(unit.id + ':timeline', score()); }
      return { ok: ok, tries: state.tries, score: score(), wrongAt: ok ? -1 : firstWrong() };
    }
    function firstWrong() {
      for (var i = 0; i < state.items.length; i++) if (state.items[i].rank !== i) return i;
      return -1;
    }
    return { type: 'timeline', state: state, items: state.items, tap: tap, check: check, score: score,
             timeout: timeout, limit: state.limit,
             elapsed: elapsed, isDone: function () { return state.solved || state.failed; },
             best: bestOf(unit.id + ':timeline') };
  }

  /* ---------------- 3. 암기 빈칸 스피드 ---------------- */
  /* 2026-12-02 개편 — 모바일 가상 키보드가 문제를 가리던 문제로 텍스트 입력을 없애고,
     2차 빈칸에서 검증한 개념어 단어 상자를 한 번 눌러 고르게 한다.
     2026-12-02 z7 개편 — 보기 10개는 10초 안에 찾기 버거웠다. 보기를 **6개**로 줄이고,
     암기 퀴즈의 긴 문장·괄호 부연('영고 (12월)') 대신 **2차 빈칸의 짧은 개념어**를 정답으로 쓴다.
     빈칸 데이터(data/content_*.js)는 읽기만 하고 고치지 않는다 — 정제는 게임 문항을 뽑을 때만. */
  var SPRINT_MAX = 6;            /* 보기(정답 포함) 최대 6개 */
  var SPRINT_ANS_MAX = 8;        /* 보기·풍선에 넣을 수 있는 답 길이 */
  var SPRINT_QUESTIONS = 8;      /* 한 판 문항 수 */

  /* 괄호·대괄호 부연을 떼어 핵심어만 남긴다 — '영고 (12월)' → '영고', '밀도[g/mL]' → '밀도' */
  function sprintAnswer(raw) {
    var t = (raw === null || raw === undefined) ? '' : String(raw).trim();
    t = t.replace(/\([^)]*\)/g, ' ').replace(/\[[^\]]*\]/g, ' ');
    return t.replace(/\s+/g, ' ').trim();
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
      out.push({ i: out.length, id: id || ('sprint-' + out.length), q: String(q || '').trim(),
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
    /* maxStreak — 끝판왕 점수 밸런스의 연속 정답 보너스(2026-12-03) */
    var state = { items: roundPick(items, 0, function (it) { return U.norm(it.a); }, prevKeys(opts)),
                  idx: 0, score: 0, streak: 0, maxStreak: 0, answered: 0, misses: 0, limit: 7, startedAt: Date.now(), finishedAt: 0 };
    function current() { return state.items[state.idx] || null; }
    function answer(v) {
      var it = current();
      if (!it) return { state: 'done' };
      var ok = U.answerMatch(v, it.a, []);
      state.answered += 1;
      if (ok) {
        state.score += 100 + state.streak * 20; state.streak += 1;
        if (state.streak > state.maxStreak) state.maxStreak = state.streak;
      }
      else { state.misses += 1; state.streak = 0; }
      return { ok: ok, state: ok ? 'hit' : 'miss', answer: it.a, score: state.score, streak: state.streak };
    }
    function next() {
      state.idx += 1;
      if (state.idx >= state.items.length) { state.finishedAt = Date.now(); saveBest(unit.id + ':sprint', state.score); return { state: 'done', score: state.score }; }
      return { state: 'next', score: state.score };
    }
    return { type: 'sprint', state: state, current: current, answer: answer, next: next,
             isDone: function () { return state.idx >= state.items.length; }, score: function () { return state.score; },
             bank: function (it) { return (it && it.bank) ? it.bank : []; },
             best: bestOf(unit.id + ':sprint') };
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
     · 상승 — 한 줄로 줄 세우지 않는다. 풍선마다 다른 가로 레인, 사인파 좌우 흔들림, 기울기, 끈 흔들림,
       오르는 속도 편차를 주어 둥실둥실 역동적으로 올라간다.
     · 크기·문제 수 — 풍선 폭 17%(예전 4열 21%보다 작다). 문제는 그 단원 2차 빈칸 **전부**(12개)를 쓰고,
       모자라면 암기 퀴즈의 짧은 핵심어로 16문항까지 채운다(BALLOON_FILL_TO).
     · 흐름 — 하늘에는 늘 5개가 떠 있다. 하나를 터트리거나 하나가 하늘 끝으로 날아가면 그 자리에 다음
       풍선이 바로 올라온다(전체 리셋 없음). 지금 문제의 풍선이 **가장 먼저 떠난 풍선**이라 늘 긴장감이 있다.
     · 점수 — 정답 +100(펑), 오답 −80(빨간 흔들림, 풍선은 그대로라 여러 번 누를 수 있다).
     · 종료 — 모든 문제를 맞히면 클리어, 풍선이 모두 하늘 끝으로 날아가면 종료.
     레인·사인파·상승 계산은 모두 여기(tick)에 있어 화면 없이 검증한다. */
  var BALLOON_MAX_Q = 20;        /* 한 판 최대 문항 */
  var BALLOON_FILL_TO = 16;      /* 빈칸이 모자란 단원은 암기 퀴즈로 이만큼까지 채운다 */
  var BALLOON_STAGE = 5;         /* 하늘에 동시에 떠 있는 풍선 수 = 가로 레인 수 */
  var BALLOON_INTRO = 1;         /* 코카가 줄을 쥐고 있다 놓치는 오프닝(초) */
  var BALLOON_CROSS = 13;        /* 풍선 하나가 하늘 아래에서 끝까지 올라가는 시간(초) — 18→13초로 빨라졌다(2026-12-03 z7) */
  var BALLOON_BOTTOM = 104;      /* 출발 높이(%) — 하늘 아래(문제 띠 뒤) */
  var BALLOON_TOP = -12;         /* 이 위로 올라가면 하늘 끝 — 날아간 것 */
  var BALLOON_FAN = 7;           /* 오프닝에서 첫 풍선들이 계단처럼 흩어지는 간격(%p) */
  var BALLOON_WIDTH = 17;        /* 풍선 폭(하늘 폭 %) — 예전 4열 21%보다 더 작다 */
  var BALLOON_HIT = 100;
  var BALLOON_WRONG = -80;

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
      out.push({ i: out.length, id: id || ('balloon-' + out.length), q: String(q || '').trim(), a: ans, tip: tip || '' });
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
    var items = balloonQuestions(unit, opts);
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
      t: 0, introT: 0, phase: 'intro',
      startedAt: Date.now(), releasedAt: 0, finishedAt: 0,
      done: false, finishReason: '', pendingAdvance: false
    };
    function elapsed() { return state.releasedAt ? Math.max(0, ((state.finishedAt || Date.now()) - state.releasedAt) / 1000) : 0; }
    function current() { return state.items[state.idx] || null; }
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
        sway: 2.4 + Math.random() * 2.6,            /* 좌우 흔들림 폭(%p) */
        swayDur: 3.4 + Math.random() * 2.4,         /* 흔들림 한 주기(초) */
        phase: Math.random() * Math.PI * 2,
        tilt: 4 + Math.random() * 5,                /* 기울기 폭(도) */
        tiltDur: 2.6 + Math.random() * 2,           /* 기울기 한 주기(초) */
        speed: 0.92 + Math.random() * 0.16,         /* 오르는 속도 편차 */
        vy: (BALLOON_BOTTOM - BALLOON_TOP) / BALLOON_CROSS,
        str: 28 + Math.round(Math.random() * 34),   /* 끈 길이(px) */
        alive: true, popped: false
      };
      b.x = b.base + Math.sin(b.phase) * b.sway;
      b.rot = Math.sin(b.phase * 1.3) * b.tilt;
      state.set.push(b);
      state.launched += 1;
      return b;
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
        b.x = b.base + Math.sin(ph) * b.sway;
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
      refill();
      if (!state.pendingAdvance && state.idx >= state.n) {
        finish('gone');
        return { state: 'gone', escaped: escaped, score: state.score };
      }
      syncCorrect();
      return { state: escaped.length ? 'escaped' : 'move', escaped: escaped, score: state.score };
    }
    /* 풍선 터트리기 — 지금 문제의 정답 풍선만 +100(펑). 다른 풍선은 −80(빨간 흔들림, 그대로 남는다) */
    function pop(id) {
      if (state.done) return { state: 'done' };
      if (state.phase !== 'play') return { state: 'intro' };
      var b = find(id), cb = currentBalloon();
      if (!b || !b.alive) return { state: 'none' };
      if (state.pendingAdvance || !cb) return { state: 'wait' };
      if (b.id === cb.id) {
        b.alive = false; b.popped = true;
        state.hits += 1; state.score += BALLOON_HIT; state.pendingAdvance = true;
        state.hitStreak += 1;
        if (state.hitStreak > state.bestStreak) state.bestStreak = state.hitStreak;
        return { state: 'hit', id: b.id, gain: BALLOON_HIT, score: state.score, answer: current().a };
      }
      state.wrongs += 1; state.hitStreak = 0; state.score += BALLOON_WRONG;
      return { state: 'wrong', id: b.id, gain: BALLOON_WRONG, score: state.score, answer: current().a };
    }
    /* 정답을 터트린 뒤(펑 애니메이션) — 풍선은 그 자리에 두고 문제만 다음 것으로 */
    function advance() {      if (state.done) return { state: 'done', score: state.score };
      if (!state.pendingAdvance) return { state: 'none', score: state.score };
      state.pendingAdvance = false;
      state.idx += 1;
      normalizeIdx();
      refill();
      if (state.idx >= state.n) {
        finish('clear');
        return { state: 'done', score: state.score, reason: 'clear', questions: state.n };
      }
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
      if (state.idx >= state.n) { finish('gone'); return { state: 'gone', score: state.score, reason: 'gone' }; }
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
  var MEMORY_PAIRS = 6;                 /* 한 세트 6쌍(12장) */
  var MEMORY_SETS = 2;                  /* 2026-12-03 z7 사용자 지정 — 한 판에 2세트 = 12문제 */
  var MEMORY_PREVIEW = 20;              /* 2026-12-03 사용자 지정 — 1세트 시작 전 20초 외우기 */
  var MEMORY_PREVIEW2 = 8;              /* 2세트 시작 전 8초 외우기 — 짧게 보고 바로 시작 */
  var MEMORY_LIMIT = 45;                /* 세트당 본 게임 45초 — 넘기면 그 판 실패(두 세트 합계 90초) */
  var MEMORY_MIN_PAIRS = 4;             /* 4쌍(8장)보다 적으면 게임이 안 된다 */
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
      open: [], matched: 0, solved: 0, tries: 0, misses: 0, pending: null,
      /* 2026-12-03 사용자 지정 — "게임 시작 시 처음 20초 동안 모든 카드의 앞면을 먼저 보여 주어
         위치를 외울 수 있게" → phase 'preview'(세트마다) → 'play' 본 게임.
         점수·시간 기록은 미리보기가 끝난 뒤부터 잰다(외우는 시간은 기록에 넣지 않는다).
         본 게임 시간은 두 세트를 합쳐 180초 — 세트 사이 외우기 시간은 빼고 센다. */
      phase: 'preview', previewLimit: MEMORY_PREVIEW, previewLeft: MEMORY_PREVIEW,
      previewAt: Date.now(), preview2Limit: MEMORY_PREVIEW2,
      limit: MEMORY_LIMIT, limitTotal: MEMORY_LIMIT * MEMORY_SETS, playMs: 0, playAt: 0,
      done: false, startedAt: 0, finishedAt: 0, finishReason: ''
    };
    function loadSet(idx) {
      var s = sets[idx];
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
    function scoreNow() { return Math.max(0, state.solved * 100 - state.misses * 10); }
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
        state.open = [];
        if (state.matched >= state.n) {
          var pair = [a.id, b.id];
          if (state.setIdx + 1 < sets.length) {
            var next = nextSet();
            return { state: 'set', pair: pair, matched: state.n, n: state.n, set: next, sets: sets.length,
                     solved: state.solved, score: scoreNow(), done: false };
          }
          finish('clear');
          return { state: 'match', pair: pair, matched: state.matched, n: state.n, score: scoreNow(), done: true };
        }
        return { state: 'match', pair: [a.id, b.id], matched: state.matched, n: state.n, score: scoreNow(), done: false };
      }
      state.misses += 1;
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
             limit: MEMORY_LIMIT, limitTotal: MEMORY_LIMIT * MEMORY_SETS,
             previewLimit: MEMORY_PREVIEW, preview2Limit: MEMORY_PREVIEW2,
             score: function () { return scoreNow(); }, isDone: function () { return state.done; },
             best: bestOf((unit.id || 'unit') + ':memory'),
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
  var HANGMAN_ROUND = 10;
  var HANGMAN_SNACKS = 5;
  var HANGMAN_CHIP_MIN = 8;
  var HANGMAN_CHIP_MAX = 10;
  var HANGMAN_LIMIT = 10;               /* 2026-12-03 z7 — 단어 하나당 제한시간(초). 넘기면 그 단어 실패 */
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
  /* 음절 칩 — 정답 글자는 모두 포함하고, 단원의 다른 글자로 8~10개를 채운 뒤 섞는다.
     방답 글자는 중복해서 넣지 않아 '어느 칩이 맞는지'가 모호하지 않게 한다. */
  function hangChips(item, pool) {
    var have = {}, out = item.letters.slice();
    item.letters.forEach(function (l) { have[l] = 1; });
    var cand = U.shuffle((pool || []).filter(function (l) { return !have[l]; }));
    var want = Math.max(HANGMAN_CHIP_MIN, Math.min(HANGMAN_CHIP_MAX, item.letters.length + 4));
    for (var i = 0; i < cand.length && out.length < want; i++) out.push(cand[i]);
    return U.shuffle(out);
  }
  function hangman(unit, opts) {
    var all = hangmanItems(unit);
    if (all.length < 4) return null;              /* 단어가 4개보다 적으면 게임이 안 된다 */
    var poolSet = {}, pool = [];
    all.forEach(function (it) { it.letters.forEach(function (l) { if (!poolSet[l]) { poolSet[l] = 1; pool.push(l); } }); });
    var state = {
      /* 2026-12-03 z7 — 한 판 최대 10단어(풀이 모자라면 풀 전체). 2판째는 1판에 안 나온 단어 먼저 */
      words: roundPick(all, Math.min(HANGMAN_ROUND, all.length), function (w) { return U.norm(w.word); }, prevKeys(opts)),
      idx: 0, filled: [], snacks: HANGMAN_SNACKS, wrongs: 0, cleanWords: 0,
      solved: 0, failed: 0, score: 0, chips: [], pending: '',
      eaten: 0, timeouts: 0, limit: HANGMAN_LIMIT,
      done: false, startedAt: Date.now(), finishedAt: 0, finishReason: ''
    };
    function current() { return state.words[state.idx] || null; }
    function elapsed() { return Math.max(0, ((state.finishedAt || Date.now()) - state.startedAt) / 1000); }
    function startWord() {
      var it = current();
      if (!it) return null;
      state.filled = [];
      state.snacks = HANGMAN_SNACKS;
      state.wrongs = 0;
      state.pending = '';
      state.chips = hangChips(it, pool).map(function (ch, i) { return { i: i, ch: ch, used: false }; });
      return it;
    }
    /* 제한시간 초과 — 코카가 간식을 다 먹은 것과 같은 실패(정답 공개 후 다음 단어) */
    function wordTimeout() {
      if (state.done) return { state: 'done', score: state.score };
      if (state.pending) return { state: 'wait' };
      var it = current();
      if (!it) return { state: 'done', score: state.score };
      state.eaten += Math.max(0, state.snacks);
      state.snacks = 0;
      state.failed += 1; state.timeouts += 1; state.pending = 'failed';
      return { state: 'failed', word: it.word, score: state.score, snacks: 0, timeout: true };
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
          var gain = 100 + state.snacks * 20;
          state.score += gain; state.solved += 1; state.pending = 'solved';
          if (state.wrongs === 0) state.cleanWords += 1;      /* 한 번도 안 틀린 단어 — 노미스 보너스용 */
          return { state: 'solved', gain: gain, score: state.score, word: it.word, snacks: state.snacks };
        }
        return { state: 'fill', pos: pos, ch: c.ch, filled: state.filled.slice() };
      }
      state.wrongs += 1;
      state.snacks = Math.max(0, state.snacks - 1);
      state.eaten += 1;                          /* 코카가 간식을 한 입 먹은 횟수 — 화면 연출용 */
      if (state.snacks <= 0) {
        state.failed += 1; state.pending = 'failed';
        return { state: 'failed', word: it.word, score: state.score, snacks: 0 };
      }
      return { state: 'wrong', chip: chipIdx, snacks: state.snacks, score: state.score };
    }
    function next() {
      if (state.done) return { state: 'done', score: state.score };
      if (!state.pending) return { state: 'none' };
      state.pending = '';
      state.idx += 1;
      if (state.idx >= state.words.length) { finish('clear'); return { state: 'done', score: state.score, reason: 'clear' }; }
      startWord();
      return { state: 'next', idx: state.idx, score: state.score };
    }
    startWord();
    return { type: 'hangman', state: state, items: state.words, current: current,
             tap: tap, next: next, finish: finish, elapsed: elapsed, wordTimeout: wordTimeout,
             limit: HANGMAN_LIMIT,
             chips: function () { return state.chips; },
             cho: function () { return current() ? current().cho.join(' ') : ''; },
             score: function () { return state.score; }, isDone: function () { return state.done; },
             best: bestOf((unit.id || 'unit') + ':hangman'),
             snacks: HANGMAN_SNACKS, total: state.words.length };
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
  var TTT_LIMIT = 14;                   /* 2026-12-03 z7 — 칸 문제 하나당 제한시간(초). 넘기면 틀린 것으로 친다 */
  var HANGUL_JAMO = ['ㄱ', 'ㄴ', 'ㄷ', 'ㄹ', 'ㅁ', 'ㅂ', 'ㅅ', 'ㅇ', 'ㅈ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ'];
  /* 틱타타 칸 퀴즈 — 빈칸 문장(문제) + 짧은 핵심어 정답 + 정답의 초성.
     2026-12-03 사용자 지정 — "긴 4지선다 보기 때문에 한 화면에 안 담기던 문제를 해결하기 위해,
     칸을 선택하면 개념 설명(문제)이 나오고 정답 개념어의 초성만 입력해도 정답 처리"
     → 보기 없이 **자음 14개 버튼으로 초성만** 친다(폰 시스템 키보드도 필요 없다).
     초성으로 칠 수 있도록 순한글 2~6자 정답만 쓴다. */
  function tttItems(unit) {
    var out = [], seen = {};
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
      seen[k] = 1;
      out.push({ i: out.length, q: String(q || ''), a: ans, letters: letters, cho: cho });
      return true;
    }
    (unit.blanks || []).forEach(function (b) { push(b.text, b.answer); });
    (unit.memorize || []).forEach(function (m) { push(m.q, m.a); });
    /* 짝맞추기 데이터도 칸 문제로 — 뜻 설명을 문제로, 개념어를 정답으로 */
    (unit.pairs || []).forEach(function (p) { push(p.b, p.a); });
    return out;
  }
  function tictactoe(unit, opts) {
    var pool = tttItems(unit);
    if (pool.length < 4) return null;
    /* 2026-12-03 z7 — 2판째는 1판에 안 쓴 칸 문제를 먼저 쓰고, 순서가 같으면 한 칸 돌린다 */
    var qs = roundPick(pool, 9, function (q) { return U.norm(q.a); }, prevKeys(opts));
    while (qs.length < 9) qs.push(pool[qs.length % pool.length]);    /* 칸 9개를 항상 채운다 */
    var state = {
      board: ['', '', '', '', '', '', '', '', ''],
      quizzes: qs.map(function (q) { return { i: q.i, q: q.q, a: q.a, letters: q.letters.slice(), cho: q.cho.slice() }; }),
      cell: -1, phase: 'pick', result: '', winLine: [], lastKoka: -1,
      typed: [], mood: '', moodMsg: '', limit: TTT_LIMIT, timeouts: 0,
      score: 0, correct: 0, wrong: 0, rounds: 0,
      done: false, startedAt: Date.now(), finishedAt: 0
    };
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
      state.done = true; state.finishedAt = Date.now(); state.result = state.result || reason || '';
      saveBest((unit.id || 'unit') + ':tictactoe', state.score);
    }
    function openCell(cell) {
      if (state.done) return { state: 'done', result: state.result };
      if (state.phase === 'quiz') return { state: 'busy' };
      var c = Number(cell);
      if (!(c >= 0 && c < 9)) return { state: 'none' };
      if (state.board[c]) return { state: 'taken', cell: c };
      state.phase = 'quiz'; state.cell = c; state.typed = [];
      return { state: 'quiz', cell: c, quiz: state.quizzes[c] };
    }
    function emptyCells() {
      var out = [];
      for (var i = 0; i < 9; i++) if (!state.board[i]) out.push(i);
      return out;
    }
    /* 코카의 한 수 — 번 칸 중 하나에 자동으로 ❌.
       방금 내가 틀린 칸(avoid)은 코카가 가져가지 않는다 — 그 칸은 내가 다시 도전할 수 있게 비워 둔다. */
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
    /* 한 수 채점 — 맞으면 ⭕, 틀리거나 시간 초과면 그 칸은 비고 코카만 둔다.
       맞히면 코카가 좋아하며 만세, 틀리면(시간 초과 포함) 코카가 고개 숙이고 실망한다. */
    function turn(ok, isTimeout, typed) {
      var cell = state.cell;
      var q = state.quizzes[cell];
      state.cell = -1; state.phase = 'pick'; state.typed = [];
      state.rounds += 1;
      if (isTimeout) state.timeouts += 1;
      if (ok) {
        state.board[cell] = 'o'; state.correct += 1; state.score += 100;
        state.mood = 'cheer'; state.moodMsg = ['만세! 최고다냥!', '딩동댕! 코카도 신난다냥!', '정답! 코카가 응원해요!'][state.correct % 3];
      } else {
        state.wrong += 1;
        state.mood = 'sad';
        state.moodMsg = isTimeout ? '시간이 다 됐다냥…' : '아쉽다냥… 코카가 한 칸 가져갈게';
      }
      var v = judge(state.board);
      var koka = -1;
      if (v.mark === 'o') { state.score += 300; state.result = 'win'; state.winLine = v.line; finish('win'); }
      else {
        if (!v.mark) koka = kokaMove(ok ? -1 : cell);   /* 코카가 이길/비길 상태가 아니면 한 수 */
        v = judge(state.board);
        if (v.mark === 'x') { state.result = 'lose'; state.winLine = v.line; finish('lose'); }
        else if (v.mark === 'draw') { state.score += 50; state.result = 'draw'; finish('draw'); }
      }
      return { state: ok ? 'ok' : 'no', correct: ok, timeout: !!isTimeout, cell: cell, answer: q.a,
               typed: typed || '', cho: q.cho.join(' '), koka: koka, board: state.board.slice(), result: state.result,
               winLine: (state.winLine || []).slice(), score: state.score, done: state.done,
               mood: state.mood, moodMsg: state.moodMsg };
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
             open: openCell, answer: answer, judge: judge, koka: kokaMove,
             typeJamo: typeJamo, backJamo: backJamo, submitJamo: submitJamo, timeout: timeout,
             jamo: HANGUL_JAMO, limit: TTT_LIMIT,
             score: function () { return state.score; }, elapsed: elapsed,
             isDone: function () { return state.done; }, best: bestOf((unit.id || 'unit') + ':tictactoe') };
  }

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
    { type: 'match', ico: '⚡', tone: 'butter', name: '⚡ 짝맞추기', desc: '40초 안에 어휘↔뜻 짝 맞히기',
      need: function (u) { return true; }, build: function (u, o) { return match(u, o); } },
    { type: 'timeline', ico: '⏳', tone: 'sand', name: '연표 순서 배틀', desc: '사건을 시간 순서로',
      need: function (u) { return (u.timeline || []).length >= 3; }, build: function (u, o) { return timeline(u, o); } },
    { type: 'sprint', ico: '💨', tone: 'sky', name: '암기 빈칸 스피드', desc: '7초 안에 정답 골라요',
      need: function (u) { return true; }, build: function (u, o) { return sprint(u, o); } },
    { type: 'balloon', ico: '🎈', tone: 'blush', name: '풍선 터트리기', desc: '떠오르는 풍선을 터트려요',
      need: function (u) { return true; }, build: function (u, o) { return balloon(u, o); } },
    { type: 'memory', ico: '🃏', tone: 'lilac', name: '🃏 카드 뒤집기', desc: '20초 위치 미리보기 + 12문항',
      need: function (u) { return true; }, build: function (u, o) { return memory(u, o); } },
    { type: 'hangman', ico: '🍪', tone: 'mint', name: '🍪 코카 간식 먹기', desc: '0.01초 타이머 · 초성/낱말 입력',
      need: function (u) { return true; }, build: function (u, o) { return hangman(u, o); } },
    { type: 'tictactoe', ico: '⭕', tone: 'sage', name: '⭕ 코카 틱택토', desc: '초성으로 한 줄 만들기',
      need: function (u) { return true; }, build: function (u, o) { return tictactoe(u, o); } }
  ];
  function metaOf(type) {
    for (var i = 0; i < REGISTRY.length; i++) if (REGISTRY[i].type === type) return REGISTRY[i];
    return null;
  }
  /* 메뉴·끝판왕 공통 순서 — 데이터가 있는 게임만 */
  function gamesFor(unit) {
    var out = [];
    unit = unit || {};
    for (var i = 0; i < REGISTRY.length; i++) {
      if (!REGISTRY[i].need(unit)) continue;
      out.push(REGISTRY[i].type);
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
  /* 👑 끝판왕 스테이지 — 2026-12-03 사용자 지정: "끝판왕은 등록된 게임을 매번 랜덤 순서로 1번씩".
     레지스트리에서 모은 게임을 매 판 Fisher-Yates 로 섞는다(각 게임은 정확히 한 번).
     순서를 고정해 보고 싶으면 opts.shuffle === false 로 부른다(테스트·메뉴 개수 확인용). */
  function finaleStages(unit, opts) {
    var list = finaleStageList(unit);
    if (opts && opts.shuffle === false) return list;
    return shuffleStages(list);
  }

  /* =====================================================================
     9. 👑 끝판왕 점수 밸런스 — 모든 게임을 1,000점 만점으로 정규화
     사용자 지정(2026-12-03):
       정확도 70%(최대 700점) · 속도 보너스 20%(최대 200점) · 연속 콤보/노미스 10%(최대 100점)
       · 속도 보너스는 정확도 60% 이상일 때만 온전히 반영 — 대충 빨리 틀리는 꼼수 차단
       · 총점 만점 = 스테이지 수 × 1,000점 (과학·사회 6,000 / 역사 7,000)
     게임마다 다른 점수판(짝 수·콤보·남은 간식…)을 그대로 쓰지 않고, 공통 지표로 바꿔 계산한다.
     ===================================================================== */
  var STAGE_MAX = 1000;
  var CLEAR_MIN = 500;                  /* 스테이지 만점의 절반 이상이면 '클리어' */
  function clamp01(v) { v = Number(v) || 0; return v < 0 ? 0 : (v > 1 ? 1 : v); }

  /* 게임 하나의 결과를 공통 지표로 — asked/correct/wrong/timeouts/limit/seconds/combo(0~1) */
  function stageStats(type, g) {
    var st = (g && g.state) || {};
    var sec = Math.max(0, Number(g && g.elapsed ? g.elapsed() : 0) || 0);
    var o = { type: type, asked: 1, correct: 0, wrong: 0, timeouts: 0, limit: 0, seconds: sec, combo: 0 };
    if (type === 'match') {
      o.correct = st.matched || 0; o.wrong = st.misses || 0;
      o.asked = o.correct + o.wrong;
      o.limit = st.limit || 60;
      o.combo = clamp01((st.maxCombo || 0) / 5);
    } else if (type === 'timeline') {
      o.correct = st.solved ? 1 : 0;
      o.wrong = st.solved ? 0 : 1;
      o.timeouts = st.failed && !st.solved ? 1 : 0;
      o.asked = 1;
      o.limit = st.limit || 60;
      o.combo = st.solved ? (st.tries <= 1 ? 1 : 0.5) : 0;
    } else if (type === 'sprint') {
      var total = (st.items || []).length || 1;
      /* 안 푼 문항은 정답으로 치지 않는다 — 답한 수에서 오답을 뺀다(끝판왕 1,000점이 부풀지 않게) */
      o.correct = Math.max(0, Math.min(total, (st.answered || 0)) - (st.misses || 0));
      o.wrong = (st.misses || 0) + Math.max(0, total - (st.answered || 0));
      o.asked = total;
      o.limit = total * (st.limit || 10);
      o.combo = clamp01((st.maxStreak || 0) / total);
    } else if (type === 'balloon') {
      o.correct = st.hits || 0; o.wrong = st.wrongs || 0; o.timeouts = st.lost || 0;
      o.asked = o.correct + o.wrong + o.timeouts;
      o.limit = (st.n || 1) * BALLOON_CROSS;
      o.combo = clamp01((st.bestStreak || 0) / 5);
    } else if (type === 'memory') {
      /* 2026-12-03 z7 — 두 세트 12문제 기준: 맞힌 쌍 = 정답, 못 맞힌 쌍 + 헛짚음 = 오답 */
      var memTotal = Math.max(1, st.pairsTotal || st.matched || 1);
      o.correct = st.solved || st.matched || 0;
      o.wrong = (st.misses || 0) + Math.max(0, memTotal - o.correct);
      o.asked = memTotal;
      o.limit = st.limitTotal || (MEMORY_LIMIT * MEMORY_SETS);
      o.combo = o.correct ? ((st.misses || 0) === 0 ? 1 : clamp01(1 - (st.misses || 0) / (2 * memTotal))) : 0;
    } else if (type === 'hangman') {
      o.correct = st.solved || 0; o.wrong = st.failed || 0;
      o.asked = o.correct + o.wrong;
      o.limit = Math.max(1, (st.words || []).length) * (st.limit || HANGMAN_LIMIT);
      o.combo = o.asked ? clamp01((st.cleanWords || 0) / o.asked) : 0;
    } else if (type === 'tictactoe') {
      o.correct = st.correct || 0; o.wrong = st.wrong || 0;
      o.asked = Math.max(o.correct + o.wrong, st.rounds || 0);
      o.limit = 9 * (st.limit || TTT_LIMIT);
      o.combo = st.result === 'win' ? 1 : (st.result === 'draw' ? 0.5 : 0);
    }
    if (!o.asked) o.asked = 1;
    return o;
  }

  /* 공통 지표 → 1,000점 만점 점수 */
  function stageScore(stats) {
    stats = stats || {};
    var asked = Math.max(1, stats.asked || 0);
    var acc = clamp01((stats.correct || 0) / asked);
    var accuracy = Math.round(700 * acc);
    var speedRatio = stats.limit > 0 ? clamp01(1 - (stats.seconds || 0) / stats.limit) : 0;
    var gate = acc >= 0.6 ? 1 : acc / 0.6;          /* 정확도 60% 미만이면 속도 보너스도 비례해 줄인다 */
    var speed = Math.round(200 * speedRatio * gate);
    var combo = Math.round(100 * clamp01(stats.combo || 0));
    var total = Math.min(STAGE_MAX, accuracy + speed + combo);
    return { accuracy: accuracy, speed: speed, combo: combo, total: total,
             accuracyRate: acc, cleared: total >= CLEAR_MIN };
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
  var RANK_KEY = 'tamsa.rank.v1';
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
           /* 🔁 2판째 순서 섞기 — 화면(개별 2판)이 판마다 순서 키를 넘기고 받는다 */
           orderKeys: orderKeys, roundPick: roundPick, noSameOrder: noSameOrder,
           TIMING: { memorySets: MEMORY_SETS, memoryLimit: MEMORY_LIMIT, memoryLimitTotal: MEMORY_LIMIT * MEMORY_SETS,
                     memoryPreview: MEMORY_PREVIEW, memoryPreview2: MEMORY_PREVIEW2,
                     hangmanRound: HANGMAN_ROUND, hangmanLimit: HANGMAN_LIMIT, hangmanSnacks: HANGMAN_SNACKS,
                     matchLimit: 40, timelineLimit: 40, sprintLimit: 7, tttLimit: TTT_LIMIT, balloonCross: BALLOON_CROSS },
           /* 🗂 레지스트리 · 👑 끝판왕 점수 · 🏆 랭킹 */
           registry: REGISTRY, metaOf: metaOf, gamesFor: gamesFor,
           finaleStages: finaleStages, finaleStageList: finaleStageList, shuffleStages: shuffleStages,
           stageStats: stageStats, stageScore: stageScore, stageResult: stageResult,
           STAGE_MAX: STAGE_MAX, CLEAR_MIN: CLEAR_MIN,
           rankSave: rankSave, rankTop: rankTop, rankMine: rankMine, rankRankOf: rankRankOf, rankAll: rankAll };
})();

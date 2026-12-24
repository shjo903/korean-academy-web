# -*- coding: utf-8 -*-
"""게임 엔진 — 2026-12-04/05 최신 규칙 (짝짓기 6쌍 선잇기 · 틱택토 3판 2선승 · 간식 공유 10개 ·
연표 5초 미리보기 · 덱 소진 · 2분 이어하기 · ⚙️ 게임 설정) 검사.

국어 데이터(pairs·blanks·ox·memorize)로 그대로 돌아가는지 확인한다.
연표는 국어 단원에 아직 자료가 없어, 자료가 들어올 때의 규칙(한 판 5개·5초 미리보기)을
가짜 단원으로 검사한다.
"""
import json
import sys

from harness import new_ctx

ctx = new_ctx()
ctx.eval("var R=[]; function T(n,c,d){ R.push({name:n, pass:!!c, detail:d===undefined?'':String(d)}); }")

TEST_JS = r"""
var UNITS = window.KOR_UNITS;
var G = window.KorGames;
var U = window.KorUtil;
/* 국어 단원 하나 — 짝 10쌍 · 빈칸 12 · OX 12 · 암기 10 */
var u = UNITS['mid-bs-1-1'];

/* ---------- 1. 레지스트리 — 최신 7종 중 연표 자료가 있는 단원만 연표가 열린다 ---------- */
var reg = G.registry.map(function (m) { return m.type; });
T('1-1 레지스트리 7종(⚡🍪🎈🔗🃏📜⭕)', reg.join(',') === 'sprint,hangman,balloon,match,memory,timeline,tictactoe', reg.join(','));
T('1-2 레지스트리 순서 = 메뉴·끝판왕 순서', G.gamesFor(u).join(',') === 'sprint,hangman,balloon,match,memory,tictactoe',
  G.gamesFor(u).join(','));
T('1-3 연표 자료가 없는 국어 단원은 연표 게임을 숨긴다', G.gamesFor(u).indexOf('timeline') < 0 && G.timeline(u) === null);
T('1-4 게임 이름이 최신 이름이다', G.metaOf('match').name === '짝짓기 게임' && G.metaOf('sprint').name === '암기 스피드' &&
  G.metaOf('hangman').name.indexOf('간식') >= 0 && G.metaOf('tictactoe').name.indexOf('틱택토') >= 0,
  [G.metaOf('match').name, G.metaOf('sprint').name, G.metaOf('hangman').name, G.metaOf('tictactoe').name].join(' / '));

/* ---------- 2. ⚡ 짝짓기 게임 — 좌 6 ↔ 우 6 = 6쌍 · 줄(선) 잇기 · 오답 후 재시도 ---------- */
var m = G.match(u);
function pairOf(g, l) {
  if (!g.left[l]) return -1;
  for (var j = 0; j < g.right.length; j++) if (g.right[j] && g.right[j].pid === g.left[l].pid) return j;
  return -1;
}
function boardFull(g) {
  var i, j, hit;
  for (i = 0; i < g.left.length; i++) { if (!g.left[i] || pairOf(g, i) < 0) return false; }
  for (j = 0; j < g.right.length; j++) {
    hit = false;
    for (i = 0; i < g.left.length; i++) if (g.left[i] && g.left[i].pid === g.right[j].pid) hit = true;
    if (!hit) return false;
  }
  return g.left.length === g.right.length;
}
function sameIndex(g) {
  for (var i = 0; i < g.left.length; i++) if (g.right[i] && g.right[i].pid === g.left[i].pid) return true;
  return false;
}
function finishBoard(g) {
  var last = null, guard = 0;
  while (g.state.phase === 'play' && guard++ < 20) {
    var l = -1;
    for (var i = 0; i < g.left.length; i++) if (!g.left[i].matched) { l = i; break; }
    if (l < 0) break;
    g.pick('a', l);
    last = g.pick('b', pairOf(g, l));
  }
  return last;
}
T('2-1 한 판 6쌍 = 카드 12장(좌 6 · 우 6)', m.left.length === 6 && m.right.length === 6, m.left.length + ' / ' + m.right.length);
T('2-2 좌우가 1:1로 모두 짝이다(4쌍 교차 리필 아님)', boardFull(m));
T('2-3 기본 90초 + 첫 판 읽기 시간 · 시작 점수 0', m.state.limit === 90 + m.state.boardExtra && m.score() === 0,
  m.limit + '초(읽기 +' + m.state.boardExtra + ') / ' + m.score());
T('2-4 같은 자리에 같은 쌍을 놓지 않는다(위치 찍기 방지)', !sameIndex(m));
var p1 = m.pick('a', 0);
T('2-5 왼쪽 카드를 고르면 선택 상태', p1.state === 'pick' && p1.side === 'a' && p1.idx === 0, p1.state);
var r0 = pairOf(m, 0);
var pm = m.pick('b', r0);
T('2-6 정답 1쌍 — +100 · 선 1개가 두 카드 자리를 기억', pm.state === 'match' && pm.gain === 100 && m.score() === 100 &&
  m.state.links.length === 1 && m.state.links[0].l === 0 && m.state.links[0].r === r0,
  pm.state + ' / ' + m.score() + ' / L' + m.state.links[0].l + '-R' + m.state.links[0].r);
T('2-7 맞힌 카드는 다시 고를 수 없다', m.pick('a', 0).state === 'taken');
/* 오답 — −100·콤보 0, 그 판을 포기하지 않고 계속 */
var li = -1, ri = -1, i2, j2;
for (i2 = 0; i2 < m.left.length; i2++) if (!m.left[i2].matched) { li = i2; break; }
for (j2 = 0; j2 < m.right.length; j2++) if (!m.right[j2].matched && m.right[j2].pid !== m.left[li].pid) { ri = j2; break; }
m.pick('a', li);
var mw = m.pick('b', ri);
T('2-8 오답 −100 · 그 판은 계속(재시도 가능)', mw.state === 'miss' && mw.penalty === 100 && m.score() === 0 &&
  m.state.phase === 'play' && m.state.misses === 1, mw.state + ' / ' + m.score() + ' / ' + m.state.phase);
T('2-9 오답 선은 남지 않는다', m.state.links.length === 1, m.state.links.length);
var cl = finishBoard(m);
T('2-10 6쌍을 다 이으면 판 클리어 — 300 + 빠른 보너스', cl && cl.state === 'clear' && cl.bonus >= 300 && cl.bonus <= 900 &&
  cl.boards === 1, cl ? cl.state + ' / +' + cl.bonus : 'none');
T('2-11 판이 바뀌는 동안에는 고를 수 없다', m.pick('a', 0).state === 'wait', m.state.phase);
var adv = m.advance();
T('2-12 4쌍 다 맞추면 다음 판이 이어진다(다시 6쌍)', adv.state === 'next' && m.left.length === 6 && boardFull(m) && !sameIndex(m),
  adv.state + ' / L' + m.left.length);
T('2-13 판마다 다른 쌍이 나온다(덱 소진)', (function () {
  var g = G.match(u), onFirst = {}, i;
  for (i = 0; i < g.left.length; i++) onFirst[g.left[i].pid] = 1;
  finishBoard(g); g.advance();
  var now = {}, fresh = 0, rest = 0;
  for (i = 0; i < g.left.length; i++) now[g.left[i].pid] = 1;
  for (i = 0; i < g.state.pool.length; i++) { if (!onFirst[i]) { rest += 1; if (now[i]) fresh += 1; } }
  return rest === 4 && fresh === 4;         /* 10쌍 단원 — 안 쓴 4쌍을 먼저 */
})(), '10쌍 단원');
T('2-14 오답 감점은 0점 아래로 내려가지 않는다', (function () {
  var g = G.match(u), l = 0, r = -1;
  for (var j = 0; j < g.right.length; j++) if (g.right[j].pid !== g.left[l].pid) { r = j; break; }
  for (var w = 0; w < 3; w++) { g.pick('a', l); g.pick('b', r); }
  return g.score() === 0 && g.state.misses === 3;
})(), '세 번 오답');
T('2-15 짝이 6개보다 적은 단원은 있는 만큼만', (function () {
  var tiny = { id: 'tiny-match', pairs: [{ a: '가', b: '나' }, { a: '다', b: '라' }] };
  var g = G.match(tiny);
  return g.left.length === 2 && g.right.length === 2 && boardFull(g);
})(), '2쌍');


/* ---------- 2b. 읽는 글자 수에 따른 시간 조절 (2026-12-06 사용자 지시) ---------- */
T('2b-1 짧은 어휘 6쌍은 읽기 시간이 거의 안 붙는다(타이트)', (function () {
  var shortU = { id: 'short-match', pairs: [
    { a: '되', b: '되어' }, { a: '돼', b: '준말' }, { a: '안', b: '아니' },
    { a: '않', b: '아니하' }, { a: '낫', b: '병이 낫다' }, { a: '낮', b: '해가 높다' }] };
  G.applyGameSettings(G.gameDefaults());
  var g = G.match(shortU);
  return g.state.boardChars === 25 && g.state.boardExtra === 4 && g.state.limit === 94;   /* 두 글자 안팎 어휘 6쌍 */
})(), '짧은 어휘');
T('2b-2 긴 설명형 뜻 6쌍은 읽는 시간만큼 제한시간이 늘어난다', (function () {
  var longU = { id: 'long-match', pairs: [
    { a: '음운', b: '말의 뜻을 구별해 주는 소리의 가장 작은 단위로 자음과 모음이 있다' },
    { a: '품사', b: '단어를 기능과 형태와 의미에 따라 갈래지어 묶은 것' },
    { a: '서술 시점', b: '이야기 속 사건을 누가 어떤 자리에서 말하는가' },
    { a: '상징', b: '구체적인 사물로 추상적인 생각을 나타내는 표현 방법' },
    { a: '直喩', b: '‘처럼·같이’를 써서 두 대상을 직접 견주는 표현' },
    { a: '은유', b: '‘처럼’ 없이 두 대상을 같은 것으로 견주는 표현' }] };
  G.applyGameSettings(G.gameDefaults());
  var g = G.match(longU);
  var need = Math.ceil(g.state.boardChars / G.TIMING.matchRead);
  return g.state.boardExtra === need && g.state.limit === 90 + need && need >= 15;
})(), '긴 설명');
T('2b-3 판이 바뀌면 새 판의 읽기 시간이 제한시간에 더해진다', (function () {
  G.applyGameSettings(G.gameDefaults());
  var g = G.match(u), l0 = g.state.limit, firstExtra = g.state.boardExtra;
  finishBoard(g); g.advance();
  return g.state.limit > l0 && g.state.readExtra === firstExtra + g.state.boardExtra &&
    Math.abs(g.state.limit - l0 - g.state.boardExtra) < 1e-6;
})(), '누적 +초');
T('2b-4 빠른 클리어 기준도 그 판의 읽기 시간만큼 늦춘다(긴 글 판이 불리하지 않게)', (function () {
  var g = G.match(u);
  g.state.boardStartedAt = Date.now() - (G.TIMING.matchLimit * 10);
  var r = finishBoard(g);
  return r && r.state === 'clear' && r.speedBonus >= 0 && r.bonus >= 300;
})(), '보너스');
T('2b-5 읽기 기준(자/초)을 선생님 설정에서 바꿀 수 있다', (function () {
  G.applyGameSettings({ matchRead: 4 });
  var slow = G.match(u), l2 = slow.state.boardExtra;
  G.applyGameSettings({ matchRead: 20 });
  var fast = G.match(u), l3 = fast.state.boardExtra;
  G.applyGameSettings(G.gameDefaults());
  return l2 > l3 && G.gameSettingRows.filter(function (r) { return r.k === 'matchRead'; }).length === 1;
})(), '자/초 설정');

/* ---------- 2c. 좌 = 문제 · 우 = 답 (2026-12-06 사용자 지시) ----------
   "문제에 해당하는 부분이 왼쪽, 답에 해당하는 부분이 오른쪽으로"
   → 왼쪽 열에는 설명·정의(문제), 오른쪽 열에는 핵심 개념어·단어(답)만 놓인다. */
function sideHas(g, side, txt) {
  var arr = side === 'a' ? g.left : g.right;
  for (var i = 0; i < arr.length; i++) if (arr[i] && U.norm(arr[i].text) === U.norm(txt)) return true;
  return false;
}
T('2c-1 왼쪽=문제(설명·정의)·오른쪽=답(개념어) — 캡처 그대로', (function () {
  var g = G.match({ id: 'qa-sides', pairs: [
    { a: '배경지식', b: '이미 알고 있는 지식' },
    { a: '능동적 독자', b: '스스로 점검하고 보완하는 독자' },
    { a: '예측', b: '제목을 보고 미리 짐작함' },
    { a: '조정', b: '상황에 맞게 방법을 바꿈' },
    { a: '독서 상황', b: '형태·시간·관심사' },
    { a: '점검', b: '잘되고 있는지 살펴봄' }] });
  return sideHas(g, 'a', '이미 알고 있는 지식') && sideHas(g, 'b', '배경지식') &&
    sideHas(g, 'a', '스스로 점검하고 보완하는 독자') && sideHas(g, 'b', '능동적 독자') &&
    sideHas(g, 'a', '제목을 보고 미리 짐작함') && sideHas(g, 'b', '예측') &&
    sideHas(g, 'a', '상황에 맞게 방법을 바꿈') && sideHas(g, 'b', '조정');
})(), '캡처 4쌍');
T('2c-2 실제 국어 단원도 왼쪽=설명·오른쪽=개념어', (function () {
  var src = UNITS['ele-vocab'].pairs.slice(0, 4);       /* 관찰 ↔ 자세히 살펴보는 일 … */
  var g = G.match({ id: 'qa-vocab', pairs: src });
  return sideHas(g, 'a', src[0].b) && sideHas(g, 'b', src[0].a) && !sideHas(g, 'a', src[0].a);
})(), 'ele-vocab');
T('2c-3 국어 단원은 모두 왼쪽=뜻(설명)·오른쪽=개념어', (function () {
  var bad = [], id, i;
  for (id in UNITS) {
    var uu = UNITS[id], g = G.match(uu);
    if (!g) continue;
    var bs = {};
    (uu.pairs || []).forEach(function (p) { if (p && p.a !== undefined && p.b !== undefined) bs[U.norm(p.b)] = 1; });
    for (i = 0; i < g.state.pool.length; i++) {
      if (!bs[U.norm(g.state.pool[i].q)]) bad.push(id + ':' + g.state.pool[i].q);
    }
  }
  return bad.length === 0;
})(), '전 단원');
T('2c-3b 한 단원 안에서 좌·우 역할이 섞이지 않는다', (function () {
  var bad = [], id;
  for (id in UNITS) {
    var uu = UNITS[id], g = G.match(uu);
    if (!g) continue;
    var as = {}, bs = {}, na = 0, nb = 0, i;
    (uu.pairs || []).forEach(function (p) {
      if (p && p.a !== undefined && p.b !== undefined) { as[U.norm(p.a)] = 1; bs[U.norm(p.b)] = 1; }
    });
    for (i = 0; i < g.state.pool.length; i++) {
      var q = U.norm(g.state.pool[i].q);
      if (as[q] && !bs[q]) na += 1;
      else if (bs[q] && !as[q]) nb += 1;
    }
    if (na && nb) bad.push(id + ':' + na + '/' + nb);
  }
  return bad.length === 0;
})(), '전 단원');
T('2c-4 같은 답이 두 번 나오면 한 쌍만 남긴다(어느 카드가 짝인지 모호해지지 않게)', (function () {
  var g = G.match({ id: 'qa-dup', pairs: [
    { a: '광합성 결과', b: '포도당 + 산소' },
    { a: '호흡 재료', b: '포도당 + 산소' },
    { a: '증산', b: '기공에서 물이 빠져나감' },
    { a: '아이오딘 용액', b: '녹말 검출' }] });
  var seen = {}, dup = 0;
  for (var i = 0; i < g.state.pool.length; i++) {
    if (seen[U.norm(g.state.pool[i].q)]) dup += 1;
    seen[U.norm(g.state.pool[i].q)] = 1;
  }
  return g.state.pool.length === 3 && dup === 0;
})(), '중복 답');

/* ---------- 3. 📜 연표/순서 — 한 판 5개 · 매 판 5초 미리보기 뒤 섞기 ---------- */
/* 국어 단원에 아직 연표 자료가 없어, 자료가 들어올 때의 규칙을 가짜 단원으로 검사한다 */
var fake = { id: 'fake-tl', timeline: [
  { year: 1919, event: '3·1 운동' },
  { year: 1443, event: '훈민정음 창제' },
  { year: 1894, event: '갑오개혁' },
  { year: 1945, event: '광복' },
  { year: 1592, event: '임진왜란' },
  { year: 1392, event: '조선 건국' },
  { year: 1960, event: '4·19 혁명' }] };
var t = G.timeline(fake);
T('3-1 한 판 5개 사건(5! = 120가지)', !!t && t.items.length === 5 && t.perRound === 5, t ? t.items.length : 0);
T('3-2 파일 순서가 아니라 연도순으로 정답 순서를 매긴다', t.items.map(function (x) { return x.event; }).join('>') ===
  '조선 건국>훈민정음 창제>임진왜란>갑오개혁>3·1 운동',
  t.items.map(function (x) { return x.year + ' ' + x.event; }).join(' | '));
T('3-3 판이 시작하면 정답 순서를 먼저 보여 주는 미리보기(5초)', t.state.phase === 'preview' && t.previewLimit === 5 &&
  t.items.every(function (x, i) { return x.rank === i; }), t.state.phase + ' / ' + t.previewLimit + '초');
T('3-4 미리보기 중에는 바꾸기·확인이 안 된다', t.tap(0).state === 'preview' && t.check().state === 'preview');
var shp = t.shuffleNow();
T('3-5 미리보기 뒤 자동으로 섞여 풀 수 있는 순서가 된다', shp.state === 'play' &&
  !t.items.every(function (x, i) { return x.rank === i; }), t.items.map(function (x) { return x.rank; }).join(','));
T('3-6 섞인 상태로 확인하면 오답(−20)', t.check().ok === false && t.score() === 0 && t.state.tries >= 1);
function sortBySwap(g) {
  var n = g.items.length;
  for (var pos = 0; pos < n; pos++) {
    var want = -1;
    for (var i = 0; i < n; i++) if (g.items[i].rank === pos) { want = i; break; }
    if (want !== pos) { g.tap(pos); g.tap(want); }
  }
}
sortBySwap(t);
T('3-7 순서를 맞히면 판 클리어(+300)', t.check().ok === true && t.score() >= 300, t.score());
T('3-8 맞힌 판 뒤 다음 판도 미리보기부터 시작한다', (function () {
  var r = t.nextRound();
  return r.state === 'next' && t.state.phase === 'preview' && t.items.every(function (x, i) { return x.rank === i; });
})(), t.state.phase);
T('3-9 판마다 같은 5개가 다시 나오지 않는다', (function () {
  var g = G.timeline(fake), prev = '', bad = 0, all = {};
  for (var r = 0; r < 6; r++) {
    var seen = {}, key = '';
    g.items.forEach(function (x) { if (seen[x.event]) bad += 1; seen[x.event] = 1; all[x.event] = 1; key += x.event; });
    if (key === prev) bad += 1;
    prev = key;
    g.shuffleNow(); sortBySwap(g); g.check(); g.nextRound();
  }
  return bad === 0 && Object.keys(all).length === 7;
})(), '7개 사건 순환');

/* ---------- 4. 💨 암기 스피드 — 2분 · 정답 +100 / 오답 −100 · 보기 6개 가나다순 ---------- */
var s = G.sprint(u);
T('4-1 스피드 제한시간 2분 · 문항 8개부터', s.state.limit === 120 && s.state.items.length === 8, s.state.limit + '초 / ' + s.state.items.length);
T('4-2 정답 채점 +100', s.answer(s.current().a).ok === true && s.score() === 100, s.score());
s.next();
var rb = s.answer('절대아닌답');
T('4-3 오답은 정답과 같은 크기로 감점(−100)', rb.ok === false && rb.gain === -100 && s.score() === 0, s.score());
s.next();
var guard = 0;
while (s.state.idx < 12 && guard < 40) { s.answer(s.current().a); s.next(); guard += 1; }
T('4-4 8문항을 다 풀어도 2분 동안 계속 이어진다(덱)', !s.isDone() && s.state.items.length >= 16, s.state.items.length + '문항');
T('4-5 보기는 6개·정답 포함·가나다순', (function () {
  var g = G.sprint(u), ok = true;
  g.state.items.forEach(function (it) {
    var bk = it.bank || [];
    if (bk.length !== 6) ok = false;
    if (bk.indexOf(it.a) < 0) ok = false;
    var cp = bk.slice().sort(U.koCompare);
    if (cp.join('|') !== bk.join('|')) ok = false;
  });
  return ok;
})(), '6개');

/* ---------- 5. 🎈 풍선 터트리기 — 2분 · 정답 +100 / 오답 −100 ---------- */
var bg = G.balloon(u);
T('5-1 코카 오프닝 뒤 풍선 5개가 뜬다', bg.state.phase === 'intro' && bg.balloons().length === 0 &&
  bg.tick(0.4).state === 'intro' && bg.tick(0.7).state === 'start' && bg.balloons().length === 5,
  bg.state.phase + ' / ' + bg.balloons().length);
T('5-2 풍선 폭 17% · 5레인 · 제한시간 2분', bg.width() === 17 && bg.stage() === 5 && bg.state.limit === 120,
  bg.width() + '% / ' + bg.stage() + ' / ' + bg.state.limit + '초');
var bcur = bg.currentBalloon();
T('5-3 지금 문제의 풍선이 가장 먼저 떠날 풍선', !!bcur && bg.balloons().every(function (b) { return b.y >= bcur.y - 1e-6; }));
T('5-4 정답 풍선 +100(펑)', bg.pop(bcur.id).state === 'hit' && bg.score() === 100, bg.score());
T('5-5 오답 풍선 −100 · 풍선은 그대로', (function () {
  var g = G.balloon(u); g.tick(1);
  var cb = g.currentBalloon(), w = null;
  g.balloons().forEach(function (b) { if (!w && b.id !== cb.id) w = b; });
  var n0 = g.balloons().length, r = g.pop(w.id);
  return r.state === 'wrong' && r.gain === -100 && g.score() === 0 && g.balloons().length === n0;
})(), '오답');

/* ---------- 6. 🃏 카드 뒤집기 — 6쌍 12장 · 20초 미리보기 · 헛짚음 −10 ---------- */
var mem = G.memory(u);
T('6-1 6쌍 12장 · 첫 세트 외우기 20초', mem.state.cards.length === 12 && mem.state.n === 6 &&
  mem.state.phase === 'preview' && mem.state.previewLimit === 20,
  mem.state.cards.length + '장 / ' + mem.state.n + '쌍 / ' + mem.state.previewLimit + '초');
T('6-2 외우는 동안에는 뒤집을 수 없다', mem.flip(0).state === 'preview');
mem.beginPlay();
T('6-3 외우기 뒤 본 게임은 2분', mem.state.phase === 'play' && mem.limit === 120, mem.state.phase + ' / ' + mem.limit);
T('6-4 헛짚음 감점은 −10(외워야 해서 시행착오가 많다)', mem.missPenalty === 10, mem.missPenalty);
T('6-5 짝이 맞으면 +100 · 다음 세트는 8초 미리보기', (function () {
  var g = G.memory(u); g.beginPlay();
  for (var i = 0; i < g.state.cards.length; i++) {
    for (var j = i + 1; j < g.state.cards.length; j++) {
      var a = g.state.cards[i], b = g.state.cards[j];
      if (a.pid === b.pid && !a.matched && !b.matched) {
        g.flip(i); var r = g.flip(j);
        return r.score >= 100 && (r.state === 'match' || r.state === 'set');
      }
    }
  }
  return false;
})(), '한 쌍');

/* ---------- 7. 🍪 코카 간식 — 간식 10개 회차 공유 · 칩 가나다순 · 헛짚음 −20 ---------- */
var h = G.hangman(u);
T('7-1 간식 10개를 단어마다 리셋하지 않고 회차 전체가 함께 쓴다', h.snacks === 10 && h.state.snacks === 10 &&
  h.state.snacksTotal === 10, h.state.snacks + '/' + h.state.snacksTotal);
T('7-2 보기 글자 칩 10개 가나다순', h.chips().length === 10 && (function () {
  var cs = h.chips().map(function (c) { return c.ch; });
  for (var i = 1; i < cs.length; i++) if (cs[i - 1].charCodeAt(0) > cs[i].charCodeAt(0)) return false;
  return true;
})(), h.chips().map(function (c) { return c.ch; }).join(''));
T('7-3 헛짚음 1글자 = 간식 1개 + 점수 −20', (function () {
  var g = G.hangman(u), it = g.current(), pos = it.letters[0], bad = -1;
  for (var i = 0; i < g.chips().length; i++) if (g.chips()[i].ch !== pos) { bad = i; break; }
  var r = g.tap(bad);
  return r.state === 'wrong' && g.snacksLeft() === 9 && g.score() === 0;
})(), '간식 9개');
T('7-4 간식을 다 먹으면 2분이 남아도 즉시 종료', (function () {
  var g = G.hangman(u), last = null, guard = 0;
  while (!g.isDone() && guard++ < 40) {
    var it = g.current();
    if (!it) break;
    var pos = it.letters[g.state.filled.length], bad = -1;
    for (var i = 0; i < g.chips().length; i++) if (g.chips()[i].ch !== pos && !g.chips()[i].used) { bad = i; break; }
    if (bad < 0) break;
    last = g.tap(bad);
    if (last && last.state === 'failed') return g.isDone() && g.state.snacks === 0 && g.state.finishReason === 'eaten';
    if (g.state.pending) g.next();
  }
  return false;
})(), '간식 소진 → 종료');
T('7-5 간식 감점은 −20(간식 하나 잃는 벌점에 더해)', h.missPenalty === 20, h.missPenalty);

/* ---------- 8. ⭕ 코카와 틱택토 — 3판 2선승 · 회차 안 중복 문항 없음 ---------- */
var tt = G.tictactoe(u);
T('8-1 3판 2선승 회차(boards 3 · winsNeeded 2)', tt.boards === 3 && tt.winsNeeded === 2, tt.boards + '판 / ' + tt.winsNeeded + '승');
T('8-2 한 판 9칸 · 회차 문제 풀은 그 단원 자료에서만(정답 중복 없음)', tt.state.quizzes.length === 9 && tt.state.board.length === 9 &&
  (function () {
    var pool = G.tttPool(u), seen = {}, dup = 0, from = 0;
    pool.forEach(function (q) { var k = U.norm(q.a); if (seen[k]) dup += 1; seen[k] = 1; if (q.from) from += 1; });
    return dup === 0 && from === 0 && pool.length >= 9;
  })(), tt.state.quizzes.length + '칸');
T('8-3 틀리면 그 칸에 바로 ❌(코카 추가 턴 없음)', (function () {
  var g = G.tictactoe(u);
  var o = g.open(4);
  if (!o || o.state !== 'quiz') return false;
  var r = g.answer('절대아닌답');
  return r.correct === false && r.board[4] === 'x' && r.phase === 'pick';
})(), 'X 즉시');
T('8-4 회차 목표 3판 · 판 승리 +300 · 회차 승리 +500', G.TIMING.tttBoardBonus === 300 && G.TIMING.tttMatchBonus === 500 &&
  G.TIMING.tttBoards === 3, G.TIMING.tttBoardBonus + ' / ' + G.TIMING.tttMatchBonus);

/* ---------- 9. 👑 끝판왕 — 6 스테이지 · 1,000점 정규화(정확도 700 · 진행량 200 · 콤보 100) ---------- */
T('9-1 끝판왕 스테이지 = 그 단원에서 열리는 게임 6종', G.finaleStages(u, { shuffle: false }).length === 6,
  G.finaleStages(u, { shuffle: false }).join(','));
var perfect = G.stageScore({ asked: 10, correct: 10, progress: 1, combo: 1 });
var fastWrong = G.stageScore({ asked: 10, correct: 1, progress: 1, combo: 0 });
var zero = G.stageScore({ asked: 10, correct: 0, progress: 0, combo: 0 });
T('9-2 만점 1,000점 = 정확도 700 + 진행량 200 + 콤보 100', perfect.total === 1000 &&
  perfect.accuracy === 700 && perfect.speed === 200 && perfect.combo === 100, JSON.stringify(perfect));
T('9-3 정확도 60% 미만이면 진행 보너스를 비례해 줄인다', fastWrong.speed <= 40, JSON.stringify(fastWrong));
T('9-4 0점 바닥', zero.total === 0, JSON.stringify(zero));
T('9-5 제한시간 1분 · 클리어 기준 500점', G.GAME_DEFAULTS.finaleLimit === 60 && G.CLEAR_MIN === 500,
  G.GAME_DEFAULTS.finaleLimit + '초 / ' + G.CLEAR_MIN);
T('9-6 스테이지마다 점수 요약을 낸다', (function () {
  var rows = G.finaleStages(u, { shuffle: false }).map(function (type) {
    var g = null;
    G.registry.forEach(function (mg) { if (mg.type === type) g = mg.build(u); });
    if (!g) return null;
    var r = G.stageResult(type, g);
    return { type: type, total: r.total, name: r.name };
  });
  return rows.every(function (r) { return r && r.total >= 0 && r.total <= 1000 && r.name; });
})());

/* ---------- 10. ⚙️ 게임 설정 — 선생님 화면에서 시간·횟수·점수를 바꾼다 ---------- */
T('10-1 설정 항목 47개(짝짓기 읽기 기준 포함)', G.gameSettingRows.length === 47, G.gameSettingRows.length);
T('10-2 기본값 = 지금 세팅(짝짓기 6쌍·90초 등)', G.GAME_DEFAULTS.matchPairs === 6 && G.GAME_DEFAULTS.matchLimit === 90 &&
  G.GAME_DEFAULTS.hit === 100 && G.GAME_DEFAULTS.miss === 100 && G.GAME_DEFAULTS.tttWins === 2,
  JSON.stringify({ pairs: G.GAME_DEFAULTS.matchPairs, limit: G.GAME_DEFAULTS.matchLimit }));
T('10-3 설정을 바꾸면 그 값으로 게임이 만들어진다', (function () {
  G.applyGameSettings({ matchPairs: 4, matchLimit: 60, matchPairScore: 50 });
  var g = G.match(u);
  var ok = g.left.length === 4 && g.right.length === 4 && (g.state.limit - g.state.boardExtra) === 60;
  G.applyGameSettings(G.gameDefaults());
  return ok;
})(), '4쌍·60초');
T('10-4 기본값으로 되돌리면 원래 세팅으로 돌아온다', (function () {
  G.applyGameSettings({ matchPairs: 4 });
  G.applyGameSettings(G.gameDefaults());
  var g = G.match(u);
  return g.left.length === 6 && (g.state.limit - g.state.boardExtra) === 90;
})(), '6쌍·90초');
T('10-5 이 기기에 저장한 설정을 다시 불러온다', (function () {
  G.saveGameSettings({ matchPairs: 5 });
  var v = G.loadGameSettings();
  G.applyGameSettings(G.gameDefaults());
  return G.gameSettings().matchPairs === 6 && v && v.matchPairs === 5;
})(), '저장 → 불러오기');

/* ---------- 11. 공통 — 점수 규칙·감점 완화·최고 기록 ---------- */
T('11-1 공통 정답 +100 · 오답 −100 · 시행착오 게임은 감점 완화', G.TIMING.hit === 100 && G.TIMING.miss === 100 &&
  G.TIMING.memoryMiss === 10 && G.TIMING.timelineMiss === 20 && G.TIMING.matchPenalty === 100 &&
  G.hangman(u).missPenalty === 20,
  [G.TIMING.hit, G.TIMING.miss, G.TIMING.memoryMiss, G.TIMING.timelineMiss].join(' / '));
T('11-2 최고 기록은 이 기기에 남는다', (function () {
  var g = G.sprint(u);
  g.answer(g.current().a);
  g.finish('time');
  return G.bestOf(u.id + ':sprint') > 0 && G.bestOf(u.id + ':sprint') >= g.score();
})(), G.bestOf(u.id + ':sprint'));
T('11-3 끝난 게임은 더 이상 점수를 바꾸지 않는다', (function () {
  var g = G.sprint(u);
  g.answer(g.current().a);
  g.finish('time');
  var sc = g.score();
  g.answer('아무거나');
  return g.isDone() && g.score() === sc;
})());
"""

ctx.eval(TEST_JS)
results = json.loads(ctx.eval("JSON.stringify(R)"))
ok = 0
for r in results:
    mark = "PASS" if r["pass"] else "FAIL"
    line = "  [%s] %s" % (mark, r["name"])
    if not r["pass"] and r["detail"]:
        line += "  — " + r["detail"][:300]
    if r["pass"]:
        ok += 1
    else:
        print(line)
print("\n게임 최신 규칙: %d/%d 통과" % (ok, len(results)))
sys.exit(0 if ok == len(results) and results else 1)

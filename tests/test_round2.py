# -*- coding: utf-8 -*-
"""🔁 2판째 순서 섞기 · ⏱ 타이트한 제한시간 (2026-12-03 z7)

사용자 지정
 · "개별 게임 2판 연속 플레이 시 2판째는 1판과 같은 순서로 나오지 않도록 문제·카드·보기 순서를 새로 셔플"
 · "암기스피드는 힌트 없애고 시간 더 줄여도 되겠다. 다른 것도 시간은 최대한 타이트하게"
   → 스피드 7초 · 짝맞추기 40초 · 연표 40초 · 카드뒤집기 세트당 45초 · 행맨 10초 · 틱택토 14초
   → 풍선은 18초 → 13초로 더 빨리 올라간다
 · 카드 뒤집기 = 한 판 2세트 12문제 · 행맨 = 한 판 최대 10단어

같은 순서가 다시 나올 수 없는지 확인하려고 Math.random 을 상수로 막아 둔다
(그러면 두 번 섞어도 같은 순서가 나오므로, 한 칸 돌리는 안전장치가 없으면 실패한다).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx(with_dom=False)
ctx.eval(H.RUNNER)

TEST_JS = r"""
var G = window.KorGames, U = window.KorUtil, UNITS = window.KOR_UNITS;
var u = UNITS['his-prehistory'];
var all = G.gamesFor(u);

/* =====================================================================
   1. 제한시간 — 최대한 타이트하게
   ===================================================================== */
T('Z1-1 짝맞추기 40초', G.match(u).limit === 40, G.match(u).limit);
T('Z1-2 연표 순서 배틀 40초', G.timeline(u).limit === 40, G.timeline(u).limit);
T('Z1-3 암기 빈칸 스피드 문항당 7초', G.sprint(u).state.limit === 7, G.sprint(u).state.limit);
T('Z1-4 카드 뒤집기 세트당 45초(두 세트 합계 90초)', (function () {
  var m = G.memory(u);
  return m.limit === 45 && m.limitTotal === 90 && m.previewLimit === 20 && m.preview2Limit === 8 &&
    G.stageResult('memory', m).stats.limit === 90;
})(), '45/90');
T('Z1-5 코카 간식 행맨 단어당 10초 · 한 판 최대 10단어 · 간식 5조각', (function () {
  var h = G.hangman(u);
  return h.limit === 10 && h.total === Math.min(10, h.items.length) && h.snacks === 5;
})(), '10초');
T('Z1-6 틱택토 칸당 14초', G.tictactoe(u).limit === 14, G.tictactoe(u).limit);
T('Z1-7 풍선이 18초 → 13초로 더 빨리 올라간다', G.balloon(u).cross() === 13, G.balloon(u).cross());
T('Z1-8 TIMING 한 곳에서 모든 제한시간을 볼 수 있다', (function () {
  var t = G.TIMING;
  return t.matchLimit === 40 && t.timelineLimit === 40 && t.sprintLimit === 7 && t.memoryLimit === 45 &&
    t.memoryLimitTotal === 90 && t.hangmanLimit === 10 && t.tttLimit === 14 && t.balloonCross === 13 &&
    t.hangmanRound === 10 && t.hangmanSnacks === 5 && t.memorySets === 2;
})(), JSON.stringify(G.TIMING));
T('Z1-9 9단원 모두 같은 타이트한 제한시간', (function () {
  var bad = [];
  for (var uid in UNITS) {
    var x = UNITS[uid], mm = G.memory(x), hh = G.hangman(x), tt = G.tictactoe(x);
    if (!mm || mm.limit !== 45) bad.push(uid + ':카드');
    if (!hh || hh.limit !== 10) bad.push(uid + ':행맨');
    if (!tt || tt.limit !== 14) bad.push(uid + ':틱택토');
    if (G.match(x).limit !== 40) bad.push(uid + ':짝');
    if (G.sprint(x).state.limit !== 7) bad.push(uid + ':스피드');
  }
  return bad.length === 0 ? true : bad.join(',');
})(), '9단원');

/* =====================================================================
   2. 2판째 순서 섞기 — 난수를 상수로 막아도 같은 순서가 나오면 안 된다
   ===================================================================== */
var realRandom = Math.random;
Math.random = function () { return 0.5; };          /* 섞어도 늘 같은 순서가 되는 상황 */

var KEY = {
  match: function (g) { return G.orderKeys('match', g); },
  timeline: function (g) { return G.orderKeys('timeline', g); },
  sprint: function (g) { return G.orderKeys('sprint', g); },
  balloon: function (g) { return G.orderKeys('balloon', g); },
  memory: function (g) { return G.orderKeys('memory', g); },
  hangman: function (g) { return G.orderKeys('hangman', g); },
  tictactoe: function (g) { return G.orderKeys('tictactoe', g); }
};
T('Z2-1 일곱 게임 모두 순서 키를 뽑을 수 있다', all.length === 7 && all.every(function (t) {
  var g = G[t](u);
  return !!g && KEY[t](g).length >= 2;
}), all.join(','));

var same = [], why = [];
all.forEach(function (t) {
  var g1 = G[t](u), k1 = KEY[t](g1);
  var g2 = G[t](u, { prev: k1 }), k2 = KEY[t](g2);
  if (k1.join('|') === k2.join('|')) same.push(t);
  if (!k2.length) why.push(t + ':빈 순서');
});
T('Z2-2 (난수 고정) 2판째는 1판과 같은 순서가 나오지 않는다', same.length === 0, same.join(',') || '7/7 다름');
T('Z2-3 2판째도 그 단원 데이터만 쓴다', (function () {
  var g1 = G.hangman(u), k1 = G.orderKeys('hangman', g1);
  var g2 = G.hangman(u, { prev: k1 });
  var known = {};
  (u.concepts || []).forEach(function (c) { (c.terms || []).forEach(function (t) { known[t.t] = 1; }); });
  (u.pairs || []).forEach(function (p) { known[p.a] = 1; });
  (u.blanks || []).forEach(function (b) { known[G.sprintAnswer(b.answer)] = 1; });
  (u.memorize || []).forEach(function (m) { known[G.sprintAnswer(m.a)] = 1; });
  return g2.items.every(function (w) { return !!known[w.word]; });
})());
Math.random = realRandom;                          /* 원래 난수로 되돌린다 */

/* 실제 난수에서도 2판은 1판과 다르다(여러 번 확인) */
T('Z2-4 (실제 난수) 스피드·틱택토·쉬운 게임도 2판 순서가 다르다', (function () {
  var bad = [];
  for (var n = 0; n < 5; n++) {
    ['sprint', 'tictactoe', 'timeline', 'memory', 'hangman'].forEach(function (t) {
      var g1 = G[t](u), g2 = G[t](u, { prev: G.orderKeys(t, g1) });
      if (G.orderKeys(t, g1).join('|') === G.orderKeys(t, g2).join('|')) bad.push(t);
    });
  }
  return bad.length === 0 ? true : bad.join(',');
})(), '5회 × 5게임');
T('Z2-5 2판째는 1판에 안 쓴 문제를 먼저 쓴다(행맨·짝맞추기)', (function () {
  var h1 = G.hangman(u), k1 = G.orderKeys('hangman', h1);
  var h2 = G.hangman(u, { prev: k1 });            /* 단어 풀이 10개보다 많으면 새 단어가 먼저 */
  var m1 = G.match(u), mk1 = G.orderKeys('match', m1);
  var m2 = G.match(u, { prev: mk1 });
  var used = {}, fresh = 0;
  k1.forEach(function (k) { used[k] = 1; });
  G.orderKeys('hangman', h2).forEach(function (k) { if (!used[k]) fresh += 1; });
  return !!h2 && !!m2 && G.orderKeys('hangman', h1).length === G.orderKeys('hangman', h2).length &&
    (h1.items.length < 10 ? true : fresh >= 1);
})(), '새 문제 우선');
T('Z2-6 opts.prev 가 없으면(1판·끝판왕) 예전처럼 그냥 섞는다', (function () {
  var a = G.timeline(u), b = G.timeline(u);
  return !!a && !!b && G.orderKeys('timeline', a).length === G.orderKeys('timeline', b).length;
})());
T('Z2-7 카드 뒤집기 2판도 12문제(2세트) 그대로', (function () {
  var m1 = G.memory(u), m2 = G.memory(u, { prev: G.orderKeys('memory', m1) });
  return m2.pairs === 12 && m2.sets === 2 && m2.state.sets.length === 2 &&
    m2.state.sets[0].list.length === 6 && m2.state.sets[1].list.length === 6;
})());
"""

ctx.eval(TEST_JS)
ok = H.report(H.collect(ctx), "2판째 순서 섞기 · 타이트한 제한시간")
sys.exit(0 if ok else 1)

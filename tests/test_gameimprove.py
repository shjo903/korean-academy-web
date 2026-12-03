# -*- coding: utf-8 -*-
"""게임 5가지 개선 (2026-12-03) — 엔진 규칙.

사용자 지시 원문:
① 카드 뒤집기 — 게임 시작 시 처음 20초 동안 모든 카드 앞면을 보여 주고 위치를 외우게 한다
   (상단 「외우기 20초」 카운트다운 + 「바로 시작 ▶」, 20초가 지나면 자동으로 뒤집혀 본 게임 시작)
② 어떤 게임에서든 ✕/나가기 → 홈이 아니라 게임 모음 메뉴 (화면 테스트에서 확인)
③ 모든 게임에 0.01초 제한시간 · 시간 오버는 그 문항/판 오답(실패)
④ 코카 간식 행맨 — 초성 힌트 완전 제거 · 코카가 간식을 하나씩 먹는 연출
⑤ 3×3 코카와 틱택토 — 초성만 입력해도 정답 · 위쪽 코카 ⭕만세 / ❌실망 · 시간 오버는 틀림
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
var sci = UNITS['sci-matter'];

/* =====================================================================
   ① 카드 뒤집기 — 20초 미리보기
   ===================================================================== */
var m = G.memory(u);
T('I1-1 시작하면 20초 외우기부터', m.state.phase === 'preview' && m.previewLimit === 20 &&
  m.state.previewLeft === 20 && m.previewLeft() > 19.9, m.state.phase + ' / ' + m.previewLeft().toFixed(2));
T('I1-2 외우는 동안에는 카드를 뒤집을 수 없다', m.flip(0).state === 'preview' && m.state.open.length === 0 &&
  m.flip(3).state === 'preview');
T('I1-3 외우는 시간은 기록(시간)에 들어가지 않는다', m.elapsed() === 0, m.elapsed());
T('I1-4 「바로 시작」 — 외우기를 건너뛰고 본 게임', (function () {
  var g = G.memory(u);
  var before = g.state.phase;
  var ok = g.beginPlay();
  return before === 'preview' && ok === true && g.state.phase === 'play' && g.beginPlay() === false;
})());
T('I1-5 20초가 지나면 자동으로 뒤집혀 본 게임 시작', (function () {
  var g = G.memory(u);
  g.previewTick(19);
  var still = g.state.phase === 'preview' && g.state.previewLeft === 1;
  g.previewTick(1);
  return still && g.state.phase === 'play' && g.state.previewLeft === 0;
})());
T('I1-6 본 게임에 들어가면 카드가 뒤집혀 있고 점수 0', (function () {
  var g = G.memory(u);
  g.beginPlay();
  return g.state.open.length === 0 && g.state.matched === 0 && g.score() === 0 && g.isDone() === false;
})());
T('I1-7 본 게임 제한시간은 세트당 45초(합계 90초)', m.limit === 45 && m.limitTotal === 90, m.limit + ' / ' + m.limitTotal);
T('I1-8 제한시간을 넘기면 그 판은 실패(오답)로 끝난다', (function () {
  var g = G.memory(u);
  g.beginPlay();
  var pr = g.flip(0);
  var r = g.timeout();
  return pr.state === 'flip' && g.isDone() && g.state.finishReason === 'time' && r.state === 'done' &&
    g.flip(1).state === 'done';
})());
T('I1-9 9단원 모두 20초 외우기로 시작', (function () {
  for (var uid in UNITS) {
    var g = G.memory(UNITS[uid]);
    if (!g || g.state.phase !== 'preview' || g.previewLimit !== 20) return false;
  }
  return true;
})());

/* =====================================================================
   ③ 모든 게임 시간제한 — 시간 오버는 오답(실패)
   ===================================================================== */
T('I3-1 짝맞추기 40초 · 스피드 문항 7초', G.match(u).limit === 40 && G.sprint(u).state.limit === 7,
  G.match(u).limit + ' / ' + G.sprint(u).state.limit);
T('I3-2 연표 배틀도 40초 · 넘기면 실패', (function () {
  var g = G.timeline(u);
  var lim = g.limit;
  var r = g.timeout();
  return lim === 40 && r.state === 'timeout' && g.isDone() && g.state.failed === true && g.score() === 0 &&
    g.tap(0).state === 'done' && g.check().ok === false;
})(), '연표 40초');
T('I3-3 행맨은 단어당 10초(스피드)', G.hangman(u).limit === 10, G.hangman(u).limit);
T('I3-4 틱택토는 칸 문제당 14초', G.tictactoe(u).limit === 14, G.tictactoe(u).limit);
T('I3-5 스피드 시간 초과는 그 문항 오답(놓침)으로 센다', (function () {
  var g = G.sprint(u);
  var before = g.state.misses;
  var r = g.answer('__timeout__');
  return r.ok === false && g.state.misses === before + 1 && g.state.streak === 0;
})());
T('I3-6 시간 초과는 점수를 주지 않는다', (function () {
  var g = G.sprint(u);
  g.answer('__timeout__');
  return g.score() === 0;
})());
T('I3-7 연표는 시간 초과 뒤 점수를 남기지 않는다', (function () {
  var g = G.timeline(u);
  g.check();
  var before = g.score();
  g.timeout();
  return before >= 0 && g.score() === 0 && g.isDone();
})());
T('I3-8 풍선 — 지금 문제의 풍선이 하늘 끝까지 남은 시간을 알려 준다(0.01초 타이머)', (function () {
  var g = G.balloon(u);
  g.tick(1);
  var t0 = g.timeLeft();
  g.tick(1);
  var t1 = g.timeLeft();
  return t0 > 0 && t1 > 0 && t1 < t0 + 0.01 && g.state.phase === 'play';
})(), 'timeLeft');
T('I3-9 풍선 — 시간 초과(0초)는 그 문제를 놓친 것(오답)으로 처리하고 다음 문제로', (function () {
  var g = G.balloon(u);
  g.tick(1);
  var cur = g.current();
  var r = g.loseCurrent();
  return r.state === 'lost' && g.state.idx === 1 && g.state.lost === 1 && g.state.timeouts === 1 &&
    !g.isDone() && g.state.hits === 0 && U.norm(cur.a) !== '';
})());
T('I3-10 풍선 — 모두 놓치면 종료', (function () {
  var g = G.balloon(u), guard = 0;
  g.tick(1);
  while (!g.isDone() && guard++ < 60) g.loseCurrent();
  return g.isDone() && g.state.finishReason === 'gone' && g.state.lost === g.state.n &&
    g.state.timeouts === g.state.n;
})());
T('I3-11 카드 뒤집기 — 시간 초과해도 맞힌 짝 점수는 남는다', (function () {
  var g = G.memory(u);
  g.beginPlay();
  var pid = g.cards[0].pid, at = [];
  g.cards.forEach(function (c, i) { if (c.pid === pid) at.push(i); });
  g.flip(at[0]); g.flip(at[1]);
  g.timeout();
  return g.isDone() && g.state.finishReason === 'time' && g.score() === 100;
})());

/* =====================================================================
   ④ 코카 간식 행맨 — 초성 힌트 제거 · 간식 먹기
   ===================================================================== */
var h = G.hangman(u);
T('I4-1 행맨 단어 데이터는 그대로(엔진 내부 초성 필드 유지)', !!h.current().word && h.current().cho.length === h.current().letters.length);
T('I4-2 틀리면 간식이 하나 줄고 «먹은 수»가 늘어난다', (function () {
  var g = G.hangman(u);
  var w = g.current(), pos = 0, idx = -1;
  g.chips().forEach(function (c, i) { if (idx < 0 && c.ch !== w.letters[pos]) idx = i; });
  var r = g.tap(idx);
  return r.state === 'wrong' && g.state.snacks === g.snacks - 1 && g.state.eaten === 1;
})());
T('I4-3 간식을 다 먹을 때까지 틀리면 그 단어 실패', (function () {
  var g = G.hangman(u), w = g.current(), n = 0, last = null;
  while (n < 12) {
    var idx = -1, pos = g.state.filled.length;
    g.chips().forEach(function (c, i) { if (idx < 0 && !c.used && c.ch !== w.letters[pos]) idx = i; });
    if (idx < 0) break;
    last = g.tap(idx); n += 1;
    if (last.state === 'failed') break;
  }
  return last.state === 'failed' && g.state.snacks === 0 && g.state.eaten === 5 && g.state.failed === 1;
})());
T('I4-4 단어 제한시간(10초) 초과는 그 단어 실패 · 다음 단어로', (function () {
  var g = G.hangman(u);
  var w = g.current();
  var r = g.wordTimeout();
  var before = g.state.idx;
  var zeroSnacks = g.state.snacks === 0;
  var n = g.next();
  return r.state === 'failed' && r.timeout === true && r.word === w.word && g.state.failed === 1 &&
    g.state.timeouts === 1 && zeroSnacks && n.state === 'next' && g.state.idx === before + 1 &&
    g.state.snacks === g.snacks;
})());
T('I4-5 실패한 단어는 정답을 공개할 수 있게 letters를 그대로 둔다', (function () {
  var g = G.hangman(u);
  var w = g.current();
  g.wordTimeout();
  return w.letters.join('') === w.word && w.letters.length >= 2;
})());

/* =====================================================================
   ⑤ 3×3 코카와 틱택토 — 초성 입력 · 코카 만세/실망 · 시간 오버는 틀림
   ===================================================================== */
var t = G.tictactoe(u);
T('I5-1 칸 문제는 정답 + 초성(자음 14개로 칠 수 있는 순한글)', (function () {
  var ok = true;
  t.quizzes.forEach(function (q) {
    if (q.letters.join('') !== q.a) ok = false;
    if (q.cho.length !== q.letters.length) ok = false;
    /* 자음 14버튼(ㄱ ㄴ ㄷ ㄹ ㅁ ㅂ ㅅ ㅇ ㅈ ㅊ ㅋ ㅌ ㅍ ㅎ)에 있는 글자만 */
    q.cho.forEach(function (c) { if ('ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎ'.indexOf(c) < 0) ok = false; });
  });
  return ok;
})(), t.quizzes[0].a + ' → ' + t.quizzes[0].cho.join(' '));
T('I5-2 자음 버튼으로 한 글자씩 친다', (function () {
  var g = G.tictactoe(u);
  g.open(0);
  var q = g.quizzes[0];
  var r1 = g.typeJamo(q.cho[0]);
  var after1 = g.state.typed.length;
  var r2 = g.typeJamo(q.cho[1] || 'ㄱ');
  return r1.state === 'type' && after1 === 1 && r2.state === 'type' && g.state.typed.length === 2 &&
    g.state.typed[0] === q.cho[0];
})());
T('I5-3 ⌫ — 마지막 자음을 지운다', (function () {
  var g = G.tictactoe(u);
  g.open(0);
  var q = g.quizzes[0];
  g.typeJamo(q.cho[0]);
  var r = g.backJamo();
  return r.state === 'back' && g.state.typed.length === 0;
})());
T('I5-4 다 안 치고 확인하면 「short」 — 채점하지 않는다', (function () {
  var g = G.tictactoe(u);
  g.open(0);
  var q = g.quizzes[0];
  g.typeJamo(q.cho[0]);
  var r = g.submitJamo();
  return r.state === 'short' && g.state.phase === 'quiz' && g.state.correct === 0 && g.state.wrong === 0;
})());
T('I5-5 초성만 맞히면 정답 처리 — ⭕ + 코카 한 수', (function () {
  var g = G.tictactoe(u);
  g.open(0);
  var q = g.quizzes[0];
  q.cho.forEach(function (c) { g.typeJamo(c); });
  var r = g.submitJamo();
  return r.state === 'ok' && r.correct === true && g.state.board[0] === 'o' && g.state.score === 100 &&
    g.state.board.filter(function (v) { return v === 'x'; }).length === 1 && g.state.typed.length === 0;
})());
T('I5-6 맞히면 코카가 만세(기쁜 연출)', (function () {
  var g = G.tictactoe(u);
  g.open(0);
  var q = g.quizzes[0];
  var r = g.answer(q.cho.join(''));
  return r.mood === 'cheer' && g.state.mood === 'cheer' && r.moodMsg.length > 0 &&
    (r.moodMsg.indexOf('만세') >= 0 || r.moodMsg.indexOf('정답') >= 0 || r.moodMsg.indexOf('딩동댕') >= 0);
})());
T('I5-7 틀리면 코카가 고개 숙여 실망(슬픈 연출)', (function () {
  var g = G.tictactoe(u);
  g.open(0);
  var q = g.quizzes[0], wrong = '';
  q.cho.forEach(function (c) { wrong += (c === 'ㅎ' ? 'ㄱ' : 'ㅎ'); });
  var r = g.answer(wrong);
  return r.state === 'no' && r.mood === 'sad' && g.state.mood === 'sad' && r.moodMsg.length > 0;
})());
T('I5-8 시간 초과는 틀린 것(❌, 코카 칸)으로 처리', (function () {
  var g = G.tictactoe(u);
  g.open(4);
  var q = g.quizzes[4];
  var r = g.timeout();
  return r.state === 'no' && r.timeout === true && r.cell === 4 && g.state.board[4] === '' &&
    g.state.wrong === 1 && g.state.timeouts === 1 && g.state.mood === 'sad' &&
    r.answer === q.a && g.state.board.filter(function (v) { return v === 'x'; }).length === 1;
})());
T('I5-9 문제를 고른 뒤가 아니면 초성 입력·시간 초과가 없다', (function () {
  var g = G.tictactoe(u);
  return g.typeJamo('ㄱ').state === 'none' && g.submitJamo().state === 'none' && g.timeout().state === 'none';
})());
T('I5-9b 9단원 어디에도 14버튼으로 못 치는 초성이 없다', (function () {
  var bad = [];
  for (var uid in UNITS) {
    var g = G.tictactoe(UNITS[uid]);
    if (!g) continue;
    g.quizzes.forEach(function (q) {
      q.cho.forEach(function (c) { if ('ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎ'.indexOf(c) < 0) bad.push(uid + ':' + q.a); });
    });
  }
  return bad.length === 0 ? true : bad.join(',');
})(), '9단원');
T('I5-10 9칸 모두 초성으로 풀 수 있다', (function () {
  var g = G.tictactoe(u), guard = 0, ok = 0;
  while (!g.isDone() && guard++ < 20) {
    var empties = [];
    for (var i = 0; i < 9; i++) if (!g.state.board[i]) empties.push(i);
    if (!empties.length) break;
    var cell = empties[0];
    g.open(cell);
    var q = g.quizzes[cell];
    var r = g.answer(q.cho.join(''));
    if (r.state === 'ok') ok += 1;
  }
  return ok >= 3 && (g.isDone() || g.state.correct >= 3);
})(), '초성만으로 진행');
T('I5-11 판 위 코카 연출 값은 상태에 남는다(mood/moodMsg)', (function () {
  var g = G.tictactoe(u);
  g.open(0);
  var q = g.quizzes[0];
  g.answer(q.cho.join(''));
  var first = g.state.mood;
  var cell = -1;
  for (var i = 0; i < 9; i++) if (!g.state.board[i]) { cell = i; break; }
  if (cell < 0) return first === 'cheer';
  g.open(cell);
  var q2 = g.quizzes[cell], wrong = '';
  q2.cho.forEach(function (c) { wrong += (c === 'ㅎ' ? 'ㄱ' : 'ㅎ'); });
  g.answer(wrong);
  return first === 'cheer' && g.state.mood === 'sad';
})());

/* =====================================================================
   9단원 전체 — 세 게임이 바뀐 규칙으로도 준비된다
   ===================================================================== */
T('I6-1 9단원 모두 20초 외우기 · 초성 틱택토 · 간식 행맨 준비', (function () {
  var why = [];
  for (var uid in UNITS) {
    var mm = G.memory(UNITS[uid]), tt = G.tictactoe(UNITS[uid]), hh = G.hangman(UNITS[uid]);
    if (!mm || mm.state.phase !== 'preview') why.push(uid + ' 카드');
    if (!tt || tt.limit !== 14) why.push(uid + ' 틱택토');
    if (!hh || hh.limit !== 10) why.push(uid + ' 행맨');
  }
  return why.length === 0 ? true : why.join(',');
})(), '9단원');
"""

ctx.eval(TEST_JS)
ok = H.report(H.collect(ctx), "게임 5가지 개선 엔진")
sys.exit(0 if ok else 1)

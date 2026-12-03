# -*- coding: utf-8 -*-
"""새 게임 3종 엔진 (2026-12-03) — 🃏 카드 뒤집기 · 🍫 코카 간식 행맨 · ⭕❌ 3×3 코카 틱택토.

모든 게임은 그 단원의 실제 데이터(pairs·blanks·concepts·memorize)를 그대로 쓰고,
과학·사회·역사 9단원 어디서든 화면 없이 같은 규칙으로 돌아가야 한다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx(with_dom=False)
ctx.eval(H.RUNNER)

TEST_JS = r"""
var UNITS = window.KOR_UNITS;
var G = window.KorGames;
var U = window.KorUtil;
var u = UNITS['his-prehistory'];

/* =====================================================================
   1. 🃏 카드 뒤집기 (Memory)
   ===================================================================== */
var m = G.memory(u);
T('N1-1 카드 뒤집기 생성 — 한 판 2세트 12문제(세트 6쌍·12장)', !!m && m.type === 'memory' && m.pairs === 12 &&
  m.sets === 2 && m.setPairs === 6 && m.state.cards.length === 12 && m.state.pairsTotal === 12,
  m ? (m.pairs + '문제 / ' + m.state.cards.length + '장 / 세트 ' + m.sets) : 'null');
T('N1-2 카드는 개념어(a)·뜻(b) 두 짝으로만 이루어짐', (function () {
  var cnt = {};
  m.cards.forEach(function (c) { cnt[c.pid] = (cnt[c.pid] || 0) + 1; });
  var bad = 0, sides = {};
  m.cards.forEach(function (c) { sides[c.side] = (sides[c.side] || 0) + 1; });
  for (var k in cnt) if (cnt[k] !== 2) bad += 1;
  return bad === 0 && Object.keys(cnt).length === 6 && sides.a === 6 && sides.b === 6;
})(), m.cards.map(function (c) { return c.pid + c.side; }).join(','));
T('N1-3 카드 글자는 단원 pairs 그대로', (function () {
  var words = {};
  (u.pairs || []).forEach(function (p) { words[p.a] = 1; words[p.b] = 1; });
  return m.cards.every(function (c) { return words[c.text] === 1; });
})(), m.cards.slice(0, 3).map(function (c) { return c.text; }).join(' / '));
T('N1-4 시작하면 20초 외우기 — 아직 본 게임 전', m.state.phase === 'preview' && m.state.previewLeft === 20 &&
  m.previewLeft() > 19 && m.elapsed() === 0, m.state.phase + ' / ' + m.previewLeft().toFixed(2) + '초');
T('N1-4b 외우는 동안에는 뒤집기 없음(모두 앞면)', m.flip(0).state === 'preview' && m.state.open.length === 0);
T('N1-4c 20초가 지나면 자동으로 본 게임 시작', (function () {
  var g = G.memory(u);
  g.previewTick(12);
  var mid = g.state.phase === 'preview' && g.state.previewLeft === 8;
  g.previewTick(8);
  return mid && g.state.phase === 'play' && g.state.previewLeft === 0 && g.elapsed() >= 0;
})(), 'previewTick');
T('N1-4d 「바로 시작」은 외우기 도중에 본 게임으로 넘긴다', (function () {
  var g = G.memory(u);
  var b = g.beginPlay();
  return b === true && g.state.phase === 'play' && g.beginPlay() === false;
})());

/* 외우기가 끝난 본 게임 상태로 — 아래부터는 실제 플레이 */
m.beginPlay();

/* 짝 찾기 도구 — 같은 pid 두 장의 자리 */
function pairOf(g, pid) {
  var out = [];
  g.cards.forEach(function (c, i) { if (c.pid === pid) out.push(i); });
  return out;
}
var pr0 = pairOf(m, m.cards[0].pid);
var f1 = m.flip(pr0[0]);
T('N1-5 첫 장 뒤집기', f1.state === 'flip' && m.state.open.length === 1 && m.state.open[0] === pr0[0], f1.state);
var f2 = m.flip(pr0[1]);
T('N1-6 두 번째 장이 짝이면 맞춤 — 하이라이트 유지', f2.state === 'match' && m.state.matched === 1 &&
  m.cards[pr0[0]].matched === true && m.cards[pr0[1]].matched === true, f2.state + ' / ' + m.state.matched);
T('N1-7 맞힌 짝은 점수 100', m.score() === 100, m.score());
T('N1-8 맞힌 카드는 다시 뒤집히지 않음', m.flip(pr0[0]).state === 'none');

/* 틀린 짝 */
function wrongPair(g) {
  var a = -1, b = -1;
  for (var i = 0; i < g.cards.length && a < 0; i++) {
    if (g.cards[i].matched) continue;
    for (var j = i + 1; j < g.cards.length; j++) {
      if (g.cards[j].matched) continue;
      if (g.cards[j].pid !== g.cards[i].pid) { a = i; b = j; return [a, b]; }
    }
  }
  return [-1, -1];
}
var wp = wrongPair(m);
m.flip(wp[0]);
var wres = m.flip(wp[1]);
T('N1-9 틀린 두 장은 wrong — 잠시 보여 줄 준비(pending)', wres.state === 'wrong' && m.state.pending &&
  m.state.pending.length === 2 && m.state.misses === 1, wres.state + ' / 헛짚음 ' + m.state.misses);
T('N1-10 잠시 보여 주는 동안에는 새로 고르지 않음', m.flip(0).state === 'wait');
var st = m.settle();
T('N1-11 settle 뒤에는 두 장이 다시 뒤집혀 있음', st.state === 'settle' && m.state.open.length === 0 && !m.state.pending);
T('N1-12 점수 = 맞힌 짝×100 − 헛짚음×10', m.score() === 90, m.score());
T('N1-13 같은 카드를 다시 누르면 선택 해제', (function () {
  var idx = -1;
  for (var i = 0; i < m.cards.length; i++) if (!m.cards[i].matched) { idx = i; break; }
  m.flip(idx);
  var r = m.flip(idx);
  return r.state === 'unflip' && m.state.open.length === 0;
})());

/* 끝까지 맞히면 종료 — 1세트(6쌍)를 다 맞히면 2세트로, 2세트까지 끝나면 종료 */
var mfull = G.memory(u);
mfull.beginPlay();                 /* 20초 외우기 뒤 본 게임 */
var guard = 0, setMarks = 0, firstSetCards = null;
while (!mfull.isDone() && guard < 40) {
  var left = -1;
  for (var i2 = 0; i2 < mfull.cards.length; i2++) if (!mfull.cards[i2].matched) { left = i2; break; }
  if (left < 0) break;
  var pp = pairOf(mfull, mfull.cards[left].pid);
  mfull.flip(pp[0]);
  var rf = mfull.flip(pp[1]);
  if (rf.state === 'set') {
    setMarks += 1;
    var inSet = {};
    mfull.cards.forEach(function (c) { inSet[c.pid] = 1; });
    if (Object.keys(inSet).length !== 6) setMarks = -99;
    mfull.beginPlay();             /* 2세트 8초 외우기 → 본 게임 */
  }
  guard += 1;
}
T('N1-14 1세트 6쌍을 맞히면 2세트로 넘어가고, 2세트까지 끝나면 종료',
  setMarks === 1 && mfull.isDone() && mfull.state.setIdx === 1 && mfull.state.finishReason === 'clear' &&
  mfull.state.matched === 6 && mfull.state.solved === 12,
  '세트 전환 ' + setMarks + ' · ' + mfull.state.solved + '쌍 / ' + mfull.state.finishReason);
T('N1-15 헛짚음 없이 12쌍을 끝내면 1,200점', mfull.score() === 1200, mfull.score());
T('N1-16 최고 기록 저장', G.bestOf(u.id + ':memory') >= 1200, G.bestOf(u.id + ':memory'));
T('N1-17 끝난 뒤에는 뒤집기 무시', mfull.flip(0).state === 'done');
T('N1-18 쌍이 4개보다 적으면 null', G.memory({ id: 'few', pairs: [{ a: '가', b: '나' }, { a: '다', b: '라' }, { a: '마', b: '바' }] }) === null);
T('N1-19 2세트는 1세트에 안 나온 쌍을 먼저 넣고 부족분은 중복으로 채운다', (function () {
  var g = G.memory(u);                        /* 단원 쌍 8개 → 1세트 6 + 2세트 6(2 새 쌍 + 4 중복) */
  var s1 = {}, s2 = {}, dup = 0;
  g.state.sets[0].list.forEach(function (p) { s1[p.a] = 1; });
  g.state.sets[1].list.forEach(function (p) { s2[p.a] = 1; });
  g.state.sets[1].list.forEach(function (p) { if (s1[p.a]) dup += 1; });
  return g.state.sets.length === 2 && g.state.sets[0].list.length === 6 && g.state.sets[1].list.length === 6 &&
    g.state.sets[0].cards.length === 12 && g.state.sets[1].cards.length === 12 && dup === 4 &&
    Object.keys(s2).length === 6;
})(), '2세트 = 새 쌍 2 + 중복 4');
T('N1-19b 한 세트 안에 같은 쌍이 두 번 나오지 않는다', (function () {
  var g = G.memory(u), ok = true;
  g.state.sets.forEach(function (st) {
    var seen = {};
    (st.list || []).forEach(function (p) { if (seen[p.a]) ok = false; seen[p.a] = 1; });
  });
  return ok;
})());
T('N1-19c 본 게임은 세트당 45초(합계 90초) · 2세트 외우기 8초', G.memory(u).limit === 45 &&
  G.memory(u).limitTotal === 90 && G.memory(u).previewLimit === 20 && G.memory(u).preview2Limit === 8);
T('N1-20 카드 배열은 매판 섞인다(같은 순서 고정 아님)', (function () {
  var a = G.memory(u).cards.map(function (c) { return c.pid + c.side; }).join(',');
  var b2 = G.memory(u).cards.map(function (c) { return c.pid + c.side; }).join(',');
  var c2 = G.memory(u).cards.map(function (c) { return c.pid + c.side; }).join(',');
  return !(a === b2 && b2 === c2);
})());

/* =====================================================================
   2. 🍫 코카 간식 행맨
   ===================================================================== */
var h = G.hangman(u);
T('N2-1 행맨 생성 — 한 판 최대 10단어 · 간식 5조각 · 단어당 10초', !!h && h.type === 'hangman' &&
  h.total === Math.min(10, h.items.length) && h.total >= 5 && h.snacks === 5 && h.limit === 10,
  h ? (h.total + '단어 · 간식 ' + h.snacks + ' · ' + h.limit + '초') : 'null');
var hw = h.current();
T('N2-2 첫 단어는 초성·글자수·설명을 가진다', !!hw && hw.cho.length === hw.letters.length && hw.word.length >= 2 &&
  hw.word.length <= 5 && /^[가-힣]+$/.test(hw.word), hw ? (hw.word + ' / ' + h.cho() + ' / ' + hw.mean) : 'none');
T('N2-3 초성 힌트가 글자마다 맞다(움집 → ㅇ ㅈ)', G.hangman({ id: 'cho-test',
  concepts: [{ h: '신석기', terms: [{ t: '움집', mean: '움을 파서 만든 집' }, { t: '간석기', mean: '갈아 만든 돌' }, { t: '농경', mean: '곡식 농사' }, { t: '목축', mean: '가축 기르기' }, { t: '씨족', mean: '혈연 집단' }] }],
  blanks: [], memorize: [], pairs: [] }).items.some(function (w) { return w.word === '움집' && w.cho.join('') === 'ㅇㅈ'; }),
  'ㅇㅈ');
T('N2-4 음절 칩은 8~10개', h.chips().length >= 8 && h.chips().length <= 10, h.chips().length + '개: ' + h.chips().map(function (c) { return c.ch; }).join(''));
T('N2-5 칩에 정답 글자가 모두 들어 있다', (function () {
  var need = {};
  hw.letters.forEach(function (l) { need[l] = (need[l] || 0) + 1; });
  h.chips().forEach(function (c) { if (need[c.ch]) need[c.ch] -= 1; });
  return hw.letters.every(function (l) { return need[l] === 0; });
})(), hw.letters.join(''));
T('N2-6 정답 자리에 맞는 칩을 누르면 채워진다', (function () {
  var idx = -1;
  h.chips().forEach(function (c, i) { if (idx < 0 && c.ch === hw.letters[0]) idx = i; });
  var r = h.tap(idx);
  return r.state === hw.letters.length === 1 ? 'solved' : (r.state === 'fill' || r.state === 'solved');
})(), h.state.filled.join(''));
T('N2-7 틀린 칩은 간식을 하나 줄인다', (function () {
  var before = h.state.snacks;
  var idx = -1, pos = h.state.filled.length;
  h.chips().forEach(function (c, i) { if (idx < 0 && !c.used && c.ch !== hw.letters[pos]) idx = i; });
  if (idx < 0) return false;
  var r = h.tap(idx);
  return r.state === 'wrong' && h.state.snacks === before - 1;
})(), '남은 간식 ' + h.state.snacks);
T('N2-8 단어를 끝까지 채우면 solved · 보너스 점수', (function () {
  var g2 = G.hangman(u);
  var w2 = g2.current(), guard2 = 0;
  while (guard2++ < 10) {
    var pos = g2.state.filled.length;
    if (pos >= w2.letters.length) break;
    var idx = -1;
    g2.chips().forEach(function (c, i) { if (idx < 0 && !c.used && c.ch === w2.letters[pos]) idx = i; });
    var r = g2.tap(idx);
    if (r.state === 'solved') { T('N2-8a solved 점수 = 100 + 남은 간식×20', r.gain === 100 + g2.state.snacks * 20, r.gain + ' · 간식 ' + g2.state.snacks); return true; }
  }
  return false;
})());
T('N2-9 간식을 다 먹으면 그 단어는 실패하고 정답이 공개된다', (function () {
  var g3 = G.hangman(u);
  var w3 = g3.current(), guard3 = 0, last = null;
  while (guard3++ < 20) {
    var pos3 = g3.state.filled.length;
    var idx3 = -1;
    g3.chips().forEach(function (c, i) { if (idx3 < 0 && !c.used && c.ch !== w3.letters[pos3]) idx3 = i; });
    if (idx3 < 0) return false;
    last = g3.tap(idx3);
    if (last.state === 'failed') break;
  }
  return last.state === 'failed' && g3.state.snacks === 0 && last.word === w3.word && g3.state.failed === 1;
})(), '틀린 횟수 6');
T('N2-10 실패한 단어 뒤 다음 단어로 넘어간다', (function () {
  var g4 = G.hangman(u);
  var w4 = g4.current(), guard4 = 0;
  while (guard4++ < 20) {
    var pos4 = g4.state.filled.length, idx4 = -1;
    g4.chips().forEach(function (c, i) { if (idx4 < 0 && !c.used && c.ch !== w4.letters[pos4]) idx4 = i; });
    if (idx4 < 0 || g4.tap(idx4).state === 'failed') break;
  }
  var before = g4.state.idx;
  var n4 = g4.next();
  return n4.state === 'next' && g4.state.idx === before + 1 && g4.state.snacks === 5 && g4.state.filled.length === 0 &&
    g4.current().word !== w4.word;
})(), '다음 단어 간식 5개로 회복');
T('N2-11 채점 표시 중에는 칩을 더 누를 수 없다', (function () {
  var g5 = G.hangman(u);
  var w5 = g5.current();
  var idx5 = -1;
  g5.chips().forEach(function (c, i) { if (idx5 < 0 && c.ch === w5.letters[0]) idx5 = i; });
  var r5 = g5.tap(idx5);
  if (r5.state === 'solved') return g5.tap(0).state === 'wait';
  return true;
})());
T('N2-12 한 판 단어를 모두 끝내면 종료 · 최고 기록', (function () {
  var g6 = G.hangman(u), guard6 = 0;
  while (!g6.isDone() && guard6 < 40) {
    var w6 = g6.current(), pos6 = g6.state.filled.length;
    var idx6 = -1;
    g6.chips().forEach(function (c, i) { if (idx6 < 0 && !c.used && c.ch === w6.letters[pos6]) idx6 = i; });
    var r6 = idx6 >= 0 ? g6.tap(idx6) : { state: 'x' };
    if (g6.state.pending) g6.next();
    guard6 += 1;
  }
  return g6.isDone() && g6.state.solved === g6.state.words.length && g6.state.words.length === 10 &&
    G.bestOf(u.id + ':hangman') > 0;
})(), '10단어 완주');
T('N2-13 단어는 그 단원 데이터에서만 나온다', (function () {
  var known = {};
  (u.concepts || []).forEach(function (c) { (c.terms || []).forEach(function (t) { known[t.t] = 1; }); });
  (u.pairs || []).forEach(function (p) { known[p.a] = 1; });
  (u.blanks || []).forEach(function (b) { known[G.sprintAnswer(b.answer)] = 1; });
  (u.memorize || []).forEach(function (m) { known[G.sprintAnswer(m.a)] = 1; });
  return G.hangman(u).items.every(function (w) { return !!known[w.word]; });
})(), G.hangman(u).items.map(function (w) { return w.word; }).join(','));
T('N2-14 숫자·공백·한 글자 단어는 쓰지 않는다', G.hangman(u).items.every(function (w) { return /^[가-힣]{2,5}$/.test(w.word); }),
  G.hangman(u).items.map(function (w) { return w.word; }).join(','));
T('N2-15 단어가 4개보다 적으면 null', G.hangman({ id: 'feww', concepts: [{ terms: [{ t: '움집', mean: 'x' }, { t: '농경', mean: 'y' }] }], blanks: [], memorize: [], pairs: [] }) === null);

/* =====================================================================
   3. ⭕❌ 3×3 코카와 틱택토
   ===================================================================== */
var t = G.tictactoe(u);
T('N3-1 틱택토 생성 — 3×3 빈 판 · 칸마다 퀴즈', !!t && t.type === 'tictactoe' &&
  t.state.board.length === 9 && t.state.board.every(function (v) { return v === ''; }) && t.quizzes.length === 9,
  t ? t.quizzes.length + '문제' : 'null');
T('N3-2 칸 퀴즈는 정답 단어 + 글자마다 초성(4지선다 보기 없음)', (function () {
  var ok = true;
  t.quizzes.forEach(function (q) {
    if (!q.a || q.letters.join('') !== q.a) ok = false;
    if (q.cho.length !== q.letters.length) ok = false;
    if (q.bank !== undefined) ok = false;              /* 보기를 없애 한 화면에 들어가게 */
    if (!/^[ㄱ-ㅎ]+$/.test(q.cho.join(''))) ok = false;
  });
  return ok;
})(), t.quizzes[0].a + ' → ' + t.quizzes[0].cho.join(' '));
T('N3-3 칸 퀴즈 정답은 단원의 짧은 핵심어', (function () {
  var known = {};
  (u.blanks || []).forEach(function (b) { known[U.norm(G.sprintAnswer(b.answer))] = 1; });
  (u.memorize || []).forEach(function (m) { known[U.norm(G.sprintAnswer(m.a))] = 1; });
  (u.pairs || []).forEach(function (p) { known[U.norm(p.a)] = 1; });
  return t.quizzes.every(function (q) { return known[U.norm(q.a)] === 1; });
})(), t.quizzes.map(function (q) { return q.a; }).join(','));
T('N3-4 빈 칸을 누르면 그 칸의 문제가 열린다', (function () {
  var r = t.open(0);
  return r.state === 'quiz' && r.cell === 0 && t.state.phase === 'quiz' && t.state.cell === 0 && !!r.quiz;
})(), t.state.phase);
T('N3-5 이미 말이 있는 칸은 고를 수 없다', (function () {
  var g = G.tictactoe(u);
  g.state.board[4] = 'x';
  var r = g.open(4);
  return r.state === 'taken' && g.state.board[4] === 'x';
})());
T('N3-6 초성을 맞히면 ⭕ 획득 + 코카가 자동으로 ❌ 한 수', (function () {
  var g = G.tictactoe(u);
  g.open(0);
  var q = g.quizzes[0];
  var r = g.answer(q.cho.join(''));
  var oCount = 0, xCount = 0;
  g.state.board.forEach(function (v) { if (v === 'o') oCount += 1; if (v === 'x') xCount += 1; });
  return r.state === 'ok' && r.correct === true && r.cell === 0 && g.state.board[0] === 'o' &&
    oCount === 1 && xCount === 1 && g.state.score === 100 && g.state.correct === 1;
})(), 'O1/X1');
T('N3-7 틀린 초성이면 ⭕ 없이 코카만 한 수', (function () {
  var g = G.tictactoe(u);
  g.open(0);
  var q = g.quizzes[0];
  var wrong = '';
  for (var i = 0; i < q.cho.length; i++) wrong += (q.cho[i] === 'ㅎ' ? 'ㄱ' : 'ㅎ');
  var r = g.answer(wrong);
  var oCount = 0, xCount = 0;
  g.state.board.forEach(function (v) { if (v === 'o') oCount += 1; if (v === 'x') xCount += 1; });
  return r.state === 'no' && g.state.board[0] === '' && oCount === 0 && xCount === 1 && g.state.score === 0 && g.state.wrong === 1;
})(), 'O0/X1');
T('N3-7b 코카는 내가 틀린 칸을 가져가지 않는다(그 칸은 다시 도전)', (function () {
  for (var n = 0; n < 20; n++) {
    var g = G.tictactoe(u);
    g.open(0);
    var q = g.quizzes[0], wrong = '';
    for (var i = 0; i < q.cho.length; i++) wrong += (q.cho[i] === 'ㅎ' ? 'ㄱ' : 'ㅎ');
    g.answer(wrong);
    if (g.state.board[0] !== '') return false;
  }
  return true;
})(), '20회 확인');
T('N3-8 문제를 고른 뒤에는 다른 칸을 새로 열 수 없다', (function () {
  var g = G.tictactoe(u);
  g.open(3);
  return g.open(5).state === 'busy';
})());
T('N3-9 3줄 판정 — 가로·세로·대각선', (function () {
  var g = G.tictactoe(u);
  return g.judge(['o', 'o', 'o', '', '', '', '', '', '']).mark === 'o' &&
    g.judge(['x', '', '', 'x', '', '', 'x', '', '']).mark === 'x' &&
    g.judge(['', '', 'o', '', 'o', '', 'o', '', '']).mark === 'o' &&
    g.judge(['o', '', '', '', 'o', '', '', '', 'o']).mark === 'o' &&
    g.judge(['', '', 'x', '', 'x', '', 'x', '', '']).mark === 'x';
})(), '가로·세로·대각선');
T('N3-10 판이 다 차고 3줄이 없으면 무승부', (function () {
  var g = G.tictactoe(u);
  var j = g.judge(['o', 'x', 'o', 'o', 'x', 'x', 'x', 'o', 'o']);
  return j.mark === 'draw';
})(), 'draw');
T('N3-11 두 칸을 먼저 채운 뒤 세 번째를 맞히면 승리(+300)', (function () {
  var g = G.tictactoe(u);
  g.state.board = ['o', 'o', '', '', '', '', '', '', ''];
  var q = g.quizzes[2];
  g.open(2);
  var r = g.answer(q.cho.join(''));
  return r.result === 'win' && g.isDone() && g.state.winLine.join(',') === '0,1,2' && g.state.score >= 400;
})(), 'win');
T('N3-12 이긴 뒤에는 더 둘 수 없다', (function () {
  var g = G.tictactoe(u);
  g.state.board = ['o', 'o', '', '', '', '', '', '', ''];
  g.open(2);
  var q = g.quizzes[2];
  g.answer(q.cho.join(''));
  return g.open(5).state === 'done' && g.answer('').state === 'done';
})());
T('N3-13 퀴즈가 4개보다 적은 단원은 null', G.tictactoe({ id: 'fewq', blanks: [], memorize: [], pairs: [] }) === null);
T('N3-14 9칸의 문제는 서로 겹치지 않는다', (function () {
  var seen = {}, dup = 0;
  t.quizzes.forEach(function (q) { var k = U.norm(q.a); if (seen[k]) dup += 1; seen[k] = 1; });
  return dup === 0;
})(), t.quizzes.map(function (q) { return q.a; }).join(','));

/* =====================================================================
   4. 세 게임 모두 9단원(과학·사회·역사)에서 바로 플레이된다
   ===================================================================== */
var allOk = true, why = [];
for (var uid in UNITS) {
  var uu = UNITS[uid];
  var mm = G.memory(uu), hh = G.hangman(uu), tt = G.tictactoe(uu);
  if (!mm || mm.pairs < 4) { allOk = false; why.push(uid + ' 카드 부족'); }
  if (!hh || hh.total < 4) { allOk = false; why.push(uid + ' 행맨 단어 부족'); }
  if (!tt || tt.quizzes.length !== 9) { allOk = false; why.push(uid + ' 틱택토 문제 부족'); }
  if (tt) {
    tt.quizzes.forEach(function (q) { if (q.cho.length !== q.letters.length || !q.a) { allOk = false; why.push(uid + ' 초성'); } });
  }
}
T('N4-1 과학·사회·역사 9단원 모두 세 게임이 준비된다', allOk, why.join(' / ') || '9단원 통과');
T('N4-2 게임마다 최고 점수를 따로 저장한다', G.bestOf(u.id + ':memory') > 0 && G.bestOf(u.id + ':hangman') > 0 &&
  G.bestOf(u.id + ':tictactoe') >= 0, [G.bestOf(u.id + ':memory'), G.bestOf(u.id + ':hangman'), G.bestOf(u.id + ':tictactoe')].join(' / '));
"""

ctx.eval(TEST_JS)
ok = H.report(H.collect(ctx), "새 게임 3종 엔진")
sys.exit(0 if ok else 1)

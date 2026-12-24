# -*- coding: utf-8 -*-
"""🎮 게임 문항 출처 전수 검사 — 2026-12-24 사용자 지시.

"게임을 하면 배운(방금 학습한) 단원의 문제가 나와야 되는데 다른 단원의 게임 문제가 나온다.
 배운 단원의 문제들 안에서 게임 문제를 만들어야 된다."

전 단원(14개) × 열리는 게임 전부를 실제로 만들어 돌려(여러 번), 게임에 나오는
**모든 문항·정답·단어·짝**이 그 단원 데이터에서만 나왔는지 확인한다.
다른 단원 데이터에서 끌어온 값이 하나라도 있으면 실패.
실행: python3 tests/test_game_unit_source_20261224.py
"""
import json
import sys

from harness import new_ctx

ctx = new_ctx()

JS = r"""
var U = window.KorUtil, G = window.KorGames, UNITS = window.KOR_UNITS;
var R = [];
function T(n, c, d) { R.push({ name: n, pass: !!c, detail: d === undefined ? '' : String(d) }); }

function addNorm(set, v) {
  if (v === undefined || v === null) return;
  var n = U.norm(String(v)); if (n) set[n] = 1;
  var s = U.norm(G.sprintAnswer(v)); if (s) set[s] = 1;
}
function answerSet(u) {
  var set = {};
  (u.blanks || []).forEach(function (b) { addNorm(set, b.answer); });
  (u.memorize || []).forEach(function (m) { addNorm(set, m.a); });
  (u.ox || []).forEach(function (o) { if (o && o.fix) addNorm(set, o.fix.answer); });
  (u.pairs || []).forEach(function (p) { if (p) addNorm(set, p.a); });
  (u.concepts || []).forEach(function (c) { (c.terms || []).forEach(function (t) { addNorm(set, t.t); }); });
  (u.mc || []).forEach(function (m) {
    if (!m) return;
    if (m.choices && m.choices[m.answerIndex] !== undefined) addNorm(set, m.choices[m.answerIndex]);
    if (m.twin && m.twin.choices && m.twin.choices[m.twin.answerIndex] !== undefined) addNorm(set, m.twin.choices[m.twin.answerIndex]);
    ['hint1', 'hint2', 'whatIf', 'recall'].forEach(function (hk) {
      var h = m[hk];
      if (h && h.options && h.options[h.answer] !== undefined) addNorm(set, h.options[h.answer]);
    });
  });
  return set;
}
function pairSet(u) {
  var set = {};
  (u.pairs || []).forEach(function (p) { if (p) { addNorm(set, p.a); addNorm(set, p.b); } });
  return set;
}
function textBlob(u) {
  var out = [];
  function add(s) { if (s !== undefined && s !== null) out.push(String(s)); }
  (u.blanks || []).forEach(function (b) { add(b.text); add(b.answer); add(b.sol); add(b.tip); (b.choices || []).forEach(add); });
  (u.ox || []).forEach(function (o) { add(o.text); if (o.fix) { add(o.fix.text); add(o.fix.answer); (o.fix.choices || []).forEach(add); } });
  (u.memorize || []).forEach(function (m) { add(m.q); add(m.a); add(m.tip); });
  (u.pairs || []).forEach(function (p) { add(p.a); add(p.b); });
  (u.concepts || []).forEach(function (c) {
    add(c.h); add(c.b); add(c.tip);
    (c.terms || []).forEach(function (t) { add(t.t); add(t.mean); add(t.hanja); });
  });
  (u.mc || []).forEach(function (m) {
    if (!m) return;
    add(m.stem); add(m.sol); add(m.tip); (m.choices || []).forEach(add);
    if (m.twin) { add(m.twin.stem); (m.twin.choices || []).forEach(add); }
    ['hint1', 'hint2', 'whatIf', 'recall'].forEach(function (hk) { var h = m[hk]; if (h) { add(h.q); (h.options || []).forEach(add); } });
  });
  (u.essay || []).forEach(function (e) { add(e.prompt); add(e.model); (e.conditions || []).forEach(add); });
  return U.norm(out.join(' '));
}
/* 문항 지문이 이 단원 글에서 나온 것인지 — 게임은 지문을 짧게 자르며 '…'·'@@'를 붙인다 */
function textIn(blob, s) {
  var raw = U.norm(String(s || ''));
  if (!raw) return true;
  if (blob.indexOf(raw) >= 0) return true;
  var parts = raw.split(/…|@@/).map(function (x) { return x.trim(); }).filter(function (x) { return x.length >= 2; });
  if (!parts.length) return true;
  return parts.every(function (p) { return blob.indexOf(p) >= 0; });
}
function normOf(s) { return U.norm(String(s === undefined || s === null ? '' : s)); }

var unitIds = Object.keys(UNITS);
T('전 단원 수', unitIds.length === 14, unitIds.length);

unitIds.forEach(function (uid) {
  var u = UNITS[uid];
  var ans = answerSet(u), pairs = pairSet(u), blob = textBlob(u);
  var games = G.gamesFor(u);
  T(uid + ' — 게임 메뉴(열리는 게임 목록) 비어 있지 않음', games.length > 0, games.join(','));

  /* ── 1) 틱택토: 문제 풀 ── */
  var pool = G.tttPool(u);
  T(uid + ' 틱택토 — 문제 풀 9칸 이상(그 단원 자료만)', pool.length >= 9, pool.length);
  var badA = [], badQ = [], badF = [], ansSeen = {}, dup = 0;
  pool.forEach(function (q) {
    var k = normOf(q.a);
    if (!ans[k]) badA.push(q.a);
    if (!textIn(blob, q.q)) badQ.push(q.q);
    if (q.from) badF.push(q.from);
    if (ansSeen[k]) dup += 1; ansSeen[k] = 1;
  });
  T(uid + ' 틱택토 — 정답이 모두 이 단원 자료', badA.length === 0, badA.slice(0, 3).join(' / '));
  T(uid + ' 틱택토 — 문제 지문이 모두 이 단원 글', badQ.length === 0, badQ.slice(0, 2).join(' / '));
  T(uid + ' 틱택토 — 다른 단원 표시(from) 없음', badF.length === 0, badF.slice(0, 2).join(' / '));
  T(uid + ' 틱택토 — 정답 중복 없음', dup === 0, dup);

  /* ── 2) 게임을 여러 번 만들어, 실제로 나오는 문항을 모은다 ── */
  var round = 0;
  function runGames() {
    // ⚡ 암기 스피드 — 덱을 끝까지 돌려 이어 붙는 문항까지
    var g = G.sprint(u);
    if (g) {
      var guard = 0;
      while (guard++ < 60) { g.next(); if (g.state.idx >= 40) break; }
      g.state.items.forEach(function (it) {
        var k = normOf(it.a);
        if (!ans[k]) badA.push('sprint:' + it.a);
        if (!textIn(blob, it.q)) badQ.push('sprint:' + it.q);
      });
    }
    // 🎈 풍선 — 전체 문항 풀
    var bq = G.balloonQuestions(u);
    bq.forEach(function (it) {
      var k = normOf(it.a);
      if (!ans[k]) badA.push('balloon:' + it.a);
      if (!textIn(blob, it.q)) badQ.push('balloon:' + it.q);
    });
    G.balloon(u);   // 엔진 생성 확인
    // 🔗 짝짓기 — 판마다 쓰는 쌍
    var m = G.match(u);
    if (m) m.state.pool.forEach(function (p) {
      if (!pairs[normOf(p.q)] || !pairs[normOf(p.k)]) badA.push('match:' + p.q + '/' + p.k);
    });
    // 🃏 카드 뒤집기 — 세트를 새로 만들며 쓰는 쌍
    var mem = G.memory(u);
    if (mem) {
      function chkSets() { mem.state.sets.forEach(function (s) { (s.list || []).forEach(function (p) {
        if (!pairs[normOf(p.a)] || !pairs[normOf(p.b)]) badA.push('memory:' + p.a + '/' + p.b);
      }); }); }
      chkSets();
      for (var s = 0; s < 8; s++) {
        mem.beginPlay();
        var mguard = 0;
        while (mguard++ < 40) {
          var cs = mem.state.cards, pa = -1, pb = -1;
          for (var i = 0; i < cs.length && pa < 0; i++) {
            if (cs[i].matched) continue;
            for (var j = i + 1; j < cs.length; j++) if (!cs[j].matched && cs[j].pid === cs[i].pid && cs[j].side !== cs[i].side) { pa = i; pb = j; break; }
          }
          if (pa < 0) break;
          mem.flip(pa);
          var fr = mem.flip(pb);
          if (fr && fr.state === 'set') break;
        }
        chkSets();
      }
    }
    // 🍪 간식 — 단어 덱을 끝까지 돌려 이어 붙는 단어까지
    var h = G.hangman(u);
    if (h) {
      var hg = 0;
      while (hg++ < 50) { h.state.pending = 'solved'; h.next(); if (h.state.idx >= 30) break; }
      h.state.words.forEach(function (w) {
        if (!ans[normOf(w.word)]) badA.push('hangman:' + w.word);
      });
    }
    // ⭕ 틱택토 — 판을 실제로 이어 가며 회차 안 문항 확인
    var tt = G.tictactoe(u);
    if (tt) {
      for (var b = 0; b < 6 && !tt.isDone(); b++) {
        var qs = tt.state.quizzes, seenBoard = {};
        qs.forEach(function (q) {
          var k = normOf(q.a);
          if (!ans[k]) badA.push('ttt:' + q.a);
          if (!textIn(blob, q.q)) badQ.push('ttt:' + q.q);
          if (q.from) badF.push(q.from);
          if (seenBoard[k]) badA.push('ttt-board-dup:' + q.a);
          seenBoard[k] = 1;
        });
        for (var c = 0; c < 9; c++) {
          if (tt.state.board[c]) continue;
          var o = tt.open(c); if (!o || o.state !== 'quiz') break;
          tt.answer('ㄱㄱㄱ');
        }
        if (tt.state.phase !== 'between' && tt.state.phase !== 'roundEnd') break;
        tt.nextBoard();
      }
    }
    // 📜 연표 — 자료가 있으면 사건이 이 단원 연표인지
    var tl = G.timeline(u);
    if (tl) {
      var evs = {};
      (u.timeline || []).forEach(function (t) { evs[normOf(t.event)] = 1; });
      tl.state.items.forEach(function (it) { if (!evs[normOf(it.event)]) badA.push('timeline:' + it.event); });
    }
  }
  for (round = 0; round < 5; round++) runGames();

  T(uid + ' 전 게임 — 정답·단어가 모두 이 단원 자료에서만', badA.length === 0, badA.slice(0, 4).join(' / '));
  T(uid + ' 전 게임 — 문제 지문이 모두 이 단원 글에서만', badQ.length === 0, badQ.slice(0, 3).join(' / '));
  T(uid + ' 전 게임 — 다른 단원 표시(from) 없음', badF.length === 0, badF.slice(0, 3).join(' / '));
});

/* ── 3) 다른 단원으로 채워졌는지 직접 대조: 각 단원 정답 집합이 다른 단원과 섞이지 않는지 확인 ──
   (단원마다 고유한 답만 골라, 그 답이 다른 단원의 게임에서 나오면 실패) */
var uniqAns = {};
unitIds.forEach(function (uid) {
  var mine = answerSet(UNITS[uid]);
  Object.keys(mine).forEach(function (k) {
    if (k.length < 2) return;
    var owners = [];
    unitIds.forEach(function (v) { if (answerSet(UNITS[v])[k]) owners.push(v); });
    if (owners.length === 1) uniqAns[k] = uid;
  });
});
var cross = 0, samples = [];
unitIds.forEach(function (uid) {
  var pool = G.tttPool(UNITS[uid]);
  pool.forEach(function (q) {
    var k = normOf(q.a);
    if (uniqAns[k] && uniqAns[k] !== uid) { cross += 1; if (samples.length < 5) samples.push(uid + '←' + q.a + '(' + uniqAns[k] + ')'); }
  });
});
T('틱택토 — 다른 단원에만 있는 고유 정답 0개', cross === 0, samples.join(' / '));

/* ── 4) 게임 목록 = 실제로 만들 수 있는 게임 (자료 부족한 게임은 메뉴에서 빠진다) ── */
var badList = [];
unitIds.forEach(function (uid) {
  var u = UNITS[uid];
  var list = G.gamesFor(u);
  G.registry.forEach(function (m) {
    var g = null; try { g = m.build(u); } catch (e) { g = null; }
    if (!!g !== (list.indexOf(m.type) >= 0)) badList.push(uid + ':' + m.type);
  });
});
T('메뉴 목록 = 실제로 열리는 게임만', badList.length === 0, badList.slice(0, 6).join(', '));

return R;
"""

results = json.loads(ctx.eval("JSON.stringify((function(){" + JS + "})())"))
fails = []
for r in results:
    if not r["pass"]:
        fails.append(r["name"])
print("PASS %d / %d" % (len(results) - len(fails), len(results)))
for r in results:
    if not r["pass"]:
        print("FAIL %s — %s" % (r["name"], r["detail"][:300]))
print("\n게임 문항 출처 전수 검사: %d/%d 통과" % (len(results) - len(fails), len(results)))
sys.exit(1 if fails else 0)

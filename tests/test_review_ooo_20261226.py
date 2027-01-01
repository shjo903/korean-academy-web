# -*- coding: utf-8 -*-
"""🔁 국어끝판왕 누적오답 — 2026-12-26 원장님 새 원칙 (#127106·#127120·#127143·#127153) 검증
  · 수업 차시(sessionNo) 반복 — 다음 차시 → 다다음 차시 · 같은 차시 중복 없음
  · 연속 O 3번(OOO) 클리어 · OOX 면 streak 0
  · 순환 로테이션 — main → twin1 → twin2 → twin3 → main · O·X 상관없이 늘 다음 칸
  · 마무리 오답 테스트 — 오늘 틀린 문항 최대 10 · 10개 넘으면 많이 틀린 순 상위 10
  · 구버전(1·3·7·14일) 큐 마이그레이션 · 이전 학기 보관 유지 · 화면 문구

실행: python3 tests/test_review_ooo_20261226.py
"""
import re

def _ver(src, name):
    mm = re.search(re.escape(name) + r'\?v=([0-9a-z]+)', src)
    return mm.group(1) if mm else ''
def _ver_ge(src, name, minv):
    v = _ver(src, name)
    return bool(v) and v >= minv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness as H  # noqa: E402

APP = H.APP
fails = []
total = [0]


def ok(name, cond, extra=""):
    total[0] += 1
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


ctx = H.new_ctx()
H.load(ctx, "js/review.js")


def J(js):
    return H.json_eval(ctx, "return (" + js + ");")


E = ctx.eval

ok("0 KorReview 로드", E("typeof window.KorReview") == "object")
ok("0b 상수 — CLEAR_STREAK 3 · MAX_FINAL 10 · LIMIT 0",
   J("[window.KorReview.CLEAR_STREAK, window.KorReview.MAX_FINAL, window.KorReview.LIMIT]") == [3, 10, 0])

# ---------- 1. 원장님 예시: 본문제만 틀리고 쌍1은 맞음 ----------
r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  /* 본문제 X → 쌍1 O (수업 중, 쌍둥이 2개인 문항: main·twin1·twin2) */
  R.observe(st, {unitId:'u', itemId:'q1', kind:'mc', term:'중2-1', ok:false, slot:'main', twins:2, sessionNo:S});
  R.observe(st, {unitId:'u', itemId:'q1', kind:'mc', term:'중2-1', ok:true, slot:'twin1', twins:2, sessionNo:S});
  var it = st.items['u|mc|q1'];
  var pick = R.finalPick(st, [{unitId:'u', kind:'mc', itemId:'q1', term:'중2-1'}]);
  var beforeFinal = { nextSlot: it.nextSlot, streak: it.streak, wrongs: it.wrongs };
  /* 오늘 마무리 오답 — 쌍2 출제 → 맞힘 */
  R.answer(st, {unitId:'u', itemId:'q1', kind:'mc', term:'중2-1', ok:true, slot:'twin2', twins:2, sessionNo:S}, {final:true});
  var afterFinal = { nextSlot: it.nextSlot, streak: it.streak, nextSessionNo: it.nextSessionNo - S };
  /* 다음 차시 시작 누적오답 — 쌍2까지면 본문제로 돌아옴 */
  var dueNext = R.due(st, {studentStage:'중2-1', keepPrev:false, sessionNo:S+1});
  var due3 = R.due(st, {studentStage:'중2-1', keepPrev:false, sessionNo:S+3});
  return { beforeFinal: beforeFinal, pickSlot: pick.length === 1 ? pick[0].slot : '', afterFinal: afterFinal,
           dueNext: dueNext.length, due3: due3.length, dueSlot: due3.length ? due3[0].slot : '' };
})()""")
ok("1a 본문제 X · 쌍1 O → 다음 순환 슬롯은 쌍2", r["beforeFinal"]["nextSlot"] == "twin2", r)
ok("1b streak — 쌍1 O 가 1", r["beforeFinal"]["streak"] == 1, r)
ok("1c 오늘 마무리 오답은 쌍2 출제", r["pickSlot"] == "twin2", r)
ok("1d 마무리에서 쌍2 O → streak 2 · 다음 칸 본문제로 · 간격은 다음 차시(+1) (1·2·3)", r["afterFinal"]["nextSlot"] == "main" and r["afterFinal"]["streak"] == 2 and r["afterFinal"]["nextSessionNo"] == 1, r)
ok("1e T+1 에 본문제 출제 (쌍2까지 · 1·2·3차시)", r["dueNext"] == 1 and r["due3"] == 1 and r["dueSlot"] == "main", r)

r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  /* 쌍둥이 3개인 문항: 본문제 X · 쌍1 O · 쌍2 O → 마무리 쌍3 → 다음 차시 본문제 */
  R.observe(st, {unitId:'u', itemId:'q3', kind:'mc', term:'중2-1', ok:false, slot:'main', twins:3, sessionNo:S});
  R.observe(st, {unitId:'u', itemId:'q3', kind:'mc', term:'중2-1', ok:true, slot:'twin1', twins:3, sessionNo:S});
  R.observe(st, {unitId:'u', itemId:'q3', kind:'mc', term:'중2-1', ok:true, slot:'twin2', twins:3, sessionNo:S});
  var it = st.items['u|mc|q3'];
  var pick = R.finalPick(st, [{unitId:'u', kind:'mc', itemId:'q3'}]);
  R.answer(st, {unitId:'u', itemId:'q3', kind:'mc', term:'중2-1', ok:false, slot:'twin3', twins:3, sessionNo:S}, {final:true});
  var after = { nextSlot: it.nextSlot, streak: it.streak, wrongs: it.wrongs };
  R.answer(st, {unitId:'u', itemId:'q3', kind:'mc', term:'중2-1', ok:true, slot:after.nextSlot, twins:3, sessionNo:S+1}, {final:false});
  var cleared = it.status;
  return { pickSlot: pick[0] && pick[0].slot, after: after, nextAfter: it.nextSlot, cleared: cleared, s: it.streak };
})()""")
ok("1f 쌍둥이 3개 — 본문제 X·쌍1 O·쌍2 O → 마무리 쌍3 (X 이면 streak 0)", r["pickSlot"] == "twin3" and r["after"]["streak"] == 0 and r["after"]["wrongs"] == 2, r)
ok("1g 쌍3 X → streak 0 리셋 · 다음 칸은 본문제", r["after"]["streak"] == 0 and r["after"]["nextSlot"] == "main", r)
ok("1h 쌍3까지면 다음 오답출제는 본문제로 돌아옴", r["nextAfter"] == "twin1" and r["s"] == 1 and r["cleared"] == "queued", r)

# ---------- 2. 항상 다음 칸 (X 여도 제자리 금지) ----------
r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  R.observe(st, {unitId:'u', itemId:'qx', kind:'mc', term:'중2-1', ok:false, slot:'main', twins:2, sessionNo:S});
  var it = st.items['u|mc|qx'];
  var slots = [];
  for (var n = 1; n <= 6; n++) {
    var sl = it.nextSlot;
    R.answer(st, {unitId:'u', itemId:'qx', kind:'mc', term:'중2-1', ok:false, slot:sl, twins:2, sessionNo:S+n}, {final:false});
    slots.push(sl);
  }
  return { slots: slots, next: it.nextSlot, streak: it.streak, wrongs: it.wrongs, status: it.status };
})()""")
ok("2a 틀려도 늘 다음 순환 슬롯 (main→twin1→twin2→main…)", r["slots"] == ["twin1", "twin2", "main", "twin1", "twin2", "main"], r)
ok("2b 연속 X — streak 0 유지 · 오답 횟수 누적(처음 1 + 6)", r["streak"] == 0 and r["wrongs"] == 7 and r["status"] == "queued", r)

# ---------- 3. 같은 차시 중복 출제 금지 · 국어 전체 1·2·3차시 (T+1 → T+2 → T+3) ----------
r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  R.observe(st, {unitId:'u', itemId:'qb', kind:'blank', term:'중2-1', ok:false, sessionNo:S});
  var dueS = R.due(st, {sessionNo:S}).length;
  var dueS1 = R.due(st, {sessionNo:S+1}).length;
  R.answer(st, {unitId:'u', itemId:'qb', kind:'blank', term:'중2-1', ok:true, slot:'main', sessionNo:S+1});
  var againS1 = R.due(st, {sessionNo:S+1}).length;      /* 같은 차시 두 번째는 없음 */
  var dueS2 = R.due(st, {sessionNo:S+2}).length;        /* T+2 에 또 */
  R.answer(st, {unitId:'u', itemId:'qb', kind:'blank', term:'중2-1', ok:true, slot:'main', sessionNo:S+2});
  var dueS3 = R.due(st, {sessionNo:S+3}).length;        /* T+3 — 세 번째 O 자리 */
  R.answer(st, {unitId:'u', itemId:'qb', kind:'blank', term:'중2-1', ok:true, slot:'main', sessionNo:S+3});
  var dueS4 = R.due(st, {sessionNo:S+4}).length;
  return { dueS: dueS, dueS1: dueS1, againS1: againS1, dueS2: dueS2, dueS3: dueS3, dueS4: dueS4,
           status: st.items['u|blank|qb'].status, streak: st.items['u|blank|qb'].streak };
})()""")
ok("3a 오답 차시에는 안 내고 다음 차시부터", r["dueS"] == 0 and r["dueS1"] == 1, r)
ok("3b 같은 차시 중복 출제 없음", r["againS1"] == 0, r)
ok("3c 1·2·3차시 — T+1 다음 매 차시인 T+2 에 출제", r["dueS2"] == 1, r)
ok("3d T+3 에 세 번째 O 자리", r["dueS3"] == 1, r)
ok("3e T+3 세 번째 O → 클리어 · 다음 차시 목록에서 빠짐", r["dueS4"] == 0 and r["status"] == "cleared" and r["streak"] == 3, r)

# ---------- 4. 본문제·쌍둥이 섞어 연속 OOO ----------
r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  R.observe(st, {unitId:'u', itemId:'qm', kind:'mc', term:'중2-1', ok:false, slot:'main', twins:2, sessionNo:S});
  var it = st.items['u|mc|qm'];
  var seq = [], out = [];
  [['twin1', true], ['twin2', true], ['main', true]].forEach(function(x, n){
    R.answer(st, {unitId:'u', itemId:'qm', kind:'mc', term:'중2-1', ok:x[1], slot:x[0], twins:2, sessionNo:S+1+n});
    seq.push(x[0]); out.push([it.streak, it.status]);
  });
  return { seq: seq, out: out };
})()""")
ok("4 본문제·쌍1·쌍2 섞어도 O 세 번이면 클리어", r["out"] == [[1, "queued"], [2, "queued"], [3, "cleared"]], r)

# ---------- 5. OOX → 다시 OOO ----------
r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  R.observe(st, {unitId:'u', itemId:'qo', kind:'mc', term:'중2-1', ok:false, slot:'main', twins:1, sessionNo:S});
  var it = st.items['u|mc|qo'];
  var log = [];
  [true, true, false, true, true, true].forEach(function(v, n){
    R.answer(st, {unitId:'u', itemId:'qo', kind:'mc', term:'중2-1', ok:v, slot:it.nextSlot, twins:1, sessionNo:S+1+n});
    log.push([it.streak, it.status]);
  });
  return log;
})()""")
ok("5 O→O→X 면 다시 O→O→O (마지막에 클리어)", r == [[1, "queued"], [2, "queued"], [0, "queued"], [1, "queued"], [2, "queued"], [3, "cleared"]], r)

# ---------- 6. 마무리 오답 테스트 MAX 10 · 많이 틀린 순 ----------
r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  var ws = [];
  for (var i = 0; i < 15; i++) {
    var times = (i % 5) + 1;                  /* 1~5번 틀림 */
    for (var t = 0; t < times; t++) R.observe(st, {unitId:'u', itemId:'w'+i, kind:'blank', term:'중2-1', ok:false, sessionNo:S});
    ws.push({unitId:'u', kind:'blank', itemId:'w'+i, term:'중2-1'});
  }
  var pick = R.finalPick(st, ws);
  return { n: pick.length, wrongs: pick.map(function(x){ return x.wrongs; }),
           ids: pick.map(function(x){ return x.itemId; }), slots: pick.map(function(x){ return x.slot; }) };
})()""")
ok("6a 10개 넘으면 최대 10문제만", r["n"] == 10, r["n"])
ok("6b 많이 틀린 순 내림차순", r["wrongs"] == sorted(r["wrongs"], reverse=True) and r["wrongs"][0] == 5 and r["wrongs"][-1] == 2, r["wrongs"])
ok("6c 같은 오답 횟수는 먼저 틀린 순서", r["ids"][:5] == ["w4", "w9", "w14", "w3", "w8"], r["ids"])
ok("6d 출제 칸은 다음 순환 슬롯", all(s == "main" for s in r["slots"]), r["slots"])

r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  var ws = [];
  for (var i = 0; i < 4; i++) { R.observe(st, {unitId:'u', itemId:'k'+i, kind:'ox', term:'중2-1', ok:false, sessionNo:S}); ws.push({unitId:'u', kind:'ox', itemId:'k'+i}); }
  var p4 = R.finalPick(st, ws).length;
  var p0 = R.finalPick(st, []).length;
  return { p4: p4, p0: p0 };
})()""")
ok("6e 1~10개면 전부 · 0개(올백)면 패스(빈 배열)", r["p4"] == 4 and r["p0"] == 0, r)

r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  /* 한 문항의 원문제+쌍둥이 오답이 함께 쌓이면 한 문제로 묶여 합산 */
  R.observe(st, {unitId:'u', itemId:'big', kind:'mc', term:'중2-1', ok:false, slot:'main', twins:2, sessionNo:S});
  R.observe(st, {unitId:'u', itemId:'big', kind:'mc', term:'중2-1', ok:false, slot:'twin1', twins:2, sessionNo:S});
  R.observe(st, {unitId:'u', itemId:'big', kind:'mc', term:'중2-1', ok:false, slot:'twin2', twins:2, sessionNo:S});
  for (var i = 0; i < 11; i++) R.observe(st, {unitId:'u', itemId:'s'+i, kind:'blank', term:'중2-1', ok:false, sessionNo:S});
  var ws = [{unitId:'u', kind:'mc', itemId:'big'}].concat(Array.from({length:11}, function(_, i){ return {unitId:'u', kind:'blank', itemId:'s'+i}; }));
  var pick = R.finalPick(st, ws);
  return { n: pick.length, top: pick[0].itemId, topW: pick[0].wrongs, topSlot: pick[0].slot };
})()""")
ok("6f 원문제·쌍둥이 오답 합산이 가장 많은 문항이 첫 번째", r["n"] == 10 and r["top"] == "big" and r["topW"] == 3, r)
ok("6g 그 문항의 다음 칸은 쌍1 (본→쌍1→쌍2 X 뒤)", r["topSlot"] == "main", r["topSlot"])

# ---------- 7. 구버전(1·3·7·14일) 큐 마이그레이션 ----------
r = J("""(function(){
  var R = window.KorReview, S = R.sessionOf();
  var oldMs = Date.now() - 2 * 86400000;
  var legacy = { v: 1, seeded: true, lastStartDay: '2026-12-01', updatedAt: new Date().toISOString(), items: {
    'u|mc|old1': { unitId:'u', itemId:'old1', kind:'mc', term:'중2-1', title:'t', step:2, wrongs:3, asks:4, status:'queued',
                   createdAt:new Date(oldMs).toISOString(), lastAt:new Date(oldMs).toISOString(), dueAt:new Date(oldMs).toISOString(), lastOk:false },
    'u|blank|old2': { unitId:'u', itemId:'old2', kind:'blank', term:'중2-1', title:'t', step:0, wrongs:1, asks:1, status:'queued',
                   createdAt:new Date().toISOString(), lastAt:new Date().toISOString(), dueAt:new Date(Date.now()+5*86400000).toISOString(), lastOk:false },
    'u|ox|old3': { unitId:'u', itemId:'old3', kind:'ox', term:'중2-1', title:'t', step:4, wrongs:2, asks:9, status:'cleared',
                   createdAt:new Date().toISOString(), dueAt:null }
  }};
  var st = R.norm(legacy);
  var a = st.items['u|mc|old1'], b = st.items['u|blank|old2'], c = st.items['u|ox|old3'];
  return { v: st.v, lastStartSession: st.lastStartSession, s1: a.streak, slot1: a.nextSlot, cyc1: a.cycle, ns1: a.nextSessionNo <= S,
           s2: b.streak, ns2: b.nextSessionNo, due: R.due(st, {studentStage:'중2-1', keepPrev:false}).map(function(x){ return x.itemId; }),
           cStat: c.status, cNs: c.nextSessionNo };
})()""")
ok("7a 구버전 v1 → v2 로 옮겨진다", r["v"] == 2 and r["lastStartSession"] != None, r)
ok("7b step → streak 로 안전 이관 (step 2 → streak 2)", r["s1"] == 2, r)
ok("7c cycle·nextSlot 채워짐 (mc → main·twin1)", r["cyc1"] == ["main", "twin1"] and r["slot1"] == "main", r)
ok("7d 구 dueAt(과거) → 지금 차시 이하라 복습 대상", r["ns1"] is True, r)
ok("7e 구 dueAt(미래 +5일) → 그 날 차시부터", r["ns2"] == J("window.KorReview.sessionOf()") + 5, r["ns2"])
ok("7f 복습 대상은 old1 만", r["due"] == ["old1"], r["due"])
ok("7g 클리어 문항은 그대로 클리어", r["cStat"] == "cleared" and r["cNs"] is None, r)

# ---------- 8. 실제 단원 데이터 — 쌍둥이 수 · 슬롯 문제 · 이벤트 ----------
r = J("""(function(){
  var R = window.KorReview, out = {mcNoTwin: 0, mc: 0, other: 0, bad: []};
  Object.keys(window.KOR_UNITS).forEach(function(id){
    var u = window.KOR_UNITS[id];
    (u.mc || []).forEach(function(m){
      out.mc += 1;
      var n = R.twinsOf(m);
      if (!n) out.mcNoTwin += 1;
      var cy = R.cycleFromTwins(n);
      if (cy[0] !== 'main' || cy.length !== n + 1) out.bad.push(id + '/' + m.id);
      var pres = R.slotQuestion(m, 'mc', 'twin1');
      if (!pres || pres.slot !== 'twin1' || pres.item.stem !== m.twin.stem || pres.kind !== 'mc') out.bad.push('twin:' + id + '/' + m.id);
    });
    ['blanks', 'ox', 'essay'].forEach(function(l){
      (u[l] || []).forEach(function(x){ out.other += 1; if (R.twinsOf(x) !== 0) out.bad.push('other:' + id); });
    });
  });
  return out;
})()""")
ok("8a 국어 mc 전 문항에 쌍둥이 있음", r["mc"] >= 80 and r["mcNoTwin"] == 0, r)
ok("8b 쌍둥이 1 슬롯은 실제 쌍둥이 문제", not r["bad"], r["bad"][:3])
ok("8c 빈칸·OX·서술형은 쌍둥이 없음(순환은 본문제)", r["other"] > 0, r["other"])

r = J("""(function(){
  var R = window.KorReview;
  var u = window.KOR_UNITS['mid-bs-2-1'], m = (u.mc || [])[0];
  var e1 = R.eventRef(u, {kind:'mc', item_id:m.id}), e2 = R.eventRef(u, {kind:'twin', item_id:m.id + '-twin'});
  var e3 = R.eventRef(u, {kind:'step3', item_id:m.id}), e4 = R.eventRef(u, {kind:'twin', item_id:'nope-twin'});
  var b = (u.blanks || [])[0];
  var e5 = R.eventRef(u, {kind:'blank', item_id:b.id});
  return { e1: e1 && [e1.kind, e1.itemId, e1.slot], e2: e2 && [e2.kind, e2.itemId, e2.slot],
           e3: e3, e4: e4, e5: e5 && [e5.kind, e5.itemId, e5.slot], m: m.id, b: b.id };
})()""")
ok("8d 본문제 mc 이벤트 → main 슬롯", r["e1"] == ["mc", r["m"], "main"], r)
ok("8e 쌍둥이 이벤트(-twin) → 같은 문항의 twin1 슬롯", r["e2"] == ["mc", r["m"], "twin1"], r)
ok("8f 되풀이 단계(step3)는 큐 문항이 아니다", r["e3"] is None, r)
ok("8g 없는 쌍둥이 이벤트는 버린다", r["e4"] is None, r)
ok("8h 빈칸 이벤트 → main 슬롯", r["e5"] == ["blank", r["b"], "main"], r)

r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  var u = window.KOR_UNITS['mid-bs-2-1'], m = (u.mc || [])[0];
  var k = R.key('mid-bs-2-1', 'mc', m.id);
  st.items[k] = {unitId:'mid-bs-2-1', itemId:m.id, kind:'mc', term:'중2-1', status:'queued', streak:0, wrongs:1, nextSlot:'main', nextSessionNo:0};
  R.attachTwins(st, function(uid, kind, itemId){ var uu = window.KOR_UNITS[uid]; var it = R.itemOf(uu, kind, itemId); return it ? R.twinsOf(it) : null; });
  var it = st.items[k];
  return { cyc: it.cycle, twins: it.twins, slot: it.nextSlot };
})()""")
ok("8i attachTwins — 데이터의 쌍둥이 수로 cycle 을 맞춘다", r["cyc"] == ["main", "twin1"] and r["twins"] == 1, r)

# ---------- 9. 이전 학기 보관 유지 · seed ----------
r = J("""(function(){
  var R = window.KorReview, S = R.sessionOf(), st = R.empty();
  R.observe(st, {unitId:'mid-bs-2-1', itemId:'z1', kind:'blank', term:'중2-1', ok:false, sessionNo:S});
  var n = R.due(st, {studentStage:'중2-2', keepPrev:false, sessionNo:S+1}).length;
  var y = R.due(st, {studentStage:'중2-2', keepPrev:true, sessionNo:S+1}).length;
  return { n: n, y: y, arch: R.archived(st, {studentStage:'중2-2', keepPrev:false}) };
})()""")
ok("9 이전 학기 오답은 보관(이어 풀기 켜면 함께 낸다)", r["n"] == 0 and r["y"] == 1 and r["arch"] == 1, r)

r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  R.seedFromAttempts(st, [
    {course_id:'mid-bs-2-1', item_id:'bs21-b01', kind:'blank', is_correct:false, created_at:'2026-11-01T10:00:00Z'},
    {course_id:'mid-bs-2-1', item_id:'bs21-q01-twin', kind:'twin', is_correct:false, created_at:'2026-11-01T10:00:00Z'}
  ], function(){ return '중2-1'; });
  var k = R.key('mid-bs-2-1', 'blank', 'bs21-b01');
  var it = st.items[k];
  return { n: Object.keys(st.items).length, streak: it.streak, slot: it.nextSlot, ns: it.nextSessionNo, due: R.due(st, {}).length };
})()""")
ok("9b 시드 — 쌍둥이 기록은 빼고, 새 모델 필드로 채운다", r["n"] == 1 and r["streak"] == 0 and r["slot"] == "main" and r["due"] == 1, r)

# ---------- 11. 누적오답 대상 ON/OFF (#127188) ----------
r = J("""(function(){
  var R = window.KorReview;
  return { none: R.targetsOf(null), saved: R.targetsOf({textbook:true}),
           cats: Object.keys(R.CAT_NAMES), names: R.CAT_NAMES,
           catBook: R.unitCat('mid-bs-2-1'), catCommon: R.unitCat('mid-grammar'), catHig: R.unitCat('hig-classic') };
})()""")
ok("11a 국어 기본값 — 누적오답 대상 전부 OFF", r["none"] == {"textbook": False, "common": False}, r["none"])
ok("11b 저장값이 있으면 그 값으로 (교과서 단원만 ON)", r["saved"] == {"textbook": True, "common": False}, r["saved"])
ok("11c 교재·유형 분류 — 교과서 단원 / 개념·유형 단원", r["catBook"] == "textbook" and r["catCommon"] == "common" and r["catHig"] == "common", r)
ok("11d 분류 이름", r["cats"] == ["textbook", "common"] and r["names"]["textbook"] == "교과서 단원" and r["names"]["common"] == "개념·유형 단원", r)

r = J("""(function(){
  var R = window.KorReview, S = R.sessionOf(), st = R.empty();
  R.observe(st, {unitId:'mid-bs-2-1', itemId:'bs21-b01', kind:'blank', term:'중2-1', ok:false, sessionNo:S});
  R.observe(st, {unitId:'mid-grammar', itemId:'mg-b01', kind:'blank', term:'중1', ok:false, sessionNo:S});
  var off = R.due(st, {sessionNo:S+1, targets:R.targetsOf(null)}).length;
  var tb = R.due(st, {sessionNo:S+1, targets:R.targetsOf({textbook:true})}).map(function(x){ return x.itemId; });
  var both = R.due(st, {sessionNo:S+1, targets:R.targetsOf({textbook:true, common:true})}).length;
  var fpOff = R.finalPick(st, [{unitId:'mid-grammar', kind:'blank', itemId:'mg-b01'}], {targets:R.targetsOf(null)}).length;
  var fpOn = R.finalPick(st, [{unitId:'mid-grammar', kind:'blank', itemId:'mg-b01'}], {targets:R.targetsOf({common:true})}).length;
  var fpTb = R.finalPick(st, [{unitId:'mid-bs-2-1', kind:'blank', itemId:'bs21-b01'}], {targets:R.targetsOf({textbook:true})}).length;
  return { off: off, tb: tb, both: both, fpOff: fpOff, fpOn: fpOn, fpTb: fpTb };
})()""")
ok("11e 대상 OFF 면 시작 복습에 내지 않는다", r["off"] == 0, r)
ok("11f 교과서 단원만 켜면 교과서 오답만 나온다", r["tb"] == ["bs21-b01"] and r["both"] == 2, r)
ok("11g 대상 OFF 면 마무리 오답 테스트에도 빼고 · 켜면 낸다", r["fpOff"] == 0 and r["fpOn"] == 1 and r["fpTb"] == 1, r)

# ---------- 10. 정적 — 코드·문구 ----------
idx = open(os.path.join(APP, "index.html"), encoding="utf-8").read()
adm = open(os.path.join(APP, "admin.html"), encoding="utf-8").read()
stu = open(os.path.join(APP, "js", "student.js"), encoding="utf-8").read()
rvj = open(os.path.join(APP, "js", "review.js"), encoding="utf-8").read()
ok("10a review.js — 새 규칙 상수·함수", all(x in rvj for x in ("CLEAR_STREAK = 3", "MAX_FINAL = 10", "function finalPick", "function sessionOf", "function eventRef", "function slotQuestion", "function attachTwins")))
ok("10b review.js — 멀티·빈칸완성 화면 지원", all(x in rvj for x in ("function multiHtml", "function fillHtml", "function cellMatch")))
ok("10c student.js — 차시 게이트·순환 반영", all(x in stu for x in ("lastStartSession", "RV.eventRef(unit, ev)", "RV.finalPick(reviewState, wrongToday, { max: RV.MAX_FINAL,", "RV.slotQuestion(it, ref.kind, slot)", "RV.attachTwins")))
ok("10d student.js — 마무리 테스트 다음 슬롯으로 다시", "rvQuestionFor({ unitId: it.unitId, kind: it.qkind || it.kind, itemId: it.itemId, term: it.term })" in stu)
ok("10e 옛 규칙 문구 제거", ("망각곡선" not in rvj) and ("망각곡선" not in stu) and ("하루 한 번" not in stu) and ("최대 20문항" not in adm))
ok("10f admin 안내 — 새 원칙", all(x in adm for x in ("다음 차시", "연속 O 3번(OOO)", "순환 로테이션", "최대 10문항")))
admjs = open(os.path.join(APP, "js", "admin.js"), encoding="utf-8").read()
ok("10h 원장 화면 누적오답 대상 토글 · 저장 연동", all(x in admjs for x in ("data-rvt", "reviewTargets", "R.targetsOf", "R.CAT_NAMES")))
ok("10i student.js — 누적오답 대상 설정 전달", all(x in stu for x in ("reviewTargets", "RV.targetsOf(set.reviewTargets)", "targets: reviewTargets")))
ok("10j admin.html — 국어 기본 OFF 안내", "국어 기본값은 모두 OFF" in adm and "누적오답 대상" in adm)
ok("10g 캐시버스터 — review.js·student.js·admin.js s123 이후 버전", (_ver_ge(idx, 'js/review.js', '20261227s123') and _ver_ge(idx, 'js/student.js', '20261227s123') and _ver_ge(adm, 'js/review.js', '20261227s123') and _ver_ge(adm, 'js/admin.js', '20261227s123')))
ok("10k 안내 문구 — 문제집·교과서 모두 1·2·3차시 · 옛 1·3·6 없음", ("1·2·3차시" in adm and "1·2·3차시" in stu) and ("1·3·6" not in adm and "1·3·6" not in stu and "1·3·6" not in rvj) and ("CAT_GAP" in admjs))

# ---------- 12. 차시 간격 (#127260 → 2026-12-27 통일) — 국어 전체 1·2·3차시 ----------
r = J("""(function(){
  var R = window.KorReview;
  return { wb: R.GAP_WORKBOOK, tb: R.GAP_TEXTBOOK, catGap: R.CAT_GAP,
           catW: R.unitCat('mid-grammar'), catT: R.unitCat('mid-bs-2-1'),
           gw: R.gapOf('common'), gt: R.gapOf('textbook'), gn: R.gapOf('') };
})()""")
ok("12a 간격 상수 — 문제집 [1,1,1] · 교과서 [1,1,1]", r["wb"] == [1, 1, 1] and r["tb"] == [1, 1, 1], r)
ok("12b 유형 분류 — 개념·유형=common / 교과서 단원=textbook", r["catW"] == "common" and r["catT"] == "textbook", r)
ok("12c gapOf — 국어 전체(개념·유형·교과서·미분류) 1·2·3 ([1,1,1])", r["gt"] == [1, 1, 1] and r["gw"] == [1, 1, 1] and r["gn"] == [1, 1, 1], r)
ok("12d CAT_GAP 문구 — 모두 1·2·3차시", r["catGap"] == {"textbook": "1·2·3차시", "common": "1·2·3차시"}, r["catGap"])

# 12e 개념·유형(문제집) 1·2·3 — 13 X → 14 O → 15 O → 16 O 통과
r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  R.observe(st, {unitId:'mid-grammar', itemId:'mg-w', kind:'blank', term:'중1', ok:false, sessionNo:13});
  var it = st.items['mid-grammar|blank|mg-w'];
  var out = { cat: it.cat };
  out.afterX = { next: it.nextSessionNo, s: it.streak };
  out.d13 = R.due(st, {sessionNo:13}).length; out.d14 = R.due(st, {sessionNo:14}).length;
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-w', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:14});
  out.afterO1 = { next: it.nextSessionNo, s: it.streak };
  out.d15 = R.due(st, {sessionNo:15}).length;
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-w', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:15});
  out.afterO2 = { next: it.nextSessionNo, s: it.streak };
  out.d16 = R.due(st, {sessionNo:16}).length;
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-w', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:16});
  out.afterO3 = { next: it.nextSessionNo, s: it.streak, status: it.status };
  out.d17 = R.due(st, {sessionNo:17}).length;
  return out;
})()""")
ok("12e 개념·유형(문제집) 13 X → 14 출제", r["cat"] == "common" and r["afterX"]["next"] == 14 and r["d13"] == 0 and r["d14"] == 1, r)
ok("12f 14 O → 다음 차시 15 (1·2·3)", r["afterO1"]["s"] == 1 and r["afterO1"]["next"] == 15 and r["d15"] == 1, r)
ok("12g 15 O → 다음 차시 16 (1·2·3)", r["afterO2"]["s"] == 2 and r["afterO2"]["next"] == 16 and r["d16"] == 1, r)
ok("12h 16 O → 통과(클리어) · 다음 차시 없음", r["afterO3"]["s"] == 3 and r["afterO3"]["status"] == "cleared" and r["d17"] == 0, r)

# 12i 중간 X 리셋 — 13 X → 14 O → 15 O → 16 X → 17 O → 18 O → 19 O 통과
r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  R.observe(st, {unitId:'mid-grammar', itemId:'mg-x', kind:'blank', term:'중1', ok:false, sessionNo:13});
  var it = st.items['mid-grammar|blank|mg-x'];
  var path = [];
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-x', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:14});
  path.push([14, it.streak, it.nextSessionNo]);
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-x', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:15});
  path.push([15, it.streak, it.nextSessionNo]);
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-x', kind:'blank', term:'중1', ok:false, slot:it.nextSlot, sessionNo:16});
  path.push([16, it.streak, it.nextSessionNo]);
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-x', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:17});
  path.push([17, it.streak, it.nextSessionNo]);
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-x', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:18});
  path.push([18, it.streak, it.nextSessionNo]);
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-x', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:19});
  path.push([19, it.streak, it.nextSessionNo]);
  return { path: path, status: it.status, wrongs: it.wrongs };
})()""")
ok("12i 중간 X → streak 0 · 16 X 다음 17 (처음 간격부터)", r["path"][:4] == [[14, 1, 15], [15, 2, 16], [16, 0, 17], [17, 1, 18]], r["path"])
ok("12j X 뒤 17 O → 18 O → 19 O · 19 에 통과", r["path"][4] == [18, 2, 19] and r["path"][5][1] == 3 and r["status"] == "cleared" and r["wrongs"] == 2, r)

# 12k 교과서 1·2·3차시 — 13 X → 14 O → 15 O → 16 O 통과
r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  R.observe(st, {unitId:'mid-bs-2-1', itemId:'bs21-b99', kind:'blank', term:'중2-1', ok:false, sessionNo:13});
  var it = st.items['mid-bs-2-1|blank|bs21-b99'];
  var out = { cat: it.cat, afterX: it.nextSessionNo };
  out.d14 = R.due(st, {sessionNo:14}).length;
  R.answer(st, {unitId:'mid-bs-2-1', itemId:'bs21-b99', kind:'blank', term:'중2-1', ok:true, slot:it.nextSlot, sessionNo:14});
  out.afterO1 = [it.streak, it.nextSessionNo]; out.d15 = R.due(st, {sessionNo:15}).length;
  R.answer(st, {unitId:'mid-bs-2-1', itemId:'bs21-b99', kind:'blank', term:'중2-1', ok:true, slot:it.nextSlot, sessionNo:15});
  out.afterO2 = [it.streak, it.nextSessionNo]; out.d16 = R.due(st, {sessionNo:16}).length;
  R.answer(st, {unitId:'mid-bs-2-1', itemId:'bs21-b99', kind:'blank', term:'중2-1', ok:true, slot:it.nextSlot, sessionNo:16});
  out.afterO3 = [it.streak, it.status]; out.d17 = R.due(st, {sessionNo:17}).length;
  return out;
})()""")
ok("12k 교과서 — 13 X → 14 → 15 → 16 매 차시 (1·2·3)", r["cat"] == "textbook" and r["afterX"] == 14 and r["afterO1"] == [1, 15] and r["afterO2"] == [2, 16] and r["d15"] == 1 and r["d16"] == 1, r)
ok("12l 교과서 16 O → 통과 · 다음 차시 없음", r["afterO3"] == [3, "cleared"] and r["d17"] == 0, r)

# 12m 교과서 중간 X → 다시 T+1부터 1·2·3
r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  R.observe(st, {unitId:'mid-bs-2-1', itemId:'bs21-b98', kind:'blank', term:'중2-1', ok:false, sessionNo:13});
  var it = st.items['mid-bs-2-1|blank|bs21-b98'];
  R.answer(st, {unitId:'mid-bs-2-1', itemId:'bs21-b98', kind:'blank', term:'중2-1', ok:true, slot:it.nextSlot, sessionNo:14});
  R.answer(st, {unitId:'mid-bs-2-1', itemId:'bs21-b98', kind:'blank', term:'중2-1', ok:false, slot:it.nextSlot, sessionNo:15});
  var afterX = [it.streak, it.nextSessionNo];
  R.answer(st, {unitId:'mid-bs-2-1', itemId:'bs21-b98', kind:'blank', term:'중2-1', ok:true, slot:it.nextSlot, sessionNo:16});
  var o1 = [it.streak, it.nextSessionNo];
  R.answer(st, {unitId:'mid-bs-2-1', itemId:'bs21-b98', kind:'blank', term:'중2-1', ok:true, slot:it.nextSlot, sessionNo:17});
  var o2 = [it.streak, it.nextSessionNo];
  R.answer(st, {unitId:'mid-bs-2-1', itemId:'bs21-b98', kind:'blank', term:'중2-1', ok:true, slot:it.nextSlot, sessionNo:18});
  return { afterX: afterX, o1: o1, o2: o2, status: it.status };
})()""")
ok("12m 교과서 중간 X → 15 X 면 16 → 17 → 18 (처음부터 다시 1·2·3)", r["afterX"] == [0, 16] and r["o1"] == [1, 17] and r["o2"] == [2, 18] and r["status"] == "cleared", r)

# 12n 차시 간격이 바뀌어도 순환 로테이션(main → twin1 → twin2 → main)은 그대로
r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  var u = window.KOR_UNITS['mid-bs-2-1'], m = (u.mc || [])[0];
  var n = R.twinsOf(m);
  R.observe(st, {unitId:'mid-bs-2-1', itemId:m.id, kind:'mc', term:'중2-1', ok:false, slot:'main', twins:n, sessionNo:13});
  var it = st.items[R.key('mid-bs-2-1', 'mc', m.id)];
  var slots = ['main'];
  var sess = [14, 15, 16];
  for (var i = 0; i < 3; i++) {
    slots.push(it.nextSlot);
    R.answer(st, {unitId:'mid-bs-2-1', itemId:m.id, kind:'mc', term:'중2-1', ok:true, slot:it.nextSlot, twins:n, sessionNo:sess[i]});
  }
  return { n: n, slots: slots, afterClear: it.nextSlot, status: it.status, streak: it.streak };
})()""")
ok("12n 교과서 1·2·3 통과 중에도 슬롯은 늘 다음 칸(main→twin1→main→twin1), 통과 뒤 빈 칸", r["n"] == 1 and r["slots"] == ["main", "twin1", "main", "twin1"] and r["afterClear"] == "" and r["status"] == "cleared", r)

# 12o 1·2·3 통일 마이그레이션 — 옛 간격으로 잡혀 있던 다음 차시를 새 간격(1·2·3)으로 당긴다
r = J("""(function(){
  var R = window.KorReview;
  var st = { v: 2, items: {
    'mid-grammar|blank|old-s1': { unitId:'mid-grammar', itemId:'old-s1', kind:'blank', term:'중1', cat:'common', status:'queued', streak:1, wrongs:1, nextSlot:'main', lastSessionNo:13, nextSessionNo:15 },
    'mid-grammar|blank|old-s2': { unitId:'mid-grammar', itemId:'old-s2', kind:'blank', term:'중1', cat:'common', status:'queued', streak:2, wrongs:1, nextSlot:'main', lastSessionNo:13, nextSessionNo:16 },
    'mid-bs-2-1|blank|old-s0': { unitId:'mid-bs-2-1', itemId:'old-s0', kind:'blank', term:'중2-1', cat:'textbook', status:'queued', streak:0, wrongs:1, nextSlot:'main', lastSessionNo:13, nextSessionNo:14 }
  }};
  var n = R.norm(st);
  return { s1: n.items['mid-grammar|blank|old-s1'].nextSessionNo, s2: n.items['mid-grammar|blank|old-s2'].nextSessionNo, s0: n.items['mid-bs-2-1|blank|old-s0'].nextSessionNo };
})()""")
ok("12o 마이그레이션 — 옛 간격 항목(15·16·14)을 1·2·3 다음 차시(14·14·14)로 당긴다", r == {"s1": 14, "s2": 14, "s0": 14}, r)

print("\n%d/%d 통과" % (total[0] - len(fails), total[0]))
sys.exit(1 if fails else 0)

# -*- coding: utf-8 -*-
"""🔁 누적오답 순수 로직 — 수업 시작 복습 · 마무리 오답 테스트 · 이전 학기 오답 자동 보관.

실행: python3 work/korean-academy-web/tests/test_review.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness as H  # noqa: E402

APP = H.APP
fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


ctx = H.new_ctx()
H.load(ctx, "js/review.js")
def J(js):
    return H.json_eval(ctx, "return (" + js + ");")


E = ctx.eval

ok("1 KorReview 로드", E("typeof window.KorReview") == "object")
ok("2 망각곡선 간격 — 1·3·7·14(30일 없음)", J("window.KorReview.INTERVALS") == [1, 3, 7, 14])
ok("3 시작 복습 개수 제한 없음(0 = 무제한)", J("window.KorReview.LIMIT") == 0)
ok("3b 누적오답에서 틀리면 +7일", J("window.KorReview.WRONG_GAP") == 7)

# ---- 학기 코드 ----
terms = J("""(function(){
  var out = {};
  Object.keys(window.KOR_UNITS).forEach(function(id){ out[id] = window.KorReview.termOfUnit(window.KOR_UNITS[id]); });
  return out;
})()""")
ok("4 학기 코드 전 단원 해석", len(terms) >= 10, len(terms))
bad = {k: v for k, v in terms.items() if v and not __import__("re").match(r"^[초중고][1-6](-[12])?$", v)}
ok("5 학기 코드 형식", not bad, bad)
ok("6 중2-1 교재", terms.get("mid-bs-2-1") == "중2-1", terms.get("mid-bs-2-1"))
ok("7 학년 범위 표기", terms.get("mid-grammar") == "중1", terms.get("mid-grammar"))
ok("8 고1 교재", terms.get("hig-classic") == "고1", terms.get("hig-classic"))
ok("9 보관 판정 — 이전 학기", J("window.KorReview.keepForTerm('중2-1','중2-2',false)") is False)
ok("10 보관 판정 — 같은 학기", J("window.KorReview.keepForTerm('중2-2','중2-2',false)") is True)
ok("11 보관 판정 — 이어 풀기", J("window.KorReview.keepForTerm('중2-1','중2-2',true)") is True)
ok("12 보관 판정 — 아래 학년", J("window.KorReview.keepForTerm('중1-2','중2-1',false)") is False)
ok("13 보관 판정 — 학기 모름", J("window.KorReview.keepForTerm('중2','중2-2',false)") is True)

# ---- 큐 ----
r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  R.observe(st, {unitId:'mid-bs-2-1', itemId:'bs21-b01', kind:'blank', term:'중2-1', title:'피동', ok:false});
  var day = 86400000;
  return {
    first: R.due(st, {studentStage:'중2-1', keepPrev:false}).length,
    tomorrow: R.due(st, {studentStage:'중2-1', keepPrev:false, now:new Date(Date.now()+2*day).toISOString()}).length,
    archived: R.archived(st, {studentStage:'중2-2', keepPrev:false}),
    archivedKeep: R.archived(st, {studentStage:'중2-2', keepPrev:true}),
    summary: R.summary(st)
  };
})()""")
ok("14 오답은 다음 날부터 복습", r["first"] == 0 and r["tomorrow"] == 1, r)
ok("15 이전 학기 보관 수", r["archived"] == 1, r)
ok("16 이어 풀기면 보관 0", r["archivedKeep"] == 0, r)
ok("17 요약 대기 1", r["summary"]["queued"] == 1, r["summary"])

r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  for (var i=0;i<30;i++) R.observe(st, {unitId:'mid-bs-2-1', itemId:'x'+i, kind:'mc', term:'중2-1', ok:false});
  var due = R.due(st, {studentStage:'중2-1', keepPrev:false, now:new Date(Date.now()+2*86400000).toISOString()});
  return { n: due.length, allMc: due.every(function(x){return x.kind==='mc';}) };
})()""")
ok("18 시작 복습은 제한 없이 전부(30문항)", r["n"] == 30, r)

r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  R.observe(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:false});
  var steps = [];
  for (var i=0;i<6;i++){
    R.observe(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:true});
    var it = st.items['u|mc|i'];
    steps.push({step: it.step, status: it.status});
  }
  return { steps: steps, wrongs: st.items['u|mc|i'].wrongs, asks: st.items['u|mc|i'].asks };
})()""")
ok("19 네 번 통과하면 완료(1·3·7·14)", r["steps"][-1]["status"] == "cleared", r)
ok("20 맞힌 횟수 기록", r["asks"] == 6, r)

r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  R.observe(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:false});
  var before = st.items['u|mc|i'].dueAt;
  R.answer(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:true}, {advance:false});
  var it = st.items['u|mc|i'];
  R.answer(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:false}, {advance:false});
  return { dueSame: it.dueAt === before, step: it.step, wrongs: it.wrongs, status: it.status };
})()""")
ok("21 마무리 테스트는 일정을 미루지 않음", r["dueSame"] is True and r["step"] == 0, r)
ok("22 마무리 테스트 오답도 기록", r["wrongs"] == 2 and r["status"] == "queued", r)

# 2026-12-07 #34370 — 시작 누적오답에서 틀리면 그다음 주(+7일)에 한 번 더(통과로 치지 않음)
r = J("""(function(){
  var R = window.KorReview, st = R.empty(), day = 86400000;
  R.observe(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:false});
  /* 1회·2회 통과한 상태에서 시작 복습 중 틀림 */
  R.answer(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:true}, {advance:true, review:true});
  R.answer(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:true}, {advance:true, review:true});
  var before = st.items['u|mc|i'].step;
  R.answer(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:false}, {advance:true, review:true});
  var it = st.items['u|mc|i'];
  return { before: before, step: it.step, status: it.status,
           gap: Math.round((Date.parse(it.dueAt) - Date.now()) / day), wrongs: it.wrongs };
})()""")
ok("22b 시작 복습에서 틀리면 통과로 치지 않음", r["before"] == 2 and r["step"] == 2, r)
ok("22c 그다음 주(+7일)에 한 번 더", r["gap"] == 7 and r["status"] == "queued", r)

# 학습 중 새로 틀린 문항은 그대로 다음 날(D+1)부터
r = J("""(function(){
  var R = window.KorReview, st = R.empty(), day = 86400000;
  R.observe(st, {unitId:'u', itemId:'n', kind:'mc', term:'중2-1', ok:false});
  var it = st.items['u|mc|n'];
  return { gap: Math.round((Date.parse(it.dueAt) - Date.now()) / day), step: it.step };
})()""")
ok("22d 새 오답의 첫 복습은 1일 뒤", r["gap"] == 1 and r["step"] == 0, r)

r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  st = R.seedFromAttempts(st, [
    {course_id:'mid-bs-2-1', item_id:'bs21-b01', kind:'blank', is_correct:false, created_at:'2026-11-01T10:00:00Z'},
    {course_id:'mid-bs-2-1', item_id:'bs21-b01', kind:'blank', is_correct:false, created_at:'2026-11-02T10:00:00Z'},
    {course_id:'mid-bs-2-1', item_id:'bs21-q01', kind:'mc', is_correct:true, created_at:'2026-11-03T10:00:00Z'},
    {course_id:'mid-bs-2-1', item_id:'bs21-o01', kind:'ox', is_correct:false, created_at:'2026-11-04T10:00:00Z'},
    {course_id:'mid-bs-2-1', item_id:'bs21-q09', kind:'twin', is_correct:false, created_at:'2026-11-04T10:00:00Z'}
  ], function(uid){ return uid === 'mid-bs-2-1' ? '중2-1' : ''; });
  var again = R.seedFromAttempts(st, [
    {course_id:'mid-bs-2-1', item_id:'bs21-b02', kind:'blank', is_correct:false, created_at:'2026-11-05T10:00:00Z'}
  ]);
  return { n: Object.keys(st.items).length, due: R.due(st,{studentStage:'중2-1',keepPrev:false}).length,
           keys: Object.keys(st.items) };
})()""")
ok("23 기존 오답에서 한 번만 채움", r["n"] == 2, r)
ok("24 쌍둥이·맞힌 기록은 제외", all("twin" not in k and "q01" not in k for k in r["keys"]), r["keys"])
ok("25 채운 오답은 바로 복습 대상", r["due"] == 2, r)

r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  R.observe(st, {unitId:'u1', itemId:'a', kind:'blank', term:'중1-1', ok:false});
  R.observe(st, {unitId:'u2', itemId:'b', kind:'mc', term:'중2-1', ok:false});
  R.observe(st, {unitId:'u3', itemId:'c', kind:'essay', term:'중2-1', ok:false});
  R.observe(st, {unitId:'u4', itemId:'d', kind:'ox', term:'중2-1', ok:false});
  R.observe(st, {unitId:'u4', itemId:'d', kind:'ox', term:'중2-1', ok:true});
  var rows = R.byTerm(st, '중2-2', false);
  return rows.map(function(x){ return [x.label, x.total, x.queued, x.cleared, x.archived]; });
})()""")
ok("26 학기별 현황", [x[0] for x in r] == ["중1-1", "중2-1"], r)
ok("27 학기별 보관 수", r[0][4] == 1 and r[1][4] == 3, r)

# ---- 문항 찾기 ----
r = J("""(function(){
  var R = window.KorReview, bad = [];
  Object.keys(window.KOR_UNITS).forEach(function(id){
    var u = window.KOR_UNITS[id];
    ['blank','ox','mc','essay'].forEach(function(k){
      var list = u[k === 'blank' ? 'blanks' : (k === 'ox' ? 'ox' : (k === 'mc' ? 'mc' : 'essay'))] || [];
      if (!list.length) return;
      if (!R.itemOf(u, k, list[0].id)) bad.push(id + '/' + k);
    });
  });
  return bad;
})()""")
ok("28 전 단원 문항 찾기", not r, r[:5])

E("var __src = (function(){ return 1; })();")

# ---- 정적 검사 ----
idx = open(os.path.join(APP, "index.html"), encoding="utf-8").read()
adm = open(os.path.join(APP, "admin.html"), encoding="utf-8").read()
stu = open(os.path.join(APP, "js", "student.js"), encoding="utf-8").read()
admjs = open(os.path.join(APP, "js", "admin.js"), encoding="utf-8").read()
ok("29 index 가 review.js 로드", 'src="js/review.js' in idx)
ok("30 review.js 가 student.js 앞", idx.find("js/review.js") < idx.find("js/student.js"))
ok("31 시작 복습 문구", "오늘의 누적 오답 복습" in stu)
ok("32 마무리 오답 테스트 문구", "마무리 오답 테스트" in stu)
ok("33 하루 한 번", "lastStartDay" in stu and "lastStartDay" in open(os.path.join(APP, "js", "review.js"), encoding="utf-8").read())
ok("34 원장 누적오답 탭", 'data-tab="review"' in adm and "renderReview" in admjs)
ok("35 이전 학기 이어 풀기 설정", "keepPrevGradeReview" in stu and "keepPrevGradeReview" in admjs)

print("\n%d/%d 통과" % (35 - len(fails), 35))
sys.exit(1 if fails else 0)

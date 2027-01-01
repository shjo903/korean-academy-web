# -*- coding: utf-8 -*-
"""🔁 누적오답 순수 로직 — 2026-12-26 새 원칙(수업 차시 반복 · 연속 OOO · 순환 로테이션 · 마무리 최대 10).
     + 이전 학기 오답 자동 보관 · 기존 오답 시드.

실행: python3 work/kr-review-ooo-20261226/tests/test_review.py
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
TOTAL = [0]


def ok(name, cond, extra=""):
    TOTAL[0] += 1
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


ctx = H.new_ctx()
H.load(ctx, "js/review.js")


def J(js):
    return H.json_eval(ctx, "return (" + js + ");")


E = ctx.eval

ok("1 KorReview 로드", E("typeof window.KorReview") == "object")
ok("2 연속 O 3번(OOO)이면 클리어", J("window.KorReview.CLEAR_STREAK") == 3)
ok("3 마무리 오답 테스트 최대 10문제", J("window.KorReview.MAX_FINAL") == 10)
ok("3b 시작 복습 개수 제한 없음(0 = 무제한)", J("window.KorReview.LIMIT") == 0)
ok("3c 날짜 간격(1·3·7·14일) 규칙은 없어졌다", E("typeof window.KorReview.INTERVALS === 'undefined' && typeof window.KorReview.WRONG_GAP === 'undefined'"))
ok("3d 순환 슬롯 순서", J("window.KorReview.SLOTS") == ["main", "twin1", "twin2", "twin3"])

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

# ---- 큐: 수업 차시 반복 ----
r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  R.observe(st, {unitId:'mid-bs-2-1', itemId:'bs21-b01', kind:'blank', term:'중2-1', title:'피동', ok:false, sessionNo:S});
  return {
    first: R.due(st, {studentStage:'중2-1', keepPrev:false, sessionNo:S}).length,
    next: R.due(st, {studentStage:'중2-1', keepPrev:false, sessionNo:S+1}).length,
    next2: R.due(st, {studentStage:'중2-1', keepPrev:false, sessionNo:S+2}).length,
    archived: R.archived(st, {studentStage:'중2-2', keepPrev:false}),
    archivedKeep: R.archived(st, {studentStage:'중2-2', keepPrev:true}),
    summary: R.summary(st)
  };
})()""")
ok("14 오답은 같은 차시에 다시 내지 않고 다음 차시부터", r["first"] == 0 and r["next"] == 1, r)
ok("14b 답하지 않으면 다다음 차시에도 그대로", r["next2"] == 1, r)
ok("15 이전 학기 보관 수", r["archived"] == 1, r)
ok("16 이어 풀기면 보관 0", r["archivedKeep"] == 0, r)
ok("17 요약 대기 1", r["summary"]["queued"] == 1, r["summary"])

r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  for (var i=0;i<30;i++) R.observe(st, {unitId:'mid-bs-2-1', itemId:'x'+i, kind:'mc', term:'중2-1', ok:false, sessionNo:S});
  var due = R.due(st, {studentStage:'중2-1', keepPrev:false, sessionNo:S+1});
  return { n: due.length, allMc: due.every(function(x){return x.kind==='mc';}) };
})()""")
ok("18 시작 복습은 제한 없이 전부(30문항)", r["n"] == 30, r)

r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  R.observe(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:false, sessionNo:S});
  var steps = [];
  for (var i=0;i<5;i++){
    R.answer(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:true, slot:'main', sessionNo:S+i+1});
    var it = st.items['u|mc|i'];
    steps.push({streak: it.streak, status: it.status});
  }
  return { steps: steps, wrongs: st.items['u|mc|i'].wrongs, asks: st.items['u|mc|i'].asks };
})()""")
ok("19 연속 O 3번이면 클리어(OOO)", [s["status"] for s in r["steps"]] == ["queued", "queued", "cleared", "cleared", "cleared"], r)
ok("20 맞힌 횟수 기록", r["asks"] == 6, r)

r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  R.observe(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:false, sessionNo:S});
  R.answer(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:true, slot:'main'}, {final:true, sessionNo:S});
  var it = st.items['u|mc|i'];
  var afterFinal = { streak: it.streak, nextSessionNo: it.nextSessionNo, nextSlot: it.nextSlot };
  R.answer(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:false, slot:afterFinal.nextSlot}, {final:true, sessionNo:S});
  return { afterFinal: afterFinal, streak: it.streak, wrongs: it.wrongs, status: it.status };
})()""")
ok("21 마무리 테스트 O → streak +1 · 1·2·3차시 간격대로 다음 차시(+1)", r["afterFinal"]["streak"] == 1 and r["afterFinal"]["nextSessionNo"] == J("window.KorReview.sessionOf()") + 1, r)
ok("22 마무리 테스트 X → streak 0 · 오답 기록", r["streak"] == 0 and r["wrongs"] == 2 and r["status"] == "queued", r)

# OOX → 다시 OOO
r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  R.observe(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:false, sessionNo:S});
  var out = [];
  [true, true, false, true, true, true].forEach(function(okv, n){
    R.answer(st, {unitId:'u', itemId:'i', kind:'mc', term:'중2-1', ok:okv, slot:st.items['u|mc|i'].nextSlot||'main', sessionNo:S+1+n});
    out.push([st.items['u|mc|i'].streak, st.items['u|mc|i'].status]);
  });
  return out;
})()""")
ok("22b O→O→X 면 streak 0 리셋 — 다시 O→O→O 라야 클리어", r == [[1, "queued"], [2, "queued"], [0, "queued"], [1, "queued"], [2, "queued"], [3, "cleared"]], r)

# 학습 중 새로 틀린 문항은 다음 차시(D+1)부터
r = J("""(function(){
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  R.observe(st, {unitId:'u', itemId:'n', kind:'mc', term:'중2-1', ok:false, sessionNo:S});
  var it = st.items['u|mc|n'];
  return { gap: it.nextSessionNo - S, streak: it.streak };
})()""")
ok("22d 새 오답은 다음 차시부터 (sessionNo + 1)", r["gap"] == 1 and r["streak"] == 0, r)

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
  var R = window.KorReview, st = R.empty(), S = R.sessionOf();
  R.observe(st, {unitId:'u1', itemId:'a', kind:'blank', term:'중1-1', ok:false, sessionNo:S});
  R.observe(st, {unitId:'u2', itemId:'b', kind:'mc', term:'중2-1', ok:false, sessionNo:S});
  R.observe(st, {unitId:'u3', itemId:'c', kind:'essay', term:'중2-1', ok:false, sessionNo:S});
  R.observe(st, {unitId:'u4', itemId:'d', kind:'ox', term:'중2-1', ok:false, sessionNo:S});
  R.observe(st, {unitId:'u4', itemId:'d', kind:'ox', term:'중2-1', ok:true, sessionNo:S});
  var rows = R.byTerm(st, '중2-2', false);
  return rows.map(function(x){ return [x.label, x.total, x.queued, x.cleared, x.archived]; });
})()""")
ok("25b 학기별 현황", [x[0] for x in r] == ["중1-1", "중2-1"], r)
ok("25c 학기별 보관 수", r[0][4] == 1 and r[1][4] == 3, r)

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
ok("26 전 단원 문항 찾기", not r, r[:5])

# ---- 정적 검사 ----
idx = open(os.path.join(APP, "index.html"), encoding="utf-8").read()
adm = open(os.path.join(APP, "admin.html"), encoding="utf-8").read()
stu = open(os.path.join(APP, "js", "student.js"), encoding="utf-8").read()
rvj = open(os.path.join(APP, "js", "review.js"), encoding="utf-8").read()
admjs = open(os.path.join(APP, "js", "admin.js"), encoding="utf-8").read()
ok("27 index 가 review.js 로드", 'src="js/review.js' in idx)
ok("28 review.js 가 student.js 앞", idx.find("js/review.js") < idx.find("js/student.js"))
ok("29 시작 복습 문구", "오늘의 누적 오답 복습" in stu)
ok("30 마무리 오답 테스트 문구", "마무리 오답 테스트" in stu)
ok("31 차시마다 한 번(lastStartSession)", "lastStartSession" in stu and "lastStartSession" in rvj)
ok("32 원장 누적오답 탭", 'data-tab="review"' in adm and "renderReview" in admjs)
ok("33 이전 학기 이어 풀기 설정", "keepPrevGradeReview" in stu and "keepPrevGradeReview" in admjs)
ok("34 옛 1·3·7·14일 규칙·문구 없음", all(x not in rvj for x in ("INTERVALS", "WRONG_GAP", "망각곡선")) and "망각곡선" not in stu and "하루 한 번" not in stu and "최대 20문항" not in adm)
ok("35 마무리 최대 10·OOO 안내", "최대 10문항" in adm and "연속 O 3번(OOO)" in adm)

# ---- 2026-12-27 원장님 지시 — 국어 전체 1·2·3차시 통일 (문제집·개념·유형·교과서) ----
ok("36 간격 상수 — 문제집 [1,1,1] · 교과서 [1,1,1]", J("window.KorReview.GAP_WORKBOOK") == [1, 1, 1] and J("window.KorReview.GAP_TEXTBOOK") == [1, 1, 1])
ok("36b 유형별 간격 — 개념·유형·교과서·미분류 모두 1·2·3 ([1,1,1])", J("window.KorReview.gapOf('textbook')") == [1, 1, 1] and J("window.KorReview.gapOf('common')") == [1, 1, 1] and J("window.KorReview.nextGap('common', 1)") == 1 and J("window.KorReview.nextGap('common', 2)") == 1 and J("window.KorReview.nextGap('textbook', 1)") == 1)

r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  R.observe(st, {unitId:'mid-grammar', itemId:'mg-136', kind:'blank', term:'중1', ok:false, sessionNo:13});
  var it = st.items['mid-grammar|blank|mg-136'];
  var seq = [it.nextSessionNo];
  var due = [R.due(st, {sessionNo:13}).length, R.due(st, {sessionNo:14}).length];
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-136', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:14}); seq.push(it.nextSessionNo);
  due.push(R.due(st, {sessionNo:15}).length);
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-136', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:15}); seq.push(it.nextSessionNo);
  due.push(R.due(st, {sessionNo:16}).length);
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-136', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:16}); seq.push(it.status);
  due.push(R.due(st, {sessionNo:17}).length);
  return { seq: seq, due: due, cat: it.cat };
})()""")
ok("37 개념·유형(문제집) 1·2·3 — 13 X → 14 → 15 → 16 통과", r["cat"] == "common" and r["seq"] == [14, 15, 16, "cleared"], r)
ok("37b 1·2·3 은 매 차시 — 13·14·15·16 due [0,1,1,1] · 통과 뒤 17 은 0", r["due"] == [0, 1, 1, 1, 0], r["due"])

r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  R.observe(st, {unitId:'mid-grammar', itemId:'mg-re', kind:'blank', term:'중1', ok:false, sessionNo:13});
  var it = st.items['mid-grammar|blank|mg-re'];
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-re', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:14});
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-re', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:15});
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-re', kind:'blank', term:'중1', ok:false, slot:it.nextSlot, sessionNo:16});
  var afterX = [it.streak, it.nextSessionNo];
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-re', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:17});
  var o1 = [it.streak, it.nextSessionNo];
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-re', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:18});
  var o2 = [it.streak, it.nextSessionNo];
  R.answer(st, {unitId:'mid-grammar', itemId:'mg-re', kind:'blank', term:'중1', ok:true, slot:it.nextSlot, sessionNo:19});
  return { afterX: afterX, o1: o1, o2: o2, status: it.status };
})()""")
ok("37c 중간 X 리셋 — 16 X → 17 → 18 → 19 다시 1·2·3", r["afterX"] == [0, 17] and r["o1"] == [1, 18] and r["o2"] == [2, 19] and r["status"] == "cleared", r)

r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  R.observe(st, {unitId:'mid-bs-2-1', itemId:'bs21-tb', kind:'blank', term:'중2-1', ok:false, sessionNo:13});
  var it = st.items['mid-bs-2-1|blank|bs21-tb'];
  var seq = [it.nextSessionNo];
  R.answer(st, {unitId:'mid-bs-2-1', itemId:'bs21-tb', kind:'blank', term:'중2-1', ok:true, slot:it.nextSlot, sessionNo:14}); seq.push(it.nextSessionNo);
  R.answer(st, {unitId:'mid-bs-2-1', itemId:'bs21-tb', kind:'blank', term:'중2-1', ok:true, slot:it.nextSlot, sessionNo:15}); seq.push(it.nextSessionNo);
  R.answer(st, {unitId:'mid-bs-2-1', itemId:'bs21-tb', kind:'blank', term:'중2-1', ok:true, slot:it.nextSlot, sessionNo:16}); seq.push(it.status);
  return { seq: seq, cat: it.cat, due17: R.due(st, {sessionNo:17}).length };
})()""")
ok("38 교과서 1·2·3 — 13 X → 14 → 15 → 16 통과 (매 차시)", r["cat"] == "textbook" and r["seq"] == [14, 15, 16, "cleared"] and r["due17"] == 0, r)

r = J("""(function(){
  var R = window.KorReview, st = R.empty();
  var u = window.KOR_UNITS['mid-bs-2-1'], m = (u.mc || [])[0], n = R.twinsOf(m);
  R.observe(st, {unitId:'mid-bs-2-1', itemId:m.id, kind:'mc', term:'중2-1', ok:false, slot:'main', twins:n, sessionNo:13});
  var it = st.items[R.key('mid-bs-2-1', 'mc', m.id)];
  var slots = ['main', it.nextSlot];
  R.answer(st, {unitId:'mid-bs-2-1', itemId:m.id, kind:'mc', term:'중2-1', ok:true, slot:it.nextSlot, twins:n, sessionNo:14}); slots.push(it.nextSlot);
  R.answer(st, {unitId:'mid-bs-2-1', itemId:m.id, kind:'mc', term:'중2-1', ok:false, slot:it.nextSlot, twins:n, sessionNo:15}); slots.push(it.nextSlot);
  R.answer(st, {unitId:'mid-bs-2-1', itemId:m.id, kind:'mc', term:'중2-1', ok:true, slot:it.nextSlot, twins:n, sessionNo:16});
  return { n: n, slots: slots, next: it.nextSessionNo, streak: it.streak, nextSlot: it.nextSlot };
})()""")
ok("38b 차시 간격·X 여도 슬롯은 늘 다음 칸(main→twin1→main→twin1)", r["n"] >= 1 and r["slots"] == ["main", "twin1", "main", "twin1"] and r["next"] == 17 and r["streak"] == 1 and r["nextSlot"] == "main", r)

ok("39 안내 문구 — 문제집·교과서 모두 1·2·3차시 · 옛 1·3·6 없음", "1·2·3차시" in adm and "1·2·3차시" in stu and all("1·3·6" not in x for x in (adm, stu, rvj)))
ok("39b admin.js — 유형별 차시 간격 라벨(1·2·3차시)", "CAT_GAP" in admjs and "R.CAT_GAP" in admjs and J("window.KorReview.CAT_GAP") == {"textbook": "1·2·3차시", "common": "1·2·3차시"})
ok("39c 캐시버스터 — review.js·student.js·admin.js s123 이후 버전", _ver_ge(idx, 'js/review.js', '20261227s123') and _ver_ge(idx, 'js/student.js', '20261227s123') and _ver_ge(adm, 'js/review.js', '20261227s123') and _ver_ge(adm, 'js/admin.js', '20261227s123'))

print("\n%d/%d 통과" % (TOTAL[0] - len(fails), TOTAL[0]))
sys.exit(1 if fails else 0)

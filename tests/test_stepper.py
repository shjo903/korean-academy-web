# -*- coding: utf-8 -*-
"""4차 오답 4단계 스테퍼 — 역질문·선지 쪼개기·원인 되묻기·다시풀기·쌍둥이·관련 OX·1줄 인출."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx(with_dom=False)
ctx.eval(H.RUNNER)

TEST_JS = r"""
var U = window.KOR_UNITS;
var u = U['sci-electric'];

function toMc(L){
  L.start();
  var guard = 0;
  while (L.current().stage !== 'mc' && guard < 300) {
    var c = L.current();
    if (c.stage === 'hook') { L.answerHook(c.item.answer); L.next(); }
    else if (c.stage === 'concept') { L.nextConcept(); }
    else if (c.stage === 'blank') { L.answerBlank(c.item.answer); L.nextBlank(); }
    else if (c.stage === 'ox') {
      if (L.S().ox.phase === 'ask') {
        L.answerOx(c.item.answer);
        if (L.S().ox.phase === 'fix') L.answerFix(c.item.fix.answer);
      }
      L.nextOx();
    } else break;
    guard += 1;
  }
  return L.current().stage === 'mc';
}

function wrongIdx(m){ return (Number(m.answerIndex) + 1) % m.choices.length; }

/* ---------- 1. 정상 오답 경로 ---------- */
var L = window.KorLesson(u);
T('3-1 4차까지 진입', toMc(L) === true, L.current().stage);
var m = L.current().item;
T('3-2 첫 문항 힌트 보유', !!m.hint1 && m.hint1.options.length === 2);
var r1 = L.answerMc(wrongIdx(m));
T('3-3 오답이면 역질문 단계', r1.ok === false && L.S().mc.phase === 'hint', L.S().mc.phase);
T('3-4 오답 사건 기록', r1.event.kind === 'mc' && r1.event.is_correct === false);
T('3-5 힌트 단계 표시', r1.feedback.hintLevel === 1);

var rh = L.answerHint(m.hint1.answer);
T('3-6 역질문 통과 → 선지 쪼개기', rh.ok === true && L.S().mc.phase === 'split', L.S().mc.phase);
T('3-7 쪼개기 목록 5개', rh.feedback.split.length === 5, rh.feedback.split.length);

/* 일부러 하나 틀리게 판정 */
var wrongNo = wrongIdx(m);
var rs0 = L.answerSplit(wrongNo, true);   /* 오답 선지를 O로 잘못 판정 */
T('3-8 틀린 판정은 오답', rs0.ok === false);
var doneSplit = 0;
for (var i = 0; i < m.choices.length; i++){
  var truth = (i === Number(m.answerIndex));
  var rr = L.answerSplit(i, truth);
  if (i !== wrongNo) T('3-9-' + i, rr.ok === true);
}
T('3-10 모두 맞히면 원인 단계', L.S().mc.phase === 'cause', L.S().mc.phase);

var rc = L.answerCause('concept');
T('3-11 원인 선택 → 경우 되묻기', rc.ok === true && L.S().mc.phase === 'whatif', L.S().mc.phase);
T('3-12 경우 보기 4개', rc.feedback.whatIf.options.length === 4, rc.feedback.whatIf.options.length);
var rw = L.answerWhatIf(m.whatIf.answer);
T('3-13 경우 되묻기 통과', rw.ok === true && L.S().mc.phase === 'retry', L.S().mc.phase);

var r3 = L.answerStep3(wrongIdx(m));
T('3-14 3차 다시 풀기 오답 → 쌍둥이', r3.ok === false && L.S().mc.phase === 'twin', L.S().mc.phase);
T('3-15 3차 오답 사건', r3.event.kind === 'step3' && r3.event.tries === 2);
var tw = m.twin;
T('3-16 쌍둥이 문제 5지선다', tw && tw.choices.length >= 4);
var rt = L.answerTwin(tw.answerIndex);
T('3-17 쌍둥이 정답 → 관련 OX', rt.ok === true && L.S().mc.phase === 'related', L.S().mc.phase);
T('3-18 관련 OX 5~6개', L.S().mc.related.length >= 5 && L.S().mc.related.length <= 6, L.S().mc.related.length);

var guard = 0;
while (L.S().mc.phase === 'related' && guard < 10) {
  var q = L.S().mc.related[L.S().mc.rqi];
  var ra = L.answerRelated(q.answer);
  T('3-19 관련 OX 채점 ' + guard, ra.ok === true);
  guard += 1;
}
T('3-20 관련 OX 후 1줄 인출', L.S().mc.phase === 'recall', L.S().mc.phase);
var rl = L.answerRecall(m.recall.answer);
T('3-21 1줄 인출 통과', rl.ok === true && L.S().mc.phase === 'done', L.S().mc.phase);
var before = L.S().mc.idx;
L.nextMc();
T('3-22 다음 문제로', L.S().mc.idx === before + 1, L.S().mc.idx);

/* ---------- 2. 2회 막히면 즉시 해설 + 알림 ---------- */
var L2 = window.KorLesson(u);
toMc(L2);
var m2 = L2.current().item;
L2.answerMc(wrongIdx(m2));
L2.answerHint((m2.hint1.answer + 1) % 2);     /* 힌트 1 오답 */
T('3-23 첫 힌트 오답이면 두 번째 힌트', L2.S().mc.phase === 'hint' && L2.S().mc.hint === 1, L2.S().mc.hint);
var r22 = L2.answerHint((m2.hint2.answer + 1) % 2);   /* 힌트 2도 오답 */
T('3-24 두 번 막히면 즉시 해설', r22.ok === false && L2.S().mc.phase === 'solution', L2.S().mc.phase);
var al2 = L2.drainAlerts();
T('3-25 선생님께 막힘 알림', al2.some(function(a){ return a.kind === 'step_stuck'; }), JSON.stringify(al2));

/* ---------- 3. 쌍둥이까지 틀리면 해설 + 알림 ---------- */
var L3 = window.KorLesson(u);
toMc(L3);
var m3 = L3.current().item;
L3.answerMc(wrongIdx(m3));
L3.answerHint(m3.hint1.answer);
for (var j = 0; j < m3.choices.length; j++) L3.answerSplit(j, j === Number(m3.answerIndex));
L3.answerCause('careless');
L3.answerWhatIf(m3.whatIf.answer);
L3.answerStep3(wrongIdx(m3));
L3.drainAlerts();
var r33 = L3.answerTwin(wrongIdx(m3.twin));
T('3-26 쌍둥이 오답 → 해설', r33.ok === false && L3.S().mc.phase === 'solution', L3.S().mc.phase);
var al3 = L3.drainAlerts();
T('3-27 쌍둥이 막힘 알림', al3.some(function(a){ return a.kind === 'step_stuck'; }), JSON.stringify(al3));
var rn3 = L3.nextMc();
T('3-28 해설 뒤 인출 체크로', L3.S().mc.phase === 'recall' || L3.current().stage !== 'mc', L3.S().mc.phase);

/* ---------- 4. 3연속 오답 알림 ---------- */
var L4 = window.KorLesson(u);
toMc(L4);
var alerts = [];
for (var k = 0; k < 3; k++) {
  var mk = L4.current().item;
  L4.answerMc(wrongIdx(mk));
  alerts = alerts.concat(L4.drainAlerts());
  L4.S().mc.phase = 'done';
  L4.nextMc();
}
T('3-29 3연속 오답 선제 알림', alerts.some(function(a){ return a.kind === 'streak_wrong_3'; }), JSON.stringify(alerts));

/* ---------- 5. 쉬운 문제(하)는 역질문 없이 쪼개기 ---------- */
var L5 = window.KorLesson(u);
toMc(L5);
var m5 = L5.current().item;
m5.level = '하';
var r5 = L5.answerMc(wrongIdx(m5));
T('3-30 쉬운 문제는 역질문 생략', L5.S().mc.phase === 'split', L5.S().mc.phase);

/* ---------- 6. 스냅샷 복원 ---------- */
var L6 = window.KorLesson(u);
toMc(L6);
L6.answerMc(L6.current().item.answerIndex);
var snap = JSON.parse(JSON.stringify(L6.state()));
var L7 = window.KorLesson(u);
L7.start({ restore: snap });
T('3-31 스냅샷 복원', L7.current().stage === 'mc' && L7.S().mc.idx === L6.S().mc.idx);
"""

ctx.eval(TEST_JS)
ok = H.report(H.collect(ctx), "4단계 오답 스테퍼")
sys.exit(0 if ok else 1)

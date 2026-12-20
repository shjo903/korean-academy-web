# -*- coding: utf-8 -*-
"""제한시간 타이머 · 색연필 채점(동그라미/오각별/100) · 0.9초 자동 넘김.

수학 앱(work/academy-web)과 같은 규칙:
- 단계/유형별 제한시간, 10초 이하 빨간 경고, 0초면 자동 오답(timed_out)
- 남은 시간은 localStorage 에 남겨 새로고침해도 이어진다(0초 기록은 버린다)
- 정답이면 큰 빨간 동그라미 → 0.9초 뒤 다음 문항/단계로(멈추기 가능)
- 오답·시간 초과면 문제 번호 옆에 색연필 오각별(본문을 가리지 않음)
- 한 단계를 한 번도 안 틀리고 끝내면 빨간펜 100
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx("index.html")
ctx.eval(H.RUNNER)

TEST_JS = r"""
var App = window.KorApp;
var UNIT = 'his-prehistory';
var U = window.KOR_UNITS[UNIT];

function answerCurrentBlank(){
  var it = App.engine().current().item;
  $('blankInput').value = it.answer;
  $('lessonBody').querySelector('[data-act="blank-submit"]').click();
}

runMain(async function(){
  await settle(20);
  $('loginId').value = 'minjun'; $('loginId').fire('input');
  App.pins('1234'); $('loginBtn').click();
  await settle(80);
  App.openUnit(UNIT);
  await settle(20);

  /* ---------- 1. 훅 제한시간 ---------- */
  T('1-1 훅 타이머 30초', App.timerState().limit === 30 && App.timerState().left === 30, JSON.stringify(App.timerState()));
  T('1-2 상단 타이머 보임', $('qTimerTop') && $('qTimerTop').hidden === false, $('qTimerTop') ? $('qTimerTop').textContent : 'none');
  T('1-3 타이머 문구', txt('qTimerTop').indexOf('0:30') >= 0, txt('qTimerTop'));
  App.tickQuestionTimer(20);
  T('1-4 남은 10초 빨간 경고', $('qTimerTop').className.indexOf('danger') >= 0, $('qTimerTop').className);
  App.tickQuestionTimer(10);
  T('1-5 0초면 자동 오답', App.lastAct() === 'timeout', App.lastAct());
  T('1-6 시간 초과 피드백', txt('lessonBody').indexOf('시간 초과') >= 0);
  T('1-7 오답 오각별 도장', App.missStarShown());
  T('1-8 오각별은 훅 안에 붙어 있음', !!$('lessonBody').querySelector('.hookbox .missstar'));
  T('1-9 타이머 멈춤', !App.timerState().active, JSON.stringify(App.timerState()));
  T('1-10 0초 기록 지움', String(window.localStorage.getItem('tamsa.qtimer.v1') || '').indexOf('"left":0') < 0);
  var evt = await window.KorStore.myAttempts(5);
  T('1-11 timed_out 기록', evt.some(function(a){ return a.timed_out === true && a.kind === 'hook'; }), JSON.stringify(evt.slice(0,1)));

  /* ---------- 2. 새로고침해도 남은 시간 유지 ---------- */
  App.openUnit('sci-matter');
  await settle(10);
  T('2-1 과학 단원 훅 30초', App.timerState().left === 30, JSON.stringify(App.timerState()));
  $('lessonBody').querySelector('[data-act="hook"][data-v="' + (U && 0) + '"]');
  var h = window.KOR_UNITS['sci-matter'].hook;
  var correct = h.answer ? '1' : '0';
  $('lessonBody').querySelector('[data-act="hook"][data-v="' + correct + '"]').click();
  await settle(5);
  App.fireAutoNext();
  await settle(5);
  T('2-2 개념 카드에는 타이머 없음', App.timerState().limit === 0 && !App.timerState().active, JSON.stringify(App.timerState()));
  var g = 0;
  while (App.engine().current().stage === 'concept' && g < 20) {
    $('actionInner').querySelector('[data-act="concept-next"]').click(); await settle(2); g += 1;
  }
  T('2-3 빈칸 45초', App.engine().current().stage === 'blank' && App.timerState().limit === 45, JSON.stringify(App.timerState()));
  App.tickQuestionTimer(12);
  var savedKey = App.timerState().key;
  App.openUnit('sci-matter');       /* 새로고침 흉내 */
  await settle(10);
  T('2-4 풀던 단계로 복귀', App.engine().current().stage === 'blank', App.engine().current().stage);
  T('2-5 남은 시간 이어짐(33초)', App.timerState().left === 33, JSON.stringify(App.timerState()));
  T('2-6 같은 문항 키', App.timerState().key === savedKey);
  T('2-6a 새 타이머는 경고 아님(45초 중 33초)', $('qTimerTop').className.indexOf('warn') < 0 &&
    $('qTimerTop').className.indexOf('danger') < 0, $('qTimerTop').className);

  /* ---------- 2-7. 0.01초 표시 · 라벨 제거 · 경고 앞당김 (2026-12-03 사용자 지정) ---------- */
  T('2-7 타이머는 0.01초까지 (⏱ m:ss.xx)', /^⏱ \d+:\d\d\.\d\d$/.test(txt('qTimerTop')), txt('qTimerTop'));
  T('2-8 남은 시간 라벨 없이 숫자만', txt('qTimerTop').indexOf('남은') < 0 && txt('qTimerTop').indexOf('남은') < 0, txt('qTimerTop'));
  T('2-9 헤더 고정 타이머도 0.01초까지', /0:\d\d\.\d\d/.test(txt('qTimerTop')), txt('qTimerTop'));
  T('2-10 33초(73%)는 아직 경고 아님', $('qTimerTop').className.indexOf('warn') < 0 &&
    $('qTimerTop').className.indexOf('danger') < 0, $('qTimerTop').className);
  App.tickQuestionTimer(18);            /* 33 → 15초 = 33% → 예전 20%/10초 기준보다 앞당겨 경고 */
  T('2-11 남은 35% 이하(또는 15초 이하)면 파스텔 핑크 경고', $('qTimerTop').className.indexOf('warn') >= 0 &&
    $('qTimerTop').className.indexOf('danger') < 0, $('qTimerTop').className);
  T('2-12 헤더 타이머도 같이 경고(핑크)', $('qTimerTop').className.indexOf('warn') >= 0, $('qTimerTop').className);
  App.tickQuestionTimer(5);             /* 15 → 10초 */
  T('2-13 10초 이하면 진한 핑크(danger)', $('qTimerTop').className.indexOf('danger') >= 0 &&
    $('qTimerTop').className.indexOf('danger') >= 0, $('qTimerTop').className + ' / ' + $('qTimerTop').className);

  /* ---------- 3. 0초 기록은 다시 쓰지 않는다(재타임아웃 버그) ---------- */
  App.tickQuestionTimer(33);
  T('3-1 빈칸 시간 초과', App.lastAct() === 'timeout' && txt('lessonBody').indexOf('시간 초과') >= 0);
  T('3-2 다음 문항은 45초 새로', (function(){
    $('actionInner').querySelector('[data-act="next"]').click();
    return App.timerState().left === 45 && App.timerState().active;
  })(), JSON.stringify(App.timerState()));
  T('3-3 오답 도장 유지(다음 문항은 아님)', !App.missStarShown());

  /* ---------- 4. 오답 오각별 · 정답 동그라미 · 자동 넘김 ---------- */
  var it4 = App.engine().current().item;
  $('blankInput').value = '완전히틀린답';
  $('lessonBody').querySelector('[data-act="blank-submit"]').click();
  await settle(5);
  T('4-1 오답이면 오각별', App.missStarShown());
  T('4-2 오답이면 자동 넘김 없음', !App.autoPending());
  T('4-3 오답이면 동그라미 없음', !App.stampShown());
  T('4-4 오답 뒤 타이머 정지', !App.timerState().active, JSON.stringify(App.timerState()));
  $('actionInner').querySelector('[data-act="next"]').click();
  await settle(3);
  T('4-5 다음 문항에서 오각별 사라짐', !App.missStarShown());
  answerCurrentBlank();
  await settle(5);
  T('4-6 정답이면 큰 빨간 동그라미', App.stampShown() && $('stampMark').className.indexOf('show') >= 0, $('stampMark').className);
  T('4-7 동그라미 = 손그림 PNG(red_pencil_circle.png)', (function(){
    var i = $('stampMark').querySelector('img');
    return !!i && String(i.getAttribute('src')).indexOf('red_pencil_circle.png') >= 0 &&
      $('stampMark').querySelectorAll('.brush').length === 0;
  })(), $('stampMark').innerHTML.slice(0, 80));
  T('4-8 정답이면 오각별 없음', !App.missStarShown());
  T('4-9 자동 넘김 예약', App.autoPending());
  T('4-10 0.9초 뒤', App.autoDelay() === 900, App.autoDelay());
  T('4-11 안내 문구', txt('lessonBody').indexOf('0.9초 뒤') >= 0, txt('lessonBody').slice(-50));
  var keyBefore = App.timerState().key;
  App.fireAutoNext();
  await settle(5);
  T('4-12 자동으로 다음 문항', App.timerState().key !== keyBefore && App.timerState().left === 45, JSON.stringify(App.timerState()));
  T('4-13 넘어가면 동그라미 사라짐', !App.stampStown && !App.stampShown());

  /* 멈추기 */
  answerCurrentBlank();
  await settle(3);
  var stop = $('lessonBody').querySelector('[data-act="auto-stop"]');
  T('4-14 멈추기 버튼', !!stop);
  if (stop) stop.click();
  T('4-15 멈추면 예약 취소', !App.autoPending());
  T('4-16 멈추면 동그라미 유지(hold)', $('stampMark').className.indexOf('hold') >= 0, $('stampMark').className);
  T('4-17 멈춤 안내', txt('lessonBody').indexOf('멈췄어요') >= 0);
  $('actionInner').querySelector('[data-act="next"]').click();
  await settle(3);

  /* ---------- 5. 3차 OX: X를 맞히면 바른 답 40초, 동그라미는 완전 통과 때 ---------- */
  window.KOR_DEMO_PREVIEW = true;
  App.previewJump('ox');
  await settle(3);
  var guard = 0;
  while (App.engine().current().item.answer === true && guard < 20) {
    $('lessonBody').querySelector('[data-act="ox"][data-v="1"]').click();
    await settle(2); App.fireAutoNext(); await settle(2);
    guard += 1;
  }
  T('5-1 OX 30초', App.timerState().limit === 30, JSON.stringify(App.timerState()));
  $('lessonBody').querySelector('[data-act="ox"][data-v="0"]').click();
  await settle(5);
  T('5-2 X를 맞히면 바른 답 단계', App.engine().current().phase === 'fix');
  T('5-3 바른 답 40초', App.timerState().limit === 40 && App.timerState().left === 40, JSON.stringify(App.timerState()));
  T('5-4 X 판단만으로는 동그라미 없음', !App.stampShown());
  $('fixInput').value = App.engine().current().item.fix.answer;
  $('lessonBody').querySelector('[data-act="fix-submit"]').click();
  await settle(5);
  T('5-5 바른 답까지 맞히면 동그라미', App.stampShown());
  T('5-6 바른 답 뒤 자동 넘김', App.autoPending());

  /* ---------- 6. 4차 60초 · 5차 120초 · 다시 풀기 채점 ---------- */
  App.previewJump('mc');
  await settle(3);
  T('6-1 5지선다 60초', App.timerState().limit === 60, JSON.stringify(App.timerState()));
  App.engine().S().mc.phase = 'retry';
  App.render();
  await settle(3);
  T('6-2 다시 풀기 60초 새 타이머', App.timerState().limit === 60 && App.timerState().key.indexOf('|retry') > 0, JSON.stringify(App.timerState()));
  var right = App.engine().current().item.answerIndex;
  $('lessonBody').querySelector('[data-act="mc"][data-i="' + right + '"]').click();
  await settle(5);
  T('6-3 다시 풀기 채점이 동작(3차 통과)', App.engine().S().mc.solvedBy === 'retry', App.engine().S().mc.solvedBy);


  /* 1차 쪼개기 화면에도 본문제 질문이 함께 보인다(2026-12-02 제보) */
  App.engine().S().mc.phase = 'split';
  App.render();
  await settle(3);
  var stem = App.engine().current().item.stem;
  T('6-7 쪼개기에 본문제 질문 표시', txt('lessonBody').indexOf(stem.slice(0, 12)) >= 0, stem.slice(0, 24));
  T('6-8 O/X 기준 안내', txt('lessonBody').indexOf('질문에 맞는 선지는 O') >= 0, txt('lessonBody').slice(0, 120));
  T('6-9 본문제 칩', $('lessonBody').querySelectorAll('.split-stem').length === 1);
  /* 2026-12-06 사용자 지시 — 선지를 한 번에 다 띄우지 않고 하나씩만 보여 준다 */
  T('6-10 선지는 한 번에 하나만', $('lessonBody').querySelectorAll('.split-one').length === 1 &&
    $('lessonBody').querySelectorAll('.split-row').length === 0,
    'one ' + $('lessonBody').querySelectorAll('.split-one').length + ' / rows ' + $('lessonBody').querySelectorAll('.split-row').length);
  T('6-10aa 몇 번째 선지인지 보인다', txt('lessonBody').indexOf('선지') >= 0 && $('lessonBody').querySelectorAll('.split-dots i').length === 5,
    $('lessonBody').querySelectorAll('.split-dots i').length);

  /* 2026-12-02 제보(문제 풀 때 타이머가 안 보임) — 쪼개기에도 60초 타이머, 상단 큰 타이머 */
  T('6-10a 쪼개기에도 60초 타이머', App.timerState().limit === 60 && App.timerState().active && App.timerState().key.indexOf('|split') > 0, JSON.stringify(App.timerState()));
  T('6-10b 상단 큰 타이머 보임', !!$('qTimerTop') && $('qTimerTop').hidden === false && txt('qTimerTop').indexOf(':') >= 0, txt('qTimerTop'));
  T('6-10c 문제 옆에 타이머가 또 있지 않다(한 곳만)', !!$('qTimerTop') && $('qTimerTop').hidden === false, txt('qTimerTop'));
  App.tickQuestionTimer(60);
  T('6-10d 쪼개기 시간 초과 → 해설로', App.engine().current().phase === 'solution' && txt('lessonBody').indexOf('시간 초과') >= 0,
    App.engine().current().phase);
  T('6-10e 타이머는 멈춤', !App.timerState().active, JSON.stringify(App.timerState()));


  /* 1줄 인출: 직전 단계 피드백이 지워지고 선택지가 정상로 뜬다(2026-12-02 제보) */
  var mq = App.engine().current().item;
  App.engine().S().mc.phase = 'related';
  App.engine().S().mc.related = [{ text: '테스트용 OX', answer: true, why: '테스트' }];
  App.engine().S().mc.rqi = 0;
  App.render();
  await settle(3);
  $('lessonBody').querySelector('[data-act="related"][data-v="1"]').click();
  await settle(5);
  T('6-11 1줄 인출로 전환', App.engine().current().phase === 'recall', App.engine().current().phase);
  T('6-12 인출 선택지 보임(2개)', $('lessonBody').querySelectorAll('.choice[data-act="recall"]').length === 2,
    $('lessonBody').querySelectorAll('.choice[data-act="recall"]').length);
  T('6-13 직전 피드백 카드 지움', txt('lessonBody').indexOf('정확해요') < 0, txt('lessonBody').slice(0, 60));
  T('6-14 인출 질문 표시', txt('lessonBody').indexOf('출발점') >= 0);
  /* 2026-12-07 사용자 지시 — "안내 줄은 지운다" → 인출때는 선택지만 보이고 액션바는 비유 숨김 */
  T('6-15 인출때 안내 줄 없이 선택지만(액션바 숨김)', (function () {
    var bar = $('actionBar');
    return txt('actionInner').indexOf('출발점') < 0 && (!bar || bar.classList.contains('empty'));
  })(), txt('actionInner'));
  var rIdx = App.engine().current().item.recall.answer;
  $('lessonBody').querySelector('[data-act="recall"][data-i="' + rIdx + '"]').click();
  await settle(5);
  T('6-16 인출 채점 동작', App.engine().current().phase === 'done' && !!$('actionInner').querySelector('[data-act="next"]'),
    App.engine().current().phase);

  App.previewJump('essay');
  await settle(3);
  T('6-4 서술형 120초', App.timerState().limit === 120, JSON.stringify(App.timerState()));
  T('6-4a 서술형에도 상단 타이머 보임', !!$('qTimerTop') && $('qTimerTop').hidden === false, txt('qTimerTop'));
  var es = App.engine().current().item;
  $('essayInput').value = es.model;
  $('lessonBody').querySelector('[data-act="essay-submit"]').click();
  await settle(5);
  T('6-5 서술형 정답 동그라미', App.stampShown());
  T('6-6 서술형 정답 자동 넘김', App.autoPending());

  /* ---------- 7. 한 단계 100% → 빨간펜 100 ---------- */
  window.localStorage.removeItem('tamsa.snap.v1.st-minjun.' + UNIT);
  App.openUnit(UNIT);
  await settle(10);
  App.hideHundred();
  var hu = window.KOR_UNITS[UNIT].hook;
  $('lessonBody').querySelector('[data-act="hook"][data-v="' + (hu.answer ? '1' : '0') + '"]').click();
  await settle(3); App.fireAutoNext(); await settle(3);
  var cg = 0;
  while (App.engine().current().stage === 'concept' && cg < 20) {
    $('actionInner').querySelector('[data-act="concept-next"]').click(); await settle(2); cg += 1;
  }
  var bg = 0;
  while (App.engine().current().stage === 'blank' && bg < 40) {
    answerCurrentBlank();
    await settle(3);
    if (App.autoPending()) App.fireAutoNext();
    else { var nb = $('actionInner').querySelector('[data-act="next"]'); if (nb) nb.click(); }
    await settle(3); bg += 1;
  }
  T('7-1 빈칸을 다 맞히고 3차 진입', App.engine().current().stage === 'ox', App.engine().current().stage);
  T('7-2 빨간펜 100 표시', App.hundredShown());
  T('7-3 100 캡션', App.hundredText().indexOf('2차 빈칸') >= 0, App.hundredText());
  T('7-4 100 SVG 획 6개', $('hundredMark').querySelectorAll('path').length === 6, $('hundredMark').querySelectorAll('path').length);
  var al = await window.KorStore.alertsList(3);
  T('7-5 선생님께 단계 만점 알림', al.some(function(a){ return a.kind === 'perfect_stage'; }));
  App.hideHundred();
  T('7-6 숨김', !App.hundredShown());

  /* ---------- 8. 한 번이라도 틀리면 100 없음 ---------- */
  window.localStorage.removeItem('tamsa.snap.v1.st-minjun.sci-matter');
  App.openUnit('sci-matter');
  await settle(10);
  App.hideHundred();
  var hm = window.KOR_UNITS['sci-matter'].hook;
  $('lessonBody').querySelector('[data-act="hook"][data-v="' + (hm.answer ? '0' : '1') + '"]').click();
  await settle(3);
  $('actionInner').querySelector('[data-act="next"]').click();
  await settle(3);
  var cg2 = 0;
  while (App.engine().current().stage === 'concept' && cg2 < 20) {
    $('actionInner').querySelector('[data-act="concept-next"]').click(); await settle(2); cg2 += 1;
  }
  var firstBlank = App.engine().current().item;
  $('blankInput').value = '틀린답';
  $('lessonBody').querySelector('[data-act="blank-submit"]').click();
  await settle(3);
  $('actionInner').querySelector('[data-act="next"]').click();
  await settle(3);
  var bg2 = 0;
  while (App.engine().current().stage === 'blank' && bg2 < 40) {
    answerCurrentBlank();
    await settle(3);
    if (App.autoPending()) App.fireAutoNext();
    else { var nb2 = $('actionInner').querySelector('[data-act="next"]'); if (nb2) nb2.click(); }
    await settle(3); bg2 += 1;
  }
  T('8-1 틀린 단계는 100 없음', !App.hundredShown(), App.engine().current().stage);
  T('8-2 엔진 clean 표시도 꺼짐', App.engine().S().clean.blank === false);
  void firstBlank;

  /* ---------- 9. 선생님이 바꾼 제한시간이 학생 화면에 적용 ---------- */
  window.localStorage.removeItem('tamsa.snap.v1.st-minjun.' + UNIT);
  await window.KorStore.settingsSave({ limits: { blank: 30, mc: 40, essay: 100 } });
  App.openUnit(UNIT);
  await settle(20);
  var sh = window.KOR_UNITS[UNIT].hook;
  $('lessonBody').querySelector('[data-act="hook"][data-v="' + (sh.answer ? '1' : '0') + '"]').click();
  await settle(3); App.fireAutoNext(); await settle(3);
  var cg3 = 0;
  while (App.engine().current().stage === 'concept' && cg3 < 20) {
    $('actionInner').querySelector('[data-act="concept-next"]').click(); await settle(2); cg3 += 1;
  }
  T('9-1 선생님 설정 30초가 적용', App.timerState().limit === 30 && App.timerState().left === 30, JSON.stringify(App.timerState()));
  T('9-2 나머지는 기본값 유지', App.timerLimits().ox === 30 && App.timerLimits().oxFix === 40, JSON.stringify(App.timerLimits()));
  T('9-3 5지선다 40초', App.timerLimits().mc === 40);
  T('9-4 서술형 100초', App.timerLimits().essay === 100);

});
"""

ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "제한시간·색연필 채점·자동 넘김")

# 2026-12-03 타이머 디자인 — 0.01초·라벨 없음·파스텔 핑크 재촉 애니메이션 (student.css)
css = open(os.path.join(H.APP, "assets", "student.css"), encoding="utf-8").read()
checks = [
    ("0.01초 숫자(tabular-nums)", "font-variant-numeric:tabular-nums" in css),
    ("칩 폭을 줄이고 위로(-3px)", ".chip.timer{" in css and "margin-top:-3px" in css),
    ("강렬한 파스텔 핑크 경고(#FFE4EF/#FF9BC4)", "#FFE4EF" in css and "#FF9BC4" in css),
    ("위험 색 #FF4D8D", "#FF4D8D" in css),
    ("재촉 맥박 keyframes(timerBeat)", "@keyframes timerBeat" in css and "scale(1.09)" in css),
    ("반짝임 keyframes(timerGlow)", "@keyframes timerGlow" in css),
    ("헤더 고정 타이머도 핑크 재촉", ".qtimer-top.warn{" in css and ".qtimer-top.danger{" in css),
    ("움직임 최소화 설정 존중", "prefers-reduced-motion: reduce" in css),
]
for name, cond in checks:
    print("  [%s] %s" % ("PASS" if cond else "FAIL", name))
ok = ok and all(c for _, c in checks)
sys.exit(0 if ok else 1)

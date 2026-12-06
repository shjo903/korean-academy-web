# -*- coding: utf-8 -*-
"""원장님·선생님 미리보기 — 로그인 화면에서 admin 계정으로 열기, 자유 이동, 기록 비저장."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx("index.html")
ctx.eval(H.RUNNER)

TEST_JS = r"""
var App = window.KorApp;
var S = window.KorStore;

runMain(async function(){
  await settle(20);
  T('10-1 로그인 화면', !$('loginView').hidden);
  T('10-2 원장님 열기 링크', !!$('staffToggle') && $('staffLogin').hidden === true);
  $('staffToggle').click();
  T('10-3 비밀번호 칸 열림', $('staffLogin').hidden === false && !!$('staffPw'));

  /* 틀린 비밀번호 */
  $('loginId').value = 'admin'; $('loginId').fire('input');
  $('staffPw').value = '0000';
  $('staffOpen').click();
  await settle(40);
  T('10-4 틀린 비번은 거부', !$('loginErr').hidden && $('loginView').hidden === false, txt('loginErr'));
  T('10-5 미리보기 아님', App.previewOn() === false);

  /* 맞는 비밀번호(데모 관리자 2468) */
  var before = S.demoInfo();
  $('staffPw').value = '2468';
  $('staffOpen').click();
  await settle(80);
  T('10-6 원장님 계정으로 홈 진입', !$('homeView').hidden && App.previewOn() === true);
  T('10-7 이름은 원장님', txt('homeName') === '원장님', txt('homeName'));
  T('10-7b 인사말에 님 중복 없음', txt('greet').indexOf('원장님님') < 0 && txt('greet').indexOf('원장님,') >= 0, txt('greet'));
  T('10-8 미리보기 뱃지', $('previewChip').hidden === false && txt('previewChip').indexOf('미리보기') >= 0);
  T('10-9 저장 안 함 표시', txt('syncChip').indexOf('저장 안 함') >= 0, txt('syncChip'));
  T('10-10 하원 버튼 이름 변경', txt('outBtn').indexOf('미리보기') >= 0, txt('outBtn'));
  /* 2026-12-06 "꽉 찬 화면" — 띠는 접혀 있고 👨‍🏫 칩으로만 연다 */
  T('10-11 미리보기 띠는 접혀 있다', $('demoBanner').hidden === true);
  T('10-11b 저장 안 함 안내는 칩으로 연다', $('previewChip').click ? (function () {
    $('previewChip').click();
    var ok = $('demoBanner').hidden === false && txt('demoText').indexOf('저장되지 않아요') >= 0;
    $('previewChip').click();
    return ok && $('demoBanner').hidden === true;
  })() : false, txt('demoText'));
  T('10-12 게임 바로가기', $('demoGame').hidden === false);

  /* 자유 이동: 3과목·모든 단원 */
  T('10-13 과목 탭 3개', $('subjectTabs').querySelectorAll('[data-sub]').length === 3);
  T('10-14 단원 카드 3개', $('unitList').querySelectorAll('.unit-card').length === 3);

  /* 학습 잠금 없음 */
  App.openUnit('his-prehistory');
  await settle(10);
  T('10-15 학습 진입', !$('lessonView').hidden);
  T('10-16 목록 잠금 없음', txt('listBtn').indexOf('🔒') < 0, txt('listBtn'));
  App.tryList();
  await settle(5);
  T('10-17 자유롭게 목록 복귀', !$('homeView').hidden && $('lessonView').hidden);

  /* 모든 단계 바로 열기 */
  App.openUnit('his-prehistory');
  await settle(5);
  App.previewJump('ox');
  await settle(3);
  T('10-18 3차 바로 열기', App.engine().current().stage === 'ox', App.engine().current().stage);
  T('10-18a 미리보기 3차에도 타이머', App.timerState().limit === 30 && !$('qTimerTop').hidden, JSON.stringify(App.timerState()));
  App.previewJump('blank');
  await settle(3);
  T('10-18b 미리보기 빈칸 45초·상단 타이머', App.timerState().limit === 45 && $('qTimerTop').hidden === false, txt('qTimerTop'));
  App.previewJump('mc');
  await settle(3);
  App.engine().S().mc.phase = 'split';
  App.render();
  await settle(3);
  T('10-18c 미리보기 쪼개기 60초 타이머', App.timerState().limit === 60 && App.timerState().active && $('qTimerTop').hidden === false, txt('qTimerTop'));
  App.previewJump('essay');
  await settle(3);
  T('10-19 5차 바로 열기', App.engine().current().stage === 'essay', App.engine().current().stage);

  /* 채점해도 기록·알림·출석이 남지 않는다 */
  var it = App.engine().current().item;
  $('lessonBody').querySelector('[data-act="essay-submit"]');
  $('essayInput').value = '아무거나';
  $('lessonBody').querySelector('[data-act="essay-submit"]').click();
  await settle(20);
  var after = S.demoInfo();
  T('10-20 채점 기록 저장 안 됨', after.attempts === before.attempts, before.attempts + ' → ' + after.attempts);
  var al = await S.alertsList(1);
  T('10-21 알림 저장 안 됨(코카톡 없음)', al.length === 0, al.length);
  var att = await S.attendanceToday();
  T('10-22 출석 기록 없음', att === null, JSON.stringify(att), txt('attLine'));
  T('10-23 출석 줄 숨김', $('attLine').hidden === true);

  /* 게임 바로 열기 */
  $('demoGame').click();
  await settle(5);
  T('10-24 게임 화면', !$('gameView').hidden, App.state().view);

  /* 미리보기 끝내기 */
  $('demoExit').click();
  await settle(40);
  T('10-25 로그인 화면 복귀', !$('loginView').hidden && App.previewOn() === false);
  T('10-26 미리보기 띠 숨김', $('demoBanner').hidden === true);
  T('10-27 뱃지 숨김', $('previewChip').hidden === true);
  var after2 = S.demoInfo();
  T('10-28 끝낸 뒤에도 기록 그대로', after2.attempts === before.attempts, after2.attempts);
});
"""

ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "원장님 미리보기")

# 모바일 미리보기 띠는 줄 1(안내문·홈·끝내기) + 줄 2(단계 칩)로 최대 2줄 — 2026-12-02 개편
css = open(os.path.join(H.APP, "assets", "base.css"), encoding="utf-8").read()
checks = [
    ("모바일 600px 규칙", "@media (max-width:600px){" in css),
    ("띠를 2줄 그리드로", ".demo-banner{display:grid;grid-template-columns:minmax(0,1fr) auto auto" in css),
    ("단계 칩은 2번째 줄", ".demo-banner .jump{grid-column:1 / -1;grid-row:2" in css),
    ("단계 칩 줄바꿈 없이", "flex-wrap:nowrap;overflow-x:auto" in css),
]
for name, cond in checks:
    print("  [%s] %s" % ("PASS" if cond else "FAIL", name))
ok = ok and all(c for _, c in checks)
sys.exit(0 if ok else 1)

# -*- coding: utf-8 -*-
"""🧭 나가기(직전 화면) vs 🏠(홈 직행) — 2026-12-03 z7

사용자 지정
 · "나가기하면 그 직전화면으로 나가고 홈아이콘을 클릭하면 홈화면으로"
 · ← 나가기: 개별 게임·끝판왕 플레이 → 게임 묶음 / 게임 묶음 → 직전 진입 화면(단원 학습 또는 홈)
             / 단원 학습·대백과·리포트 → 홈
 · 🏠: 게임 중·게임 묶음·학습 중·대백과 어디서든 즉시 홈
       (단, 학습 중 잠금은 기존 규칙 그대로 — ← 목록과 같은 안내)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx("index.html")
ctx.eval(H.RUNNER)

TEST_JS = r"""
var App = window.KorApp;
var unit = window.KOR_UNITS['his-prehistory'];

runMain(async function(){
  await settle(20);
  $('loginId').value = 'minjun';
  $('loginId').fire('input');
  App.pins('1234');
  $('loginBtn').click();
  await settle(90);
  T('N0-1 홈 진입', !$('homeView').hidden);
  function homeBtns() { return document.querySelectorAll('[data-home]'); }
  T('N0-2 🏠 버튼이 학습·게임·대백과·리포트 헤더에 있다', homeBtns().length >= 4,
    homeBtns().length + '개');
  function inGame() { return !$('gameView').hidden; }
  function atMenu() { return inGame() && $('gameBody').querySelectorAll('[data-game]').length >= 6; }
  function inLesson() { return !$('lessonView').hidden; }

  /* =====================================================================
     1. 홈 → 단원 카드 🎮 → 게임 묶음 → ← 나가기 = 홈(직전 화면)
     ===================================================================== */
  App.setSubject('his');
  await settle(6);
  $('unitList').querySelector('[data-game="his-prehistory"]').click();
  await settle(6);
  T('N1-1 홈의 🎮로 게임 묶음이 열린다', atMenu() && App.gameFrom() === 'home', App.gameFrom());
  $('gameBack').click();
  await settle(4);
  T('N1-2 홈에서 들어왔으면 ← 나가기는 홈으로', !$('homeView').hidden && !inGame(), txt('gameBack'));

  /* =====================================================================
     2. 단원 학습 → 🎮 게임 → 게임 묶음 → ← 나가기 = 그 단원 학습 화면
     ===================================================================== */
  App.openUnit('his-prehistory');
  await settle(20);
  T('N2-1 단원 학습 화면', inLesson() && txt('lessonTitle').indexOf('선사') >= 0, txt('lessonTitle'));
  App.openGameMenu(unit);
  await settle(5);
  T('N2-2 학습 중 게임 묶음 — 직전 화면은 학습', atMenu() && App.gameFrom() === 'lesson', App.gameFrom());
  $('gameBack').click();
  await settle(6);
  T('N2-3 ← 나가기 → 홈이 아니라 그 단원 학습 화면', inLesson() && !$('homeView').hidden === false &&
    txt('lessonTitle').indexOf('선사') >= 0 && !!$('lessonBody').innerHTML.length,
    txt('lessonTitle') + ' / ' + txt('gameBack'));
  T('N2-4 학습 화면이 그대로 이어져 있다(본문 있음)', $('lessonBody').innerHTML.length > 40);

  /* =====================================================================
     3. 개별 게임 플레이 → ← 나가기 = 게임 묶음 (홈 아님)
     ===================================================================== */
  var games = ['match', 'timeline', 'sprint', 'balloon', 'memory', 'hangman', 'tictactoe'];
  var bad = [];
  for (var gi = 0; gi < games.length; gi++) {
    App.openGameMenu(unit);
    await settle(3);
    $('gameBody').querySelector('[data-game="' + games[gi] + '"]').click();
    await settle(5);
    if (atMenu()) { bad.push(games[gi] + ':시작안됨'); continue; }
    $('gameBack').click();
    await settle(4);
    if (!atMenu()) bad.push(games[gi] + ':묶음아님');
  }
  T('N3-1 일곱 게임 모두 ← 나가기 → 게임 묶음', bad.length === 0, bad.join(',') || '7/7');

  /* =====================================================================
     4. 게임 중 🏠 = 즉시 홈
     ===================================================================== */
  App.openGameMenu(unit);
  await settle(3);
  $('gameBody').querySelector('[data-game="match"]').click();
  await settle(5);
  $('gameView').querySelector('[data-home]').click();
  await settle(4);
  T('N4-1 게임 중 🏠 → 바로 홈', !$('homeView').hidden && !inGame(), txt('homeTitle'));

  /* 게임 묶음에서 🏠 → 홈 */
  App.setSubject('his');
  await settle(6);
  $('unitList').querySelector('[data-game="his-prehistory"]').click();
  await settle(5);
  $('gameView').querySelector('[data-home]').click();
  await settle(4);
  T('N4-2 게임 묶음에서 🏠 → 홈', !$('homeView').hidden && !inGame());

  /* =====================================================================
     5. 끝판왕 — ← 나가기 = 게임 묶음, 🏠 = 홈
     ===================================================================== */
  App.openGameMenu(unit);
  await settle(3);
  App.startFinale(unit);
  await settle(5);
  App.leaveGame();
  await settle(5);
  T('N5-1 끝판왕 중 ← 나가기 → 게임 묶음', atMenu() && App.finaleState() === null, txt('gameBack'));
  T('N5-2 끝판왕을 그만두면 안내가 뜬다', txt('toast').indexOf('끝판왕을 그만뒀어요') >= 0, txt('toast'));
  App.startFinale(unit);
  await settle(5);
  $('gameView').querySelector('[data-home]').click();
  await settle(4);
  T('N5-3 끝판왕 중 🏠 → 홈', !$('homeView').hidden && App.finaleState() === null);

  /* =====================================================================
     6. 학습 중 🏠 — 잠금은 기존 규칙 그대로(안내만)
     ===================================================================== */
  App.openUnit('his-prehistory');
  await settle(15);
  $('lessonView').querySelector('[data-home]').click();
  await settle(4);
  T('N6-1 학습 중(잠금) 🏠 → ← 목록과 같은 잠금 안내', inLesson() &&
    txt('toast').indexOf('학습 중에는 목록으로 나갈 수 없어요') >= 0, txt('toast'));

  /* =====================================================================
     7. 대백과 🏠 → 홈
     ===================================================================== */
  App.openEncy();
  await settle(5);
  T('N7-1 대백과 열림', !$('encyView').hidden);
  $('encyView').querySelector('[data-home]').click();
  await settle(4);
  T('N7-2 대백과 🏠 → 홈', !$('homeView').hidden && $('encyView').hidden);

  /* =====================================================================
     8. 학습 화면의 ← 목록도 한 단계 위(홈) — 잠금 규칙은 그대로
     ===================================================================== */
  App.home();
  await settle(4);
  App.openUnit('his-prehistory');
  await settle(15);
  $('listBtn').click();
  await settle(4);
  T('N8-1 학습 중 ← 목록은 잠금 안내(기존 규칙)', inLesson() &&
    txt('toast').indexOf('학습 중에는 목록으로 나갈 수 없어요') >= 0, txt('toast'));
  T('N8-2 잠금 중에는 홈으로 나가지 않는다(🏠 포함 같은 규칙)', inLesson() && $('homeView').hidden);
  /* =====================================================================
     9. 결과 화면의 「게임 목록」 버튼 = 게임 묶음
     ===================================================================== */
  var u = window.KOR_UNITS['sci-matter'];
  App.startGame('sprint', u);
  await settle(6);
  for (var i = 0; i < 40 && !App.game().isDone(); i++) { App.game().answer('zzz'); App.advanceSprint(); }
  await settle(4);
  App.openGameMenu(u);             /* 결과 화면 → 모음 */
  await settle(4);
  T('N9-1 결과 뒤 모음은 게임 카드가 보인다', $('gameBody').querySelectorAll('[data-game]').length >= 6);
  App.startGame('match', u);
  await settle(5);
  App.matchFinish('time');
  await settle(4);
  var menuBtn = $('gameBody').querySelector('[data-g="menu"]');
  T('N9-2 결과 화면에 「게임 목록」 버튼', !!menuBtn);
  menuBtn.click();
  await settle(4);
  T('N9-3 「게임 목록」 → 홈이 아니라 게임 묶음', !$('gameView').hidden &&
    $('gameBody').querySelectorAll('[data-game]').length >= 6 && $('homeView').hidden,
    $('gameBody').querySelectorAll('[data-game]').length + '개');

  /* =====================================================================
     10. 암기 빈칸 스피드 — 힌트 없음
     ===================================================================== */
  App.startGame('sprint', window.KOR_UNITS['his-prehistory']);
  await settle(6);
  var sit = App.game().current();
  T('N10-1 스피드 화면에 힌트(tip) 표시가 없다', txt('gameBody').indexOf('힌트') < 0 &&
    !$('gameBody').querySelector('.sprint-tip'), sit && sit.tip ? ('원래 힌트: ' + sit.tip) : '힌트 없음');
  T('N10-2 스피드 문항 타이머는 7초', App.gClockState().limit === 7, App.gClockState().limit);
});
"""

ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "나가기(직전 화면) vs 🏠(홈 직행)")
sys.exit(0 if ok else 1)

# -*- coding: utf-8 -*-
"""🔁 개별 게임 2판 — 게임 모음에서 고른 게임은 1판 요약 뒤 2판으로 이어지고, 두 판 합계를 보여 준다.

2026-12-03 사용자 지정: "개별 게임을 선택해 시작하면 1판으로 끝나지 않고 2판(2라운드) 이어서
플레이되도록 하세요(1/2판 끝나면 잠깐 요약 후 2/2판 자동 진입, 2판 합산/평균 또는 1,000점 기준
점수 산출)." · 👑 끝판왕은 레지스트리 게임을 각 1판씩 도는 판이라 2판 흐름을 타지 않는다.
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
  T('S0-1 홈 진입', !$('homeView').hidden, txt('homeName'));

  /* ---------- 1. 메뉴 카드로 시작하면 2판짜리 판이 열린다 ---------- */
  App.openGameMenu(unit);
  await settle(5);
  T('S1-1 모음 화면에서는 아직 2판 진행 없음', App.soloState() === null);
  $('gameBody').querySelector('[data-game="match"]').click();
  await settle(5);
  var s0 = App.soloState();
  T('S1-2 개별 게임을 시작하면 2판 진행이 열린다', !!s0 && s0.type === 'match' && s0.round === 0 && s0.done === false,
    JSON.stringify(s0));

  /* ---------- 2. 1판이 끝나면 1/2판 요약 → 잠시 뒤 2판 자동 시작 ---------- */
  App.matchFinish('time');
  await settle(3);
  var b1 = txt('gameBody');
  T('S2-1 1판이 끝나면 1/2판 요약이 뜬다', b1.indexOf('1 / 2판') >= 0 && b1.indexOf('1,000점 환산') >= 0 &&
    !!$('gameBody').querySelector('[data-solonext]'), b1.slice(0, 90));
  T('S2-2 요약에 1판 점수·환산 점수가 있다', App.soloState().round === 1 &&
    typeof App.soloState().rounds[0].raw === 'number' && typeof App.soloState().rounds[0].total === 'number',
    JSON.stringify(App.soloState()));
  T('S2-3 2판은 아직 시작 전 — 결과 화면이 아니다', $('gameBody').querySelectorAll('[data-g]').length === 0);
  /* 자동 넘김(1.8초) 타이머는 DOM 스텁에서 돌지 않으므로, 같은 함수(soloNext)로 2판 진입을 확인한다 */
  T('S2-4 자동 넘김 시간은 1.8초', App.soloSummaryMs() === 1800, App.soloSummaryMs());
  App.soloNext();
  await settle(4);
  var s2 = App.soloState();
  T('S2-4b 2판이 시작된다(같은 게임 새 판)', App.gameType() === 'match' && !!App.game() && !App.game().isDone() &&
    s2.round === 1 && s2.done === false, App.gameType() + ' / round ' + s2.round + ' / game ' + (App.game() ? String(App.game().isDone()) : 'null'));
  T('S2-5 2판은 새 판(점수 0부터)', App.game().score() === 0 && txt('gScore').indexOf('0') >= 0, txt('gScore'));

  /* ---------- 3. 2판까지 끝나면 두 판 합계 카드 ---------- */
  App.game().state.score = 700;
  App.matchFinish('time');
  await settle(3);
  var b3 = txt('gameBody');
  T('S3-1 2판이 끝나면 게임 결과 화면', b3.indexOf('60초 종료') >= 0 || b3.indexOf('점!') >= 0, b3.slice(0, 70));
  T('S3-2 결과 아래에 두 판 요약 카드(1판·2판·합계)', b3.indexOf('2판 결과') >= 0 &&
    b3.indexOf('1판') >= 0 && b3.indexOf('2판') >= 0 && b3.indexOf('합계') >= 0 &&
    b3.indexOf('평균 환산') >= 0, b3.slice(-160));
  var s3 = App.soloState();
  T('S3-3 두 판 점수가 모두 기록된다', s3.done === true && s3.rounds.length === 2, JSON.stringify(s3));
  T('S3-4 요약 카드에 1판·2판 점수가 숫자로 보인다', !!$('gameBody').querySelector('.solo-two .st-row'));
  T('S3-5 다시/게임 목록/학습 목록 버튼은 그대로', $('gameBody').querySelectorAll('[data-g]').length === 3,
    $('gameBody').querySelectorAll('[data-g]').length);
  T('S3-6 헤더 점수 칩은 두 판 합계', txt('gameScore') === App.comma(s3.rounds[0].raw + s3.rounds[1].raw) + '점',
    txt('gameScore') + ' / ' + App.comma(s3.rounds[0].raw + s3.rounds[1].raw));

  /* ---------- 4. 「한 번 더」는 다시 2판짜리 새 판 ---------- */
  App.openGameMenu(unit);
  await settle(3);
  T('S4-1 모음으로 나오면 2판 진행이 정리된다', App.soloState() === null);
  $('gameBody').querySelector('[data-game="sprint"]').click();
  await settle(5);
  var gs = App.game();
  for (var i = 0; i < 40 && !gs.isDone(); i++) { gs.answer(gs.current() ? gs.current().a : 'zzz'); App.advanceSprint(); }
  await settle(3);
  T('S4-2 스피드도 1판을 끝내면 1/2판 요약', txt('gameBody').indexOf('1 / 2판') >= 0 && App.soloState().round === 1,
    txt('gameBody').slice(0, 80));
  $('gameBody').querySelector('[data-solonext]').click();
  await settle(4);
  T('S4-3 「2판 바로 시작」을 누르면 바로 2판', App.gameType() === 'sprint' && App.game().state.idx === 0 &&
    App.soloState().round === 1 && !App.game().isDone(), App.game().state.idx + ' / ' + App.soloState().round);
  var gs2 = App.game();
  for (var j = 0; j < 40 && !gs2.isDone(); j++) { gs2.answer('zzz'); App.advanceSprint(); }
  await settle(3);
  T('S4-4 2판 결과에 두 판 요약', txt('gameBody').indexOf('2판 결과') >= 0 && App.soloState().done === true,
    txt('gameBody').slice(-120));
  $('gameBody').querySelector('[data-g="again"]').click();
  await settle(5);
  T('S4-5 「한 번 더」는 다시 1판부터 새 2판', App.soloState() && App.soloState().round === 0 &&
    App.soloState().done === false && App.gameType() === 'sprint', JSON.stringify(App.soloState()));

  /* ---------- 5. 끝판왕은 게임마다 1판씩 — 2판 흐름을 타지 않는다 ---------- */
  App.openGameMenu(unit);
  await settle(3);
  App.startFinale(unit);
  await settle(5);
  T('S5-1 끝판왕을 열면 개별 2판 진행은 정리된다', App.soloState() === null && !!App.finaleState());
  var t0 = App.gameType();
  if (t0 === 'match') App.matchFinish('time');
  else if (t0 === 'timeline') App.timelineTimeout();
  else if (t0 === 'balloon') App.balloonFinish('gone');
  else if (t0 === 'memory') App.memoryTimeout();
  else if (t0 === 'tictactoe') App.tttFinish();
  else if (t0 === 'hangman') { for (var k = 0; k < 10 && !App.game().isDone(); k++) { App.hangTimeout(); App.hangNext(); } }
  else { var g3 = App.game(); for (var m = 0; m < 40 && !g3.isDone(); m++) { g3.answer('zzz'); App.advanceSprint(); } }
  await settle(3);
  T('S5-2 끝판왕 스테이지는 2판 요약이 아니라 스테이지 요약', txt('gameBody').indexOf('스테이지 1 / 7') >= 0 &&
    txt('gameBody').indexOf('1 / 2판') < 0, txt('gameBody').slice(0, 80));
  App.clearFinale();
  App.openGameMenu(unit);
  await settle(3);

  /* ---------- 6. 중간에 나가면 2판 진행이 남지 않는다 ---------- */
  $('gameBody').querySelector('[data-game="memory"]').click();
  await settle(5);
  App.leaveGame();
  await settle(4);
  T('S6-1 게임에서 나가면 2판 진행이 정리되고 모음으로', App.soloState() === null &&
    $('gameBody').querySelectorAll('[data-game]').length === 7,
    $('gameBody').querySelectorAll('[data-game]').length);
});
"""

ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "개별 게임 2판")
sys.exit(0 if ok else 1)

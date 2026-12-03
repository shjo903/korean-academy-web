# -*- coding: utf-8 -*-
"""👑 게임 끝판왕 화면 — 메뉴 마지막 카드 · 스테이지 연속 진행 · 요약 · 결과 · 랭킹."""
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
  $('loginId').value = 'minjun';
  $('loginId').fire('input');
  App.pins('1234');
  $('loginBtn').click();
  await settle(80);
  T('K1-1 홈 진입', !$('homeView').hidden && txt('homeName') === '김민준', txt('homeName'));

  /* ---------- 메뉴 마지막 카드 ---------- */
  var unit = window.KOR_UNITS['his-prehistory'];
  App.openGameMenu(unit);
  await settle(5);
  var card = $('gameBody').querySelector('[data-finale]');
  T('K2-1 게임 모음 마지막에 👑 끝판왕 카드', !!card && txt('gameBody').indexOf('게임 끝판왕') >= 0);
  T('K2-2 카드는 개별 게임 7개 + 끝판왕 1개', $('gameBody').querySelectorAll('[data-game]').length === 7 && $('gameBody').querySelectorAll('.gm-card').length === 7,
    $('gameBody').querySelectorAll('[data-game]').length + ' / ' + $('gameBody').querySelectorAll('.gm-card').length);
  T('K2-3 만점 7,000점 안내', txt('gameBody').indexOf('7,000') >= 0, card ? card.textContent : '');
  var cards = $('gameBody').querySelector('.gm-grid').querySelectorAll('[data-game]');
  T('K2-4 끝판왕 카드가 맨 마지막에 온다',
    txt('gameBody').indexOf('게임 끝판왕') > txt('gameBody').indexOf('코카와 틱택토'), cards.length + '개 게임 카드 뒤');

  /* ---------- 시작 (2026-12-03 — 순서는 매번 랜덤, 각 게임 1번씩) ---------- */
  card.click();
  await settle(5);
  var f = App.finaleState();
  var uniq = {};
  if (f) f.stages.forEach(function(t){ uniq[t] = 1; });
  T('K3-1 끝판왕 시작 — 7게임을 랜덤 순서로 하나씩', !!f && f.stages.length === 7 &&
    Object.keys(uniq).length === 7 && f.stages.indexOf('tictactoe') >= 0 && f.stages.indexOf('timeline') >= 0,
    JSON.stringify(f && f.stages));
  T('K3-2 헤더에 1/7', txt('gameTitle').indexOf('1/7') >= 0, txt('gameTitle'));
  T('K3-3 첫 스테이지의 실제 게임 엔진이 돌아간다', !!f && App.gameType() === f.stages[0] && !!App.game(),
    App.gameType() + ' / ' + (f ? f.stages[0] : ''));

  /* ---------- 스테이지마다 요약 → 자동 다음 (순서에 맞춰 끝낸다) ---------- */
  function endStage(type){
    if (type === 'match') App.matchFinish('time');
    else if (type === 'timeline') App.timelineTimeout();
    else if (type === 'sprint') { var g0 = App.game(); for (var i = 0; i < 40 && !g0.isDone(); i++) { g0.answer('zzz'); App.advanceSprint(); } }
    else if (type === 'balloon') App.balloonFinish('gone');
    else if (type === 'memory') App.memoryTimeout();
    else if (type === 'hangman') { for (var k = 0; k < 10 && !App.game().isDone(); k++) { App.hangTimeout(); App.hangNext(); } }
    else if (type === 'tictactoe') App.tttFinish();
  }
  var order = f.stages.slice(), stageOk = [], sumOk = [];
  for (var si = 0; si < 7; si++) {
    var now = App.finaleState();
    if (App.gameType() !== now.stages[si]) { stageOk.push('x' + (si + 1)); }
    endStage(now.stages[si]);
    await settle(3);
    var body1 = txt('gameBody');
    if (body1.indexOf('스테이지 ' + (si + 1) + ' / 7') < 0 || body1.indexOf('정확도') < 0 || body1.indexOf('/ 1,000') < 0) stageOk.push('?' + (si + 1));
    if (body1.indexOf('지금까지') < 0 && si < 6) sumOk.push(si + 1);
    App.finaleNext();
    await settle(3);
  }
  T('K4-1 스테이지마다 요약(스테이지 n / 7 · 정확도 · / 1,000)', stageOk.length === 0, stageOk.join(',') || '7/7');
  T('K4-2 요약에 1,000점 만점 표기', txt('gameBody').indexOf('/ 1,000') >= 0 || txt('gameBody').indexOf('/ 7,000') >= 0);
  T('K4-3 순서가 바뀌어도 7스테이지를 순서대로 끝낸다', App.finaleState() && App.finaleState().done === true,
    JSON.stringify(order));

  /* ---------- 결과 · 랭킹 ---------- */
  var res = App.finaleResult();
  T('K5-1 7개 스테이지 점수가 모두 쌓였다', !!res && res.results.length === 7, JSON.stringify(res && res.results.length));
  T('K5-2 결과 화면 — 총점 / 7,000점', txt('gameBody').indexOf('/ 7,000점') >= 0, txt('gameBody').slice(0, 90));
  T('K5-3 결과 화면 — 클리어 스테이지', txt('gameBody').indexOf('클리어') >= 0);
  T('K5-4 결과 화면 — 스테이지별 점수', $('gameBody').querySelectorAll('.finale-rows .rank-row').length === 7,
    $('gameBody').querySelectorAll('.finale-rows .rank-row').length);
  T('K5-5 랭킹 보드에 내 기록', txt('gameBody').indexOf('랭킹') >= 0 && txt('gameBody').indexOf('김민준') >= 0, txt('gameBody').slice(-160));
  var rk = App.rankOf('his-prehistory');
  T('K5-6 랭킹 저장(총점·클리어·스테이지·시간)', rk.length === 1 && rk[0].stages === 7 && typeof rk[0].seconds === 'number',
    JSON.stringify(rk));
  T('K5-7 한 판 더·게임 목록·학습 목록 버튼', $('gameBody').querySelectorAll('[data-g]').length === 2 && !!$('gameBody').querySelector('[data-fagain]'),
    $('gameBody').querySelectorAll('[data-g]').length);
  /* 학습 기록에도 한 줄 남는다 */
  var att = await S.myAttempts(1);
  T('K5-8 끝판왕 기록이 학습 기록에도 저장', att.some(function(a){ return a.item_id === 'his-prehistory-finale' && a.fmt === 'finale'; }),
    att.length + '건');

  /* ---------- 한 판 더 / 중도 그만 ---------- */
  $('gameBody').querySelector('[data-fagain]').click();
  await settle(5);
  T('K5-9 한 판 더 — 다시 1번 스테이지부터(순서는 새로 섞인다)', !!App.finaleState() && !App.finaleState().done &&
    App.gameType() === App.finaleState().stages[0] && txt('gameTitle').indexOf('1/7') >= 0,
    App.gameType() + ' / ' + JSON.stringify(App.finaleState() && App.finaleState().stages));
  App.matchFinish('time');
  await settle(3);
  App.leaveGame();
  await settle(5);
  /* 2026-12-03 z7 — 끝판왕도 나가면 게임 모음 메뉴로(홈으로 튕기지 않는다) */
  T('K5-10 중도에 그만두면 지금까지 기록하고 게임 모음으로', !$('gameView').hidden &&
    $('gameBody').querySelectorAll('[data-game]').length >= 6 && App.finaleState() === null, txt('toast'));
  T('K5-11 중도 기록도 랭킹에 남는다', App.rankOf('his-prehistory').length === 1);
});
"""
ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "끝판왕 화면")
sys.exit(0 if ok else 1)

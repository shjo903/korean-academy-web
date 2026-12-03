# -*- coding: utf-8 -*-
"""새 게임 3종 화면 + 폰(390×844) 확인 (2026-12-03).

① 게임 고르기 화면 — 참고 이미지처럼 게임별 파스텔 카드 + 미리보기 그림 + PLAY! + 코카
② 🃏 카드 뒤집기 · ③ 🍫 코카 간식 행맨 · ④ ⭕❌ 코카와 틱택토 — 실제 index.html DOM으로 플레이
⑤ 폰 390×844 에서 카드 2열·칩 5열·보드 폭·과목별 파스텔 주색상이 지켜지는지 CSS/마크업 점검
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx("index.html")
ctx.eval(H.RUNNER)

TEST_JS = r"""
var App = window.KorApp, U = window.KorUtil;
var unit = window.KOR_UNITS['his-prehistory'];
var sci = window.KOR_UNITS['sci-matter'];

runMain(async function(){
  await settle(20);
  $('loginId').value = 'minjun';
  $('loginId').fire('input');
  App.pins('1234');
  $('loginBtn').click();
  await settle(90);
  T('7-0 홈 진입', !$('homeView').hidden);

  /* ---------- 게임 고르기 화면 (2026-12-03 디자인 개편) ---------- */
  App.openGameMenu(unit);
  await settle(5);
  T('7-1 게임 화면', !$('gameView').hidden && $('gameTitle').textContent.indexOf('선사') >= 0, txt('gameTitle'));
  var cards = $('gameBody').querySelectorAll('[data-game]');
  T('7-2 역사 단원은 7가지(짝·연표·스피드·풍선·카드·행맨·틱택토)', cards.length === 7,
    Array.prototype.map.call(cards, function(c){ return c.getAttribute('data-game'); }).join(','));
  T('7-3 안내 문구 7가지', txt('gameSub').indexOf('7가지') >= 0, txt('gameSub'));
  var order = Array.prototype.map.call(cards, function(c){ return c.getAttribute('data-game'); }).join(',');
  T('7-4 카드 순서 — 새 게임 3종이 뒤에 붙는다', order === 'match,timeline,sprint,balloon,memory,hangman,tictactoe', order);
  T('7-5 카드는 파스텔 카드(.gm-card) 그리드', $('gameBody').querySelectorAll('.gm-grid .gm-card').length === 7 &&
    $('gameBody').querySelectorAll('.gm-card').length === 7);
  T('7-6 카드마다 이름 띠 + 미리보기 + PLAY! + 최고 기록', (function(){
    var ok = true;
    Array.prototype.forEach.call(cards, function(c){
      if (!c.querySelector('.gm-band')) ok = false;
      if (!c.querySelector('.gm-art .ga')) ok = false;
      if (!c.querySelector('.gm-play') || c.querySelector('.gm-play').textContent.trim() !== 'PLAY!') ok = false;
      if (!c.querySelector('.gm-best')) ok = false;
    });
    return ok;
  })(), cards.length ? cards[0].querySelector('.gm-play').textContent : 'none');
  T('7-7 게임마다 파스텔 포인트 1색(tone-*)', (function(){
    var tones = {};
    Array.prototype.forEach.call(cards, function(c){
      var m = String(c.className).match(/tone-[a-z]+/);
      if (m) tones[m[0]] = 1;
    });
    return Object.keys(tones).length === 7;
  })(), Array.prototype.map.call(cards, function(c){ return c.className; }).join(' | ').slice(0, 200));
  T('7-8 머리말에 코카 마스코트', !!$('gameBody').querySelector('.gm-head img') &&
    $('gameBody').querySelector('.gm-head img').getAttribute('src').indexOf('mascot-coka') >= 0);
  T('7-9 새 게임 카드 설명은 짧게', $('gameBody').textContent.indexOf('20초 외우고') >= 0 &&
    $('gameBody').textContent.indexOf('간식을 지키며') >= 0 && $('gameBody').textContent.indexOf('초성으로 한 줄') >= 0,
    $('gameBody').textContent.slice(0, 120));
  var sciCards = (function(){ App.openGameMenu(sci); return $('gameBody').querySelectorAll('[data-game]'); })();
  T('7-10 연표가 없는 과학은 6가지', sciCards.length === 6, sciCards.length);

  /* ---------- 🃏 카드 뒤집기 — 20초 외우기 먼저 ---------- */
  App.openGameMenu(unit);
  await settle(3);
  $('gameBody').querySelector('[data-game="memory"]').click();
  await settle(5);
  T('7-11 카드 뒤집기 화면', App.gameType() === 'memory' && $('gameBody').querySelectorAll('[data-mem]').length === 12,
    App.gameType() + ' / ' + $('gameBody').querySelectorAll('[data-mem]').length);
  var mg = App.game();
  T('7-11a 시작하면 20초 외우기 — 12장 모두 앞면', mg.state.phase === 'preview' &&
    Array.prototype.every.call($('gameBody').querySelectorAll('[data-mem]'), function(c){ return c.textContent !== '?'; }) &&
    $('gameBody').querySelectorAll('.mem-card.up.preview').length === 12,
    mg.state.phase + ' / ' + $('gameBody').querySelectorAll('.mem-card.up.preview').length);
  T('7-11b 외우기 카운트다운 + 「바로 시작 ▶」', !!$('memPrev') && txt('gameBody').indexOf('외우기') >= 0 &&
    App.gClockState().active && App.gClockState().limit === 20 && !!$('gameBody').querySelector('[data-memgo]'),
    txt('memPrev') + ' / ' + (App.gClockState().limit) + '초');
  T('7-11c 외우는 동안에는 카드를 눌러도 뒤집히지 않는다', $('gameBody').querySelectorAll('[data-mem][disabled]').length === 12,
    $('gameBody').querySelectorAll('[data-mem][disabled]').length);
  $('gameBody').querySelector('[data-memgo]').click();
  await settle(4);
  T('7-12 「바로 시작 ▶」 → 카드가 모두 뒤집힌다(? 12장)', mg.state.phase === 'play' &&
    Array.prototype.every.call($('gameBody').querySelectorAll('[data-mem]'), function(c){ return c.textContent === '?'; }) &&
    App.gClockState().limit === 45 && $('gameBody').querySelectorAll('[data-mem][disabled]').length === 0,
    mg.state.phase + ' / ' + (App.gClockState().limit) + '초');
  T('7-13 남은 짝·시도·시간 표시(12문제·세트 표시)', txt('gameBody').indexOf('짝 0 / 12') >= 0 &&
    txt('gameBody').indexOf('시도 0번') >= 0 && txt('gameBody').indexOf('1/2세트') >= 0 &&
    !!$('memTime') && !!$('memClock'), txt('gameBody').slice(0, 80));
  function pairIdx(g, pid){ var o = []; g.cards.forEach(function(c,i){ if (c.pid === pid) o.push(i); }); return o; }
  var p0 = pairIdx(mg, mg.cards[0].pid);
  $('gameBody').querySelector('[data-mem="' + p0[0] + '"]').click();
  await settle(2);
  T('7-14 첫 장을 뒤집으면 글자가 보인다', $('gameBody').querySelector('[data-mem="' + p0[0] + '"]').textContent !== '?' &&
    $('gameBody').querySelector('[data-mem="' + p0[0] + '"]').classList.contains('up'),
    $('gameBody').querySelector('[data-mem="' + p0[0] + '"]').className);
  $('gameBody').querySelector('[data-mem="' + p0[1] + '"]').click();
  await settle(2);
  T('7-15 짝이 맞으면 파스텔 하이라이트로 유지', mg.state.matched === 1 &&
    $('gameBody').querySelector('[data-mem="' + p0[0] + '"]').classList.contains('matched') &&
    $('gameBody').querySelector('[data-mem="' + p0[1] + '"]').classList.contains('matched'),
    $('gameBody').querySelector('[data-mem="' + p0[0] + '"]').className);
  T('7-16 짝 1 / 12 · 100점', txt('gameBody').indexOf('짝 1 / 12') >= 0 && txt('gScore').indexOf('100') >= 0, txt('gScore'));
  /* 0.32초 반짝임이 끝난 뒤(테스트는 바로 호출) 보드가 열린다 */
  T('7-16b 반짝임 중에는 보드가 잠겨 있다', $('gameBody').querySelectorAll('[data-mem][disabled]').length === 12,
    $('gameBody').querySelectorAll('[data-mem][disabled]').length);
  App.memoryUnlock();
  await settle(1);
  T('7-16c 반짝임이 끝나면 다시 누를 수 있다', $('gameBody').querySelectorAll('[data-mem][disabled]').length === 2,
    $('gameBody').querySelectorAll('[data-mem][disabled]').length);
  /* 틀린 짝 */
  var wa = -1, wb = -1;
  for (var i = 0; i < mg.cards.length && wa < 0; i++) {
    if (mg.cards[i].matched) continue;
    for (var j = i + 1; j < mg.cards.length; j++) {
      if (!mg.cards[j].matched && mg.cards[j].pid !== mg.cards[i].pid) { wa = i; wb = j; break; }
    }
  }
  $('gameBody').querySelector('[data-mem="' + wa + '"]').click();
  $('gameBody').querySelector('[data-mem="' + wb + '"]').click();
  await settle(3);
  T('7-17 틀린 두 장은 빨간으로 잠깐 보여 준다', mg.state.misses === 1 &&
    $('gameBody').querySelectorAll('.mem-card.bad').length === 2, '헛짚음 ' + mg.state.misses);
  App.memoryResolveWrong();
  await settle(2);
  T('7-17b 잠깐 뒤 두 장이 다시 뒤집히고 보드가 열린다', mg.state.open.length === 0 &&
    $('gameBody').querySelectorAll('.mem-card.bad').length === 0 &&
    $('gameBody').querySelectorAll('[data-mem][disabled]').length === 2);
  /* 끝까지 — 1세트(6쌍)를 맞히면 2세트 외우기(8초)로 넘어가고, 2세트까지 맞혀야 1판이 끝난다 */
  var guard = 0, sawSet2 = false;
  while (!App.game().isDone() && guard < 40) {
    var g2 = App.game();
    if (g2.state.phase === 'preview') {
      if (g2.state.setIdx === 1 && !sawSet2) {
        sawSet2 = true;
        App.memoryNextSet();                     /* 1세트 클리어 뒤 2세트 외우기(8초) — 화면 타이머는 테스트가 직접 */
        await settle(2);
        T('7-17c 1세트를 다 맞히면 2세트 외우기(8초) 배너 — 바로 시작 가능',
          txt('gameBody').indexOf('2세트') >= 0 && App.gClockState().limit === 8 &&
          !!$('gameBody').querySelector('[data-memgo]'), txt('gameBody').slice(0, 90));
      }
      App.memoryStartPlay();
      await settle(1);
      continue;
    }
    var left = -1;
    for (var k = 0; k < g2.cards.length; k++) if (!g2.cards[k].matched) { left = k; break; }
    if (left < 0) break;
    var pp = pairIdx(g2, g2.cards[left].pid);
    $('gameBody').querySelector('[data-mem="' + pp[0] + '"]').click();
    $('gameBody').querySelector('[data-mem="' + pp[1] + '"]').click();
    await settle(2);
    if (!App.game().isDone()) App.memoryUnlock();
    guard += 1;
  }
  T('7-17d 2세트까지 12문제를 맞히면 1판 완료', sawSet2 && App.game().isDone() &&
    App.game().state.solved === 12, App.game().state.solved + '쌍');
  /* 2026-12-03 개별 게임은 2판 — 1판을 끝내면 요약 뒤 2판으로 이어진다 */
  T('7-18 1판을 다 맞혀 1/2판 요약이 뜬다', txt('gameBody').indexOf('1 / 2판') >= 0 &&
    txt('gameBody').indexOf('2판 바로 시작') >= 0 && !!$('gameBody').querySelector('[data-solonext]') &&
    App.soloState().round === 1, txt('gameBody').slice(0, 90));
  App.soloNext();
  await settle(5);
  T('7-19 「2판 바로 시작」 → 같은 게임 2판이 새로 시작', App.gameType() === 'memory' &&
    App.game().state.phase === 'preview' && App.soloState().round === 1 && App.soloState().type === 'memory',
    App.gameType() + ' / ' + App.game().state.phase + ' / ' + App.soloState().round);
  App.memoryTimeout();
  await settle(4);
  T('7-20 2판까지 끝나면 결과 + 두 판 합계 카드', txt('gameBody').indexOf('시간 초과') >= 0 &&
    txt('gameBody').indexOf('2판 결과') >= 0 && txt('gameBody').indexOf('합계') >= 0 &&
    txt('gameBody').indexOf('1,000점 환산') >= 0 && App.soloState().done === true,
    txt('gameBody').slice(0, 140));
  T('7-20b 결과에 다시/게임 목록/학습 목록 버튼', $('gameBody').querySelectorAll('[data-g]').length === 3);
  $('gameBody').querySelector('[data-g="menu"]').click();
  await settle(3);
  T('7-21 게임 목록으로 돌아오면 카드 뒤집기 최고 점수 표시', (function(){
    var c = $('gameBody').querySelector('[data-game="memory"]');
    return !!c && c.querySelector('.gm-best').textContent.indexOf('최고') >= 0;
  })(), $('gameBody').querySelector('[data-game="memory"]').querySelector('.gm-best').textContent);

  /* ---------- 🍫 코카 간식 행맨 ---------- */
  $('gameBody').querySelector('[data-game="hangman"]').click();
  await settle(5);
  T('7-22 행맨 화면', App.gameType() === 'hangman' && $('gameBody').querySelectorAll('[data-hc]').length >= 8,
    App.gameType() + ' / ' + $('gameBody').querySelectorAll('[data-hc]').length);
  var hg = App.game(), hw = hg.current();
  T('7-23 간식 5조각이 보인다', $('gameBody').querySelectorAll('.hang-snacks .hs').length === 5 &&
    $('gameBody').querySelectorAll('.hang-snacks .hs.gone').length === 0,
    $('gameBody').querySelectorAll('.hang-snacks .hs').length);
  T('7-24 초성 힌트 없음 — 글자 수 빈칸(□)만', txt('gameBody').indexOf(hw.cho.join(' ')) < 0 &&
    txt('gameBody').indexOf('초성') < 0 &&
    $('gameBody').querySelectorAll('.hang-word .hw').length === hw.letters.length &&
    Array.prototype.every.call($('gameBody').querySelectorAll('.hang-word .hw'), function(n){ return n.textContent === '□'; }),
    $('gameBody').querySelectorAll('.hang-word .hw').length + '칸 / 초성 표시 ' + (txt('gameBody').indexOf('초성') >= 0));
  T('7-24b 간식 옆에 코카가 서 있다 + 말풍선', !!$('gameBody').querySelector('.hang-koka .hk-img') &&
    !!$('gameBody').querySelector('.hang-koka .hk-bubble') && !!$('gameBody').querySelector('.hang-snackbox'),
    $('gameBody').querySelector('.hang-koka .hk-bubble') ? $('gameBody').querySelector('.hang-koka .hk-bubble').textContent : 'none');
  T('7-25 개념 설명이 문제로 보인다', txt('gameBody').indexOf(hw.mean.slice(0, 8)) >= 0, hw.mean);
  T('7-26 칩 8~10개 — 키보드 없이 탭만', $('gameBody').querySelectorAll('[data-hc]').length >= 8 &&
    $('gameBody').querySelectorAll('[data-hc]').length <= 10 &&
    $('gameBody').querySelectorAll('input,textarea').length === 0,
    $('gameBody').querySelectorAll('[data-hc]').length);
  /* 틀린 칩 — 간식 하나 줄고 흔들림 */
  var badIdx = -1;
  hg.chips().forEach(function(c, i){ if (badIdx < 0 && c.ch !== hw.letters[0]) badIdx = i; });
  $('gameBody').querySelector('[data-hc="' + badIdx + '"]').click();
  await settle(2);
  T('7-27 틀리면 간식이 한 입 줄어든다', hg.state.snacks === 4 &&
    $('gameBody').querySelectorAll('.hang-snacks .hs.gone').length === 1, hg.state.snacks);
  /* 정답 칩으로 완성 */
  var guard2 = 0;
  while (guard2 < 10) {
    var g3 = App.game(), w3 = g3.current();
    var pos = g3.state.filled.length;
    if (pos >= w3.letters.length) break;
    var hit = -1;
    g3.chips().forEach(function(c, i){ if (hit < 0 && !c.used && c.ch === w3.letters[pos]) hit = i; });
    if (hit < 0) break;
    $('gameBody').querySelector('[data-hc="' + hit + '"]').click();
    await settle(2);
    guard2 += 1;
  }
  T('7-27b 단어를 완성하면 채점 표시(정답 단어)', /맞혔어요/.test(txt('gameBody')) && hg.state.pending === 'solved',
    txt('gameBody').slice(-40) + ' / ' + hg.state.pending);
  App.hangNext();
  await settle(2);
  T('7-28 단어를 완성하면 다음 단어로 (점수 획득)', hg.state.solved === 1 && hg.state.idx === 1 && txt('gScore').indexOf('점') >= 0,
    'solved ' + hg.state.solved + ' / idx ' + hg.state.idx + ' / ' + txt('gScore'));
  T('7-29 다음 단어는 간식 5조각으로 회복', hg.state.snacks === 5 &&
    $('gameBody').querySelectorAll('.hang-snacks .hs.gone').length === 0);
  /* 한 판 단어를 끝까지 → 결과 */
  var guard3 = 0;
  while (!App.game().isDone() && guard3 < 90) {
    var g4 = App.game(), w4 = g4.current();
    var pos4 = g4.state.filled.length, hit4 = -1;
    g4.chips().forEach(function(c, i){ if (hit4 < 0 && !c.used && c.ch === w4.letters[pos4]) hit4 = i; });
    if (hit4 < 0) break;
    var chipEl = $('gameBody').querySelector('[data-hc="' + hit4 + '"]');
    if (!chipEl) break;
    chipEl.click();
    await settle(1);
    if (!App.game().isDone()) App.hangNext();
    guard3 += 1;
  }
  T('7-30 한 판(10단어)을 끝내면 1/2판 요약', txt('gameBody').indexOf('1 / 2판') >= 0 &&
    txt('gameBody').indexOf('코카 간식 행맨') >= 0 && txt('gameBody').indexOf('1,000점 환산') >= 0 &&
    App.soloState().round === 1, txt('gameBody').slice(0, 90));

  /* ---------- ⭕❌ 코카와 틱택토 — 초성 입력 ---------- */
  App.startGame('tictactoe', unit);
  await settle(5);
  T('7-31 틱택토 화면 — 3×3 판', App.gameType() === 'tictactoe' && $('gameBody').querySelectorAll('[data-ttt]').length === 9,
    $('gameBody').querySelectorAll('[data-ttt]').length);
  T('7-32 빈 칸 안내 + 나/코카 표시 + 판 위 코카', txt('gameBody').indexOf('빈 칸을 눌러') >= 0 &&
    txt('gameBody').indexOf('⭕ 나') >= 0 && txt('gameBody').indexOf('❌ 코카') >= 0 &&
    !!$('gameBody').querySelector('.ttt-koka .tk-img'), txt('gameBody').slice(0, 60));
  T('7-32b 판 위 코카는 게임판보다 위에 있다', (function(){
    var body = $('gameBody');
    var koka = body.querySelector('.ttt-koka'), board = body.querySelector('.ttt-board');
    if (!koka || !board) return false;
    var kids = body.childNodes, ki = -1, bi = -1;
    for (var i = 0; i < kids.length; i++){ if (kids[i] === koka) ki = i; if (kids[i] === board) bi = i; }
    return ki >= 0 && bi >= 0 && ki < bi;
  })());
  $('gameBody').querySelector('[data-ttt="0"]').click();
  await settle(2);
  T('7-33 칸을 누르면 개념 문제 + 자음 14버튼(보기 없음)', $('gameBody').querySelectorAll('[data-ttj]').length === 14 &&
    $('gameBody').querySelectorAll('[data-ttc]').length === 0 && !!$('gameBody').querySelector('.ttt-q') &&
    txt('gameBody').indexOf('글자') >= 0 &&
    $('gameBody').querySelectorAll('input,textarea').length === 0,
    $('gameBody').querySelectorAll('[data-ttj]').length + '버튼 / ' + (!!$('gameBody').querySelector('.ttt-q')));
  var tg = App.game();
  var q0 = tg.quizzes[0];
  T('7-33b 문제에 글자 수와 초성 칸이 보인다', txt('gameBody').indexOf(q0.letters.length + '글자') >= 0 &&
    $('gameBody').querySelectorAll('.ttt-slot').length === q0.letters.length,
    q0.a + ' / ' + q0.cho.join(' ') + ' / ' + $('gameBody').querySelectorAll('.ttt-slot').length + '칸');
  /* 2026-12-03 사용자 재지시 — 초성 칸은 문제 문장의 빈칸 자리 안에 들어가고,
     「2글자」 줄과 큰 빈칸 박스 줄·중복 제목 줄은 사라진다 */
  T('7-33b-1 초성 칸이 문제 문장 안(.ttt-q .ttt-slots)에 있다',
    !!$('gameBody').querySelector('.ttt-q .ttt-slots') &&
    $('gameBody').querySelector('.ttt-q').querySelectorAll('.ttt-slot').length === q0.letters.length,
    txt('gameBody').slice(0, 80));
  T('7-33b-2 「2글자」 줄·큰 빈칸 박스 줄·중복 제목 줄이 없다',
    !$('gameBody').querySelector('.ttt-ask') && !$('gameBody').querySelector('.ttt-status') &&
    !$('gameBody').querySelector('.game-top'),
    'ask ' + !!$('gameBody').querySelector('.ttt-ask') + ' / status ' + !!$('gameBody').querySelector('.ttt-status') + ' / top ' + !!$('gameBody').querySelector('.game-top'));
  T('7-33b-3 위쪽 한 줄에 코카·나/코카 표시·시계가 함께 있다',
    !!$('gameBody').querySelector('.ttt-koka .who') &&
    $('gameBody').querySelectorAll('.ttt-koka .who').length === 2 &&
    !!$('gameBody').querySelector('.ttt-koka .tk-clock') &&
    !!$('gameBody').querySelector('.ttt-koka .tk-img') &&
    $('gameBody').querySelectorAll('.ttt-status').length === 0,
    txt('gameBody').slice(0, 60));
  /* '@@' 빈칸 표시가 없는 문제(암기·짝맞추기)도 초성 칸을 문장 뒤에 붙인다 */
  var qq0 = App.game().quizzes[App.game().state.cell];
  var savedQ = qq0.q;
  qq0.q = '사회화 기관 네 가지?';
  App.typeTttJamo('ㄱ');
  await settle(2);
  T('7-33b-4 빈칸 없는 문제도 초성 칸이 문장 뒤에 붙는다',
    txt('gameBody').indexOf('사회화 기관 네 가지?') >= 0 &&
    !!$('gameBody').querySelector('.ttt-q .ttt-slots') &&
    $('gameBody').querySelector('.ttt-q').querySelectorAll('.ttt-slot').length === qq0.letters.length,
    txt('gameBody').slice(0, 70));
  qq0.q = savedQ;
  App.backTttJamo();
  await settle(1);
  T('7-33c 칸 문제 14초 타이머', App.gClockState().active && App.gClockState().limit === 14 && App.gClockState().kind === 'tictactoe',
    JSON.stringify(App.gClockState()));
  /* 초성을 하나씩 눌러 친다 */
  $('gameBody').querySelector('[data-ttj="' + q0.cho[0] + '"]').click();
  await settle(2);
  T('7-33d 자음 버튼을 누르면 칸에 초성이 채워진다', $('gameBody').querySelectorAll('.ttt-slot.on').length === 1 &&
    $('gameBody').querySelector('.ttt-slot.on').textContent === q0.cho[0],
    $('gameBody').querySelector('.ttt-slot.on') ? $('gameBody').querySelector('.ttt-slot.on').textContent : 'none');
  $('gameBody').querySelector('[data-ttb]').click();
  await settle(2);
  T('7-33e ⌫로 지우면 빈 칸으로 돌아온다', $('gameBody').querySelectorAll('.ttt-slot.on').length === 0);
  for (var ti = 0; ti < q0.cho.length; ti++) {
    $('gameBody').querySelector('[data-ttj="' + q0.cho[ti] + '"]').click();
    await settle(1);
  }
  $('gameBody').querySelector('[data-ttgo]').click();
  await settle(3);
  T('7-34 초성을 맞히면 ⭕ 획득 + 코카 ❌ 한 수', tg.state.board[0] === 'o' &&
    tg.state.board.filter(function(v){ return v === 'x'; }).length === 1 &&
    txt('gameBody').indexOf('정답!') >= 0, tg.state.board.join('|'));
  T('7-34c 맞히면 코카가 만세(🙌 좋아하는 연출)', tg.state.mood === 'cheer' &&
    !!$('gameBody').querySelector('.ttt-koka.cheer') && txt('gameBody').indexOf('🙌') >= 0,
    tg.state.mood + ' / ' + tg.state.moodMsg);
  App.tttSettle();
  await settle(2);
  T('7-34b 채점 표시 뒤 보드에 ⭕와 ❌가 남는다', $('gameBody').querySelector('[data-ttt="0"]').textContent === '⭕' &&
    $('gameBody').querySelectorAll('.ttt-cell.x').length === 1,
    $('gameBody').querySelector('[data-ttt="0"]').textContent);
  T('7-35 점수 100점', tg.state.score === 100, tg.state.score);
  var t2 = App.game();
  var emptyCell = -1;
  for (var c2 = 0; c2 < 9; c2++) if (!t2.state.board[c2]) { emptyCell = c2; break; }
  $('gameBody').querySelector('[data-ttt="' + emptyCell + '"]').click();
  await settle(2);
  var q2 = t2.quizzes[emptyCell];
  for (var wi = 0; wi < q2.cho.length; wi++) {
    var wrongJ = q2.cho[wi] === 'ㅎ' ? 'ㄱ' : 'ㅎ';
    $('gameBody').querySelector('[data-ttj="' + wrongJ + '"]').click();
    await settle(1);
  }
  $('gameBody').querySelector('[data-ttgo]').click();
  await settle(3);
  T('7-36 틀리면 그 칸은 비고 코카만 둔다 + 코카 실망(😢)',
    t2.state.board[emptyCell] === '' && t2.state.wrong === 1 &&
    t2.state.board.filter(function(v){ return v === 'x'; }).length === 2 &&
    t2.state.mood === 'sad' && !!$('gameBody').querySelector('.ttt-koka.sad') && txt('gameBody').indexOf('😢') >= 0,
    '칸' + emptyCell + ' / ' + t2.state.board.join('|') + ' / ' + t2.state.mood);
  App.tttSettle();
  await settle(2);
  /* 시간 초과 — 틀린 것으로(❌) 처리 */
  App.startGame('tictactoe', unit);
  await settle(5);
  var t4 = App.game();
  $('gameBody').querySelector('[data-ttt="4"]').click();
  await settle(2);
  App.gClockTick(20);
  await settle(3);
  T('7-36b 칸 문제 시간 초과는 틀린 것(❌·코카 칸)으로 처리',
    t4.state.wrong === 1 && t4.state.timeouts === 1 && t4.state.board[4] === '' &&
    t4.state.board.filter(function(v){ return v === 'x'; }).length === 1 && txt('gameBody').indexOf('시간 초과') >= 0,
    t4.state.board.join('|') + ' / timeouts ' + t4.state.timeouts);
  App.tttSettle();
  await settle(2);
  /* 한 줄 만들기 — 두 칸을 미리 O로 두고 마지막 칸을 맞히면 승리 */
  App.startGame('tictactoe', unit);
  await settle(5);
  var t3 = App.game();
  t3.state.board = ['o', 'o', '', '', '', '', '', '', ''];
  $('gameBody').querySelector('[data-ttt="2"]').click();
  await settle(2);
  var q3 = t3.quizzes[2];
  for (var ri = 0; ri < q3.cho.length; ri++) {
    $('gameBody').querySelector('[data-ttj="' + q3.cho[ri] + '"]').click();
    await settle(1);
  }
  $('gameBody').querySelector('[data-ttgo]').click();
  await settle(3);
  App.tttFinish();
  await settle(3);
  T('7-37 한 줄을 완성하면 승리 결과 화면', t3.state.result === 'win' && txt('gameBody').indexOf('코카를 이겼어요') >= 0,
    t3.state.result + ' / ' + txt('gameBody').slice(0, 60));
  T('7-38 결과에 정답·아쉬운 답·최고 기록', txt('gameBody').indexOf('정답') >= 0 && txt('gameBody').indexOf('아쉬운 답') >= 0 &&
    txt('gameBody').indexOf('최고 기록') >= 0);
  T('7-39 다시·게임 목록·학습 목록 버튼', $('gameBody').querySelectorAll('[data-g]').length === 3);
  /* ---------- 게임 카드는 리포트에서도 같은 모양 ---------- */
  App.openGameMenu(unit);
  await settle(2);
  var navi = $('gameBody').querySelectorAll('[data-game]').length;
  T('7-41 메뉴 카드 수와 gameList 일치', navi === App.gameList(unit).length, navi + ' / ' + App.gameList(unit).length);
});

/* 폰(390×844) — CSS 규칙과 마크업이 좁은 화면을 지키는지 (실사이트 스크린샷은 배포 뒤 별도) */
T('7-42 뒤로가기 가드 준비', typeof App.tryList === 'function');
"""

ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "새 게임 3종 화면")

# ---------------------------------------------------------------- 폰 390×844
base = open(os.path.join(H.APP, "assets", "base.css"), encoding="utf-8").read()
student = open(os.path.join(H.APP, "assets", "student.css"), encoding="utf-8").read()
index_html = open(os.path.join(H.APP, "index.html"), encoding="utf-8").read()
subjects = open(os.path.join(H.APP, "data", "subjects.js"), encoding="utf-8").read()

checks = [
    ("과목 테마 토큰(흰 바탕·차콜 글자 + 과목 1색 변수)",
     "--bg:#FBFCFB" in base and "--acc:#48A890" in base and "--acc-soft:#DCF5EE" in base and
     "--acc-deep:#20594B" in base and "--acc-tint:#EFF9F6" in base and
     "--ink:#1F2D27" in base and "--sage-700:var(--acc)" in base),
    ("잡다한 원색 제거 — 파랑 대표색(#2563eb)이 남아 있지 않다",
     "#2563eb" not in base and "#2563eb" not in student and "#1d4ed8" in base),   # 모범답안 파랑 강조만 유지
    ("헤더는 고른 과목 딥톤 그라데이션",
     "background:linear-gradient(135deg,var(--acc-deep),var(--acc-deep2))" in base),
    ("과·사·역 파스텔 주색상이 서로 다르게 구분된다",
     all(x in subjects for x in ['"id": "sci", "name": "과학"', '"color": "#48A890"', '"soft": "#DCF5EE"', '"deep": "#20594B"',
                                  '"id": "soc", "name": "사회"', '"color": "#5596E6"', '"soft": "#E0F0FF"', '"deep": "#234B80"',
                                  '"id": "his", "name": "역사"', '"color": "#A86CC1"', '"soft": "#F3E6FA"', '"deep": "#532B66"'])
     and subjects.count('"color": "#48A890"') == 1),
    ("과목 탭은 자기 과목 파스텔, 고른 탭만 테두리",
     "background:var(--sc-soft,#DCF5EE)" in base and ".stab.on{border-color:var(--sc,var(--acc))" in base
     and ".stab:not(.on){background:#fff;background:color-mix(in srgb,var(--sc-soft,#DCF5EE) 55%,#fff)}" in base),
    ("단원 카드도 그 과목 색 띠·기록 칩",
     "border-left:4px solid var(--sc,var(--acc))" in base and
     ".unit-card .chip.ok{background:var(--acc-soft)" in base),
    ("PWA 테마색 기본 = 과학(세이지 딥톤)", 'name="theme-color" content="#20594B"' in index_html),
    ("배포 버전 v1203-z8", "var BUILD = 'v1203-z8'" in open(os.path.join(H.APP, "js", "student.js"), encoding="utf-8").read()),
    ("게임 카드 그리드(넓은 화면 auto-fit 200px)", ".gm-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr))" in base),
    ("폰에서 게임 카드 2열", ".gm-grid{grid-template-columns:1fr 1fr;gap:9px}" in base),
    ("폰에서 카드 미리보기 높이 74px", ".gm-art{height:74px;margin:8px 8px 0" in base),
    ("PLAY! 버튼 존재", ".gm-play{" in base and ".gm-play{margin:8px 12px 4px" in base),
    ("카드마다 파스텔 포인트 1색 7종", base.count("--gc-soft:") >= 8 and
     all((".gm-card.tone-" + t) in base for t in ["butter", "sand", "sky", "blush", "lilac", "mint", "sage"])),
    ("카드 뒤집기 보드 3열", ".mem-board{display:grid;grid-template-columns:repeat(3,1fr)" in base),
    ("카드 뒤집기 폰 카드 높이 88px — 크고 시원하게", ".mem-card{min-height:88px}" in base),
    ("게임 공통 0.01초 타이머 칩", ".gclock{" in base and ".gclock.danger{" in base and "#FF4D8D" in base),
    ("카드 뒤집기 20초 외우기 배너", ".mem-prev{" in base and ".mem-card.preview{" in base),
    ("코카 간식 먹기 연출", ".hang-koka.eat .hk-img{" in base and "@keyframes hkEat" in base),
    ("틱택토 판 위 코카 만세/실망", ".ttt-koka.cheer{" in base and ".ttt-koka.sad{" in base and "@keyframes tkJump" in base),
    ("틱택토 초성 키패드 6열", ".ttt-keys{display:grid;grid-template-columns:repeat(6,1fr)" in base),
    ("행맨 칩은 폰에서 5열", ".hang-chips{grid-template-columns:repeat(5,1fr)" in base),
    ("행맨 칩 터치 높이 56px — 크게", ".hang-chip{min-height:56px" in base),
    ("틱택토 판은 폰에서 300px 이하", ".ttt-board{max-width:300px" in base),
    ("틱택토 칸은 정사각형", ".ttt-cell{aspect-ratio:1/1" in base),
    ("풍선 게임 하늘 무대는 그대로", ".balloon-stage{position:fixed;inset:0" in base),
    ("서술형 모범답안 파랑 강조는 그대로", ".model .hl{color:#1d4ed8;font-weight:900" in base),
    ("학생 화면 390px 미디어쿼리 존재", "@media (max-width:430px){" in base and "@media (max-width:430px){" in base),
    ("과목 탭 3등분·단원 카드 줄바꿈 유지", ".subject-tabs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))" in base and
     ".unit-card{flex-wrap:wrap" in base),
]
print("\n=== 폰 390×844 · 과목별 파스텔 주색상(B안 · 민트아쿠아·스카이블루·라일락퍼플) ===")
for name, cond in checks:
    print("  [%s] %s" % ("PASS" if cond else "FAIL", name))
ok = ok and all(c for _, c in checks)
sys.exit(0 if ok else 1)

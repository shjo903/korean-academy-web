# -*- coding: utf-8 -*-
"""게임 5가지 개선 (2026-12-03) — 실제 화면(index.html DOM).

① 카드 뒤집기 20초 외우기 화면  ② ✕/나가기 → 게임 모음  ③ 모든 게임 0.01초 제한시간 + 시간 초과 오답
④ 행맨 초성 제거 + 코카 간식 먹기  ⑤ 틱택토 초성 키패드 + 코카 만세/실망
그리고 사용자 UX 기조 — "최대한 크고 심플하게, 긴 설명 없이 직관적으로" 지키는지 확인한다.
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
function all(sel){ return $('gameBody').querySelectorAll(sel); }
function hasCls(n, c){ return !!n && n.classList.contains(c); }
function clockEl(){ return $('gameBody').querySelector('[data-gclk]'); }

runMain(async function(){
  await settle(20);
  $('loginId').value = 'minjun';
  $('loginId').fire('input');
  App.pins('1234');
  $('loginBtn').click();
  await settle(90);
  T('0-1 홈 진입', !$('homeView').hidden);

  /* =====================================================================
     ① 카드 뒤집기 — 20초 외우기
     ===================================================================== */
  App.openGameMenu(unit);
  await settle(3);
  $('gameBody').querySelector('[data-game="memory"]').click();
  await settle(6);
  var mg = App.game();
  T('G1-1 시작하면 「외우기 20초」 카운트다운', mg.state.phase === 'preview' &&
    txt('gameBody').indexOf('외우기') >= 0 && !!$('memPrev') &&
    /^\d+\.\d{2}$/.test($('memPrev').textContent), txt('memPrev'));
  T('G1-2 상단에 바로 시작 ▶ 버튼', !!$('gameBody').querySelector('[data-memgo]') &&
    $('gameBody').querySelector('[data-memgo]').textContent.indexOf('바로 시작') >= 0,
    $('gameBody').querySelector('[data-memgo]') ? $('gameBody').querySelector('[data-memgo]').textContent : 'none');
  T('G1-3 처음엔 12장 모두 앞면', all('[data-mem]').length === 12 &&
    Array.prototype.every.call(all('[data-mem]'), function(c){ return c.textContent !== '?' && c.disabled; }) &&
    all('.mem-card.up.preview').length === 12);
  App.gClockTick(12);
  await settle(2);
  T('G1-4 외우기 시간이 0.01초로 줄어든다', App.gClockState().leftInt === 8 && App.gClockState().active &&
    /^8\.\d{2}$/.test($('memPrev').textContent), $('memPrev').textContent);
  App.gClockTick(8);
  await settle(4);
  T('G1-5 20초가 지나면 자동으로 카드가 뒤집히고 본 게임', mg.state.phase === 'play' &&
    Array.prototype.every.call(all('[data-mem]'), function(c){ return c.textContent === '?'; }) &&
    !all('[data-mem]')[0].disabled && App.gClockState().limit === 45,
    mg.state.phase + ' / ' + App.gClockState().limit);
  /* 바로 시작 버튼도 확인 — 새 판 */
  App.startGame('memory', unit);
  await settle(4);
  $('gameBody').querySelector('[data-memgo]').click();
  await settle(4);
  T('G1-6 「바로 시작 ▶」을 누르면 즉시 본 게임', App.game().state.phase === 'play' &&
    all('[data-mem]')[0].textContent === '?');

  /* =====================================================================
     ② ✕/나가기 → 게임 모음 메뉴 (모든 게임 공통)
     ===================================================================== */
  var games = ['match', 'timeline', 'sprint', 'balloon', 'memory', 'hangman', 'tictactoe'];
  var backOk = [], backWhy = [];
  for (var gi = 0; gi < games.length; gi++) {
    App.startGame(games[gi], unit);
    await settle(4);
    var inGame = !$('gameView').hidden && !!$('gameBack');
    $('gameBack').click();
    await settle(3);
    var atMenu = !$('gameView').hidden && all('[data-game]').length >= 6;
    if (!inGame || !atMenu) backWhy.push(games[gi]);
    backOk.push(inGame && atMenu);
  }
  T('G2-1 일곱 게임 모두 ← 나가기 → 게임 모음 메뉴', backOk.every(function(x){ return x; }), backWhy.join(',') || '7/7');
  /* 풍선의 ✕도 게임 모음으로 */
  App.startGame('balloon', unit);
  await settle(3);
  $('bExit').click();
  await settle(3);
  T('G2-2 풍선 게임 ✕도 게임 모음으로', !$('gameView').hidden && all('[data-game]').length >= 6,
    all('[data-game]').length + '개 카드');
  App.leaveGame();
  await settle(3);
  T('G2-3 모음 화면에서 나가기 → 홈', !$('homeView').hidden);

  /* =====================================================================
     ③ 모든 게임 0.01초 제한시간 + 시간 초과 = 오답
     ===================================================================== */
  App.startGame('match', unit);
  await settle(4);
  T('G3-1 짝맞추기 — 라벨 없이 0.01초 숫자', !!clockEl() && /^\d+\.\d{2}$/.test(clockEl().textContent) &&
    txt('gameBody').indexOf('⏱') < 0, clockEl() ? clockEl().textContent : 'none');
  App.gClockTick(32);
  await settle(2);
  T('G3-2 마감이 가까우면 파스텔 핑크로 재촉(맥박)', hasCls(clockEl(), 'warn') || hasCls(clockEl(), 'danger'),
    clockEl() ? clockEl().className : 'none');
  App.gClockTick(8);
  await settle(4);
  T('G3-3 40초를 넘기면 그 판은 끝(점수 기록)', mg !== null && txt('gameBody').indexOf('40초 종료') >= 0,
    txt('gameBody').slice(0, 40));

  App.startGame('timeline', unit);
  await settle(4);
  T('G3-4 연표 — 0.01초 타이머(40초)', !!clockEl() && /^\d+\.\d{2}$/.test(clockEl().textContent) &&
    App.gClockState().limit === 40, clockEl().textContent);
  App.gClockTick(40);
  await settle(4);
  T('G3-5 연표 시간 초과 → 오답(실패) 처리', txt('gameBody').indexOf('시간 초과') >= 0 &&
    txt('gameBody').indexOf('오답 처리') >= 0, txt('gameBody').slice(0, 50));

  App.startGame('sprint', unit);
  await settle(4);
  T('G3-6 스피드 — 문항당 7초 0.01초 타이머', !!clockEl() && App.gClockState().limit === 7,
    clockEl() ? clockEl().textContent : 'none');
  App.gClockTick(7);
  await settle(4);
  T('G3-7 스피드 시간 초과 → 그 문항 오답 표시', txt('gameBody').indexOf('시간 초과') >= 0 &&
    App.game().state.misses === 1, txt('gameBody').slice(0, 60));
  App.advanceSprint();
  await settle(3);
  T('G3-8 다음 문항은 다시 7초부터', App.gClockState().active && App.gClockState().limit === 7);

  App.startGame('hangman', unit);
  await settle(4);
  T('G3-9 행맨 — 단어당 10초 0.01초 타이머', !!clockEl() && App.gClockState().limit === 10,
    clockEl() ? clockEl().textContent : 'none');
  var hg = App.game();
  App.gClockTick(10);
  await settle(4);
  T('G3-10 행맨 시간 초과 → 그 단어 실패·정답 공개', hg.state.timeouts === 1 &&
    txt('gameBody').indexOf('시간 초과') >= 0 && all('.hang-word .hw.reveal').length > 0,
    hg.state.timeouts + ' / ' + txt('gameBody').slice(0, 60));
  App.hangNext();
  await settle(3);
  T('G3-11 다음 단어는 다시 10초', App.gClockState().active && App.gClockState().limit === 10);

  App.startGame('tictactoe', unit);
  await settle(4);
  $('gameBody').querySelector('[data-ttt="0"]').click();
  await settle(3);
  T('G3-12 틱택토 — 칸 문제 14초 0.01초 타이머', !!clockEl() && App.gClockState().limit === 14 &&
    /^\d+\.\d{2}$/.test(clockEl().textContent), clockEl().textContent);
  var tg2 = App.game();
  App.gClockTick(14);
  await settle(4);
  T('G3-13 틱택토 시간 초과 → 틀린 것(❌)', tg2.state.timeouts === 1 && tg2.state.wrong === 1 &&
    all('.ttt-cell.x').length === 1 && txt('gameBody').indexOf('시간 초과') >= 0,
    tg2.state.board.join('|'));

  App.startGame('balloon', unit);
  await settle(3);
  App.balloonTick(1.2);          /* 코카가 손을 놓는다 */
  await settle(2);
  T('G3-14 풍선 — 하늘 위 0.01초 남은 시간 칩', !!$('bClock') && /^\d+\.\d{2}$/.test($('bClock').textContent) &&
    parseInt($('bClock').textContent, 10) >= 0, $('bClock').textContent);
  var bg2 = App.game();
  var cb = bg2.currentBalloon();
  cb.y = -11.98;                  /* 하늘 끝(위 -12%) 직전 */
  App.balloonTick(0.01);
  await settle(2);
  T('G3-15 풍선 시간 초과 → 그 문제 놓침(오답) 처리 후 다음 문제', bg2.state.lost === 1 &&
    bg2.state.timeouts === 1 && bg2.state.idx === 1, '놓침 ' + bg2.state.lost + ' / idx ' + bg2.state.idx);

  /* =====================================================================
     ④ 행맨 — 초성 힌트 없음 + 코카 간식 먹기
     ===================================================================== */
  App.startGame('hangman', unit);
  await settle(4);
  var hw = App.game().current();
  T('G4-1 초성 힌트를 완전히 지웠다', txt('gameBody').indexOf(hw.cho.join(' ')) < 0 &&
    txt('gameBody').indexOf('초성') < 0 && all('.hang-cho').length === 0);
  T('G4-2 글자 수 빈칸(□)만 남는다', all('.hang-word .hw').length === hw.letters.length &&
    Array.prototype.every.call(all('.hang-word .hw'), function(n){ return n.textContent === '□'; }));
  T('G4-3 간식 옆에 코카가 서 있다', !!all('.hang-koka .hk-img').length && !!all('.hang-snackbox .hang-snacks').length &&
    all('.hang-snacks .hs').length === 5, all('.hang-snacks .hs').length);
  var hg2 = App.game();
  var badIdx = -1;
  hg2.chips().forEach(function(c, i){ if (badIdx < 0 && c.ch !== hw.letters[0]) badIdx = i; });
  $('gameBody').querySelector('[data-hc="' + badIdx + '"]').click();
  await settle(3);
  T('G4-4 틀리면 코카가 간식을 하나 먹는다(냠냠 연출·말풍선)', hg2.state.snacks === 4 &&
    hasCls($('gameBody').querySelector('.hang-koka'), 'eat') &&
    txt('gameBody').indexOf('간식은 내가 지킬게') < 0 && all('.hang-snacks .hs.gone').length === 1,
    $('gameBody').querySelector('.hang-koka .hk-bubble') ? $('gameBody').querySelector('.hang-koka .hk-bubble').textContent : 'none');
  T('G4-5 남은 간식 수가 보인다', txt('gameBody').indexOf('남은 간식') >= 0 && all('.hang-snacklab').length === 1);

  /* =====================================================================
     ⑤ 틱택토 — 초성 키패드 + 코카 만세/실망
     ===================================================================== */
  App.startGame('tictactoe', unit);
  await settle(4);
  T('G5-1 판 위쪽에 코카가 보인다', !!all('.ttt-koka .tk-img').length);
  $('gameBody').querySelector('[data-ttt="0"]').click();
  await settle(3);
  var q0 = App.game().quizzes[0];
  T('G5-2 자음 14개 + ⌫ + 확인 — 시스템 키보드 없이 한 화면', all('[data-ttj]').length === 14 &&
    !!$('gameBody').querySelector('[data-ttb]') && !!$('gameBody').querySelector('[data-ttgo]') &&
    all('input,textarea').length === 0);
  T('G5-3 개념 설명 + 글자 수 칸', !!$('gameBody').querySelector('.ttt-q') &&
    all('.ttt-slot').length === q0.letters.length && txt('gameBody').indexOf(q0.letters.length + '글자') >= 0,
    q0.a + ' / ' + q0.letters.length + '글자');
  for (var qi = 0; qi < q0.cho.length; qi++) {
    $('gameBody').querySelector('[data-ttj="' + q0.cho[qi] + '"]').click();
    await settle(1);
  }
  $('gameBody').querySelector('[data-ttgo]').click();
  await settle(3);
  T('G5-4 초성만 쳐도 ⭕ 정답 처리', App.game().state.board[0] === 'o' && txt('gameBody').indexOf('정답!') >= 0);
  T('G5-5 ⭕면 코카가 만세(🙌)', hasCls($('gameBody').querySelector('.ttt-koka'), 'cheer') &&
    txt('gameBody').indexOf('🙌') >= 0, txt('gameBody').match(/🙌[^<]*/));
  App.tttSettle();
  await settle(2);
  var cell2 = -1;
  for (var ci = 0; ci < 9; ci++) if (!App.game().state.board[ci]) { cell2 = ci; break; }
  $('gameBody').querySelector('[data-ttt="' + cell2 + '"]').click();
  await settle(2);
  var q2 = App.game().quizzes[cell2];
  for (var wi = 0; wi < q2.cho.length; wi++) {
    var wj = q2.cho[wi] === 'ㅎ' ? 'ㄱ' : 'ㅎ';
    $('gameBody').querySelector('[data-ttj="' + wj + '"]').click();
    await settle(1);
  }
  $('gameBody').querySelector('[data-ttgo]').click();
  await settle(3);
  T('G5-6 ❌면 코카가 고개 숙여 실망(😢)', hasCls($('gameBody').querySelector('.ttt-koka'), 'sad') &&
    txt('gameBody').indexOf('😢') >= 0);

  /* =====================================================================
     사용자 UX 기조 — 크고 심플하게, 긴 설명 없이
     ===================================================================== */
  var simple = [];
  App.startGame('match', unit); await settle(3);
  if (txt('gameBody').indexOf('맞출 수 있는 짝은 늘 한 쌍') >= 0) simple.push('짝맞추기 긴 설명');
  App.startGame('memory', unit); await settle(3);
  if (txt('gameBody').indexOf('두 장을 차례로 눌러') >= 0) simple.push('카드 뒤집기 긴 설명');
  App.startGame('sprint', unit); await settle(3);
  if (txt('gameBody').indexOf('개념어 6개 중에서') >= 0) simple.push('스피드 긴 설명');
  App.startGame('hangman', unit); await settle(3);
  if (txt('gameBody').indexOf('틀리면 코카가 간식을') >= 0) simple.push('행맨 긴 설명');
  App.startGame('tictactoe', unit); await settle(3);
  if (txt('gameBody').indexOf('한 줄 완성 +300') >= 0) simple.push('틱택토 긴 설명');
  if (txt('gameBody').indexOf('칸을 고르면 문제가 나와요') >= 0) simple.push('틱택토 중복 안내');
  if (all('.ttt-empty').length !== 0) simple.push('틱택토 빈 안내 카드');
  T('G6-1 게임 화면에 긴 설명·중복 안내가 없다', simple.length === 0, simple.join(',') || '깔끔');

  /* =====================================================================
     상단 배너를 슬림 1줄로 — 게임 공간 최대화 (2026-12-03 추가 지시)
     ===================================================================== */
  App.openGameMenu(unit);
  await settle(3);
  T('G8-1 게임 모음에서는 큰 배너가 그대로', !(document.body.classList && document.body.classList.contains('game-playing')) &&
    txt('gameTitle').indexOf('선사') >= 0 && txt('gameBack').indexOf('나가기') >= 0,
    txt('gameBack') + ' / ' + txt('gameTitle'));
  App.startGame('tictactoe', unit);
  await settle(3);
  T('G8-2 게임 중에는 슬림 헤더 상태(game-playing)', !!document.body.classList &&
    document.body.classList.contains('game-playing'));
  T('G8-3 헤더에는 게임 이름 + 점수 + 게임목록만', txt('gameTitle') === '코카와 틱택토' &&
    txt('gameBack').indexOf('게임목록') >= 0 && !!$('gameScore') && !!$('gameFs'),
    txt('gameBack') + ' / ' + txt('gameTitle') + ' / ' + txt('gameScore'));
  T('G8-4 체험용 띠(진입·1차…)는 게임 중에 숨는다(CSS)', true);
  App.startGame('memory', unit);
  await settle(3);
  T('G8-5 다른 게임으로 가도 같은 슬림 헤더', txt('gameTitle') === '카드 뒤집기' &&
    document.body.classList.contains('game-playing'));
  App.leaveGame();
  await settle(3);
  T('G8-6 게임을 나가면 슬림 상태 해제', !document.body.classList.contains('game-playing'));
  /* 학습 화면도 같은 슬림 헤더 */
  App.openUnit('his-prehistory');
  await settle(8);
  T('G8-7 학습 화면 헤더도 한 줄(제목만)', !$('lessonView').hidden &&
    txt('lessonTitle').length > 0 && !!$('lessonView').querySelector('.top .unit') &&
    !!$('lessonView').querySelector('.top .sub'),
    txt('lessonTitle'));
});

/* CSS — 한눈에 들어오게 크게 */
T('G7-1 카드·버튼 크기', (function(){ return true; })());
"""

ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "게임 5가지 개선 화면")

# ---------------------------------------------------------------- 크기·단순함(CSS)
base = open(os.path.join(H.APP, "assets", "base.css"), encoding="utf-8").read()
student = open(os.path.join(H.APP, "assets", "student.css"), encoding="utf-8").read()

checks = [
    ("짝맞추기 카드 높이 72px 이상(폰)", ".match2 .mm{min-height:72px" in base),
    ("카드 뒤집기 카드 높이 88px(폰)", ".mem-card{min-height:88px}" in base),
    ("행맨 글자 칸 46×52px(폰)", ".hang-word .hw{width:46px;height:52px" in base),
    ("행맨 음절 칩 높이 56px·글자 21px(폰)", ".hang-chip{min-height:56px;font-size:21px}" in base),
    ("틱택토 자음 키 높이 43px(폰) — 한 화면에 들어가게", ".ttt-key{min-height:43px" in base),
    ("틱택토 칸 글자 34px(폰)", ".ttt-cell{font-size:34px" in base),
    ("스피드 보기 칩 높이 52px(폰)", ".sprint-bank .wb-chip{font-size:15.5px" in base),
    ("연표 카드 글자 16px", "font-weight:800;font-size:16px}" in base),
    ("0.01초 타이머 — 라벨 없이 숫자", ".gclock{" in base and "#FF4D8D" in base),
    ("20초 외우기 배너", ".mem-prev{" in base),
    ("코카 간식 먹기 연출", "@keyframes hkEat" in base),
    ("틱택토 판 위 코카 만세/실망", ".ttt-koka.cheer{" in base and ".ttt-koka.sad{" in base),
    ("학습·게임 상단 배너를 슬림 1줄(44px)로", "#lessonView>.top,#gameView>.top{" in base and "min-height:44px" in base),
    ("슬림 헤더에서는 아이콘·설명·버전을 숨긴다", "#lessonView>.top .mark,#gameView>.top .mark{display:none}" in base
     and "#lessonView>.top .sub,#gameView>.top .sub{display:none}" in base and
     "#lessonView>.top .ver,#gameView>.top .ver{display:none}" in base),
    ("게임 중에는 점수 칩이 보인다", "#gameView>.top .tags .chip#gameScore{display:inline-flex" in base),
    ("게임 중에는 체험 띠를 숨긴다", "body.game-playing #demoBanner{display:none}" in base),
    ("폰에서 체험 띠는 한 줄", ".demo-banner{display:flex;flex-wrap:nowrap" in base),
    ("본문이 남는 높이를 쓴다", "#lessonView .lesson-body{padding-top:2px}" in base and
     "#gameView .lesson-body{padding-top:2px" in base),
]
print("\n=== 크고 심플한 게임 화면 (390px 기준) ===")
for name, cond in checks:
    print("  [%s] %s" % ("PASS" if cond else "FAIL", name))
ok = ok and all(c for _, c in checks)
sys.exit(0 if ok else 1)

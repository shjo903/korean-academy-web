# -*- coding: utf-8 -*-
"""학생 화면 UI — 로그인·과목 탭·5단계 화면·전체화면/잠금·질문/신고·게임·리포트."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx("index.html")
ctx.eval(H.RUNNER)

TEST_JS = r"""
var App = window.KorApp;

runMain(async function(){
  await settle(20);
  T('6-1 로그인 화면으로 시작', !$('loginView').hidden && $('homeView').hidden);
  T('6-2 모드 표시', txt('modeBadge').length > 0, txt('modeBadge'));

  /* ---------- 로그인 ---------- */
  $('loginId').value = 'minjun';
  $('loginId').fire('input');
  T('6-3 아이디만으로는 버튼 잠김', $('loginBtn').disabled === true);
  App.pins('1234');
  T('6-4 PIN 4자리면 버튼 열림', $('loginBtn').disabled === false);
  $('loginBtn').click();
  await settle(80);
  T('6-5 홈 진입', !$('homeView').hidden && $('loginView').hidden);
  T('6-6 학생 이름 표시', txt('homeName') === '김민준', txt('homeName'));
  T('6-7 과목 탭 3개', $('subjectTabs').querySelectorAll('[data-sub]').length === 3);
  T('6-8 단원 카드 3개', $('unitList').querySelectorAll('.unit-card').length === 3);
  T('6-9 추천 카드 표시', !$('planCard').hidden);
  T('6-10 등원 표시', !$('attLine').hidden && txt('attLine').indexOf('등원') >= 0, txt('attLine'));

  /* ---------- 과목 전환 ---------- */
  $('subjectTabs').querySelector('[data-sub="his"]').click();
  await settle(5);
  T('6-11 역사 탭 전환', $('subjectTabs').querySelector('[data-sub="his"]').classList.contains('on'));
  T('6-12 역사 단원 보임', $('unitList').textContent.indexOf('선사 시대') >= 0, $('unitList').textContent.slice(0, 40));

  /* ---------- 과목별 파스텔 주색상 (2026-12-03) ---------- */
  var tabHtml = $('subjectTabs').innerHTML;
  T('6-12a 홈 탭 3개가 과학·사회·역사 색을 각각 갖는다',
    tabHtml.indexOf('--sc:#48A890;--sc-soft:#DCF5EE;--sc-deep:#20594B') >= 0 &&
    tabHtml.indexOf('--sc:#5596E6;--sc-soft:#E0F0FF;--sc-deep:#234B80') >= 0 &&
    tabHtml.indexOf('--sc:#A86CC1;--sc-soft:#F3E6FA;--sc-deep:#532B66') >= 0, tabHtml.slice(0, 60));
  T('6-12b 역사를 고르면 강조색이 라일락퍼플로', document.documentElement.style['--acc'] === '#A86CC1', document.documentElement.style['--acc']);
  T('6-12c 역사 딥톤·연한 바탕도 함께 바뀐다',
    document.documentElement.style['--acc-deep'] === '#532B66' && document.documentElement.style['--acc-soft'] === '#F3E6FA' &&
    document.documentElement.style['--acc-tint'] === '#FAF2FD', document.documentElement.style['--acc-deep']);
  $('subjectTabs').querySelector('[data-sub="soc"]').click();
  await settle(5);
  T('6-12d 사회는 스카이블루로 구분', document.documentElement.style['--acc'] === '#5596E6' &&
    document.documentElement.style['--acc-deep'] === '#234B80', document.documentElement.style['--acc']);
  T('6-12e 사회 단원 카드도 스카이블루', $('unitList').querySelectorAll('.unit-card').length === 3 &&
    $('unitList').innerHTML.indexOf('--sc:#5596E6') >= 0);
  $('subjectTabs').querySelector('[data-sub="his"]').click();
  await settle(5);

  /* ---------- 단원 열기 ---------- */
  App.openUnit('his-prehistory');
  await settle(10);
  T('6-13 학습 화면', !$('lessonView').hidden);
  T('6-14 단원 제목', txt('lessonTitle').indexOf('선사') >= 0, txt('lessonTitle'));
  T('6-14a 학습 화면도 역사 라일락퍼플 1색', document.documentElement.style['--acc'] === '#A86CC1' &&
    document.documentElement.style['--acc-deep'] === '#532B66', document.documentElement.style['--acc']);

  /* 홈 복귀 — 학습하던 과목과 홈 탭·색이 어긋나지 않는다 (2026-12-03) */
  App.openUnit('soc-culture');
  await settle(10);
  App.home();
  await settle(10);
  T('6-14b 사회 단원에서 홈으로 나오면 사회 탭·스카이블루로 맞춰진다',
    $('subjectTabs').querySelector('[data-sub="soc"]').classList.contains('on') &&
    !$('subjectTabs').querySelector('[data-sub="sci"]').classList.contains('on') &&
    document.documentElement.style['--acc'] === '#5596E6', document.documentElement.style['--acc']);
  App.openUnit('his-prehistory');
  await settle(10);
  T('6-15 5단계 레일', $('stepRail').querySelectorAll('.s').length === 5);
  T('6-16 목록 잠금 표시', txt('listBtn').indexOf('🔒') >= 0, txt('listBtn'));
  T('6-17 훅 문제 표시', $('lessonBody').textContent.indexOf('여러분이 기원전') >= 0);
  T('6-18 훅 선택지 2개', $('lessonBody').querySelectorAll('[data-act="hook"]').length === 2);

  /* 잠금 상태에서 목록 이동 차단 */
  App.tryList();
  T('6-19 학습 중 목록 잠김', !$('lessonView').hidden && $('homeView').hidden);
  T('6-20 잠금 안내 토스트', txt('toast').indexOf('나갈 수 없어요') >= 0, txt('toast'));

  /* 훅 정답 */
  $('lessonBody').querySelector('[data-act="hook"][data-v="1"]').click();
  await settle(5);
  T('6-21 훅 피드백', $('lessonBody').textContent.indexOf('8조법') >= 0);
  T('6-22 다음 버튼', !!$('actionInner').querySelector('[data-act="next"]'));
  $('actionInner').querySelector('[data-act="next"]').click();
  await settle(5);
  T('6-23 개념 카드 진입', $('lessonBody').textContent.indexOf('구석기 시대') >= 0);

  /* 본문 개념어 클릭 → 말풍선 (2026-12-06: 칩 줄을 지우고 본문 단어로 옮겼다) */
  var tws = $('lessonBody').querySelectorAll('.body .tw');
  T('6-24 본문 개념어 밑줄 표시', tws.length >= 1, tws.length);
  T('6-24b 하단 용어 칩 줄 없음', !$('lessonBody').querySelector('.terms') && !$('lessonBody').querySelector('.term'));
  tws[0].click();
  T('6-25 개념어 말풍선 열림', $('termPop').hidden === false && txt('termT') === tws[0].textContent, txt('termT'));
  tws[0].click();
  T('6-26 말풍선 닫힘', $('termPop').hidden === true);

  /* 형광펜 모드 */
  var pen = $('lessonBody').querySelector('[data-act="pen"]');
  T('6-26b 형광펜 버튼', !!pen);
  pen.click();
  T('6-26c 형광펜 안내 표시', $('lessonBody').textContent.indexOf('형광펜 노트') >= 0);

  /* 자체 음성 + 판서 */
  $('lessonBody').querySelector('[data-act="speak"]').click();
  T('6-27 판서 SVG 표시', $('dualmain') && $('dualmain').hidden === false);
  T('6-28 판서 스트로크 3개', $('penSvg').querySelectorAll('path').length >= 3, $('penSvg').querySelectorAll('path').length);

  /* 개념 5장 넘기기 */
  var g = 0;
  while (g < 12) {
    var nb = $('actionInner').querySelector('[data-act="concept-next"]');
    if (!nb) break;
    nb.click(); g += 1;
    await settle(2);
  }
  T('6-29 2차 빈칸 진입', $('lessonBody').textContent.indexOf('빈칸') >= 0, $('lessonBody').textContent.slice(0, 50));

  /* 빈칸 정답 */
  var bi = $('blankInput');
  T('6-30 빈칸 입력창', !!bi);
  var unit = window.KOR_UNITS['his-prehistory'];
  bi.value = unit.blanks[0].answer;
  $('lessonBody').querySelector('[data-act="blank-submit"]').click();
  await settle(5);
  T('6-31 빈칸 정답 피드백', $('lessonBody').textContent.indexOf('통과') >= 0 || $('lessonBody').textContent.indexOf('정답') >= 0);
  T('6-31b 오답 뒤에는 입력·보기를 다시 열지 않음(재출제)', !$('lessonBody').querySelector('#blankInput'));
  T('6-31c 빈칸 진행 표시는 전체 문항 수', txt('lessonBody').indexOf('1 / 12') >= 0, txt('lessonBody').slice(0, 40));
  T('6-32 스냅샷 저장', String(window.localStorage.getItem('tamsa.snap.v1.st-minjun.his-prehistory') || '').indexOf('stage') >= 0);

  /* ---------- 개념어 단어 상자(2차 빈칸) ---------- */
  $('actionInner').querySelector('[data-act="next"]').click();
  await settle(5);
  var chips = $('lessonBody').querySelectorAll('.wb-chip');
  T('6-32a 단어 상자 칩 10개', chips.length === 10, chips.length);
  T('6-32b 번호 붙은 보기 그리드는 사라짐', $('lessonBody').querySelectorAll('.choice-grid').length === 0);
  T('6-32c 안내 문구 없음(단어 상자만)', txt('lessonBody').indexOf('개념어 보기에서 고르거나') < 0);
  var ans2 = App.engine().current().item.answer;
  var hit = null;
  for (var ci = 0; ci < chips.length; ci++) { if (chips[ci].getAttribute('data-v') === ans2) hit = chips[ci]; }
  T('6-32d 정답 개념어 칩이 상자 안에 있음', !!hit, ans2 + ' / ' + Array.prototype.map.call(chips, function(c){ return c.getAttribute('data-v'); }).join(','));
  if (hit) hit.click();
  await settle(5);
  T('6-32e 칩 클릭만으로 즉시 정답 통과', $('lessonBody').textContent.indexOf('정답') >= 0 && $('actionInner').querySelector('[data-act="next"]') !== null, txt('lessonBody').slice(0, 60));

  /* 질문 모달 */
  $('askBtn').click();
  T('6-33 질문 모달 열림', $('askModal').hidden === false);
  $('askText').value = '구석기 시대 도구가 궁금해요';
  $('askSend').click();
  await settle(10);
  T('6-34 질문 전송 후 닫힘', $('askModal').hidden === true);
  var alerts = await window.KorStore.alertsList(1);
  T('6-35 질문 알림 저장', alerts.some(function(a){ return a.kind === 'question' && a.payload.text.indexOf('구석기') >= 0; }));

  /* 오류 신고 */
  $('reportBtn').click();
  T('6-36 신고 모달 열림', $('errModal').hidden === false);
  $('errReasons').querySelector('[data-r="오타가 있어요"]').click();
  $('errSend').click();
  await settle(10);
  var alerts2 = await window.KorStore.alertsList(1);
  T('6-37 오류 신고 저장', alerts2.some(function(a){ return a.kind === 'problem_error'; }));

  /* 게임 */
  App.startGame('match', unit);
  await settle(5);
  T('6-38 게임 화면', !$('gameView').hidden && App.gameType() === 'match', App.gameType());
  T('6-39 좌우 4쌍 8장만', $('gameBody').querySelectorAll('[data-mm]').length === 8,
    $('gameBody').querySelectorAll('[data-mm]').length);
  T('6-39a 40초 타임어택 표시', !!$('matchTimer') && txt('gameBody').indexOf('40초 타임어택') >= 0 &&
    txt('matchTimer').indexOf('40.') >= 0, txt('matchTimer'));
  var matG = App.game();
  /* 교차 리필(2026-12-02) — 보드에서 맞출 수 있는 짝은 1쌍뿐이라 그 자리를 찾아 누른다 */
  var matL0 = -1, matR0 = -1;
  for (var mri = 0; mri < matG.left.length && matL0 < 0; mri++) {
    if (!matG.left[mri]) continue;
    for (var mri2 = 0; mri2 < matG.right.length; mri2++) if (matG.right[mri2] && matG.right[mri2].pid === matG.left[mri].pid) { matL0 = mri; matR0 = mri2; break; }
  }
  T('6-39b 보드에 맞출 수 있는 짝은 1쌍', matL0 >= 0 && matR0 >= 0, 'L' + matL0 + '/R' + matR0);
  $('gameBody').querySelector('[data-mm="a"][data-mi="' + matL0 + '"]').click();
  await settle(3);
  T('6-40 첫 카드가 파랗게 선택', $('gameBody').querySelector('[data-mm="a"][data-mi="' + matL0 + '"]').classList.contains('pick'),
    $('gameBody').querySelector('[data-mm="a"][data-mi="' + matL0 + '"]').className);
  T('6-40a 선택 카드는 하나만', $('gameBody').querySelectorAll('.mm.pick').length === 1);
  $('gameBody').querySelector('[data-mm="b"][data-mi="' + matR0 + '"]').click();
  await settle(3);
  T('6-40b 맞춘 두 장이 초록 반짝', $('gameBody').querySelectorAll('.mm.hit').length === 2 && App.matchFlash() && App.matchFlash().ok === true,
    $('gameBody').querySelectorAll('.mm.hit').length);
  T('6-40c 반짝임 중에는 잠금', $('gameBody').querySelectorAll('[data-mm][disabled]').length === 8);
  T('6-40d 점수 100점·콤보', matG.score() === 100 && matG.state.combo === 1, matG.score());
  App.matchAdvance();
  await settle(3);
  T('6-40e 리필 후 보드 4쌍 유지', $('gameBody').querySelectorAll('[data-mm]').length === 8 && !App.matchFlash(),
    $('gameBody').querySelectorAll('[data-mm]').length);
  /* 2연속 콤보 */
  var matG2 = App.game();
  var l2 = -1, r2 = -1;
  for (var mrj = 0; mrj < matG2.left.length && l2 < 0; mrj++) {
    if (!matG2.left[mrj]) continue;
    for (var mrj2 = 0; mrj2 < matG2.right.length; mrj2++) if (matG2.right[mrj2] && matG2.right[mrj2].pid === matG2.left[mrj].pid) { l2 = mrj; r2 = mrj2; break; }
  }
  $('gameBody').querySelector('[data-mm="a"][data-mi="' + l2 + '"]').click();
  $('gameBody').querySelector('[data-mm="b"][data-mi="' + r2 + '"]').click();
  await settle(3);
  T('6-40f 2연속 ×2 배지·+200점', txt('gameBody').indexOf('2연속 ×2') >= 0 && matG2.state.combo === 2 && matG2.score() === 300,
    matG2.state.combo + ' / ' + matG2.score());
  App.matchAdvance();
  await settle(3);
  /* 오답 — 빨간 흔들림·콤보 리셋 */
  var matG3 = App.game();
  var wl = matG3.left[0], wr = -1;
  for (var mrk = 0; mrk < matG3.right.length; mrk++) if (matG3.right[mrk] && matG3.right[mrk].pid !== wl.pid) { wr = mrk; break; }
  $('gameBody').querySelector('[data-mm="a"][data-mi="0"]').click();
  $('gameBody').querySelector('[data-mm="b"][data-mi="' + wr + '"]').click();
  await settle(3);
  var missScore = matG3.score();
  T('6-40g 오답은 빨간 흔들림·콤보 0·감점 없음', $('gameBody').querySelectorAll('.mm.bad').length === 2 && matG3.state.combo === 0 && missScore === 300,
    matG3.state.combo + ' / ' + missScore);
  App.matchClear();
  await settle(3);
  T('6-40h 오답 흔들림 해제', $('gameBody').querySelectorAll('.mm.bad').length === 0);
  /* 60초 종료 화면 */
  App.matchFinish('time');
  await settle(5);
  T('6-40i 종료 화면에 점수·최대 콤보', txt('gameBody').indexOf('40초 종료') >= 0 && txt('gameBody').indexOf('최대 콤보') >= 0,
    txt('gameBody').slice(0, 80));
  T('6-40j 배포 버전 표시', txt('verHome').indexOf('v') === 0 || txt('verLogin').indexOf('v') === 0,
    txt('verHome') + '/' + txt('verLogin'));

  /* ---------- 💨 암기 빈칸 스피드: 개념어 보기 10개 터치 선택 (2026-12-02 개편) ---------- */
  App.startGame('sprint', unit);
  await settle(5);
  T('6-41a 스피드 화면', !$('gameView').hidden && App.gameType() === 'sprint', App.gameType());
  T('6-41b 텍스트 입력창·자동 키보드 없음', !$('gameBody').querySelector('input,textarea') && !$('sprintInput'));
  var spChips = $('gameBody').querySelectorAll('[data-sp]');
  T('6-41c 보기 칩 6개', spChips.length === 6, spChips.length);
  var spLabels = Array.prototype.map.call(spChips, function(n){ return n.textContent; });
  var spSorted = spLabels.slice().sort(function(a,b){ return window.KorUtil.koCompare(a,b); });
  T('6-41d 보기는 가나다순', spLabels.join('|') === spSorted.join('|'), spLabels.join(','));
  var spGame = App.game();
  var spIt = spGame.current();
  T('6-41e 정답이 보기 안에', spLabels.indexOf(spIt.a) >= 0, spIt.a);
  var spWrong = null, spRight = null;
  for (var spi = 0; spi < spChips.length; spi++) {
    var spv = spChips[spi].getAttribute('data-sp');
    if (spv === spIt.a) spRight = spChips[spi]; else if (!spWrong) spWrong = spChips[spi];
  }
  var spIdx0 = spGame.state.idx;
  spWrong.click();
  await settle(3);
  var spAfter = null, spAfterR = null;
  var spNow = $('gameBody').querySelectorAll('[data-sp]');
  for (var spn = 0; spn < spNow.length; spn++) {
    if (spNow[spn].getAttribute('data-sp') === spIt.a) spAfterR = spNow[spn];
    else if (spNow[spn].getAttribute('data-sp') === spWrong.getAttribute('data-sp')) spAfter = spNow[spn];
  }
  T('6-41f 오답 칩은 빨강·정답 칩은 초록', !!spAfter && !!spAfterR && spAfter.classList.contains('no') && spAfterR.classList.contains('ok'),
    (spAfter ? spAfter.className : 'none') + ' / ' + (spAfterR ? spAfterR.className : 'none'));
  T('6-41g 오답 안내에 정답 표시', txt('gameBody').indexOf('정답은') >= 0 && txt('gameBody').indexOf(spIt.a) >= 0, txt('gameBody').slice(-50));
  T('6-41h 채점 중에는 넘어가지 않고 가능 잠금', spGame.state.idx === spIdx0 && App.sprintFeedback() && App.sprintFeedback().ok === false,
    spGame.state.idx + ' / ' + JSON.stringify(App.sprintFeedback()));
  T('6-41i 채점 중 보기 잠금', $('gameBody').querySelectorAll('[data-sp][disabled]').length === spChips.length);
  App.advanceSprint();
  await settle(3);
  T('6-41j 0.5초 뒤 다음 문항', spGame.state.idx === spIdx0 + 1 && App.sprintFeedback() === null, spGame.state.idx);
  T('6-41k 다음 문항도 보기 6개', $('gameBody').querySelectorAll('[data-sp]').length === 6);
  var spScore0 = spGame.score();
  var spIt2 = spGame.current(), spHit2 = null;
  var spChips2 = $('gameBody').querySelectorAll('[data-sp]');
  for (var spj = 0; spj < spChips2.length; spj++) if (spChips2[spj].getAttribute('data-sp') === spIt2.a) spHit2 = spChips2[spj];
  spHit2.click();
  await settle(3);
  T('6-41l 정답 터치 즉시 채점', App.sprintFeedback() && App.sprintFeedback().ok === true && spGame.score() > spScore0, spGame.score());
  var spHitNow = null;
  var spListP = $('gameBody').querySelectorAll('[data-sp]');
  for (var spp = 0; spp < spListP.length; spp++) if (spListP[spp].getAttribute('data-sp') === spIt2.a) spHitNow = spListP[spp];
  T('6-41m 정답 칩 초록', !!spHitNow && spHitNow.classList.contains('ok') && spHitNow.className.indexOf('no') < 0, spHitNow ? spHitNow.className : 'none');
  App.advanceSprint();
  await settle(3);
  var spGuard = 0;
  while (!spGame.isDone() && spGuard < 20) {
    var spCur = spGame.current(), spPick = null;
    var spList = $('gameBody').querySelectorAll('[data-sp]');
    for (var spk = 0; spk < spList.length; spk++) if (spList[spk].getAttribute('data-sp') === spCur.a) spPick = spList[spk];
    if (!spPick) break;
    spPick.click(); await settle(2);
    App.advanceSprint(); await settle(2);
    spGuard += 1;
  }
  T('6-41n 스피드 완주', spGame.isDone() && txt('gameBody').indexOf('점!') >= 0, txt('gameBody').slice(0, 50));

  /* ---------- 🎈 풍선 터트리기 (2026-12-02 z11 — 화면 맨 위까지 하늘 · 코카 오프닝 · 상승) ---------- */
  App.startGame('balloon', unit);
  await settle(5);
  T('6-41o 풍선 화면', App.gameType() === 'balloon' && !$('gameView').hidden, App.gameType());
  var bG = App.game();
  T('6-41p 화면 전체가 하늘 — 하늘 무대 안에 문제 띠', !!$('bStage') && !!$('bSky') && !!$('bQ') &&
    $('bStage').querySelector('#bQ') !== null && $('bStage').querySelector('#bSky') !== null,
    $('bStage') ? '무대 있음' : '무대 없음');
  T('6-41p2 점수·진행·나가기는 하늘 위 모서리 칩으로만', !!$('bProg') && !!$('bScore') && !!$('bExit') &&
    txt('bProg').indexOf('1/12') >= 0 && txt('bScore').indexOf('0점') >= 0, txt('bProg') + ' / ' + txt('bScore'));
  T('6-41p3 오프닝 — 코카가 줄에 매단 풍선을 쥐고 있다', !!$('bIntro') &&
    $('bIntro').querySelectorAll('.bi-b').length === 6 && txt('bIntro').indexOf('놓쳤다') >= 0 &&
    bG.balloons().length === 0, $('bIntro') ? $('bIntro').querySelectorAll('.bi-b').length + '개 풍선' : 'none');
  T('6-41p4 코카는 앱 아이콘과 같은 마스코트 그림(mascot-coka-cut.png) — 직접 그린 SVG 얼굴 아님', (function () {
    var idle = $('bKoka') ? $('bKoka').querySelector('img.koka-img') : null;
    var intro = $('bIntro') ? $('bIntro').querySelector('img.bi-coka') : null;
    return !!idle && !!intro &&
      String(idle.getAttribute('src')).indexOf('mascot-coka-cut.png') >= 0 &&
      String(intro.getAttribute('src')).indexOf('mascot-coka-cut.png') >= 0 &&
      !$('bStage').querySelector('svg.koka-svg');
  })(), $('bKoka') ? $('bKoka').innerHTML.slice(0, 90) : 'none');
  T('6-41q 하단 문제 띠 — 번호·빈칸·힌트', txt('bQ').indexOf('문제 1 / 12') >= 0 && !!$('bQ').querySelector('.bl') &&
    txt('bQ').indexOf('@@') < 0 && txt('bQ').indexOf('−80') >= 0, txt('bQ'));

  App.balloonTick(0.5);
  T('6-41r 오프닝 동안에는 풍선이 아직 안 떠 있다', bG.balloons().length === 0 && App.balloonIntroOut() === false);
  App.balloonTick(0.6);
  await settle(2);
  var bNodes = $('gameBody').querySelectorAll('[data-bn]');
  T('6-41s 손을 놓으면 풍선 5개가 하늘로 올라온다', bNodes.length === 5 && App.balloonIntroOut() === true &&
    bG.balloons().length === 5, bNodes.length);
  T('6-41s2 풍선을 더 작게(폭 17%) · 끈 달림 · 기울어짐', (function () {
    var ok = true;
    for (var i = 0; i < bNodes.length; i++) {
      var n = bNodes[i];
      if (n.style.width !== '17%') ok = false;
      if (!n.querySelector('.bstr') || !n.querySelector('.bbody')) ok = false;
      if (String(n.style.transform).indexOf('rotate') < 0) ok = false;
      if (!n.style.top || String(n.style.top).indexOf('%') < 0) ok = false;
    }
    return ok && bNodes[0].style.width === '17%';
  })(), bNodes.length ? (bNodes[0].style.width + ' / ' + bNodes[0].style.transform) : 'none');
  T('6-41s3 풍선 5개가 서로 다른 높이·자리에서 올라온다', (function () {
    var tops = {}, lefts = {}, i;
    for (i = 0; i < bNodes.length; i++) { tops[bNodes[i].style.top] = 1; lefts[bNodes[i].style.left] = 1; }
    return Object.keys(tops).length === 5 && Object.keys(lefts).length === 5;
  })());
  var bRight = bG.currentBalloon(), bWrong = null;
  bG.balloons().forEach(function (bb) { if (!bWrong && bb.id !== bRight.id) bWrong = bb; });
  T('6-41t 지금 문제의 정답 풍선이 하늘에 있음', !!bRight && !!bWrong, bRight ? bRight.text : 'none');
  var wrongEl = $('gameBody').querySelector('[data-bn="' + bWrong.id + '"]');
  wrongEl.click();
  await settle(3);
  T('6-41u 오답 풍선 −80 · 빨간 흔들림 · 풍선은 터지지 않는다', bG.score() === -80 && bG.state.wrongs === 1 &&
    wrongEl.classList.contains('bad') && bG.balloons().length === 5 && wrongEl.disabled !== true, bG.score());
  var rightEl = $('gameBody').querySelector('[data-bn="' + bRight.id + '"]');
  rightEl.click();
  await settle(3);
  T('6-41v 정답 풍선 +100 · 펑', bG.score() === 20 && bG.state.hits === 1 &&
    rightEl.classList.contains('pop') && rightEl.classList.contains('good'), bG.score());
  var yKeep = {};
  bG.balloons().forEach(function (bb) { yKeep[bb.id] = bb.y; });
  App.balloonAdvance();
  await settle(3);
  T('6-41w 터진 풍선만 사라지고 나머지는 그 자리에서 계속 올라간다', bG.state.idx === 1 &&
    $('gameBody').querySelector('[data-bn="' + bRight.id + '"]') === null &&
    bG.balloons().every(function (bb) { return yKeep[bb.id] === undefined || bb.y === yKeep[bb.id]; }) &&
    $('gameBody').querySelectorAll('[data-bn]').length === 5,
    '남은 풍선 ' + $('gameBody').querySelectorAll('[data-bn]').length + '개');
  T('6-41w2 진행 칩과 문제 번호가 다음으로', txt('bProg').indexOf('2/12') >= 0 && txt('bQ').indexOf('문제 2 / 12') >= 0,
    txt('bProg') + ' / ' + txt('bQ').slice(0, 26));
  var bUp = bG.currentBalloon();
  var yA = bUp.y;
  App.balloonTick(1);
  await settle(2);
  var upEl = $('gameBody').querySelector('[data-bn="' + bUp.id + '"]');
  T('6-41x 1초에 8~10% 위로 올라간다(내려오지 않음)', yA - bUp.y >= 8.0 && yA - bUp.y <= 10.0 &&
    upEl.style.top === bUp.y.toFixed(2) + '%', yA.toFixed(1) + ' → ' + bUp.y.toFixed(1) + '%');
  /* 지금 문제의 풍선이 하늘 끝으로 날아가면 아래 문제 띠가 곧바로 다음 문제로 바뀐다 */
  var bEsc = bG.currentBalloon(), qBefore = txt('bQ');
  bEsc.y = bG.top + 0.4;
  App.balloonTick(0.3);
  await settle(3);
  T('6-41x2 지금 문제의 풍선을 놓치면 문제 띠가 바로 다음 문제로', bG.state.lost >= 1 && txt('bQ') !== qBefore &&
    txt('bQ').indexOf('문제 ' + (bG.state.idx + 1) + ' / 12') >= 0 &&
    txt('bProg').indexOf((bG.state.idx + 1) + '/12') >= 0, txt('bQ').slice(0, 28));
  var bGuard = 0;
  while (!bG.isDone() && bGuard < 500) { App.balloonTick(1); bGuard += 1; }
  await settle(3);
  T('6-41y 풍선이 모두 하늘로 날아가면 종료', bG.isDone() && bG.state.finishReason === 'gone' &&
    txt('gameBody').indexOf('하늘로 날아갔어요') >= 0, txt('gameBody').slice(0, 40));
  T('6-41z 결과 화면에 정답·놓침·최고 기록', txt('gameBody').indexOf('터트린 정답') >= 0 &&
    txt('gameBody').indexOf('놓친 풍선') >= 0 && txt('gameBody').indexOf('최고 기록') >= 0, txt('gameBody').slice(0, 90));
  App.startGame('balloon', unit);
  await settle(3);
  T('6-41z2 화면을 떠나면 하늘 무대도 사라진다', (function () {
    App.home();
    return $('gameView').hidden && App.balloonLooping() === false;
  })(), App.balloonLooping());
  App.startGame('balloon', unit);
  await settle(3);
  var exitBtn = $('bExit');
  exitBtn.click();
  await settle(3);
  /* 2026-12-03 사용자 지정 — 게임에서 ✕/나가기를 누르면 홈이 아니라 게임 모음 메뉴로 */
  T('6-41z3 ✕를 누르면 게임 모음 메뉴로', !$('gameView').hidden && $('gameBody').querySelectorAll('[data-game]').length >= 6,
    txt('gameSub') + ' / ' + $('gameBody').querySelectorAll('[data-game]').length);
  App.leaveGame();
  await settle(3);
  T('6-41z4 모음 화면에서 나가면 학습 목록으로', !$('homeView').hidden && $('gameView').hidden, txt('homeTitle'));

  /* ---------- 진입 훅 O/X 보기 기호 중복 없음 (2026-12-02 제보) ---------- */
  window.localStorage.removeItem('tamsa.snap.v1.st-minjun.sci-matter');
  App.openUnit('sci-matter');
  await settle(10);
  var hb = $('lessonBody').querySelectorAll('[data-act="hook"]');
  T('6-40s O/X 훅 보기 두 개', hb.length === 2, hb.length);
  T('6-40t 보기 글자는 O·X 하나만', hb.length === 2 && hb[0].textContent.trim() === 'O' && hb[1].textContent.trim() === 'X',
    hb.length ? ('[' + hb[0].textContent.trim() + '] [' + hb[1].textContent.trim() + ']') : '');
  T('6-40u 보기에 ⭕·❌ 중복 없음', txt('lessonBody').indexOf('⭕ O') < 0 && txt('lessonBody').indexOf('❌ X') < 0);
  App.home();
  await settle(5);

  /* 암기법 대백과 */
  App.openEncy('sci');
  await settle(3);
  T('6-41 암기 대백과 화면', !$('encyView').hidden);
  T('6-42 과학 암기법 10개 이상', $('encyBody').querySelectorAll('.ency-item').length >= 10,
    $('encyBody').querySelectorAll('.ency-item').length);
  T('6-43 커리큘럼 5단계', $('encyBody').textContent.indexOf('5단계') >= 0);

  /* 엔진으로 끝까지 진행 → 리포트 */
  var L = App.engine();
  App.home();
  App.openUnit('sci-matter');
  await settle(5);
  var eng = App.engine();
  var u2 = window.KOR_UNITS['sci-matter'];
  eng.answerHook(true); eng.next();
  while (eng.current().stage === 'concept') eng.nextConcept();
  while (eng.current().stage === 'blank') { var it = eng.current().item; eng.answerBlank(it.answer); eng.nextBlank(); }
  while (eng.current().stage === 'ox') {
    var o = eng.current().item;
    if (eng.S().ox.phase === 'ask') { eng.answerOx(o.answer); if (eng.S().ox.phase === 'fix') eng.answerFix(o.fix.answer); }
    eng.nextOx();
  }
  while (eng.current().stage === 'mc') { var mm = eng.current().item; eng.answerMc(mm.answerIndex); eng.nextMc(); }
  while (eng.current().stage === 'essay') { var e2 = eng.current().item; eng.answerEssay(e2.model); eng.nextEssay(); }
  App.render();
  await settle(20);
  T('6-44 완료 후 리포트', !$('reportView').hidden, App.state().view);
  T('6-45 리포트 정답률', txt('reportBody').indexOf('%') >= 0);
  T('6-46 리포트에 게임 카드', $('reportBody').querySelectorAll('[data-game]').length === 6,
    $('reportBody').querySelectorAll('[data-game]').length);   /* 2026-12-03: 짝·스피드·풍선 + 카드뒤집기·행맨·틱타토 = 6개(과학은 연표 없음) */
  T('6-47 완료 후 목록 잠금 해제', txt('listBtn').indexOf('🔒') < 0, txt('listBtn'));

  /* 리포트에서 홈 */
  $('reportBody').querySelector('[data-rep="home"]').click();
  await settle(10);
  T('6-48 홈 복귀', !$('homeView').hidden);

  /* ---------- 개념어 단어 상자(3차 X 바른 답) ---------- */
  App.openUnit('his-prehistory');
  await settle(5);
  var e3 = App.engine();
  e3.answerHook(true); e3.next();
  while (e3.current().stage === 'concept') e3.nextConcept();
  while (e3.current().stage === 'blank') { var bi3 = e3.current().item; e3.answerBlank(bi3.answer); e3.nextBlank(); }
  while (e3.current().stage === 'ox' && e3.S().ox.phase === 'ask' && e3.current().item.answer !== false) {
    e3.answerOx(true); e3.nextOx();
  }
  var o3 = e3.current().item;
  e3.answerOx(false);
  App.render();
  await settle(5);
  var fchips = $('lessonBody').querySelectorAll('.wb-chip');
  T('6-48a X 바른 답 화면에 단어 상자 10개', fchips.length === 10, fchips.length);
  T('6-48b 번호 보기 없음', $('lessonBody').querySelectorAll('.choice-grid').length === 0);
  var fans = o3.fix.answer, fhit = null;
  for (var fi = 0; fi < fchips.length; fi++) { if (fchips[fi].getAttribute('data-v') === fans) fhit = fchips[fi]; }
  T('6-48c 바른 답이 상자 안에 있음', !!fhit, fans);
  if (fhit) fhit.click();
  await settle(5);
  T('6-48d 칩 클릭으로 바른 답 통과', $('lessonBody').textContent.indexOf('바른 답까지 확인 완료') >= 0, txt('lessonBody').slice(0, 60));
  App.home();
  await settle(10);

  /* ---------- 5차 서술형 모범답안 — 핵심 개념어 진한 색 강조 (2026-12-02 사용자 지정) ---------- */
  window.KOR_DEMO_PREVIEW = true;
  App.openUnit('his-prehistory');
  await settle(12);
  App.previewJump('essay');
  await settle(8);
  var eItem = App.engine().current().item;
  $('essayInput').value = '뗀석기';
  $('essayInput').fire('input');
  click('[data-act="essay-submit"]');
  await settle(10);
  var modelEl = $('lessonBody').querySelector('.model');
  T('6-42a 서술형 채점 뒤 모범답안이 보인다', !!modelEl && txt('lessonBody').indexOf('모범답안') >= 0,
    modelEl ? modelEl.textContent.slice(0, 40) : 'none');
  var hlNodes = $('lessonBody').querySelectorAll('.model .hl');
  T('6-42b 모범답안의 핵심 개념어가 굵고 진한 색으로 강조된다', hlNodes.length >= 3, hlNodes.length + '곳');
  T('6-42c 강조된 말은 모두 그 문항의 채점 키워드(별칭 포함)', (function () {
    var terms = [];
    (eItem.keywords || []).forEach(function (k) { terms.push(k.k); (k.aliases || []).forEach(function (a) { terms.push(a); }); });
    var ok = true;
    for (var i = 0; i < hlNodes.length; i++) {
      var t = hlNodes[i].textContent;
      if (terms.indexOf(t) < 0) ok = false;
    }
    return ok;
  })(), hlNodes.length ? hlNodes[0].textContent : 'none');
  T('6-42d 키워드가 모두 한 번 이상 강조된다', (function () {
    var texts = [];
    for (var i = 0; i < hlNodes.length; i++) texts.push(hlNodes[i].textContent);
    return (eItem.keywords || []).every(function (k) {
      return texts.indexOf(k.k) >= 0 || (k.aliases || []).some(function (a) { return texts.indexOf(a) >= 0; });
    });
  })(), (eItem.keywords || []).map(function (k) { return k.k; }).join(','));
  T('6-42e 모범답안 글자는 그대로 — 밑줄(u) 대신 색 강조', (function () {
    if (!modelEl) return false;
    if ($('lessonBody').querySelectorAll('.model u').length > 0) return false;
    return modelEl.textContent.indexOf(eItem.model) >= 0;
  })(), modelEl ? modelEl.textContent.length + '자' : 'none');
  T('6-42f 모범답안에 "핵심어" 안내 배지', txt('lessonbody'.replace('lessonbody', 'lessonBody')).indexOf('핵심어') >= 0 &&
    !!$('lessonBody').querySelector('.model-key'));
  window.KOR_DEMO_PREVIEW = false;
  App.home();
  await settle(6);
  window.localStorage.removeItem('tamsa.snap.v1.st-minjun.his-prehistory');   /* 다음 검사가 처음부터 시작하도록 */

  /* 하원 */
  $('outBtn').click();
  await settle(30);
  T('6-49 하원 후 로그인 화면', !$('loginView').hidden && $('homeView').hidden);
});

/* 뒤로가기 잠금 함수가 예외 없이 동작 */
T('6-50 뒤로가기 가드 준비', typeof App.tryList === 'function');
"""

ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "학생 화면 UI")

# 폰 홈 레이아웃 — 과학·사회·역사 3개가 한 화면(≤600px), 헤더 슬림화 (2026-12-02 제보)
css = open(os.path.join(H.APP, "assets", "base.css"), encoding="utf-8").read()
checks = [
    ("과목 탭 3등분", ".subject-tabs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))" in css),
    ("과목 카드 최소폭 해제", ".stab{flex:none;min-width:0" in css),
    ("긴 과목 설명 숨김", ".stab .tg{display:none}" in css),
    ("단원 카드 줄바꿈", ".unit-card{flex-wrap:wrap" in css),
    ("헤더 미리보기·저장 칩 숨김", ".top .tags .chip.preview{display:none !important}" in css and ".top .tags .sync{display:none}" in css),
    ("모범답안 핵심어 강조(굵은 파랑+은은한 배경)", ".model .hl{color:#1d4ed8;font-weight:900" in css and "rgba(29,78,216" in css),
    ("모범답안 핵심어 안내 배지", ".model-key{" in css),
    ("풍선 무대는 화면 전체 고정 레이어", ".balloon-stage{position:fixed;inset:0" in css),
    ("풍선은 17%로 작게", "font-size:clamp(9.5px,2.65vw,13px)" in css),
]
for name, cond in checks:
    print("  [%s] %s" % ("PASS" if cond else "FAIL", name))
ok = ok and all(c for _, c in checks)
sys.exit(0 if ok else 1)

# -*- coding: utf-8 -*-
"""4차 1차 쪼개기 — 부정형 발문 O/X 판정 · 본문제 카드 배치 · 맨 위 스크롤.

2026-12-02 제보:
1) "옳지 않은 것은 / 틀린 것은 / 아닌 것은 / 거리가 먼 것은" 같은 부정문 5지선다에서
   정답(틀린 설명) 선지에 O를 누르면 오답, X를 눌러야만 통과됐다.
   → 부정형이면 정답 선지 X, 나머지 네 선지 O 로 판정해야 한다.
2) 모바일에서 1차 쪼개기로 들어가면 본문제 카드가 상단 고정 헤더 뒤로 올라가 가려졌다.
   → 본문제 질문을 쪼개기 카드 맨 위에 두고, 단계·국면이 바뀌면 맨 위부터 보여 준다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx("index.html")
ctx.eval(H.RUNNER)

TEST_JS = r"""
var App = window.KorApp;
var Neg = {};   /* 데이터가 부정형으로 표시한 문항 */

/* 전 단원 5지선다를 한 번씩 — 발문 판별·정오 방향 전수 점검 */
function eachMc(fn){
  var n = 0;
  for (var uid in window.KOR_UNITS){
    var u = window.KOR_UNITS[uid];
    var L = window.KorLesson(u);
    for (var i = 0; i < (u.mc || []).length; i++){
      fn(u, L, u.mc[i], uid);
      n += 1;
    }
  }
  return n;
}

runMain(async function(){
  await settle(20);

  /* ---------- 1. 부정형 발문 판별 (전 문항 전수) ---------- */
  var total = 0, negCount = 0, mismatch = [], badTruth = [], badFlag = [];
  total = eachMc(function(u, L, m, uid){
    var neg = L.splitNegative(m);
    var flagged = m.splitNeg === true;
    if (neg) { negCount += 1; Neg[m.id] = true; }
    if (neg !== flagged) badFlag.push(m.id + ':' + neg + '/' + flagged);
    var o = 0, x = 0;
    for (var i = 0; i < m.choices.length; i++){
      var tr = L.splitTruth(m, i);
      if (i === Number(m.answerIndex)) {
        /* 정답 선지는 부정형이면 '틀린 설명(X)', 긍정형이면 '맞는 설명(O)' */
        if (tr === neg) badTruth.push(m.id + '#' + (i + 1) + ':' + tr + '/' + neg);
      } else if (tr !== neg) {
        badTruth.push(m.id + '#' + (i + 1) + ':' + tr + '/' + neg);
      }
      if (tr) o += 1; else x += 1;
    }
    if (neg ? (o !== 4 || x !== 1) : (o !== 1 || x !== 4)) mismatch.push(m.id + ':' + o + 'O/' + x + 'X');
  });
  T('S-1 5지선다 72문항 전수 점검', total === 72, total);
  T('S-2 부정형 6문항', negCount === 6, negCount + ': ' + Object.keys(Neg).join(','));
  T('S-3 판별과 데이터 표시(splitNeg) 일치', badFlag.length === 0, badFlag.join(' '));
  T('S-4 부정형은 정답 선지만 X, 나머지 4개 O', mismatch.length === 0, mismatch.join(' '));
  T('S-5 선지별 정오 방향 정확', badTruth.length === 0, badTruth.join(' '));
  /* 실제 부정형 문항 id — 새 단원이 부정형을 들고 오면 이 목록에 없어 실패한다 */
  var wantNeg = ['so-s-q02', 'so-s-q07', 'so-s-q08', 'hi-p-q06', 'hi-t-q05', 'hi-g-q05'];
  var gotNeg = Object.keys(Neg).sort().join(',');
  T('S-6 부정형 문항 목록 일치', gotNeg === wantNeg.slice().sort().join(','), gotNeg);
  /* 부정형 낱말이 들어 있는데 부정형으로 보지 않은 문항은 검토 완료 목록에 있어야 한다 */
  var cue = /않|아닌|틀린|잘못|거리가\s*먼|먼\s*것|없는|어려운|무관/;
  var reviewed = { 'sc-m-q03': 1, 'sc-m-q07': 1, 'sc-p-q02': 1, 'so-r-q02': 1 };
  var unknown = [];
  eachMc(function(u, L, m){
    if (!L.splitNegative(m) && cue.test(String(m.stem || '')) && !reviewed[m.id]) unknown.push(m.id);
  });
  T('S-7 부정형 후보 미검토 없음', unknown.length === 0, unknown.join(','));

  /* ---------- 2. 엔진: 부정형 쪼개기 채점 ---------- */
  var uNeg = window.KOR_UNITS['soc-socialization'];
  var itemNeg = null;
  for (var i2 = 0; i2 < uNeg.mc.length; i2++) if (uNeg.mc[i2].id === 'so-s-q08') itemNeg = uNeg.mc[i2];
  var E = window.KorLesson(uNeg);
  E.start();
  E.S().stage = 'mc'; E.S().mc.idx = 7; E.S().mc.phase = 'split'; E.S().mc.split = {};
  var keep = null;
  var rGood = E.answerSplit(0, true);          /* 맞는 설명을 O */
  T('S-8 부정형: 맞는 설명 O 통과', rGood.ok === true && E.S().mc.split[0].ok === true);
  T('S-9 쪼개기 피드백이 뜻을 말해 줌', (rGood.feedback.title || '').indexOf('맞는 설명') >= 0, rGood.feedback.title);
  var rBad = E.answerSplit(Number(itemNeg.answerIndex), true);   /* 틀린 설명(정답 선지)에 O → 오답 */
  T('S-10 부정형: 정답 선지에 O는 오답', rBad.ok === false);
  var rFix = E.answerSplit(Number(itemNeg.answerIndex), false);  /* 틀린 설명은 X */
  T('S-11 부정형: 정답 선지 X 통과', rFix.ok === true);
  for (var i3 = 0; i3 < itemNeg.choices.length; i3++){
    if (i3 !== Number(itemNeg.answerIndex)) E.answerSplit(i3, true);
  }
  T('S-12 다섯 선지 판정 완료 → 오답 원인', E.S().mc.phase === 'cause', E.S().mc.phase);

  /* 긍정형은 예전 그대로 */
  var uPos = window.KOR_UNITS['his-prehistory'];
  var P = window.KorLesson(uPos);
  P.start();
  P.S().stage = 'mc'; P.S().mc.idx = 0; P.S().mc.phase = 'split'; P.S().mc.split = {};
  var pAns = Number(uPos.mc[0].answerIndex);
  T('S-13 긍정형: 정답 선지 O 통과', P.answerSplit(pAns, true).ok === true);
  T('S-14 긍정형: 오답 선지 O는 오답', P.answerSplit((pAns + 1) % 5, true).ok === false);

  /* ---------- 3. 화면: 본문제를 쪼개기 카드 맨 위에 ---------- */
  var scrolls = [];
  window.scrollTo = function(x, y){ scrolls.push([x, y]); };

  $('loginId').value = 'minjun'; $('loginId').fire('input');
  App.pins('1234'); $('loginBtn').click();
  await settle(60);
  App.openUnit('soc-socialization');
  await settle(20);
  var S = App.engine().S();
  S.stage = 'mc'; S.mc.idx = 7; S.mc.phase = 'ask'; S.mc.split = {};
  App.render();
  await settle(5);

  /* 쪼개기로 들어가는 순간 맨 위부터 */
  scrolls = [];
  S.mc.phase = 'split'; S.mc.split = {};
  App.render();
  await settle(5);
  T('S-15 쪼개기 진입 시 맨 위로 스크롤', scrolls.length === 1 && scrolls[0][0] === 0 && scrolls[0][1] === 0,
    JSON.stringify(scrolls));

  var body = $('lessonBody');
  T('S-16 쪼개기 카드 안에 본문제', body.querySelectorAll('.split-card .split-stem').length === 1,
    body.querySelectorAll('.split-card .split-stem').length);
  T('S-17 본문제가 카드 첫 블록', (function(){
    var card = body.querySelector('.split-card');
    var first = card && card.childNodes[0];
    return !!(first && String(first.className).indexOf('split-stem') >= 0);
  })());
  T('S-18 부정형 표시', body.querySelectorAll('.split-stem .chip.neg').length === 1);
  var text = txt('lessonBody');
  T('S-19 부정형 안내 문구', text.indexOf('틀린 설명') >= 0 && text.indexOf('옳으면 O') >= 0);
  T('S-20 선지 5줄 그대로', body.querySelectorAll('.split-row').length === 5,
    body.querySelectorAll('.split-row').length);

  /* 한 선지를 판정해도 같은 국면이면 스크롤을 건드리지 않는다 */
  scrolls = [];
  body.querySelector('[data-act="split"][data-i="0"][data-v="1"]').click();
  await settle(5);
  T('S-21 판정 중에는 스크롤 유지', scrolls.length === 0, JSON.stringify(scrolls));
  T('S-22 화면 판정 반영', App.engine().S().mc.split[0].ok === true);

  /* 정답 선지(5번)는 X 로 눌러야 통과 */
  var ai = Number(App.engine().current().item.answerIndex);
  body.querySelector('[data-act="split"][data-i="' + ai + '"][data-v="1"]').click();
  await settle(5);
  T('S-23 화면: 정답 선지 O는 오답', App.engine().S().mc.split[ai].ok === false);
  T('S-23b 오답 판정은 그 자리에서 다시 보라고 알려 줌',
    body.querySelectorAll('.split-row .why.redo').length === 1, txt('lessonBody').indexOf('한 번 더') >= 0);
  /* 2026-12-02 제보(X만 눌러져) — 틀린 버튼을 눌렀을 때도 버튼 색이 바로 바뀌어야 반응이 보인다 */
  T('S-23c 잘못 누른 버튼도 빨갛게 표시',
    body.querySelector('[data-act="split"][data-i="' + ai + '"][data-v="1"]').classList.contains('bad'),
    body.querySelector('[data-act="split"][data-i="' + ai + '"][data-v="1"]').className);
  body.querySelector('[data-act="split"][data-i="' + ai + '"][data-v="0"]').click();
  await settle(5);
  T('S-24 화면: 정답 선지 X는 통과', App.engine().S().mc.split[ai].ok === true);
  T('S-24b 맞힌 선지 버튼은 초록으로 표시',
    body.querySelector('[data-act="split"][data-i="' + ai + '"][data-v="0"]').classList.contains('on'),
    body.querySelector('[data-act="split"][data-i="' + ai + '"][data-v="0"]').className);
  T('S-24c 맞힌 선지는 잠김(버튼 비활성)',
    body.querySelector('[data-act="split"][data-i="' + ai + '"][data-v="0"]').disabled === true);
  /* 맞힌 선지를 다른 버튼으로 다시 눌러도 판정이 뒤집히지 않는다 */
  var eng2 = App.engine();
  eng2.answerSplit(ai, true);
  T('S-24d 맞힌 선지는 다시 눌러도 뒤집히지 않음', eng2.S().mc.split[ai].ok === true);

  /* 긍정형 화면 문구 */
  App.openUnit('his-prehistory');
  await settle(20);
  var S2 = App.engine().S();
  S2.stage = 'mc'; S2.mc.idx = 0; S2.mc.phase = 'split'; S2.phase = 'split'; S2.mc.split = {};
  App.render();
  await settle(5);
  var t2 = txt('lessonBody');
  T('S-25 긍정형 안내 문구', t2.indexOf('질문에 맞는 선지는') >= 0, t2.slice(0, 80));
  T('S-26 긍정형에는 부정형 칩 없음', $('lessonBody').querySelectorAll('.split-stem .chip.neg').length === 0);
});
"""

ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "4차 1차 쪼개기 · 부정형 O/X · 본문제 배치")
sys.exit(0 if ok else 1)

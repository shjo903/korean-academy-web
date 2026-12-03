# -*- coding: utf-8 -*-
"""코카톡 등원 브리핑 · 하원 리포트 (2026-12-02)

  1. 로그인하면 🎯 오늘의 수업 목표·진도 계획 카드가 학부모 방(코카톡)에 한 장 올라간다.
  2. 하원하면 📋 오늘의 수업 리포트 카드가 오늘 푼 문제로 만들어진다.
  3. 같은 날 다시 로그인·하원해도 같은 종류는 한 장만.
  4. 원장님 미리보기에서는 아무 카드도 올라가지 않는다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H

BODY = r"""
var App = window.KorApp, S = window.KorStore;
function cards(){ var db = JSON.parse(window.localStorage.getItem('tamsa.demo.v1') || '{}'); return db.chatCards || []; }
function cardsOf(type){ return cards().filter(function(c){ return c.card_type === type; }); }

$('loginId').value = 'minjun';
$('loginId').fire('input');
App.pins('1234');
$('loginBtn').click();
await settle(120);

T('1-1 등원 브리핑 1장', cardsOf('briefing').length === 1, cards().length);
var b = cardsOf('briefing')[0] || { payload: {} };
T('1-2 앱 표시 tamsa', b.app === 'tamsa', b.app);
T('1-3 제목', b.payload.title === '오늘의 수업 목표 · 진도 계획', b.payload.title);
T('1-4 교재·단원', !!b.payload.textbook && !!b.payload.unit, b.payload.textbook + ' / ' + b.payload.unit);
T('1-5 학습 단계·문항 수', !!b.payload.steps && b.payload.items > 0, b.payload.steps + ' / ' + b.payload.items);
T('1-6 등원 시각', !!b.payload.inAt, b.payload.inAt);

/* 오늘 문제 한 개 실제로 풀기 — 훅 정답 선택 */
App.openUnit(b.payload.unit ? Object.keys(window.KOR_UNITS).filter(function(k){ return window.KOR_UNITS[k].label === b.payload.unit || window.KOR_UNITS[k].title === b.payload.unit.split(' ').slice(1).join(' '); })[0] : 'sci-cells');
await settle(20);
var hookBtns = $('lessonBody').querySelectorAll('[data-act="hook"]');
if (hookBtns.length){
  var unitObj = window.KOR_UNITS[App.state().unit];
  var want = unitObj && unitObj.hook ? (unitObj.hook.answer ? 0 : 1) : 0;
  hookBtns[want].click();
  await settle(30);
}
var before = cardsOf('dailyreport').length;
T('2-0 하원 전 리포트 없음', before === 0, before);
App.doCheckout();
await settle(150);
var reps = cardsOf('dailyreport');
T('2-1 하원하면 리포트 1장', reps.length === 1, reps.length);
var r = reps[0] || { payload: {} };
T('2-2 앱 표시 tamsa', r.app === 'tamsa', r.app);
T('2-3 문항·정답률', r.payload.items >= 1 && r.payload.accuracy >= 0 && r.payload.accuracy <= 100,
  r.payload.items + '문항 / ' + r.payload.accuracy + '%');
T('2-4 단원 표시', !!r.payload.unit, r.payload.unit);
T('2-5 단계별 결과', r.payload.stages && r.payload.stages.length >= 1, JSON.stringify(r.payload.stages));
T('2-6 하원 시각', !!r.payload.outAt, r.payload.outAt);
T('2-7 리포트에 과목·앱', !!r.payload.subject && r.payload.app === 'tamsa',
  r.payload.subject + ' / ' + r.payload.app);
T('2-8 보관함 표시(archive)', r.payload.archive === true);
T('2-9 등·하원 시각 함께', !!r.payload.inAt && !!r.payload.outAt, r.payload.inAt + ' ~ ' + r.payload.outAt);
T('2-10 단계 이름은 한글(기기 이름 main 노출 없음)', r.payload.stages.every(function(x){ return !/[a-z_]/.test(x.name); }),
  JSON.stringify(r.payload.stages.map(function(x){ return x.name; })));

/* 같은 날 다시 로그인 → 브리핑은 한 장 그대로 */
$('loginId').value = 'minjun';
$('loginId').fire('input');
App.pins('1234');
$('loginBtn').click();
await settle(120);
T('3-1 같은 날 브리핑 중복 없음', cardsOf('briefing').length === 1, cardsOf('briefing').length);

/* 미리보기에서는 카드가 올라가지 않는다 */
await S.loginStaff('admin', '2468');
S.setPreview(true);
var n = cards().length;
var res = await S.postChatCards([{ card_type: 'briefing', app: 'tamsa', payload: { title: '미리보기' } }]);
T('4-1 미리보기는 건너뜀', res && res.skipped === true, JSON.stringify(res));
T('4-2 카드 수 그대로', cards().length === n, cards().length);
"""


def main():
    ctx = H.new_ctx("index.html")
    ctx.eval(H.RUNNER)
    ctx.eval("runMain(async function(){\n" + BODY + "\n});")
    H.pump(ctx)
    return 0 if H.report(H.collect(ctx), "코카톡 등원 브리핑 · 하원 리포트") else 1


if __name__ == "__main__":
    sys.exit(main())

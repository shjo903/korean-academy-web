# -*- coding: utf-8 -*-
"""📱 통합 학습 패드 ↔ 과학사회끝판왕 앱 (2026-12-03)

  1. padFinish() — 오늘 푼 문제가 있으면 📋 수업 리포트를 학부모 코카톡 방에 올리고
     서버 로그아웃한 뒤 로그인 화면으로 돌아간다. (하원 출결은 남기지 않는다 — 다음 과목으로 가는 길)
  2. 같은 날 다시 마쳐도 리포트는 한 장.
  3. 오늘 푼 문제가 없으면 리포트 없이 로그아웃만.
  4. js/pad-bridge.js — 패드 안에서만, 패드 주소에서만 로그인 정보를 받는다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import harness as H

BODY = r"""
var App = window.KorApp, S = window.KorStore;
function db(){ return JSON.parse(window.localStorage.getItem('tamsa.demo.v1') || '{}'); }
function cardsOf(type){ return (db().chatCards || []).filter(function(c){ return c.card_type === type; }); }
function login(id){
  $('loginId').value = id;
  $('loginId').fire('input');
  App.pins('1234');
  $('loginBtn').click();
}
function answerOne(){
  var list = Object.keys(window.KOR_UNITS);
  App.openUnit(list[0]);
  var hookBtns = $('lessonBody').querySelectorAll('[data-act="hook"]');
  if (hookBtns.length){
    var u = window.KOR_UNITS[App.state().unit];
    var want = u && u.hook ? (u.hook.answer ? 0 : 1) : 0;
    hookBtns[want].click();
  }
}

/* ---------- 1. 오늘 문제를 풀고 패드에서 마치기 ---------- */
login('minjun');
await settle(120);
T('1-0 학생 로그인', App.state().view === 'home', App.state().view);
answerOne();
await settle(40);
T('1-1 오늘 문제 1개', App.attempts().length >= 1, App.attempts().length);
T('1-2 아직 리포트 없음', cardsOf('dailyreport').length === 0, cardsOf('dailyreport').length);

var r1 = await window.KorPadTarget.finish('switch');
await settle(60);
T('1-3 마치기 결과', r1 && r1.ok === true && r1.loggedIn === true && r1.report === 'sent', JSON.stringify(r1));
T('1-4 학부모 방에 수업 리포트', cardsOf('dailyreport').length === 1, cardsOf('dailyreport').length);
var rep = cardsOf('dailyreport')[0] || { payload: {} };
T('1-5 리포트는 과학사회 앱 카드', rep.app === 'tamsa', rep.app);
T('1-6 오늘 문항이 들어 있다', Number(rep.payload.items) >= 1, rep.payload.items);
T('1-7 서버 로그아웃', !S.session(), JSON.stringify(S.session()));
T('1-8 로그인 화면으로', App.state().view === 'login', App.state().view);
T('1-9 하원 출결은 남기지 않는다', (function(){
  var st = db().state || {};
  return Object.keys(st).every(function(k){ return !(st[k] && st[k].out); });
})());

/* ---------- 2. 다시 마쳐도 리포트는 한 장 ---------- */
login('minjun');
await settle(120);
var r2 = await window.KorPadTarget.finish('logout');
await settle(40);
T('2-1 두 번째는 already', r2 && r2.ok === true && r2.report === 'already', JSON.stringify(r2));
T('2-2 리포트는 한 장', cardsOf('dailyreport').length === 1, cardsOf('dailyreport').length);

/* ---------- 3. 오늘 푼 문제가 없으면 리포트 없이 로그아웃 ---------- */
login('seoyeon');
await settle(120);
var r3 = await window.KorPadTarget.finish('logout');
await settle(40);
T('3-1 푼 문제 없음 → report none', r3 && r3.ok === true && r3.report === 'none', JSON.stringify(r3));
T('3-2 그래도 로그아웃', !S.session() && App.state().view === 'login', App.state().view);

/* ---------- 4. 로그인 전 ---------- */
var r4 = await window.KorPadTarget.finish('logout');
T('4-1 로그인 전이면 loggedIn false', r4 && r4.ok === true && r4.loggedIn === false, JSON.stringify(r4));
"""


def run():
    ctx = H.new_ctx("index.html")
    ctx.eval(H.RUNNER)
    ctx.eval("runMain(async function(){\n" + BODY + "\n});")
    H.pump(ctx)
    return H.report(H.collect(ctx), "📱 통합 패드 ↔ 과학사회 앱")


def file_checks():
    out = []
    def T(name, cond, detail=""):
        out.append({"name": name, "pass": bool(cond), "detail": str(detail)})

    js = open(os.path.join(APP, "js", "student.js"), encoding="utf-8").read()
    br = open(os.path.join(APP, "js", "pad-bridge.js"), encoding="utf-8").read()
    html = open(os.path.join(APP, "index.html"), encoding="utf-8").read()

    T("패드가 부르는 창구", "window.KorPadTarget = { finish: padFinish }" in js.replace("  ", " "))
    block = js.split("function padFinish(")[1].split("/* =====================================================================\n     홈")[0]
    T("리포트를 먼저 보내고 로그아웃", block.index("sendReport()") < block.index("Store.logout()"))
    T("패드 다리 스크립트", '<script src="js/pad-bridge.js' in html)
    T("패드 안에서만 동작", "window.self === window.top" in br)
    T("패드 주소만 믿는다", "koka-parent.vercel.app" in br and "isPad(e.origin)" in br)
    T("부모 창이 보낸 말만", "e.source !== window.parent" in br)
    T("마치면 finished 로 답한다", "post('finished'" in br and "KorPadTarget" in br)
    return H.report(out, "📱 통합 패드 ↔ 과학사회 앱 — 파일 검사")


def bridge_js():
    return r"""
var Store = window.KorStore;
var __q = [];
globalThis.setTimeout = function(fn, ms){ __q.push(fn); return __q.length; };
globalThis.clearTimeout = function(){};
async function flush(n){
  n = n || 40;
  for (var i = 0; i < n; i++){
    await null;
    var batch = __q; __q = [];
    for (var k = 0; k < batch.length; k++){ try { batch[k](); } catch (e) {} }
  }
}
function deliver(data, origin){
  document.fire('win:message', {source: window.parent, origin: origin || 'https://koka-parent.vercel.app', data: data});
}
function sent(){ return window.__sent; }

$('loginView').offsetParent = document.body;
window.__sent = [];
deliver({kokaPad: 'auth', login: 'minjun', pin: '1234', name: '김민준', role: 'student'}, 'https://evil.example.com');
await flush(20);
T('B-1 패드가 아닌 곳은 무시', window.KorApp.state().view === 'login' && !sent().length, JSON.stringify(sent()));

window.__sent = [];
deliver({kokaPad: 'auth', login: 'minjun', pin: '1234', name: '김민준', role: 'student'});
await flush(80);
T('B-2 패드에서 자동 로그인', window.KorApp.state().view === 'home', window.KorApp.state().view);
T('B-3 로그인됨을 알림', sent().some(function(m){ return m.kokaPad === 'logged-in'; }), JSON.stringify(sent()));
T('B-4 로그인한 학생', Store.session() && Store.session().student.name === '김민준');

window.__sent = [];
deliver({kokaPad: 'finish', reason: 'switch'});
await flush(50);
T('B-5 마치면 finished 로 답한다', sent().some(function(m){ return m.kokaPad === 'finished' && m.ok === true; }),
  JSON.stringify(sent()));
T('B-6 로그아웃됨', window.KorApp.state().view === 'login' && !Store.session(), window.KorApp.state().view);

/* ---------- 원장님은 미리보기로 ---------- */
$('loginView').offsetParent = document.body;
$('staffPw').offsetParent = document.body;      /* 검사용 화면 틀에는 레이아웃이 없다 */
window.__sent = [];
deliver({kokaPad: 'auth', login: 'admin', pin: '2468', name: '원장', role: 'owner'});
await flush(120);
T('B-7 원장님은 미리보기로 들어간다', window.KorApp.state().view === 'home' && window.KorApp.previewOn() === true,
  window.KorApp.state().view + ' / ' + window.KorApp.previewOn());
T('B-8 원장님도 로그인됨을 알린다', sent().some(function(m){ return m.kokaPad === 'logged-in'; }), JSON.stringify(sent()));
var pr = await window.KorPadTarget.finish('logout');
T('B-9 미리보기도 마치면 로그인 화면', window.KorApp.state().view === 'login', window.KorApp.state().view);
"""


def run_bridge():
    ctx = H.new_ctx("index.html")
    ctx.eval("window.self = {}; window.top = window; window.__sent = [];\n"
             "window.parent = {postMessage: function(m){ window.__sent.push(m); }};")
    ctx.eval(open(os.path.join(APP, "js", "pad-bridge.js"), encoding="utf-8").read())
    ctx.eval(H.RUNNER)
    ctx.eval("runMain(async function(){\n" + bridge_js() + "\n});")
    H.pump(ctx)
    return H.report(H.collect(ctx), "📱 패드 다리 — 과학사회 앱 실제 로그인/마치기")


def main():
    a = run()
    b = run_bridge()
    c = file_checks()
    return 0 if (a and b and c) else 1


if __name__ == "__main__":
    sys.exit(main())

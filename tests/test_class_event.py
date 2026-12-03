# -*- coding: utf-8 -*-
"""📘 과목별 수업 시작·전환 알림 — 과학사회끝판왕(과학·사회·역사) (2026-12-03)

수학 앱과 같은 서버 RPC(app_post_class_event)를 쓰고, 과학사회끝판왕은 한 앱에 과목이 셋이라
  · 앱을 열면 지금 고른 과목으로 "🧪 과학 수업을 시작합니다."
  · 과목 탭을 바꾸면 "🧪 과학 수업을 마치고 🌏 사회 수업을 시작합니다!"
  · 같은 과목으로 다시 들어오면 아무것도 보내지 않는다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BODY = r"""
var App = window.KorApp, S = window.KorStore;
function demo(){ return JSON.parse(window.localStorage.getItem('tamsa.demo.v1') || '{}'); }
function logOf(sid){
  var l = demo().classLog || {};
  var d = new Date(), p = function(n){ return (n < 10 ? '0' : '') + n; };
  var day = d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
  return l[sid + '|' + day] || null;
}

/* ---------- 1. 문구 ---------- */
T('첫 과목 문구', S.classEventText('', '과학') === '🧪 과학 수업을 시작합니다.', S.classEventText('', '과학'));
T('과목 전환 문구', S.classEventText('과학', '사회') === '🧪 과학 수업을 마치고 🌏 사회 수업을 시작합니다!',
  S.classEventText('과학', '사회'));
T('역사 이모지', S.classEventText('', '역사') === '🏛️ 역사 수업을 시작합니다.');

/* ---------- 2. 로그인하면 과학 수업 시작 ---------- */
$('loginId').value = 'minjun';
$('loginId').fire('input');
App.pins('1234');
$('loginBtn').click();
await settle(160);
var sid = (S.session() && S.session().student) ? S.session().student.id : '';
var l1 = logOf(sid);
T('로그인하면 오늘 과목 기록', !!l1, JSON.stringify(l1));
T('첫 과목은 과학', l1 && l1.last === '과학', l1 && l1.last);

/* ---------- 3. 과목 탭을 바꾸면 전환 알림 ---------- */
var tab = q('#subjectTabs [data-sub="soc"]');
T('사회 탭이 있다', !!tab);
if (tab) tab.click();
await settle(80);
var l2 = logOf(sid);
T('탭을 바꾸면 마지막 과목이 사회', l2 && l2.last === '사회', l2 && l2.last);
T('순서에 과학 → 사회', l2 && l2.order.join(',') === '과학,사회', l2 && l2.order.join(','));

/* ---------- 4. 같은 과목 재접속은 중복 없음 ---------- */
var again = await S.postClassEvent('사회');
T('같은 과목은 건너뛴다', again.ok === true && again.skipped === true, JSON.stringify(again));
T('사회는 한 번만', logOf(sid).order.join(',') === '과학,사회', logOf(sid).order.join(','));

/* ---------- 5. 역사로 또 바꾸면 ---------- */
var sw = await S.postClassEvent('역사');
T('역사 전환은 switch', sw.action === 'switch' && sw.prev === '사회', JSON.stringify(sw));
T('전환 문구', sw.body === '🌏 사회 수업을 마치고 🏛️ 역사 수업을 시작합니다!', sw.body);
"""


def main():
    ctx = H.new_ctx("index.html")
    ctx.eval(H.RUNNER)
    ctx.eval("runMain(async function(){\n" + BODY + "\n});")
    H.pump(ctx)
    ok = H.report(H.collect(ctx), "📘 과학사회끝판왕 — 과목별 수업 시작·전환 알림")

    store = open(os.path.join(APP, "js", "store.js"), encoding="utf-8").read()
    student = open(os.path.join(APP, "js", "student.js"), encoding="utf-8").read()
    checks = []

    def T(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond), "detail": str(detail)})

    T("저장소에 postClassEvent", "function postClassEvent(subject)" in store and
      "rpc('app_post_class_event', {p_token: token(), p_app: 'tamsa', p_subject: subj})" in store)
    T("앱을 열면 지금 과목으로 보낸다", "Store.postClassEvent(subjectOf(subject).name);" in student)
    T("과목 탭을 바꿔도 보낸다", student.count("Store.postClassEvent(subjectOf(subject).name);") >= 2,
      student.count("Store.postClassEvent(subjectOf(subject).name);"))

    ok = H.report(checks, "📘 과학사회끝판왕 — 코드") and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

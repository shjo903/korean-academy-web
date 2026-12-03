# -*- coding: utf-8 -*-
"""👑 과학사회끝판왕 — 이름 변경 + 첫 화면 과목 아이콘 위치 (2026-12-03 z8)

사용자 지시
 · "탐사 학습관부터 과학사회끝판왕으로 바꿀게" — ○○끝판왕 시리즈로 통일
 · "탐사학습관 첫화면에서 과학사회역사 아이콘이 원장님 지금은~ 그 아래로 가야 되겠다"
   → 인사·안내 줄(원장님/학생 이름, 오늘은 무엇을 탐구할까요?) **바로 아래**에
     [과학] [사회] [역사] 과목 탭. 추천 카드·등원 줄은 그 아래.
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

APP = H.APP


def read(path):
    return io.open(os.path.join(APP, path), encoding="utf-8").read()


index_html = read("index.html")
admin_html = read("admin.html")
config_js = read("config.js")
manifest = json.loads(read("manifest.webmanifest"))

checks = []


def T(name, cond, detail=""):
    checks.append({"name": name, "pass": bool(cond), "detail": "" if detail is None else str(detail)})


# ---------------------------------------------------------------- 1. 이름
T("index.html <title>이 과학사회끝판왕", "<title>과학사회끝판왕 · 과학 사회 역사</title>" in index_html)
T("홈 화면에 추가할 때 이름(apple-mobile-web-app-title)",
  'name="apple-mobile-web-app-title" content="과학사회끝판왕"' in index_html)
T("로그인 카드 제목", "<h1>과학사회끝판왕</h1>" in index_html)
T("학생 홈 헤더 이름", '<div class="unit" id="homeTitle">과학사회끝판왕</div>' in index_html)
T("홈 하단 이름", "수학을풀다학원 · 과학사회끝판왕" in index_html)
T("선생님 화면 제목·헤더",
  "과학사회끝판왕 · 선생님 화면" in admin_html and "과학사회끝판왕 · 선생님" in admin_html)
T("manifest name·short_name",
  manifest.get("name", "").startswith("과학사회끝판왕") and manifest.get("short_name") == "과학사회끝판왕",
  "%s / %s" % (manifest.get("name"), manifest.get("short_name")))
T("config.js APP_NAME", "APP_NAME: '과학사회끝판왕'" in config_js)

OLD = "탐사"
left = [p for p in ["index.html", "admin.html", "config.js", "manifest.webmanifest",
                    "js/student.js", "js/store.js", "js/lesson.js", "js/kokacards.js",
                    "js/util.js", "js/games.js", "js/tts.js", "js/admin.js"]
        if OLD in read(p)]
T("옛 이름(탐사)이 화면·스크립트에 남아 있지 않다", not left, ", ".join(left) if left else "없음")
T("코카톡 카드 앱 이름도 새 이름", "과학사회끝판왕" in read("js/kokacards.js"))

# ---------------------------------------------------------------- 2. 첫 화면 순서 (마크업)
home = index_html[index_html.index('<div class="home">'):index_html.index('<div class="home-foot">')]


def pos(s):
    return home.index(s)


order_ok = (pos('class="home-h"') < pos('id="subjectTabs"') < pos('id="planCard"')
            < pos('id="attLine"') < pos('id="unitList"'))
T("마크업 순서: 인사 줄 → 과목 탭 → 추천 카드 → 등원 줄 → 단원 목록", order_ok)
between = home[pos('class="home-h"'):pos('id="subjectTabs"')]
T("인사 줄과 과목 탭 사이에 다른 블록이 없다",
  'planCard' not in between and 'attLine' not in between and 'unitList' not in between,
  between.strip().replace("\n", " ")[:80])

# ---------------------------------------------------------------- 3. 실제 화면 (quickjs + DOM 스텁)
ctx = H.new_ctx("index.html")
ctx.eval(H.RUNNER)

TEST_JS = r"""
var App = window.KorApp;

runMain(async function(){
  await settle(20);
  $('loginId').value = 'minjun';
  $('loginId').fire('input');
  App.pins('1234');
  $('loginBtn').click();
  await settle(90);
  T('B1 홈 진입', !$('homeView').hidden);
  T('B2 홈 헤더 이름이 과학사회끝판왕', txt('homeTitle') === '과학사회끝판왕', txt('homeTitle'));

  var home = $('homeView').querySelector('.home');
  function kids(){
    var out = [];
    for (var i = 0; i < home.childNodes.length; i++){
      var c = home.childNodes[i];
      if (c.nodeType === 1) out.push(c.id || c.className);
    }
    return out;
  }
  var order = kids();
  T('B3 과목 탭이 인사 줄 바로 뒤(첫 블록 다음)', order[0] === 'home-h' && order[1] === 'subjectTabs', order.join(' > '));
  T('B4 추천 카드·등원 줄은 과목 탭 아래', order.indexOf('subjectTabs') < order.indexOf('planCard') &&
    order.indexOf('planCard') < order.indexOf('attLine'), order.join(' > '));

  var stabs = $('subjectTabs').querySelectorAll('[data-sub]');
  T('B5 과목 아이콘 3개(과학·사회·역사)', stabs.length === 3, stabs.length + '개');
  var names = [];
  for (var s = 0; s < stabs.length; s++) names.push(stabs[s].getAttribute('data-sub'));
  T('B6 과학 → 사회 → 역사 순서', names.join(',') === 'sci,soc,his', names.join(','));
  T('B7 아이콘 글자(🔬·🌍·🏛️)가 보인다', txt('subjectTabs').indexOf('🔬') >= 0 &&
    txt('subjectTabs').indexOf('🌍') >= 0 && txt('subjectTabs').indexOf('🏛️') >= 0, txt('subjectTabs'));

  /* 과목을 바꾸면 아래 추천 카드가 그 과목 것으로 바뀐다 */
  var before = txt('planCard');
  $('subjectTabs').querySelector('[data-sub="soc"]').click();
  await settle(20);
  T('B8 사회를 고르면 추천 카드가 사회 단원으로', App.state().subject === 'soc' && txt('planCard') !== before &&
    txt('planCard').indexOf('추천') >= 0, txt('planCard').slice(0, 60));

  /* 원장님 미리보기도 같은 순서 — 인사 줄이 '원장님, 오늘은 무엇을 탐구할까요?' */
  App.goHome();
  await settle(10);
  T('B9 미리보기에서도 과목 탭이 첫 블록 다음', kids()[1] === 'subjectTabs', kids().join(' > '));
});
"""

ctx.eval(TEST_JS)
H.pump(ctx)
checks.extend(H.collect(ctx))

ok = H.report(checks, "👑 과학사회끝판왕 — 이름·과목 아이콘 위치")
sys.exit(0 if ok else 1)

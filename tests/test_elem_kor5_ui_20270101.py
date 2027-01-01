# -*- coding: utf-8 -*-
"""📚 국어끝판왕 — 초등국어캐츠 5학년 실브라우저 검증 (로컬 · 1024 태블릿 + 390 폰) 2027-01-01

  python3 tests/test_elem_kor5_ui_20270101.py

· 홈(초등) ‘🌱 초등국어캐츠 5학년’(1,296문항) · ‘📚 초등국어캐츠 6학년’(1,300문항) 두 줄 (기존 첫 타일 순서 안 바뀜)
· 5학년 줄 → 학년 카드 [초등 5학년](켜짐) [초등 6학년] → 5-1 / 5-2 학기 탭 → 단원 6개 → 세트 → 문제
· 6학년 카드 → 6학년 데이터를 그때 불러와 6-1 목록(기존 6학년 회귀 없음) → 5학년 카드로 되돌아오기
· 5-1: 객관식(①~⑤) · 지문 · 그림 · ○× · 기호(㉠~㉤ 단추) · 쌍둥이 전환 · 문자강의 5단계 · [검] 빈칸 잠금/열림
· 5-2: 교과서 목차 이름 · 낱말 답 order 에는 기호 단추 없음 · [검]에 빈칸이 없는 강의는 마지막 빈칸(풀)이 🔒 잠김
· 가로 넘침 0 · 콘솔·페이지 오류 0 · 기록 localStorage 저장
· 전수 렌더 5,192 (=5학년 2,592 + 6학년 2,600) · 그림 96장 HTTP 200
"""
import functools
import http.server
import json
import os
import socketserver
import threading
import time

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs")
from playwright.sync_api import sync_playwright  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
WS = os.path.normpath(os.path.join(APP, "..", ".."))
SHOTS = os.path.join(WS, "downloads", "kor-elem5-local")
PORT = 8855
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
os.makedirs(SHOTS, exist_ok=True)

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
_thread = threading.Thread(target=lambda: socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP)).serve_forever(),
                           daemon=True)
_thread.start()
time.sleep(0.4)
BASE = "http://127.0.0.1:%d/" % PORT

IDX_JS = """([g, sem, unit, setId, qid]) => {
  const D = g === '5' ? window.KOR_ELEM_5 : window.KOR_ELEM_6; let i = 0;
  for (const b of D.books) { if (b.sem !== sem) continue;
    for (const s of b.sets) { if (s.unit !== unit) continue;
      if (s.id === setId) { const qi = s.qs.findIndex(q => q.id === qid); return [i, qi]; }
      i++; } }
  return [-1, -1];
}"""


def shot(pg, name):
    pg.screenshot(path=os.path.join(SHOTS, name + ".png"))


def overflow(pg, vw):
    return pg.evaluate("document.documentElement.scrollWidth") > vw


def open_set(pg, g, sem, unit, setId, qid, mode="main"):
    si, qi = pg.evaluate(IDX_JS, [g, sem, unit, setId, qid])
    pg.evaluate("([s,u,i,q,m])=>KorElem.openSet(s,u,i,q,m)", [sem, unit, si, qi, mode])
    pg.wait_for_timeout(350)


def run(pg, label, vw, vh):
    print("\n===== %s (%dx%d) =====" % (label, vw, vh))
    shot_prefix = "ui-%s-" % label
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(2000)
    ok("[%s] 체험 홈" % label, pg.evaluate("window.KorApp.state().view") == "home")
    rows = pg.eval_on_selector_all("#courseGrid .mrow", "e=>e.map(x=>x.innerText.replace(/\\n/g,'|'))")
    ok("[%s] 홈 5카드(수학끝판왕 배치) — 문제집(와이드) → 교과서 | 모의고사 → 중간기말기출 | 학교 학습지" % label,
       len(rows) >= 5 and rows[0].startswith("문제집|") and rows[1].startswith("교과서|") and
       rows[2].startswith("모의고사|") and rows[3].startswith("중간기말기출|") and rows[4].startswith("학교 학습지|"), rows[:6])
    ok("[%s] 초등 문제집 카드 — 알갱이 국어 5·6학년 (초등국어캐츠 이름 없음)" % label,
       "알갱이 국어 5·6학년" in rows[0] and "초등국어캐츠" not in " ".join(rows), rows[:3])
    ok("[%s] 초등 탭 모의고사·기출·학습지 — 이 과정에는 없습니다 안내" % label,
       "이 과정에는 모의고사가 없습니다" in rows[2] and "이 과정에는 기출이 없습니다" in rows[3] and
       "이 과정에는 학습지가 없습니다" in rows[4], rows[2:5])
    shot(pg, shot_prefix + "00-home")

    # 문제집 → 알갱이 국어 5학년 → 5학년 목록
    pg.click('#courseGrid [data-cat="workbook"]')
    pg.wait_for_timeout(300)
    elrows = pg.eval_on_selector_all('#courseGrid [data-elem]',
                                     "e=>e.map(x=>x.getAttribute('data-elem')+'|'+x.innerText.replace(/\\n/g,'|'))")
    ok("[%s] 문제집 안 알갱이 국어 두 줄 data-elem=5/6 (5학년이 위 · 1,296문항/1,300문항)" % label,
       len(elrows) == 2 and elrows[0].startswith("5|") and "알갱이 국어 5학년" in elrows[0] and "1,296문항" in elrows[0] and
       elrows[1].startswith("6|") and "알갱이 국어 6학년" in elrows[1] and "1,300문항" in elrows[1], elrows)
    pg.click('#courseGrid [data-elem="5"]')
    pg.wait_for_selector("#elBody .el-ucard", timeout=10000)
    pg.wait_for_timeout(400)
    ok("[%s] 5학년 elem 화면 진입 (home 숨김 · elemView 표시 · grade=5)" % label,
       pg.evaluate("window.KorApp.state().view") == "elem" and pg.is_visible("#elemView") and
       not pg.is_visible("#homeView") and pg.evaluate("window.KorElem.state().grade") == "5")
    ok("[%s] 머리 ‘알갱이 국어 5학년’ · 5-1 · 5-2 · 12단원 · 1,296문항" % label,
       pg.inner_text("#elTitle") == "알갱이 국어 5학년" and "1,296문항" in pg.inner_text("#elSub"))
    gc = pg.eval_on_selector_all("#elBody .el-gcard", "e=>e.map(x=>x.className+'|'+x.innerText.replace(/\\n/g,'|'))")
    ok("[%s] 학년 카드 [알갱이 국어 5학년](켜짐) · [알갱이 국어 6학년]" % label,
       len(gc) == 2 and "on|" in gc[0] and "알갱이 국어 5학년" in gc[0] and "1,296문항" in gc[0] and
       "on|" not in gc[1] and "알갱이 국어 6학년" in gc[1] and "1,300문항" in gc[1], gc)
    ok("[%s] 5-1 단원 6개 · 이름 순서(2022 개정 교과서 목차)" % label,
       pg.eval_on_selector_all("#elBody .el-ucard b", "e=>e.map(x=>x.innerText)") ==
       ["대화를 나누어요", "체험한 일을 글로 써요", "발표하고 질문해요", "대상을 설명해요",
        "의논하며 토의해요", "작품을 즐겨요"])
    ok("[%s] 5-1 단원 카드 문항 수 99·111… · 머리줄 654문항 · 알갱이 국어 5-1 · 그림 32장" % label,
       all(x in pg.inner_text("#elBody .el-units") for x in ["99문항", "111문항"]) and
       all(x in pg.inner_text(".el-bookline") for x in ["알갱이 국어 5-1", "654문항", "그림 32장"]),
       pg.inner_text(".el-bookline"))
    ok("[%s] 가로 넘침 없음(목록 5-1)" % label, not overflow(pg, vw), pg.evaluate("document.documentElement.scrollWidth"))
    shot(pg, shot_prefix + "01-list-5-1")

    # 5-2 탭
    pg.click('#elBody [data-sem="5-2"]')
    pg.wait_for_timeout(400)
    ok("[%s] 5-2 탭 → 단원 6개 (작품에 대한 의견을 나누어요 … 올바른 문장으로 글을 써요 …)" % label,
       pg.eval_on_selector_all("#elBody .el-ucard b", "e=>e.map(x=>x.innerText)") ==
       ["작품에 대한 의견을 나누어요", "올바른 문장으로 글을 써요", "표준어와 방언을 알아봐요",
        "의견을 조정해요", "추론하며 읽어요", "작품을 감상해요"])
    ok("[%s] 5-2 머리줄 642문항 · 그림 20장 · 가로 넘침 없음" % label,
       all(x in pg.inner_text(".el-bookline") for x in ["642문항", "그림 20장"]) and not overflow(pg, vw),
       pg.inner_text(".el-bookline"))
    ok("[%s] 5-2 1·3단원 99문항" % label,
       pg.inner_text("#elBody .el-units").count("99문항") == 2 and pg.inner_text("#elBody .el-units").count("111문항") == 4)
    shot(pg, shot_prefix + "02-list-5-2")

    # 학년 카드 6학년 → 그때 데이터를 불러와 6-1 (기존 6학년 회귀 확인)
    pg.click('#elBody [data-grade="6"]')
    pg.wait_for_selector("#elBody .el-ucard", timeout=15000)
    pg.wait_for_timeout(600)
    ok("[%s] 6학년 카드 → 알갱이 국어 6학년 · 6-1 단원 6개 (6학년 데이터 그때 로딩)" % label,
       pg.evaluate("window.KorElem.state().grade") == "6" and pg.inner_text("#elTitle") == "알갱이 국어 6학년" and
       pg.eval_on_selector_all("#elBody .el-ucard b", "e=>e.map(x=>x.innerText)") ==
       ["자신의 삶과 관련지어 읽어요", "바르게 고쳐 써요", "절차를 지키며 토론해요", "상황에 맞게 표현해요",
        "자신의 글쓰기 과정을 살펴봐요", "비판적으로 읽어요"] and
       pg.evaluate("window.KorElem.dataReady()") is True)
    ok("[%s] 6학년 학기 탭 6-1/6-2 · 1,300문항 · 가로 넘침 없음" % label,
       pg.eval_on_selector_all("#elBody .el-tab", "e=>e.map(x=>x.innerText)") == ["6-1", "6-2"] and
       "1,300문항" in pg.inner_text("#elSub") and "662문항" in pg.inner_text(".el-bookline") and not overflow(pg, vw),
       (pg.inner_text("#elSub"), pg.inner_text(".el-bookline")))
    pg.click('#elBody [data-sem="6-2"]')
    pg.wait_for_timeout(350)
    ok("[%s] 6-2 탭 단원 6개(깊이 있게 감상해요 … 소중한 우리말 …)" % label,
       pg.eval_on_selector_all("#elBody .el-ucard b", "e=>e.map(x=>x.innerText)") ==
       ["깊이 있게 감상해요", "질문하며 면담해요", "보거나 듣고 판단해요", "소중한 우리말", "언어와 소통", "시와 이야기로 표현해요"])
    shot(pg, shot_prefix + "03-list-6-1")

    # 5학년 카드로 되돌아오기 → 5-1 1단원
    pg.click('#elBody [data-grade="5"]')
    pg.wait_for_selector('#elBody [data-sem="5-1"]', timeout=6000)
    pg.wait_for_timeout(350)
    pg.click('#elBody [data-unit="1"]')
    pg.wait_for_timeout(400)
    gnames = pg.eval_on_selector_all("#elBody .el-grp .el-st b", "e=>e.map(x=>x.innerText)")
    ok("[%s] 5-1 1단원 묶음 목록 13개 (문항별 61세트를 지문별 + 지문 없이 푸는 문제로) · 머리 ‘대화를 나누어요’" % label,
       pg.evaluate("window.KorElem.state().view") == "unit" and len(gnames) == 13 and
       "지문 없이 푸는 문제" in gnames and "대화를 나누어요" in pg.inner_text("#elSub") and
       pg.eval_on_selector_all("#elBody .el-set", "e=>e.length") == 0, gnames)
    ok("[%s] 묶음 이름에 <b> 태그·안내문 노출 0 · 범위·문항 수 표시" % label,
       "<b>" not in pg.inner_text("#elBody .el-groups") and
       all(x in pg.inner_text("#elBody .el-grp") for x in ["01~"]))
    ok("[%s] 가로 넘침 없음(단원 5-1 1)" % label, not overflow(pg, vw))
    shot(pg, shot_prefix + "04-unit-5-1-1")

    # 01~02 세트 → 01번 객관식 → 문자강의 잠금/열림 → 쌍둥이 → 다음 문제
    pg.click('#elBody [data-group="0"]')
    pg.wait_for_timeout(400)
    ok("[%s] 묶음 1 클릭 → 5-1 1단원 01번 — 지문(지훈·준우) · 발문 · 선지 5개 ①~⑤" % label,
       "지훈" in pg.inner_text(".el-passage") and "지훈이가 어제 겪은 일" in pg.inner_text(".el-stem") and
       pg.eval_on_selector_all(".el-choice .el-cnum", "e=>e.map(x=>x.innerText)") == ["①", "②", "③", "④", "⑤"])
    ok("[%s] 원문·쌍둥이 전환 단추 (원문 눌림)" % label,
       pg.eval_on_selector_all(".el-mbtn", "e=>e.map(x=>x.innerText+':'+x.getAttribute('aria-pressed'))") == ["원문:true", "쌍둥이:false"])
    ok("[%s] 가로 넘침 없음(문제 5-1 1-01)" % label, not overflow(pg, vw))
    shot(pg, shot_prefix + "05-solve-5-1")

    pg.click(".el-choice >> nth=1")
    pg.wait_for_timeout(300)
    ok("[%s] 객관식 클릭 즉시 채점 → 정답(② 아빠와 자전거를 타다가 다쳤다) · 해설" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True and
       "ok" in pg.get_attribute(".el-choice >> nth=1", "class") and "정답이에요" in pg.inner_text(".el-fb") and
       "해설" in pg.inner_text(".el-fb"))
    ok("[%s] 정답 뒤 버튼 — ✍ 샤갈쌤 문자강의 · 쌍둥이 문제 → · 다음 문제 →" % label,
       pg.inner_text("#elBarInner").replace("\n", "|") == "✍ 샤갈쌤 문자강의|쌍둥이 문제 →|다음 문제 →", pg.inner_text("#elBarInner"))
    shot(pg, shot_prefix + "06-mc-done")

    pg.click("#elLec")
    pg.wait_for_timeout(300)
    tags = pg.eval_on_selector_all(".el-lec-step", "e=>e.map(x=>x.getAttribute('data-tag'))")
    heads = pg.eval_on_selector_all(".el-lec-step .el-lec-sth b", "e=>e.map(x=>x.innerText)")
    st = pg.evaluate("window.KorElem.state()")
    ok("[%s] 문자강의 [구·주·개·풀·검] 5단계" % label,
       tags == ["구", "주", "개", "풀", "검"] and heads == ["문제 파악", "자료 읽기", "개념 정리", "풀이", "정답 확인"], (tags, heads))
    ok("[%s] 문자강의 빈칸 2개 (개 1 · 검 1) — 처음에는 모두 가려짐(□)" % label,
       st["lectureOpen"] and st["blanks"] == 2 and st["revealed"] == 0 and
       pg.eval_on_selector_all(".el-lb:not(.on)", "e=>e.length") == 2, st)
    locked_cls = pg.eval_on_selector(".el-lb[data-fin='1']", "e=>e.className + '|' + e.textContent")
    ok("[%s] [검] 답 빈칸은 🔒 잠김" % label, "locked" in locked_cls and "🔒" in locked_cls, locked_cls)
    shot(pg, shot_prefix + "07-lecture-locked")
    pg.click(".el-lb[data-fin='1']", force=True)
    pg.wait_for_timeout(200)
    ok("[%s] 잠긴 [검] 빈칸 클릭 → 열리지 않고 ‘앞의 빈칸을 모두 열면’ 안내(남은 1개)" % label,
       pg.evaluate("window.KorElem.state().revealed") == 0 and pg.is_visible("#elLecNote") and
       "앞의 빈칸을 모두 열면 답을 확인할 수 있어요" in pg.inner_text("#elLecNote") and "남은 빈칸 1개" in pg.inner_text("#elLecNote"),
       pg.inner_text("#elLecNote"))
    pg.click(".el-lb[data-st='개']")
    pg.wait_for_timeout(200)
    ok("[%s] [개] 빈칸 클릭 → 열림(‘겪은 일’) · [검] 잠금 해제" % label,
       pg.evaluate("window.KorElem.state().revealed") == 1 and "겪은 일" in pg.inner_text(".el-lb[data-st='개']") and
       "locked" not in pg.eval_on_selector(".el-lb[data-fin='1']", "e=>e.className") and not pg.is_visible("#elLecNote"))
    pg.click(".el-lb[data-fin='1']")
    pg.wait_for_timeout(200)
    ok("[%s] [검] 빈칸 클릭 → 열림 · 최종 답 ‘2번’ · 빈칸 2/2" % label,
       pg.evaluate("window.KorElem.state().revealed") == 2 and "2번" in pg.inner_text(".el-lb[data-fin='1']"))
    ok("[%s] 가로 넘침 없음(문자강의 모달)" % label, not overflow(pg, vw))
    shot(pg, shot_prefix + "08-lecture-opened")
    pg.click("#elLecClose")
    pg.wait_for_timeout(200)

    pg.click("#elTwin")
    pg.wait_for_timeout(300)
    ok("[%s] 쌍둥이 전환 — 발문 ‘지훈이가 지금 운동도 못 하고…’ · 쌍둥이 눌림" % label,
       pg.evaluate("window.KorElem.state().mode") == "twin" and "운동도 못 하고" in pg.inner_text(".el-stem") and
       pg.eval_on_selector(".el-mbtn[data-mode='twin']", "e=>e.getAttribute('aria-pressed')") == "true")
    pg.click(".el-choice >> nth=0")
    pg.wait_for_timeout(300)
    ok("[%s] 쌍둥이 정답(①) → 정답이에요 · [다음 문제 →]" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True and
       "다음 문제 →" in pg.inner_text("#elBarInner"))
    shot(pg, shot_prefix + "09-twin-done")
    pg.click("#elNext")
    pg.wait_for_timeout(300)
    ok("[%s] 다음 문제 → 02번 (원문 복귀)" % label,
       pg.evaluate("window.KorElem.state().qi") == 1 and pg.evaluate("window.KorElem.state().mode") == "main")

    # 그림 문항 — 5-1 1단원 s10 18번 (성진·원영 만화 1장)
    open_set(pg, "5", "5-1", 1, "s10", "18")
    pg.wait_for_timeout(700)
    im = pg.eval_on_selector_all(".el-imgs img", "e=>e.map(x=>[x.naturalWidth,x.complete,x.getAttribute('src')])")
    ok("[%s] 5-1 1단원 18번 — 그림(만화) 1장 로드 (assets/elem/5_1_13_comic_seongjin_p4.png)" % label,
       len(im) == 1 and im[0][0] > 200 and im[0][1] and "assets/elem/5_1_13_comic_seongjin_p4.png" in im[0][2], im)
    ok("[%s] 가로 넘침 없음(그림 문항 5-1 1-18)" % label, not overflow(pg, vw))
    shot(pg, shot_prefix + "10-img-5-1-1")

    # ○× — 5-1 1단원 s07 14번 (정답 (1) ○ (2) ×)
    open_set(pg, "5", "5-1", 1, "s07", "14")
    ok("[%s] ○× 문항 — 항목 2줄 · ○/× 단추 4개" % label,
       pg.eval_on_selector_all(".el-oxrow", "e=>e.length") == 2 and pg.eval_on_selector_all(".el-oxbtn", "e=>e.length") == 4)
    pg.click(".el-oxrow >> nth=0 >> .el-oxbtn >> nth=0"); pg.wait_for_timeout(120)
    ok("[%s] ○× 한 항목만 골랐을 때는 아직 채점 전(ask)" % label,
       pg.evaluate("window.KorElem.state().phase") == "ask" and pg.eval_on_selector_all(".el-oxbtn.on", "e=>e.length") == 1)
    pg.click(".el-oxrow >> nth=1 >> .el-oxbtn >> nth=1"); pg.wait_for_timeout(250)
    ok("[%s] ○× 다 고르면 자동 채점 → 정답 · 정답 표시 ‘(1) ○ (2) ×’" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True and
       pg.eval_on_selector_all(".el-oxrow.ok", "e=>e.length") == 2 and "(1) ○ (2) ×" in pg.inner_text(".el-ansbox"))
    shot(pg, shot_prefix + "11-ox-done")

    # 기호 답 order — 5-1 1단원 s10 19번 (㉡, ㉣ · 보기 ㉠~㉣)
    open_set(pg, "5", "5-1", 1, "s10", "19")
    syms = pg.eval_on_selector_all(".el-sym", "e=>e.map(x=>x.innerText)")
    ok("[%s] 기호 문항 — 보기 기호 ㉠~㉣ 4개가 단추로 나온다" % label, syms == ["㉠", "㉡", "㉢", "㉣"], syms)
    pg.click(".el-sym >> nth=1"); pg.wait_for_timeout(100)
    pg.click(".el-sym >> nth=3"); pg.wait_for_timeout(100)
    ok("[%s] 기호 단추 클릭 → 입력칸에 ‘㉡, ㉣’" % label, pg.input_value("#elInp") == "㉡, ㉣", pg.input_value("#elInp"))
    pg.click("#elSubmit"); pg.wait_for_timeout(300)
    ok("[%s] 기호 정답 자동 채점 → 정답" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True)
    shot(pg, shot_prefix + "12-order-done")

    # 5-2 — 낱말 답 order 에는 기호 단추 없음 · [검] 빈칸 없는 강의(마지막 빈칸=풀 잠금) · 교과서 단원 이름
    pg.evaluate("KorElem.openUnit('5-2', 2)")
    pg.wait_for_timeout(500)
    ok("[%s] 5-2 2단원 진입 — 머리 ‘올바른 문장으로 글을 써요’ · 묶음 8개(지문별 7 + 지문 없이 푸는 문제)" % label,
       "올바른 문장으로 글을 써요" in pg.inner_text("#elSub") and
       pg.eval_on_selector_all("#elBody .el-grp", "e=>e.length") == 8)
    open_set(pg, "5", "5-2", 1, "S030", "57")
    ok("[%s] 5-2 1단원 57번 — 낱말 답(친구, 위로) order 에 기호 단추 0 · 입력칸 있음" % label,
       pg.eval_on_selector_all(".el-sym", "e=>e.length") == 0 and pg.is_visible("#elInp") and
       "빈칸에 들어갈 알맞은 말" in pg.inner_text(".el-stem"))
    pg.fill("#elInp", "친구, 위로")
    pg.click("#elSubmit"); pg.wait_for_timeout(300)
    ok("[%s] 5-2 57번 정답 → 정답이에요" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True)

    open_set(pg, "5", "5-2", 1, "S001", "01")
    ok("[%s] 5-2 1단원 01번 — 선지가 ①~⑤ 로 시작하는 원본 (표시 번호 ⑤개)" % label,
       pg.eval_on_selector_all(".el-choice .el-cnum", "e=>e.map(x=>x.innerText)") == ["①", "②", "③", "④", "⑤"] and
       "작가의 다른 작품" in pg.inner_text(".el-choices"))
    pg.click(".el-choice >> nth=2"); pg.wait_for_timeout(300)
    ok("[%s] 5-2 01번 정답(③) → 정답이에요" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True)
    pg.click("#elLec"); pg.wait_for_timeout(300)
    finfo = pg.eval_on_selector_all(".el-lb", "e=>e.map(x=>(x.getAttribute('data-st')||'')+'|'+(x.getAttribute('data-fin')?'fin':'')+'|'+x.className)")
    ok("[%s] 5-2 1단원 강의 — [검] 빈칸이 없어 마지막 빈칸(풀)이 🔒 최종 답 빈칸 · 빈칸 2개" % label,
       len(finfo) == 2 and "풀|fin|" in finfo[1] and "locked" in finfo[1] and "fin" not in finfo[0], finfo)
    pg.click(".el-lb[data-fin='1']", force=True); pg.wait_for_timeout(150)
    ok("[%s] 5-2 잠긴 최종 빈칸 먼저 클릭해도 안 열림(안내)" % label,
       pg.evaluate("window.KorElem.state().revealed") == 0 and pg.is_visible("#elLecNote"))
    pg.click(".el-lb >> nth=0"); pg.wait_for_timeout(150)
    pg.click(".el-lb[data-fin='1']"); pg.wait_for_timeout(200)
    ok("[%s] 5-2 앞 빈칸을 열면 최종 빈칸 열림(2/2)" % label, pg.evaluate("window.KorElem.state().revealed") == 2)
    shot(pg, shot_prefix + "13-lecture-5-2-lastlock")
    pg.click("#elLecClose"); pg.wait_for_timeout(200)
    ok("[%s] 가로 넘침 없음(5-2 문제·강의)" % label, not overflow(pg, vw))

    # 5-2 그림 문항 — 5-2 2단원 100번 (첫 그림 문항)
    open_set(pg, "5", "5-2", 2, "S046", "100")
    pg.wait_for_timeout(700)
    im2 = pg.eval_on_selector_all(".el-imgs img", "e=>e.map(x=>[x.naturalWidth,x.complete,x.getAttribute('src')])")
    ok("[%s] 5-2 2단원 100번 — 그림 1장 로드" % label,
       len(im2) == 1 and im2[0][0] > 200 and im2[0][1] and "assets/elem/kor_5_2_13_" in im2[0][2], im2)
    ok("[%s] 가로 넘침 없음(그림 문항 5-2 2-100)" % label, not overflow(pg, vw))
    shot(pg, shot_prefix + "14-img-5-2-2")

    # 기록 저장
    rec = pg.evaluate("JSON.parse(localStorage.getItem('kor.elem.v1')||'{}')")
    ok("[%s] localStorage 'kor.elem.v1' — 5학년 원문·쌍둥이 기록과 마지막 자리 저장" % label,
       rec.get("rec", {}).get("5-1-13|s01|01|m") == 1 and rec.get("rec", {}).get("5-1-13|s01|01|t") == 1 and
       rec.get("rec", {}).get("5-2-13|S001|01|m") == 1 and bool(rec.get("last")), list(rec.get("rec", {}))[:5])

    # 뒤로 가기 → 단원 → 목록 → 홈
    pg.click("#elBack"); pg.wait_for_timeout(300)
    ok("[%s] 뒤로 → 단원 목록 · 진행률(진행 N / 111문항)" % label,
       pg.evaluate("window.KorElem.state().view") == "unit" and "진행 " in pg.inner_text(".el-prog"))
    pg.click("#elBack"); pg.wait_for_timeout(300)
    ok("[%s] 뒤로 → 학기 목록(5-2 탭 유지 · 학년 카드 5학년 켜짐)" % label,
       pg.evaluate("window.KorElem.state().view") == "list" and pg.evaluate("window.KorElem.state().sem") == "5-2" and
       "on" in pg.eval_on_selector('#elBody [data-grade="5"]', "e=>e.className"))
    pg.click("#elBack"); pg.wait_for_timeout(400)
    ok("[%s] 뒤로 → 홈 복귀" % label, pg.evaluate("window.KorApp.state().view") == "home" and pg.is_visible("#homeView"))


def full_render_check(pg):
    """전수 렌더 — 5학년 원문 1,296 + 쌍둥이 1,296 + 6학년 원문 1,300 + 쌍둥이 1,300 = 5,192 문제."""
    print("\n===== 전수 렌더 (5학년 2,592 + 6학년 2,600 = 5,192) =====")
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(1800)
    pg.click('#courseGrid [data-cat="workbook"]')
    pg.wait_for_timeout(300)
    pg.click('#courseGrid [data-elem="5"]')
    pg.wait_for_selector("#elBody .el-ucard", timeout=10000)

    def sweep(var, sems):
        return pg.evaluate("""([varName, sems]) => {
          const D = window[varName]; let n = 0, bad = [];
          for (const sem of sems) for (let u = 1; u <= 6; u++) {
            let si = 0;
            for (const b of D.books) { if (b.sem !== sem) continue;
              for (const s of b.sets) { if (s.unit !== u) continue;
                for (let qi = 0; qi < s.qs.length; qi++) {
                  try {
                    window.KorElem.openSet(sem, u, si, qi, 'main'); n++;
                    const el = document.getElementById('elBody');
                    if (!el.textContent || el.textContent.length < 10) bad.push([sem, u, si, qi, 'empty']);
                    if (!el.querySelector('.el-qcard')) bad.push([sem, u, si, qi, 'no qcard']);
                    if (s.qs[qi].twin) {
                      window.KorElem.openSet(sem, u, si, qi, 'twin'); n++;
                      if (!el.querySelector('.el-qcard')) bad.push([sem, u, si, qi, 'twin no qcard']);
                    }
                  } catch (e) { bad.push([sem, u, si, qi, String(e)]); }
                }
                si++;
              } }
          }
          return { n: n, bad: bad.slice(0, 5) };
        }""", [var, sems])

    res5 = sweep("KOR_ELEM_5", ["5-1", "5-2"])
    ok("전수 렌더 5학년 2,592개(원문 1,296 + 쌍둥이 1,296) — 예외·빈 화면 0",
       res5["n"] == 2592 and not res5["bad"], res5)
    # 6학년 데이터 불러오기
    pg.evaluate("KorElem.openGrade('6')")
    pg.wait_for_function("!!window.KOR_ELEM_6 && window.KorElem.state().grade === '6'", timeout=15000)
    pg.wait_for_timeout(400)
    res6 = sweep("KOR_ELEM_6", ["6-1", "6-2"])
    ok("전수 렌더 6학년 2,600개(원문 1,300 + 쌍둥이 1,300) — 예외·빈 화면 0",
       res6["n"] == 2600 and not res6["bad"], res6)
    ok("전수 렌더 합산 5,192개", res5["n"] + res6["n"] == 5192)

    st = pg.evaluate("""async () => {
      const names = {};
      for (const D of [window.KOR_ELEM_5, window.KOR_ELEM_6])
        D.books.forEach(b => b.sets.forEach(s => s.qs.forEach(q => (q.images || []).forEach(im => names[im] = 1))));
      const out = [];
      for (const nm of Object.keys(names)) { const r = await fetch('assets/elem/' + encodeURIComponent(nm)); out.push([nm, r.status, r.headers.get('content-type') || '']); }
      return out;
    }""")
    ok("그림 96장 실요청 200 · image/png (96/96 = 5학년 52 + 6학년 44)",
       len(st) == 96 and all(x[1] == 200 and "image/png" in x[2] for x in st),
       (len(st), [x for x in st if x[1] != 200 or "image/png" not in x[2]][:3]))


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME, args=["--disable-dev-shm-usage", "--no-sandbox"])
    for label, vw, vh, mob in (("1024", 1024, 768, False), ("390", 390, 844, True)):
        ctx = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2 if mob else 1,
                            is_mobile=mob, has_touch=mob)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        pg.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        try:
            run(pg, label, vw, vh)
        except Exception as e:   # noqa: BLE001
            ok("[%s] 실행 중 예외 없음" % label, False, repr(e)[:300])
        ok("[%s] 콘솔·페이지 오류 0" % label, len(errs) == 0, errs[:3])
        ctx.close()
    ctx = b.new_context(viewport={"width": 1024, "height": 768})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    pg.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    try:
        full_render_check(pg)
    except Exception as e:   # noqa: BLE001
        ok("전수 렌더 실행 중 예외 없음", False, repr(e)[:300])
    ok("전수 렌더 콘솔·페이지 오류 0", len(errs) == 0, errs[:3])
    ctx.close()
    b.close()

print("\n=== 알갱이 국어 5학년 실브라우저 검증 : %s ===" % ("전부 통과" if not fails else "실패 %d" % len(fails)))
if fails:
    print(" - " + "\n - ".join(fails))
raise SystemExit(0 if not fails else 1)

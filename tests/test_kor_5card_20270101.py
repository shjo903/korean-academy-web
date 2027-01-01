# -*- coding: utf-8 -*-
"""🧪 국어끝판왕 — 홈 5카드(수학끝판왕 배치) · 알갱이 국어 · 묶음 목록 · 학년별 첫 탭 (2027-01-01)

원장님 확정 지시(2027-01-01 · 모아 둔 전체):
  1) 상단 [초등][중등][고등] 탭 — 학생 학년에 맞는 탭이 먼저 열린다 (초5→초등 · 중2→중등 · 고1→고등).
     원장님 미리보기·체험(?demo=1)은 예전처럼 첫 탭(초등), 학년 없는 체험 학생은 마지막 탭.
  2) 홈 5카드 — 수학끝판왕과 같은 배치
       1행(가로 전체 1칸): 문제집(와이드) · 2행(2열): 교과서 | 모의고사 · 3행(2열): 중간기말기출 | 학교 학습지
     초등·중등 탭 모의고사 → "이 과정에는 모의고사가 없습니다"(+ 고등 모의고사 보기),
     중간기말기출 → "이 과정에는 기출이 없습니다", 학교 학습지 → "이 과정에는 학습지가 없습니다".
     전체 단원 · 영역별 · 독서 · 누적오답 · 암기법 대백과 · 게임은 5카드 아래에 그대로 보존.
  3) 초등국어캐츠 → 문제집 안의 ‘알갱이 국어 5학년 · 6학년’ (학생 화면에 옛 이름 없음).
  4) 알갱이 국어 단원 목록 — 문항별(01~02, 03 …) 대신 묶음(소단원·유형 / 지문)별 목록.
     묶음 클릭 → 그 묶음 문항을 차례로, 묶음이 끝나면 ‘묶음 목록으로’.
     기록 키(kor.elem.v1: book.id|set.id|qid|m)는 세트 그대로라 기존 진도가 이어진다.

실행: python3 tests/test_kor_5card_20270101.py   (로컬 HTTP 서버 · 390×844 + 1024×768)
"""
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
WS = os.path.normpath(os.path.join(APP, "..", ".."))
SHOTS = os.path.join(WS, "downloads", "kor-ui-20270101")
PORT = 8856

LIBS = "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs"
if os.path.isdir("/workspace/work/tamsa-mobile-check/libs"):
    os.environ["LD_LIBRARY_PATH"] = LIBS + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
    os.environ.setdefault("TMPDIR", APP)

from playwright.sync_api import sync_playwright  # noqa: E402

CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
BASE = "http://127.0.0.1:%d/" % PORT

fails = []
TOTAL = [0]


def ok(name, cond, extra=""):
    TOTAL[0] += 1
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


def read(rel):
    with open(os.path.join(APP, rel), encoding="utf-8") as f:
        return f.read()


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=lambda: socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP)).serve_forever(),
                 daemon=True).start()
time.sleep(0.4)
os.makedirs(SHOTS, exist_ok=True)

# ════════════════════════════════════════════════════════════════════════
# ① 정적 검증
# ════════════════════════════════════════════════════════════════════════
print("===== ① 정적 — 홈 5카드 배치 · 이름 · 묶음 · 첫 탭 =====")
html = read("index.html")
sj = read("js/student.js")
js = read("js/elem.js")
ecss = read("assets/elem.css")
bh = read("assets/bright-home.css")

seq = ['data-cat="workbook"', 'data-cat="book"', 'data-cat="mock"', 'data-cat="exam"', 'data-cat="school"']
pos = [sj.index(x) for x in seq]
ok("S1 홈 5카드 순서 — 문제집 → 교과서 → 모의고사 → 중간기말기출 → 학교 학습지 (수학끝판왕 배치)",
   pos == sorted(pos) and "cg-big cg-first" in sj and sj.index("cg-big cg-first") < sj.index('data-cat="book"'))
ok("S2 5카드 그리드 — 홈 뿌리에서만 .cg-home-grid, 2열 그리드 + 1행 와이드(grid-column: 1 / -1)",
   "grid.classList.toggle('cg-home-grid', mini.lv === '' && view === 'home')" in sj and
   "html.bh-on #homeView #courseGrid.cg-home-grid" in bh and "grid-template-columns: repeat(2, minmax(0, 1fr))" in bh and
   "grid-column: 1 / -1" in bh and ".mrow.cg-big.cg-first" in bh)
ok("S3 카드 안내 문구 — 없습니다 3종 + 문제집 카드 ‘알갱이 국어 5·6학년’",
   "이 과정에는 교과서 단원이 없습니다" in sj and "이 과정에는 모의고사가 없습니다" in sj and
   "이 과정에는 기출이 없습니다" in sj and "이 과정에는 학습지가 없습니다" in sj and
   "알갱이 국어 5·6학년" in sj and "고등 모의고사 보기" in sj and 'data-goto="mock"' in sj)
ok("S4 옛 교재명 제거 — student.js · elem.js · index.html 에 ‘초등국어캐츠’ 없음",
   "초등국어캐츠" not in sj and "초등국어캐츠" not in js and "초등국어캐츠" not in html)
ok("S5 elem.js — 학년 카드 알갱이 국어 5학년 · 6학년 · 책 이름 전부 알갱이 국어",
   "label: '알갱이 국어 5학년'" in js and "label: '알갱이 국어 6학년'" in js and
   "'5-1': '알갱이 국어 5-1'" in js and "'6-2': '알갱이 국어 6-2'" in js and
   "setHead('알갱이 국어 ' + gi.short" in js and 'id="elTitle">알갱이 국어<' in html)
ok("S6 첫 탭 — 학년 판별(초→ele · 중→mid · 고→hig) · 마지막 탭 기억(kor.tab.v1) · 미리보기·체험은 예전 그대로",
   "var TAB_KEY = 'kor.tab.v1'" in sj and "function tabForGrade(grade)" in sj and
   "/^(중|중등|중학교)/.test(g)" in sj and "/^(고|고등|고교)/.test(g)" in sj and "/^(초|초등|초교)/.test(g)" in sj and
   "function initialTab(st)" in sj and "if (preview || window.KOR_DEMO_PREVIEW) return '';" in sj and
   "return tabForGrade(st && st.grade) || tabLast();" in sj and "var _tab0 = initialTab(st);" in sj and
   "tabRemember(subject);" in sj)
ok("S7 묶음 목록 — section(소단원·유형) 우선, 아니면 지문(trigram 자카드 ≥ 0.4 + 같은 이름 합침) + 지문 없이 푸는 문제",
   all(x in js for x in ("function buildGroups(sem, unit)", "function passageGroups(list)", "function triGrams(s)", "function gramSim(a, b)",
                         "if (bs >= 0.4)", "지문 없이 푸는 문제", "function secOf(st)", "var byMain = mains.length >= 2",
                         "function openGroup(gi)", "function groupIndexOfSet(si)", "function groupProgress(g)", "function groupPos(g, si, qi)")))
ok("S8 묶음 카드 — el-groups · el-grp · el-gno (문항별 el-set 나열 제거)",
   "'<div class=\"el-groups\">'" in js and "'<button class=\"el-grp'" in js and 'class="el-gno"' in js and
   "data-group=" in js and "el-set" not in js and ".el-grp {" in ecss and ".el-gno {" in ecss)
ok("S9 묶음 안 다음 문제 — 같은 묶음 안에서만(set → 다음 세트), 묶음 끝이면 ‘묶음 목록으로’",
   "function curGroupSets()" in js and "return { kind: 'group' };" in js and "'묶음 목록으로'" in js and
   "'다음 문제 →'" in js and "S.view = 'unit'; S.set = -1; S.qi = 0; renderUnit();" in js)
ok("S10 기록 키 그대로 — kor.elem.v1 · qkey = book.id|set.id|qid|m(쌍둥이 t)",
   "var KEY = 'kor.elem.v1'" in js and
   "function qkey(bid, sid, qid, mode) { return bid + '|' + sid + '|' + qid + '|' + (mode === 'twin' ? 't' : 'm'); }" in js and
   "var GCACHE = {};" in js and "S.group = groupIndexOfSet(si);" in js)
ok("S11 테스트 훅 — KorElem.groups · openGroup · state().group/groups",
   "groups: function (sem, unit)" in js and "openGroup: function (gi)" in js and
   "group: S.group, groups: buildGroups(S.sem, S.unit).length" in js)
ok("S12 홈 머리 가로 넘침 fix — .top.mtop 음수 margin 제거(390·1024)",
   "margin: 0 !important; max-width: 100% !important" in bh and "margin: 0 -8px" not in bh and "margin: 0 -22px" not in bh and
   "margin: 0 -12px" not in bh)
ok("S13 새 3D 아이콘 — assets/cg-icons/workbook.webp · exam.webp · school.webp",
   all(os.path.exists(os.path.join(APP, "assets", "cg-icons", n)) for n in ("workbook.webp", "exam.webp", "school.webp")) and
   "cgIcon('workbook')" in sj and "cgIcon('exam')" in sj and "cgIcon('school')" in sj)
ok("S14 캐시버스터 — student.js·elem.js·elem.css 20270101b · bright-home.css 20270101a",
   "js/student.js?v=20270101b" in html and "js/elem.js?v=20270101b" in html and
   "assets/elem.css?v=20270101b" in html and "assets/bright-home.css?v=20270101a" in html)
ok("S15 난이도 데이터 감사 — elem 데이터(data/elem_kor_5·6.js)에 difficulty/level 필드 없음 (전수)",
   '"difficulty"' not in read("data/elem_kor_5.js") and '"difficulty"' not in read("data/elem_kor_6.js") and
   '"level"' not in read("data/elem_kor_5.js") and '"level"' not in read("data/elem_kor_6.js") and
   "var level" not in js and "difficulty" not in js)

# ════════════════════════════════════════════════════════════════════════
# ② 실브라우저
# ════════════════════════════════════════════════════════════════════════
GEOM_JS = """()=>{
  const cards=[...document.querySelectorAll('#courseGrid > .mrow.cg-big')].slice(0,5).map(el=>{
    const r=el.getBoundingClientRect(); const b=el.querySelector('.mt b').getBoundingClientRect(); const m=el.querySelector('.md');
    const mr=m?m.getBoundingClientRect():null;
    return {t:el.querySelector('.mt b').innerText, x:Math.round(r.left), y:Math.round(r.top), w:Math.round(r.width), h:Math.round(r.height),
            over: Math.max(0, Math.round(b.right-r.right), mr?Math.round(mr.right-r.right):0, mr?Math.round(mr.bottom-r.bottom):0),
            clipped: (()=>{const bs=el.querySelector('.mt b'); return bs.scrollWidth>bs.clientWidth+1;})()};
  });
  return cards;
}"""


def cards_of(pg):
    return pg.eval_on_selector_all("#courseGrid > .mrow.cg-big", "e=>e.slice(0,5).map(x=>x.innerText.replace(/\\n/g,'|'))")


def geom(pg):
    return pg.evaluate(GEOM_JS)


def check_grid(label, vw):
    """1행 와이드 1장 · 2행 2장 · 3행 2장 + 카드 안 넘침 0."""
    g = geom(pg_call[0])
    wide = g[0]["w"]
    ok("[%s] 그리드 — 1행 문제집 와이드 1칸(%dpx)" % (label, wide),
       g[0]["t"] == "문제집" and g[1]["y"] == g[2]["y"] and g[3]["y"] == g[4]["y"] and
       g[1]["y"] > g[0]["y"] and g[3]["y"] > g[1]["y"] and abs(g[0]["w"] - (g[1]["w"] + g[2]["w"] + (g[2]["x"] - g[1]["x"] - g[1]["w"]))) <= 2,
       g)
    ok("[%s] 그리드 — 2행 교과서 | 모의고사 · 3행 중간기말기출 | 학교 학습지 (50:50 두 칸)" % label,
       g[1]["t"] == "교과서" and g[2]["t"] == "모의고사" and g[3]["t"] == "중간기말기출" and g[4]["t"] == "학교 학습지" and
       abs(g[1]["w"] - g[2]["w"]) <= 1 and abs(g[3]["w"] - g[4]["w"]) <= 1 and g[1]["x"] < g[2]["x"] and g[3]["x"] < g[4]["x"] and
       abs(g[1]["y"] - g[2]["y"]) <= 1 and abs(g[3]["y"] - g[4]["y"]) <= 1, g)
    ok("[%s] 카드 안 제목·부제 넘침 0 (클리핑된 제목 0)" % label,
       all(c["over"] == 0 and not c["clipped"] for c in g), g)
    ok("[%s] 가로 넘침 없음 (scrollWidth %d ≤ %d)" % (label, pg_call[0].evaluate("document.documentElement.scrollWidth"), vw),
       pg_call[0].evaluate("document.documentElement.scrollWidth") <= vw)


pg_call = [None]


def run(pg, label, vw, vh, mob):
    pg_call[0] = pg
    print("\n===== ② 홈 5카드 · 알갱이 묶음 (%s %dx%d) =====" % (label, vw, vh))
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(2000)
    ok("[%s] 체험 홈 · 첫 탭은 예전처럼 초등" % label,
       pg.evaluate("window.KorApp.state().view") == "home" and pg.evaluate("window.KorApp.state().subject") == "ele")
    rows = cards_of(pg)
    ok("[%s] 초등 홈 5카드 차례 — 문제집 → 교과서 → 모의고사 → 중간기말기출 → 학교 학습지" % label,
       len(rows) >= 5 and rows[0].startswith("문제집|알갱이 국어 5·6학년") and rows[1].startswith("교과서|이 과정에는 교과서 단원이 없습니다") and
       rows[2].startswith("모의고사|이 과정에는 모의고사가 없습니다") and rows[3].startswith("중간기말기출|이 과정에는 기출이 없습니다") and
       rows[4].startswith("학교 학습지|이 과정에는 학습지가 없습니다"), rows)
    check_grid(label, vw)
    icons = pg.eval_on_selector_all("#courseGrid > .mrow.cg-big img.cg3d", "e=>e.slice(0,5).map(x=>[x.getAttribute('src'), x.naturalWidth, x.complete])")
    ok("[%s] 5카드 3D 아이콘 5장 로드(workbook · textbook · mock · exam · school)" % label,
       len(icons) >= 5 and all(w > 50 and c for _, w, c in icons) and
       any("workbook" in s for s, _, _ in icons[:1]) and any("exam" in s for s, _, _ in icons[3:4]) and
       any("school" in s for s, _, _ in icons[4:5]), icons[:5])
    # 5카드 아래 보존: 전체 단원 · 영역별 · 독서 · 보조 3줄
    after = pg.eval_on_selector_all("#courseGrid > .mrow", "e=>e.slice(5).map(x=>x.innerText.replace(/\\n/g,'|').slice(0,40))")
    ok("[%s] 5카드 아래 — 전체 단원 · 영역별 · 독서 · 누적오답 · 암기법 대백과 · 게임 그대로" % label,
       any(r.startswith("전체 단원|") for r in after) and any(r.startswith("영역별|") for r in after) and
       any("📖|독서|리드인 스타일 필독서 · 퀴즈 · 독후감" in r for r in after) and
       any(r.startswith("누적오답|") for r in after) and any(r.startswith("암기법 대백과|") for r in after) and
       any(r.startswith("게임|") for r in after), after)
    if label == "390":
        pg.screenshot(path=os.path.join(SHOTS, "390-home-ele.png"))

    # 중등 탭
    pg.click('#subjectTabs [data-sub="mid"]')
    pg.wait_for_timeout(400)
    rows = cards_of(pg)
    ok("[%s] 중등 홈 — 교과서 ‘8단원 · 비상(박현숙) 2-1’ · 문제집 ‘개념·유형 2단원’ · 모의고사 없음 안내" % label,
       rows[1].startswith("교과서|8단원 · 비상(박현숙) 2-1") and "개념·유형 2단원" in rows[0] and
       rows[2].startswith("모의고사|이 과정에는 모의고사가 없습니다"), rows)
    check_grid(label, vw)
    if label == "390":
        pg.screenshot(path=os.path.join(SHOTS, "390-home-mid.png"))

    # 고등 탭
    pg.click('#subjectTabs [data-sub="hig"]')
    pg.wait_for_timeout(400)
    rows = cards_of(pg)
    ok("[%s] 고등 홈 — 모의고사 ‘고1·고2·고3 124회차’ · 교과서 없음 안내" % label,
       rows[2].startswith("모의고사|고1·고2·고3 124회차") and "124회차" in rows[2] and
       rows[1].startswith("교과서|이 과정에는 교과서 단원이 없습니다"), rows)
    check_grid(label, vw)
    # 모의고사 카드 → 진짜 모의고사 화면
    pg.click('#courseGrid [data-cat="mock"]')
    pg.wait_for_selector("#mkBody .mk-row", timeout=8000)
    pg.wait_for_timeout(300)
    ok("[%s] 고등 탭 모의고사 카드 → 모의고사 화면(회차 목록)" % label,
       pg.evaluate("window.KorApp.state().view") == "mock" and pg.eval_on_selector_all("#mkBody .mk-row", "e=>e.length") >= 10)
    pg.click("#mkBack") if pg.query_selector("#mkBack") and pg.is_visible("#mkBack") else pg.evaluate("window.KorMock.close()")
    pg.wait_for_timeout(500)

    # 초등 탭 모의고사 카드 → 안내 + [고등 모의고사 보기]
    pg.click('#subjectTabs [data-sub="ele"]')
    pg.wait_for_timeout(400)
    pg.click('#courseGrid [data-cat="mock"]')
    pg.wait_for_timeout(400)
    ok("[%s] 초등 탭 모의고사 카드 → ‘이 과정에는 모의고사가 없습니다’ 안내 화면" % label,
       "이 과정에는 모의고사가 없습니다" in pg.inner_text("#courseGrid") and pg.is_visible('#courseGrid [data-goto="mock"]'),
       pg.inner_text("#courseGrid")[:100])
    pg.click('#courseGrid [data-goto="mock"]')
    pg.wait_for_selector("#mkBody .mk-row", timeout=8000)
    pg.wait_for_timeout(300)
    ok("[%s] [고등 모의고사 보기] → 고등 탭으로 바뀌며 모의고사 화면" % label,
       pg.evaluate("window.KorApp.state().view") == "mock" and pg.evaluate("window.KorApp.state().subject") == "hig")
    pg.click("#mkBack") if pg.query_selector("#mkBack") and pg.is_visible("#mkBack") else pg.evaluate("window.KorMock.close()")
    pg.wait_for_timeout(500)
    if pg.evaluate("window.KorApp.state().subject") != "ele":
        pg.click('#subjectTabs [data-sub="ele"]')
        pg.wait_for_timeout(400)

    # 중간기말기출 · 학교 학습지 → 안내 상자
    pg.click('#courseGrid [data-cat="exam"]')
    pg.wait_for_timeout(350)
    ok("[%s] 중간기말기출 카드 → ‘이 과정에는 기출이 없습니다’ 안내 상자" % label,
       pg.is_visible("#courseGrid .catemptybox") and "이 과정에는 기출이 없습니다" in pg.inner_text("#courseGrid .catemptybox"))
    pg.click("#pickBack")
    pg.wait_for_timeout(350)
    pg.click('#courseGrid [data-cat="school"]')
    pg.wait_for_timeout(350)
    ok("[%s] 학교 학습지 카드 → ‘이 과정에는 학습지가 없습니다’ 안내 상자" % label,
       pg.is_visible("#courseGrid .catemptybox") and "이 과정에는 학습지가 없습니다" in pg.inner_text("#courseGrid .catemptybox"))
    pg.click("#pickBack")
    pg.wait_for_timeout(350)

    # 중등 교과서 카드 → 비상 8단원 (학년 스테퍼 학년에 단원이 없어도 숨기지 않는다)
    pg.click('#subjectTabs [data-sub="mid"]')
    pg.wait_for_timeout(400)
    pg.click('#courseGrid [data-cat="book"]')
    pg.wait_for_timeout(450)
    units = pg.eval_on_selector_all("#courseGrid .mrow:not(.cg-big)", "e=>e.map(x=>x.innerText.replace(/\\n/g,'|'))")
    ok("[%s] 중등 교과서 카드 → 비상(박현숙) 교과서 단원 8개 (1-1 … 4-2)" % label,
       len(units) == 8 and all("비상" in u for u in units) and units[0].startswith("1-1|") and units[-1].startswith("4-2|"), units[:2])
    pg.click("#pickBack")
    pg.wait_for_timeout(350)
    ok("[%s] 뒤로 → 홈 루트(5카드 그리드)" % label,
       pg.evaluate("document.querySelector('#courseGrid').classList.contains('cg-home-grid')") and len(cards_of(pg)) >= 5)

    # 문제집 → 알갱이 국어 6학년 → 6-1 1단원 → 묶음 목록
    pg.click('#subjectTabs [data-sub="ele"]')
    pg.wait_for_timeout(400)
    pg.click('#courseGrid [data-cat="workbook"]')
    pg.wait_for_timeout(350)
    wb = pg.eval_on_selector_all("#courseGrid .mrow", "e=>e.map(x=>x.innerText.replace(/\\n/g,'|'))")
    ok("[%s] 문제집 안 — 알갱이 국어 5학년 · 6학년 · 개념·유형 단원 (초등국어캐츠 없음)" % label,
       len(wb) == 3 and "알갱이 국어 5학년" in wb[0] and "알갱이 국어 6학년" in wb[1] and wb[2].startswith("개념·유형 단원|") and
       "초등국어캐츠" not in " ".join(wb), wb)
    pg.click('#courseGrid [data-elem="6"]')
    pg.wait_for_selector("#elBody .el-ucard", timeout=15000)
    pg.wait_for_timeout(450)
    if label == "390":
        pg.screenshot(path=os.path.join(SHOTS, "390-algengi-list.png"), full_page=True)
    ok("[%s] 알갱이 국어 6학년 — 제목 ‘알갱이 국어 6학년’ · 6-1 단원 6개 · 학년 카드 2장" % label,
       pg.inner_text("#elTitle") == "알갱이 국어 6학년" and pg.eval_on_selector_all("#elBody .el-ucard", "e=>e.length") == 6 and
       pg.eval_on_selector_all("#elBody .el-gcard", "e=>e.length") == 2 and
       "초등국어캐츠" not in pg.inner_text("#elemView"))
    pg.click('#elBody [data-unit="1"]')
    pg.wait_for_timeout(450)
    gnames = pg.eval_on_selector_all("#elBody .el-grp .el-st b", "e=>e.map(x=>x.innerText)")
    ok("[%s] 6-1 1단원 — 문항별(01~02, 03 …)이 아닌 묶음 8개 (지문별 7 + 지문 없이 푸는 문제)" % label,
       len(gnames) == 8 and gnames[0] == "나는 전기문 『권기옥』을 읽었다." and "지문 없이 푸는 문제" in gnames and
       pg.eval_on_selector_all("#elBody .el-set", "e=>e.length") == 0 and
       len(set(gnames)) == 8, gnames)
    first = pg.eval_on_selector("#elBody .el-grp", "e=>e.innerText.replace(/\\n/g,'|')")
    ok("[%s] 묶음 1 — 같은 지문의 회차를 한 묶음 (01~02 · 04~05 · 08~09 · 6문항)" % label,
       "01~02 · 04~05 · 08~09" in first and "6문항" in first and "시작" in first, first)
    ok("[%s] 가로 넘침 없음(단원 묶음 목록)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))
    if label == "390":
        pg.screenshot(path=os.path.join(SHOTS, "390-algengi-groups.png"), full_page=True)

    # 묶음 1 클릭 → 01번 풀이 → 문자강의(무음) → 다음 문제 → 묶음 안 이동
    pg.click('#elBody [data-group="0"]')
    pg.wait_for_timeout(450)
    st = pg.evaluate("window.KorElem.state()")
    ok("[%s] 묶음 1 클릭 → 6-1 1단원 01번 (group 0 · 1/6 · 머리 ‘권기옥’ 묶음)" % label,
       st["view"] == "solve" and st["set"] == 0 and st["qi"] == 0 and st["group"] == 0 and st["groups"] == 8 and
       "권기옥" in pg.inner_text("#elTitle") and "1/6" in pg.inner_text("#elSub") and
       "『권기옥』을 읽었다" in pg.inner_text(".el-passage") and pg.is_visible("#elInp"), (st["group"], pg.inner_text("#elSub")))
    if label == "390":
        pg.screenshot(path=os.path.join(SHOTS, "390-algengi-solve.png"), full_page=True)
    pg.fill("#elInp", "『권기옥』")
    pg.click("#elSubmit")
    pg.wait_for_timeout(350)
    ok("[%s] 01번 정답 → 정답이에요 · [✍ 샤갈쌤 문자강의] [쌍둥이 문제 →] [다음 문제 →]" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True and
       "정답이에요" in pg.inner_text(".el-fb") and
       pg.inner_text("#elBarInner").replace("\n", "|") == "✍ 샤갈쌤 문자강의|쌍둥이 문제 →|다음 문제 →", pg.inner_text("#elBarInner"))
    pg.click("#elLec")
    pg.wait_for_timeout(350)
    lst = pg.evaluate("window.KorElem.state()")
    ok("[%s] 무음 문자강의 열림 — [구·주·개·풀·검] 5단계 · 빈칸 2개 가림 · audio 0" % label,
       lst["lectureOpen"] and pg.eval_on_selector_all(".el-lec-step", "e=>e.map(x=>x.getAttribute('data-tag'))") == ["구", "주", "개", "풀", "검"] and
       lst["blanks"] == 2 and lst["revealed"] == 0 and
       pg.evaluate("document.querySelectorAll('#elLecOverlay audio, #elLecOverlay video').length") == 0)
    pg.click(".el-lb[data-st='풀']")
    pg.wait_for_timeout(200)
    pg.click(".el-lb[data-fin='1']")
    pg.wait_for_timeout(200)
    ok("[%s] 문자강의 빈칸 차례대로 열림 (2/2)" % label, pg.evaluate("window.KorElem.state().revealed") == 2)
    pg.click("#elLecClose")
    pg.wait_for_timeout(200)

    # 다음 문제 → 02번(같은 세트) → 다음 문제 → 04번(같은 묶음의 다음 세트, set 2)
    pg.click("#elNext")
    pg.wait_for_timeout(300)
    st = pg.evaluate("window.KorElem.state()")
    ok("[%s] 다음 문제 → 02번 (같은 묶음 안 · set 0 qi 1)" % label, st["set"] == 0 and st["qi"] == 1 and st["group"] == 0)
    pg.click(".el-choice >> nth=3")   # 02번 정답 ④
    pg.wait_for_timeout(350)
    ok("[%s] 02번 객관식 정답 → done" % label, pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True)
    pg.click("#elNext")
    pg.wait_for_timeout(350)
    st = pg.evaluate("window.KorElem.state()")
    ok("[%s] 묶음 안 다음 세트로 — 04번 (set 2 · group 0 유지 · 3/6)" % label,
       st["set"] == 2 and st["qi"] == 0 and st["group"] == 0 and "3/6" in pg.inner_text("#elSub"), (st["set"], st["qi"], pg.inner_text("#elSub")))
    rec = pg.evaluate("JSON.parse(localStorage.getItem('kor.elem.v1')||'{}')")
    ok("[%s] 기록 키 그대로 — kor.elem.v1 rec['6-1-12|s01|01|m']=1 · last.set=2" % label,
       rec.get("rec", {}).get("6-1-12|s01|01|m") == 1 and rec.get("rec", {}).get("6-1-12|s01|02|m") == 1 and
       rec.get("last", {}).get("set") == 2 and "6-1-12|s01|01|m" in rec.get("rec", {}), rec.get("last"))

    # 묶음 마지막 문항(09번 = set 5 qi 1) → [묶음 목록으로] → 단원 묶음 목록(진행률 갱신)
    pg.evaluate("KorElem.openSet('6-1', 1, 5, 1, 'main')")
    pg.wait_for_timeout(400)
    st = pg.evaluate("window.KorElem.state()")
    ok("[%s] 묶음의 마지막 문항 — 09번 (set 5 · group 0 · 6/6)" % label,
       st["group"] == 0 and "6/6" in pg.inner_text("#elSub"), pg.inner_text("#elSub"))
    pg.fill("#elInp", "정답")
    pg.click("#elSubmit")
    pg.wait_for_timeout(300)
    if pg.query_selector("#elSelfNo"):
        pg.click("#elSelfNo")
        pg.wait_for_timeout(300)
    # 쌍둥이도 풀고 나면 다음 버튼이 ‘묶음 목록으로’
    if pg.query_selector("#elTwin") and pg.is_visible("#elTwin"):
        pg.click("#elTwin")
        pg.wait_for_timeout(300)
        pg.fill("#elInp", "그대로")
        pg.click("#elSubmit")
        pg.wait_for_timeout(300)
        if pg.query_selector("#elSelfNo"):
            pg.click("#elSelfNo")
            pg.wait_for_timeout(300)
    ok("[%s] 묶음 마지막 문항(원문·쌍둥이) 뒤 버튼 — ‘묶음 목록으로’" % label,
       "묶음 목록으로" in pg.inner_text("#elBarInner") and pg.is_visible("#elNext"), pg.inner_text("#elBarInner"))
    pg.click("#elNext")
    pg.wait_for_timeout(400)
    ok("[%s] [묶음 목록으로] → 단원 묶음 목록 (진행 N / 99문항 · 묶음 1 진행률 표시)" % label,
       pg.evaluate("window.KorElem.state().view") == "unit" and "진행 " in pg.inner_text(".el-prog") and
       pg.eval_on_selector_all("#elBody .el-grp", "e=>e.length") == 8 and
       "이어서" in pg.inner_text("#elBody") or "50%" in pg.inner_text("#elBody"), pg.inner_text(".el-intro")[:80])
    ok("[%s] 가로 넘침 없음(단원 묶음 목록 · 진행 뒤)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw)
    # 뒤로 → 목록 → 홈(문제집 안)
    pg.click("#elBack")
    pg.wait_for_timeout(300)
    ok("[%s] 뒤로 → 알갱이 국어 6학년 목록" % label, pg.evaluate("window.KorElem.state().view") == "list")
    pg.click("#elBack")
    pg.wait_for_timeout(400)
    ok("[%s] 뒤로 → 홈(문제집 안) 복귀" % label, pg.evaluate("window.KorApp.state().view") == "home" and pg.is_visible("#homeView"))


def grade_tab_check(b):
    """학생 학년에 맞는 첫 탭 — minjun(중2)→중등 · 초5→초등 · 고1→고등 (로그인 화면에서 실제 로그인)."""
    print("\n===== ③ 학생 학년별 첫 탭 (초5→초등 · 중2→중등 · 고1→고등) =====")
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    # 로컬에서 ?demo=1 없이 로그인 화면을 쓰려면 기기 DB(DEMO) 모드여야 한다 — 운영 Supabase 로 나가지 않게 config.js 에 DEMO:'on' 만 덧붙인다
    cfg_js = read("config.js") + "\nwindow.KOR_CONFIG.DEMO = 'on';\n"
    ctx.route("**/config.js*", lambda route: route.fulfill(status=200, content_type="application/javascript; charset=utf-8", body=cfg_js))
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "?demo=1", wait_until="domcontentloaded")
    pg.wait_for_timeout(1500)
    ok("T0 데모 실행으로 이 기기 demo DB(kor.demo.v1) 준비", pg.evaluate("!!localStorage.getItem('kor.demo.v1')"))
    for grade, want in (("중2", "mid"), ("초5", "ele"), ("중1", "mid"), ("고1", "hig"), ("고2", "hig"), ("초6", "ele")):
        pg.evaluate("""(g)=>{
            try{localStorage.removeItem('kor.session.v1'); localStorage.removeItem('kor.tab.v1');}catch(e){}
            const db=JSON.parse(localStorage.getItem('kor.demo.v1'));
            db.students.forEach(s=>{ if(s.login_id==='minjun') s.grade=g; });
            localStorage.setItem('kor.demo.v1', JSON.stringify(db));
        }""", grade)
        pg.goto(BASE + "index.html", wait_until="domcontentloaded")
        pg.wait_for_timeout(900)
        if not pg.is_visible("#loginView"):
            pg.wait_for_timeout(500)
        pg.fill("#loginId", "minjun")
        pg.click("#pinDots")
        pg.wait_for_timeout(250)
        for d in "1234":
            pg.click('#pinPad .key[data-k="%s"]' % d)
        pg.wait_for_function("()=>window.KorApp.state().view==='home'", timeout=6000)
        pg.wait_for_timeout(400)
        st = pg.evaluate("window.KorApp.state()")
        ok("T1 학년 %s → 첫 탭 %s (state.subject=%s)" % (grade, want, st["subject"]),
           st["subject"] == want and pg.evaluate("document.querySelector('#subjectTabs .stab.on').getAttribute('data-sub')") == want, st["subject"])
    # 마지막 탭 기억 — 학년이 비어 있는 체험 학생(trial)은 마지막으로 보던 탭
    pg.evaluate("""()=>{
        localStorage.removeItem('kor.session.v1'); localStorage.setItem('kor.tab.v1','hig');
        const db=JSON.parse(localStorage.getItem('kor.demo.v1'));
        db.students.forEach(s=>{ if(s.login_id==='minjun') s.grade=''; });
        localStorage.setItem('kor.demo.v1', JSON.stringify(db));
    }""")
    pg.goto(BASE + "index.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(900)
    pg.fill("#loginId", "minjun")
    pg.click("#pinDots")
    pg.wait_for_timeout(250)
    for d in "1234":
        pg.click('#pinPad .key[data-k="%s"]' % d)
    pg.wait_for_function("()=>window.KorApp.state().view==='home'", timeout=6000)
    pg.wait_for_timeout(400)
    ok("T2 학년 없는 학생 → 마지막으로 보던 탭(고등) 기억", pg.evaluate("window.KorApp.state().subject") == "hig",
       pg.evaluate("window.KorApp.state().subject"))
    # 탭을 누르면 그 탭을 기억한다
    pg.evaluate("document.querySelector('#subjectTabs [data-sub=\"mid\"]').click()")
    pg.wait_for_timeout(300)
    ok("T3 탭 클릭 → kor.tab.v1 에 그 탭을 기억", pg.evaluate("localStorage.getItem('kor.tab.v1')") == "mid",
       pg.evaluate("localStorage.getItem('kor.tab.v1')"))
    ok("T4 로그인·탭 전환 콘솔·페이지 오류 0", len(errs) == 0, errs[:3])
    ctx.close()


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME, args=["--disable-dev-shm-usage", "--no-sandbox"])
    for label, vw, vh, mob in (("390", 390, 844, True), ("1024", 1024, 768, False)):
        ctx = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2 if mob else 1,
                            is_mobile=mob, has_touch=mob)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        pg.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        try:
            run(pg, label, vw, vh, mob)
        except Exception as e:   # noqa: BLE001
            ok("[%s] 실행 중 예외 없음" % label, False, repr(e)[:260])
        ok("[%s] 콘솔·페이지 오류 0" % label, len(errs) == 0, errs[:3])
        ctx.close()
    try:
        grade_tab_check(b)
    except Exception as e:   # noqa: BLE001
        ok("학년별 첫 탭 실행 중 예외 없음", False, repr(e)[:260])
    b.close()

print("\n=== 국어끝판왕 5카드 · 알갱이 국어 묶음 목록 : %d/%d 통과 (%s) ===" % (
    TOTAL[0] - len(fails), TOTAL[0], "전부 통과" if not fails else "실패 %d" % len(fails)))
if fails:
    print(" - " + "\n - ".join(fails))
sys.exit(0 if not fails else 1)

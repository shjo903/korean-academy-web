# -*- coding: utf-8 -*-
"""📚 국어끝판왕 — 초등국어캐츠 6학년 실브라우저 검증 (로컬 · 1024 태블릿 + 390 폰) 2026-12-31

  python3 tests/test_elem_kor_ui_20261231.py

· 홈(초등) ‘📚 초등국어캐츠 6학년’ 한 줄 그대로 (기존 첫 타일 순서 안 바뀜)
· 6-1 / 6-2 학기 탭 → 단원 6개 → 지문 묶음(세트) → 문제 풀이
· 지문 · 그림(6-1 5단원 16번 · 6-2 3단원 235번 4장) 표시
· 단답 정답/오답 · 객관식(복수 정답 포함) · ○× · 기호 · 서술형 채점 → 정답·해설
· 쌍둥이 전환(원문 ↔ 쌍둥이) → 쌍둥이 채점
· ✍ 샤갈쌤 문자강의 — [구·주·개·풀·검] 5단계 · [[BLANK:…]] □ 클릭 → 열림 ·
  [검] 빈칸은 앞 빈칸을 모두 열어야 열린다(🔒 → 잠금 안내 → 열림)
· 가로 넘침 0 · 콘솔·페이지 오류 0 · 기록 localStorage 저장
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
SHOTS = os.path.join(WS, "downloads", "kor-elem6-local")
PORT = 8851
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

IDX_JS = """([sem, unit, setId, qid]) => {
  const D = window.KOR_ELEM_6; let i = 0;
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
    ok("[%s] 초등 문제집 카드 — 알갱이 국어 5·6학년 (학생 화면에 초등국어캐츠 이름 없음)" % label,
       "알갱이 국어 5·6학년" in rows[0] and "초등국어캐츠" not in " ".join(rows), rows[:3])

    pg.click('#courseGrid [data-cat="workbook"]')
    pg.wait_for_timeout(300)
    wr = pg.eval_on_selector_all("#courseGrid .mrow", "e=>e.map(x=>x.innerText.replace(/\\n/g,'|'))")
    ok("[%s] 문제집 안 — 알갱이 국어 5학년 · 6학년 + 개념·유형 단원" % label,
       len(wr) == 3 and "알갱이 국어 5학년" in wr[0] and "알갱이 국어 6학년" in wr[1] and
       wr[2].startswith("개념·유형 단원|"), wr)
    pg.click('#courseGrid [data-elem="6"]')
    pg.wait_for_selector("#elBody .el-ucard", timeout=8000)
    pg.wait_for_timeout(300)
    ok("[%s] 알갱이 국어 6학년 화면 진입 (home 숨김 · elemView 표시 · 제목 ‘알갱이 국어 6학년’)" % label,
       pg.inner_text("#elTitle") == "알갱이 국어 6학년" and
       pg.evaluate("window.KorApp.state().view") == "elem" and pg.is_visible("#elemView") and not pg.is_visible("#homeView"))
    ok("[%s] 6-1 단원 6개 · 이름 순서" % label,
       pg.eval_on_selector_all("#elBody .el-ucard b", "e=>e.map(x=>x.innerText)") ==
       ["자신의 삶과 관련지어 읽어요", "바르게 고쳐 써요", "절차를 지키며 토론해요", "상황에 맞게 표현해요",
        "자신의 글쓰기 과정을 살펴봐요", "비판적으로 읽어요"])
    ok("[%s] 6-1 단원 카드 문항 수 99·111·111·123·113·105" % label,
       all(x in pg.inner_text("#elBody .el-units") for x in ["99문항", "111문항", "123문항", "113문항", "105문항"]))
    ok("[%s] 가로 넘침 없음(목록 6-1)" % label, not overflow(pg, vw), pg.evaluate("document.documentElement.scrollWidth"))
    shot(pg, shot_prefix + "01-list-6-1")

    # 6-2 탭
    pg.click('#elBody [data-sem="6-2"]')
    pg.wait_for_timeout(400)
    ok("[%s] 6-2 탭 → 단원 6개 (깊이 있게 감상해요 … 시와 이야기로 표현해요)" % label,
       pg.eval_on_selector_all("#elBody .el-ucard b", "e=>e.map(x=>x.innerText)") ==
       ["깊이 있게 감상해요", "질문하며 면담해요", "보거나 듣고 판단해요", "소중한 우리말", "언어와 소통", "시와 이야기로 표현해요"])
    ok("[%s] 가로 넘침 없음(목록 6-2)" % label, not overflow(pg, vw))
    shot(pg, shot_prefix + "02-list-6-2")

    # 6-2 3단원 → 그림 문항(235번 · 4장)
    pg.click('#elBody [data-unit="3"]')
    pg.wait_for_timeout(400)
    ok("[%s] 6-2 3단원 묶음 4개 — 교재 section 그대로(필수문제 · 매체·카드뉴스 자료 · 실력문제 · 단원평가)" % label,
       pg.eval_on_selector_all("#elBody .el-grp .el-st b", "e=>e.map(x=>x.innerText)") ==
       ["필수문제", "매체·카드뉴스 자료", "실력문제", "단원평가"] and "보거나 듣고 판단해요" in pg.inner_text("#elSub"))
    ok("[%s] 가로 넘침 없음(단원 6-2 3)" % label, not overflow(pg, vw))
    si, qi = pg.evaluate(IDX_JS, ["6-2", 3, "S127", "235"])
    pg.evaluate("([s,q])=>KorElem.openSet('6-2',3,s,q,'main')", [si, qi])
    pg.wait_for_timeout(1200)
    imgs = pg.eval_on_selector_all(".el-imgs img", "e=>e.map(x=>[x.naturalWidth,x.complete])")
    ok("[%s] 6-2 3단원 235번 — 그림 4장 표시(모두 로드)" % label,
       len(imgs) == 4 and all(w > 200 and c for w, c in imgs), imgs)
    ok("[%s] 지문(카드뉴스 글) 표시" % label, "낭독" in pg.inner_text(".el-passage") or "책을 소리 내어" in pg.inner_text(".el-passage"))
    ok("[%s] 복수 정답 객관식 — 선지 5개 · [제출] 버튼" % label,
       len(pg.query_selector_all(".el-choice")) == 5 and pg.is_visible("#elSubmit"))
    ok("[%s] 가로 넘침 없음(그림 문항 6-2 3)" % label, not overflow(pg, vw), pg.evaluate("document.documentElement.scrollWidth"))
    shot(pg, shot_prefix + "03-img-6-2-3")

    # 6-1 1단원 → 첫 세트 → 단답 → 쌍둥이 → 문자강의
    pg.click('#elBack')
    pg.wait_for_timeout(300)
    ok("[%s] 문제 화면에서 뒤로 → 그 단원 세트 목록(6-2 3단원)" % label,
       pg.evaluate("window.KorElem.state().view") == "unit" and pg.evaluate("window.KorElem.state().unit") == 3)
    pg.click('#elBack')
    pg.wait_for_timeout(300)
    ok("[%s] 단원에서 뒤로 → 학기 목록(6-2 탭 유지)" % label,
       pg.evaluate("window.KorElem.state().view") == "list" and pg.evaluate("window.KorElem.state().sem") == "6-2")
    pg.click('#elBody [data-sem="6-1"]')
    pg.wait_for_timeout(300)
    pg.click('#elBody [data-unit="1"]')
    pg.wait_for_timeout(400)
    gnames = pg.eval_on_selector_all("#elBody .el-grp .el-st b", "e=>e.map(x=>x.innerText)")
    ok("[%s] 6-1 1단원 — 문항별 나열이 아닌 묶음 8개 (지문별 7 + 지문 없이 푸는 문제 1)" % label,
       len(gnames) == 8 and gnames[0] == "나는 전기문 『권기옥』을 읽었다." and "지문 없이 푸는 문제" in gnames, gnames)
    ok("[%s] 묶음 1 — 같은 지문의 회차(01~02 · 04~05 · 08~09)를 한 묶음 · 6문항" % label,
       "01~02 · 04~05 · 08~09" in pg.inner_text("#elBody .el-grp") and "6문항" in pg.inner_text("#elBody .el-grp") and
       pg.eval_on_selector_all("#elBody .el-set", "e=>e.length") == 0)
    shot(pg, shot_prefix + "04-unit-6-1-1")
    pg.click('#elBody [data-group="0"]')
    pg.wait_for_timeout(400)
    ok("[%s] 묶음 1 클릭 → 01번 — 지문 · 발문 · 단답 입력칸 · 머리 ‘권기옥’ 묶음" % label,
       "권기옥" in pg.inner_text(".el-passage") and "글쓴이가 읽은 책의 제목" in pg.inner_text(".el-stem") and
       pg.is_visible("#elInp") and pg.is_visible("#elSubmit") and
       pg.evaluate("window.KorElem.state().group") == 0 and "권기옥" in pg.inner_text("#elTitle"))
    ok("[%s] 원문·쌍둥이 전환 단추 (원문 눌림)" % label,
       pg.eval_on_selector_all(".el-mbtn", "e=>e.map(x=>x.innerText+':'+x.getAttribute('aria-pressed'))") == ["원문:true", "쌍둥이:false"])
    ok("[%s] 가로 넘침 없음(문제 화면 6-1 1-01)" % label, not overflow(pg, vw))
    shot(pg, shot_prefix + "05-solve-short")

    # 일부러 틀린 답 → 정답 비교(자가 채점) → 틀렸어요
    pg.fill("#elInp", "비행기")
    pg.click("#elSubmit")
    pg.wait_for_timeout(300)
    ok("[%s] 단답 오답 → 정답 비교(check) · [맞았어요][틀렸어요]" % label,
       pg.evaluate("window.KorElem.state().phase") == "check" and pg.is_visible("#elSelfOk") and pg.is_visible("#elSelfNo") and
       "『권기옥』" in pg.inner_text(".el-fb"))
    shot(pg, shot_prefix + "06-short-check")
    pg.click("#elSelfNo")
    pg.wait_for_timeout(300)
    ok("[%s] [틀렸어요] → 오답 기록 · 해설 표시" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is False and
       "해설" in pg.inner_text(".el-fb") and "아쉬워요" in pg.inner_text(".el-fb"))
    ok("[%s] 오답이면 [쌍둥이 문제 →] 가 기본 버튼" % label,
       pg.inner_text("#elBarInner").replace("\n", "|") == "✍ 샤갈쌤 문자강의|쌍둥이 문제 →|다음 문제 →" and
       "primary" in pg.get_attribute("#elTwin", "class"))
    shot(pg, shot_prefix + "07-short-wrong")

    pg.click("#elTwin")
    pg.wait_for_timeout(300)
    ok("[%s] 쌍둥이 전환 — 쌍둥이 발문(시대 상황) · 원문에서 그대로 바뀜" % label,
       pg.evaluate("window.KorElem.state().mode") == "twin" and "시대 상황을 찾아 쓰시오" in pg.inner_text(".el-stem") and
       pg.eval_on_selector(".el-mbtn[data-mode='twin']", "e=>e.getAttribute('aria-pressed')") == "true")
    pg.fill("#elInp", "일제 강점기")
    pg.click("#elSubmit")
    pg.wait_for_timeout(300)
    ok("[%s] 쌍둥이 정답 → 정답이에요 · 해설 · [다음 문제 →]" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True and
       "정답이에요" in pg.inner_text(".el-fb") and "다음 문제 →" in pg.inner_text("#elBarInner"))
    shot(pg, shot_prefix + "08-twin-done")

    # ✍ 문자강의 — 5단계 · 빈칸 순차 잠금
    pg.click("#elLec")
    pg.wait_for_timeout(300)
    tags = pg.eval_on_selector_all(".el-lec-step", "e=>e.map(x=>x.getAttribute('data-tag'))")
    heads = pg.eval_on_selector_all(".el-lec-step .el-lec-sth b", "e=>e.map(x=>x.innerText)")
    ok("[%s] 문자강의 [구·주·개·풀·검] 5단계" % label,
       tags == ["구", "주", "개", "풀", "검"] and heads == ["문제 파악", "자료 읽기", "개념 정리", "풀이", "정답 확인"], (tags, heads))
    st = pg.evaluate("window.KorElem.state()")
    ok("[%s] 문자강의 빈칸 2개 (풀 1 · 검 1) — 처음에는 모두 가려짐(□)" % label,
       st["lectureOpen"] and st["blanks"] == 2 and st["revealed"] == 0 and
       pg.eval_on_selector_all(".el-lb:not(.on)", "e=>e.length") == 2, st)
    locked_cls = pg.eval_on_selector(".el-lb[data-fin='1']", "e=>e.className + '|' + e.textContent")
    ok("[%s] [검] 답 빈칸은 🔒 잠김" % label, "locked" in locked_cls and "🔒" in locked_cls, locked_cls)
    shot(pg, shot_prefix + "09-lecture-locked")

    # 잠긴 [검] 빈칸을 먼저 누르면 → 열리지 않고 안내
    pg.click(".el-lb[data-fin='1']", force=True)
    pg.wait_for_timeout(200)
    ok("[%s] 잠긴 [검] 빈칸 클릭 → 열리지 않고 ‘앞의 빈칸을 모두 열면’ 안내" % label,
       pg.evaluate("window.KorElem.state().revealed") == 0 and pg.is_visible("#elLecNote") and
       "앞의 빈칸을 모두 열면 답을 확인할 수 있어요" in pg.inner_text("#elLecNote") and "남은 빈칸 1개" in pg.inner_text("#elLecNote"),
       pg.inner_text("#elLecNote"))
    # 앞 빈칸(풀) 열기 → [검] 잠금 풀림
    pg.click(".el-lb[data-st='풀']")
    pg.wait_for_timeout(200)
    ok("[%s] [풀] 빈칸 클릭 → 열림(답 글자 ‘일제 강점기’ 보임) · [검] 잠금 해제(🔒 사라짐)" % label,
       pg.evaluate("window.KorElem.state().revealed") == 1 and
       pg.eval_on_selector(".el-lb[data-st='풀']", "e=>e.classList.contains('on')") and
       "일제 강점기" in pg.inner_text(".el-lb[data-st='풀']") and
       "locked" not in pg.eval_on_selector(".el-lb[data-fin='1']", "e=>e.className") and
       not pg.is_visible("#elLecNote"))
    pg.click(".el-lb[data-fin='1']")
    pg.wait_for_timeout(200)
    ok("[%s] [검] 빈칸 클릭 → 열림 · 최종 답 ‘일제 강점기’ · 빈칸 2/2" % label,
       pg.evaluate("window.KorElem.state().revealed") == 2 and
       pg.eval_on_selector(".el-lb[data-fin='1']", "e=>e.classList.contains('on')") and
       "일제 강점기" in pg.inner_text(".el-lb[data-fin='1']"))
    ok("[%s] 가로 넘침 없음(문자강의 모달)" % label, not overflow(pg, vw), pg.evaluate("document.documentElement.scrollWidth"))
    shot(pg, shot_prefix + "10-lecture-opened")
    pg.click("#elLecClose")
    pg.wait_for_timeout(200)
    ok("[%s] 문자강의 닫기" % label, pg.evaluate("window.KorElem.state().lectureOpen") is False and not pg.is_visible("#elLecOverlay"))

    # 6-2 5~6단원 강의 — [검]에 빈칸이 없어 ‘마지막 빈칸(풀)’이 최종 답 빈칸으로 잠긴다
    si, qi = pg.evaluate(IDX_JS, ["6-2", 5, "S001", "01"])
    pg.evaluate("([s,q])=>KorElem.openSet('6-2',5,s,q,'main')", [si, qi])
    pg.wait_for_timeout(300)
    pg.fill("#elInp", "㉣")
    pg.click("#elSubmit")
    pg.wait_for_timeout(250)
    pg.click("#elLec")
    pg.wait_for_timeout(250)
    finfo = pg.eval_on_selector_all(".el-lb", "e=>e.map(x=>(x.getAttribute('data-st')||'')+'|'+(x.getAttribute('data-fin')?'fin':'')+'|'+x.className)")
    ok("[%s] 6-2 5단원 강의 — [검] 빈칸이 없어 마지막 빈칸(풀)이 🔒 최종 답 빈칸" % label,
       len(finfo) == 2 and "풀|fin|" in finfo[1] and "locked" in finfo[1] and "fin" not in finfo[0], finfo)
    pg.click(".el-lb[data-fin='1']", force=True)
    pg.wait_for_timeout(150)
    ok("[%s] 6-2 5단원 — 잠긴 최종 빈칸 먼저 클릭해도 안 열림(안내)" % label,
       pg.evaluate("window.KorElem.state().revealed") == 0 and pg.is_visible("#elLecNote"))
    pg.click(".el-lb >> nth=0")
    pg.wait_for_timeout(150)
    pg.click(".el-lb[data-fin='1']")
    pg.wait_for_timeout(200)
    ok("[%s] 6-2 5단원 — 앞 빈칸을 열면 최종 빈칸 열림(2/2)" % label,
       pg.evaluate("window.KorElem.state().revealed") == 2)
    shot(pg, shot_prefix + "10b-lecture-6-2-5")
    pg.click("#elLecClose")
    pg.wait_for_timeout(200)

    # 다음 문제 → 객관식 02 (정답 ④ 용기)
    pg.evaluate("KorElem.openSet('6-1',1,0,0,'main')")
    pg.wait_for_timeout(300)
    pg.fill("#elInp", "『권기옥』")
    pg.click("#elSubmit")
    pg.wait_for_timeout(250)
    pg.click("#elNext")
    pg.wait_for_timeout(300)
    ok("[%s] 다음 문제 → 02번 객관식 · 선지 5개(①~⑤)" % label,
       pg.evaluate("window.KorElem.state().qi") == 1 and
       pg.eval_on_selector_all(".el-choice .el-cnum", "e=>e.map(x=>x.innerText)") == ["①", "②", "③", "④", "⑤"] and
       pg.eval_on_selector_all(".el-choice", "e=>e.length") == 5)
    pg.click(".el-choice >> nth=3")
    pg.wait_for_timeout(300)
    ok("[%s] 객관식 클릭 즉시 채점 → 정답(④ 용기) · 초록 표시 · 해설" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True and
       "ok" in pg.get_attribute(".el-choice >> nth=3", "class") and "정답이에요" in pg.inner_text(".el-fb"))
    shot(pg, shot_prefix + "11-mc-done")

    # 6-1 5단원 그림 문항 (16번 · 포스터 1장)
    si, qi = pg.evaluate(IDX_JS, ["6-1", 5, "s10", "16"])
    pg.evaluate("([s,q])=>KorElem.openSet('6-1',5,s,q,'main')", [si, qi])
    pg.wait_for_timeout(1000)
    im = pg.eval_on_selector_all(".el-imgs img", "e=>e.map(x=>[x.naturalWidth,x.complete,x.getAttribute('src')])")
    ok("[%s] 6-1 5단원 16번 — 그림(포스터) 1장 로드" % label,
       len(im) == 1 and im[0][0] > 500 and im[0][1] and "assets/elem/6_1_56_poster_p4.png" in im[0][2], im)
    ok("[%s] 가로 넘침 없음(그림 문항 6-1 5)" % label, not overflow(pg, vw))
    shot(pg, shot_prefix + "12-img-6-1-5")

    # ○× (6-1 1단원 08번) · 기호(13번) · 복수 정답(05번) · 서술형(65번)
    si, qi = pg.evaluate(IDX_JS, ["6-1", 1, "s06", "08"])
    pg.evaluate("([s,q])=>KorElem.openSet('6-1',1,s,q,'main')", [si, qi])
    pg.wait_for_timeout(300)
    ok("[%s] ○× 문항 — 항목 3줄 · ○/× 단추 6개" % label,
       pg.eval_on_selector_all(".el-oxrow", "e=>e.length") == 3 and pg.eval_on_selector_all(".el-oxbtn", "e=>e.length") == 6)
    # 정답 (1)× (2)○ (3)× — × 버튼(nth=1) · ○ 버튼(nth=0) · × 버튼(nth=1)
    pg.click(".el-oxrow >> nth=0 >> .el-oxbtn >> nth=1"); pg.wait_for_timeout(120)
    ok("[%s] ○× 두 항목만 골랐을 때는 아직 채점 전(ask)" % label,
       pg.evaluate("window.KorElem.state().phase") == "ask" and pg.eval_on_selector_all(".el-oxbtn.on", "e=>e.length") == 1)
    pg.click(".el-oxrow >> nth=1 >> .el-oxbtn >> nth=0"); pg.wait_for_timeout(120)
    pg.click(".el-oxrow >> nth=2 >> .el-oxbtn >> nth=1"); pg.wait_for_timeout(250)
    ok("[%s] ○× 세 항목을 다 고르면 자동 채점 → 정답(3줄 모두 ok) · 정답 표시" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True and
       pg.eval_on_selector_all(".el-oxrow.ok", "e=>e.length") == 3 and "(1) × (2) ○ (3) ×" in pg.inner_text(".el-ansbox"))
    shot(pg, shot_prefix + "13-ox-done")

    si, qi = pg.evaluate(IDX_JS, ["6-1", 1, "s09", "13"])
    pg.evaluate("([s,q])=>KorElem.openSet('6-1',1,s,q,'main')", [si, qi])
    pg.wait_for_timeout(300)
    syms = pg.eval_on_selector_all(".el-sym", "e=>e.map(x=>x.innerText)")
    ok("[%s] 기호 문항 — ㉠~㉤ 기호 단추로 답을 넣는다" % label, syms[:5] == ["㉠", "㉡", "㉢", "㉣", "㉤"], syms)
    pg.click(".el-sym >> nth=0"); pg.wait_for_timeout(100)
    pg.click(".el-sym >> nth=1"); pg.wait_for_timeout(100)
    ok("[%s] 기호 단추 클릭 → 입력칸에 ‘㉠, ㉡’" % label, pg.input_value("#elInp") == "㉠, ㉡", pg.input_value("#elInp"))
    pg.click("#elSubmit"); pg.wait_for_timeout(300)
    ok("[%s] 기호 정답 자동 채점 → 정답" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True)
    shot(pg, shot_prefix + "14-order-done")

    si, qi = pg.evaluate(IDX_JS, ["6-1", 1, "s03", "05"])
    pg.evaluate("([s,q])=>KorElem.openSet('6-1',1,s,q,'main')", [si, qi])
    pg.wait_for_timeout(300)
    ok("[%s] 복수 정답 객관식 — 눌러도 바로 채점하지 않고 [제출] 로" % label,
       pg.evaluate("window.KorElem.state().phase") == "ask" and pg.is_visible("#elSubmit"))
    pg.click(".el-choice >> nth=1"); pg.wait_for_timeout(120)
    pg.click(".el-choice >> nth=4"); pg.wait_for_timeout(120)
    ok("[%s] 두 선지 눌림(on 2개) · 아직 ask" % label,
       pg.eval_on_selector_all(".el-choice.on", "e=>e.length") == 2 and pg.evaluate("window.KorElem.state().phase") == "ask")
    pg.click("#elSubmit"); pg.wait_for_timeout(300)
    ok("[%s] 복수 정답 [제출] → 정답(②, ⑤)" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True and
       pg.eval_on_selector_all(".el-choice.ok", "e=>e.length") == 2)
    shot(pg, shot_prefix + "15-multi-done")

    si, qi = pg.evaluate(IDX_JS, ["6-1", 1, "s28", "65"])
    pg.evaluate("([s,q])=>KorElem.openSet('6-1',1,s,q,'main')", [si, qi])
    pg.wait_for_timeout(300)
    ok("[%s] 서술형 — 긴 입력칸(textarea) + [제출]" % label, pg.query_selector("textarea#elInp") is not None)
    pg.fill("#elInp", "인물이 추구하는 가치를 파악할 수 있다.")
    pg.click("#elSubmit"); pg.wait_for_timeout(300)
    ok("[%s] 서술형 [제출] → 예시 답안 비교 · [맞았어요][틀렸어요]" % label,
       pg.evaluate("window.KorElem.state().phase") == "check" and "예시 답안" in pg.inner_text(".el-fb"))
    pg.click("#elSelfOk"); pg.wait_for_timeout(300)
    ok("[%s] [맞았어요] → 정답 처리 · 해설" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True and "해설" in pg.inner_text(".el-fb"))

    # 기록 저장
    rec = pg.evaluate("JSON.parse(localStorage.getItem('kor.elem.v1')||'{}')")
    ok("[%s] localStorage 'kor.elem.v1' 에 기록(rec: 다시 맞히면 1로 갱신)과 마지막 자리(last) 저장" % label,
       bool(rec.get("rec")) and "6-1-12|s01|01|m" in rec.get("rec", {}) and rec["rec"]["6-1-12|s01|01|m"] == 1 and
       rec["rec"].get("6-1-12|s01|01|t") == 1 and "6-2-56|S001|01|m" in rec["rec"] and
       rec["rec"].get("6-2-56|S001|01|m") == 1 and bool(rec.get("last")), list(rec.get("rec", {}))[:4])

    # 뒤로 가기 → 단원 → 목록 → 홈
    pg.click("#elBack"); pg.wait_for_timeout(300)
    ok("[%s] 뒤로 → 단원 목록 · 진행률(진행 N / 99문항)" % label,
       pg.evaluate("window.KorElem.state().view") == "unit" and "진행 " in pg.inner_text(".el-prog"))
    pg.click("#elBack"); pg.wait_for_timeout(300)
    ok("[%s] 뒤로 → 학기 목록 · 단원 카드 진행 %%" % label,
       pg.evaluate("window.KorElem.state().view") == "list" and
       any("%" in x for x in pg.eval_on_selector_all("#elBody .el-go", "e=>e.map(x=>x.innerText)")))
    pg.click("#elBack"); pg.wait_for_timeout(400)
    ok("[%s] 뒤로 → 홈 복귀" % label, pg.evaluate("window.KorApp.state().view") == "home" and pg.is_visible("#homeView"))


def full_render_check(pg):
    """전수 렌더 — 원문 1,300 + 쌍둥이 1,300 = 2,600 문제를 실제 화면 코드로 모두 그려 본다."""
    print("\n===== 전수 렌더 (원문 1,300 + 쌍둥이 1,300) =====")
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(1800)
    pg.click('#courseGrid [data-cat="workbook"]')
    pg.wait_for_timeout(300)
    pg.click('#courseGrid [data-elem="6"]')
    pg.wait_for_selector("#elBody .el-ucard", timeout=8000)
    res = pg.evaluate("""() => {
      const D = window.KOR_ELEM_6; let n = 0, bad = [];
      for (const sem of ['6-1', '6-2']) for (let u = 1; u <= 6; u++) {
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
    }""")
    ok("전수 렌더 2,600개(원문 1,300 + 쌍둥이 1,300) — 예외·빈 화면 0", res["n"] == 2600 and not res["bad"], res)
    # 그림 44장 HTTP 200 · image/png
    st = pg.evaluate("""async () => {
      const names = Object.keys(window.KOR_ELEM_6.books.reduce((m, b) => { b.sets.forEach(s => s.qs.forEach(q => (q.images || []).forEach(im => m[im] = 1))); return m; }, {}));
      const out = [];
      for (const nm of names) { const r = await fetch('assets/elem/' + encodeURIComponent(nm)); out.push([nm, r.status, r.headers.get('content-type') || '']); }
      return out;
    }""")
    ok("그림 44장 실요청 200 · image/png (44/44)", len(st) == 44 and all(x[1] == 200 and "image/png" in x[2] for x in st),
       [x for x in st if x[1] != 200 or "image/png" not in x[2]][:3])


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

print("\n=== 초등국어캐츠 6학년 실브라우저 검증 : %s ===" % ("전부 통과" if not fails else "실패 %d" % len(fails)))
if fails:
    print(" - " + "\n - ".join(fails))
raise SystemExit(0 if not fails else 1)

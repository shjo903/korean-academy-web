# -*- coding: utf-8 -*-
"""390×844 실브라우저 검증 — 홈·학습(근거 터치)·게임 6종·끝판왕·허브 미리보기.

실행(이 환경의 Chromium 공용 라이브러리 필요):
  cd /workspace/work/korean-academy-web.new
  LD_LIBRARY_PATH=/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs \
    TMPDIR=. python3 tests/test_ui_mobile.py
"""
import functools
import http.server
import os
import socketserver
import sys
import threading
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
WS = os.path.normpath(os.path.join(APP, "..", ".."))
SHOTS = os.path.join(WS, "downloads")
PORT = 8807
CHROME = "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome"

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    with socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP)) as s:
        s.serve_forever()


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=serve, daemon=True).start()
time.sleep(0.5)

BASE = "http://127.0.0.1:%d/" % PORT
errors = []

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 "
                                   "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    pg.on("console", lambda m: errors.append("console:" + m.type + ":" + m.text) if m.type == "error" else None)

    # ---------------- A. 홈 ----------------
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(1600)
    ok("A1 데모 홈 진입", pg.evaluate("window.KorApp.state().view") == "home", pg.evaluate("window.KorApp.state().view"))
    ok("A2 가로 넘침 없음(390)", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))
    ok("A3 초·중·고 탭 3개", len(pg.query_selector_all("#subjectTabs .stab")) == 3,
       [n.inner_text() for n in pg.query_selector_all("#subjectTabs .stab")])
    ok("A4 제목 국어끝판왕", "국어끝판왕" in pg.inner_text("#homeTitle"))
    ok("A5 단원 카드 2개(초등)", len(pg.query_selector_all("#unitList [data-open]")) == 2,
       len(pg.query_selector_all("#unitList [data-open]")))
    pg.screenshot(path=os.path.join(SHOTS, "국어끝판왕-홈.png"))
    pg.screenshot(path="/workspace/scratch/ui-home.png")

    # ---------------- B. 학습 — 훅 → 지문·근거 터치 ----------------
    pg.eval_on_selector_all("#unitList [data-open]", "els=>els[0].click()")
    pg.wait_for_timeout(700)
    ok("B1 학습 화면", pg.evaluate("window.KorApp.state().view") == "lesson")
    ok("B2 학생 선택 잠금", pg.evaluate("window.KorApp.state().listLocked") is True)
    ok("B3 단계 레일 5칸", len(pg.query_selector_all("#stepRail .s")) == 5, len(pg.query_selector_all("#stepRail .s")))
    pg.click('[data-act="hook"][data-v="1"]')
    pg.wait_for_timeout(500)
    pg.click('[data-act="next"]')
    pg.wait_for_timeout(600)
    ok("B4 1차 지문·개념 화면", "근거 터치" in pg.inner_text("#lessonBody"))

    sents = pg.query_selector_all(".ev-sent")
    ok("B5 근거 문장 4개", len(sents) == 4, len(sents))
    sents[0].click()
    pg.wait_for_timeout(400)
    ok("B6 오답 근거 → 1:1 비교 카드", bool(pg.query_selector(".ev-cmp")), pg.inner_text(".ev-fb")[:60] if pg.query_selector(".ev-fb") else "none")
    ok("B7 달라진 말 빨간 강조", bool(pg.query_selector(".ev-diff")))
    pg.eval_on_selector(".ev-retry", "n=>n.click()")
    pg.wait_for_timeout(300)
    pg.query_selector_all(".ev-sent")[2].click()
    pg.wait_for_timeout(400)
    ok("B8 정답 근거 → 정확해요", "정확해요" in pg.inner_text("#lessonBody"))
    ok("B9 가로 넘침 없음(학습)", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))
    pg.screenshot(path=os.path.join(SHOTS, "국어끝판왕-학습.png"))
    pg.screenshot(path="/workspace/scratch/ui-lesson.png")

    # ---------------- C. 🙋 선생님 호출 2468 ----------------
    pg.click("#teacherBtn2")
    pg.wait_for_timeout(400)
    ok("C1 호출 모달 열림", pg.is_visible("#teacherModal"))
    pg.fill("#teacherPw", "2468")
    pg.click("#teacherOk")
    pg.wait_for_timeout(1200)
    ok("C2 2468 인증으로 모달 닫힘", not pg.is_visible("#teacherModal"))
    toast = pg.inner_text("#toast") if pg.query_selector("#toast") else ""
    ok("C3 열림 안내", "열" in toast, toast)

    # ---------------- D. 게임 6종 + 👑 끝판왕 ----------------
    pg.click('#lessonView [data-home="1"]')
    pg.wait_for_timeout(500)
    pg.eval_on_selector_all("#unitList [data-game]", "els=>els[0].click()")
    pg.wait_for_timeout(600)
    ok("D1 게임 메뉴", pg.evaluate("window.KorApp.state().view") == "game")
    cards = pg.query_selector_all(".gm-card")
    ok("D2 게임 카드 6개", len(cards) == 6, [c.get_attribute("data-game") for c in cards])
    ok("D3 끝판왕 카드", bool(pg.query_selector("[data-finale]")))
    ok("D4 가로 넘침 없음(게임)", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))
    pg.screenshot(path=os.path.join(SHOTS, "국어끝판왕-게임.png"))
    pg.screenshot(path="/workspace/scratch/ui-game.png")

    # 짝맞추기 — 카드 선택과 짝 맞추기
    pg.click('.gm-card[data-game="match"]')
    pg.wait_for_timeout(700)
    tiles = pg.query_selector_all("[data-mm]")
    ok("D5 짝맞추기 타일 8(4쌍)", len(tiles) == 8, len(tiles))
    pairs = pg.evaluate("""()=>{var u=window.KOR_UNITS['ele-vocab'];var m={};u.pairs.slice(0,8).forEach(p=>{m[p.a]=p.b;m[p.b]=p.a;});return m;}""")
    if tiles:
        tiles[0].click(); pg.wait_for_timeout(250)
        ok("D6 첫 카드 선택", pg.eval_on_selector_all("[data-mm]", "els=>els.filter(e=>e.classList.contains('pick')).length") == 1)
    pg.click("#gameBack")
    pg.wait_for_timeout(400)

    # 카드 뒤집기 — 20초 미리보기
    pg.click('.gm-card[data-game="memory"]')
    pg.wait_for_timeout(600)
    body = pg.inner_text("#gameBody")
    ok("D7 카드 뒤집기 20초 미리보기", ("20" in body and ("외우" in body or "미리" in body)), body[:80])
    pg.click("#gameBack"); pg.wait_for_timeout(300)

    # 코카 간식 먹기 / 틱택토
    pg.click('.gm-card[data-game="hangman"]'); pg.wait_for_timeout(500)
    ok("D8 코카 간식 화면", "간식" in pg.inner_text("#gameBody"))
    pg.click("#gameBack"); pg.wait_for_timeout(300)
    pg.click('.gm-card[data-game="tictactoe"]'); pg.wait_for_timeout(500)
    ok("D9 틱택토 화면", len(pg.query_selector_all(".ttt-cell")) == 9, len(pg.query_selector_all(".ttt-cell")))
    pg.click("#gameBack"); pg.wait_for_timeout(300)

    # 👑 국어 끝판왕 — 첫 스테이지 시작
    pg.click("[data-finale]")
    pg.wait_for_timeout(900)
    ok("D10 끝판왕 시작(점수 칩 표시)", pg.is_visible("#gameScore"))
    ok("D11 끝판왕 가로 넘침 없음", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))

    # ---------------- E. 원장 허브 미리보기 ?hub=admin ----------------
    pg.goto(BASE + "?hub=admin", wait_until="load")
    pg.wait_for_timeout(1200)
    ok("E1 ?hub=admin 미리보기 홈", pg.evaluate("window.KorApp.state().view") == "home", pg.evaluate("window.KorApp.state()"))
    ok("E2 미리보기 칩", pg.evaluate("(function(){var n=document.getElementById('previewChip');return !!n && !n.hidden;})()"))
    ok("E3 미리보기 저장 안 함 배지", "미리보기" in pg.inner_text("#demoBanner"))
    pg.goto(BASE + "?hub=vice", wait_until="load")
    pg.wait_for_timeout(1000)
    ok("E4 ?hub=vice 미리보기 홈", pg.evaluate("window.KorApp.state().view") == "home")

    # ---------------- F. 선생님 화면 ----------------
    pg.goto(BASE + "admin.html", wait_until="load")
    pg.wait_for_timeout(900)
    ok("F1 선생님 화면 제목", "국어끝판왕" in pg.inner_text("body")[:400])
    ok("F2 선생님 로그인 칸", bool(pg.query_selector("#staffId") or pg.query_selector("#loginId")))

    ok("G 콘솔 오류 없음", not errors, errors[:5])
    b.close()

print("\n실패 %d" % len(fails))
sys.exit(1 if fails else 0)

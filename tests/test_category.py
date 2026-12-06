# -*- coding: utf-8 -*-
"""🗂️ 홈 교재 카테고리 칩 (2026-12-07 원장님 #34307) — 390×844 실브라우저

"과목마다 작업량이 많아지니 카테고리를 좀 여러개로 나누고 터치터치로 복잡하지는 않게"

· 학년군 탭(초·중·고) 아래 한 줄에 교재 칩: [전체 10] [공통 단원 2] [비상(박현숙) 2-1 8]
· 처음 들어오면 학생 학년이 맞는 교과서 묶음부터 — 중2면 비상(박현숙) 2-1 8단원.
· 칩 한 번 + 단원 카드 한 번 = 두 번 터치로 학습 진입. 안으로 파고드는 단계가 아니다.
· 교재가 하나뿐인 학년군(초등·고등)에는 칩 줄을 만들지 않는다.

실행:  python3 tests/test_category.py
"""
import functools
import http.server
import os
import socketserver
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
WS = os.path.normpath(os.path.join(APP, "..", ".."))
SHOTS = os.path.join(WS, "downloads", "category-simplify")
PORT = 8816
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
BASE = "http://127.0.0.1:%d/" % PORT

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=lambda: socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP)).serve_forever(),
                 daemon=True).start()
time.sleep(0.4)

from playwright.sync_api import sync_playwright  # noqa: E402

errors = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 "
                                   "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

    def cards():
        return len(pg.query_selector_all("#unitList [data-open]"))

    def chips():
        return pg.eval_on_selector_all("#procBar [data-proc]", "e=>e.map(x=>x.querySelector('.nm').textContent.trim()+' '+x.querySelector('b').textContent.trim())")

    def pick(key):
        pg.evaluate("""(k)=>{var n=Array.from(document.querySelectorAll('#procBar [data-proc]')).find(b=>b.getAttribute('data-proc')===k); if(n)n.click();}""", key)
        pg.wait_for_timeout(400)

    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(1800)
    ok("1 데모 홈 진입", pg.evaluate("window.KorApp.state().view") == "home", pg.evaluate("window.KorApp.state().view"))

    pg.click("#subjectTabs [data-sub='mid']")
    pg.wait_for_timeout(500)
    ok("2 중등 교재 칩 3개", chips() == ["전체 10", "공통 단원 2", "비상(박현숙) 2-1 8"], chips())
    ok("3 기본 선택 = 학생 학년 교과서(중2 → 비상 2-1)", "비상(박현숙) 2-1" in pg.inner_text("#procBar .procchip.on"),
       pg.inner_text("#procBar .procchip.on"))
    ok("4 처음부터 10장이 아니라 8장", cards() == 8, cards())
    ok("5 홈 높이 < 2,000px (10장이면 2,133px)", pg.evaluate("document.documentElement.scrollHeight") < 2000,
       pg.evaluate("document.documentElement.scrollHeight"))
    pg.screenshot(path=os.path.join(SHOTS, "korean-home-mid-chips.png"), full_page=True)

    pick("공통")
    ok("6 공통 단원 → 2장", cards() == 2, cards())
    pick("all")
    ok("7 전체 → 10장", cards() == 10, cards())
    ok("8 전체에서는 교재 머리 2개", len(pg.query_selector_all("#unitList .unit-group")) == 2,
       [n.inner_text() for n in pg.query_selector_all("#unitList .unit-group")])

    pick("비상(박현숙) 2-1")
    ok("9 칩을 고르면 교재 머리는 사라진다", len(pg.query_selector_all("#unitList .unit-group")) == 0)
    pg.eval_on_selector_all("#unitList [data-open]", "e=>e[0].click()")
    pg.wait_for_timeout(700)
    ok("10 칩 한 번 + 카드 한 번 = 학습 진입", pg.evaluate("window.KorApp.state().view") == "lesson",
       pg.inner_text("#lessonTitle"))
    pg.evaluate("window.KorApp.home && window.KorApp.home()")
    pg.wait_for_timeout(600)
    ok("11 홈으로 돌아와도 고른 칩 그대로", "비상(박현숙) 2-1" in pg.inner_text("#procBar .procchip.on"),
       pg.inner_text("#procBar .procchip.on") if pg.query_selector("#procBar .procchip.on") else "없음")

    pg.click("#subjectTabs [data-sub='ele']")
    pg.wait_for_timeout(400)
    ok("12 초등은 칩 줄을 숨긴다", pg.eval_on_selector("#procBar", "e=>e.hidden") is True and cards() == 2, cards())
    pg.click("#subjectTabs [data-sub='hig']")
    pg.wait_for_timeout(400)
    ok("13 고등도 칩 줄을 숨긴다", pg.eval_on_selector("#procBar", "e=>e.hidden") is True and cards() == 2, cards())
    ok("14 가로 넘침 없음", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))
    ok("15 콘솔 오류 없음", not errors, errors[:3])
    b.close()

print("\n=== 국어끝판왕 교재 카테고리 : %d/%d 통과 ===" % (15 - len(fails), 15))
sys.exit(0 if not fails else 1)

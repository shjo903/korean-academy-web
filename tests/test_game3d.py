# -*- coding: utf-8 -*-
"""게임 화면 3D 파스텔 스킨 검증 (2026-12-16 원장님 #86175 · #86180)

- assets/game3d.css · js/gamefx.js 가 실제로 붙어 입체(두꺼운 아래 판·광택)가 계산되는지
- 정답 순간 파티클·점수 팝업·점수 칩 튐이 실제로 뜨는지
- 결과 화면에서 축하(색종이 + 리본)가 뜨는지
- 줄어든 움직임(prefers-reduced-motion)에서는 연출을 하지 않는지
- 콘솔 오류가 없는지

실행(이 환경의 Chromium 공용 라이브러리 필요):
  LD_LIBRARY_PATH=/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs \
    TMPDIR=. python3 tests/test_game3d.py
"""
import functools
import http.server
import os
import sys
import threading
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


srv = Server(("127.0.0.1", 0), functools.partial(Q, directory=APP))
PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
time.sleep(0.3)
BASE = "http://127.0.0.1:%d/" % PORT

# 게임 시계를 12배 빨리 돌려 결과 화면까지 금방 본다(검사용)
FAST = """
(function(){var si=window.setInterval;window.setInterval=function(fn,ms){return si(fn,Math.max(6,(ms||0)/12));};})();
"""

errors = []


def shadow_count(pg, sel):
    return pg.evaluate(
        "(s=>{var e=document.querySelector(s); if(!e) return -1;"
        "var b=getComputedStyle(e).boxShadow||''; if(!b||b==='none') return 0;"
        "return b.split(/,(?![^(]*\\))/).length;})('%s')" % sel)


def open_game(pg, game):
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(1300)
    pg.eval_on_selector_all("#unitList [data-game]", "els=>els[0].click()")
    pg.wait_for_timeout(600)
    pg.eval_on_selector_all('.gm-card[data-game="%s"]' % game, "els=>els[0] && els[0].click()")
    pg.wait_for_timeout(800)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 "
                                   "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)

    # ---------- A. 파일이 붙어 있는가 ----------
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(1200)
    ok("A1 game3d.css 로드", pg.evaluate(
        "[...document.styleSheets].some(s=>s.href && s.href.indexOf('game3d.css')>=0)"))
    ok("A2 gamefx.js 로드", pg.evaluate("!!(window.GameFX && window.GameFX.ok)"))
    ok("A3 게임 화면 파스텔 무대 배경", pg.evaluate(
        "getComputedStyle(document.querySelector('#gameView')).backgroundImage.indexOf('gradient')>=0"))
    ok("A4 학습 화면 배경은 그대로(게임 밖으로 새지 않음)", pg.evaluate(
        "getComputedStyle(document.querySelector('#lessonView')).backgroundImage==='none'"))

    # ---------- B. 게임 고르기 카드 3D ----------
    pg.eval_on_selector_all("#unitList [data-game]", "els=>els[0].click()")
    pg.wait_for_timeout(600)
    ok("B1 게임 카드 6개", pg.evaluate("document.querySelectorAll('.gm-card').length") == 6,
       pg.evaluate("document.querySelectorAll('.gm-card').length"))
    ok("B2 카드가 입체(그림자 2겹 이상)", shadow_count(pg, ".gm-card") >= 2, shadow_count(pg, ".gm-card"))
    ok("B3 PLAY 버튼이 입체", shadow_count(pg, ".gm-play") >= 2, shadow_count(pg, ".gm-play"))
    ok("B4 끝판왕 카드 입체", shadow_count(pg, ".gm-finale") >= 2, shadow_count(pg, ".gm-finale"))
    ok("B5 가로 넘침 없음(게임 메뉴)", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))

    # ---------- C. 짝짓기 — 타일 3D + 정답 연출 ----------
    open_game(pg, "match")
    ok("C1 타일이 입체", shadow_count(pg, ".mz-board .mm") >= 2, shadow_count(pg, ".mz-board .mm"))
    ok("C2 점수판이 입체", shadow_count(pg, ".game-top") >= 2)
    ok("C3 타이머가 LED 판", "gradient" in pg.evaluate(
        "getComputedStyle(document.querySelector('#gameView .gclock')).backgroundImage"))
    ok("C4 정답 전에는 파티클이 없다", pg.evaluate("window.GameFX.count()") == 0)
    ok("C5 가로 넘침 없음(짝짓기)", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))

    found = False
    for j in range(6):
        pg.eval_on_selector_all('[data-mm="a"]', "els=>els[0] && els[0].click()")
        pg.wait_for_timeout(140)
        n = pg.evaluate("document.querySelectorAll('[data-mm=\"b\"]').length")
        if j >= n:
            break
        pg.eval_on_selector_all('[data-mm="b"]', "els=>els[%d] && els[%d].click()" % (j, j))
        pg.wait_for_timeout(110)
        if pg.evaluate("document.querySelectorAll('.mm.on').length") >= 2:
            found = True
            break
        pg.wait_for_timeout(420)
    ok("C6 정답 짝을 맞혔다", found)
    ok("C7 정답 파티클이 떴다", pg.evaluate("window.GameFX.count()") > 0, pg.evaluate("window.GameFX.count()"))
    ok("C8 점수 팝업(+100)이 떴다", pg.evaluate(
        "[...document.querySelectorAll('.g3d-pop')].some(n=>n.textContent.indexOf('+100')>=0)"))
    ok("C9 점수 칩이 튄다(.bump)", pg.evaluate("document.querySelector('#gameScore').classList.contains('bump')"))

    # ---------- D. 결과 화면 축하 (게임 시계 12배속) ----------
    ctx.close()
    ctx3 = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    ctx3.add_init_script(FAST)
    pg3 = ctx3.new_page()
    pg3.on("pageerror", lambda e: errors.append("pageerror(fast): " + str(e)))
    open_game(pg3, "sprint")
    got, ribbon = False, False
    for _ in range(140):
        pg3.wait_for_timeout(200)
        if pg3.evaluate("!!document.querySelector('#gameBody > .card.pad.center')"):
            got = True
            pg3.wait_for_timeout(220)
            ribbon = pg3.evaluate("!!document.querySelector('.g3d-clear')")
            break
    ok("D1 결과 화면이 떴다", got)
    ok("D2 결과 화면에 축하 리본·색종이가 떴다", ribbon or pg3.evaluate("window.GameFX.count()") > 0,
       pg3.evaluate("window.GameFX.count()"))
    ctx3.close()

    # ---------- E. 줄어든 움직임 ----------
    ctx2 = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                         reduced_motion="reduce")
    pg2 = ctx2.new_page()
    pg2.on("pageerror", lambda e: errors.append("pageerror(reduced): " + str(e)))
    pg2.goto(BASE + "?demo=1", wait_until="load")
    pg2.wait_for_timeout(1300)
    pg2.evaluate("window.GameFX.mount()")
    pg2.evaluate("window.GameFX.ok(100, 3)")
    pg2.evaluate("window.GameFX.result(500, true)")
    pg2.wait_for_timeout(250)
    ok("E1 줄어든 움직임에서는 파티클 없음", pg2.evaluate("window.GameFX.count()") == 0,
       pg2.evaluate("window.GameFX.count()"))
    ok("E2 줄어든 움직임에서는 리본도 없음", pg2.evaluate("!document.querySelector('.g3d-clear')"))
    ctx2.close()

    ok("F 콘솔 오류 없음", len(errors) == 0, errors[:3])
    b.close()

print("\n실패 %d" % len(fails))
sys.exit(1 if fails else 0)

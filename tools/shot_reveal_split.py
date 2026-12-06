# -*- coding: utf-8 -*-
"""2026-12-06 사용자 지시 검증용 화면 캡처
   ① 개념 카드 지문이 사람 읽는 속도로 나오고, 글자가 다 나온 뒤 밑줄이 하나씩
   ② 1차 쪼개기는 선지 하나씩 · 시계는 한 곳만
   실행: cd work/korean-academy-web && LD_LIBRARY_PATH=... python3 tools/shot_reveal_split.py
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
OUT = os.path.join(WS, "downloads", "read-speed-fix")
os.makedirs(OUT, exist_ok=True)
PORT = 8823
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=lambda: socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP)).serve_forever(),
                 daemon=True).start()
time.sleep(0.4)
BASE = "http://127.0.0.1:%d/" % PORT

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra else ""))
    if not cond:
        fails.append(name)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 "
                                   "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    pg = ctx.new_page()

    # ---------- ① 개념 카드: 속도 + 밑줄 순서 ----------
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(1500)
    pg.evaluate("window.KorApp.openUnit('mid-grammar')")
    pg.wait_for_timeout(300)
    pg.evaluate("window.KorApp.previewJump('concept')")
    pg.wait_for_timeout(1100)
    pg.screenshot(path=os.path.join(OUT, "1-concept-text-going.png"))
    going = pg.evaluate("document.querySelectorAll('.concept-card .body .rv:not(.on)').length")
    unders = pg.evaluate("document.querySelectorAll('.concept-card .body .tw.u').length")
    ok("글자가 나오는 중", going > 0, "남은 낱말 %d" % going)
    ok("글자가 나오는 중에는 밑줄 없음", unders == 0, unders)

    pg.wait_for_function("document.querySelectorAll('.concept-card .body .rv:not(.on)').length === 0", timeout=60000)
    pg.wait_for_timeout(450)
    pg.screenshot(path=os.path.join(OUT, "2-underline-one-by-one.png"))
    mid = pg.evaluate("document.querySelectorAll('.concept-card .body .tw.u').length")
    tot = pg.evaluate("document.querySelectorAll('.concept-card .body .tw').length")
    ok("밑줄이 하나씩 그어진다", 0 < mid < tot, "%d / %d" % (mid, tot))
    pg.wait_for_timeout(2500)
    pg.screenshot(path=os.path.join(OUT, "3-underline-done.png"))
    end = pg.evaluate("document.querySelectorAll('.concept-card .body .tw.u').length")
    ok("마지막엔 모두 밑줄", end == tot, "%d / %d" % (end, tot))

    # ---------- ①-2 카드를 한 번 탭하면 즉시 완성 ----------
    pg.evaluate("window.KorApp.openUnit('ele-vocab')")
    pg.wait_for_timeout(200)
    pg.evaluate("window.KorApp.previewJump('concept')")
    pg.wait_for_timeout(500)
    pg.click(".concept-card .body")
    pg.wait_for_timeout(250)
    left = pg.evaluate("document.querySelectorAll('.concept-card .body .rv:not(.on)').length")
    u = pg.evaluate("document.querySelectorAll('.concept-card .body .tw.u').length")
    t = pg.evaluate("document.querySelectorAll('.concept-card .body .tw').length")
    ok("탭하면 글자·밑줄 즉시 완성", left == 0 and u == t and t > 0, "남은 %d, 밑줄 %d/%d" % (left, u, t))

    # ---------- ② 1차 쪼개기: 선지 하나씩 ----------
    pg.evaluate("window.KorApp.previewJump('mc')")
    pg.wait_for_timeout(300)
    pg.evaluate("(function(){var S=window.KorApp.engine().S(); S.mc.phase='split'; S.mc.split={}; window.KorApp.render();})()")
    pg.wait_for_timeout(300)
    one = pg.evaluate("document.querySelectorAll('.concept-card, .split-one').length")
    rows = pg.evaluate("document.querySelectorAll('.split-row').length")
    ones = pg.evaluate("document.querySelectorAll('.split-one').length")
    ok("선지는 한 번에 하나", ones == 1 and rows == 0, "one %d rows %d" % (ones, rows))
    ok("시계는 한 곳만", pg.evaluate("document.querySelectorAll('#qTimerChip').length === 0 && document.querySelectorAll('#qTimerTop').length === 1"))
    pg.screenshot(path=os.path.join(OUT, "4-split-one-statement.png"))

    # 첫 선지 정답 누르기 — 해설이 잠깐 보이고 다음 선지로
    full = pg.evaluate("""()=>{var c=window.KorApp.engine().current();
        return {n:(c.item.choices||[]).length, truth:window.KorApp.engine().splitTruth(c.item,0)};}""")
    pg.click('.split-one [data-act="split"][data-v="%d"]' % (1 if full["truth"] else 0))
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(OUT, "5-split-feedback.png"))
    ok("맞힌 선지 해설·다음 안내 표시", "맞혔어요" in pg.inner_text("#lessonBody"))
    pg.wait_for_timeout(1700)
    pg.screenshot(path=os.path.join(OUT, "6-split-next-statement.png"))
    step = pg.evaluate("document.querySelector('#lessonBody .split-step b') ? document.querySelector('#lessonBody .split-step b').textContent : ''")
    ok("자동으로 다음 선지", step.strip() == "2", step)
    pg.screenshot(path=os.path.join(OUT, "7-split-next-with-button.png"))

    # ---------- ③ 해설 화면도 자동 넘김 ----------
    pg.evaluate("window.KorApp.previewJump('blank')")
    pg.wait_for_timeout(300)
    pg.fill("#blankInput", "틀린답")
    pg.click('[data-act="blank-submit"]')
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(OUT, "8-explain-autonext.png"))
    ok("오답 해설에 자동 넘김", pg.evaluate("window.KorApp.autoPending() === true"))
    ok("자동 넘김 안내 문구", "다음으로 넘어갑니다" in pg.inner_text("#lessonBody"),
       pg.inner_text("#lessonBody")[-80:])
    pg.click('[data-act="auto-stop"]')
    pg.wait_for_timeout(200)
    ok("멈추면 자동 넘김 취소", pg.evaluate("window.KorApp.autoPending() === false"))

    # ---------- ④ 근거 문장 터치: 선지별 인라인 해설 + 2.5초 틈 ----------
    pg.evaluate("window.KorApp.openUnit('mid-grammar')")
    pg.wait_for_timeout(200)
    pg.evaluate("window.KorApp.previewJump('concept')")
    pg.wait_for_timeout(600)
    pg.evaluate("window.KorApp.render()")
    pg.wait_for_timeout(200)
    pg.evaluate("document.querySelectorAll('.ev-item .ev-sent')[0].click()")
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT, "9-evidence-inline.png"))
    ok("선지 바로 아래 설명", pg.evaluate("document.querySelectorAll('.ev-item .ev-inl').length === 1"))
    ok("2.5초 동안 새 선지 잠김", pg.evaluate("document.querySelectorAll('.ev-item .ev-sent:disabled').length > 0"))
    pg.evaluate("document.querySelectorAll('.ev-item .ev-sent')[1].click()")
    pg.wait_for_timeout(200)
    ok("다다닥 클릭은 무시", pg.evaluate("document.querySelectorAll('.ev-item .ev-inl').length === 1"))
    pg.wait_for_timeout(2600)
    ans = pg.evaluate("window.KorApp.engine().current().item.evidence.answer")
    pg.evaluate("document.querySelectorAll('.ev-item .ev-sent')[%d].click()" % ans)
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT, "10-evidence-answer.png"))
    ok("정답 선지 설명 + 나머지 안내", "나머지 선지들도 터치해서" in pg.inner_text("#lessonBody"))

    # ---------- ⑤ 숫자 빈칸은 숫자 보기만 ----------
    pg.evaluate("window.KorApp.previewJump('blank')")
    pg.wait_for_timeout(300)
    pg.evaluate("(function(){var e=window.KorApp.engine(), u=window.KOR_UNITS['mid-grammar'];"
                "var b=u.blanks.filter(function(x){return x.id==='mg-b02';})[0];"
                "var S=e.S(); S.blank.queue=[b.id]; S.blank.pos=0; S.blank.tries={}; window.KorApp.render();})()")
    pg.wait_for_timeout(300)
    bank = pg.evaluate("Array.prototype.map.call(document.querySelectorAll('.wordbank .wb-chip'),function(n){return n.textContent;})")
    ok("숫자 빈칸 보기가 숫자만", bool(bank) and all(__import__('re').match(r'^[\d.,]+\s*[가-힣]*$', b) for b in bank), bank)
    pg.screenshot(path=os.path.join(OUT, "11-numeric-bank.png"))

    b.close()

print("\n실패:", fails if fails else "없음")
sys.exit(1 if fails else 0)

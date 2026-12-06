# -*- coding: utf-8 -*-
"""▶️ 추천 유튜브 전체 화면 — 열기 · 인트로(start) · 끝(ENDED) 시 본창 복귀 (2026-12-06).

사용자 지시
  "추천유튜브 꽉찬 화면으로 해당 설명으로 넘어가게 처음 인트로는 건너뛰고
   강의 끝나면 바로 본창으로 복귀 (국과사역 마찬가지)"

검사
- [▶️] 버튼 → 화면 전체(390×844) 오버레이가 열리고 유튜브 주소가 enablejsapi·autoplay·playsinline을 갖는다
- unit.video.start(초)가 있으면 주소에 start=<초>가 붙는다(인트로 건너뛰기)
- 유튜브 API가 없으면 iframe 폴백으로도 전체 화면 재생
- ENDED(0) — API 상태든 postMessage든 — 오버레이가 즉시 닫혀 본창으로 돌아온다
- ✕ 본창으로 버튼으로도 닫힌다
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
PORT = 8894
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")

UNIT = os.environ.get("VIDEO_TEST_UNIT", "mid-bs-1-1")
QUERY_KEYS = os.environ.get("VIDEO_TEST_KEYS", 'window.KOR_UNITS')

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=lambda: socketserver.TCPServer(("127.0.0.1", PORT),
                                                       functools.partial(Q, directory=APP)).serve_forever(),
                 daemon=True).start()
time.sleep(0.5)

BASE = "http://127.0.0.1:%d/" % PORT

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("**/youtube.com/**", lambda route: route.abort())   # 실제 재생은 이 환경에서 막는다
    pg.route("**/ytimg.com/**", lambda route: route.abort())

    pg.goto(BASE + "?demo=1&unit=" + UNIT, wait_until="load")
    pg.wait_for_timeout(1600)
    ok("V1 학습 화면 진입", pg.evaluate("window.KorApp?window.KorApp.state().view:window.TamsaApp.state().view") == "lesson")

    # 인트로 건너뛰기 값 — 이 단원 영상에 start=35초를 넣어 둔다
    pg.evaluate("(u)=>{var U=window.KOR_UNITS||window.TAMSA_UNITS; if(U[u]&&U[u].video){U[u].video.start=35;}}", UNIT)
    pg.evaluate("(s)=>{var a=window.KorApp||window.TamsaApp; a.previewJump('concept');}", UNIT)
    pg.wait_for_timeout(600)

    # ① 열기
    btn = pg.query_selector('[data-act="video"]')
    ok("V2 ▶️ 추천 유튜브 버튼", btn is not None)
    btn.click()
    pg.wait_for_timeout(500)
    st = pg.evaluate("(window.KorApp||window.TamsaApp).video()")
    ok("V3 전체 화면 오버레이 열림", bool(st.get("open")) and pg.is_visible("#ytFull"), st)
    box = pg.evaluate("()=>{var r=document.getElementById('ytFull').getBoundingClientRect();return [Math.round(r.width),Math.round(r.height),r.top,r.left];}")
    ok("V4 화면을 꽉 채운다(390×844)", box[:2] == [390, 844] and box[2] == 0 and box[3] == 0, box)
    ok("V5 유튜브 주소에 자동재생·인라인·API", all(k in st.get("src", "") for k in ["youtube.com/embed", "autoplay=1", "playsinline=1", "enablejsapi=1"]), st.get("src"))
    ok("V6 인트로 건너뛰기 start=35", "start=35" in st.get("src", ""), st.get("src"))
    ok("V7 ✕ 본창으로 버튼", pg.is_visible("#ytClose"))

    # ② API가 없으면 iframe 폴백
    pg.wait_for_timeout(4600)
    ifr = pg.query_selector("#ytFrame iframe")
    ok("V8 API 없으면 iframe 폴백", ifr is not None and "youtube.com/embed" in (ifr.get_attribute("src") or ""),
       ifr.get_attribute("src") if ifr else "none")

    # ③ 끝(ENDED) → 본창 복귀
    pg.evaluate("(window.KorApp||window.TamsaApp).videoState(0)")
    pg.wait_for_timeout(300)
    closed = pg.evaluate("(window.KorApp||window.TamsaApp).video().open")
    ok("V9 ENDED → 오버레이 닫고 본창 복귀", closed is False and not pg.is_visible("#ytFull"), closed)
    ok("V9b 학습 본창 그대로", pg.evaluate("window.KorApp?window.KorApp.state().view:window.TamsaApp.state().view") == "lesson")

    # ④ postMessage 로 오는 playerState 0 도 잡는다
    btn.click(); pg.wait_for_timeout(600)
    ok("V10 다시 열린다", pg.evaluate("(window.KorApp||window.TamsaApp).video().open") is True)
    pg.evaluate("""()=>{
      var msg = JSON.stringify({event:'infoDelivery', info:{playerState:0}});
      window.dispatchEvent(new MessageEvent('message', {data: msg, origin:'https://www.youtube.com'}));
    }""")
    pg.wait_for_timeout(400)
    ok("V11 postMessage playerState 0 → 닫힘", pg.evaluate("(window.KorApp||window.TamsaApp).video().open") is False)

    # ⑤ ✕ 버튼
    btn.click(); pg.wait_for_timeout(600)
    pg.click("#ytClose"); pg.wait_for_timeout(300)
    ok("V12 ✕ 로 닫기", pg.evaluate("(window.KorApp||window.TamsaApp).video().open") is False)
    ok("V13 콘솔 오류 없음", not errs, errs[:2])
    b.close()

print("\n실패 %d" % len(fails))
sys.exit(1 if fails else 0)

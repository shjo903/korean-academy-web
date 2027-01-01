# -*- coding: utf-8 -*-
"""🧪 원장님 기기 — 외부인 체험 차단 · 자동로그인 · 체험모드 켜고 끄기 (2026-12-14 #73770)

원장님 지시:
  "체험하기는 아무나 들어갈 수 있나? → 그래 아무나 들어오면 안 되지 …
   난 자동로그인 유지로 폰에서는 어디나 자유롭게 체험모드가 되게 해줘"

이 테스트가 확인하는 것 (실서비스와 같은 '남의 주소'에서):
 1. 주소에 ?demo=1을 붙여도 원장님 기기가 아니면 로그인 화면 그대로(외부인 차단)
 2. 원장님 번호(010-8157-2002)로 열면 이 기기가 '원장님 기기'가 되고 체험모드로 들어간다
 3. 앱을 다시 열어도 로그인 없이 바로 들어온다(자동로그인 유지)
 4. 홈 위 [🧪 체험모드] 한 번으로 끄고, 로그인 화면에서 한 번으로 다시 켠다
 5. 원장님 기기에서는 ?demo=1이 열린다

실행:  python3 tests/test_director_trial.py
(LD_LIBRARY_PATH는 run_all.py가 붙여 준다 — 따로 실행할 때는 아래 LIBS 참고)
"""
import functools
import http.server
import os
import socketserver
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)

LIBS = "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs"
if os.path.isdir("/workspace/work/tamsa-mobile-check/libs"):
    os.environ["LD_LIBRARY_PATH"] = LIBS + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
    os.environ.setdefault("TMPDIR", APP)

from playwright.sync_api import sync_playwright  # noqa: E402

PORT = 8847
HOST = "academy.test"          # 실서비스처럼 '남의 주소' — localhost 예외를 받지 않는다
BASE = "http://%s:%d/" % (HOST, PORT)

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


PARENT_PORT = 8849
PARENT_HTML = (
    '<!doctype html><meta charset="utf-8"><title>hub</title>'
    '<iframe id="app" src="http://%s:%d/index.html?hub=admin" style="width:390px;height:800px"></iframe>' % (HOST, PORT)
)


class Parent(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        body = PARENT_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=lambda: socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP)).serve_forever(),
                 daemon=True).start()
threading.Thread(target=lambda: socketserver.TCPServer(("127.0.0.1", PARENT_PORT), Parent).serve_forever(),
                 daemon=True).start()
time.sleep(0.5)

errors = []

with sync_playwright() as p:
    b = p.chromium.launch(args=[
        "--host-resolver-rules=MAP %s 127.0.0.1, MAP evil.test 127.0.0.1" % HOST,
        "--no-proxy-server",
    ])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 "
                                   "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

    def state():
        return pg.evaluate("window.KorApp && window.KorApp.state ? window.KorApp.state().view : ''")

    def flag():
        return pg.evaluate("(function(){try{return localStorage.getItem('kor.dir.v1');}catch(e){return 'err';}})()")

    # ---------- 1. 외부인: ?demo=1 이 막힌다 ----------
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(1200)
    ok("1 남의 주소 ?demo=1 → 로그인 화면(외부인 차단)", state() == "login", state())
    ok("2 KOR_DEMO_PREVIEW 꺼짐", pg.evaluate("window.KOR_DEMO_PREVIEW") is False,
       pg.evaluate("window.KOR_DEMO_PREVIEW"))
    ok("3 원장님 기기 표시 없음", flag() in (None, ""), flag())

    pg.goto(BASE + "index.html?hub=admin", wait_until="load")
    pg.wait_for_timeout(1000)
    ok("4 남의 주소 ?hub=admin → 로그인 화면", state() == "login", state())

    # ---------- 2. 원장님 번호로 열기 ----------
    pg.goto(BASE, wait_until="load")
    pg.wait_for_timeout(900)
    ok("5 처음엔 로그인 화면", state() == "login", state())
    pg.click("#staffToggle")
    pg.wait_for_timeout(200)
    pg.fill("#staffPw", "010-8157-2002")
    pg.click("#staffOpen")
    pg.wait_for_timeout(1500)
    ok("6 원장님 번호 → 체험모드 홈", state() == "home", state())
    ok("7 원장님 기기 표시 남음", flag() == "1", flag())
    ok("8 체험모드 켜짐", pg.evaluate("window.KorApp.previewOn()") is True,
       pg.evaluate("window.KorApp.previewOn()"))
    ok("9 홈 위 체험모드 줄 보임", pg.evaluate("(function(){var n=document.getElementById('trialPill');return !!n && !n.hidden;})()"))
    ok("10 체험모드 줄 = 켜짐", "켜짐" in (pg.inner_text("#trialPill") or ""), pg.inner_text("#trialPill"))

    # ---------- 3. 다시 열어도 자동로그인 ----------
    pg.goto(BASE, wait_until="load")
    pg.wait_for_timeout(1500)
    ok("11 앱을 다시 열어도 로그인 없이 홈", state() == "home", state())
    ok("12 다시 열어도 체험모드", pg.evaluate("window.KorApp.previewOn()") is True)
    ok("13 원장님 기기에서 ?demo=1 열림",
       (pg.goto(BASE + "?demo=1", wait_until="load") or pg.wait_for_timeout(1400) or True) and state() == "home", state())

    # ---------- 4. 체험모드 끄고 다시 켜기 ----------
    pg.goto(BASE, wait_until="load")
    pg.wait_for_timeout(1400)
    pg.click("#trialPillBtn")
    try:   # 미리보기 끄기는 서버 로그아웃 응답을 기다린다 — 응답이 느리면 조금 더 기다린다 (2027-01-01)
        pg.wait_for_function("()=>window.KorApp.state().view==='login'", timeout=9000)
    except Exception:
        pass
    ok("14 [🧪 체험모드] 한 번 → 끄고 로그인 화면", state() == "login", state())
    ok("15 로그인 화면 [원장님 체험모드로 바로 열기] 보임",
       pg.evaluate("(function(){var n=document.getElementById('dirTrialBtn');return !!n && !n.hidden;})()"))
    pg.click("#dirTrialBtn")
    pg.wait_for_timeout(1500)
    ok("16 한 번 눌러 다시 체험모드", state() == "home" and pg.evaluate("window.KorApp.previewOn()") is True,
       state())

    # ---------- 5. 체험모드에서는 5초 보기 대기가 없다 ----------
    pg.evaluate("""()=>{
      var n = document.querySelector('#courseGrid [data-open]') || document.querySelector('#unitList [data-open]');
      if (n) n.click();
    }""")
    pg.wait_for_timeout(1500)
    ok("17 단원 진입", state() == "lesson", state())
    ok("18 5초 보기 가림 상자 없음(체험모드)", pg.query_selector("#holdSec") is None)

    ok("19 콘솔 오류 없음", not errors, errors[:2])

    # ---------- 6. 원장 통합 허브 iframe 안에서는 ?hub= 미리보기가 열리고, 새 기기(외부인)는 막힌다 ----------
    ctx2 = b.new_context(viewport={"width": 420, "height": 860})
    pg2 = ctx2.new_page()
    pg2.goto("http://localhost:%d/" % PARENT_PORT, wait_until="load")
    pg2.wait_for_timeout(2400)
    child = [f for f in pg2.frames if "index.html" in (f.url or "")]
    ok("20 허브 iframe 안 ?hub=admin 미리보기", bool(child) and child[0].evaluate("window.KorApp.state().view") == "home",
       child[0].evaluate("window.KorApp.state().view") if child else "no frame")
    ok("21 허브 iframe 은 체험모드(미리보기)", bool(child) and child[0].evaluate("window.KorApp.previewOn()") is True)

    ctx3 = b.new_context(viewport={"width": 420, "height": 860})
    pg3 = ctx3.new_page()
    pg3.goto("%s?demo=1" % BASE, wait_until="load")
    pg3.wait_for_timeout(900)
    ok("22 새 기기(외부인) ?demo=1 은 로그인 화면", pg3.evaluate("window.KorApp.state().view") == "login",
       pg3.evaluate("window.KorApp.state().view"))

    ctx4 = b.new_context(viewport={"width": 420, "height": 860})
    pg4 = ctx4.new_page()
    pg4.goto("http://evil.test:%d/" % PARENT_PORT, wait_until="load")
    pg4.wait_for_timeout(2000)
    bad = [f for f in pg4.frames if "index.html" in (f.url or "")]
    ok("23 남의 사이트 iframe ?hub=admin 은 막힌다", bool(bad) and bad[0].evaluate("window.KorApp.state().view") == "login",
       bad[0].evaluate("window.KorApp.state().view") if bad else "no frame")
    b.close()

print("\n=== 원장님 기기 · 체험 차단 : %d/%d 통과 ===" % (23 - len(fails), 23))
raise SystemExit(1 if fails else 0)

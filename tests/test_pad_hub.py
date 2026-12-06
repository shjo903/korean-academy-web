# -*- coding: utf-8 -*-
"""패드·허브 다리 검증 — 코카톡 패드(study.html)·원장 허브 iframe에서 열렸을 때의 신호.

부모 창을 http://127.0.0.1:8080 으로 열어(다리가 허용하는 로컬 주소) iframe에 앱을 넣고,
postMessage로 오가는 신호를 실제로 받아 본다. 실제 서버 로그인은 하지 않는다.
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
APP_PORT = 8810
PARENT_PORT = 8080
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


PARENT = """<!doctype html><meta charset="utf-8"><body style="margin:0">
<script>
window.__msgs = [];
window.addEventListener('message', function(e){ window.__msgs.push({data:e.data, origin:e.origin}); });
window.__post = function(obj, target){ document.getElementById('f').contentWindow.postMessage(obj, '*'); };
</script>
<iframe id="f" src="%s" style="width:390px;height:844px;border:0"></iframe>
</body>"""


class AppQ(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class ParentQ(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        src = ("http://127.0.0.1:%d/admin.html" % APP_PORT) if "admin" in self.path else self.server.iframe_src
        body = (PARENT % src).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve_app():
    with socketserver.TCPServer(("127.0.0.1", APP_PORT), functools.partial(AppQ, directory=APP)) as s:
        s.serve_forever()


def serve_parent(src):
    with socketserver.TCPServer(("127.0.0.1", PARENT_PORT), ParentQ) as s:
        s.iframe_src = src
        s.serve_forever()


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=serve_app, daemon=True).start()
threading.Thread(target=serve_parent, args=("http://127.0.0.1:%d/index.html?demo=1" % APP_PORT,), daemon=True).start()
time.sleep(0.6)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 420, "height": 900})
    pg = ctx.new_page()
    pg.goto("http://127.0.0.1:%d/" % PARENT_PORT, wait_until="load")
    pg.wait_for_timeout(2600)

    frame = pg.frame_locator("#f")
    ok("P1 패드 다리 객체", pg.frames[1].evaluate("!!window.KorPadBridge"))
    ok("P2 패드 수업 마침 함수", pg.frames[1].evaluate("!!(window.KorPadTarget && window.KorPadTarget.finish)"))
    msgs = pg.evaluate("window.__msgs")
    kinds = [m["data"].get("kokaPad") for m in msgs if isinstance(m.get("data"), dict)]
    ok("P3 패드에 hello/로그인 신호", any(k in ("hello", "logged-in", "filled") for k in kinds), kinds)

    # 패드가 로그인 정보를 보내면(이미 로그인된 상태) logged-in으로 응답
    pg.evaluate("window.__post({kokaPad:'auth', login:'minjun', pin:'1234', name:'김민준'})")
    pg.wait_for_timeout(1800)
    kinds = [m["data"].get("kokaPad") for m in pg.evaluate("window.__msgs") if isinstance(m.get("data"), dict)]
    ok("P4 패드 auth → logged-in 응답", "logged-in" in kinds, kinds)

    # 허브 다리 — 선생님 화면(admin.html)을 허브 iframe으로 (같은 부모 서버에 ?admin)
    pg2 = ctx.new_page()
    pg2.goto("http://127.0.0.1:%d/?admin" % PARENT_PORT, wait_until="load")
    pg2.wait_for_timeout(1800)
    msgs = pg2.evaluate("window.__msgs")
    hub = [m["data"].get("state") for m in msgs if isinstance(m.get("data"), dict) and m["data"].get("kokaHub") == "status"]
    ok("H1 허브에 상태 알림", bool(hub), hub)
    ok("H2 허브 로그인 필요 신호", "login-needed" in hub, hub)
    b.close()

print("\n실패 %d" % len(fails))
sys.exit(1 if fails else 0)

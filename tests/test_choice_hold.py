# -*- coding: utf-8 -*-
"""찍기 방지(보기 5초 가리기) + 풀이 읽기 시간 — 실브라우저 검증 (2026-12-09).

  LD_LIBRARY_PATH=/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs \
    TMPDIR=. python3 tests/test_choice_hold.py
"""
import functools
import http.server
import os
import socketserver
import threading
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
PORT = 8841
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")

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

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "?demo=1&unit=sci-matter", wait_until="load")
    pg.wait_for_timeout(1800)
    pg.evaluate("window.KOR_DEMO_PREVIEW = true")
    pg.evaluate("window.KOR_NO_EV_COOLDOWN = true")
    # 배정된 '지금 할 단원' 카드로 들어간다(잠금·배정을 우회하지 않는다)
    pg.evaluate("()=>{var b=document.querySelector('#unitList [data-open]:not([disabled])'); if(b) b.click();}")
    pg.wait_for_timeout(1200)
    pg.evaluate("()=>window.KorApp.previewJump('mc')")
    pg.wait_for_timeout(500)

    # 1) 진입 직후 — 보기가 없고 5초 카운트다운이 보인다
    ok("보기 가림 상자 표시", pg.evaluate("!!document.getElementById('holdBox')"))
    ok("진입 직후 보기 버튼 0개", pg.evaluate("document.querySelectorAll('#lessonBody [data-act=\"mc\"]').length") == 0)
    sec1 = pg.evaluate("(document.getElementById('holdSec')||{}).textContent")
    ok("카운트다운 숫자", str(sec1).isdigit(), sec1)
    pg.screenshot(path=os.path.join(APP, "screens", "hold_1_hidden.png"))

    pg.wait_for_timeout(1200)
    sec2 = pg.evaluate("(document.getElementById('holdSec')||{}).textContent")
    ok("1초 뒤 숫자가 줄어든다", str(sec2).isdigit() and int(sec2) < int(sec1), "%s→%s" % (sec1, sec2))

    # 2) 5초가 지나면 보기가 나타난다
    pg.wait_for_timeout(4500)
    n = pg.evaluate("document.querySelectorAll('#lessonBody [data-act=\"mc\"]').length")
    ok("5초 뒤 보기 노출(4~5개)", n >= 4, n)
    ok("가림 상자 사라짐", pg.evaluate("!document.getElementById('holdBox')"))
    pg.screenshot(path=os.path.join(APP, "screens", "hold_2_shown.png"))

    # 3) 다시 그려도(리렌더) 보기가 다시 가려지지 않는다
    pg.evaluate("window.KorApp.render()")
    pg.wait_for_timeout(200)
    ok("리렌더 후에도 보기 유지", pg.evaluate("document.querySelectorAll('#lessonBody [data-act=\"mc\"]').length") >= 4)

    # 4) 틀리면 해설 화면 → 닫을 때 풀이 읽기 시간이 기록된다
    pg.evaluate("""()=>{var it=window.KorApp.engine().current().item;
      window.KorApp.after({ok:false,feedback:{title:'핵심 해설',solution:true,why:it.sol||'',answer:'1'},event:null},'mc');}""")
    pg.wait_for_timeout(300)
    ok("해설 화면이 열림", pg.evaluate("document.getElementById('lessonBody').textContent.indexOf('핵심 해설')>=0"))
    pg.wait_for_timeout(2200)
    pg.evaluate("()=>window.KorApp.goNext()")
    pg.wait_for_timeout(400)
    log = pg.evaluate("()=>window.KorApp.explainLog()")
    ok("풀이 읽기 시간 기록(2초 전후)", bool(log) and 1 <= log[-1].get("sec", 0) <= 6, log)
    got = pg.evaluate("""()=>{try{var k=Object.keys(localStorage).filter(function(x){return x.indexOf('kor.explain.v1.')===0;});
      if(!k.length) return null; var d=JSON.parse(localStorage.getItem(k[0])); var days=d.days||{}; var ks=Object.keys(days);
      return ks.length? days[ks[ks.length-1]] : null;}catch(e){return 'err:'+e.message}}""")
    ok("오늘 기록에 초가 남음", isinstance(got, (int, float)) and got >= 1, got)

    ok("자바스크립트 오류 없음", not errs, errs[:3])
    b.close()

print("\n" + ("모두 통과" if not fails else "실패: " + ", ".join(fails)))
raise SystemExit(1 if fails else 0)

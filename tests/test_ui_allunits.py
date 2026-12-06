# -*- coding: utf-8 -*-
"""14단원 × 5단계 전수 모바일 넘침 검사 — 390×844에서 scrollWidth <= 390."""
import functools
import http.server
import socketserver
import sys
import threading
import time

from playwright.sync_api import sync_playwright

APP = "/workspace/work/korean-academy-web"
PORT = 8820
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
def serve():
    with socketserver.TCPServer(("127.0.0.1",PORT), functools.partial(Q,directory=APP)) as s: s.serve_forever()
socketserver.TCPServer.allow_reuse_address=True
threading.Thread(target=serve,daemon=True).start(); time.sleep(0.5)

units=["ele-vocab","ele-read","mid-grammar","mid-lit","hig-classic","hig-reading",
       "mid-bs-1-1","mid-bs-1-2","mid-bs-2-1","mid-bs-2-2","mid-bs-3-1","mid-bs-3-2","mid-bs-4-1","mid-bs-4-2"]
bad=[]
with sync_playwright() as p:
    import os as _os
    b=p.chromium.launch(executable_path=_os.environ.get("CHROME_BIN","/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome"))
    ctx=b.new_context(viewport={"width":390,"height":844},device_scale_factor=2,is_mobile=True,has_touch=True)
    pg=ctx.new_page()
    for uid in units:
        pg.goto("http://127.0.0.1:%d/?demo=1&unit=%s"%(PORT,uid), wait_until="load")
        pg.wait_for_timeout(1300)
        w=pg.evaluate("document.documentElement.scrollWidth")
        if w>390: bad.append((uid,"hook",w))
        # answer hook and walk concepts
        try:
            pg.click('[data-act="hook"][data-v="1"]'); pg.wait_for_timeout(300)
            pg.click('[data-act="next"]'); pg.wait_for_timeout(400)
        except Exception as e:
            pass
        for i in range(7):
            w=pg.evaluate("document.documentElement.scrollWidth")
            stage=pg.evaluate("window.KorApp.state().view")
            if w>390: bad.append((uid,"concept%d"%i,w))
            # 2026-12-06 — 근거 문장을 하나씩 다 터치해야 다음 카드로 넘어간다(2.5초 읽기 틈은 테스트에서 끈다)
            pg.evaluate("window.KOR_NO_EV_COOLDOWN = true")
            for _ in range(8):
                pg.evaluate("()=>{var n=document.querySelector('.ev-item .ev-sent:not(.ok):not(.no)'); if(n) n.click();}")
                pg.wait_for_timeout(120)
            nxt=pg.query_selector('[data-act="concept-next"]')
            if not nxt: break
            nxt.click(); pg.wait_for_timeout(350)
        # stages via demo jump (2026-12-06: 띠를 접어 두므로 앱 API로 바로 이동)
        for st in ["blank","ox","mc","essay"]:
            if not pg.evaluate("(s)=>window.KorApp.previewJump(s)", st): continue
            pg.wait_for_timeout(500)
            w=pg.evaluate("document.documentElement.scrollWidth")
            if w>390: bad.append((uid,st,w))
    print("BAD:", bad)
    print("PASS 14단원 전 단계 가로 넘침 없음" if not bad else "FAIL 넘침 %d곳" % len(bad))
    b.close()
sys.exit(1 if bad else 0)

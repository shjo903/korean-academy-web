# -*- coding: utf-8 -*-
"""실사이트(korean-academy-web.vercel.app) — 게임 문제가 그 단원 자료 안에서만 나오는지 검증 (2026-12-24)

원장님: "게임을 하면 배운(방금 학습한) 단원의 문제가 나와야 되는데 다른 단원의 게임 문제가 나온다.
        배운 단원의 문제들 안에서 게임 문제를 만들어야 된다."
스크린샷: /workspace/downloads/game-unit-source-20261224/korean/
실행: python3 tools/verify_game_unit_live_20261224.py
"""
import json
import os
import time
import urllib.request

os.environ["LD_LIBRARY_PATH"] = "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs"
from playwright.sync_api import sync_playwright

BASE = "https://korean-academy-web.vercel.app/"
OUT = "/workspace/downloads/game-unit-source-20261224/korean"
os.makedirs(OUT, exist_ok=True)
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")


def fetch(path):
    req = urllib.request.Request(BASE + path, headers={"Cache-Control": "no-cache", "User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=25).read().decode("utf-8")


html = fetch("index.html?x=%d" % int(time.time()))
print("index games.js?v=20261224ud:", "js/games.js?v=20261224ud" in html, "| student.js?v=20261224ud:", "js/student.js?v=20261224ud" in html)
g = fetch("js/games.js?v=20261224ud")
print("games.js — 인접 단원·보충 제거:", ("인접 단원" not in g) and ("tttAdjacentUnits" not in g) and ("보충" not in g))

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, args=["--disable-dev-shm-usage", "--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(1800)
    info = pg.evaluate("""(function(){
      var u=KOR_UNITS['hig-reading']; var g=KorGames.tictactoe(u);
      var own=[]; KorGames.tttItems(u,{},own,'');
      var m={}; own.forEach(function(q){m[KorUtil.norm(q.a)]=1;});
      return {n:g.state.quizzes.length, bad:g.state.quizzes.filter(function(q){return !m[KorUtil.norm(q.a)];}).map(function(q){return q.a;}),
              q:g.state.quizzes.map(function(q){return q.q+' => '+q.a;})};
    })()""")
    print("틱택토 hig-reading 문항 9:", info["n"] == 9, "| 그 단원 밖 정답:", info["bad"], "|", info["q"][:3])
    pg.evaluate("window.KorApp.openGameMenu(window.KOR_UNITS['hig-reading'])")
    pg.wait_for_timeout(600)
    pg.screenshot(path=os.path.join(OUT, "live-01-game-menu-hig-reading.png"))
    pg.evaluate("document.querySelector('#gameBody [data-game=\"tictactoe\"]').click()")
    pg.wait_for_timeout(700)
    pg.evaluate("var c=document.querySelector('#gameBody [data-ttc], #gameBody .ttt-cell'); if(c) c.click();")
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(OUT, "live-02-tictactoe-quiz-hig-reading.png"))
    print("틱택토 화면에 '보충' 표시 없음:", "보충" not in pg.inner_text("#gameBody"))
    print("오류:", errs[:3])
    b.close()

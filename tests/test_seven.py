# -*- coding: utf-8 -*-
"""국어끝판왕 — 세븐 파스텔 UI 실브라우저 검증 (2026-12-15)

원장님 확정 5대 규격을 1024(태블릿)·390(폰) 두 화면에서 확인한다.
  1) 좌우 끝까지(가운데 액자 없음)        2) 파스텔 9색(data-tone) — 한 화면 한 톤
  3) 지문 왼쪽 6px 강조선 + 큰 글씨 + 마침표 줄바꿈
  4) 로그인 인트로(코카) + PIN 칸을 누를 때만 숫자판
  5) 채점 뒤 선지 번호 뱃지 + 색연필 동그라미/별표 + 화면 맨 위로

실행:  LD_LIBRARY_PATH=... TMPDIR=. python3 tests/test_seven.py
그림은 downloads/seven-pastel-korean/ 에 남긴다.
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
SHOTS = os.path.join(WS, "downloads", "seven-pastel-korean")
PORT = 8811
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
UNIT = "ele-vocab"

os.makedirs(SHOTS, exist_ok=True)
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
time.sleep(0.5)
BASE = "http://127.0.0.1:%d/" % PORT

errors = []


def shot(pg, name):
    pg.screenshot(path=os.path.join(SHOTS, name + ".png"))


def run(pg, label, vw, vh):
    print("\n===== %s (%dx%d) =====" % (label, vw, vh))
    # ---------------- 1. 로그인 = 파스텔 인트로 카드 ----------------
    pg.goto(BASE, wait_until="load")
    pg.wait_for_timeout(900)
    ok("[%s] 로그인 화면" % label, pg.evaluate("window.KorApp.state().view") == "login")
    ok("[%s] 금빛 로고 그림" % label, bool(pg.query_selector("#loginView .sev-hero .sev-hero-logo")))
    # 2026-12-16 원장님 #85089 — 인트로는 둥근 라운드 대신 각진 사각(영어끝판왕 커밋 2d57076과 같은 톤)
    ok("[%s] 인트로 카드 각진 사각(4px 이하)" % label,
       pg.evaluate("parseFloat(getComputedStyle(document.querySelector('.login-card')).borderRadius)") <= 4,
       pg.evaluate("getComputedStyle(document.querySelector('.login-card')).borderRadius"))
    ok("[%s] 인트로 입력칸도 각진 사각(4px 이하)" % label,
       pg.evaluate("parseFloat(getComputedStyle(document.querySelector('.login-card .input')).borderRadius)") <= 4,
       pg.evaluate("getComputedStyle(document.querySelector('.login-card .input')).borderRadius"))
    ok("[%s] 로그인 카드 파스텔 테두리 (2027-01-01 현재 디자인 2px)" % label,
       pg.evaluate("getComputedStyle(document.querySelector('.login-card')).borderTopWidth") in ("2px",),
       pg.evaluate("getComputedStyle(document.querySelector('.login-card')).borderTopWidth"))
    ok("[%s] 숫자판은 평소 감춰 둠" % label, not pg.is_visible("#pinPad"))
    pg.fill("#loginId", "minjun")
    pg.click("#pinDots")
    pg.wait_for_timeout(250)
    ok("[%s] PIN 칸을 누르면 숫자판이 올라온다" % label, pg.is_visible("#pinPad"))
    shot(pg, "01-login-keypad-%s" % label)
    for d in "1234":
        pg.click('#pinPad .key[data-k="%s"]' % d)
    pg.wait_for_timeout(400)
    try:
        pg.wait_for_function("""()=>{var e=document.getElementById('loginErr');
            return !document.getElementById('loginBtn').disabled || (e && e.textContent.trim()) ||
              ['home','lesson'].indexOf(window.KorApp.state().view)>=0;}""", timeout=4000)
    except Exception:
        pass
    pg.wait_for_timeout(200)
    ok("[%s] 4자리를 채우면 로그인을 시도한다(버튼 열림·시도 흔적)" % label,
       pg.evaluate("!document.getElementById('loginBtn').disabled") or
       pg.evaluate("window.KorApp.state().view") in ("home", "lesson") or
       bool(pg.evaluate("document.getElementById('loginErr').textContent")),
       pg.evaluate("document.getElementById('loginErr').textContent"))
    ok("[%s] 잘못된 PIN이면 숫자판은 그대로 열려 있다" % label, pg.is_visible("#pinPad"))
    # ---------------- 2. 홈 = 한 줄 카드, 9색 순환 ----------------
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(2200)
    ok("[%s] 체험모드 홈 진입" % label, pg.evaluate("window.KorApp.state().view") == "home",
       pg.evaluate("window.KorApp.state()"))
    ok("[%s] 홈 화면 톤(data-tone)" % label, bool(pg.get_attribute("#homeView", "data-tone")),
       pg.get_attribute("#homeView", "data-tone"))
    ok("[%s] 가로 넘침 없음(홈)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))
    ok("[%s] 홈 큰 타일 파스텔 테두리 (2027-01-01 현재 디자인 2px)" % label,
       pg.evaluate("getComputedStyle(document.querySelector('#courseGrid .mrow')).borderTopWidth") in ("2px",),
       pg.evaluate("getComputedStyle(document.querySelector('#courseGrid .mrow')).borderTopWidth"))
    tones = pg.evaluate("""()=>Array.from(document.querySelectorAll('#courseGrid .mrow.cg-big')).slice(0,3)
        .map(n=>[getComputedStyle(n).getPropertyValue('--tc-bg').trim(),
                 getComputedStyle(n).getPropertyValue('--tc-line').trim()])""")
    ok("[%s] 큰 타일이 파스텔 톤을 돌려 쓴다" % label, len(tones) >= 2 and tones[0] != tones[1] and all(x[0] for x in tones), tones)
    ok("[%s] 좌우 끝까지(액자 1080 없음)" % label,
       pg.evaluate("getComputedStyle(document.querySelector('.shell')).maxWidth") in ("none", ""),
       pg.evaluate("getComputedStyle(document.querySelector('.shell')).maxWidth"))
    shot(pg, "02-home-%s" % label)

    # ---------------- 3. 학습 1차 지문 = 왼쪽 6px 강조선 + 큰 글씨 ----------------
    pg.goto(BASE + "?demo=1&unit=" + UNIT, wait_until="load")
    pg.wait_for_timeout(1800)
    ok("[%s] 단원 진입" % label, pg.evaluate("window.KorApp.state().view") == "lesson",
       pg.evaluate("window.KorApp.state()"))
    pg.evaluate("window.KorApp.previewJump('concept')")
    pg.wait_for_timeout(500)
    # 글자가 하나씩 나타나는 연출은 본문을 한 번 눌러 바로 완성한다(그림 확인용)
    pg.evaluate("document.querySelector('.concept-card .body').click()")
    pg.wait_for_timeout(700)
    body = pg.query_selector(".concept-card .body")
    ok("[%s] 지문 카드 있음" % label, bool(body))
    if body:
        cs = pg.evaluate("""()=>{var b=document.querySelector('.concept-card .body'),s=getComputedStyle(b);
            return {lw:s.borderLeftWidth, lc:s.borderLeftColor, bg:s.backgroundColor, fs:s.fontSize};}""")
        ok("[%s] 지문 왼쪽 6px 세로 강조선" % label, cs["lw"] == "6px", cs)
        ok("[%s] 지문 연한 파스텔 바탕" % label, cs["bg"] not in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)"), cs["bg"])
        need = 18.0 if vw <= 480 else 20.5
        ok("[%s] 지문 글씨 큼직하게(%.1fpx+)" % (label, need), float(cs["fs"].replace("px", "")) >= need, cs["fs"])
    ok("[%s] 마침표 뒤 줄바꿈" % label,
       pg.evaluate("(document.querySelector('.concept-card .body').innerHTML.match(/<br>/g)||[]).length") >= 1,
       pg.evaluate("document.querySelector('.concept-card .body').innerHTML.slice(0,160)"))
    tone = pg.get_attribute("#lessonView", "data-tone")
    ok("[%s] 학습 화면 톤(카드마다 9색)" % label, bool(tone), tone)
    ok("[%s] 가로 넘침 없음(지문)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))
    shot(pg, "03-concept-%s" % label)

    # ---------------- 3-1. 학습 머리 = [← 목록] 제목 ····· 타이머 · ⋯ 하나 ----------------
    top = pg.evaluate("""()=>{var t=document.querySelector('#lessonView > .top');
        var tag=t.querySelector('.tags');
        var vis=[].slice.call(t.querySelectorAll('button, .chip, .sync, .qtimer-top'))
          .filter(n=>n.offsetParent!==null).map(n=>n.id||n.className);
        return {h:t.getBoundingClientRect().height, tags:tag.getBoundingClientRect().height,
                vis:vis, more:!!document.getElementById('lessonMoreBtn'),
                title:(document.getElementById('lessonTitle').textContent||'').length};}""")
    ok("[%s] 학습 머리에 [← 목록]·제목·⋯ 만 보인다" % label,
       top["more"] and top["title"] > 0 and len(top["vis"]) <= 4, top)
    ok("[%s] 학습 머리는 한 줄(높이 84px 이하)" % label, top["h"] <= 84, top["h"])
    ok("[%s] 질문·신고는 ⋯ 서랍 안(지금은 숨김)" % label,
       not pg.is_visible("#askBtn") and not pg.is_visible("#reportBtn") and not pg.is_visible("#fsBtn"))
    pg.click("#lessonMoreBtn")
    pg.wait_for_timeout(260)
    rows = pg.evaluate("""()=>{var s=document.getElementById('lessonMoreSheet');
        return {open:!s.hidden, rows:[].slice.call(s.querySelectorAll('.mactrow')).filter(n=>n.offsetParent!==null).length,
                ids:['askBtn','reportBtn','teacherBtn2','helpBtn2','fsBtn'].filter(i=>{var n=document.getElementById(i);return n&&n.offsetParent!==null;})};}""")
    ok("[%s] ⋯ 서랍에 기존 기능 6줄이 그대로" % label, rows["open"] and rows["rows"] >= 6 and len(rows["ids"]) == 5, rows)
    shot(pg, "03b-more-sheet-%s" % label)
    pg.click("#lessonMoreClose")
    pg.wait_for_timeout(200)
    ok("[%s] 서랍을 닫으면 다시 접힌다" % label, not pg.is_visible("#lessonMoreSheet"))
    ok("[%s] 서랍 뒤에도 가로 넘침 없음" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))
    # 2차 빈칸 — 단원 제목 칩·타이머를 반복하지 않고 답칸·확인이 나란히
    pg.evaluate("window.KorApp.previewJump('blank')")
    pg.wait_for_timeout(600)
    bq = pg.evaluate("""()=>{var q=document.querySelector('.qhead');
        var inp=document.getElementById('blankInput'), btn=document.querySelector('[data-act=\"blank-submit\"]');
        if(!q||!inp||!btn) return null;
        var a=inp.getBoundingClientRect(), b=btn.getBoundingClientRect();
        return {chips:q.querySelectorAll('.chip').length, overlap:Math.round(a.right-b.left)};}""")
    ok("[%s] 빈칸 문제 위에 단원 제목 칩 반복 없음" % label, bq and bq["chips"] == 0, bq)
    ok("[%s] 답칸과 확인 버튼이 겹치지 않는다" % label, bq and bq["overlap"] <= 2, bq)

    # 5지선다 = 번호 숨김 → 채점 뒤 번호·동그라미/별표 ----------------
    pg.evaluate("window.KorApp.previewJump('mc')")
    pg.wait_for_timeout(6100)      # 찍기 방지 5초 가림 뒤 보기가 열린다
    ok("[%s] 5지선다 화면" % label, pg.evaluate("document.querySelectorAll('#lessonBody .choice').length") >= 3,
       pg.evaluate("document.querySelectorAll('#lessonBody .choice').length"))
    ok("[%s] 풀 때는 선지 번호가 보이지 않는다" % label,
       pg.evaluate("getComputedStyle(document.querySelector('#lessonBody .choice .num')).color") in ("rgba(0, 0, 0, 0)", "transparent"),
       pg.evaluate("getComputedStyle(document.querySelector('#lessonBody .choice .num')).color"))
    shot(pg, "04-mc-ask-%s" % label)
    pg.evaluate("window.scrollTo(0, 400)")
    ans_i = pg.evaluate("()=>{var it=window.KorApp.engine().current().item; return it?Number(it.answerIndex):0;}")
    pg.evaluate("(i)=>document.querySelectorAll('#lessonBody .choice')[i].click()", ans_i)
    pg.wait_for_timeout(150)
    # 자동 넘김을 멈춰 채점 표시를 그대로 두고 본다
    pg.evaluate("var b=document.querySelector('.autonext [data-act=\"auto-stop\"]'); if(b) b.click();")
    pg.wait_for_timeout(700)
    graded = pg.evaluate("document.querySelectorAll('#lessonBody .choice-grid.graded').length")
    ok("[%s] 채점하면 선지 번호 뱃지가 나온다" % label, graded >= 1, graded)
    num_col = pg.evaluate("getComputedStyle(document.querySelector('#lessonBody .choice .num')).color")
    ok("[%s] 번호 색이 보인다" % label, num_col not in ("rgba(0, 0, 0, 0)", "transparent"), num_col)
    mark = pg.evaluate("""()=>{var c=document.querySelector('#lessonBody .pencil-mark.show'),
        s=document.querySelector('#lessonBody .star-mark.show');
        return {circle:!!c, star:!!s, w:c?getComputedStyle(c).width:'', h:c?getComputedStyle(c).height:''};}""")
    ok("[%s] 채점 표시(색연필 동그라미 또는 별표)" % label, mark["circle"] or mark["star"], mark)
    if mark["circle"]:
        cw = float(mark["w"].replace("px", "") or 0)
        ch = float(mark["h"].replace("px", "") or 0)
        ok("[%s] 동그라미는 1:1 손그림(최대 240×240)" % label,
           150 <= cw <= 245 and ch > 0 and 0.95 <= (cw / ch) <= 1.05, mark)
        img = pg.evaluate("""()=>{var i=document.querySelector('#lessonBody .pencil-mark img');
            return i?{src:i.getAttribute('src'), ok:i.complete && i.naturalWidth>0}:null;}""")
        ok("[%s] 동그라미 그림 = red_pencil_circle.png 로드됨" % label,
           bool(img and img["src"] == "assets/red_pencil_circle.png" and img["ok"]), img)
    ok("[%s] 채점하면 화면 맨 위로" % label, pg.evaluate("window.scrollY") <= 4, pg.evaluate("window.scrollY"))
    shot(pg, "05-mc-graded-%s" % label)

    # 오답 → 별표
    pg.evaluate("window.KorApp.previewJump('mc')")
    pg.wait_for_timeout(6100)
    wrong = pg.evaluate("""()=>{var it=window.KorApp.engine().current().item; return it?it.answerIndex:-1;}""")
    idx = 0 if wrong != 0 else 1
    pg.evaluate("(i)=>document.querySelectorAll('#lessonBody .choice')[i].click()", idx)
    pg.wait_for_timeout(160)
    pg.evaluate("var b=document.querySelector('.autonext [data-act=\"auto-stop\"]'); if(b) b.click();")
    pg.wait_for_timeout(700)
    star = pg.evaluate("!!document.querySelector('#lessonBody .star-mark.show')")
    if star:
        sw = float(pg.evaluate("parseFloat(getComputedStyle(document.querySelector('#lessonBody .star-mark')).width)") or 0)
        ok("[%s] 별표는 정사각(최대 210)" % label, 140 <= sw <= 225, sw)
        simg = pg.evaluate("""()=>{var i=document.querySelector('#lessonBody .star-mark img');
            return i?{src:i.getAttribute('src'), ok:i.complete && i.naturalWidth>0}:null;}""")
        ok("[%s] 별표 그림 = red_pencil_star.png 로드됨" % label,
           bool(simg and simg["src"] == "assets/red_pencil_star.png" and simg["ok"]), simg)
    ok("[%s] 오답이면 색연필 별표" % label, star, pg.evaluate("document.querySelector('#lessonBody').innerHTML.slice(0,120)"))
    shot(pg, "06-mc-wrong-%s" % label)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    for label, vw, vh in (("tab", 1024, 768), ("phone", 390, 844)):
        ctx = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2,
                            is_mobile=(vw < 500), has_touch=(vw < 500))
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

        def _on_console(m):
            if m.type != "error":
                return
            if "AudioContext encountered an error" in (m.text or ""):
                return
            errors.append("console:" + m.text)
        pg.on("console", _on_console)
        run(pg, label, vw, vh)
        ctx.close()
    ok("콘솔·페이지 오류 없음", not errors, errors[:4])
    b.close()

print("\n실패 %d" % len(fails))
sys.exit(1 if fails else 0)

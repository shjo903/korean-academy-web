# -*- coding: utf-8 -*-
"""국어끝판왕 빈칸넣기 [본문 보기] · 보기 수 유지 · 오답 3회 자동 본문 다시보기 (2026-12-11)

원장님 지시
  · "수학과 영어는 빈칸넣기 하다가 모르는 게 있으면 본문보기를 선택해서 확인할 수 있음.
     단, 본문보기 선택하면 빈칸문제 리셋됨" → "국과사도 그렇게 가도 되겠네 단 단원이 너무 짧으면 안됨"
  · "빈칸넣기 보기가 하나씩 빠지던데 그러니까 나중에는 읽어보지도 않고 선택하네
     선택하면 다른 보기가 추가되어 전체수가 유지되면 어떨까?"
  · "빈칸넣기 오답이 여러번이면 그때는 자동으로 본문 다시보기"

검사 (390×844 실브라우저)
  A) 1차 개념카드 지그재그 구멍
     · [👀 본문 보기] 버튼 · 누르면 지문이 통째로(□ 0개) · 구멍은 0번부터 다시
     · [구멍 다시 풀기]로 돌아오면 보기 타일 10글자
     · 글자를 놓아도 보기 타일 수가 줄지 않는다(사용한 자리에 예비 글자가 채워진다)
     · 오답 3회 → 스스로 본문 보기로 넘어가고 구멍은 0번부터
  B) 2차 빈칸
     · [👀 본문 보기] 버튼 · 누르면 단원 본문 카드가 펼쳐지고 빈칸은 0번부터
     · 오답 3회 → 스스로 본문 보기로 넘어가고 처음부터
"""
import functools
import http.server
import os
import socket
import socketserver
import sys
import threading
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
_s = socket.socket()
_s.bind(("127.0.0.1", 0))
PORT = _s.getsockname()[1]
_s.close()
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
fails = []

SEL_PEEK = """!!document.querySelector('[data-act="cloze-peek"]')"""
SEL_BACK = """!!document.querySelector('[data-act="cloze-back"]')"""
SEL_BLANK_PEEK = """!!document.querySelector('[data-act="blank-peek"]')"""
SEL_BLANK_BACK = """!!document.querySelector('[data-act="blank-back"]')"""


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra != "" and not cond else ""))
    if not cond:
        fails.append(name)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class S(socketserver.ThreadingTCPServer):
    allow_reuse_address = True


def serve():
    with S(("127.0.0.1", PORT), functools.partial(Q, directory=APP)) as s:
        s.serve_forever()


threading.Thread(target=serve, daemon=True).start()
time.sleep(0.6)

JS_HELPERS = """
window.__wrongActive = function () {
  var z = window.KorApp.cloze();
  if (!z || z.done) return false;
  var no = z.active, guard = 0;
  while (guard++ < 20) {
    z = window.KorApp.cloze();
    if (!z || z.done) return true;
    var b = z.blanks[no];
    if (!b || b.state !== 'todo') return true;
    var k = b.chars.indexOf('');
    if (k < 0) return true;
    var want = b.letters.charAt(k), pick = -1;
    for (var t = 0; t < b.tiles.length; t++) if (b.tiles[t] !== want) { pick = t; break; }
    if (pick < 0) return false;
    window.KorApp.clozePlace(pick, null);
  }
  return true;
};
window.__wrongBlank = function () {
  var eng = window.KorApp.engine();
  var r = eng.answerBlank('없는답!');
  window.KorApp.after(r, 'blank');
  /* 오답 3회로 본문 보기가 열렸으면 다음 빈칸으로 넘기지 않는다(처음부터) */
  if (!document.querySelector('[data-act="blank-back"]')) { eng.nextBlank(); window.KorApp.render(); }
  return true;
};
window.__clozeState = function () {
  var z = window.KorApp.cloze();
  if (!z) return null;
  return { qi: z.qi, round: z.round, wrong: z.wrong,
           todo: z.blanks.filter(function (x) { return x.state === 'todo' && x.chars.join('') === ''; }).length,
           n: z.blanks.length };
};
window.__blankState = function () {
  var s = window.KorApp.engine().S();
  return { pos: s.blank.pos, wrong: s.blank.wrong, passed: s.blank.passed };
};
"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("http://127.0.0.1:%d/?demo=1&unit=mid-grammar" % PORT, wait_until="load")
    pg.wait_for_timeout(2200)
    pg.evaluate("window.KOR_DEMO_PREVIEW = true")
    pg.evaluate("window.KOR_NO_EV_COOLDOWN = true")
    pg.evaluate(JS_HELPERS)

    # ---------------- A. 지그재그 구멍 ----------------
    pg.evaluate("()=>window.KorApp.previewJump('concept')")
    pg.wait_for_timeout(400)
    pg.click('[data-act="concept-next"]')
    pg.wait_for_function("document.querySelectorAll('.cb-group').length > 0", timeout=40000)
    pg.wait_for_timeout(300)

    ok("A1 구멍 화면에 [👀 본문 보기] 버튼이 있다", pg.evaluate(SEL_PEEK))
    tiles0 = pg.evaluate("document.querySelectorAll('.cb-tile').length")
    ok("A2 처음 보기 타일 10글자 이상", tiles0 >= 10, tiles0)

    letter = pg.evaluate("""(function(){var z=window.KorApp.cloze();var b=z.blanks[z.active];return b.letters.charAt(0);})()""")
    pg.evaluate("""(ch) => { const t=[...document.querySelectorAll('.cb-tile')].find(n=>n.textContent===ch); if(t) t.click(); }""", letter)
    pg.wait_for_timeout(300)
    ok("A3 글자를 놓아도 보기 수가 그대로다",
       pg.evaluate("document.querySelectorAll('.cb-tile').length") == tiles0
       and pg.evaluate("document.querySelectorAll('.cb-tile[disabled]').length") == 0,
       pg.evaluate("document.querySelectorAll('.cb-tile').length"))

    pg.click('[data-act="cloze-peek"]')
    pg.wait_for_timeout(500)
    ok("A4 본문 보기 — 구멍(□)이 하나도 없다(지문 전체)",
       pg.evaluate("document.querySelectorAll('.cb-cell').length") == 0,
       pg.evaluate("document.querySelectorAll('.cb-cell').length"))
    ok("A5 본문 보기 — 안내 문구와 [구멍 다시 풀기] 버튼",
       pg.evaluate(SEL_BACK) and "본문 전체" in (pg.evaluate("""(document.querySelector('.cb-hint')||{}).textContent""") or ""))
    z = pg.evaluate("window.__clozeState()")
    ok("A6 본문 보기 — 구멍은 처음(0번)부터 다시", z["qi"] == 0 and z["round"] == 1 and z["todo"] == z["n"], z)
    pg.screenshot(path="/workspace/downloads/kor-blankpeek-open.png")

    pg.click('[data-act="cloze-back"]')
    pg.wait_for_timeout(400)
    ok("A7 [구멍 다시 풀기]를 누르면 구멍 화면으로 돌아온다",
       pg.evaluate("document.querySelectorAll('.cb-group').length") == 1
       and pg.evaluate("document.querySelectorAll('.cb-cell.filled').length") == 0)
    ok("A8 돌아오면 보기 타일도 10글자", pg.evaluate("document.querySelectorAll('.cb-tile').length") == tiles0)

    pg.evaluate("window.__wrongActive()")
    pg.wait_for_timeout(300)
    pg.evaluate("window.__wrongActive()")
    pg.wait_for_timeout(300)
    w2 = pg.evaluate("window.__clozeState()")
    ok("A9 오답 2회까지는 구멍 화면 그대로", w2 and w2["wrong"] == 2 and pg.evaluate(SEL_PEEK), w2)
    pg.evaluate("window.__wrongActive()")
    pg.wait_for_timeout(600)
    ok("A10 오답 3회 — 스스로 본문 보기로 넘어간다",
       pg.evaluate("document.querySelectorAll('.cb-cell').length") == 0 and pg.evaluate(SEL_BACK),
       pg.evaluate("document.querySelectorAll('.cb-cell').length"))
    ok("A11 오답 3회 — 안내 문구",
       "본문을 다시 읽고" in (pg.evaluate("""(document.getElementById('toast')||{}).textContent""") or ""),
       pg.evaluate("""(document.getElementById('toast')||{}).textContent"""))
    z2 = pg.evaluate("window.__clozeState()")
    ok("A12 오답 3회 — 구멍은 처음(0번)부터, 오답 수 초기화",
       z2 and z2["qi"] == 0 and z2["wrong"] == 0 and z2["round"] == 1, z2)
    pg.screenshot(path="/workspace/downloads/kor-blankpeek-auto.png")

    # ---------------- B. 2차 빈칸 ----------------
    pg.evaluate("()=>window.KorApp.previewJump('blank')")
    pg.wait_for_timeout(500)
    ok("B1 2차 빈칸 화면",
       pg.evaluate("""!!document.getElementById('blankInput') || !!document.querySelector('[data-act="blank-pick"]')"""))
    ok("B2 2차 빈칸에도 [👀 본문 보기] 버튼이 있다", pg.evaluate(SEL_BLANK_PEEK))
    pg.click('[data-act="blank-peek"]')
    pg.wait_for_timeout(500)
    ok("B3 2차 빈칸 본문 보기 — 단원 본문 카드가 펼쳐진다",
       pg.evaluate("document.querySelectorAll('.peek-card').length") >= 1,
       pg.evaluate("document.querySelectorAll('.peek-card').length"))
    st = pg.evaluate("window.__blankState()")
    ok("B4 2차 빈칸 본문 보기 — 빈칸은 처음(0번)부터",
       st["pos"] == 0 and st["wrong"] == 0 and st["passed"] == 0, st)
    ok("B5 2차 빈칸 본문 보기 — [빈칸 다시 풀기] 버튼", pg.evaluate(SEL_BLANK_BACK))
    pg.screenshot(path="/workspace/downloads/kor-blankpeek-blankstage.png")
    pg.click('[data-act="blank-back"]')
    pg.wait_for_timeout(400)
    ok("B6 [빈칸 다시 풀기]를 누르면 1번 빈칸부터",
       pg.evaluate("""(function(){var s=window.KorApp.engine().S();return s.blank.pos===0 && !!window.KorApp.engine().current().item;})()"""))

    for i in range(3):
        pg.evaluate("window.__wrongBlank()")
        pg.wait_for_timeout(250)
        if pg.evaluate(SEL_BLANK_BACK):
            break
    ok("B7 2차 빈칸 오답 3회 — 스스로 본문 보기로 넘어간다", pg.evaluate(SEL_BLANK_BACK))
    st2 = pg.evaluate("window.__blankState()")
    ok("B8 2차 빈칸 오답 3회 — 처음(0번)부터 다시", st2["pos"] == 0 and st2["wrong"] == 0, st2)
    ok("B9 2차 빈칸 오답 3회 — 안내 문구",
       "본문을 다시 읽고" in (pg.evaluate("""(document.getElementById('toast')||{}).textContent""") or ""),
       pg.evaluate("""(document.getElementById('toast')||{}).textContent"""))

    ok("Z 페이지 오류 없음", not errs, errs[:2])
    b.close()

print("\n=== 국어 빈칸넣기 본문 보기 : %s ===" % ("모두 통과" if not fails else "실패 " + ", ".join(fails)))
sys.exit(0 if not fails else 1)

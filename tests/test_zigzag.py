# -*- coding: utf-8 -*-
"""📖 국어끝판왕 지그재그 구멍 + 🎯 근거 문장 터치 (2026-12-06 사용자 지시)

사용자 지시: "국어도 구멍 지그재그 하고 타과목은 한문제 근거터치 안될까?"

검사
- 데이터: 14단원 모든 개념카드의 지문에서 구멍(빈칸) 후보가 나온다
  · 개념어 2~8글자, 같은 말이 두 번 나오지 않는다, 모두 지문 안에 실제로 있다
  · 출제 순서가 지그재그다 — 문단(줄)이 첫째 → 끝째 → 둘째 → 끝앞 … 로 오간다
- 화면(390×844 실브라우저):
  · 지문이 다 나타나면 잠시 뒤 지그재그 구멍이 자동으로 시작된다(한 번에 한 자리만 □)
  · 10글자 타일을 누르면 칸이 차고, 구멍을 다 채우면 🎯 근거 문장 터치가 이어진다
  · 근거 문장을 전부 터치해야 [다음 카드]가 열린다(선지 바로 아래 해설 · 2.5초 틈)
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


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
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
time.sleep(0.7)


def goto(pg, path):
    """가끔 브라우저가 첫 항해를 스스로 끊는다(ERR_ABORTED) — 한 번 더 시도한다"""
    last = None
    for _ in range(4):
        try:
            pg.goto("http://127.0.0.1:%d/%s" % (PORT, path), wait_until="load", timeout=25000)
            return
        except Exception as e:      # noqa: BLE001
            last = e
            time.sleep(1)
    raise SystemExit("페이지를 열지 못했습니다: " + path + " — " + str(last)[:200])

UNITS = ["ele-vocab", "ele-read", "mid-grammar", "mid-lit", "hig-classic", "hig-reading",
         "mid-bs-1-1", "mid-bs-1-2", "mid-bs-2-1", "mid-bs-2-2", "mid-bs-3-1", "mid-bs-3-2",
         "mid-bs-4-1", "mid-bs-4-2"]

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    goto(pg, "?demo=1")
    pg.wait_for_timeout(2000)

    # ---------------- A. 데이터 — 14단원 모든 개념카드 ----------------
    data = pg.evaluate("""(units) => {
      const out = [];
      for (const uid of units) {
        const u = window.KOR_UNITS[uid];
        (u.concepts || []).forEach((c, i) => {
          const t = window.KorApp.clozeTargetsFor(uid, i) || [];
          out.push({uid, i, h: c.h, b: c.b, n: (c.terms || []).length, t,
                    terms: (c.terms || []).map(x => x.t)});
        });
      }
      return out;
    }""", UNITS)
    ok("A1 14단원 개념카드 전수", len(data) >= 70, len(data))
    bad_empty = [d["uid"] + "#" + str(d["i"]) for d in data if not d["t"]]
    ok("A2 모든 카드 지문에 구멍 후보가 있다", not bad_empty, bad_empty[:5])
    bad_len, bad_dup, bad_missing, bad_span = [], [], [], []
    for d in data:
        seen = {}
        spans = set()
        for t in d["t"]:
            # 2~8글자 — 단, ‘되’·‘돼’처럼 그 카드의 개념어인 한 글자는 예외로 뚫는다
            short_ok = len(t["letters"]) == 1 and t["term"] in d["terms"]
            if not (2 <= len(t["letters"]) <= 8) and not short_ok:
                bad_len.append(d["uid"] + ":" + t["term"])
            # 2026-12-07 — 같은 말은 두 번까지(자리를 달리해) 뚫는다
            seen[t["letters"]] = seen.get(t["letters"], 0) + 1
            if seen[t["letters"]] > 2:
                bad_dup.append(d["uid"] + ":" + t["term"])
            span = (t["piece"], t["s"], t["e"])
            if span in spans:
                bad_span.append(d["uid"] + ":" + t["term"])
            spans.add(span)
            if t["term"] not in d["b"]:
                bad_missing.append(d["uid"] + ":" + t["term"])
    ok("A3 구멍은 개념어 2~8글자(카드의 한 글자 개념어만 예외)", not bad_len, bad_len[:5])
    ok("A4 같은 말은 두 번까지만 뚫는다", not bad_dup, bad_dup[:5])
    ok("A5 구멍은 지문 안의 말 그대로", not bad_missing, bad_missing[:5])
    ok("A5b 같은 자리를 두 번 뚫지 않는다", not bad_span, bad_span[:5])
    avg = sum(len(d["t"]) for d in data) / max(1, len(data))
    ok("A6 카드마다 구멍을 많이 뚫는다(평균 6개 이상)", avg >= 6, round(avg, 2))
    ok("A7 구멍 수는 카드마다 2개 이상", all(len(d["t"]) >= 2 for d in data),
       [d["uid"] for d in data if len(d["t"]) < 2][:5])

    # ---------------- B. 화면 — 지그재그 구멍 ----------------
    goto(pg, "?demo=1&unit=ele-vocab")
    pg.wait_for_timeout(1800)
    pg.evaluate("window.KOR_NO_EV_COOLDOWN = true")
    pg.click('[data-act="hook"][data-v="1"]')
    pg.wait_for_timeout(400)
    pg.click('[data-act="next"]')
    pg.wait_for_timeout(600)
    ok("B1 1차 지문 화면", pg.evaluate("document.querySelectorAll('.concept-card .body').length") == 1)
    ok("B2 지문이 다 나오기 전에는 구멍이 없다", pg.evaluate("document.querySelectorAll('.cb-group').length") == 0)
    pg.wait_for_function("document.querySelectorAll('.cb-group').length > 0", timeout=40000)
    ok("B3 지문을 다 읽으면 지그재그 구멍이 자동으로 시작된다", True)
    ok("B4 한 번에 한 자리만 □로 뚫린다", pg.evaluate("document.querySelectorAll('.cb-group').length") == 1,
       pg.evaluate("document.querySelectorAll('.cb-group').length"))
    ok("B5 구멍 칸 수 = 개념어 글자 수", pg.evaluate(
        "document.querySelectorAll('.cb-group .cb-cell').length") == pg.evaluate(
        "window.KorApp.cloze().blanks[0].letters.length"))
    ok("B6 보기 타일 10글자 이상", pg.evaluate("document.querySelectorAll('.cb-tile').length") >= 10,
       pg.evaluate("document.querySelectorAll('.cb-tile').length"))
    ok("B7 타일은 가나다순", pg.evaluate(
        "(function(){var t=[...document.querySelectorAll('.cb-tile')].map(function(n){return n.textContent;});"
        "var s=t.slice().sort(function(a,b){return a<b?-1:(a>b?1:0);});return JSON.stringify(t)===JSON.stringify(s);})()"))
    # 2026-12-07 — 문단별로 묶고, 그 문단 안에서만 앞↔뒤로 오간다
    ord_info = pg.evaluate("""(function(){
      var z=window.KorApp.cloze();
      var seq=z.queue.map(function(no){var b=z.blanks[no];return {p:b.para, s:(b.piece*100000+b.s), no:no};});
      var paras=seq.map(function(x){return x.p;});
      var mono=true; for(var i=1;i<paras.length;i++) if(paras[i]<paras[i-1]) mono=false;
      /* 문단 안에서 자리(s)가 계속 커지기만 하면 선형 → 앞뒤를 오가는지 본다 */
      var byP={}, keys=[];
      seq.forEach(function(x){ if(!byP[x.p]){byP[x.p]=[];keys.push(x.p);} byP[x.p].push(x.s); });
      var backForth=0, lin=0;
      keys.forEach(function(k){ var a=byP[k]; if(a.length<3) return;
        var up=true; for(var i=1;i<a.length;i++) if(a[i]<a[i-1]) up=false;
        if(up) lin++; else backForth++; });
      return {n:seq.length, mono:mono, paras:paras, backForth:backForth, lin:lin};
    })()""")
    ok("B8 출제 순서는 문단 순서를 따른다(위아래로 멀리 건너뛰지 않는다)", ord_info["mono"] is True,
       ord_info["paras"])
    ok("B8b 한 문단 안에서는 앞뒤를 번갈아(선형이 아니게) 묻는다", ord_info["n"] < 3 or ord_info["backForth"] >= 1,
       ord_info)

    # 타일을 눌러 한 칸 채우기
    tiles = pg.query_selector_all(".cb-tile")
    letter = pg.evaluate("window.KorApp.cloze().blanks[0].letters[0]")
    hit = None
    for t in tiles:
        if t.inner_text() == letter:
            hit = t
            break
    if hit:
        hit.click()
        pg.wait_for_timeout(250)
    ok("B9 타일을 누르면 그 글자가 칸에 들어간다",
       pg.evaluate("document.querySelectorAll('.cb-group .cb-cell.filled').length") >= 1,
       pg.evaluate("Array.from(document.querySelectorAll('.cb-group .cb-cell')).map(function(n){return n.textContent;})"))

    # 채운 칸을 누르면 타일로 돌아온다
    pg.evaluate("document.querySelectorAll('.cb-cell.filled')[0].click()")
    pg.wait_for_timeout(200)
    ok("B10 채운 칸을 누르면 다시 □", pg.evaluate(
        "document.querySelectorAll('.cb-group .cb-cell.filled').length") == 0)

    # 끝까지 풀기
    solved = pg.evaluate("window.KorApp.clozeSolve()")
    pg.wait_for_timeout(500)
    ok("B11 구멍을 다 채우면 통과", bool(solved) and pg.evaluate("window.KorApp.cloze().done") is True, solved)
    ok("B12 다 채우면 지문이 글자로 돌아온다", pg.evaluate("document.querySelectorAll('.cb-cell').length") == 0)
    ok("B13 이어서 🎯 근거 문장 터치가 나온다", pg.evaluate("document.querySelectorAll('.ev-box').length") == 1)
    ok("B14 가로 넘침 없음(구멍 화면)", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))
    shot_dir = "/workspace/downloads/zigzag-evidence"
    os.makedirs(shot_dir, exist_ok=True)
    pg.screenshot(path=os.path.join(shot_dir, "국어-지그재그구멍.png"))

    # ---------------- C. 근거 문장 → 다음 카드 ----------------
    sents = pg.query_selector_all(".ev-sent")
    ok("C1 근거 문장 4개", len(sents) == 4, len(sents))
    sents[0].click()
    pg.wait_for_timeout(300)
    ok("C2 누른 선지 바로 아래 해설", bool(pg.query_selector(".ev-item .ev-inl")))
    pg.screenshot(path=os.path.join(shot_dir, "국어-근거문장.png"))
    # 잠긴 [다음 카드]는 눌리지 않는다 — 강제로 한 번 눌러 본다
    pg.evaluate("var b=document.querySelector('[data-act=\"concept-next\"]'); if(b) b.click();")
    pg.wait_for_timeout(400)
    ok("C3 근거 문장을 다 보기 전에는 다음 카드로 안 넘어간다",
       pg.evaluate("window.KorApp.engine().current().stage") == "concept")
    for i in range(6):
        pg.evaluate("window.KorApp.evidenceTouch(" + str(i) + ")")
        pg.wait_for_timeout(80)
    pg.wait_for_timeout(300)
    ok("C4 선지를 전부 터치하면 통과 안내", "모두 확인" in (pg.inner_text("#lessonBody") or ""))
    nxt = pg.query_selector('[data-act="concept-next"]')
    ok("C5 그러면 [다음 카드]가 열린다", bool(nxt) and nxt.get_attribute("disabled") is None)
    if nxt:
        nxt.click()
        pg.wait_for_timeout(500)
    ok("C6 다음 카드로 넘어간다", pg.evaluate("window.KorApp.engine().current().idx") == 1,
       pg.evaluate("window.KorApp.engine().current().idx"))

    # ---------------- D. 다른 단원도 같은 방식 ----------------
    goto(pg, "?demo=1&unit=mid-bs-2-1")
    pg.wait_for_timeout(1800)
    pg.click('[data-act="hook"][data-v="1"]')
    pg.wait_for_timeout(400)
    pg.click('[data-act="next"]')
    pg.wait_for_timeout(500)
    pg.wait_for_function("document.querySelectorAll('.cb-group').length > 0", timeout=40000)
    ok("D1 다른 단원(비상 2-1)도 구멍이 뚫린다", pg.evaluate("document.querySelectorAll('.cb-group').length") == 1)
    ok("D2 가로 넘침 없음", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))

    b.close()

print()
print("실패 %d" % len(fails))
sys.exit(1 if fails else 0)

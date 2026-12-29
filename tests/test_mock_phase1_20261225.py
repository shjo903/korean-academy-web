# -*- coding: utf-8 -*-
"""국어끝판왕 — 국어 모의고사 1단계(렌더링·줄복원·쓰레기정리) 검증 (2026-12-25)

  python3 tests/test_mock_phase1_20261225.py

① 데이터: <보기> 라벨 줄 · [A]~[E] 독립 줄 · 시 줄바꿈 · 대화 줄 · 잔여물 0 · 쌍둥이 qimg 518
② 실브라우저(390 폰 · 1024 태블릿) 대표 4화면
   1. <보기> 글상자 — g3-2026-07-hwa 21번
   2. <u>인정된다</u> 밑줄 — 2026-10(고1) 23번 쌍둥이1
   3. 시 줄바꿈 + [A]~[E] + (가)/(나) 상자 — g3-2026-07-hwa 32번 (P8)
   4. 쌍둥이 그림(qimg) — g3-2026-07-hwa 36번 쌍둥이1
   가로 넘침 0 · 페이지 오류 0.
"""
import functools
import http.server
import json
import os
import re
import socketserver
import threading
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
PORT = 8846
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


def load(g, var):
    s = open(os.path.join(APP, "data", "mock_kor_g%d.js" % g), encoding="utf-8").read()
    i = s.find("= "); j = s.rstrip().rfind(";")
    return json.loads(s[i + 2:j])


def data_tests():
    print("\n===== ① 데이터 =====")
    d1, d2, d3 = load(1, "KOR_MOCKS"), load(2, "KOR_MOCKS_G2"), load(3, "KOR_MOCKS_G3")
    d = d1 + d2 + d3
    ok("P1-1 95회차(기존 88 + 2026-12-29 2013~2015 6 + 2016 09월 모평 1) · 4,275문항 · 1,059지문 · 쌍둥이 7,920 그대로",
       len(d) == 95 and sum(len(e["questions"]) for e in d) == 4275
       and sum(len(e["passages"]) for e in d) == 1059
       and sum(1 for e in d for q in e["questions"] for t in ("t1", "t2") if q.get(t)) == 7920)
    qs = [q for e in d for q in e["questions"]]
    # 2단계(2026-12-26) 표 크롭 6문항 추가 → qimg 259+6=265 · 쌍둥이 518+12=530
    ok("P1-2 qimg 266문항(1단계 259 + 2단계 표 6 + 2016 09월 28번 그림 1) · 쌍둥이 530 에 qimg 연결 · 파일 누락 0",
       sum(1 for q in qs if q.get("qimg")) == 266
       and sum(1 for q in qs for t in ("t1", "t2") if (q.get(t) or {}).get("qimg")) == 530
       and all(os.path.exists(os.path.join(APP, q["qimg"])) for q in qs if q.get("qimg")))
    bogi_line = sum(1 for q in qs if any(re.fullmatch(r"<\s*보\s*기\s*(\d)?\s*>", l.strip()) for l in q["q"].split("\n")))
    glued = sum(1 for q in qs if re.search(r"[^\n<]\s*보\s+기[\s\n]|[\]점)]\s*보\s*기", q["q"]))
    # 2단계(2026-12-26) 표 문항 4개는 발문을 그림(qimg)만 남기고 정리 → <보기> 라벨 줄 965 → 961
    ok("P1-3 <보기> 라벨 독립 줄 1,076문항(기존 961 + 2013~2015 100 + 2016 09월 15) · 본문에 붙은 ‘보 기’ 0",
       bogi_line == 1076 and glued == 0, (bogi_line, glued))
    br = sum(len(re.findall(r"\[[A-E]\]", p["text"])) for e in d for p in e["passages"])
    br_stand = 0
    for e in d:
        for p in e["passages"]:
            t = p["text"]
            for m in re.finditer(r"\[[A-E]\]", t):
                seg = t[m.start():].split("\n", 1)[0]
                if re.fullmatch(r"\s*\[[A-E]\]\s*", seg):
                    br_stand += 1
    ok("P1-4 [A]~[E] 648개(기존 611 + 2013~2015 30 + 2016 09월 7) 중 독립 줄 627 (인라인 참조 21개만 본문)", br == 648 and br_stand == 627, (br, br_stand))
    lit = sum(len([l for l in p["text"].split("\n") if l.strip()]) for e in d for p in e["passages"] if p.get("area") == "문학")
    # 2026-12-26 사용자 #125434 — 2023-03 고1 손택수 「밥물 눈금」 ㉡<u>문\n현동</u> 한 줄로 붙임 → 문학 줄 11,238 → 11,237
    ok("P1-5 문학 줄 수 11,237 → 11,905 (2013~2015 575줄 + 2016 09월 93줄 추가 · 시행 복원 · 문현동 한 줄 붙임 −1)", lit == 11905, lit)
    e = [x for x in d if x["id"] == "g3-2026-07-hwa"][0]
    p8 = [p for p in e["passages"] if p["id"] == "P8"][0]["text"].split("\n")
    ok("P1-6 2026 07월 P8 시 — 첫 줄 ‘어딜 가나,’ · [A]~[E] 각 줄 · (가)/(나) 라벨 줄",
       p8[:4] == ["(가)", "어딜 가나,", "나는 원효로행 버스를 기다린다.", "어디서나 나는"]
       and all(x in p8 for x in ("[A]", "[B]", "[C]", "[D]", "[E]", "(나)")), p8[:5])
    e2 = [x for x in d if x["id"] == "g3-2026-07-eon"][0]
    p11 = [p for p in e2["passages"] if p["id"] == "P11"][0]["text"].split("\n")
    ok("P1-7 2026 07월(언매) P11 대화 — ‘지혜:’·‘수호:’ 줄마다 독립",
       sum(1 for l in p11 if re.match(r"^(지혜|수호|예리|수연|지혜, 예리, 수연|수호, 예리, 수연):", l)) == 15
       and "지혜: 회의 시간인데 입장 안 한 친구가 있네." in p11, [l for l in p11 if "지혜:" in l][:3])
    bad = 0
    for ex in d:
        for p in ex["passages"]:
            t = p["text"]
            if re.search(r"[━─\u2500-\u257F]|고[123]\s+\d{1,2}\s*[─━]|[\x00-\x08\x0b\x0c\x0e-\x1f\u200b\u00ad\ue000-\uf8ff]", t):
                bad += 1
        for q in ex["questions"]:
            t = q["q"] + "".join(q.get("choices") or []) + (q.get("sol") or "") + (q.get("wx") or "")
            if re.search(r"[━─\u2500-\u257F]|[\x00-\x08\x0b\x0c\x0e-\x1f\u200b\u00ad\ue000-\uf8ff]", t):
                bad += 1
    ok("P1-8 잔여물(━·제어문자·제로폭·PUA) 0", bad == 0, bad)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=lambda: socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP)).serve_forever(),
                 daemon=True).start()
time.sleep(0.4)
BASE = "http://127.0.0.1:%d/" % PORT


def open_q(pg, grade, eid, no, twin=0):
    pg.evaluate("window.KorMock.open()")
    pg.wait_for_timeout(600)
    pg.evaluate("window.KorMock.switchGrade(%d)" % grade)
    pg.wait_for_timeout(2300 if grade != 1 else 700)
    sel = '.mrow[data-exam="%s"]' % eid
    pg.wait_for_selector(sel, timeout=12000)
    pg.click(sel)
    pg.wait_for_timeout(500)
    pg.click("#mkSelToggle")
    pg.wait_for_timeout(180)
    pg.click('.mk-cell[data-no="%d"]' % no)
    pg.wait_for_timeout(120)
    pg.click("#mkStartSel")
    pg.wait_for_timeout(600)
    pg.wait_for_selector("#mkQcard", timeout=8000)
    if twin:
        pg.click('.mk-choice[data-pick="0"]')
        pg.wait_for_timeout(400)
        pg.click("#mkTwin%d" % twin)
        pg.wait_for_timeout(700)


def browser_tests():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, args=["--disable-dev-shm-usage", "--no-sandbox"])
        for label, vw, vh, mobile in (("390", 390, 844, True), ("1024", 1024, 900, False)):
            print("\n===== ② 실브라우저 %spx =====" % label)
            ctx = b.new_context(viewport={"width": vw, "height": vh}, is_mobile=mobile, has_touch=mobile)
            ctx.add_init_script("try{localStorage.setItem('kor.dir.v1','1');}catch(e){}")
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(BASE + "?demo=1", wait_until="load")
            pg.wait_for_timeout(1800)

            open_q(pg, 3, "g3-2026-07-hwa", 21)
            n = pg.eval_on_selector_all("#mkBody .mk-box", "e=>e.length")
            tag = pg.eval_on_selector_all("#mkBody .mk-box-tag", "e=>e.map(x=>x.innerText.trim())")
            btxt = pg.eval_on_selector("#mkBody .mk-box", "e=>e.innerText") if n else ""
            ok("[%s] <보기> 글상자 — 테두리 상자 1개 · ‘보기’ 라벨 · 내용 포함" % label,
               n == 1 and tag == ["보기"] and "화산중봉기" in btxt and "돋보이게 한다" in btxt, (n, tag))
            ok("[%s] 상자 안에 ‘< 보 기 >’ 글자가 라벨 대신 보이지 않음" % label,
               "< 보 기 >" not in pg.inner_text("#mkBody") and not btxt.lstrip().startswith("<보기>"))
            ok("[%s] 가로 넘침 없음(보기)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
               pg.evaluate("document.documentElement.scrollWidth"))

            open_q(pg, 1, "2026-10", 23, 1)
            nu = pg.eval_on_selector_all("#mkBody u", "e=>e.length")
            ut = pg.eval_on_selector_all("#mkBody u", "e=>e.map(x=>x.innerText)")
            td = pg.eval_on_selector("#mkBody u", "e=>getComputedStyle(e).textDecorationLine") if nu else ""
            ok("[%s] <u>인정된다</u> — 밑줄 요소 1개 · text-decoration underline" % label,
               nu == 1 and ut == ["인정된다"] and "underline" in td, (nu, ut, td))
            ok("[%s] ‘<u>’ 태그 글자 그대로 노출 0" % label, "<u>" not in pg.inner_text("#mkBody"))

            open_q(pg, 3, "g3-2026-07-hwa", 32)
            npb = pg.eval_on_selector_all("#mkBody .mk-pbox", "e=>e.length")
            nmk = pg.eval_on_selector_all("#mkBody .mk-mark", "e=>e.length")
            mt = pg.eval_on_selector_all("#mkBody .mk-mark-tag", "e=>e.map(x=>x.innerText.trim())")
            lines = pg.eval_on_selector_all("#mkBody .mk-passage .mk-ptext p", "e=>e.map(x=>x.innerText)")
            ok("[%s] 시 지문 — (가)/(나) 상자 2개 · [A]~[E] 표시 5개 · 시행 줄 40개 이상" % label,
               npb == 2 and nmk == 5 and mt == ["A", "B", "C", "D", "E"] and len(lines) >= 40 and "어딜 가나," in lines,
               (npb, nmk, mt[:5], len(lines)))
            ok("[%s] 가로 넘침 없음(시 지문)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw)

            open_q(pg, 3, "g3-2026-07-hwa", 36, 1)
            imgs = pg.eval_on_selector_all("#mkBody img", "e=>e.map(x=>x.getAttribute('src'))")
            ok("[%s] 쌍둥이 1 그림 — 원문제 qimg(g3_2026-07-hwa_36.webp) 표시" % label,
               len(imgs) == 1 and imgs[0].endswith("g3_2026-07-hwa_36.webp"), imgs)
            ok("[%s] 페이지 오류 0" % label, not errs, errs[:3])
            ctx.close()
        b.close()


if __name__ == "__main__":
    data_tests()
    browser_tests()
    print("\n" + ("모두 통과" if not fails else "실패: " + ", ".join(fails)))
    raise SystemExit(1 if fails else 0)

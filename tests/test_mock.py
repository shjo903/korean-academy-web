# -*- coding: utf-8 -*-
"""국어끝판왕 — 모의고사(고1 16회차 · 2023~2026 학평) 데이터·화면 검증 (2026-12-18)

  python3 tests/test_mock.py

① 데이터(data/mock_kor_g1.js): 16회차 × 45문항 = 720 · 5지선다 · 정답 · 해설 ·
   쌍둥이 2개 · EBSi 해설강의(시작초·영상) · 지문
② 홈 메뉴 차례: 교과서 → (개념·유형) → 모의고사
③ 실브라우저(1024 태블릿 · 390 폰): 목록 → 회차 → 풀이 → 채점 → 해설 →
   쌍둥이 → 해설강의 → 기록 저장 → 가로 넘침 없음 · 페이지 오류 0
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
WS = os.path.normpath(os.path.join(APP, "..", ".."))
SHOTS = os.path.join(WS, "downloads", "mock-exam-korean")
PORT = 8831
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
os.makedirs(SHOTS, exist_ok=True)

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


def load_data():
    s = open(os.path.join(APP, "data", "mock_kor_g1.js"), encoding="utf-8").read()
    a = s.find("window.KOR_MOCKS = ") + len("window.KOR_MOCKS = ")
    b = s.rfind(";")
    return json.loads(s[a:b])


def data_tests():
    print("\n===== ① 데이터 =====")
    d = load_data()
    ok("1-1 회차 16개", len(d) == 16, len(d))
    ok("1-2 회차마다 45문항 · 합 720", sum(e["count"] for e in d) == 720 and all(e["count"] == 45 for e in d))
    years = sorted(set(e["year"] for e in d))
    ok("1-3 2023~2026 4개년 각 4회차", years == [2023, 2024, 2025, 2026] and all(sum(1 for e in d if e["year"] == y) == 4 for y in years), years)
    bad = []
    for e in d:
        if not e.get("passages"):
            bad.append((e["id"], "no passages"))
        for q in e["questions"]:
            if len(q.get("choices") or []) != 5 or not isinstance(q.get("answer"), int) or not 1 <= q["answer"] <= 5:
                bad.append((e["id"], q["no"], "choice/answer"))
            if not (q.get("sol") or "").strip():
                bad.append((e["id"], q["no"], "sol"))
            for t in ("t1", "t2"):
                tw = q.get(t) or {}
                if len(tw.get("choices") or []) != 5 or not isinstance(tw.get("answer"), int) or not (tw.get("sol") or "").strip():
                    bad.append((e["id"], q["no"], t))
            L = q.get("lec") or {}
            if not L.get("mp4") or L.get("sec") is None:
                bad.append((e["id"], q["no"], "lec"))
    ok("1-4 720문항 선지5·정답·해설·쌍둥이2·해설강의 전부", not bad, bad[:5])
    # 문법 단독 문항(회차당 3~4개)만 지문이 없고, 나머지 문항은 지문에 연결된다
    orphan = [q["no"] for e in d for q in e["questions"] if not q.get("pids")]
    ok("1-5 지문 연결 문항 40개 이상 · 지문 없는 문항은 문법 단독만",
       all(e["count"] - sum(1 for q in e["questions"] if not q.get("pids")) >= 41 for e in d) and len(orphan) <= 60, len(orphan))
    pbad = [e["id"] for e in d for q in e["questions"] if q.get("pids") and any(pid not in [p["id"] for p in e["passages"]] for pid in q["pids"])]
    ok("1-5b 연결된 지문 id 가 모두 passages 안에 있다", not pbad, pbad[:3])
    # 2023 06월 9번 — 그림 상자 선택지 보정 확인
    e = [x for x in d if x["id"] == "2023-06"][0]
    q9 = [q for q in e["questions"] if q["no"] == 9][0]
    ok("1-6 2023 06월 9번 선택지 5개 + 보기 그림", len(q9["choices"]) == 5 and q9.get("qimg", "").endswith(".webp"), q9.get("qimg"))


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=lambda: socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP)).serve_forever(),
                 daemon=True).start()
time.sleep(0.4)
BASE = "http://127.0.0.1:%d/" % PORT
errors = []


def shot(pg, name):
    pg.screenshot(path=os.path.join(SHOTS, name + ".png"))


def run(pg, label, vw, vh):
    print("\n===== %s (%dx%d) =====" % (label, vw, vh))
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(1800)
    ok("[%s] 체험 홈" % label, pg.evaluate("window.KorApp.state().view") == "home")
    rows = pg.eval_on_selector_all("#courseGrid .mrow", "e=>e.map(x=>x.innerText.replace(/\\n/g,'|'))")
    ok("[%s] 홈 메뉴 차례 교과서 → 개념·유형 → 모의고사" % label,
       len(rows) >= 3 and rows[0].startswith("📖") and "모의고사" in rows[2] and rows[1].startswith("🧠"), rows[:4])
    ok("[%s] 모의고사 줄 설명 (고1 16회차)" % label, "16회차" in rows[2], rows[2])
    pg.click('#courseGrid [data-cat="mock"]')
    pg.wait_for_selector("#mkBody .mk-row", timeout=8000)
    pg.wait_for_timeout(350)
    ok("[%s] 모의고사 화면 진입" % label,
       pg.evaluate("window.KorApp.state().view") == "mock" and pg.is_visible("#mockView") and not pg.is_visible("#homeView"))
    n = pg.eval_on_selector_all("#mkBody .mk-row", "e=>e.length")
    ok("[%s] 회차 목록 16개" % label, n == 16, n)
    ok("[%s] 가로 넘침 없음(목록)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))
    shot(pg, "01-list-%s" % label)

    pg.click("#mkBody .mk-row")
    pg.wait_for_timeout(400)
    ok("[%s] 회차 화면 · 문항 번호판 45칸" % label,
       pg.evaluate("window.KorMock.state().view") == "exam" and pg.eval_on_selector_all("#mkBody .mk-cell", "e=>e.length") == 45)
    shot(pg, "02-exam-%s" % label)

    pg.click("#mkStart")
    pg.wait_for_timeout(400)
    ok("[%s] 풀이 화면 · 지문 + 발문 + 선지 5개" % label,
       pg.evaluate("window.KorMock.state().view") == "solve" and pg.query_selector(".mk-passage") is not None
       and len(pg.query_selector_all("#mkBody .mk-choice")) == 5)
    ok("[%s] 풀 때는 선지 번호 감춤" % label,
       pg.eval_on_selector("#mkBody .mk-choice .mk-num", "e=>e.textContent.trim()") == "")
    shot(pg, "03-solve-%s" % label)

    info = pg.evaluate("""()=>{var s=window.KorMock.state(); var e=window.KOR_MOCKS.find(x=>x.id===s.exam);
        var q=e.questions[0]; return {ans:q.answer, twins:!!(q.t1&&q.t2), mp4:(q.lec||{}).mp4, sec:(q.lec||{}).sec};}""")
    wrong = 1 if info["ans"] != 1 else 2
    pg.click('#mkBody [data-pick="%d"]' % (wrong - 1))
    pg.wait_for_timeout(500)
    ok("[%s] 오답 채점 → 정답 선지 초록 · 고른 선지 분홍" % label,
       pg.eval_on_selector_all("#mkBody .mk-choice.ok", "e=>e.length") == 1 and pg.eval_on_selector_all("#mkBody .mk-choice.no", "e=>e.length") == 1)
    ok("[%s] 채점 후 선지 번호 ①~⑤ 보임" % label,
       pg.eval_on_selector_all("#mkBody .mk-choice .mk-num", "e=>e.map(x=>x.textContent.trim()).join('')") == "①②③④⑤")
    ok("[%s] 해설·쌍둥이 버튼" % label, pg.query_selector("#mkExpl") is not None and pg.query_selector("#mkTwin1") is not None and pg.query_selector("#mkTwin2") is not None)
    ok("[%s] 기록이 기기에 저장됨" % label, pg.evaluate("!!JSON.parse(localStorage.getItem('kor.mock.v1')||'{}')[window.KorMock.state().exam]"))
    shot(pg, "04-graded-%s" % label)

    pg.click("#mkLecV")
    pg.wait_for_timeout(400)
    lec = pg.evaluate("""()=>{var b=document.getElementById('mkLecBox'); var v=b.querySelector('video');
        return {shown:!b.hidden, src:v?v.getAttribute('src'):''};}""")
    ok("[%s] EBSi 해설강의 영상 자리 열림(시작초 포함)" % label,
       lec["shown"] and info["mp4"].split("/")[-1][:20] in lec["src"] and ("#t=%d" % info["sec"]) in lec["src"], lec)
    shot(pg, "05-lecture-%s" % label)

    pg.click("#mkTwin1")
    pg.wait_for_timeout(300)
    ok("[%s] 쌍둥이 1 화면" % label, pg.evaluate("window.KorMock.state().twin") == 1 and pg.query_selector(".mk-twinbar") is not None)
    tans = pg.evaluate("""()=>{var s=window.KorMock.state(); var e=window.KOR_MOCKS.find(x=>x.id===s.exam); return e.questions[0].t1.answer;}""")
    twrong = 1 if tans != 1 else 2
    pg.click('#mkBody [data-tpick="%d"]' % (twrong - 1))
    pg.wait_for_timeout(400)
    ok("[%s] 쌍둥이 채점 → 해설" % label, pg.query_selector("#mkTwinBack2") is not None and "정답" in pg.inner_text("#mkBody"))
    shot(pg, "06-twin-%s" % label)
    pg.click("#mkTwinBack2")
    pg.wait_for_timeout(300)

    pg.click("#mkBarNext")
    pg.wait_for_timeout(400)
    ok("[%s] 다음 문제(2번)로 이동" % label, pg.evaluate("window.KorMock.state().no") == 2)
    ok("[%s] 가로 넘침 없음(풀이)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))

    pg.click("#mkBarList")
    pg.wait_for_timeout(300)
    ok("[%s] 문항 목록 → 맞음/틀림 칸 색" % label, pg.query_selector("#mkBody .mk-cell.no") is not None)
    pg.click("#mkBack")
    pg.wait_for_timeout(300)
    ok("[%s] ← 나가기 → 회차 목록" % label, pg.evaluate("window.KorMock.state().view") == "list")
    pg.click("#mkBack")
    pg.wait_for_timeout(400)
    ok("[%s] 목록에서 ← 나가기 → 홈" % label, pg.evaluate("window.KorApp.state().view") == "home" and pg.is_visible("#homeView"))
    # 기록이 목록에 보인다
    pg.click('#courseGrid [data-cat="mock"]')
    pg.wait_for_selector("#mkBody .mk-row", timeout=8000)
    pg.wait_for_timeout(300)
    first = pg.inner_text("#mkBody .mk-row")
    ok("[%s] 목록에 풀이 기록 표시" % label, "풀이 1/45" in first and "%" in first, first.replace("\n", " | "))
    shot(pg, "07-list-progress-%s" % label)


with sync_playwright() as p:
    data_tests()
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
    for label, vw, vh in [("tablet", 1024, 768), ("phone", 390, 844)]:
        ctx = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1, locale="ko-KR", has_touch=True,
                            is_mobile=(vw <= 480))
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        run(pg, label, vw, vh)
        ctx.close()
    ok("콘솔·페이지 오류 없음", not errors, errors[:5])
    b.close()

print("\n" + ("모의고사 검사 실패: " + ", ".join(fails) if fails else "모의고사 검사 모두 통과"))
raise SystemExit(1 if fails else 0)

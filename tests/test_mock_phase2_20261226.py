# -*- coding: utf-8 -*-
"""국어끝판왕 — 국어 모의고사 2단계(잔여물 정리 · 표 크롭 · 지문 그림 · 선지 번호 앞 배지) 검증 (2026-12-26)

  python3 tests/test_mock_phase2_20261226.py

① 데이터
   · 해설(sol)·오답풀이(wx)·쌍둥이 해설(check)에 해설지 페이지 머리말 잔여 0
   · <보기> 태그 표기 통일(<보기>·<보기1>·<보기2>) · 본문이 붙은 ‘<보기>글자’ 0 · 전각 ＜보기> 0
   · 표 문항 크롭 qimg 6문항(+쌍둥이 12, 수치가 다른 쌍둥이 6개는 qimg_conflict=1)
   · 지문 표 그림 passage.figs 2개(2025-03 P5 · 2023-06 P10) · 평문 표 잔여 0
② 실브라우저(390 폰 · 1024 태블릿)
   · 선지 번호 원형 배지가 선지 왼쪽 앞에 1~5 로 보이고, 고르면 정답=초록·오답=분홍으로 채워짐
   · 2023학년도 고1 03월 학평(서울) 1번(사용자 지적 화면) — 앞 번호 배지 · 하단 바 여백
   · 표 문항 qimg · 지문 그림(passage.figs) 표시 · 가로 넘침 0 · 페이지 오류 0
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
PORT = 8847
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


def load(g):
    s = open(os.path.join(APP, "data", "mock_kor_g%d.js" % g), encoding="utf-8").read()
    i = s.find("= ")
    j = s.rstrip().rfind(";")
    return json.loads(s[i + 2:j])


def fields(q):
    out = [("q", q.get("q") or ""), ("sol", q.get("sol") or ""), ("wx", q.get("wx") or "")]
    for tk in ("t1", "t2"):
        t = q.get(tk) or {}
        out += [(tk + ".q", t.get("q") or ""), (tk + ".sol", t.get("sol") or ""), (tk + ".check", t.get("check") or "")]
        out += [(tk + ".choice%d" % i, c) for i, c in enumerate(t.get("choices") or [])]
    out += [("choice%d" % i, c) for i, c in enumerate(q.get("choices") or [])]
    return out


def data_tests():
    print("\n===== ① 데이터 =====")
    d = load(1) + load(2) + load(3)
    qs = [q for e in d for q in e["questions"]]
    hdr = re.compile(r"정답\s*및\s*해설|전국연합학력평가|고[123]\s*정답")
    left = 0
    for e in d:
        for q in e["questions"]:
            for f, s in fields(q):
                if f.endswith(".q") or f.startswith("choice") or ".choice" in f:
                    continue
                if hdr.search(s):
                    # 2015 03월 고1 9번 해설은 본문 중 ‘특히 전국연합학력평가나 대학수학능력시험에서는…’처럼 제도 이름을 정상적으로 쓴다(2013~2015 원문 그대로 탑재분)
                    if e["year"] < 2023 and "특히 전국연합학력평가나" in s:
                        continue
                    left += 1
    ok("P2-1 해설·오답풀이·쌍둥이 해설에 해설지 머리말(‘정답 및 해설’·‘전국연합학력평가’) 0", left == 0, left)

    tag_other = 0
    glued = 0
    fw = 0
    REF = re.compile(r"^(?:에서|에는|에도|으로|부터|까지|처럼|보다|같이|하고|이라는|라는|[를는의에와과로서도만가은을])")
    for e in d:
        for p in e["passages"]:
            if "＜" in p["text"] or "＞" in p["text"]:
                fw += 1
        for q in e["questions"]:
            for f, s in fields(q):
                for m in re.finditer(r"<\s*보\s*기[^>]{0,4}>", s):
                    if m.group(0) not in ("<보기>", "<보기1>", "<보기2>"):
                        tag_other += 1
                    rest = s[m.end():]
                    if rest and rest[0] not in " \t\n" and not rest.startswith(("을은", "을이", "이 작품", "다")) and not REF.match(rest):
                        glued += 1
                if f.endswith(".q") and ("＜" in s or "＞" in s):
                    fw += 1
    ok("P2-2 <보기> 태그 표기는 <보기>·<보기1>·<보기2> 뿐 · 본문이 붙은 ‘<보기>글자’ 0 · 전각 꺾쇠 0",
       tag_other == 0 and glued == 0 and fw == 0, (tag_other, glued, fw))

    byid = {e["id"]: e for e in d}
    qimg_q = [q for q in qs if q.get("qimg")]
    twin_qimg = sum(1 for q in qs for t in ("t1", "t2") if (q.get(t) or {}).get("qimg"))
    twin_conflict = sum(1 for q in qs for t in ("t1", "t2") if (q.get(t) or {}).get("qimg_conflict"))
    miss = [q["qimg"] for q in qimg_q if not os.path.exists(os.path.join(APP, q["qimg"]))]
    ok("P2-3 qimg 266문항(1단계 259 + 표 6 + 2016 09월 28번 그림 1) · 쌍둥이 qimg 530 · qimg_conflict 65(1단계 59 + 표 6) · 파일 누락 0",
       len(qimg_q) == 266 and twin_qimg == 530 and twin_conflict == 65 and not miss,
       (len(qimg_q), twin_qimg, twin_conflict, miss[:3]))
    tables = [("2025-09", 13, "q_2025-09_13.webp"), ("g2-2025-10", 25, "g2_2025_10_25.webp"),
              ("g2-2023-11", 27, "g2_2023_11_27.webp"), ("g3-2025-11-eon", 38, "g3_2025_11_eon_38.webp"),
              ("g3-2025-09-hwa", 17, "g3_2025_09_hwa_17.webp"), ("g3-2025-09-eon", 17, "g3_2025_09_eon_17.webp")]
    badt = []
    for eid, no, fn in tables:
        q = [x for x in byid[eid]["questions"] if x["no"] == no][0]
        if not (q.get("qimg") or "").endswith(fn) or "품사시제" in q["q"] or "연소실" in q["q"] or "양순음" in q["q"]:
            badt.append((eid, no, q.get("qimg"), q["q"][:40]))
        for tk in ("t1", "t2"):
            t = q.get(tk) or {}
            if t and t.get("qimg_conflict") != 1 and eid in ("2025-09", "g2-2025-10", "g2-2023-11"):
                badt.append((eid, no, tk, "conflict 누락"))
    ok("P2-4 표 문항 6개 — qimg 연결 · 뭉갠 표 글자 발문에서 걷어 냄 · 수치 다른 쌍둥이 3문항은 qimg_conflict=1",
       not badt, badt[:4])

    p5 = [p for p in byid["2025-03"]["passages"] if p["id"] == "P5"][0]
    p10 = [p for p in byid["2023-06"]["passages"] if p["id"] == "P10"][0]
    figs = [(p5.get("figs") or []), (p10.get("figs") or [])]
    flat = "번째12345튀김" in p5["text"] or "선호순위투표자" in p10["text"]
    ok("P2-5 지문 표 그림 passage.figs 2개(2025-03 P5 · 2023-06 P10) · 파일 존재 · 평문 표 잔여 0 · 본문 복원",
       figs[0] == ["assets/mock/kor/fig_2025_03_P5.webp"] and figs[1] == ["assets/mock/kor/fig_2023_06_P10.webp"]
       and all(os.path.exists(os.path.join(APP, f)) for f in figs[0] + figs[1]) and not flat
       and "한 가지 대안과 다수결로 승자를 결정하면 최종적으로 하나의 대안이 결정된다" in p10["text"],
       (figs, flat))


    u_open = sum(len(re.findall(r"<u>", p["text"])) for e in d for p in e["passages"])
    u_close = sum(len(re.findall(r"</u>", p["text"])) for e in d for p in e["passages"])
    u_pass = sum(1 for e in d for p in e["passages"] if "<u>" in p["text"])
    nested = 0
    for e in d:
        for p in e["passages"]:
            dep = 0
            for m in re.finditer(r"</?u>", p["text"]):
                dep += 1 if m.group(0) == "<u>" else -1
                if dep > 1 or dep < 0:
                    nested += 1
            if dep != 0:
                nested += 1
    e3 = byid["g3-2026-07-hwa"]
    p2 = [p for p in e3["passages"] if p["id"] == "P2"][0]["text"]
    p3 = [p for p in byid["2026-10"]["passages"] if p["id"] == "P3"][0]["text"]
    ok("P2-6 밑줄 벡터선 복원 <u>…</u> 2,786쌍 / 지문 670개 — 짝 맞음 · 겹침 0 · 기호는 밑줄 밖 · 줄 이어짐",
       u_open == u_close == 2786 and u_pass == 670 and nested == 0
       and "ⓐ<u>바라보는</u> 입장과" in p2 and "㉠<u>‘성찰적 실천’이라고</u> 불렀다" in p2
       and "㉠<u>전동기의 회전 속도를 제한하는 역기전력의 크기도 감소하게 된다.</u>" in p3,
       (u_open, u_close, u_pass, nested))

    # round2 — 미적용 618개 재진단 뒤 추가 복원(48) · 부분 밑줄 늘림(98)
    pp = lambda eid, pid: [p for p in byid[eid]["passages"] if p["id"] == pid][0]["text"]
    r2s = [
        ("2023-03", "P5", "㉡<u>문현동</u>"),                                      # 기호+1글자 + 줄 이어짐 → 2026-12-26 한 줄로 붙임(사용자 #125434)
        ("2025-10", "P4", "㉠<u>‘실존은 본질에 앞선다.’</u>"),                       # 같은 줄 조각 이음 + 부분 <u> 늘림
        ("2025-10", "P10", "㉤<u>집 넘어가는 거야 그냥 내버려둬두 넘어가는 거 아니겠습니까?”</u>"),
        ("g2-2026-03", "P4", "㉮<u>접촉면에 균일한 높낮이를 갖는 미세한 나노 패턴을 만든다면</u>"),  # 페이지 경계 누락
        ("2025-06", "P11", "㉠<u>손</u> 하나"),
        ("g2-2024-06", "P6", "㉮<u>납세 의무가 아직 추상적인 상태이므로</u>"),
        ("2024-09", "P9", "㉮<u>두 과실을 구분함으로써 인식 있는 과실을 미필적 고의와 구별할 수 있다.</u>"),
        ("g3-2026-10-eon", "P2", "㉠<u>그런 점에서</u> 설득력을 지닌다"),              # 애매 후보 2건 → 같은 줄 앞말 문맥으로 확정
    ]
    miss2 = [r for r in r2s if r[2] not in pp(r[0], r[1])]
    ok("P2-7 밑줄 round2 — 기호+1글자 · 같은 줄 조각 이음 · 지문 페이지 경계 · 부분 <u> 늘림 복원", not miss2, miss2[:3])


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=lambda: socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP)).serve_forever(),
                 daemon=True).start()
time.sleep(0.4)
BASE = "http://127.0.0.1:%d/" % PORT


def open_q(pg, grade, eid, no, twin=0, pick=0):
    pg.evaluate("window.KorMock.open()")
    pg.wait_for_timeout(600)
    pg.evaluate("window.KorMock.switchGrade(%d)" % grade)
    pg.wait_for_timeout(700 if grade == 1 else 2600)
    sel = '.mrow[data-exam="%s"]' % eid
    pg.wait_for_selector(sel, timeout=15000)
    pg.click(sel)
    pg.wait_for_timeout(500)
    pg.click("#mkSelToggle")
    pg.wait_for_timeout(180)
    pg.click('.mk-cell[data-no="%d"]' % no)
    pg.wait_for_timeout(120)
    pg.click("#mkStartSel")
    pg.wait_for_timeout(700)
    pg.wait_for_selector("#mkQcard", timeout=8000)
    if twin:
        pg.click('.mk-choice[data-pick="%d"]' % pick)
        pg.wait_for_timeout(500)
        pg.click("#mkTwin%d" % twin)
        pg.wait_for_timeout(800)


def load_imgs(pg, sel):
    pg.evaluate("document.querySelectorAll('%s').forEach(i=>i.scrollIntoView({block:'center'}))" % sel)
    try:
        pg.wait_for_function("document.querySelectorAll('%s').length>0 && [...document.querySelectorAll('%s')].every(i=>i.complete && i.naturalWidth>0)" % (sel, sel), timeout=6000)
    except Exception:
        pass
    pg.wait_for_timeout(150)


def back_to_list(pg):
    pg.evaluate("window.KorMock.close()")
    pg.wait_for_timeout(250)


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
            pg.wait_for_timeout(1600)

            # 사용자 지적 화면 — 2023학년도 고1 03월 학평(서울) 1번
            open_q(pg, 1, "2023-03", 1)
            pg.evaluate("document.querySelector('.mk-choices').scrollIntoView({block:'start'})")
            pg.wait_for_timeout(250)
            info = pg.evaluate("""()=>{
              const cs=[...document.querySelectorAll('.mk-choice')];
              const n=cs[0].querySelector('.mk-num'), t=cs[0].querySelector('.mk-ctext');
              const rn=n.getBoundingClientRect(), rt=t.getBoundingClientRect(), csn=getComputedStyle(n);
              return {first:n===cs[0].firstElementChild, nums:cs.map(c=>c.querySelector('.mk-num').innerText),
                      numW:rn.width, numH:rn.height, numRight:rn.right, textLeft:rt.left,
                      bg:csn.backgroundColor, color:csn.color, pad:parseFloat(getComputedStyle(document.getElementById('mkBody')).paddingBottom),
                      sw:document.documentElement.scrollWidth};
            }""")
            ok("[%s] 선지 번호가 왼쪽 앞 원형 배지(1~5) — 첫 자식 · 번호 왼쪽 < 글자 왼쪽 · 크기 34px" % label,
               info["first"] and info["nums"] == ["1", "2", "3", "4", "5"] and info["numRight"] <= info["textLeft"]
               and info["numW"] >= 30 and info["numH"] >= 30, info)
            ok("[%s] 고르기 전 번호 배지 = 수학 스타일 연파랑(#E6EFF9)·남색 숫자(#1E3A8A) · 가로 넘침 없음" % label,
               info["bg"] == "rgb(230, 239, 249)" and info["color"] == "rgb(30, 58, 138)" and info["sw"] <= vw, info)
            ok("[%s] 하단 고정 버튼 여백(padding-bottom ≥ 120px)" % label, info["pad"] >= 120, info["pad"])

            # 고르기 전(해설 없음) 맨 아래로 스크롤 — 5번 선지가 하단 버튼줄에 걸치지 않는다
            pg.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            pg.wait_for_timeout(300)
            geo = pg.evaluate("""()=>{const cs=document.querySelectorAll('.mk-choice'); const last=cs[cs.length-1].getBoundingClientRect();
                                 const bar=document.getElementById('mkBar').getBoundingClientRect(); return {lb:last.bottom, bt:bar.top, ok:last.bottom<=bar.top+0.5}}""")
            ok("[%s] 맨 아래에서도 5번 선지 끝줄이 하단 버튼줄 위에 있음" % label, geo["ok"], geo)

            pg.click('.mk-choice[data-pick="2"]')
            pg.wait_for_timeout(600)
            st = pg.evaluate("""()=>[...document.querySelectorAll('.mk-choice')].map(c=>{const n=c.querySelector('.mk-num'); const s=getComputedStyle(n);
                                  return {cls:c.className, num:n.innerText, bg:s.backgroundColor, color:s.color}})""")
            ok("[%s] 고르면 정답 배지=연초록(#D3EBDE) · 고른 오답 배지=연분홍(#F6D7DB) · 나머지 연파랑 흐림" % label,
               "ok" in st[1]["cls"] and st[1]["bg"] == "rgb(211, 235, 222)" and st[1]["color"] == "rgb(76, 122, 102)"
               and "no picked" in st[2]["cls"] and st[2]["bg"] == "rgb(246, 215, 219)" and st[2]["color"] == "rgb(162, 95, 106)"
               and all("dim" in st[i]["cls"] and st[i]["bg"] == "rgb(230, 239, 249)" and st[i]["color"] == "rgb(30, 58, 138)" for i in (0, 3, 4)), st)
            ok("[%s] 고른 뒤에도 가로 넘침 없음(1번)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw)

            # 지문 그림(passage.figs) — 2025-03 P5 한계 효용 표 · 2023-06 P10 선호 순위 표
            back_to_list(pg)
            open_q(pg, 1, "2025-03", 16)
            f1 = pg.eval_on_selector_all("#mkBody .mk-pfig img", "e=>e.map(x=>x.getAttribute('src'))")
            load_imgs(pg, "#mkBody .mk-pfig img")
            w1 = pg.eval_on_selector("#mkBody .mk-pfig img", "e=>e.naturalWidth")
            ok("[%s] 지문 표 그림(2025 03월 P5) — passage.figs 렌더 · 이미지 로드 · 가로 넘침 0" % label,
               f1 == ["assets/mock/kor/fig_2025_03_P5.webp"] and w1 > 0 and pg.evaluate("document.documentElement.scrollWidth") <= vw,
               (f1, w1))
            back_to_list(pg)
            open_q(pg, 1, "2023-06", 39)
            f2 = pg.eval_on_selector_all("#mkBody .mk-pfig img", "e=>e.map(x=>x.getAttribute('src'))")
            load_imgs(pg, "#mkBody .mk-pfig img")
            w2 = pg.eval_on_selector("#mkBody .mk-pfig img", "e=>e.naturalWidth")
            ok("[%s] 지문 표 그림(2023 06월 P10, 39번) — passage.figs 렌더 · 이미지 로드" % label,
               f2 == ["assets/mock/kor/fig_2023_06_P10.webp"] and w2 > 0, (f2, w2))

            # 표 문항 qimg — 2025 09월 13번 · 쌍둥이는 수치가 달라 그림 없음
            back_to_list(pg)
            open_q(pg, 1, "2025-09", 13)
            q1 = pg.eval_on_selector_all("#mkQcard .qfig img", "e=>e.map(x=>x.getAttribute('src'))")
            qt = pg.inner_text("#mkQcard .mk-qt")
            load_imgs(pg, "#mkQcard .qfig img")
            qw = pg.eval_on_selector("#mkQcard .qfig img", "e=>e.naturalWidth")
            ok("[%s] 표 문항(2025 09월 13번) — qimg 표시 · 뭉갠 표 글자 없음" % label,
               q1 == ["assets/mock/kor/q_2025-09_13.webp"] and qw > 0 and "품사시제" not in qt and qt.strip() == "<학습 활동>을 수행한 결과로 적절하지 않은 것은?",
               (q1, qw, qt[:50]))
            pg.click('.mk-choice[data-pick="0"]')
            pg.wait_for_timeout(500)
            pg.click("#mkTwin1")
            pg.wait_for_timeout(700)
            ti = pg.eval_on_selector_all("#mkBody .qfig img", "e=>e.length")
            ok("[%s] 표 문항 쌍둥이1 — 표 수치가 달라 원문제 그림 숨김(qimg_conflict)" % label, ti == 0, ti)

            # 고3 표 문항 — 쌍둥이도 같은 표를 쓰므로 그림 표시
            back_to_list(pg)
            open_q(pg, 3, "g3-2025-09-hwa", 17, twin=1)
            t3 = pg.eval_on_selector_all("#mkBody .qfig img", "e=>e.map(x=>x.getAttribute('src'))")
            ok("[%s] 고3 표 문항(g3-2025-09-hwa 17번 쌍둥이1) — 같은 <보기> 표 그림 표시" % label,
               t3 == ["assets/mock/kor/g3_2025_09_hwa_17.webp"], t3)
            ok("[%s] 가로 넘침 없음(고3 표)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw)

            back_to_list(pg)
            open_q(pg, 3, "g3-2026-07-hwa", 14)
            nu = pg.eval_on_selector_all("#mkBody .mk-passage u", "e=>e.length")
            ut = pg.eval_on_selector_all("#mkBody .mk-passage u", "e=>e.map(x=>x.innerText)")
            utd = pg.eval_on_selector("#mkBody .mk-passage u", "e=>getComputedStyle(e).textDecorationLine") if nu else ""
            ok("[%s] 밑줄 복원 — 고3 2026 07월 화작 14번 지문에 <u> 6개 · text-decoration underline · ‘<u>’ 노출 0" % label,
               nu == 6 and "underline" in utd and "맺고" in ut and "<u>" not in pg.inner_text("#mkBody"), (nu, utd, ut[:5]))
            ok("[%s] 가로 넘침 없음(밑줄 지문)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw)

            ok("[%s] 페이지 오류 0" % label, not errs, errs[:3])
            ctx.close()
        b.close()


if __name__ == "__main__":
    data_tests()
    browser_tests()
    print("\n" + ("모두 통과" if not fails else "실패: " + ", ".join(fails)))
    raise SystemExit(1 if fails else 0)

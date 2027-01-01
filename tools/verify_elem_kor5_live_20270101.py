# -*- coding: utf-8 -*-
"""실사이트(korean-academy-web.vercel.app) — 초등국어캐츠 5학년 4권 + 5·6학년 전 10권 실배포 검증 (2027-01-01)

· https://korean-academy-web.vercel.app/index.html · js/elem.js · data/elem_kor_5.js · assets/elem/*.png 가
  새 버전(elem.js?v=20270101a · elem.css?v=20270101a · student.js?v=20270101a)인지 실제 응답 본문으로 확인
· Playwright 390 폰 + 1024 태블릿: 홈 초등 탭 ‘🌱 초등국어캐츠 5학년’ · ‘📚 초등국어캐츠 6학년’ 두 줄 →
  학년 카드 [초등 5학년][초등 6학년] → 5-1·5-2 단원 진입 → 지문/그림/문제 표시 → 쌍둥이 전환 →
  무음 문자강의 [구·주·개·풀·검] 빈칸 클릭(🔒 → 열림 · 5-2 마지막 빈칸 잠금) → 6학년 회귀 →
  전수 렌더 5,192(5학년 2,592 + 6학년 2,600) · 그림 96장 200 → 콘솔 오류 0 · 가로 넘침 0 · 스크린샷
스크린샷: /workspace/downloads/kor-elem5-live/
실행: python3 work/korean-academy-web/tools/verify_elem_kor5_live_20270101.py   (이 파일은 tools/ 에 있다)
"""
import json
import os
import time
import urllib.request

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs")
from playwright.sync_api import sync_playwright  # noqa: E402

BASE = "https://korean-academy-web.vercel.app/"
OUT = "/workspace/downloads/kor-elem5-live"
os.makedirs(OUT, exist_ok=True)
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


def fetch(path, binary=False):
    req = urllib.request.Request(BASE + path, headers={"Cache-Control": "no-cache", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        body = r.read()
        ctype = r.headers.get("Content-Type", "")
        return r.status, (body if binary else body.decode("utf-8")), ctype


print("===== ① 실사이트 파일 확인 =====")
st, html, _ = fetch("index.html?x=%d" % int(time.time()))
ok("index.html 200 · #elemView · elem.css?v=20270101a · js/elem.js?v=20270101a · student.js?v=20270101a",
   st == 200 and 'id="elemView"' in html and "assets/elem.css?v=20270101a" in html and
   "js/elem.js?v=20270101a" in html and "js/student.js?v=20270101a" in html, st)
st, js, _ = fetch("js/elem.js?v=20270101a")
ok("js/elem.js 200 · 초등 5학년·6학년 코드 · window.KorElem · openGrade · KOR_ELEM_5",
   st == 200 and "초등 5학년" in js and "초등 6학년" in js and "window.KorElem" in js and
   "function openGrade(g)" in js and "KOR_ELEM_5" in js and "data-tone', 'orange'" in js, st)
st, sj, _ = fetch("js/student.js?v=20270101a")
ok("js/student.js · show('elemView', v === 'elem') · 홈 5학년/6학년 두 줄 (data-grade=5/6)",
   st == 200 and "show('elemView', v === 'elem')" in sj and 'data-cat="elem" data-grade="5"' in sj and
   'data-cat="elem" data-grade="6"' in sj and "초등국어캐츠 5학년" in sj and "KorElem.open(b.getAttribute('data-grade')" in sj, st)
st, dat, _ = fetch("data/elem_kor_5.js?v=20270101a")
ok("data/elem_kor_5.js 200 · window.KOR_ELEM_5 · 전체 데이터(4.5MB 이상 · 200만 글자 이상)",
   st == 200 and "window.KOR_ELEM_5 = " in dat and len(dat) > 2000000, (st, len(dat)))
nq = dat.count('"fmt":')
ok("data 문항 fmt 필드(원문+쌍둥이 2,592)", nq == 2592, nq)
ok("data [[BLANK: 빈칸 토큰 존재(2,592세트)", dat.count("[[BLANK:") >= 2592, dat.count("[[BLANK:"))
st, dat6, _ = fetch("data/elem_kor_6.js?v=20261231e1")
ok("data/elem_kor_6.js 200 · window.KOR_ELEM_6 그대로 (원문+쌍둥이 2,600)", st == 200 and "window.KOR_ELEM_6 = " in dat6 and dat6.count('"fmt":') == 2600,
   (st, dat6.count('"fmt":')))
for nm in ("5_1_13_comic_seongjin_p4.png", "kor_6_2_13_nangdok_01.png"):
    try:
        st, png, ctype = fetch("assets/elem/" + nm, binary=True)
        ok("assets/elem/%s 200 · PNG" % nm, st == 200 and png[:4] == b"\x89PNG" and "image" in ctype, (st, ctype))
    except Exception as e:  # noqa: BLE001
        ok("assets/elem/%s 200 · PNG" % nm, False, repr(e)[:120])

IDX_JS = """([g, sem, unit, setId, qid]) => {
  const D = g === '5' ? window.KOR_ELEM_5 : window.KOR_ELEM_6; let i = 0;
  for (const b of D.books) { if (b.sem !== sem) continue;
    for (const s of b.sets) { if (s.unit !== unit) continue;
      if (s.id === setId) { const qi = s.qs.findIndex(q => q.id === qid); return [i, qi]; }
      i++; } }
  return [-1, -1];
}"""


def run(pg, label, vw, vh):
    print("\n===== 실사이트 %s (%dx%d) =====" % (label, vw, vh))
    pg.goto(BASE + "index.html?demo=1", wait_until="load")
    pg.wait_for_timeout(2400)
    ok("[%s] 체험 홈 진입" % label, pg.evaluate("window.KorApp.state().view") == "home")
    rows = pg.eval_on_selector_all("#courseGrid .mrow", "e=>e.map(x=>x.innerText.replace(/\\n/g,'|'))")
    ok("[%s] 홈 초등 탭에 ‘🌱 초등국어캐츠 5학년’(1,296문항) · ‘📚 초등국어캐츠 6학년’(1,300문항) 두 줄" % label,
       any("초등국어캐츠 5학년" in r and "1,296문항" in r for r in rows) and
       any("초등국어캐츠 6학년" in r and "1,300문항" in r for r in rows), rows[:8])
    pg.screenshot(path=os.path.join(OUT, "live-%s-01-home.png" % label))

    pg.click('#courseGrid [data-cat="elem"][data-grade="5"]')
    pg.wait_for_selector("#elBody .el-ucard", timeout=15000)
    pg.wait_for_timeout(500)
    gc = pg.eval_on_selector_all("#elBody .el-gcard", "e=>e.map(x=>x.className+'|'+x.innerText.replace(/\\n/g,'|'))")
    ok("[%s] 5학년 화면 · 학년 카드 [초등 5학년](켜짐) [초등 6학년] · 5-1 단원 6개" % label,
       pg.evaluate("window.KorApp.state().view") == "elem" and len(gc) == 2 and "on|" in gc[0] and "초등 6학년" in gc[1] and
       pg.eval_on_selector_all("#elBody .el-ucard b", "e=>e.map(x=>x.innerText)") ==
       ["대화를 나누어요", "체험한 일을 글로 써요", "발표하고 질문해요", "대상을 설명해요", "의논하며 토의해요", "작품을 즐겨요"], gc)
    ok("[%s] 가로 넘침 없음(5-1 목록)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))
    pg.screenshot(path=os.path.join(OUT, "live-%s-02-list-5-1.png" % label))

    pg.click('#elBody [data-sem="5-2"]')
    pg.wait_for_timeout(500)
    ok("[%s] 5-2 탭 단원 6개 · 2단원 ‘올바른 문장으로 글을 써요’" % label,
       pg.eval_on_selector_all("#elBody .el-ucard b", "e=>e.map(x=>x.innerText)") ==
       ["작품에 대한 의견을 나누어요", "올바른 문장으로 글을 써요", "표준어와 방언을 알아봐요",
        "의견을 조정해요", "추론하며 읽어요", "작품을 감상해요"])
    ok("[%s] 5-2 머리줄 642문항 · 326세트 · 가로 넘침 없음" % label,
       all(x in pg.inner_text(".el-bookline") for x in ["642문항", "326세트"]) and
       pg.evaluate("document.documentElement.scrollWidth") <= vw, pg.inner_text(".el-bookline"))
    pg.screenshot(path=os.path.join(OUT, "live-%s-03-list-5-2.png" % label))

    # 학년 카드 6학년 → 6-1 (기존 6학년 회귀)
    pg.click('#elBody [data-grade="6"]')
    pg.wait_for_selector("#elBody .el-ucard", timeout=18000)
    pg.wait_for_timeout(700)
    ok("[%s] 6학년 카드 → 초등국어캐츠 6학년 · 6-1 단원 6개 (기존 6학년 그대로)" % label,
       pg.evaluate("window.KorElem.state().grade") == "6" and
       pg.inner_text("#elTitle") == "초등국어캐츠 6학년" and
       pg.eval_on_selector_all("#elBody .el-ucard b", "e=>e.map(x=>x.innerText)") ==
       ["자신의 삶과 관련지어 읽어요", "바르게 고쳐 써요", "절차를 지키며 토론해요", "상황에 맞게 표현해요",
        "자신의 글쓰기 과정을 살펴봐요", "비판적으로 읽어요"])
    pg.click('#elBody [data-grade="5"]')
    pg.wait_for_selector('#elBody [data-sem="5-1"]', timeout=8000)
    pg.wait_for_timeout(400)

    # 5-1 1단원 첫 세트 → 01번 객관식 → 문자강의 잠금 → 쌍둥이
    pg.click('#elBody [data-unit="1"]')
    pg.wait_for_timeout(400)
    pg.click('#elBody [data-set="0"]')
    pg.wait_for_timeout(500)
    ok("[%s] 5-1 1단원 01번 — 지문 ‘지훈’ · 발문 · 선지 5개 ①~⑤" % label,
       "지훈" in pg.inner_text(".el-passage") and "지훈이가 어제 겪은 일" in pg.inner_text(".el-stem") and
       pg.eval_on_selector_all(".el-choice .el-cnum", "e=>e.map(x=>x.innerText)") == ["①", "②", "③", "④", "⑤"])
    ok("[%s] 가로 넘침 없음(문제 5-1 1-01)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw)
    pg.screenshot(path=os.path.join(OUT, "live-%s-04-solve-5-1.png" % label))

    pg.click(".el-choice >> nth=1")
    pg.wait_for_timeout(350)
    ok("[%s] 객관식 즉시 채점 → 정답이에요 · 해설 · [쌍둥이 문제 →] 버튼" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True and
       "해설" in pg.inner_text(".el-fb") and "쌍둥이 문제 →" in pg.inner_text("#elBarInner"))
    pg.screenshot(path=os.path.join(OUT, "live-%s-05-mc-done.png" % label))

    pg.click("#elLec")
    pg.wait_for_timeout(400)
    tags = pg.eval_on_selector_all(".el-lec-step", "e=>e.map(x=>x.getAttribute('data-tag'))")
    ok("[%s] ✍ 샤갈쌤 문자강의 — [구·주·개·풀·검] 5단계 · 빈칸 2개 · [검] 🔒 잠김" % label,
       tags == ["구", "주", "개", "풀", "검"] and pg.evaluate("window.KorElem.state().blanks") == 2 and
       "locked" in pg.get_attribute(".el-lb[data-fin='1']", "class"))
    pg.screenshot(path=os.path.join(OUT, "live-%s-06-lecture-locked.png" % label))
    pg.click(".el-lb[data-fin='1']", force=True); pg.wait_for_timeout(200)
    ok("[%s] 잠긴 [검] 빈칸 클릭 → 안 열림 + ‘앞의 빈칸을 모두 열면’ 안내" % label,
       pg.evaluate("window.KorElem.state().revealed") == 0 and pg.is_visible("#elLecNote") and
       "앞의 빈칸을 모두 열면 답을 확인할 수 있어요" in pg.inner_text("#elLecNote"))
    pg.click(".el-lb[data-st='개']"); pg.wait_for_timeout(200)
    ok("[%s] [개] 빈칸 클릭 → 열림(‘겪은 일’) · [검] 잠금 해제" % label,
       pg.evaluate("window.KorElem.state().revealed") == 1 and "겪은 일" in pg.inner_text(".el-lb[data-st='개']") and
       "locked" not in pg.get_attribute(".el-lb[data-fin='1']", "class"))
    pg.click(".el-lb[data-fin='1']"); pg.wait_for_timeout(200)
    ok("[%s] [검] 빈칸 클릭 → 열림(2/2 · ‘2번’)" % label,
       pg.evaluate("window.KorElem.state().revealed") == 2 and "2번" in pg.inner_text(".el-lb[data-fin='1']"))
    ok("[%s] 가로 넘침 없음(문자강의 모달)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw)
    pg.screenshot(path=os.path.join(OUT, "live-%s-07-lecture-opened.png" % label))
    pg.click("#elLecClose"); pg.wait_for_timeout(200)

    pg.click("#elTwin"); pg.wait_for_timeout(350)
    ok("[%s] 쌍둥이 전환 — 발문 ‘운동도 못 하고…’" % label,
       pg.evaluate("window.KorElem.state().mode") == "twin" and "운동도 못 하고" in pg.inner_text(".el-stem"))
    pg.click(".el-choice >> nth=0"); pg.wait_for_timeout(350)
    ok("[%s] 쌍둥이 정답(①) → 정답이에요" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True)
    pg.screenshot(path=os.path.join(OUT, "live-%s-08-twin-done.png" % label))

    # 그림 문항 — 5-1 1단원 18번 (만화 1장)
    si, qi = pg.evaluate(IDX_JS, ["5", "5-1", 1, "s10", "18"])
    pg.evaluate("([s,q])=>KorElem.openSet('5-1',1,s,q,'main')", [si, qi])
    pg.wait_for_timeout(1300)
    im = pg.eval_on_selector_all(".el-imgs img", "e=>e.map(x=>[x.naturalWidth,x.complete])")
    ok("[%s] 5-1 1단원 18번 — 그림 1장 로드(폭 200 이상 · complete)" % label, len(im) == 1 and im[0][0] > 200 and im[0][1], im)
    ok("[%s] 가로 넘침 없음(그림 문항)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw)
    pg.screenshot(path=os.path.join(OUT, "live-%s-09-img-5-1-18.png" % label))

    # 5-2 — 마지막 빈칸 잠금 (검 빈칸 없는 강의)
    si, qi = pg.evaluate(IDX_JS, ["5", "5-2", 1, "S001", "01"])
    pg.evaluate("([s,q])=>KorElem.openSet('5-2',1,s,q,'main')", [si, qi])
    pg.wait_for_timeout(400)
    pg.click(".el-choice >> nth=2"); pg.wait_for_timeout(350)
    pg.click("#elLec"); pg.wait_for_timeout(350)
    finfo = pg.eval_on_selector_all(".el-lb", "e=>e.map(x=>(x.getAttribute('data-st')||'')+'|'+(x.getAttribute('data-fin')?'fin':'')+'|'+x.className)")
    ok("[%s] 5-2 1단원 강의 — [검] 빈칸 없어 마지막 빈칸(풀)이 🔒 최종 답 빈칸" % label,
       len(finfo) == 2 and "풀|fin|" in finfo[1] and "locked" in finfo[1] and "fin" not in finfo[0], finfo)
    pg.click(".el-lb[data-fin='1']", force=True); pg.wait_for_timeout(200)
    ok("[%s] 5-2 잠긴 최종 빈칸 먼저 클릭 → 안 열림(안내)" % label,
       pg.evaluate("window.KorElem.state().revealed") == 0 and pg.is_visible("#elLecNote"))
    pg.click(".el-lb >> nth=0"); pg.wait_for_timeout(200)
    pg.click(".el-lb[data-fin='1']"); pg.wait_for_timeout(250)
    ok("[%s] 5-2 앞 빈칸을 열면 최종 빈칸 열림(2/2)" % label, pg.evaluate("window.KorElem.state().revealed") == 2)
    pg.screenshot(path=os.path.join(OUT, "live-%s-10-lecture-5-2-lastlock.png" % label))
    pg.click("#elLecClose"); pg.wait_for_timeout(200)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME, args=["--disable-dev-shm-usage", "--no-sandbox"])
    for label, vw, vh, mob in (("390", 390, 844, True), ("1024", 1024, 768, False)):
        ctx = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2 if mob else 1,
                            is_mobile=mob, has_touch=mob)
        ctx.add_init_script("try{localStorage.setItem('kor.dir.v1','1');}catch(e){}")   # 원장님 기기 체험 ?demo=1
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        pg.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        try:
            run(pg, label, vw, vh)
        except Exception as e:  # noqa: BLE001
            ok("[%s] 실행 중 예외 없음" % label, False, repr(e)[:300])
        ok("[%s] 콘솔·페이지 오류 0" % label, len(errs) == 0, errs[:3])
        ctx.close()

    # 실사이트 전수 렌더 (1024) — 5학년 2,592 + 6학년 2,600 = 5,192 · 그림 96장
    print("\n===== 실사이트 전수 렌더 (5학년 2,592 + 6학년 2,600 = 5,192) =====")
    ctx = b.new_context(viewport={"width": 1024, "height": 768})
    ctx.add_init_script("try{localStorage.setItem('kor.dir.v1','1');}catch(e){}")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    pg.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    pg.goto(BASE + "index.html?demo=1", wait_until="load")
    pg.wait_for_timeout(2400)
    pg.click('#courseGrid [data-cat="elem"][data-grade="5"]')
    pg.wait_for_selector("#elBody .el-ucard", timeout=15000)

    def sweep(var, sems):
        return pg.evaluate("""([varName, sems]) => {
          const D = window[varName]; let n = 0, bad = [];
          for (const sem of sems) for (let u = 1; u <= 6; u++) {
            let si = 0;
            for (const b of D.books) { if (b.sem !== sem) continue;
              for (const s of b.sets) { if (s.unit !== u) continue;
                for (let qi = 0; qi < s.qs.length; qi++) {
                  try {
                    window.KorElem.openSet(sem, u, si, qi, 'main'); n++;
                    if (!document.getElementById('elBody').querySelector('.el-qcard')) bad.push([sem, u, si, qi]);
                    if (s.qs[qi].twin) { window.KorElem.openSet(sem, u, si, qi, 'twin'); n++;
                      if (!document.getElementById('elBody').querySelector('.el-qcard')) bad.push([sem, u, si, qi, 'tw']); }
                  } catch (e) { bad.push([sem, u, si, qi, String(e)]); }
                }
                si++;
              } }
          }
          return { n: n, bad: bad.slice(0, 5) };
        }""", [var, sems])

    r5 = sweep("KOR_ELEM_5", ["5-1", "5-2"])
    ok("실사이트 전수 렌더 5학년 2,592개(원문 1,296 + 쌍둥이 1,296) — 예외·빈 화면 0", r5["n"] == 2592 and not r5["bad"], r5)
    pg.evaluate("KorElem.openGrade('6')")
    pg.wait_for_function("!!window.KOR_ELEM_6 && window.KorElem.state().grade === '6'", timeout=18000)
    pg.wait_for_timeout(400)
    r6 = sweep("KOR_ELEM_6", ["6-1", "6-2"])
    ok("실사이트 전수 렌더 6학년 2,600개(원문 1,300 + 쌍둥이 1,300) — 예외·빈 화면 0", r6["n"] == 2600 and not r6["bad"], r6)
    ok("실사이트 전수 렌더 합산 5,192개", r5["n"] + r6["n"] == 5192, r5["n"] + r6["n"])
    st2 = pg.evaluate("""async () => {
      const names = {};
      for (const D of [window.KOR_ELEM_5, window.KOR_ELEM_6])
        D.books.forEach(b => b.sets.forEach(s => s.qs.forEach(q => (q.images || []).forEach(im => names[im] = 1))));
      const out = []; let bad = 0, n = 0;
      for (const nm of Object.keys(names)) { const r = await fetch('assets/elem/' + encodeURIComponent(nm)); n++; if (r.status !== 200) bad++; out.push([nm, r.status]); }
      return { n: n, bad: bad };
    }""")
    ok("실사이트 그림 96장 200 (96/96 = 5학년 52 + 6학년 44)", st2["n"] == 96 and st2["bad"] == 0, st2)
    ok("실사이트 전수 렌더 콘솔·페이지 오류 0", len(errs) == 0, errs[:3])
    ctx.close()
    b.close()

print("\n=== 초등국어캐츠 5학년 실사이트 검증 : %s ===" % ("전부 통과" if not fails else "실패 %d" % len(fails)))
if fails:
    print(" - " + "\n - ".join(fails))
raise SystemExit(0 if not fails else 1)

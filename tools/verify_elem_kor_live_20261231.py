# -*- coding: utf-8 -*-
"""실사이트(korean-academy-web.vercel.app) — 초등국어캐츠 6학년 6권 실배포 검증 (2026-12-31)

· https://korean-academy-web.vercel.app/index.html · js/elem.js · data/elem_kor_6.js · assets/elem/*.png 가
  새 버전(elem.js?v=20261231e1 · elem.css?v=20261231e1)인지 실제 응답 본문으로 확인
· Playwright 390 폰 + 1024 태블릿: 홈 초등 탭 ‘📚 초등국어캐츠 6학년’ → 6-1·6-2 단원 진입 →
  지문/그림/문제 표시 → 쌍둥이 전환 → 무음 문자강의 [구·주·개·풀·검] 빈칸 클릭(🔒 → 열림)
  → 콘솔 오류 0 · 가로 넘침 0 · 스크린샷
스크린샷: /workspace/downloads/kor-elem6-live/
실행: python3 work/korean-academy-web/tools/verify_elem_kor_live_20261231.py   (기준 사본: 이 파일은 worktree tools/ 에 있다)
"""
import json
import os
import time
import urllib.request

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs")
from playwright.sync_api import sync_playwright  # noqa: E402

BASE = "https://korean-academy-web.vercel.app/"
OUT = "/workspace/downloads/kor-elem6-live"
os.makedirs(OUT, exist_ok=True)
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


def fetch(path):
    req = urllib.request.Request(BASE + path, headers={"Cache-Control": "no-cache", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.status, r.read().decode("utf-8")


print("===== ① 실사이트 파일 확인 =====")
st, html = fetch("index.html?x=%d" % int(time.time()))
ok("index.html 200 · #elemView · elem.css?v=20261231e1 · js/elem.js?v=20261231e1",
   st == 200 and 'id="elemView"' in html and "assets/elem.css?v=20261231e1" in html and "js/elem.js?v=20261231e1" in html,
   st)
st, js = fetch("js/elem.js?v=20261231e1")
ok("js/elem.js 200 · 초등국어캐츠 6학년 코드 · window.KorElem",
   st == 200 and "초등국어캐츠 6학년" in js and "window.KorElem" in js and "data-tone', 'orange'" in js)
st, sj = fetch("js/student.js?v=20261231e1")
ok("js/student.js · show('elemView', v === 'elem') · 홈 data-cat=\"elem\" 한 줄",
   st == 200 and "show('elemView', v === 'elem')" in sj and 'data-cat="elem"' in sj and "초등국어캐츠 6학년" in sj and "KorElem.open()" in sj)
st, dat = fetch("data/elem_kor_6.js?v=20261231e1")
ok("data/elem_kor_6.js 200 · window.KOR_ELEM_6 · 전체 데이터(4.7MB 바이트 · 약 240만 글자)", st == 200 and "window.KOR_ELEM_6 = " in dat and len(dat) > 2000000, (st, len(dat)))
nq = dat.count('"fmt":')
ok("data 문항 fmt 필드(원문+쌍둥이 2,600)", nq == 2600, nq)
ok("data [[BLANK: 빈칸 토큰 존재(2,600세트)", dat.count("[[BLANK:") >= 2600, dat.count("[[BLANK:"))
st, png = None, None
try:
    req = urllib.request.Request(BASE + "assets/elem/kor_6_2_13_nangdok_01.png", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        st = r.status
        head = r.read(8)
        ctype = r.headers.get("Content-Type", "")
    ok("assets/elem 그림 200 · PNG", st == 200 and head[:4] == b"\x89PNG" and "image" in ctype, (st, ctype))
except Exception as e:  # noqa: BLE001
    ok("assets/elem 그림 200 · PNG", False, repr(e)[:120])

IDX_JS = """([sem, unit, setId, qid]) => {
  const D = window.KOR_ELEM_6; let i = 0;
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
    ok("[%s] 홈에 ‘📚 초등국어캐츠 6학년’ 한 줄" % label,
       any("초등국어캐츠 6학년" in r and "1,300문항" in r and "쌍둥이" in r and "문자강의" in r for r in rows), rows[:6])
    pg.screenshot(path=os.path.join(OUT, "live-%s-01-home.png" % label))
    pg.click('#courseGrid [data-cat="elem"]')
    pg.wait_for_selector("#elBody .el-ucard", timeout=12000)
    pg.wait_for_timeout(400)
    ok("[%s] 초등국어캐츠 화면 · 6-1 단원 6개 · 카드에 99~123문항" % label,
       pg.evaluate("window.KorApp.state().view") == "elem" and
       pg.eval_on_selector_all("#elBody .el-ucard", "e=>e.length") == 6 and "99문항" in pg.inner_text("#elBody"))
    ok("[%s] 가로 넘침 없음(6-1 목록)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))
    pg.screenshot(path=os.path.join(OUT, "live-%s-02-list-6-1.png" % label))

    # 6-2 탭 → 6-2 4단원(원본에 unit 없던 소중한 우리말) 확인
    pg.click('#elBody [data-sem="6-2"]')
    pg.wait_for_timeout(500)
    ok("[%s] 6-2 탭 단원 6개 · 4단원 ‘소중한 우리말’" % label,
       pg.eval_on_selector_all("#elBody .el-ucard b", "e=>e.map(x=>x.innerText)") ==
       ["깊이 있게 감상해요", "질문하며 면담해요", "보거나 듣고 판단해요", "소중한 우리말", "언어와 소통", "시와 이야기로 표현해요"])
    pg.click('#elBody [data-unit="4"]')
    pg.wait_for_timeout(500)
    ok("[%s] 6-2 4단원 진입 — 세트 74개 · ‘소중한 우리말’" % label,
       pg.evaluate("window.KorElem.state().view") == "unit" and pg.eval_on_selector_all("#elBody .el-set", "e=>e.length") == 74 and
       "소중한 우리말" in pg.inner_text("#elSub"))
    pg.screenshot(path=os.path.join(OUT, "live-%s-03-unit-6-2-4.png" % label))

    # 6-2 3단원 그림 문항 235번(그림 4장)
    si, qi = pg.evaluate(IDX_JS, ["6-2", 3, "S127", "235"])
    pg.evaluate("([s,q])=>KorElem.openSet('6-2',3,s,q,'main')", [si, qi])
    pg.wait_for_timeout(1500)
    imgs = pg.eval_on_selector_all(".el-imgs img", "e=>e.map(x=>[x.naturalWidth,x.complete])")
    ok("[%s] 6-2 3단원 235번 — 지문 · 그림 4장 로드 · 복수 정답 선지 5개" % label,
       len(imgs) == 4 and all(w > 200 and c for w, c in imgs) and len(pg.query_selector_all(".el-choice")) == 5, imgs)
    ok("[%s] 가로 넘침 없음(6-2 3단원 235번)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))
    pg.screenshot(path=os.path.join(OUT, "live-%s-04-img-6-2-235.png" % label))

    # 6-1 1단원 첫 세트 → 단답 오답 → 쌍둥이 → 문자강의
    pg.click("#elBack"); pg.wait_for_timeout(350)
    pg.click("#elBack"); pg.wait_for_timeout(350)
    pg.click('#elBody [data-sem="6-1"]'); pg.wait_for_timeout(350)
    pg.click('#elBody [data-unit="1"]'); pg.wait_for_timeout(400)
    pg.click('#elBody [data-set="0"]'); pg.wait_for_timeout(500)
    ok("[%s] 6-1 1단원 01~02 세트 — 지문 ‘권기옥’ · 발문 · 단답 입력" % label,
       "권기옥" in pg.inner_text(".el-passage") and "글쓴이가 읽은 책의 제목" in pg.inner_text(".el-stem") and pg.is_visible("#elInp"))
    ok("[%s] 가로 넘침 없음(문제 6-1 1-01)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw)
    pg.screenshot(path=os.path.join(OUT, "live-%s-05-solve.png" % label))
    pg.fill("#elInp", "비행기")
    pg.click("#elSubmit"); pg.wait_for_timeout(300)
    pg.click("#elSelfNo"); pg.wait_for_timeout(300)
    ok("[%s] 단답 오답 자가 채점 → 정답·해설 · [쌍둥이 문제 →] 기본 버튼" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is False and
       "해설" in pg.inner_text(".el-fb") and "primary" in pg.get_attribute("#elTwin", "class"))
    pg.click("#elTwin"); pg.wait_for_timeout(350)
    ok("[%s] 쌍둥이 전환 — 발문 ‘시대 상황’" % label,
       pg.evaluate("window.KorElem.state().mode") == "twin" and "시대 상황을 찾아 쓰시오" in pg.inner_text(".el-stem"))
    pg.fill("#elInp", "일제 강점기")
    pg.click("#elSubmit"); pg.wait_for_timeout(300)
    ok("[%s] 쌍둥이 정답" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True)
    pg.screenshot(path=os.path.join(OUT, "live-%s-06-twin-done.png" % label))

    pg.click("#elLec"); pg.wait_for_timeout(400)
    tags = pg.eval_on_selector_all(".el-lec-step", "e=>e.map(x=>x.getAttribute('data-tag'))")
    ok("[%s] ✍ 샤갈쌤 문자강의 — [구·주·개·풀·검] 5단계 · 빈칸 2개 · [검] 🔒 잠김" % label,
       tags == ["구", "주", "개", "풀", "검"] and pg.evaluate("window.KorElem.state().blanks") == 2 and
       "locked" in pg.get_attribute(".el-lb[data-fin='1']", "class"))
    pg.screenshot(path=os.path.join(OUT, "live-%s-07-lecture-locked.png" % label))
    pg.click(".el-lb[data-fin='1']", force=True); pg.wait_for_timeout(200)
    ok("[%s] 잠긴 [검] 빈칸 클릭 → 안 열림 + ‘앞의 빈칸을 모두 열면’ 안내" % label,
       pg.evaluate("window.KorElem.state().revealed") == 0 and pg.is_visible("#elLecNote") and
       "앞의 빈칸을 모두 열면 답을 확인할 수 있어요" in pg.inner_text("#elLecNote"))
    pg.click(".el-lb[data-st='풀']"); pg.wait_for_timeout(200)
    ok("[%s] [풀] 빈칸 클릭 → 열림 · [검] 잠금 해제" % label,
       pg.evaluate("window.KorElem.state().revealed") == 1 and
       "일제 강점기" in pg.inner_text(".el-lb[data-st='풀']") and
       "locked" not in pg.get_attribute(".el-lb[data-fin='1']", "class"))
    pg.click(".el-lb[data-fin='1']"); pg.wait_for_timeout(200)
    ok("[%s] [검] 빈칸 클릭 → 열림(2/2)" % label,
       pg.evaluate("window.KorElem.state().revealed") == 2 and
       "일제 강점기" in pg.inner_text(".el-lb[data-fin='1']"))
    ok("[%s] 가로 넘침 없음(문자강의 모달)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw)
    pg.screenshot(path=os.path.join(OUT, "live-%s-08-lecture-opened.png" % label))
    pg.click("#elLecClose"); pg.wait_for_timeout(200)
    pg.click("#elNext"); pg.wait_for_timeout(350)
    ok("[%s] 다음 문제 → 02번 객관식 선지 5개" % label,
       pg.evaluate("window.KorElem.state().qi") == 1 and len(pg.query_selector_all(".el-choice")) == 5)
    pg.click(".el-choice >> nth=3"); pg.wait_for_timeout(300)
    ok("[%s] 객관식 정답 → 정답이에요" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True)
    pg.screenshot(path=os.path.join(OUT, "live-%s-09-mc-done.png" % label))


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

    # 실사이트 전수 렌더 (1024)
    print("\n===== 실사이트 전수 렌더 =====")
    ctx = b.new_context(viewport={"width": 1024, "height": 768})
    ctx.add_init_script("try{localStorage.setItem('kor.dir.v1','1');}catch(e){}")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    pg.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    pg.goto(BASE + "index.html?demo=1", wait_until="load")
    pg.wait_for_timeout(2400)
    pg.click('#courseGrid [data-cat="elem"]')
    pg.wait_for_selector("#elBody .el-ucard", timeout=12000)
    res = pg.evaluate("""() => {
      const D = window.KOR_ELEM_6; let n = 0, bad = [];
      for (const sem of ['6-1', '6-2']) for (let u = 1; u <= 6; u++) {
        let si = 0;
        for (const b of D.books) { if (b.sem !== sem) continue;
          for (const s of b.sets) { if (s.unit !== u) continue;
            for (let qi = 0; qi < s.qs.length; qi++) {
              try {
                window.KorElem.openSet(sem, u, si, qi, 'main'); n++;
                if (!document.getElementById('elBody').querySelector('.el-qcard')) bad.push([sem, u, si, qi]);
                if (s.qs[qi].twin) { window.KorElem.openSet(sem, u, si, qi, 'twin'); n++; }
              } catch (e) { bad.push([sem, u, si, qi, String(e)]); }
            }
            si++;
          } }
      }
      return { n: n, bad: bad.slice(0, 5) };
    }""")
    ok("실사이트 전수 렌더 2,600개(원문 1,300 + 쌍둥이 1,300) — 예외·빈 화면 0", res["n"] == 2600 and not res["bad"], res)
    st2 = pg.evaluate("""async () => {
      const names = Object.keys(window.KOR_ELEM_6.books.reduce((m, b) => { b.sets.forEach(s => s.qs.forEach(q => (q.images || []).forEach(im => m[im] = 1))); return m; }, {}));
      const out = []; let bad = 0, n = 0;
      for (const nm of names) { const r = await fetch('assets/elem/' + encodeURIComponent(nm)); n++; if (r.status !== 200) bad++; out.push([nm, r.status]); }
      return { n: n, bad: bad };
    }""")
    ok("실사이트 그림 44장 200 (44/44)", st2["n"] == 44 and st2["bad"] == 0, st2)
    ok("실사이트 전수 렌더 콘솔·페이지 오류 0", len(errs) == 0, errs[:3])
    ctx.close()
    b.close()

print("\n=== 초등국어캐츠 6학년 실사이트 검증 : %s ===" % ("전부 통과" if not fails else "실패 %d" % len(fails)))
if fails:
    print(" - " + "\n - ".join(fails))
raise SystemExit(0 if not fails else 1)

# -*- coding: utf-8 -*-
"""실사이트(korean-academy-web.vercel.app) — 홈 5카드(수학끝판왕 배치) · 알갱이 국어 · 묶음 목록 실배포 검증 (2027-01-01)

· index.html · js/student.js · js/elem.js · assets/elem.css · assets/bright-home.css 가 새 버전(20270101b/a)인지 응답 본문으로 확인
· 원장님 기기(kor.dir.v1=1) + ?demo=1 로 실사이트 홈 진입 →
  홈 5카드: 1행 문제집(와이드) / 2행 교과서 | 모의고사 / 3행 중간기말기출 | 학교 학습지 (390·1024)
  탭 전환(초등·중등·고등) · 고등 모의고사 카드 열림 · 초등 모의고사 안내 → [고등 모의고사 보기]
  문제집 → 알갱이 국어 6학년 → 6-1 1단원 묶음 8개 → 묶음 1(01~02·04~05·08~09) 클릭 → 01번 → 정답 → 무음 문자강의 열림
  콘솔 오류 0 · 가로 넘침 0
스크린샷: /workspace/downloads/kor-ui-20270101/live-*.png
실행: python3 tools/verify_5card_live_20270101.py
"""
import os
import time
import urllib.request

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs")
from playwright.sync_api import sync_playwright  # noqa: E402

BASE = "https://korean-academy-web.vercel.app/"
OUT = "/workspace/downloads/kor-ui-20270101"
os.makedirs(OUT, exist_ok=True)
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


def fetch(path):
    req = urllib.request.Request(BASE + path + (("&" if "?" in path else "?") + "x=%d" % int(time.time())),
                                 headers={"Cache-Control": "no-cache", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.status, r.read()


print("===== ① 실사이트 파일 확인 =====")
st, body = fetch("index.html")
html = body.decode("utf-8")
ok("index.html 200 · student.js?v=20270101b · elem.js?v=20270101b · elem.css?v=20270101b · bright-home.css?v=20270101a · elTitle 알갱이 국어",
   st == 200 and 'js/student.js?v=20270101b' in html and 'js/elem.js?v=20270101b' in html and
   'assets/elem.css?v=20270101b' in html and 'assets/bright-home.css?v=20270101a' in html and 'id="elTitle">알갱이 국어<' in html)
st, sj = fetch("js/student.js?v=20270101b")
sj = sj.decode("utf-8")
ok("js/student.js 200 · 5카드(cg-first 문제집→교과서→모의고사→기출→학습지) · cg-home-grid · 학년 첫 탭 · 알갱이 국어 · 초등국어캐츠 없음",
   st == 200 and "cg-big cg-first" in sj and sj.index('data-cat="workbook"') < sj.index('data-cat="book"') < sj.index('data-cat="mock"') <
   sj.index('data-cat="exam"') < sj.index('data-cat="school"') and "cg-home-grid" in sj and "function tabForGrade(grade)" in sj and
   "title: '알갱이 국어 6학년'" in sj and "초등국어캐츠" not in sj and "이 과정에는 모의고사가 없습니다" in sj and "고등 모의고사 보기" in sj)
st, ej = fetch("js/elem.js?v=20270101b")
ej = ej.decode("utf-8")
ok("js/elem.js 200 · 알갱이 국어 5·6학년 · buildGroups/passageGroups · el-grp · 초등국어캐츠 없음",
   st == 200 and "label: '알갱이 국어 5학년'" in ej and "label: '알갱이 국어 6학년'" in ej and "function buildGroups(sem, unit)" in ej and
   "function passageGroups(list)" in ej and "지문 없이 푸는 문제" in ej and "el-grp" in ej and "초등국어캐츠" not in ej)
st, ecss = fetch("assets/elem.css?v=20270101b")
ok("assets/elem.css 200 · .el-grp · .el-gno", st == 200 and b".el-grp {" in ecss and b".el-gno {" in ecss)
st, bh = fetch("assets/bright-home.css?v=20270101a")
ok("assets/bright-home.css 200 · .cg-home-grid 2열 · cg-first 와이드", st == 200 and b"#courseGrid.cg-home-grid" in bh and b"cg-big.cg-first" in bh)
for nm in ("workbook.webp", "exam.webp", "school.webp"):
    st, im = fetch("assets/cg-icons/" + nm)
    ok("assets/cg-icons/%s 200 · WEBP" % nm, st == 200 and im[:4] == b"RIFF", (st, im[:4]))

GEOM_JS = """()=>[...document.querySelectorAll('#courseGrid > .mrow.cg-big')].slice(0,5).map(el=>{
  const r=el.getBoundingClientRect(); const b=el.querySelector('.mt b').getBoundingClientRect(); const m=el.querySelector('.md');
  const mr=m?m.getBoundingClientRect():null;
  return {t:el.querySelector('.mt b').innerText, x:Math.round(r.left), y:Math.round(r.top), w:Math.round(r.width),
          over: Math.max(0, Math.round(b.right-r.right), mr?Math.round(mr.right-r.right):0, mr?Math.round(mr.bottom-r.bottom):0),
          clipped: b.scrollWidth>b.clientWidth+1};})"""


def run(pg, label, vw, vh):
    print("\n===== 실사이트 %s (%dx%d) =====" % (label, vw, vh))
    pg.goto(BASE + "index.html?demo=1", wait_until="load")
    pg.wait_for_timeout(2600)
    ok("[%s] 체험(?demo=1·원장님 기기) 홈 진입 · 첫 탭 초등" % label,
       pg.evaluate("window.KorApp.state().view") == "home" and pg.evaluate("window.KorApp.state().subject") == "ele")
    rows = pg.eval_on_selector_all("#courseGrid > .mrow.cg-big", "e=>e.slice(0,5).map(x=>x.innerText.replace(/\\n/g,'|'))")
    ok("[%s] 홈 5카드 차례 — 문제집 → 교과서 → 모의고사 → 중간기말기출 → 학교 학습지" % label,
       len(rows) == 5 and rows[0].startswith("문제집|알갱이 국어 5·6학년") and rows[1].startswith("교과서|이 과정에는 교과서 단원이 없습니다") and
       rows[2].startswith("모의고사|이 과정에는 모의고사가 없습니다") and rows[3].startswith("중간기말기출|이 과정에는 기출이 없습니다") and
       rows[4].startswith("학교 학습지|이 과정에는 학습지가 없습니다"), rows)
    g = pg.evaluate(GEOM_JS)
    ok("[%s] 그리드 — 1행 문제집 와이드 · 2행 교과서|모의고사 · 3행 중간기말기출|학교 학습지 (50:50)" % label,
       g[0]["t"] == "문제집" and g[1]["t"] == "교과서" and g[2]["t"] == "모의고사" and g[3]["t"] == "중간기말기출" and g[4]["t"] == "학교 학습지" and
       g[0]["w"] > g[1]["w"] and abs(g[1]["w"] - g[2]["w"]) <= 1 and abs(g[3]["w"] - g[4]["w"]) <= 1 and
       abs(g[1]["y"] - g[2]["y"]) <= 1 and abs(g[3]["y"] - g[4]["y"]) <= 1 and g[0]["y"] < g[1]["y"] < g[3]["y"], g)
    ok("[%s] 카드 안 제목·부제 넘침 0 · 가로 넘침 0" % label,
       all(c["over"] == 0 and not c["clipped"] for c in g) and pg.evaluate("document.documentElement.scrollWidth") <= vw,
       (g, pg.evaluate("document.documentElement.scrollWidth")))
    pg.screenshot(path=os.path.join(OUT, "live-%s-home-ele.png" % label))

    pg.click('#subjectTabs [data-sub="mid"]')
    pg.wait_for_timeout(450)
    rows = pg.eval_on_selector_all("#courseGrid > .mrow.cg-big", "e=>e.slice(0,5).map(x=>x.innerText.replace(/\\n/g,'|'))")
    ok("[%s] 중등 탭 — 교과서 ‘8단원 · 비상(박현숙) 2-1’ · 모의고사 없음 안내 유지" % label,
       rows[1].startswith("교과서|8단원 · 비상(박현숙) 2-1") and rows[2].startswith("모의고사|이 과정에는 모의고사가 없습니다"), rows[:3])
    g = pg.evaluate(GEOM_JS)
    ok("[%s] 중등 탭 같은 그리드 (와이드+2열) · 넘침 0" % label,
       g[0]["w"] > g[1]["w"] and abs(g[1]["y"] - g[2]["y"]) <= 1 and all(c["over"] == 0 for c in g) and
       pg.evaluate("document.documentElement.scrollWidth") <= vw)
    pg.screenshot(path=os.path.join(OUT, "live-%s-home-mid.png" % label))

    pg.click('#subjectTabs [data-sub="hig"]')
    pg.wait_for_timeout(450)
    rows = pg.eval_on_selector_all("#courseGrid > .mrow.cg-big", "e=>e.slice(0,5).map(x=>x.innerText.replace(/\\n/g,'|'))")
    ok("[%s] 고등 탭 — 모의고사 ‘고1·고2·고3 124회차’ · 같은 그리드" % label,
       rows[2].startswith("모의고사|고1·고2·고3 124회차") and pg.evaluate(GEOM_JS)[0]["w"] > pg.evaluate(GEOM_JS)[1]["w"])
    pg.screenshot(path=os.path.join(OUT, "live-%s-home-hig.png" % label))

    pg.click('#subjectTabs [data-sub="ele"]')
    pg.wait_for_timeout(400)
    pg.click('#courseGrid [data-cat="mock"]')
    pg.wait_for_timeout(450)
    ok("[%s] 초등 탭 모의고사 카드 → ‘이 과정에는 모의고사가 없습니다’ + [고등 모의고사 보기]" % label,
       "이 과정에는 모의고사가 없습니다" in pg.inner_text("#courseGrid") and pg.is_visible('#courseGrid [data-goto="mock"]'))
    pg.click("#pickBack")
    pg.wait_for_timeout(400)

    # 문제집 → 알갱이 국어 6학년 → 6-1 1단원 → 묶음 8개
    pg.click('#courseGrid [data-cat="workbook"]')
    pg.wait_for_timeout(400)
    ok("[%s] 문제집 안 — 알갱이 국어 5학년 · 6학년 · 개념·유형 단원" % label,
       [x.split("|")[1].strip() for x in pg.eval_on_selector_all("#courseGrid .mrow", "e=>e.map(x=>x.innerText.replace(/\\n/g,'|'))")][:2]
       == ["알갱이 국어 5학년", "알갱이 국어 6학년"])
    pg.click('#courseGrid [data-elem="6"]')
    pg.wait_for_selector("#elBody .el-ucard", timeout=18000)
    pg.wait_for_timeout(500)
    ok("[%s] 알갱이 국어 6학년 — 제목 · 6-1 단원 6개" % label,
       pg.inner_text("#elTitle") == "알갱이 국어 6학년" and pg.eval_on_selector_all("#elBody .el-ucard", "e=>e.length") == 6 and
       "초등국어캐츠" not in pg.inner_text("#elemView"))
    pg.screenshot(path=os.path.join(OUT, "live-%s-algengi-list.png" % label))
    pg.click('#elBody [data-unit="1"]')
    pg.wait_for_timeout(500)
    gnames = pg.eval_on_selector_all("#elBody .el-grp .el-st b", "e=>e.map(x=>x.innerText)")
    ok("[%s] 6-1 1단원 — 문항별이 아닌 묶음 8개 (권기옥 … + 지문 없이 푸는 문제)" % label,
       len(gnames) == 8 and gnames[0] == "나는 전기문 『권기옥』을 읽었다." and "지문 없이 푸는 문제" in gnames and len(set(gnames)) == 8, gnames)
    first = pg.eval_on_selector("#elBody .el-grp", "e=>e.innerText.replace(/\\n/g,'|')")
    ok("[%s] 묶음 1 — 01~02 · 04~05 · 08~09 · 6문항" % label, "01~02 · 04~05 · 08~09" in first and "6문항" in first, first)
    pg.screenshot(path=os.path.join(OUT, "live-%s-algengi-groups.png" % label))
    ok("[%s] 가로 넘침 0 (묶음 목록)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw)

    pg.click('#elBody [data-group="0"]')
    pg.wait_for_timeout(500)
    stt = pg.evaluate("window.KorElem.state()")
    ok("[%s] 묶음 1 클릭 → 01번 (group 0 · 1/6 · 지문 권기옥)" % label,
       stt["view"] == "solve" and stt["set"] == 0 and stt["qi"] == 0 and stt["group"] == 0 and stt["groups"] == 8 and
       "권기옥" in pg.inner_text(".el-passage") and "1/6" in pg.inner_text("#elSub"))
    pg.fill("#elInp", "『권기옥』")
    pg.click("#elSubmit")
    pg.wait_for_timeout(400)
    ok("[%s] 01번 정답 → 정답이에요" % label,
       pg.evaluate("window.KorElem.state().phase") == "done" and pg.evaluate("window.KorElem.state().ok") is True and "정답이에요" in pg.inner_text(".el-fb"))
    pg.click("#elLec")
    pg.wait_for_timeout(400)
    ok("[%s] 무음 문자강의 열림 — [구·주·개·풀·검] · 빈칸 2개 · audio 없음" % label,
       pg.evaluate("window.KorElem.state().lectureOpen") and
       pg.eval_on_selector_all(".el-lec-step", "e=>e.map(x=>x.getAttribute('data-tag'))") == ["구", "주", "개", "풀", "검"] and
       pg.evaluate("window.KorElem.state().blanks") == 2 and
       pg.evaluate("document.querySelectorAll('#elLecOverlay audio, #elLecOverlay video').length") == 0)
    pg.click(".el-lb[data-st='풀']")
    pg.wait_for_timeout(200)
    pg.click(".el-lb[data-fin='1']")
    pg.wait_for_timeout(200)
    ok("[%s] 문자강의 빈칸 차례대로 열림 (2/2)" % label, pg.evaluate("window.KorElem.state().revealed") == 2)
    pg.click("#elLecClose")
    pg.wait_for_timeout(200)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME, args=["--disable-dev-shm-usage", "--no-sandbox"])
    for label, vw, vh, mob in (("390", 390, 844, True), ("1024", 1024, 768, False)):
        ctx = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2 if mob else 1,
                            is_mobile=mob, has_touch=mob)
        ctx.add_init_script("try{localStorage.setItem('kor.dir.v1','1');}catch(e){}")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        pg.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
        try:
            run(pg, label, vw, vh)
        except Exception as e:   # noqa: BLE001
            ok("[%s] 실행 중 예외 없음" % label, False, repr(e)[:260])
        ok("[%s] 콘솔·페이지 오류 0" % label, len(errs) == 0, errs[:3])
        ctx.close()
    b.close()

print("\n=== 실사이트 5카드 · 알갱이 묶음 목록 : %s ===" % ("전부 통과" if not fails else "실패 %d" % len(fails)))
if fails:
    print(" - " + "\n - ".join(fails))
raise SystemExit(0 if not fails else 1)

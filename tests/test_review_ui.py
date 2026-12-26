# -*- coding: utf-8 -*-
"""390×844 실브라우저 — 🔁 누적오답(시작 복습 · 마무리 오답 테스트 · 학기 보관 · 원장 토글) 검증."""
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
SHOTS = os.path.join(WS, "downloads", "kor-tamsa-review")
PORT = 8821
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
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
time.sleep(0.4)
BASE = "http://127.0.0.1:%d/" % PORT
os.makedirs(SHOTS, exist_ok=True)

errors = []
SEED = """
(async function(){
  var R = window.KorReview, st = R.empty();
  var items = [
    {unitId:'mid-bs-2-1', itemId:'bs21-b01', kind:'blank'},
    {unitId:'mid-bs-2-1', itemId:'bs21-o02', kind:'ox'},
    {unitId:'mid-bs-2-1', itemId:'bs21-q01', kind:'mc'},
    {unitId:'mid-bs-2-1', itemId:'bs21-e01', kind:'essay'}
  ];
  items.forEach(function(x){
    var u = window.KOR_UNITS[x.unitId];
    var tw = R.twinsOf(R.itemOf(u, x.kind, x.itemId));
    R.observe(st, {unitId:x.unitId, itemId:x.itemId, kind:x.kind, term:R.termOfUnit(u), title:u.title, ok:false, twins:tw});
    /* 2026-12-26 차시 기준 — 이번 차시에 바로 복습 대상(nextSessionNo 0)으로 */
    st.items[R.key(x.unitId, x.kind, x.itemId)].nextSessionNo = 0;
  });
  st.seeded = true;
  await window.KorStore.reviewPut(st);
  /* 2026-12-26 #127188 — 국어 기본은 누적오답 OFF 라서, 이 시험 학생은 교과서 단원을 켜 둔다 */
  var s = window.KorStore.session() || {};
  var sid = (s.student && s.student.id) || 'st-minjun';
  await window.KorStore.settingsSaveFor(sid, {reviewTargets:{textbook:true, common:false}});
  return true;
})()
"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 "
                                   "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

    def _on_console(m):
        if m.type != "error":
            return
        if "AudioContext encountered an error" in (m.text or ""):
            return
        errors.append("console:" + m.text)
    pg.on("console", _on_console)

    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(1600)
    ok("0 KorReview 로드", pg.evaluate("typeof window.KorReview") == "object")
    pg.evaluate(SEED)
    pg.wait_for_timeout(300)
    pg.reload(wait_until="load")          # 저장한 큐·설정을 앱이 다시 읽게
    pg.wait_for_timeout(1300)

    # A. 시작 복습
    pg.evaluate("window.KorApp.openUnit('mid-bs-2-1')")
    pg.wait_for_timeout(900)
    ok("A1 시작 복습 화면", pg.query_selector("#rvOverlay") is not None)
    ok("A2 제목", "누적 오답 복습" in pg.inner_text("#rvOverlay .rv-title"))
    ok("A3 4문항", "4" in pg.inner_text("#rvOverlay .rv-prog .no"), pg.inner_text("#rvOverlay .rv-prog .no"))
    pg.screenshot(path=os.path.join(SHOTS, "01-start-review.png"))
    def chip():
        n = pg.query_selector("#rvOverlay .rv-chip.k")
        return n.inner_text() if n else ""

    seen = []
    for _round in range(6):
        if not pg.query_selector("#rvOverlay") or pg.query_selector("[data-rvdone]"):
            break
        k = chip()
        seen.append(k)
        if k == "빈칸":
            btns = pg.query_selector_all("[data-rvblank]")
            ok("A4 빈칸 보기 4개", len(btns) == 4, len(btns))
            wrong = None
            for n in btns:
                if n.inner_text().split(". ", 1)[-1] != "능동":
                    wrong = n
                    break
            (wrong or btns[0]).click()
            pg.wait_for_timeout(400)
            ok("A5 채점 표시", pg.query_selector(".rv-fb") is not None, pg.inner_text("#rvOverlay"))
            ok("A6 정답 안내", "정답 · 능동" in pg.inner_text("#rvOverlay .rv-fb"))
            pg.screenshot(path=os.path.join(SHOTS, "02-review-feedback.png"))
        elif k == "OX":
            pg.click("[data-rvox='1']")
            pg.wait_for_timeout(250)
        elif k == "5지선다":
            pg.click("[data-rvmc='1']")
            pg.wait_for_timeout(250)
        elif k == "서술형":
            pg.fill("#rvEssay", "피동 표현은 행위의 주체를 드러내지 않아 책임을 부각하지 않을 수 있다.")
            pg.click("#rvGrade")
            pg.wait_for_timeout(300)
            pg.screenshot(path=os.path.join(SHOTS, "03-review-essay.png"))
        if pg.query_selector("[data-rvnext]"):
            pg.click("[data-rvnext]")
            pg.wait_for_timeout(300)
    ok("A6b 네 종류 모두 출제", set(seen) == {"OX", "5지선다", "빈칸", "서술형"}, seen)
    ok("A7 복습 완료 화면", "오늘 학습 시작" in pg.inner_text("#rvOverlay"))
    pg.click("[data-rvdone]")
    pg.wait_for_timeout(900)
    ok("A8 오늘 학습으로 진입", pg.evaluate("window.KorApp.state().view") == "lesson",
       pg.evaluate("window.KorApp.state()"))
    ok("A9 하루 한 번 표시", pg.evaluate("(window.KorApp.reviewState()||{}).lastStartDay") ==
       time.strftime("%Y-%m-%d"))

    # B. 마칠 때 마무리 오답 테스트 — 오늘 이 단원에서 틀린 문항을 한 번 더 확인
    pg.evaluate("window.KorApp.previewJump('blank')")
    pg.wait_for_timeout(400)
    picked = pg.evaluate("""(function(){
      var u = KOR_UNITS['mid-bs-2-1'], it = u.blanks[0];
      var nodes = document.querySelectorAll('[data-act=\"blank-pick\"]');
      for (var i=0;i<nodes.length;i++) if (nodes[i].getAttribute('data-v') !== it.answer) { nodes[i].click(); return nodes[i].getAttribute('data-v'); }
      return '';
    })()""")
    pg.wait_for_timeout(600)
    ok("B0 수업 오답 기록", pg.evaluate("KorApp.wrongToday().length") >= 1, pg.evaluate("KorApp.wrongToday()"))
    pg.evaluate("window.KorApp.finish()")
    pg.wait_for_timeout(700)
    has_final = pg.query_selector("#rvOverlay") is not None
    ok("B1 마무리 오답 테스트", has_final, pg.inner_text("#rvOverlay .rv-title") if has_final else "")
    if has_final:
        ok("B2 테스트 제목", "마무리 오답" in pg.inner_text("#rvOverlay .rv-title"))
        pg.screenshot(path=os.path.join(SHOTS, "04-final-test.png"))
        pg.click("[data-rvskip]")
        pg.wait_for_timeout(900)
        ok("B3 결과 화면", pg.evaluate("window.KorApp.state().view") == "report",
           pg.evaluate("window.KorApp.state()"))
        ok("B4 리포트에 테스트 줄", "마무리 오답 테스트" in pg.inner_text("#reportBody"))
        pg.screenshot(path=os.path.join(SHOTS, "05-report.png"))

    # C. 학기 보관 규칙 — 중2-1 교재 오답은 중2-2 학생에게 보관
    ok("C1 학기 코드", pg.evaluate("KorReview.termOfUnit(KOR_UNITS['mid-bs-2-1'])") == "중2-1")
    ok("C2 이전 학기 보관", pg.evaluate("KorReview.keepForTerm('중2-1','중2-2',false)") is False)
    ok("C3 이어 풀기면 출제", pg.evaluate("KorReview.keepForTerm('중2-1','중2-2',true)") is True)

    # D. 원장 화면 — 누적오답 탭 · 학기 선택 · 이어 풀기 토글
    pg2 = ctx.new_page()
    pg2.on("pageerror", lambda e: errors.append("admin pageerror: " + str(e)))
    pg2.goto(BASE + "admin.html?demo=1", wait_until="load")
    pg2.wait_for_timeout(700)
    if pg2.query_selector("#staffLoginBtn"):
        pg2.fill("#staffId", "admin")
        pg2.fill("#staffPin", "2468")
        pg2.click("#staffLoginBtn")
        pg2.wait_for_timeout(1200)
    tab = pg2.query_selector('#adminTabs [data-tab="review"]')
    ok("D1 누적오답 탭", tab is not None)
    tab.click()
    pg2.wait_for_timeout(600)
    ok("D2 학생 카드", len(pg2.query_selector_all("[data-rvcard]")) >= 3,
       len(pg2.query_selector_all("[data-rvcard]")))
    ok("D3 학기 선택", pg2.query_selector("[data-rvterm]") is not None)
    ok("D4 이어 풀기 토글", pg2.query_selector("[data-rvkeep]") is not None)
    ok("D4b 누적오답 대상 토글(교과서·개념)", pg2.query_selector("[data-rvt='st-minjun'][data-cat='textbook']") is not None
       and pg2.query_selector("[data-rvt='st-minjun'][data-cat='common']") is not None)
    ok("D4c 시험 학생은 교과서 단원 ON", pg2.is_checked("[data-rvt='st-minjun'][data-cat='textbook']") is True)
    pg2.screenshot(path=os.path.join(SHOTS, "06-admin-review.png"))
    pg2.check("[data-rvt='st-minjun'][data-cat='common']")
    pg2.wait_for_timeout(900)
    savedt = pg2.evaluate("(window.KorAdmin.state().settings||[]).filter(function(r){return r.student_id==='st-minjun'})[0]")
    ok("D4d 대상 토글 저장", savedt and (savedt.get("value", {}).get("reviewTargets") or {}).get("common") is True, savedt)
    pg2.select_option("[data-rvterm='st-minjun']", "중2-2")
    pg2.wait_for_timeout(900)
    saved = pg2.evaluate("(window.KorAdmin.state().settings||[]).filter(function(r){return r.student_id==='st-minjun'})[0]")
    ok("D5 학기 저장", saved and saved.get("value", {}).get("term") == "중2-2", saved)
    pg2.check("[data-rvkeep='st-minjun']")
    pg2.wait_for_timeout(900)
    saved = pg2.evaluate("(window.KorAdmin.state().settings||[]).filter(function(r){return r.student_id==='st-minjun'})[0]")
    ok("D6 토글 저장", saved and saved.get("value", {}).get("keepPrevGradeReview") is True, saved)

    ok("Z 페이지 오류 없음", not errors, errors[:4])
    b.close()

print("\n%d개 실패" % len(fails) if fails else "\n모두 통과")
sys.exit(1 if fails else 0)

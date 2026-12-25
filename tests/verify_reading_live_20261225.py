# -*- coding: utf-8 -*-
"""📖 국어끝판왕 독서 — 실사이트(korean-academy-web.vercel.app) 검증 (2026-12-25)

  LD_LIBRARY_PATH=/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs \
    TMPDIR=. python3 tests/verify_reading_live_20261225.py

· 390px 폰 · 1280px PC — 실제 배포본에서 책장 5권 · 단계 필터 · 4단계 전체 동작 · 완독 저장 ·
  새로고침 유지 · 콘솔 오류 0 · 가로 넘침 0
· 홈(체험 ?demo=1)의 📖 독서 카드 → reading.html 이동
· 스크린샷 → downloads/kr-reading-20261225/live/
"""
import os

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
WS = os.path.normpath(os.path.join(APP, "..", ".."))
SHOTS = os.path.join(WS, "downloads", "kr-reading-20261225", "live")
BASE = "https://korean-academy-web.vercel.app/"
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
os.makedirs(SHOTS, exist_ok=True)

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


INIT = r"""
(function(){
  try {
    if (!localStorage.getItem('kor.session.v1')) {
      localStorage.setItem('kor.session.v1', JSON.stringify({role:'student', token:'t-live', student:{id:'st-live', name:'김민준', login_id:'minjun'}, at:new Date().toISOString()}));
    }
  } catch(e){}
  window.__spoken = [];
  window.__micText = '음 그러니까 강아지똥이 민들레를 도와줬어요';
  try {
    Object.defineProperty(window, 'SpeechSynthesisUtterance', { configurable: true, writable: true, value: function(t){ this.text = t; this.lang=''; } });
    Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: {
      speak: function(u){ window.__spoken.push({text:u.text, lang:u.lang}); setTimeout(function(){ if (u.onend) u.onend(); }, 5); },
      cancel: function(){}, getVoices: function(){ return [{lang:'ko-KR', name:'한국어'}]; }
    } });
  } catch(e){}
  window.webkitSpeechRecognition = function(){
    var self = this; this.lang=''; this.interimResults=false; this.continuous=false; this.maxAlternatives=1;
    this.start = function(){ setTimeout(function(){ if (self.onresult) self.onresult({results:[[{transcript: window.__micText}]]}); if (self.onend) self.onend(); }, 30); };
    this.stop = function(){}; this.abort = function(){};
  };
  window.SpeechRecognition = window.webkitSpeechRecognition;
})();
"""


def run(pg, label, vw, vh, shots):
    print("\n===== 실사이트 %s (%dx%d) =====" % (label, vw, vh))
    pg.goto(BASE + "reading.html", wait_until="load")
    pg.wait_for_timeout(700)

    ok("[%s] L1 책장 5권" % label, len(pg.query_selector_all("#rdShelf .rd-card")) == 5,
       len(pg.query_selector_all("#rdShelf .rd-card")))
    titles = [t.strip() for t in pg.eval_on_selector_all("#rdShelf .rd-cover-title", "e=>e.map(x=>x.innerText)")]
    ok("[%s] L2 5권 = 강아지똥·마당을 나온 암탉·몽실 언니·아몬드·소나기" % label,
       titles == ["강아지똥", "마당을 나온 암탉", "몽실 언니", "아몬드", "소나기"], titles)
    ok("[%s] L3 외부 이미지 0장 (자체 책표지)" % label, len(pg.query_selector_all("#rdShelf img")) == 0,
       len(pg.query_selector_all("#rdShelf img")))
    ok("[%s] L4 가로 넘침 없음" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "01-shelf-%s.png" % label), full_page=True)

    # 👀 1분 시선 워밍업
    ok("[%s] L4-1 책장 위 1분 시선 워밍업 버튼" % label, pg.is_visible("#rdEyeOpen"))
    pg.click("#rdEyeOpen")
    pg.wait_for_timeout(200)
    tf1 = pg.evaluate("getComputedStyle(document.getElementById('rdEyeDot')).transform")
    ok("[%s] L4-2 워밍업 창 — 60초 · 좌우 애니메이션" % label,
       pg.is_visible("#rdEyeMask") and pg.inner_text("#rdEyeTime") == "60초" and
       pg.evaluate("getComputedStyle(document.getElementById('rdEyeDot')).animationName") == "rd-eye-lr")
    pg.wait_for_timeout(2600)
    tf2 = pg.evaluate("getComputedStyle(document.getElementById('rdEyeDot')).transform")
    ok("[%s] L4-3 점이 움직인다 · 타이머 줄어든다" % label,
       tf1 != tf2 and int(pg.inner_text("#rdEyeTime").replace("초", "")) <= 58, (tf1, tf2, pg.inner_text("#rdEyeTime")))
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "08-warmup-%s.png" % label))
    pg.click("#rdEyeClose")
    pg.wait_for_timeout(200)
    ok("[%s] L4-4 건너뛰기 → 닫힘" % label, pg.evaluate("document.getElementById('rdEyeMask').hidden") is True)

    for fid, expect in (("e1", "강아지똥"), ("e3", "몽실 언니"), ("hig", "소나기")):
        pg.click('.rd-filter[data-filter="%s"]' % fid)
        pg.wait_for_timeout(150)
        ok("[%s] L5 필터 %s → %s" % (label, fid, expect),
           len(pg.query_selector_all("#rdShelf .rd-card")) == 1 and expect in pg.inner_text("#rdShelf .rd-card"))
    pg.click('.rd-filter[data-filter="all"]')
    pg.wait_for_timeout(150)

    # ① 어휘 → ② 퀴즈 → ③ 독후감 → ④ 완독
    pg.click('#rdShelf .rd-card[data-book="gangajittong"]')
    pg.wait_for_timeout(300)
    ok("[%s] L6 ① 핵심 어휘 10개" % label, len(pg.query_selector_all(".rd-word")) == 10)
    pg.click('.rd-word-w[data-say-word="0"]')
    pg.wait_for_timeout(80)
    sp = pg.evaluate("window.__spoken[window.__spoken.length-1]")
    ok("[%s] L7 어휘 탭 → ko-KR 읽어 주기" % label, sp and sp["lang"] == "ko-KR", sp)
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "02-words-%s.png" % label), full_page=True)

    pg.click("#rdWordsNext")
    pg.wait_for_timeout(250)
    ok("[%s] L8 ② 독서 퀴즈 4지선다 · 1/5" % label,
       len(pg.query_selector_all("#rdOpts .rd-opt")) == 4 and "문제 1 / 5" in pg.inner_text(".rd-qtag"))
    ans = pg.evaluate("window.READING_BOOKS.books[0].quiz.map(q=>q.answer)")
    pg.click('#rdOpts .rd-opt[data-opt="%d"]' % ((ans[0] + 1) % 4))
    pg.wait_for_timeout(120)
    ok("[%s] L9 오답 → 즉시 재도전 안내" % label, "다시 한 번" in pg.inner_text("#rdQFeed"))
    pg.click('#rdOpts .rd-opt[data-opt="%d"]' % ans[0])
    pg.wait_for_timeout(120)
    ok("[%s] L10 정답 → 즉시 해설" % label, "정답이에요" in pg.inner_text("#rdQFeed") and "보잘것없다고 여겼" in pg.inner_text("#rdQFeed"))
    for i in range(1, 5):
        pg.click("#rdQuizNext"); pg.wait_for_timeout(160)
        pg.click('#rdOpts .rd-opt[data-opt="%d"]' % ans[i]); pg.wait_for_timeout(120)
    ok("[%s] L11 퀴즈 완료 — 첫 시도 4 / 5" % label, "첫 시도에 4 / 5" in pg.inner_text(".rd-quizdone"))
    bars = pg.eval_on_selector_all(".rd-result .rd-dbar", "e=>e.map(x=>x.getAttribute('data-domain')+'='+x.innerText.replace(/\\n/g,' '))")
    ok("[%s] L11-1 4영역 막대 · 80점 · 60/70 배지 ✅" % label,
       len(bars) == 4 and "80점" in pg.inner_text(".rd-score") and len(pg.query_selector_all(".rd-pass.on")) == 2 and
       any(b.startswith("fact") for b in bars) and any(b.startswith("critical") for b in bars), bars)
    ok("[%s] L11-2 문제의 4영역 태그" % label, pg.is_visible(".rd-domain"))
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "03-quiz-%s.png" % label), full_page=True)

    pg.click("#rdQuizNext")
    pg.wait_for_timeout(300)
    ok("[%s] L12 ③ 독후감 7장 (누가·언제·어디서·무엇을·어떻게·왜·내 생각)" % label,
       pg.eval_on_selector_all(".rd-qcard .rd-qbadge", "e=>e.map(x=>x.innerText.trim())") ==
       ["누가", "언제", "어디서", "무엇을", "어떻게", "왜", "내 생각"])
    before = pg.input_value('.rd-ginput[data-guided-input="0"]')
    pg.click('.rd-qcard[data-qcard="0"] .rd-hintword'); pg.wait_for_timeout(80)
    ok("[%s] L13 💡 힌트 눌러도 입력칸 안 바뀜" % label,
       pg.input_value('.rd-ginput[data-guided-input="0"]') == before)
    pg.fill('.rd-ginput[data-guided-input="6"]', "이 책을 읽고 나는 강아지똥이 참 대단하다고 느꼈어요")
    pg.wait_for_timeout(150)
    ok("[%s] L14 입력 즉시 ✨ 내 독후감 합체" % label, "강아지똥이 참 대단하다고" in pg.inner_text("#rdReportText"))
    pg.evaluate("window.__micText = '음 그러니까 강아지똥이 민들레를 도와줬어요.'")
    pg.click('.rd-qcard[data-qcard="3"] .rd-mic'); pg.wait_for_timeout(300)
    v3 = pg.input_value('.rd-ginput[data-guided-input="3"]')
    ok("[%s] L15 🎤 말하기 → 추임새 정리 후 입력" % label,
       "민들레를 도와줬어요" in v3 and "그러니까" not in v3, v3)
    pg.evaluate("window.__spoken = []")
    pg.click("#rdReportListen"); pg.wait_for_timeout(700)
    sp2 = pg.evaluate("window.__spoken")
    ok("[%s] L16 ▶ 읽어 주기 — 두 문장 ko-KR" % label,
       len(sp2) == 2 and all(x["lang"] == "ko-KR" for x in sp2), sp2)
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "04-report-%s.png" % label), full_page=True)

    pg.click("#rdReportNext")
    pg.wait_for_timeout(300)
    pg.click('#rdStars .rd-star[data-star="5"]'); pg.wait_for_timeout(100)
    ok("[%s] L17 ④ 완독 기록 — 별 5 · 퀴즈 4/5" % label,
       len(pg.query_selector_all("#rdStars .rd-star.on")) == 5 and pg.inner_text("#rdLogQuiz").strip() == "4 / 5")
    ok("[%s] L17-1 완독 기록 — 4영역 막대 · 📋 복사 버튼" % label,
       len(pg.query_selector_all(".rd-logpanel .rd-dbar")) == 4 and pg.is_visible("#rdCopy"))
    pg.click("#rdSave"); pg.wait_for_timeout(500)
    rtxt = pg.evaluate("window.ReadingApp.reportTextOf(window.ReadingStore.allEntries()[0])")
    ok("[%s] L18-1 리포트 글 — 책·단계·점수·4영역·별점·완독일·독후감" % label,
       "강아지똥" in rtxt and "1단계" in rtxt and "80점" in rtxt and "4영역" in rtxt and "5/5" in rtxt and
       "2026년 12월 25일" in rtxt and "내 독후감:" in rtxt, rtxt)
    ok("[%s] L18 💾 내 책장에 저장 안내" % label, "내 책장에 저장했어요" in pg.inner_text("#rdSavedNote"))
    shelf = pg.evaluate("JSON.parse(localStorage.getItem('kr.reading.v1.s.김민준')||'null')")
    ok("[%s] L19 localStorage kr.reading.v1.s.김민준 — 강아지똥 · 별 5 · 첫 시도 4 · 7문장 답" % label,
       shelf and shelf["entries"][0]["bookId"] == "gangajittong" and shelf["entries"][0]["rating"] == 5 and
       shelf["entries"][0]["quiz"]["firstTry"] == 4 and len(shelf["entries"][0]["guided"]) == 7 and
       len(shelf["entries"][0]["report"]) > 30, (shelf or {}).get("entries"))
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "05-log-%s.png" % label), full_page=True)

    pg.click("#rdBack"); pg.wait_for_timeout(300)
    ok("[%s] L19-1 내 책장 4영역 요약 막대 + 기록 영역 칩 + 복사 버튼" % label,
       len(pg.query_selector_all("#rdBookshelf .rd-myreport .rd-dbar")) == 4 and
       len(pg.query_selector_all("#rdBookshelf .rd-logcard .rd-lc-dom")) == 4 and
       len(pg.query_selector_all("#rdBookshelf .rd-logcard [data-copy]")) == 1)
    pg.click("#rdBookshelf .rd-logcard [data-copy]")
    pg.wait_for_timeout(400)
    ok("[%s] L19-2 코카톡 리포트 복사 안내" % label,
       pg.is_visible("#rdToast") and "복사" in pg.inner_text("#rdToast"), pg.inner_text("#rdToast"))
    ok("[%s] L20 책장 ✅ 완독 + 통계(완독 1권·별점 5.0·퀴즈 평균 80%%)" % label,
       len(pg.query_selector_all('#rdShelf .rd-card[data-book="gangajittong"] .rd-done')) == 1 and
       "완독 1권" in pg.inner_text("#rdBookshelf .rd-badges").replace("\n", " ") and
       "80%" in pg.inner_text("#rdBookshelf .rd-badges").replace("\n", " "))
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "06-shelf-done-%s.png" % label), full_page=True)
    pg.reload(wait_until="load"); pg.wait_for_timeout(700)
    ok("[%s] L21 새로고침 뒤에도 ✅ 완독 · 내 책장 1권" % label,
       len(pg.query_selector_all('#rdShelf .rd-card[data-book="gangajittong"] .rd-done')) == 1 and
       len(pg.query_selector_all("#rdBookshelf .rd-logcard")) == 1)
    ok("[%s] L22 새로고침 뒤 가로 넘침 없음" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    for label, vw, vh, mobile in (("390", 390, 844, True), ("1280", 1280, 900, False)):
        ctx = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2 if mobile else 1,
                            is_mobile=mobile, has_touch=mobile)
        ctx.add_init_script(INIT)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        run(pg, label, vw, vh, True)
        ok("[%s] 콘솔·페이지 오류 0" % label, len(errs) == 0, errs[:3])
        ctx.close()

    # 홈 진입 카드 (실사이트 체험 ?demo=1 — ?demo=1 은 원장님 기기에서만 열린다: kor.dir.v1)
    print("\n===== 실사이트 홈 진입 카드 =====")
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx.add_init_script("try{localStorage.setItem('kor.dir.v1','1');}catch(e){}")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    pg.goto(BASE + "index.html?demo=1", wait_until="load")
    pg.wait_for_timeout(2200)
    ok("H1 체험 홈 진입", pg.evaluate("window.KorApp.state().view") == "home", pg.evaluate("window.KorApp.state().view"))
    rows = pg.eval_on_selector_all("#courseGrid .mrow", "e=>e.map(x=>x.innerText.replace(/\\n/g,'|'))")
    ok("H2 기존 첫 타일 그대로 (교과서 → 개념·유형 → 모의고사)",
       len(rows) >= 4 and rows[0].startswith("교과서 단원") and rows[1].startswith("개념·유형 단원") and rows[2].startswith("모의고사"), rows[:4])
    ok("H3 📖 독서 진입 카드 (리드인 스타일 필독서 · 퀴즈 · 독후감)",
       any("📖" in r and "독서" in r and "리드인 스타일 필독서 · 퀴즈 · 독후감" in r for r in rows), rows)
    pg.screenshot(path=os.path.join(SHOTS, "07-home-card-390.png"), full_page=True)
    pg.click('#courseGrid [data-cat="reading"]')
    pg.wait_for_timeout(900)
    ok("H4 카드 탭 → reading.html", "reading.html" in pg.url and len(pg.query_selector_all("#rdShelf .rd-card")) == 5, pg.url)
    ok("H5 홈 카드 콘솔 오류 0", len(errs) == 0, errs[:3])
    ctx.close()
    b.close()

print("\n=== 국어끝판왕 독서 실사이트 검증 : %s ===" % ("전부 통과" if not fails else "실패 %d" % len(fails)))
if fails:
    print(" - " + "\n - ".join(fails))
raise SystemExit(0 if not fails else 1)

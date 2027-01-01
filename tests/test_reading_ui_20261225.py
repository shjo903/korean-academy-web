# -*- coding: utf-8 -*-
"""📖 국어끝판왕 독서 (리드인 스타일 5단계 · 대표 5권) 실브라우저 검증 (2026-12-25)

  LD_LIBRARY_PATH=/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs \
    TMPDIR=. python3 tests/test_reading_ui_20261225.py

· 390px 폰 · 1280px PC — 책장 5권 · 단계 필터 · 4단계 전체 동작(어휘 읽어 주기 · 퀴즈 오답
  재도전/정답 해설/첫 시도 점수 · 독후감 힌트 읽기 전용/말하기 추임새 정리/합체/읽어 주기/
  초안 저장 · 완독 별점·날짜·저장) · 새로고침 유지 · 콘솔 오류 0 · 가로 넘침 0
· 홈 진입 카드(📖 독서) → reading.html 이동 · 관리자 📖 독서 탭 도장 저장·코카톡 리포트 복사
· 스크린샷 → downloads/kr-reading-20261225/local/
"""
import functools
import http.server
import json
import os
import socketserver
import threading
import time
import datetime
_TODAY = datetime.date.today()
TODAY_ISO = _TODAY.isoformat()
TODAY_KO = '%d년 %d월 %d일' % (_TODAY.year, _TODAY.month, _TODAY.day)

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
WS = os.path.normpath(os.path.join(APP, "..", ".."))
SHOTS = os.path.join(WS, "downloads", "kr-reading-20261225", "local")
PORT = 8846
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
os.makedirs(SHOTS, exist_ok=True)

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

INIT = r"""
(function(){
  try {
    if (!localStorage.getItem('kor.session.v1')) {
      localStorage.setItem('kor.session.v1', JSON.stringify({role:'student', token:'t-local', student:{id:'st-test', name:'김민준', login_id:'minjun'}, at:new Date().toISOString()}));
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
    this.start = function(){
      setTimeout(function(){
        if (self.onresult) self.onresult({results:[[{transcript: window.__micText}]]});
        if (self.onend) self.onend();
      }, 30);
    };
    this.stop = function(){}; this.abort = function(){};
  };
  window.SpeechRecognition = window.webkitSpeechRecognition;
})();
"""


def check_overflow(pg, label, vw):
    w = pg.evaluate("document.documentElement.scrollWidth")
    ok("[%s] 가로 넘침 없음 (%d)" % (label, vw), w <= vw, w)


def run_reading(pg, label, vw, vh, shots):
    print("\n===== %s (%dx%d) =====" % (label, vw, vh))
    pg.goto(BASE + "reading.html", wait_until="load")
    pg.wait_for_timeout(500)

    # ---------- 책장 ----------
    ok("[%s] R1 책장 5권" % label, len(pg.query_selector_all("#rdShelf .rd-card")) == 5,
       len(pg.query_selector_all("#rdShelf .rd-card")))
    fl = pg.eval_on_selector_all(".rd-filter", "e=>e.map(x=>x.innerText.trim())")
    ok("[%s] R2 단계 필터 6개 (전체·초등 저·중·고·중등·고등)" % label,
       len(fl) == 6 and fl[0].startswith("전체") and fl[1].startswith("초등 저") and fl[2].startswith("초등 중") and
       fl[3].startswith("초등 고") and fl[4].startswith("중등") and fl[5].startswith("고등"), fl)
    ok("[%s] R3 학생 이름 표시 (김민준님의 책장)" % label, "김민준" in pg.inner_text("#rdName"), pg.inner_text("#rdName"))
    ok("[%s] R4 첫 책 = 강아지똥 · 권정생" % label,
       "강아지똥" in pg.inner_text("#rdShelf .rd-card") and "권정생" in pg.inner_text("#rdShelf .rd-card"))
    ok("[%s] R5 아직 ✅ 완독 0권 · 내 책장 비어 있음" % label,
       len(pg.query_selector_all("#rdShelf .rd-done")) == 0 and "아직 내 책장이 비어" in pg.inner_text("#rdBookshelf"))
    ok("[%s] R6 내 책장 배지 4개(완독·별점·도장·퀴즈 평균)" % label,
       len(pg.query_selector_all("#rdBookshelf .rd-badge")) == 4)
    check_overflow(pg, label + " 책장", vw)
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "01-shelf-%s.png" % label), full_page=True)

    # ---------- 👀 1분 시선 워밍업 ----------
    ok("[%s] E1 책장 위 1분 시선 워밍업 버튼" % label,
       pg.is_visible("#rdEyeOpen") and "1분 시선 워밍업" in pg.inner_text("#rdEyeOpen"))
    pg.click("#rdEyeOpen")
    pg.wait_for_timeout(200)
    ok("[%s] E2 워밍업 창 열림 · 60초 · 좌우 단계" % label,
       pg.is_visible("#rdEyeMask") and pg.inner_text("#rdEyeTime") == "60초" and
       "lr" in (pg.get_attribute("#rdEyeDot", "class") or "") and
       pg.evaluate("getComputedStyle(document.getElementById('rdEyeDot')).animationName") == "rd-eye-lr",
       (pg.inner_text("#rdEyeTime"), pg.get_attribute("#rdEyeDot", "class")))
    tf1 = pg.evaluate("getComputedStyle(document.getElementById('rdEyeDot')).transform")
    pg.wait_for_timeout(3000)
    tf2 = pg.evaluate("getComputedStyle(document.getElementById('rdEyeDot')).transform")
    ok("[%s] E3 점이 실제로 움직인다 (좌우 · 변환값이 바뀜)" % label, tf1 != tf2, (tf1, tf2))
    pg.wait_for_timeout(1200)
    ok("[%s] E4 타이머가 줄어든다 (60 → 58 이하)" % label,
       int(pg.inner_text("#rdEyeTime").replace("초", "")) <= 58, pg.inner_text("#rdEyeTime"))
    ok("[%s] E5 워밍업 창 떠 있어도 가로 넘침 없음" % label,
       pg.evaluate("document.documentElement.scrollWidth") <= vw, pg.evaluate("document.documentElement.scrollWidth"))
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "09-warmup-%s.png" % label))
    pg.evaluate("window.ReadingApp.eye.left = 31")
    pg.wait_for_timeout(1300)
    ok("[%s] E6 30초 뒤 상하 단계로 바뀜" % label,
       "ud" in (pg.get_attribute("#rdEyeDot", "class") or "") and "위아래" in pg.inner_text("#rdEyeGuide"),
       (pg.get_attribute("#rdEyeDot", "class"), pg.inner_text("#rdEyeGuide")))
    pg.click("#rdEyeRestart")
    pg.wait_for_timeout(200)
    ok("[%s] E7 처음부터 다시 — 60초·좌우" % label,
       pg.inner_text("#rdEyeTime") == "60초" and "lr" in (pg.get_attribute("#rdEyeDot", "class") or ""))
    pg.click("#rdEyeClose")
    pg.wait_for_timeout(200)
    ok("[%s] E8 건너뛰기 → 창 닫힘 · 타이머 멈춤" % label,
       pg.evaluate("document.getElementById('rdEyeMask').hidden") is True and
       pg.evaluate("window.ReadingApp.eye.running") is False)

    # 필터
    pg.click('.rd-filter[data-filter="e1"]')
    pg.wait_for_timeout(150)
    ok("[%s] R7 초등 저 필터 → 1권(강아지똥)" % label,
       len(pg.query_selector_all("#rdShelf .rd-card")) == 1 and "강아지똥" in pg.inner_text("#rdShelf .rd-card"))
    pg.click('.rd-filter[data-filter="mid"]')
    pg.wait_for_timeout(150)
    ok("[%s] R8 중등 필터 → 1권(아몬드)" % label,
       len(pg.query_selector_all("#rdShelf .rd-card")) == 1 and "아몬드" in pg.inner_text("#rdShelf .rd-card"))
    pg.click('.rd-filter[data-filter="all"]')
    pg.wait_for_timeout(150)
    ok("[%s] R9 전체 필터 → 5권" % label, len(pg.query_selector_all("#rdShelf .rd-card")) == 5)

    # ---------- 책 펴기 (강아지똥) ----------
    pg.click('#rdShelf .rd-card[data-book="gangajittong"]')
    pg.wait_for_timeout(250)
    ok("[%s] B1 책 머리말 강아지똥 · 권정생" % label,
       pg.inner_text(".rd-hb-title") == "강아지똥" and "권정생" in pg.inner_text(".rd-hb-author"))
    ok("[%s] B2 단계 바 4개" % label, len(pg.query_selector_all("#rdSteps .rd-step")) == 4,
       pg.eval_on_selector_all("#rdSteps .rd-step", "e=>e.map(x=>x.innerText.replace(/\\n/g,' '))"))
    ok("[%s] B3 ① 핵심 어휘 10개" % label, len(pg.query_selector_all(".rd-word")) == 10,
       len(pg.query_selector_all(".rd-word")))
    check_overflow(pg, label + " 어휘", vw)
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "02-words-%s.png" % label), full_page=True)

    # 어휘 탭 → ko-KR 읽어 주기
    pg.click('.rd-word-w[data-say-word="0"]')
    pg.wait_for_timeout(80)
    sp = pg.evaluate("window.__spoken[window.__spoken.length-1]")
    ok("[%s] B4 어휘 탭 → ko-KR 읽어 주기 (단어+뜻)" % label,
       sp and sp["lang"] == "ko-KR" and "똥" in sp["text"] and "찌꺼기" in sp["text"], sp)
    pg.click('.rd-word-ex[data-say-ex="0"]')
    pg.wait_for_timeout(80)
    sp = pg.evaluate("window.__spoken[window.__spoken.length-1]")
    ok("[%s] B5 예문 탭 → ko-KR 예문 읽어 주기" % label,
       sp and sp["lang"] == "ko-KR" and "마당 구석" in sp["text"], sp)

    # ---------- ② 독서 퀴즈 ----------
    pg.click("#rdWordsNext")
    pg.wait_for_timeout(200)
    ok("[%s] Q1 퀴즈 화면 · 4지선다" % label, len(pg.query_selector_all("#rdOpts .rd-opt")) == 4)
    ok("[%s] Q2 문제 1/5 표시" % label, "문제 1 / 5" in pg.inner_text(".rd-qtag"), pg.inner_text(".rd-qtag"))
    ok("[%s] Q3 퀴즈 종류 배지 (사실 확인)" % label, "사실 확인" in pg.inner_text(".rd-qkind"), pg.inner_text(".rd-qkind"))
    ok("[%s] Q3-1 4영역 태그 (📌 사실)" % label,
       pg.is_visible(".rd-domain") and "사실" in pg.inner_text(".rd-domain") and
       pg.get_attribute(".rd-domain", "data-domain") == "fact",
       (pg.inner_text(".rd-domain") if pg.query_selector(".rd-domain") else "none"))

    # 문제 1: 일부러 오답 → 재도전 안내 → 정답
    d = pg.evaluate("window.READING_BOOKS.books[0].quiz.map(q=>q.answer)")
    wrong = (d[0] + 1) % 4
    pg.click('#rdOpts .rd-opt[data-opt="%d"]' % wrong)
    pg.wait_for_timeout(120)
    ok("[%s] Q4 오답 → 즉시 재도전 안내" % label,
       pg.is_visible("#rdQFeed") and "다시 한 번" in pg.inner_text("#rdQFeed") and "rd-qfeed no" in pg.get_attribute("#rdQFeed", "class"),
       pg.inner_text("#rdQFeed") if pg.is_visible("#rdQFeed") else "(hidden)")
    ok("[%s] Q5 오답 뒤에도 다른 보기 다시 고를 수 있음" % label,
       len(pg.query_selector_all("#rdOpts .rd-opt:not([disabled])")) == 3)
    pg.click('#rdOpts .rd-opt[data-opt="%d"]' % d[0])
    pg.wait_for_timeout(120)
    ok("[%s] Q6 정답 → 즉시 해설" % label,
       "정답이에요" in pg.inner_text("#rdQFeed") and "보잘것없다고 여겼" in pg.inner_text("#rdQFeed"), pg.inner_text("#rdQFeed"))
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "03-quiz-%s.png" % label), full_page=True)
    check_overflow(pg, label + " 퀴즈", vw)

    # 나머지 4문항 정답 → 완료 (첫 시도 4/5)
    for i in range(1, 5):
        pg.click("#rdQuizNext")
        pg.wait_for_timeout(150)
        ok("[%s] Q7-%d 문제 %d/5" % (label, i + 1, i + 1), ("문제 %d / 5" % (i + 1)) in pg.inner_text(".rd-qtag"), pg.inner_text(".rd-qtag"))
        pg.click('#rdOpts .rd-opt[data-opt="%d"]' % d[i])
        pg.wait_for_timeout(120)
    ok("[%s] Q8 퀴즈 완료 — 첫 시도에 4 / 5" % label,
       "첫 시도에 4 / 5" in pg.inner_text(".rd-quizdone"), pg.inner_text(".rd-quizdone") if pg.query_selector(".rd-quizdone") else "(none)")
    ok("[%s] Q9 점 표시 5개 모두 초록 · 첫 시도 점수 [false,true,true,true,true]" % label,
       len(pg.query_selector_all(".rd-qtag .dot.ok")) == 5 and len(pg.query_selector_all(".rd-qtag .dot")) == 5 and
       pg.evaluate("window.ReadingApp.state.quiz.firstTry") == [False, True, True, True, True] and
       pg.evaluate("window.ReadingApp.state.quiz.firstTry.filter(function(x){return x===true;}).length") == 4,
       pg.evaluate("window.ReadingApp.state.quiz.firstTry"))
    # 점수 · 통과 기준 배지 · 4영역 막대
    ok("[%s] Q10 점수와 통과·노트 배지 (4/5 · 80점 · 둘 다 ✅)" % label,
       "80점" in pg.inner_text(".rd-score") and
       len(pg.query_selector_all(".rd-pass.on")) == 2 and
       "60점↑ 통과" in pg.inner_text(".rd-result") and "70점↑ 독서노트 완성 추천" in pg.inner_text(".rd-result"),
       pg.inner_text(".rd-result") if pg.query_selector(".rd-result") else "no result panel")
    bars = pg.eval_on_selector_all(".rd-result .rd-dbar", "e=>e.map(x=>x.getAttribute('data-domain')+'='+x.innerText.replace(/\\n/g,' '))")
    ok("[%s] Q11 4영역 막대 — 어휘1/1 · 사실0/1 · 추론2/2 · 비판1/1" % label,
       len(bars) == 4 and any(b.startswith("vocab") and "100%" in b for b in bars) and
       any(b.startswith("fact") and "0%" in b for b in bars) and
       any(b.startswith("inference") and "100%" in b for b in bars) and
       any(b.startswith("critical") and "100%" in b for b in bars), bars)
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "03b-result-%s.png" % label), full_page=True)
    check_overflow(pg, label + " 퀴즈 결과", vw)

    # ---------- ③ 독후감 ----------
    pg.click("#rdQuizNext")
    pg.wait_for_timeout(250)
    ok("[%s] W1 독후감 7장" % label, len(pg.query_selector_all(".rd-qcard")) == 7,
       len(pg.query_selector_all(".rd-qcard")))
    badges = pg.eval_on_selector_all(".rd-qcard .rd-qbadge", "e=>e.map(x=>x.innerText.trim())")
    ok("[%s] W2 육하원칙 + 내 생각 배지" % label, badges == ["누가", "언제", "어디서", "무엇을", "어떻게", "왜", "내 생각"], badges)
    v0 = pg.input_value('.rd-ginput[data-guided-input="0"]')
    ok("[%s] W3 starter 미리 채움" % label, v0 == "이 이야기의 주인공은 강아지똥이에요.", v0)
    first_inp = pg.evaluate("document.querySelector('.rd-ginput[data-guided-input=\"0\"]').value")
    pg.click('.rd-qcard[data-qcard="0"] .rd-hintword')
    pg.wait_for_timeout(80)
    ok("[%s] W4 💡 힌트 낱말(span) 눌러도 입력칸 안 바뀜" % label,
       pg.evaluate("document.querySelector('.rd-ginput[data-guided-input=\"0\"]').value") == first_inp and
       pg.evaluate("document.querySelector('.rd-qcard[data-qcard=\"0\"] .rd-hintword').tagName") == "SPAN")
    pg.click('.rd-qcard[data-qcard="0"] .rd-qhint')
    pg.wait_for_timeout(60)
    ok("[%s] W5 💡 힌트 문장 눌러도 입력칸 안 바뀜" % label,
       pg.evaluate("document.querySelector('.rd-ginput[data-guided-input=\"0\"]').value") == first_inp)
    ok("[%s] W6 아직 독후감 비어 있음(합체 전)" % label,
       pg.evaluate("window.ReadingApp.reportSents().length") == 0 and
       "위 7가지 질문에" in pg.inner_text("#rdReportText"), pg.inner_text("#rdReportText")[:40])

    # 입력 즉시 합체
    ta = '.rd-ginput[data-guided-input="6"]'
    pg.fill(ta, "이 책을 읽고 나는 강아지똥이 참 대단하다고 느꼈어요")
    pg.wait_for_timeout(120)
    ok("[%s] W7 입력 즉시 ✨ 내 독후감 합체" % label,
       "강아지똥이 참 대단하다고" in pg.inner_text("#rdReportText") and
       pg.evaluate("window.ReadingApp.mergedText()").endswith("느꼈어요."), pg.inner_text("#rdReportText"))
    ok("[%s] W8 ✨ 내 독후감 완성! 제목" % label, "✨ 내 독후감 완성!" in pg.inner_text("#rdReportHead, .rd-report-head"))

    # 🎤 말하기 — 추임새('음 그러니까') 자동 정리
    pg.evaluate("window.__micText = '음 그러니까 강아지똥이 민들레를 도와줬어요.'")
    pg.click('.rd-qcard[data-qcard="3"] .rd-mic')
    pg.wait_for_timeout(250)
    v3 = pg.input_value('.rd-ginput[data-guided-input="3"]')
    ok("[%s] W9 🎤 말하기 → 추임새 자동 정리 후 붙임" % label,
       "강아지똥이 민들레를 도와줬어요" in v3 and "그러니까" not in v3 and not v3.startswith("음 "), v3)
    ok("[%s] W10 말하기 뒤 합체 문단에도 반영" % label,
       "민들레를 도와줬어요" in pg.inner_text("#rdReportText"), pg.inner_text("#rdReportText")[:120])
    ok("[%s] W11 cleanSpeech 규칙" % label,
       pg.evaluate("window.ReadingApp.cleanSpeech('어 음 그 저기 오늘은 재미있었어요')") == "오늘은 재미있었어요",
       pg.evaluate("window.ReadingApp.cleanSpeech('어 음 그 저기 오늘은 재미있었어요')"))

    # ▶ 읽어 주기 (문장별 ko-KR 순차)
    pg.evaluate("window.__spoken = []")
    pg.click("#rdReportListen")
    pg.wait_for_timeout(700)
    sp2 = pg.evaluate("window.__spoken")
    n_sent = pg.evaluate("window.ReadingApp.reportSents().length")
    ok("[%s] W12 ▶ 읽어 주기 — 문장 %d개 ko-KR 순차" % (label, n_sent),
       len(sp2) == n_sent and n_sent == 2 and all(x["lang"] == "ko-KR" for x in sp2), sp2)
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "04-report-%s.png" % label), full_page=True)
    check_overflow(pg, label + " 독후감", vw)

    # 초안 자동 저장
    pg.wait_for_timeout(500)
    dr = pg.evaluate("JSON.parse(localStorage.getItem('kr.reading.v1.draft.김민준')||'{}')")
    ok("[%s] W13 초안 자동 저장 (kr.reading.v1.draft.김민준)" % label,
       bool(dr.get("gangajittong")) and len(dr["gangajittong"].get("guided", [])) == 7, list(dr.keys()))
    ok("[%s] W14 초안 저장됨 표시" % label, "초안 저장됨" in pg.inner_text("#rdDraftNote"), pg.inner_text("#rdDraftNote"))

    # ---------- ④ 완독 기록 ----------
    pg.click("#rdReportNext")
    pg.wait_for_timeout(250)
    ok("[%s] L1 별점 별 5개" % label, len(pg.query_selector_all("#rdStars .rd-star")) == 5)
    ok("[%s] L2 퀴즈 첫 시도 4 / 5 · 독후감 2 / 7문장" % label,
       pg.inner_text("#rdLogQuiz").strip() == "4 / 5" and "2 / 7문장" in pg.inner_text("#rdLogReport"),
       (pg.inner_text("#rdLogQuiz"), pg.inner_text("#rdLogReport")))
    pg.click('#rdStars .rd-star[data-star="5"]')
    pg.wait_for_timeout(80)
    ok("[%s] L3 별 5개 켜짐" % label, len(pg.query_selector_all("#rdStars .rd-star.on")) == 5 and "5 / 5" in pg.inner_text("#rdStarNote"))
    ok("[%s] L4 완독 날짜 기본값 오늘" % label, pg.input_value("#rdDate") == TODAY_ISO, pg.input_value("#rdDate"))
    pg.click("#rdSave")
    pg.wait_for_timeout(450)
    ok("[%s] L4-1 완독 기록에 점수·통과 배지·4영역 막대" % label,
       "80점" in pg.inner_text(".rd-logpanel") and len(pg.query_selector_all(".rd-logpanel .rd-dbar")) == 4 and
       len(pg.query_selector_all(".rd-logpanel .rd-pass.on")) == 2)
    ok("[%s] L4-2 📋 코카톡 리포트 복사 버튼 (완독 기록)" % label, pg.is_visible("#rdCopy"))
    ok("[%s] L5 💾 저장 → 안내 문구" % label,
       pg.is_visible("#rdSavedNote") and "내 책장에 저장했어요" in pg.inner_text("#rdSavedNote"), pg.inner_text("#rdSavedNote"))
    shelf = pg.evaluate("JSON.parse(localStorage.getItem('kr.reading.v1.s.김민준')||'null')")
    e0 = (shelf or {}).get("entries", [{}])[0]
    ok("[%s] L6 localStorage kr.reading.v1.s.김민준 저장" % label,
       shelf and len(shelf["entries"]) == 1 and e0.get("bookId") == "gangajittong" and e0.get("rating") == 5 and
       e0.get("quiz", {}).get("firstTry") == 4 and e0.get("quiz", {}).get("total") == 5 and
       len(e0.get("guided", [])) == 7 and len(e0.get("report", "")) > 30 and e0.get("status") == "pending",
       {k: e0.get(k) for k in ("bookId", "rating", "quiz", "status")})
    ok("[%s] L7 저장 뒤 초안 지움" % label,
       pg.evaluate("JSON.parse(localStorage.getItem('kr.reading.v1.draft.김민준')||'{}').gangajittong") is None)
    ok("[%s] L8 완독 기록 아래 내 책장 1권" % label, len(pg.query_selector_all(".rd-logcard")) == 1)
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "05-log-%s.png" % label), full_page=True)
    check_overflow(pg, label + " 완독 기록", vw)

    # ---------- 책장으로 → ✅ 완독 · 통계 · 새로고침 유지 ----------
    pg.click("#rdBack")
    pg.wait_for_timeout(250)
    ok("[%s] S1 책장에 ✅ 완독 표시" % label,
       len(pg.query_selector_all('#rdShelf .rd-card[data-book="gangajittong"] .rd-done')) == 1)
    btxt = pg.inner_text("#rdBookshelf .rd-badges").replace("\n", " ")
    ok("[%s] S2 내 책장 통계 — 완독 1권 · 별점 5.0 · 도장 0 · 퀴즈 평균 80%%" % label,
       "완독 1권" in btxt and "별점 5.0" in btxt and "도장 0" in btxt and "퀴즈 평균 80%" in btxt, btxt)
    ok("[%s] S3 내 책장에 기록 카드 1장(별점·퀴즈·독후감)" % label,
       len(pg.query_selector_all("#rdBookshelf .rd-logcard")) == 1 and
       "첫 시도 4/5" in pg.inner_text("#rdBookshelf .rd-logcard") and "강아지똥이 참 대단하다고" in pg.inner_text("#rdBookshelf .rd-logcard"))
    mybars = pg.eval_on_selector_all("#rdBookshelf .rd-myreport .rd-dbar", "e=>e.map(x=>x.getAttribute('data-domain')+'='+x.innerText.replace(/\\n/g,' '))")
    ok("[%s] S3-1 내 책장 4영역 요약 막대 + 기록의 영역 칩" % label,
       len(mybars) == 4 and all(any(b.startswith(k) for b in mybars) for k in ("vocab", "fact", "inference", "critical")) and
       any("2/2" in b for b in mybars) and len(pg.query_selector_all("#rdBookshelf .rd-logcard .rd-lc-dom")) == 4, mybars)
    ok("[%s] S3-2 기록마다 📋 코카톡 리포트 복사 버튼" % label,
       len(pg.query_selector_all("#rdBookshelf .rd-logcard [data-copy]")) == 1)
    if shots:
        pg.screenshot(path=os.path.join(SHOTS, "06-shelf-done-%s.png" % label), full_page=True)

    # ---------- 📋 코카톡 리포트 복사 ----------
    pg.click("#rdBookshelf .rd-logcard [data-copy]")
    pg.wait_for_timeout(400)
    ok("[%s] C1 복사 → \"코카톡 리포트를 복사했어요\" 안내" % label,
       pg.is_visible("#rdToast") and "복사" in pg.inner_text("#rdToast"), pg.inner_text("#rdToast"))
    clip = ""
    try:
        clip = pg.evaluate("navigator.clipboard.readText()")
    except Exception:
        clip = ""
    rtxt = pg.evaluate("window.ReadingApp.reportTextOf(window.ReadingStore.allEntries()[0])")
    ok("[%s] C2 리포트 글 — 책·단계·퀴즈점수·4영역·별점·완독일·독후감" % label,
       "강아지똥" in rtxt and "1단계" in rtxt and "4/5" in rtxt and "80점" in rtxt and
       "4영역" in rtxt and "어휘" in rtxt and "5/5" in rtxt and TODAY_KO in rtxt and "내 독후감:" in rtxt, rtxt)
    ok("[%s] C3 복사된 글자도 같은 리포트" % label, (not clip) or clip.strip() == rtxt.strip(), clip[:80])

    pg.reload(wait_until="load")
    pg.wait_for_timeout(500)
    ok("[%s] S4 새로고침 뒤에도 ✅ 완독 유지" % label,
       len(pg.query_selector_all('#rdShelf .rd-card[data-book="gangajittong"] .rd-done')) == 1 and
       len(pg.query_selector_all("#rdBookshelf .rd-logcard")) == 1)
    ok("[%s] S5 새로고침 뒤에도 완독 1권 통계" % label, "완독 1권" in pg.inner_text("#rdBookshelf .rd-badges").replace("\n", " "))

    # 다시 열면 저장된 독후감·퀴즈 그대로
    pg.click('#rdShelf .rd-card[data-book="gangajittong"]')
    pg.wait_for_timeout(200)
    pg.click('#rdSteps .rd-step[data-step="3"]')
    pg.wait_for_timeout(200)
    ok("[%s] S6 다시 열면 저장된 독후감 그대로" % label,
       "강아지똥이 참 대단하다고" in pg.inner_text("#rdReportText"))
    pg.click('#rdSteps .rd-step[data-step="4"]')
    pg.wait_for_timeout(200)
    ok("[%s] S7 다시 열면 별점 5 · 저장된 기록" % label,
       len(pg.query_selector_all("#rdStars .rd-star.on")) == 5 and "다시 저장" in pg.inner_text("#rdSave"))

    # ---------- 5권 모두 4단계 렌더 ----------
    for bid in ["gangajittong", "madang", "mongsil", "almond", "sonagi"]:
        pg.evaluate("window.ReadingApp.openBook('%s')" % bid)
        pg.wait_for_timeout(120)
        nw = len(pg.query_selector_all(".rd-word"))
        pg.evaluate("window.ReadingApp.goStep(2)")
        pg.wait_for_timeout(120)
        nq = len(pg.query_selector_all("#rdOpts .rd-opt"))
        pg.evaluate("window.ReadingApp.goStep(3)")
        pg.wait_for_timeout(120)
        nr = len(pg.query_selector_all(".rd-qcard"))
        pg.evaluate("window.ReadingApp.goStep(4)")
        pg.wait_for_timeout(120)
        ns = len(pg.query_selector_all("#rdStars .rd-star"))
        ok("[%s] ALL %s — 어휘10 · 보기4 · 질문7 · 별5" % (label, bid),
           nw == 10 and nq == 4 and nr == 7 and ns == 5, (nw, nq, nr, ns))
    pg.evaluate("window.ReadingApp.backToShelf()")
    pg.wait_for_timeout(150)
    check_overflow(pg, label + " 마무리", vw)
    return pg


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)

    # ---------- 390 폰 (학생 세션 심음) ----------
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    pg.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    run_reading(pg, "390", 390, 844, True)
    ok("[390] 콘솔·페이지 오류 0", len(errors) == 0, errors[:3])

    # ---------- 관리자 📖 독서 탭 (같은 브라우저 저장소의 기록을 본다) ----------
    print("\n===== 관리자 📖 독서 탭 =====")
    pg2 = ctx.new_page()
    errs2 = []
    pg2.on("pageerror", lambda e: errs2.append("pageerror: " + str(e)))
    pg2.on("console", lambda m: errs2.append("console:" + m.text) if m.type == "error" else None)
    pg2.goto(BASE + "admin.html?demo=1", wait_until="load")
    pg2.wait_for_timeout(1000)
    if pg2.evaluate("document.getElementById('adminView').hidden"):
        pg2.fill("#staffId", "admin"); pg2.fill("#staffPin", "2468"); pg2.click("#staffLoginBtn")
        pg2.wait_for_timeout(1200)
    ok("AD1 선생님 화면 진입", not pg2.evaluate("document.getElementById('adminView').hidden"))
    ok("AD2 📖 독서 탭 버튼", bool(pg2.query_selector('#adminTabs [data-tab="reading"]')))
    pg2.click('#adminTabs [data-tab="reading"]')
    pg2.wait_for_timeout(300)
    ok("AD3 독서 탭 열림(다른 탭은 숨김)", (not pg2.evaluate("document.getElementById('tabReading').hidden")) and pg2.evaluate("document.getElementById('tabReview').hidden"))
    ok("AD4 학생 완독 기록 카드 1장 (김민준 · 강아지똥)", len(pg2.query_selector_all("#readingAdminBody .rd-ad-card")) == 1 and
       "김민준" in pg2.inner_text("#readingAdminBody .rd-ad-card") and "강아지똥" in pg2.inner_text("#readingAdminBody .rd-ad-card"))
    ok("AD5 도장 3종 버튼", pg2.eval_on_selector_all("#readingAdminBody .rd-ad-stamp", "e=>e.map(x=>x.innerText.trim())") ==
       ["최고예요! 🌟", "잘했어요! 👍", "멋진 도전! 💪"])
    pg2.click('#readingAdminBody .rd-ad-stamp[data-stamp="best"]')
    pg2.wait_for_timeout(120)
    pg2.fill('#readingAdminBody .rd-ad-comment', "강아지똥의 마음을 잘 헤아렸어요!")
    pg2.wait_for_timeout(80)
    pg2.click('#readingAdminBody [data-save]')
    pg2.wait_for_timeout(300)
    shelf = pg2.evaluate("JSON.parse(localStorage.getItem('kr.reading.v1.s.김민준')||'null')")
    e0 = shelf["entries"][0]
    ok("AD6 원클릭 도장 저장 → 승인 · 최고예요! 🌟 · 칭찬",
       e0.get("status") == "approved" and e0.get("stamp") == "best" and e0.get("comment") == "강아지똥의 마음을 잘 헤아렸어요!",
       {k: e0.get(k) for k in ("status", "stamp", "comment")})
    ok("AD7 도장 완료 표시", "도장 완료" in pg2.inner_text("#readingAdminBody .rd-ad-card"))
    rtxt = pg2.evaluate("(function(){var a=window.ReadingStore.allEntries()[0]; return window.KorReadingAdmin.reportText(a);})()")
    ok("AD8 코카톡 리포트 글 (학생·책·별점·퀴즈·독후감·도장)",
       "김민준" in rtxt and "강아지똥" in rtxt and "5/5" in rtxt and "4/5" in rtxt and "내 독후감:" in rtxt and "최고예요! 🌟" in rtxt, rtxt)
    ok("AD9 복사 버튼", bool(pg2.query_selector('#readingAdminBody [data-copy]')))
    ok("AD10 관리자 탭 콘솔 오류 0", len(errs2) == 0, errs2[:3])
    pg2.screenshot(path=os.path.join(SHOTS, "07-admin-reading.png"), full_page=True)

    # 학생 화면에 도장이 보인다
    pg.goto(BASE + "reading.html", wait_until="load")
    pg.wait_for_timeout(500)
    ok("AD11 학생 책장에 선생님 도장 표시", "최고예요! 🌟" in pg.inner_text("#rdBookshelf") and "강아지똥의 마음을 잘 헤아렸어요!" in pg.inner_text("#rdBookshelf"))
    ok("AD12 도장 뒤 도장 1 통계", "도장 1" in pg.inner_text("#rdBookshelf .rd-badges").replace("\n", " "))
    ctx.close()

    # ---------- 1280 PC ----------
    ctx2 = b.new_context(viewport={"width": 1280, "height": 900})
    ctx2.add_init_script(INIT)
    pg3 = ctx2.new_page()
    errors3 = []
    pg3.on("pageerror", lambda e: errors3.append("pageerror: " + str(e)))
    pg3.on("console", lambda m: errors3.append("console:" + m.text) if m.type == "error" else None)
    run_reading(pg3, "1280", 1280, 900, True)
    ok("[1280] 콘솔·페이지 오류 0", len(errors3) == 0, errors3[:3])
    ctx2.close()

    # ---------- 홈 진입 카드 (세션 없이 ?demo=1 체험 홈) ----------
    print("\n===== 홈 진입 카드 → reading.html =====")
    ctx3 = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg4 = ctx3.new_page()
    errs4 = []
    pg4.on("pageerror", lambda e: errs4.append("pageerror: " + str(e)))
    pg4.on("console", lambda m: errs4.append("console:" + m.text) if m.type == "error" else None)
    pg4.goto(BASE + "index.html?demo=1", wait_until="load")
    pg4.wait_for_timeout(1800)
    ok("H1 데모 홈 진입", pg4.evaluate("window.KorApp.state().view") == "home", pg4.evaluate("window.KorApp.state().view"))
    rows = pg4.eval_on_selector_all("#courseGrid .mrow", "e=>e.map(x=>x.innerText.replace(/\\n/g,'|'))")
    ok("H2 홈 5카드 순서 (문제집 → 교과서 → 모의고사 → 중간기말기출 → 학교 학습지)",
       len(rows) >= 5 and rows[0].startswith("문제집|") and rows[1].startswith("교과서|") and rows[2].startswith("모의고사|") and
       rows[3].startswith("중간기말기출|") and rows[4].startswith("학교 학습지|"), rows[:6])
    ok("H3 📖 독서 진입 카드 (리드인 스타일 필독서 · 퀴즈 · 독후감)",
       any("📖" in r and "독서" in r and "리드인 스타일 필독서 · 퀴즈 · 독후감" in r for r in rows), rows)
    ok("H4 홈 카드 독서 — 5카드·전체 단원·영역별 다음 · 보조 줄 앞", len(rows) > 7 and "📖" in rows[7] and "독서" in rows[7] and "리드인" in rows[7], rows[:9])
    pg4.screenshot(path=os.path.join(SHOTS, "08-home-card-390.png"), full_page=True)
    pg4.click('#courseGrid [data-cat="reading"]')
    pg4.wait_for_timeout(700)
    ok("H5 카드 탭 → reading.html 이동", "reading.html" in pg4.url, pg4.url)
    ok("H6 책장 5권 · 체험 학생 이름(김민준님의 책장)", len(pg4.query_selector_all("#rdShelf .rd-card")) == 5 and "님의 책장" in pg4.inner_text("#rdName"), pg4.inner_text("#rdName"))
    ok("H7 홈 카드·이동 콘솔 오류 0", len(errs4) == 0, errs4[:3])
    ctx3.close()
    b.close()

print("\n=== 국어끝판왕 독서 실브라우저 검증 : %s ===" % ("전부 통과" if not fails else "실패 %d" % len(fails)))
if fails:
    print(" - " + "\n - ".join(fails))
raise SystemExit(0 if not fails else 1)

# -*- coding: utf-8 -*-
"""🎤 마이크 모드(ko-KR) · 추임새 자동 제거 · ✨ 오타 다듬기 — 국어끝판왕 실브라우저 검증 (2026-12-24)

원장님 확정 규격
  · 상단(학습 화면 머리줄)에 🎤 마이크 모드 토글 버튼 딱 1개 · localStorage('koMicMode') 로 끄기 전까지 유지
  · ON 에서 어떤 한국어 입력칸(input type=text / textarea)이든 터치하면 SpeechRecognition(ko-KR) 이 켜지고
    그 칸에 '🎤 듣는 중…' 이 붙는다 → 말하면 그대로 입력 (키보드 타이핑·수정은 항상 100% 가능)
  · 1단계 즉시 자동 정리 — 독립 추임새(음·어·그·아·있잖아·저기·뭐지·그러니까) · 연속 공백 · 더듬기만 제거,
    실제 의미 단어·핵심 용어는 절대 변경 금지
  · 2단계 ✨ 오타 다듬기 — 입력칸 근처 1개(마이크 ON + 글자 있을 때만) · 규칙 기반 맞춤법/띄어쓰기/기호
    (+ 서버 MIC_POLISH_ENDPOINT 연결 시 AI 다듬기 자동 활성화 · 프론트에 API 키 없음 · 뜻이 달라지면 버림)
  · 미지원 브라우저 / 권한 거부는 1줄 토스트

실행:
  LD_LIBRARY_PATH=/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs \
    TMPDIR=. python3 tests/test_mic_mode_20261224.py
  (LD_LIBRARY_PATH 가 없으면 스크립트가 브라우저 실행 환경에 직접 붙여 준다)
그림: downloads/ko-mic-mode-20261224/
"""
import functools
import http.server
import os
import re
import socketserver
import sys
import threading
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
WS = os.path.normpath(os.path.join(APP, "..", ".."))
SHOTS = os.path.join(WS, "downloads", "ko-mic-mode-20261224")
PORT = 8861
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
UNIT = "ele-vocab"

os.makedirs(SHOTS, exist_ok=True)
fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


def read(p):
    return open(os.path.join(APP, p), encoding="utf-8").read()


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=lambda: socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP)).serve_forever(),
                 daemon=True).start()
time.sleep(0.5)
BASE = "http://127.0.0.1:%d/" % PORT

MOCK = """
window.__micMock = { instances: [], last: null };
class MockSR {
  constructor(){
    this.lang=''; this.continuous=false; this.interimResults=false; this.maxAlternatives=0;
    this.started=false; this.onstart=null; this.onresult=null; this.onerror=null; this.onend=null;
    window.__micMock.instances.push(this); window.__micMock.last=this;
  }
  start(){ this.started=true; if (this.onstart) this.onstart(); }
  stop(){ if(!this.started) return; this.started=false; if(this.onend) this.onend(); }
  abort(){ if(!this.started) return; this.started=false; if(this.onend) this.onend(); }
  emit(parts){
    var results = parts.map(function(p){ var a=[{transcript:p.t, confidence:0.9}]; a.isFinal=!!p.final; return a; });
    results.item = function(i){ return this[i]; };
    if (this.onresult) this.onresult({ resultIndex: 0, results: results });
  }
  fail(err){
    if (this.onerror) this.onerror({ error: err || 'not-allowed' });
    this.started=false; if (this.onend) this.onend();
  }
}
window.SpeechRecognition = MockSR; window.webkitSpeechRecognition = MockSR;
"""

errors = []


def wire(pg):
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

    def _on_console(m):
        if m.type != "error":
            return
        if "AudioContext encountered an error" in (m.text or ""):
            return
        errors.append("console:" + m.text)
    pg.on("console", _on_console)


# =========================================================================
# 0. 정적 검사
# =========================================================================
src = read("js/mic-mode.js")
idx = read("index.html")
cfg = read("config.js")
ok("S1 js/mic-mode.js 로드 · student.js 앞", 'src="js/mic-mode.js?v=20261226a"' in idx and
   idx.index('js/mic-mode.js') < idx.index('js/student.js'))
ok("S2 ko-KR · localStorage 키 koMicMode", "rec.lang = 'ko-KR'" in src and "KEY = 'koMicMode'" in src)
ok("S3 SpeechRecognition / webkitSpeechRecognition 둘 다", "SpeechRecognition" in src and "webkitSpeechRecognition" in src)
ok("S4 프론트에 API 키 하드코딩 없음", not re.search(r"AIza[0-9A-Za-z_\-]{10,}|api[_-]?key\s*[:=]\s*['\"][^'\"]+|Bearer\s+[A-Za-z0-9._\-]{10,}", src))
ok("S5 AI 다듬기 엔드포인트 기본 빈 값(서버 연결 시 자동 활성화)", "MIC_POLISH_ENDPOINT: ''" in cfg and "MIC_POLISH_ENDPOINT" in src)
ok("S6 1단계 cleanVoice · 2단계 polish · guardSameMeaning", "function cleanVoice" in src and "function polish(" in src and "function guardSameMeaning" in src)
ok("S7 서버 응답 가드(뜻 변경 금지) · AbortController 6초 제한", "if (sim < 0.6) return false;" in src and "6000" in src)
ok("S8 빈칸마다 마이크 버튼을 만들지 않는다(토글 1개만)", src.count("micModeBtn") >= 1 and "querySelectorAll" not in src.split("function ensureDock")[0])

# =========================================================================
# 브라우저 검증
# =========================================================================
ENV = None
if not os.environ.get("LD_LIBRARY_PATH") and os.path.isdir("/workspace/work/tamsa-mobile-check/libs"):
    ENV = dict(os.environ)
    ENV["LD_LIBRARY_PATH"] = "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs"

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, env=ENV) if ENV else p.chromium.launch(executable_path=CHROME)

    # ---------------- A. 390×844 모바일 ----------------
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    ctx.add_init_script(MOCK)
    pg = ctx.new_page()
    wire(pg)
    pg.goto(BASE + "?demo=1&unit=" + UNIT, wait_until="load")
    pg.wait_for_timeout(1800)
    pg.evaluate("window.KorApp.previewJump('essay')")
    pg.wait_for_timeout(600)

    ok("A1 서술형 입력칸(essayInput) 있음", bool(pg.query_selector("#essayInput")))
    ok("A2 토글 버튼은 DOM 전체에 딱 1개", pg.evaluate("document.querySelectorAll('.mic-toggle').length") == 1,
       pg.evaluate("document.querySelectorAll('.mic-toggle').length"))
    ok("A3 토글 자리 = 학습 화면 머리줄(.lesson-head)", pg.evaluate("!!document.querySelector('#lessonView .lesson-head #micModeBtn')"))
    ok("A4 처음엔 OFF (aria-pressed=false · localStorage 없음)", pg.get_attribute("#micModeBtn", "aria-pressed") == "false" and
       pg.evaluate("localStorage.getItem('koMicMode')") is None, pg.evaluate("localStorage.getItem('koMicMode')"))
    ok("A5 토글 글자에 🎤 · 마이크", "🎤" in pg.inner_text("#micModeBtn") and "마이크" in pg.inner_text("#micModeBtn"), pg.inner_text("#micModeBtn"))
    ok("A6 꺼진 상태에서는 포커스해도 듣지 않는다", (pg.focus("#essayInput"), pg.wait_for_timeout(150),
       pg.evaluate("window.__micMock.instances.length") == 0)[2])
    pg.screenshot(path=os.path.join(SHOTS, "korean_mobile_essay_off.png"))
    pg.evaluate("document.getElementById('essayInput').blur()")
    pg.wait_for_timeout(100)

    # 토글 ON
    pg.click("#micModeBtn")
    pg.wait_for_timeout(200)
    ok("A7 토글 켜기 → ON · aria-pressed=true · localStorage koMicMode=1",
       pg.get_attribute("#micModeBtn", "aria-pressed") == "true" and pg.evaluate("localStorage.getItem('koMicMode')") == "1")
    ok("A8 켜짐 표시 ON", "ON" in pg.inner_text("#micModeBtn"), pg.inner_text("#micModeBtn"))

    # 입력칸 터치 → ko-KR 인식 시작
    pg.focus("#essayInput")
    pg.wait_for_timeout(300)
    ok("A9 포커스 즉시 SpeechRecognition 시작 · lang=ko-KR",
       pg.evaluate("window.__micMock.instances.length") == 1 and pg.evaluate("window.__micMock.last.lang") == "ko-KR",
       (pg.evaluate("window.__micMock.instances.length"), pg.evaluate("(window.__micMock.last||{}).lang")))
    ok("A10 speech 인식 시작 속성(interim · continuous · maxAlternatives=1)",
       pg.evaluate("window.__micMock.last.interimResults") is True and pg.evaluate("window.__micMock.last.continuous") is True and
       pg.evaluate("window.__micMock.last.maxAlternatives") == 1)
    ok("A11 입력칸에 듣는 중 표시(초록 테두리 · 🎤 듣는 중…)", pg.evaluate("document.getElementById('essayInput').classList.contains('mic-listening')") and
       pg.is_visible("#micLive") and "듣는 중" in pg.inner_text("#micLive"), pg.inner_text("#micLive") if pg.query_selector("#micLive") else "")
    rect_ok = pg.evaluate("""()=>{var i=document.getElementById('essayInput').getBoundingClientRect();
        var l=document.getElementById('micLive').getBoundingClientRect();
        return l.top>=i.bottom-2 && l.top<=i.bottom+40 && l.left>=i.left-4;}""")
    ok("A12 '🎤 듣는 중…' 배지가 입력칸 바로 아래에 붙는다", rect_ok)

    # 중간 결과 — 추임새 즉시 제거
    pg.evaluate("window.__micMock.last.emit([{t:'음... 그러니까 이건 어... 광합성이에요', final:false}])")
    pg.wait_for_timeout(200)
    val = pg.eval_on_selector("#essayInput", "e=>e.value")
    ok("A13 말하는 중에도 추임새 바로 제거(음·그러니까·어)", val == "이건 광합성이에요", repr(val))
    pg.screenshot(path=os.path.join(SHOTS, "korean_mobile_essay_on.png"))

    # 최종 결과 — 중복 없이 같은 문장 유지
    pg.evaluate("window.__micMock.last.emit([{t:'음... 그러니까 이건 어... 광합성이에요', final:true}])")
    pg.wait_for_timeout(200)
    val = pg.eval_on_selector("#essayInput", "e=>e.value")
    ok("A14 확정돼도 같은 문장(중복·잔여 추임새 없음)", val == "이건 광합성이에요", repr(val))

    # 이어서 말하기(두 번째 결과) — 공백 깔끔하게 이어 붙는다
    pg.evaluate("""window.__micMock.last.emit([
        {t:'음... 그러니까 이건 어... 광합성이에요', final:true},
        {t:'어 그리고 있잖아 엽록체에서 일어나요', final:false}])""")
    pg.wait_for_timeout(200)
    val = pg.eval_on_selector("#essayInput", "e=>e.value")
    ok("A15 이어 말하기도 공백 한 칸으로 정리", val == "이건 광합성이에요 그리고 엽록체에서 일어나요", repr(val))

    pg.evaluate("""window.__micMock.last.emit([
        {t:'음... 그러니까 이건 어... 광합성이에요', final:true},
        {t:'어 그리고 있잖아 엽록체에서 일어나요', final:true}])""")
    pg.wait_for_timeout(150)
    ok("A15b 확정 결과가 이어져도 문장 그대로", pg.eval_on_selector("#essayInput", "e=>e.value") == "이건 광합성이에요 그리고 엽록체에서 일어나요",
       repr(pg.eval_on_selector("#essayInput", "e=>e.value")))

    # 마이크 ON 상태에서 키보드 타이핑·수정 가능
    pg.keyboard.press("End")
    pg.keyboard.type(" 정리")
    pg.wait_for_timeout(150)
    val = pg.eval_on_selector("#essayInput", "e=>e.value")
    ok("A16 마이크 ON 에서도 키보드 타이핑 그대로 가능", val.endswith(" 정리") and pg.evaluate("window.MicMode.isListening()"), repr(val))
    # 타이핑 뒤 다시 말하면 타이핑한 글자를 지우지 않고 이어 붙는다
    pg.evaluate("window.__micMock.last.emit([{t:'어 세포 호흡도 포함됩니다', final:true}])")
    pg.wait_for_timeout(200)
    val = pg.eval_on_selector("#essayInput", "e=>e.value")
    ok("A17 타이핑 글자 보존 + 이어 말하기", val == "이건 광합성이에요 그리고 엽록체에서 일어나요 정리 세포 호흡도 포함됩니다", repr(val))

    # ✨ 오타 다듬기 버튼 — 글자가 있을 때만 · 입력칸 근처 1개
    ok("A18 ✨ 오타 다듬기 버튼 표시(마이크 ON + 글자 있음)", pg.is_visible("#micPolishBtn") and "오타 다듬기" in pg.inner_text("#micPolishBtn"), pg.inner_text("#micPolishBtn"))
    ok("A19 오타 다듬기 버튼은 1개", pg.evaluate("document.querySelectorAll('#micPolishBtn').length") == 1)
    near = pg.evaluate("""()=>{var i=document.getElementById('essayInput').getBoundingClientRect();
        var l=document.getElementById('micPolishBtn').getBoundingClientRect();
        return l.width>0 && l.top>=i.top-50 && l.top<=i.bottom+60 && Math.abs(l.left-i.left)<=Math.max(60,i.width);}""")
    ok("A20 다듬기 버튼이 입력칸 근처에 있다", near)

    # 규칙 기반 다듬기 — 뜻은 그대로, 표기만
    pg.evaluate("""()=>{var e=document.getElementById('essayInput'); window.__inpN=0;
        e.addEventListener('input', function(){ window.__inpN++; });
        e.value='음... 그러니까 이건  되요 ,  맞죠'; e.setSelectionRange(e.value.length,e.value.length);}""")
    pg.wait_for_timeout(100)
    pg.click("#micPolishBtn")
    pg.wait_for_timeout(400)
    val = pg.eval_on_selector("#essayInput", "e=>e.value")
    ok("A21 ✨ 오타 다듬기 — 추임새·맞춤법(되요→돼요)·기호만 보정", val == "이건 돼요, 맞죠", repr(val))
    ok("A22 다듬은 뒤에도 포커스·듣기 유지", pg.evaluate("document.activeElement && document.activeElement.id") == "essayInput" and
       pg.evaluate("window.MicMode.isListening()"))
    ok("A23 다듬은 결과가 앱 input 이벤트로도 전달", pg.evaluate("window.__inpN") >= 1, pg.evaluate("window.__inpN"))
    toast_txt = pg.inner_text("#micToast") if pg.query_selector("#micToast") else ""
    ok("A24 규칙 기반 · AI 서버 연결 시 자동 활성화 안내(투명 표기)", pg.is_visible("#micToast") and "규칙 기반" in toast_txt and "AI" in toast_txt, toast_txt)
    pg.screenshot(path=os.path.join(SHOTS, "korean_mobile_essay_polished.png"))

    # 뜻·낱말 보존 가드레일 (의미 단어·반복어·단답형)
    guard = pg.evaluate("""()=>{var M=window.MicMode; return {
      keep1: M.cleanVoice('그 사람은 이건 그거야'),
      keep2: M.cleanVoice('곳곳마다 쓰레기가 많다'),
      keep3: M.cleanVoice('집집마다'),
      keep4: M.cleanVoice('아주 아주 중요한'),
      stut:  M.cleanVoice('광광합성은 엽록체에서 일어나요'),
      dup:   M.cleanVoice('세포 세포 호흡은'),
      fill1: M.cleanVoice('어 저기 있잖아 세포 호흡은'),
      fill2: M.cleanVoice('그... 뭐지 미토콘드리아에서 일어난다'),
      fill3: M.cleanVoice('그러니까 이 단어는'),
      short: M.polish('광합성').text,
      spell: M.polish('그 사람은 역활이 중요하다').text,
      space: M.polish('그것은 할수없다').text,
      idem:  M.cleanVoice(M.cleanVoice('음 그러니까 세포 세포 호흡은')) === M.cleanVoice('음 그러니까 세포 세포 호흡은'),
      g1: M.guardSameMeaning('광합성은 엽록체에서 일어난다.', '광합성은 엽록체에서 일어난다.'),
      g2: M.guardSameMeaning('광합성은 엽록체에서 일어난다.', '식물은 빛을 이용하여 양분을 만든다.'),
      g3: M.guardSameMeaning('50퍼센트가 맞다', '백퍼센트가 맞아요')
    }; }""")
    ok("A25 의미 단어 보존 — '그 사람은…' 그대로", guard["keep1"] == "그 사람은 이건 그거야", guard["keep1"])
    ok("A26 반복어 보존 — 곳곳마다·집집마다·아주 아주", guard["keep2"] == "곳곳마다 쓰레기가 많다" and guard["keep3"] == "집집마다" and guard["keep4"] == "아주 아주 중요한", guard)
    ok("A27 더듬기만 정리 — 광광합성→광합성 · 세포 세포→세포", guard["stut"] == "광합성은 엽록체에서 일어나요" and guard["dup"] == "세포 호흡은", guard)
    ok("A28 추임새 정리 — 저기/있잖아 · 그.../뭐지 · 그러니까", guard["fill1"] == "세포 호흡은" and guard["fill2"] == "미토콘드리아에서 일어난다" and guard["fill3"] == "이 단어는", guard)
    ok("A29 단답형 낱말('광합성')은 그대로 · 맞춤법·띄어쓰기만 보정",
       guard["short"] == "광합성" and guard["spell"] == "그 사람은 역할이 중요하다." and guard["space"] == "그것은 할 수 없다", guard)
    ok("A30 cleanVoice 멱등(두 번 해도 같다)", guard["idem"] is True)
    ok("A31 AI 응답 가드 — 뜻이 바뀌면(유사도·숫자) 버린다", guard["g1"] is True and guard["g2"] is False and guard["g3"] is False, guard)

    # 듣기가 끝나도 칸에 커서가 있으면 자동으로 다시 듣는다
    n0 = pg.evaluate("window.__micMock.instances.length")
    pg.evaluate("window.__micMock.last.stop()")
    pg.wait_for_timeout(500)
    ok("A32 말이 끊겨도 같은 칸에 커서가 있으면 자동으로 다시 듣기", pg.evaluate("window.__micMock.instances.length") == n0 + 1 and
       pg.evaluate("window.MicMode.isListening()"), pg.evaluate("window.__micMock.instances.length"))

    # 권한 거부 → 토스트 · 다시 듣기 반복 안 함
    pg.evaluate("window.__micMock.last.fail('not-allowed')")
    pg.wait_for_timeout(150)
    tt = pg.inner_text("#micToast") if pg.query_selector("#micToast") else ""
    ok("A33 권한 거부 → 1줄 토스트 안내", pg.is_visible("#micToast") and "권한" in tt, tt)
    n1 = pg.evaluate("window.__micMock.instances.length")
    pg.wait_for_timeout(700)
    ok("A34 권한 거부 뒤에는 다시 듣기 반복 없음", pg.evaluate("window.__micMock.instances.length") == n1 and not pg.evaluate("window.MicMode.isListening()"))

    # 토글 OFF → 듣기 중지 · 다시 포커스해도 안 켜짐
    pg.click("#micModeBtn")
    pg.wait_for_timeout(150)
    ok("A35 토글 끄기 → OFF · localStorage=0 · 듣기 중지",
       pg.get_attribute("#micModeBtn", "aria-pressed") == "false" and pg.evaluate("localStorage.getItem('koMicMode')") == "0" and
       not pg.evaluate("window.MicMode.isListening()"))
    ok("A36 끈 상태에서 도크(듣는 중·다듬기) 숨김", not pg.is_visible("#micLive") and not pg.is_visible("#micPolishBtn"))
    n2 = pg.evaluate("window.__micMock.instances.length")
    pg.evaluate("document.getElementById('essayInput').blur()")
    pg.wait_for_timeout(100)
    pg.focus("#essayInput")
    pg.wait_for_timeout(200)
    ok("A37 꺼진 상태에서는 포커스해도 인식 시작 안 함", pg.evaluate("window.__micMock.instances.length") == n2)

    # 다른 단계의 단답형(input type=text #blankInput)에도 그대로 동작 + OFF 상태 다듬기 버튼 없음
    pg.evaluate("document.getElementById('essayInput').blur()")
    pg.evaluate("window.KorApp.previewJump('blank')")
    pg.wait_for_timeout(600)
    ok("A38 빈칸 단계 단답형 입력칸(blankInput) 있음", bool(pg.query_selector("#blankInput")))
    pg.click("#micModeBtn")
    pg.wait_for_timeout(150)
    pg.focus("#blankInput")
    pg.wait_for_timeout(250)
    ok("A39 단답형 input 에서도 ko-KR 인식 시작", pg.evaluate("window.MicMode.state().inputId") == "blankInput" and
       pg.evaluate("window.__micMock.last.lang") == "ko-KR")
    pg.evaluate("window.__micMock.last.emit([{t:'어 그러니까 엽록체', final:true}])")
    pg.wait_for_timeout(200)
    ok("A40 단답형에도 추임새 제거 적용", pg.eval_on_selector("#blankInput", "e=>e.value") == "엽록체", repr(pg.eval_on_selector("#blankInput", "e=>e.value")))
    pg.screenshot(path=os.path.join(SHOTS, "korean_mobile_blank_on.png"))
    ok("A41 가로 넘침 없음(390 · 빈칸)", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))

    # 새로고침해도 ON 유지(localStorage)
    pg.reload(wait_until="load")
    pg.wait_for_timeout(1800)
    ok("A42 새로고침 뒤에도 마이크 모드 ON 유지(끄기 전까지)",
       pg.evaluate("window.MicMode && window.MicMode.isOn()") is True and pg.get_attribute("#micModeBtn", "aria-pressed") == "true",
       (pg.evaluate("window.MicMode && window.MicMode.isOn()"), pg.get_attribute("#micModeBtn", "aria-pressed")))
    ctx.close()

    # ---------------- B. 미지원 브라우저 ----------------
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    ctx.add_init_script("try{delete window.SpeechRecognition;delete window.webkitSpeechRecognition;}"
                        "catch(e){} try{Object.defineProperty(window,'SpeechRecognition',{value:undefined,configurable:true});"
                        "Object.defineProperty(window,'webkitSpeechRecognition',{value:undefined,configurable:true});}catch(e){}")
    pg = ctx.new_page()
    wire(pg)
    pg.goto(BASE + "?demo=1&unit=" + UNIT, wait_until="load")
    pg.wait_for_timeout(1800)
    pg.evaluate("window.KorApp.previewJump('essay')")
    pg.wait_for_timeout(500)
    ok("B0 음성 인식 미지원 환경 재현", pg.evaluate("window.MicMode.supported()") is False)
    pg.click("#micModeBtn")
    pg.wait_for_timeout(200)
    tt = pg.inner_text("#micToast") if pg.query_selector("#micToast") else ""
    ok("B1 미지원 브라우저 → 부드러운 1줄 토스트", pg.is_visible("#micToast") and "지원하지 않아요" in tt, tt)
    ok("B2 미지원 브라우저에서는 OFF 유지", pg.get_attribute("#micModeBtn", "aria-pressed") == "false" and
       pg.evaluate("localStorage.getItem('koMicMode')") != "1")
    pg.focus("#essayInput")
    pg.wait_for_timeout(150)
    ok("B3 미지원 브라우저에서도 앱 입력은 정상(오류 없음)", pg.evaluate("document.activeElement && document.activeElement.id") == "essayInput")
    ctx.close()

    # ---------------- C. 1280×900 PC ----------------
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script(MOCK)
    pg = ctx.new_page()
    wire(pg)
    pg.goto(BASE + "?demo=1&unit=" + UNIT, wait_until="load")
    pg.wait_for_timeout(1800)
    pg.evaluate("window.KorApp.previewJump('essay')")
    pg.wait_for_timeout(500)
    ok("C1 PC 가로 넘침 없음(1280)", pg.evaluate("document.documentElement.scrollWidth") <= 1280,
       pg.evaluate("document.documentElement.scrollWidth"))
    pg.click("#micModeBtn")
    pg.wait_for_timeout(150)
    pg.focus("#essayInput")
    pg.wait_for_timeout(250)
    pg.evaluate("window.__micMock.last.emit([{t:'음 그러니까 이건 어 되요 , 맞죠', final:true}])")
    pg.wait_for_timeout(200)
    v = pg.eval_on_selector("#essayInput", "e=>e.value")
    ok("C2 PC — 추임새 제거되어 입력됨", v == "이건 되요, 맞죠", repr(v))
    ok("C2b PC — 듣는 중 배지 · 다듬기 버튼 표시", pg.is_visible("#micLive") and pg.is_visible("#micPolishBtn"))
    ok("C3 PC — 토글 글자 '마이크 모드' 표시 · 버튼 하나", "마이크 모드" in pg.inner_text("#micModeBtn") and
       pg.evaluate("document.querySelectorAll('.mic-toggle').length") == 1, pg.inner_text("#micModeBtn"))
    pg.screenshot(path=os.path.join(SHOTS, "korean_pc_essay_on.png"))
    pg.click("#micPolishBtn")
    pg.wait_for_timeout(350)
    v2 = pg.eval_on_selector("#essayInput", "e=>e.value")
    ok("C4 PC — 다듬기 결과", v2 == "이건 돼요, 맞죠", repr(v2))
    pg.screenshot(path=os.path.join(SHOTS, "korean_pc_essay_polished.png"))
    ok("C5 PC — 가로 넘침 없음(듣기·다듬기 뒤)", pg.evaluate("document.documentElement.scrollWidth") <= 1280,
       pg.evaluate("document.documentElement.scrollWidth"))
    ctx.close()
    b.close()

ok("Z 브라우저 콘솔 오류 0 · pageerror 0", not errors, errors[:3])

print("\n=== 국어끝판왕 🎤 마이크 모드 : %s ===" % ("전부 통과" if not fails else "실패 %d — %s" % (len(fails), ", ".join(fails))))
sys.exit(0 if not fails else 1)

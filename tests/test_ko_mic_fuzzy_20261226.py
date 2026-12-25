# -*- coding: utf-8 -*-
"""🎤 한글(ko-KR) 마이크 닮은 소리 보정 — 항문→학문 · 숫자 수사 변환 · 실브라우저 (2026-12-26)

원장님 지시
  · "한글 답안 입력도 마찬가지야 항문이라고 들려도 답안에 학문이 있으면 학문으로 타이핑 되게"
  · "숫자는 수로 인식되지?" → 정답이 숫자·숫자+단위일 때만 수사(한글·영어)를 아라비아 숫자로
  · 제출 버튼 전에 직접 고칠 수 있어야 한다(자동 제출 금지) · 개념이 다른 오답은 절대 보정 금지

실행:
  python3 tests/test_ko_mic_fuzzy_20261226.py
"""
import functools
import http.server
import json
import os
import socketserver
import threading
import time

import quickjs

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
WS = os.path.normpath(os.path.join(APP, "..", ".."))
PORT = 8871
SHOTS = os.path.join(WS, "downloads", "ko-mic-fuzzy-20261226")
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
os.makedirs(SHOTS, exist_ok=True)
fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


# =========================================================================
# 1. 단위 테스트 — quickjs 로 js/ko-mic-fuzzy.js 그대로 실행
# =========================================================================
ctx = quickjs.Context()
ctx.eval("var window = this;")
ctx.eval(open(os.path.join(APP, "js/ko-mic-fuzzy.js"), encoding="utf-8").read())


def norm(s, t):
    return ctx.eval("window.KoMicFuzzy.normalize(%s, %s)" % (json.dumps(s, ensure_ascii=False), json.dumps(t, ensure_ascii=False)))


def norm_match(s, t):
    return json.loads(ctx.eval("JSON.stringify(window.KoMicFuzzy.match(%s, %s))" % (
        json.dumps(s, ensure_ascii=False), json.dumps(t, ensure_ascii=False))))


def intext(s, kw):
    return ctx.eval("window.KoMicFuzzy.normalizeInText(%s, %s)" % (json.dumps(s, ensure_ascii=False), json.dumps(kw, ensure_ascii=False)))


# --- 보정 OK (음운 규칙) ---
for spoken, targets, want in [
    ("항문", ["학문"], "학문"),
    ("궁물", ["국물"], "국물"),
    ("동닙", ["독립"], "독립"),
    ("실라", ["신라"], "신라"),
    ("국립", ["궁닙"], "궁닙"),
    ("항문", ["학술", "학문"], "학문"),
    ("학 문", ["학문"], "학문"),
    ("학문.", ["학문"], "학문"),
    ("조타", ["좋다"], "좋다"),
    ("게수", ["개수"], "개수"),
]:
    got = norm(spoken, targets)
    ok("U-OK %s → %s" % (spoken, want), got == want, "%r (want %r)" % (got, want))

# --- 수사 → 숫자 (정답이 숫자·숫자+단위일 때만) ---
for spoken, targets, want in [
    ("십오", ["15"], "15"),
    ("이천이십사년", ["2024년"], "2024년"),
    ("삼", ["3"], "3"),
    ("셋", ["3"], "3"),
    ("one", ["1"], "1"),
    ("two", ["2"], "2"),
    ("열다섯", ["15"], "15"),
    ("스물다섯", ["25"], "25"),
    ("일천구백사십오", ["1945"], "1945"),
    ("nineteen forty five", ["1945"], "1945"),
    ("twenty four", ["24"], "24"),
    ("two thousand twenty four", ["2024년"], "2024년"),
    ("십오", ["15개"], "15개"),
]:
    got = norm(spoken, targets)
    ok("U-NUM %s → %s" % (spoken, want), got == want, "%r (want %r)" % (got, want))
    ok("U-NUM reason(%s)" % spoken, norm_match(spoken, targets).get("reason") == "number", norm_match(spoken, targets))

# --- 일반 명사 속 글자는 절대 변환 금지 ---
for spoken, targets in [("삼국지", ["3"]), ("하나님", ["1"]), ("일제", ["1"]), ("십오", ["16"])]:
    got = norm(spoken, targets)
    ok("U-NO-NOUN %s (target %s) 그대로" % (spoken, targets), got == spoken, repr(got))

# --- 보정 금지 (개념이 다른 오답) ---
for spoken, targets in [
    ("증가", ["감소"]), ("고구려", ["백제"]), ("양성자", ["중성자"]), ("일차", ["이차"]), ("찬성", ["반대"]),
    ("상승", ["하락"]), ("산화", ["환원"]), ("흡열", ["발열"]), ("북한", ["남한"]), ("수입", ["수출"]),
    ("공급", ["수요"]), ("유리수", ["무리수"]), ("최대", ["최소"]), ("정비례", ["반비례"]), ("기울기", ["절편"]),
    ("전자", ["양성자"]), ("신라", ["고구려"]), ("수소", ["수도"]),
    ("안", ["않"]), ("않", ["안"]), ("안았다", ["않았다"]), ("오지 안았다", ["오지 않았다"]),
    ("되", ["돼"]), ("돼", ["되"]), ("안 되요", ["안 돼요"]),
    ("2024", ["2025"]), ("-3", ["3"]), ("3", ["-3"]),
]:
    got = norm(spoken, targets)
    ok("U-BLOCK %s ≠ %s" % (spoken, targets), got == spoken, "→ %r" % got)
    ok("U-BLOCK reason %s" % spoken, norm_match(spoken, targets).get("changed") is False, norm_match(spoken, targets))

# --- 서술형 문장 속 핵심어 ---
ok("U-TEXT 항문이→학문이", intext("이건 항문이 중요해요", ["학문"]) == "이건 학문이 중요해요", intext("이건 항문이 중요해요", ["학문"]))
ok("U-TEXT 이미 맞는 글·조사 붙은 일반 말은 그대로", intext("이건 광합성이에요 그리고 엽록체에서 일어나요", ["광합성", "엽록체"]) == "이건 광합성이에요 그리고 엽록체에서 일어나요")
ok("U-TEXT 개념 오답은 안 고침", intext("안 되요 라고 하면 돼요", ["안 돼요"]) == "안 되요 라고 하면 돼요")
ok("U-API normalize(단일 문자열)", norm("항문", "학문") == "학문")

# --- 정적: 정답 후보 속성 연결 ---
stu = open(os.path.join(APP, "js/student.js"), encoding="utf-8").read()
rev = open(os.path.join(APP, "js/review.js"), encoding="utf-8").read()
mic = open(os.path.join(APP, "js/mic-mode.js"), encoding="utf-8").read()
idx = open(os.path.join(APP, "index.html"), encoding="utf-8").read()
ok("S1 index.html ko-mic-fuzzy.js 가 mic-mode.js 앞", 'js/ko-mic-fuzzy.js' in idx and
   idx.index('js/ko-mic-fuzzy.js') < idx.index('js/mic-mode.js') < idx.index('js/student.js'))
ok("S2 mic-mode 이 KoMicFuzzy 를 입력칸에만 적용(fuzzyVoice)", "function fuzzyVoice" in mic and "data-ko-targets" in mic and "data-ko-keywords" in mic)
ok("S3 student.js 연결 — blankInput · fixInput · essayInput", stu.count("koTargetsAttr(") >= 3 and "koKeywordsAttr(it.keywords)" in stu)
ok("S4 review.js 연결 — rvEssay 핵심어", "rvKoKeywordsAttr(it.keywords)" in rev)
ok("S5 mic-mode 가 자동 제출하지 않는다(제출 호출 없음)", "submit" not in mic.lower())

# =========================================================================
# 2. 브라우저 — 마이크 결과가 칸에 채워지고, 제출은 학생이 누른다
# =========================================================================
from playwright.sync_api import sync_playwright  # noqa: E402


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
}
window.SpeechRecognition = MockSR; window.webkitSpeechRecognition = MockSR;
"""

errors = []
ENV = None
if not os.environ.get("LD_LIBRARY_PATH") and os.path.isdir("/workspace/work/tamsa-mobile-check/libs"):
    ENV = dict(os.environ)
    ENV["LD_LIBRARY_PATH"] = "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs"

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, env=ENV) if ENV else p.chromium.launch(executable_path=CHROME)
    ctxb = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                         user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    ctxb.add_init_script(MOCK)
    pg = ctxb.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    pg.on("console", lambda m: errors.append("console:" + m.text) if (m.type == "error" and "AudioContext" not in (m.text or "")) else None)
    pg.goto(BASE + "?demo=1&unit=ele-vocab", wait_until="load")
    pg.wait_for_timeout(1800)

    ok("B1 window.KoMicFuzzy 로드", pg.evaluate("!!(window.KoMicFuzzy && window.KoMicFuzzy.normalize)"))
    ok("B1b 브라우저에서 항문→학문 · 십오→15 · 삼국지 유지",
       pg.evaluate("window.KoMicFuzzy.normalize('항문',['학문'])") == "학문" and
       pg.evaluate("window.KoMicFuzzy.normalize('십오',['15'])") == "15" and
       pg.evaluate("window.KoMicFuzzy.normalize('삼국지',['3'])") == "삼국지")

    # 2차 빈칸 입력칸 — 정답 후보(data-ko-targets)가 붙어 있다
    pg.evaluate("window.KorApp.previewJump('blank')")
    pg.wait_for_timeout(600)
    ok("B2 빈칸 입력칸에 data-ko-targets (정답 돼)", pg.evaluate("(function(){var e=document.getElementById('blankInput'); return !!(e && e.getAttribute('data-ko-targets') && JSON.parse(e.getAttribute('data-ko-targets')).indexOf('돼')>=0);})()"))

    # 마이크 모드 ON → 빈칸 입력칸에 '항문' 이 들리면 정답 후보 '학문'으로 보정해 칸에만 채운다(자동 제출 없음)
    pg.click("#micModeBtn")
    pg.wait_for_timeout(200)
    pg.evaluate("document.getElementById('blankInput').setAttribute('data-ko-targets', JSON.stringify(['학문']))")
    pg.focus("#blankInput")
    pg.wait_for_timeout(250)
    pg.evaluate("window.__micMock.last.emit([{t:'어 그러니까 항문', final:true}])")
    pg.wait_for_timeout(250)
    val = pg.eval_on_selector("#blankInput", "e=>e.value")
    ok("B3 마이크 '항문' → 답안 후보 '학문'으로 보정", val == "학문", repr(val))
    tt = pg.inner_text("#micToast") if pg.query_selector("#micToast") else ""
    ok("B3b 보정 안내 1줄(제출 전 직접 고칠 수 있어요)", "보정" in tt and "직접 고칠" in tt, tt)
    ok("B4 자동 제출 금지 — 빈칸 입력칸이 그대로 남아 있고 학생이 고칠 수 있다",
       bool(pg.query_selector("#blankInput")) and pg.is_editable("#blankInput"))
    pg.keyboard.press("End")
    pg.keyboard.type("이")
    pg.wait_for_timeout(120)
    ok("B5 보정 뒤에도 키보드로 직접 수정 가능", pg.eval_on_selector("#blankInput", "e=>e.value") == "학문이",
       repr(pg.eval_on_selector("#blankInput", "e=>e.value")))
    pg.screenshot(path=os.path.join(SHOTS, "korean_blank_fuzzy_390.png"))

    # 개념이 다른 오답은 보정하지 않는다 — 후보 '감소'에 '증가'
    pg.evaluate("()=>{var e=document.getElementById('blankInput'); e.value=''; e.setAttribute('data-ko-targets', JSON.stringify(['감소'])); e.focus();}")
    pg.wait_for_timeout(200)
    pg.evaluate("window.__micMock.last.emit([{t:'증가', final:true}])")
    pg.wait_for_timeout(200)
    ok("B6 개념 오답 증가→감소 보정 금지", pg.eval_on_selector("#blankInput", "e=>e.value") == "증가",
       repr(pg.eval_on_selector("#blankInput", "e=>e.value")))

    # 서술형 — 핵심어(data-ko-keywords)만 문장 속에서 보정
    pg.evaluate("document.getElementById('blankInput').blur()")
    pg.evaluate("window.KorApp.previewJump('essay')")
    pg.wait_for_timeout(600)
    ok("B7 서술형 essayInput 에 data-ko-keywords", pg.evaluate("(function(){var e=document.getElementById('essayInput'); var k=e&&e.getAttribute('data-ko-keywords'); return !!(k && JSON.parse(k).length>0);})()"))
    pg.evaluate("()=>{var e=document.getElementById('essayInput'); e.value=''; e.setAttribute('data-ko-keywords', JSON.stringify(['학문','광합성'])); e.focus();}")
    pg.wait_for_timeout(250)
    pg.evaluate("window.__micMock.last.emit([{t:'이건 항문이 중요하고 광합썽이에요', final:true}])")
    pg.wait_for_timeout(250)
    val = pg.eval_on_selector("#essayInput", "e=>e.value")
    ok("B8 서술형 문장 속 핵심어 보정(항문이→학문이 · 광합썽이에요→광합성이에요)", val == "이건 학문이 중요하고 광합성이에요", repr(val))
    ok("B8b 서술형은 자동 제출되지 않는다(채점 결과 없음)", pg.evaluate("!!document.getElementById('essayInput')"))
    pg.screenshot(path=os.path.join(SHOTS, "korean_essay_fuzzy_390.png"))

    ctxb.close()
    b.close()

ok("C1 콘솔·페이지 오류 0", len(errors) == 0, errors[:3])

print("\n=== 실패 %d개 ===" % len(fails))
if fails:
    print(", ".join(fails))
raise SystemExit(1 if fails else 0)

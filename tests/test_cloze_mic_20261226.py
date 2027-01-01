# -*- coding: utf-8 -*-
"""🎤 국어끝판왕 개념카드 지그재그 구멍(cloze) 말로 채우기 (2026-12-26)

원장님 지시
  · "#126761 나머지 15개 블록 명랑만화 교체, 관사 a 발음 보정, 국어 개념카드 빈칸 마이크까지 한꺼번에 진행해 주세요."
  · 🎤 마이크 모드 ON 일 때 보기 말풍선에 [🎤 말로 채우기] 버튼 1개.
  · 말한 낱말은 KoMicFuzzy.match 로 닮은 소리만 보정(뙤어→되어) · 수사→숫자(십구→19개) ·
    개념·숫자가 다른 오답은 보정 금지(증가↔감소 · 이십사≠21개).
  · 자동 제출 금지 — 말로 채운 칸은 칸을 눌러 고치거나 [확인]을 눌러야 채점된다.
  · 힌트·정답 미리 보기 금지 · 390px 가로 넘침 0.

실행:
  python3 tests/test_cloze_mic_20261226.py
"""
import re

def _ver(src, name):
    mm = re.search(re.escape(name) + r'\?v=([0-9a-z]+)', src)
    return mm.group(1) if mm else ''
def _ver_ge(src, name, minv):
    v = _ver(src, name)
    return bool(v) and v >= minv
import functools
import http.server
import json
import os
import socketserver
import sys
import threading
import time

import quickjs

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
WS = os.path.normpath(os.path.join(APP, "..", ".."))
PORT = 8877
SHOTS = os.path.join(WS, "downloads", "kr-cloze-mic-20261226", "test_kr")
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


def fmatch(spoken, targets):
    return json.loads(ctx.eval("JSON.stringify(window.KoMicFuzzy.match(%s, %s))" % (
        json.dumps(spoken, ensure_ascii=False), json.dumps(targets, ensure_ascii=False))))


for spoken, targets, want in [
    ("뙤어", ["되어"], "되어"),          # ele-vocab 0번 구멍 — 닮은 소리 보정
    ("십구", ["19개"], "19개"),          # mid-grammar 0번 구멍 — 수사→숫자
    ("이십일", ["21개"], "21개"),
    ("중심문장", ["중심 문장"], "중심 문장"),
]:
    r = fmatch(spoken, targets)
    ok("U-OK %s → %s" % (spoken, want), r.get("text") == want and r.get("changed") is True, r)

for spoken, targets in [
    ("증가", ["감소"]), ("감소", ["증가"]), ("산화", ["환원"]), ("고구려", ["백제"]),
    ("이십사", ["21개"]), ("십육", ["19개"]), ("가나", ["되어"]), ("삼국지", ["3"]),
]:
    r = fmatch(spoken, targets)
    ok("U-BLOCK %s ≠ %s (보정 금지)" % (spoken, targets), r.get("changed") is False and r.get("text") == spoken, r)

# =========================================================================
# 2. 정적 검사 — 연결 지점 · 자동 제출 금지 · 캐시버스터
# =========================================================================
stu = open(os.path.join(APP, "js/student.js"), encoding="utf-8").read()
idx = open(os.path.join(APP, "index.html"), encoding="utf-8").read()
css = open(os.path.join(APP, "assets/base.css"), encoding="utf-8").read()

ok("S1 index.html — ko-mic-fuzzy.js → mic-mode.js → student.js(v=20261226c) · base.css(v=20261226c)",
   idx.index('js/ko-mic-fuzzy.js') < idx.index('js/mic-mode.js') < idx.index('js/student.js') and
   _ver_ge(idx, 'js/student.js', '20261226c') and _ver_ge(idx, 'assets/base.css', '20261226c'))
ok("S2 cloze 마이크 연결 — startClozeMic · fillClozeByVoice · clozeMicBadgeHtml · data-act=\"cloze-mic\"",
   "function startClozeMic" in stu and "function fillClozeByVoice" in stu and "function clozeMicBadgeHtml" in stu and
   stu.count('data-act="cloze-mic"') == 1 and "🎤 말로 채우기" in stu and "🎤 듣는 중…" in stu)
ok("S3 닮은 소리 보정은 KoMicFuzzy.match(spoken, [b.term]) — 수사→숫자도 이 모듈", "KoMicFuzzy.match(spoken, [b.term])" in stu)
ok("S4 마이크 모드 ON 일 때만 [🎤 말로 채우기] — clozeMicOn() 검사", "function clozeMicOn" in stu and "MicMode.isOn" in stu and
   "if (!clozeMicOn()) return '';" in stu)
fill_body = stu[stu.index("function fillClozeByVoice"):stu.index("function startClozeMic")]
ok("S5 자동 제출 금지 — 말로 채운 뒤 fillClozeByVoice 안에서는 채점(checkActiveBlank)하지 않는다",
   "checkActiveBlank" not in fill_body and "submitCloze" not in fill_body)
ok("S6 [확인] 버튼 — 다 찼는데 채점 전일 때만 보이고(data-act=\"cloze-check\"), 누르면 submitClozeVoice 가 채점",
   'data-act="cloze-check"' in stu and "function submitClozeVoice" in stu and
   "checkActiveBlank();" in stu[stu.index("function submitClozeVoice"):stu.index("function submitClozeVoice") + 600] and
   "var full = b.chars.indexOf('') < 0;" in stu)
ok("S7 마이크 모드 토글을 누르면 배지가 바로 따라 바뀐다(micModeBtn 클릭 → render)",
   "t.closest('#micModeBtn')" in stu and "if (!clozeMicOn() && (clozeMic.rec || clozeMic.listening)) clozeMicStop();" in stu)
ok("S8 개념 화면을 벗어나거나 구멍이 끝나면 듣기를 멈춘다", stu.count("clozeMicStop();") >= 6 and
   "(cur.stage !== 'concept' || !cloze || cloze.done || cloze.phase === 'review')" in stu)
ok("S9 CSS — .cb-mic-row · .cb-mic · .cb-mic.on · .cb-check",
   ".cb-mic-row{" in css and ".cb-mic{" in css and ".cb-mic.on{" in css and ".cb-check{" in css)
ok("S10 힌트·정답 스포일러 없음 — 보정 안내 문구는 말한 말과 보정한 말만 보여 준다",
   "🎤 소리를 보정했어요: “" in stu and "정답은" not in fill_body and "hint" not in fill_body)

# =========================================================================
# 3. 브라우저 — 390×844 · 가짜 SpeechRecognition
# =========================================================================
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class SRV(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128


srv = SRV(("127.0.0.1", PORT), functools.partial(Q, directory=APP))
threading.Thread(target=srv.serve_forever, daemon=True).start()
time.sleep(0.5)
BASE = "http://127.0.0.1:%d/" % PORT

MOCK = r"""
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
  fail(err){ if (this.onerror) this.onerror({ error: err || 'not-allowed' }); this.started=false; if (this.onend) this.onend(); }
}
window.SpeechRecognition = MockSR; window.webkitSpeechRecognition = MockSR;
/* 정답 구멍을 보기 타일로 하나씩 눌러 맞히며, 지금 뚫린 구멍이 term 이 될 때까지 간다 */
window.__fillUntilTerm = function(term){
  var guard = 0;
  while (guard++ < 80) {
    var z = window.KorApp.cloze();
    if (!z || z.done) return false;
    var b = z.blanks[z.active];
    if (!b) return false;
    if (b.term === term) return true;
    var k = b.chars.indexOf('');
    if (k < 0) {
      var ck = document.querySelector('[data-act="cloze-check"]');
      if (ck) { ck.click(); continue; }
      return false;
    }
    var want = b.letters.charAt(k);
    var tiles = [].slice.call(document.querySelectorAll('#clozeBox .cb-tile'));
    var hit = null;
    for (var i = 0; i < tiles.length; i++) if (tiles[i].textContent === want) { hit = tiles[i]; break; }
    if (!hit) return false;
    hit.click();
  }
  return false;
};
"""

from playwright.sync_api import sync_playwright  # noqa: E402

errors = []
ENV = None
if not os.environ.get("LD_LIBRARY_PATH") and os.path.isdir("/workspace/work/tamsa-mobile-check/libs"):
    ENV = dict(os.environ)
    ENV["LD_LIBRARY_PATH"] = "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs"

NEW_CTX = dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
               user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")


def wire(pg):
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)[:200]))

    def _c(m):
        if m.type == "error" and "AudioContext" not in (m.text or ""):
            errors.append("console:" + (m.text or "")[:200])
    pg.on("console", _c)


def open_cloze(pg, unit):
    pg.goto(BASE + "?demo=1&unit=" + unit, wait_until="load")
    pg.wait_for_timeout(1800)
    pg.evaluate("window.KOR_NO_EV_COOLDOWN = true")
    pg.click('[data-act="hook"][data-v="1"]')
    pg.wait_for_timeout(350)
    pg.click('[data-act="next"]')
    pg.wait_for_timeout(500)
    pg.wait_for_function("document.querySelectorAll('.cb-group').length > 0", timeout=40000)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, env=ENV) if ENV else p.chromium.launch(executable_path=CHROME)

    # ---------------------------------------------------------------- B. ele-vocab — 보정 · 편집 · 확인 제출
    ctxb = b.new_context(**NEW_CTX)
    ctxb.add_init_script(MOCK)
    pg = ctxb.new_page()
    wire(pg)
    open_cloze(pg, "ele-vocab")

    ok("B1 마이크 모드 OFF — [🎤 말로 채우기] 버튼 0개",
       pg.evaluate("document.querySelectorAll('[data-act=\"cloze-mic\"]').length") == 0 and
       pg.evaluate("localStorage.getItem('koMicMode')") is None)
    ok("B1b 첫 구멍은 '되어' (닮은 소리 보정 검사용)", pg.evaluate("window.KorApp.cloze().blanks[window.KorApp.cloze().active].term") == "되어")

    pg.click("#micModeBtn")
    pg.wait_for_timeout(300)
    ok("B2 🎤 마이크 모드 ON → 보기 말풍선에 [🎤 말로 채우기] 버튼 1개",
       pg.evaluate("document.querySelectorAll('#clozeBox [data-act=\"cloze-mic\"]').length") == 1 and
       pg.inner_text('[data-act="cloze-mic"]') == "🎤 말로 채우기", pg.inner_text('[data-act="cloze-mic"]') if pg.query_selector('[data-act="cloze-mic"]') else "none")

    pg.click('[data-act="cloze-mic"]')
    pg.wait_for_timeout(250)
    ok("B3 버튼 터치 → ko-KR 듣기 · '🎤 듣는 중…'",
       pg.evaluate("(window.__micMock.last||{}).lang") == "ko-KR" and
       "듣는 중" in pg.inner_text('[data-act="cloze-mic"]'), pg.inner_text('[data-act="cloze-mic"]'))

    pg.evaluate("()=>window.__micMock.last.emit([{t:'어 그러니까 뙤어', final:true}])")
    pg.wait_for_timeout(450)
    st = pg.evaluate("(function(){var z=window.KorApp.cloze(); var b=z.blanks[z.active]; return {term:b.term, cells:b.chars, state:b.state, phase:z.phase, active:z.active};})()")
    ok("B4 말한 닮은 발음 '뙤어' → '되어' 보정 → 칸에 차례로 놓인다", st["cells"] == ["되", "어"] and st["term"] == "되어", st)
    ok("B4b 자동 제출 금지 — 아직 채점 전(state todo · 정답 표시 없음)", st["state"] == "todo" and st["phase"] == "first" and
       pg.evaluate("document.querySelectorAll('.cb-ans').length") == 0 and
       pg.evaluate("document.querySelectorAll('.cb-group.ok').length") == 0, st)
    tt = pg.inner_text("#toast") if pg.query_selector("#toast") else ""
    ok("B4c 보정 안내 1줄 — 말한 말과 보정한 말만 보여 준다(힌트·정답 미리 주기 없음)",
       "보정" in tt and "뙤어" in tt and "되어" in tt and "확인" in tt, tt)
    ok("B5 다 차면 [확인] 버튼이 뜬다", pg.evaluate("document.querySelectorAll('[data-act=\"cloze-check\"]').length") == 1 and
       pg.inner_text('[data-act="cloze-check"]') == "확인")

    pg.evaluate("document.querySelectorAll('.cb-group .cb-cell.filled')[0].click()")
    pg.wait_for_timeout(250)
    ok("B6 제출 전 편집 — 채운 칸을 누르면 □로 돌아오고 [확인]은 사라진다",
       pg.evaluate("window.KorApp.cloze().blanks[window.KorApp.cloze().active].chars") == ["", "어"] and
       pg.evaluate("document.querySelectorAll('[data-act=\"cloze-check\"]').length") == 0,
       pg.evaluate("window.KorApp.cloze().blanks[window.KorApp.cloze().active].chars"))

    pg.evaluate("document.getElementById('toast').textContent=''")
    pg.click('[data-act="cloze-mic"]')
    pg.wait_for_timeout(250)
    pg.evaluate("()=>window.__micMock.last.emit([{t:'되어', final:true}])")
    pg.wait_for_timeout(400)
    ok("B6b 다시 말하면 칸이 다시 차고 [확인]이 뜬다(정확히 말하면 보정 안내 없음)",
       pg.evaluate("window.KorApp.cloze().blanks[window.KorApp.cloze().active].chars") == ["되", "어"] and
       pg.evaluate("document.querySelectorAll('[data-act=\"cloze-check\"]').length") == 1 and
       "보정" not in (pg.inner_text("#toast") or ""))

    pg.click('[data-act="cloze-check"]')
    pg.wait_for_timeout(450)
    st2 = pg.evaluate("(function(){var z=window.KorApp.cloze(); var b0=z.blanks[0]; var b=z.blanks[z.active]; return {b0state:b0.state, activeTerm:b.term, phase:z.phase};})()")
    ok("B7 [확인] → 채점 — '되어' 맞음 · 다음 구멍 '되'로 넘어간다",
       st2["b0state"] == "ok" and st2["activeTerm"] == "되", st2)
    ok("B7b 맞음 안내 토스트 '맞았어요! 「되어」'", "맞았어요" in (pg.inner_text("#toast") or "") and "되어" in (pg.inner_text("#toast") or ""), pg.inner_text("#toast") if pg.query_selector("#toast") else "")

    # 다른 말은 오답 유지 — 다음 구멍 '되'에 '가'라고 말한다
    pg.click('[data-act="cloze-mic"]')
    pg.wait_for_timeout(250)
    pg.evaluate("()=>window.__micMock.last.emit([{t:'가', final:true}])")
    pg.wait_for_timeout(400)
    ok("B8 다른 말 '가' — 보정 없이 말한 대로 칸에 놓인다(자동 채점 없음)",
       pg.evaluate("window.KorApp.cloze().blanks[window.KorApp.cloze().active].chars") == ["가"] and
       pg.evaluate("window.KorApp.cloze().blanks[window.KorApp.cloze().active].state") == "todo" and
       pg.evaluate("document.querySelectorAll('[data-act=\"cloze-check\"]').length") == 1)
    pg.click('[data-act="cloze-check"]')
    pg.wait_for_timeout(450)
    bad_state = pg.evaluate("(function(){var z=window.KorApp.cloze(); var b=null; z.blanks.forEach(function(x){ if(x.term==='되') b=x; }); return {state:b?b.state:'', chars:b?b.chars:[], activeTerm:z.blanks[z.active].term};})()")
    ok("B8b [확인] → 오답 유지 — '되' 구멍은 오답(정답 되를 보여 주고) 다음 구멍 '돼'로",
       bad_state["state"] == "bad" and bad_state["chars"] == ["가"] and bad_state["activeTerm"] == "돼", bad_state)
    ok("B8c 오답 정답 표시 '정답 되' · 오답 토스트", pg.evaluate("Array.from(document.querySelectorAll('.cb-ans')).map(function(n){return n.textContent;})") == ["정답 되"] and
       "정답은" in (pg.inner_text("#toast") or ""), pg.evaluate("Array.from(document.querySelectorAll('.cb-ans')).map(function(n){return n.textContent;})"))

    pg.screenshot(path=os.path.join(SHOTS, "kr_cloze_mic_390.png"))

    # 390px — 버튼·텍스트 잘림 · 가로 넘침 0
    box = pg.evaluate("""(function(){
      var box=document.getElementById('clozeBox');
      if(!box) return null;
      var r=box.getBoundingClientRect(), m=box.querySelector('[data-act="cloze-mic"]'), c=box.querySelector('.cb-check');
      function clip(el){ if(!el) return null; var q=el.getBoundingClientRect(); return {right:q.right, left:q.left, sw:el.scrollWidth, cw:el.clientWidth}; }
      return {doc:document.documentElement.scrollWidth, boxLeft:r.left, boxRight:r.right, mic:clip(m), check:clip(c),
              micText:m?m.textContent:'', checkText:c?c.textContent:''};
    })()""")
    ok("B9 390px — 문서·말풍선·버튼 가로 넘침 0 · 버튼 글자 잘림 0",
       box is not None and box["doc"] <= 390 and box["boxLeft"] >= -0.5 and box["boxRight"] <= 390.5 and
       (box["mic"] is None or (box["mic"]["right"] <= 390.5 and box["mic"]["left"] >= -0.5 and box["mic"]["sw"] <= box["mic"]["cw"] + 1)) and
       (box["check"] is None or (box["check"]["right"] <= 390.5 and box["check"]["left"] >= -0.5 and box["check"]["sw"] <= box["check"]["cw"] + 1)),
       box)

    pg.click("#micModeBtn")
    pg.wait_for_timeout(300)
    ok("B10 마이크 모드 OFF → [🎤 말로 채우기] 배지가 바로 사라진다",
       pg.evaluate("localStorage.getItem('koMicMode')") == "0" and
       pg.evaluate("document.querySelectorAll('[data-act=\"cloze-mic\"]').length") == 0,
       pg.evaluate("document.querySelectorAll('[data-act=\"cloze-mic\"]').length"))
    ctxb.close()

    # ---------------------------------------------------------------- C. mid-grammar — 수사→숫자 · 숫자 오답 금지
    ctxb = b.new_context(**NEW_CTX)
    ctxb.add_init_script(MOCK)
    pg = ctxb.new_page()
    wire(pg)
    open_cloze(pg, "mid-grammar")
    pg.click("#micModeBtn")
    pg.wait_for_timeout(300)
    got = pg.evaluate("()=>window.__fillUntilTerm('19개')")
    ok("C1 보기 타일로 앞 구멍들을 풀어 '19개' 구멍까지 간다", bool(got) and
       pg.evaluate("window.KorApp.cloze().blanks[window.KorApp.cloze().active].term") == "19개",
       pg.evaluate("window.KorApp.cloze().blanks[window.KorApp.cloze().active].term"))
    pg.click('[data-act="cloze-mic"]')
    pg.wait_for_timeout(250)
    pg.evaluate("()=>window.__micMock.last.emit([{t:'십구', final:true}])")
    pg.wait_for_timeout(450)
    st3 = pg.evaluate("(function(){var z=window.KorApp.cloze(); var b=z.blanks[z.active]; return {term:b.term, cells:b.chars, state:b.state};})()")
    ok("C2 말한 수사 '십구' → '19개' 숫자로 보정해 칸에 놓인다", st3["cells"] == ["1", "9", "개"] and st3["state"] == "todo", st3)
    ok("C2b 숫자 보정 안내 1줄", "십구" in (pg.inner_text("#toast") or "") and "19개" in (pg.inner_text("#toast") or ""), pg.inner_text("#toast") if pg.query_selector("#toast") else "")
    ok("C2c [확인] 버튼이 뜬다", pg.evaluate("document.querySelectorAll('[data-act=\"cloze-check\"]').length") == 1)
    pg.screenshot(path=os.path.join(SHOTS, "kr_cloze_mic_number_390.png"))
    pg.click('[data-act="cloze-check"]')
    pg.wait_for_timeout(450)
    ok("C3 [확인] → '19개' 맞음 · 다음 구멍 '21개'로",
       pg.evaluate("window.KorApp.cloze().blanks[window.KorApp.cloze().active].term") == "21개" and
       "맞았어요" in (pg.inner_text("#toast") or ""),
       pg.evaluate("window.KorApp.cloze().blanks[window.KorApp.cloze().active].term"))
    pg.click('[data-act="cloze-mic"]')
    pg.wait_for_timeout(250)
    pg.evaluate("()=>window.__micMock.last.emit([{t:'이십사', final:true}])")
    pg.wait_for_timeout(450)
    st4 = pg.evaluate("(function(){var z=window.KorApp.cloze(); var b=z.blanks[z.active]; return {term:b.term, cells:b.chars, state:b.state};})()")
    ok("C4 숫자가 다른 '이십사'는 '21개'로 보정하지 않는다(말한 세 글자 그대로)", st4["cells"] == ["이", "십", "사"] and st4["state"] == "todo", st4)
    pg.click('[data-act="cloze-check"]')
    pg.wait_for_timeout(450)
    bad2 = pg.evaluate("(function(){var z=window.KorApp.cloze(); var b=null; z.blanks.forEach(function(x){ if(x.term==='21개') b=x; }); return {state:b?b.state:'', chars:b?b.chars:[]};})()")
    ok("C4b [확인] → 오답 처리(21개 구멍 = bad)", bad2["state"] == "bad" and bad2["chars"] == ["이", "십", "사"], bad2)
    ok("C5 390px — 가로 넘침 0", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))
    ctxb.close()
    b.close()

ok("E1 콘솔·페이지 오류 0", len(errors) == 0, errors[:3])

print("\n=== 실패 %d개 ===" % len(fails))
if fails:
    print(", ".join(fails))
sys.exit(1 if fails else 0)

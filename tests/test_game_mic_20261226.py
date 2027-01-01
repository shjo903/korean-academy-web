# -*- coding: utf-8 -*-
"""🎮 국어끝판왕 게임 단답 마이크(행맨·틱택토 초성) (2026-12-26)

원장님 지시
  · "#126009 그래 게임에 들어가면 훨씬 긴박감 있게 문제 풀수 있지어" → 타이핑·단답 게임에 🎤 마이크
  · 절대 원칙 — 개념 오답(증가↔감소·고구려↔백제·산화↔환원·안↔않·되↔돼·+/-)은 보정 금지.
  · 객관식/터치 선택 게임(암기 스피드·풍선·짝짓기·카드 뒤집기·연표)에는 마이크를 넣지 않는다.

실행:
  python3 tests/test_game_mic_20261226.py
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
PORT = 8876
SHOTS = os.path.join(WS, "downloads", "kr-tamsa-game-mic-20261226", "test_kr")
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


def changed(s, t):
    return json.loads(ctx.eval("JSON.stringify(window.KoMicFuzzy.match(%s, %s))" % (
        json.dumps(s, ensure_ascii=False), json.dumps(t, ensure_ascii=False)))).get("changed")


for spoken, targets, want in [
    ("항문", ["학문"], "학문"),
    ("광합썽", ["광합성"], "광합성"),
    ("체꽌", ["체관"], "체관"),
    ("호흡", ["호흡"], "호흡"),
    ("십오", ["15"], "15"),
]:
    got = norm(spoken, targets)
    ok("U-OK %s → %s" % (spoken, want), got == want, "%r (want %r)" % (got, want))

for spoken, targets in [
    ("증가", ["감소"]), ("감소", ["증가"]), ("고구려", ["백제"]), ("백제", ["신라"]), ("신라", ["고구려"]),
    ("산화", ["환원"]), ("환원", ["산화"]), ("안", ["않"]), ("않", ["안"]), ("되", ["돼"]), ("돼", ["되"]),
    ("-3", ["3"]), ("3", ["-3"]), ("가나", ["광합성"]),
]:
    got = norm(spoken, targets)
    ok("U-BLOCK %s ≠ %s (보정 금지)" % (spoken, targets), got == spoken and changed(spoken, targets) is False, "→ %r" % got)

# =========================================================================
# 2. 정적 검사 — 연결 지점 · 제외 게임 · 캐시버스터
# =========================================================================
stu = open(os.path.join(APP, "js/student.js"), encoding="utf-8").read()
rev = open(os.path.join(APP, "js/review.js"), encoding="utf-8").read()
idx = open(os.path.join(APP, "index.html"), encoding="utf-8").read()
css = open(os.path.join(APP, "assets/base.css"), encoding="utf-8").read()

ok("S1 index.html — ko-mic-fuzzy.js → mic-mode.js → student.js(v=20261226c) · base.css(v=20261226c)",
   idx.index('js/ko-mic-fuzzy.js') < idx.index('js/mic-mode.js') < idx.index('js/student.js') and
   _ver_ge(idx, 'js/student.js', '20261226c') and _ver_ge(idx, 'assets/base.css', '20261226c'))
ok("S2 게임 단답 마이크 연결 — hangman · tictactoe (startGameMic · gameMicBtnHtml · tttMicKeyHtml)",
   "function startGameMic" in stu and "function hangmanVoiceAnswer" in stu and "function tttVoiceAnswer" in stu and
   'data-gmic="hangman"' in stu and 'data-gmic="tictactoe"' in stu and "gameVoiceFuzzy" in stu)
ok("S3 게임 마이크도 KoMicFuzzy.match 로 닮은 소리만 보정", "F.match(raw, [target])" in stu and "KoMicFuzzy" in stu)
ok("S4 개념 오답·다른 낱말은 행맨에서 채우지 않는다(간식 손실 없음)", "said !== it.word && said !== rest" in stu)
ok("S5 틱택토는 말한 초성만 치고 제출하지 않는다(확인은 학생이 누름)",
   "submitJamo" not in stu[stu.index("function tttVoiceAnswer"):stu.index("function tttVoiceAnswer") + 1500] and
   "submitTtt" not in stu[stu.index("function tttVoiceAnswer"):stu.index("function tttVoiceAnswer") + 1500])
ok("S6 선택형 게임(sprint·balloon·match·memory·timeline)에는 마이크 버튼 없음 — gameMicBtnHtml 은 hangman 1곳, tttMicKeyHtml 은 틱택토 1곳에서만",
   stu.count("gameMicBtnHtml(") == 2 and stu.count("tttMicKeyHtml(") == 2 and
   "gameMicBtnHtml('hangman')" in stu and "tttMicKeyHtml(!!tttFb)" in stu)
ok("S7 CSS — .game-mic · .ttt-key.mic", ".game-mic{" in css and ".ttt-key.mic{" in css)
ok("S8 기존 국어 마이크 4개 지점 유지 — blankInput · fixInput · essayInput · review 핵심어",
   stu.count("koTargetsAttr(") >= 3 and "koKeywordsAttr(it.keywords)" in stu and "rvKoKeywordsAttr(it.keywords)" in rev)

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
/* 같은 소리 계열의 자모 한 개만 바꾼 '닮은 발음' 변형을 만든다 (닮은 소리 보정이 실제로 도는지 보려는 검사용) */
window.__fuzzyVariant = function(term){
  var F=window.KoMicFuzzy; var map={0:1,1:0,3:4,4:3,7:8,8:7,9:10,10:9,12:13,13:12};
  for(var i=0;i<term.length;i++){
    var c=term.charCodeAt(i); if(c<0xAC00||c>0xD7A3) continue;
    var k=c-0xAC00, cho=Math.floor(k/588), jung=Math.floor((k%588)/28), jong=k%28;
    if(map[cho]!==undefined){
      var nc=String.fromCharCode(0xAC00+map[cho]*588+jung*28+jong);
      var v=term.slice(0,i)+nc+term.slice(i+1);
      var m=F.match(v,[term]);
      if(m && m.changed && m.text===term) return v;
    }
  }
  return term;
};
"""

from playwright.sync_api import sync_playwright  # noqa: E402

errors = []
ENV = None
if not os.environ.get("LD_LIBRARY_PATH") and os.path.isdir("/workspace/work/tamsa-mobile-check/libs"):
    ENV = dict(os.environ)
    ENV["LD_LIBRARY_PATH"] = "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs"


def wire(pg):
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)[:200]))

    def _c(m):
        if m.type == "error" and "AudioContext" not in (m.text or ""):
            errors.append("console:" + (m.text or "")[:200])
    pg.on("console", _c)


def staff_login(pg, base):
    pg.goto(base, wait_until="load")
    pg.wait_for_timeout(1800)
    pg.evaluate("""() => {
        const id = document.getElementById('loginId');
        if (id) { id.value = 'admin'; id.dispatchEvent(new Event('input')); }
        const tg = document.getElementById('staffToggle');
        if (tg) tg.click();
        const pw = document.getElementById('staffPw');
        if (pw) pw.value = '2468';
        const go = document.getElementById('staffOpen');
        if (go) go.click();
    }""")
    pg.wait_for_timeout(1600)


UNIT = "ele-vocab"
NEW_CTX = dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
               user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME, env=ENV) if ENV else p.chromium.launch(executable_path=CHROME)

    # ---------------------------------------------------------------- B. 행맨 — 단어를 말하면 채워진다
    ctxb = b.new_context(**NEW_CTX)
    ctxb.add_init_script(MOCK)
    pg = ctxb.new_page()
    wire(pg)
    staff_login(pg, BASE)
    pg.evaluate("(id)=>window.KorApp.openUnit(id)", UNIT)
    pg.wait_for_timeout(800)
    pg.evaluate("(id)=>{var u=window.KOR_UNITS[id]; window.KorApp.startGame('hangman', u);}", UNIT)
    pg.wait_for_timeout(500)
    ok("B1 행맨에 [🎤 말로 답하기] 버튼(마이크 모드와 무관하게 게임 화면에 보임)",
       pg.evaluate("document.querySelectorAll('[data-gmic=\"hangman\"]').length") == 1 and
       "🎤 말로 답하기" in pg.inner_text('[data-gmic="hangman"]') and pg.evaluate("localStorage.getItem('koMicMode')") is None,
       pg.inner_text('[data-gmic="hangman"]') if pg.query_selector('[data-gmic="hangman"]') else "none")
    w1 = pg.evaluate("window.KorApp.game().current().word")
    v1 = pg.evaluate("(t)=>window.__fuzzyVariant(t)", w1)
    pg.click('[data-gmic="hangman"]')
    pg.wait_for_timeout(250)
    ok("B2 버튼 터치 → ko-KR 듣기 · '🎤 듣는 중…'", pg.evaluate("(window.__micMock.last||{}).lang") == "ko-KR" and
       "듣는 중" in pg.inner_text('[data-gmic="hangman"]'))
    pg.evaluate("(v)=>window.__micMock.last.emit([{t:'어… '+v, final:true}])", v1)
    pg.wait_for_timeout(500)
    hs = pg.evaluate("(function(){var g=window.KorApp.game(); return {filled:g.state.filled, solved:g.state.solved, score:g.score(), snacks:g.state.snacks};})()")
    ok("B3 말한 닮은 발음 '…%s' → '%s' 보정 → 행맨 단어 완성(+100)" % (v1, w1),
       hs["solved"] == 1 and "".join(hs["filled"]) == w1 and hs["score"] == 100 and hs["snacks"] == 10, hs)
    ok("B3b 행맨 채점 표시 '✅ 맞혔어요! %s'" % w1,
       bool(pg.query_selector(".hang-fb.ok")) and w1 in pg.inner_text(".hang-fb"))
    pg.screenshot(path=os.path.join(SHOTS, "kr_hangman_mic_390.png"))
    pg.wait_for_timeout(1400)                     # 다음 단어로 넘어간다
    w2 = pg.evaluate("window.KorApp.game().current().word")
    pg.click('[data-gmic="hangman"]')
    pg.wait_for_timeout(250)
    pg.evaluate("()=>window.__micMock.last.emit([{t:'가나다라마', final:true}])")
    pg.wait_for_timeout(450)
    hw = pg.evaluate("(function(){var g=window.KorApp.game(); return {filled:g.state.filled, snacks:g.state.snacks, wrongs:g.state.wrongs};})()")
    ok("B4 다른 낱말('가나다라마' ≠ '%s') — 보정·채우기 없음 · 간식·점수 그대로" % w2,
       hw["filled"] == [] and hw["snacks"] == 10 and hw["wrongs"] == 0, hw)
    tt = pg.inner_text("#toast") if pg.query_selector("#toast") else ""
    ok("B4b '다시 말해 보세요' 안내", "다시 말해 보세요" in tt, tt)
    ok("B5 행맨 390px — 버튼·게임 영역 가로 넘침 0",
       pg.evaluate("(function(){var gb=document.getElementById('gameBody'); var el=document.querySelector('[data-gmic=\"hangman\"]'); var r=el.getBoundingClientRect(); return gb.scrollWidth <= gb.clientWidth + 1 && r.right <= window.innerWidth + 0.5 && r.left >= -0.5;})()"))
    ctxb.close()

    # ---------------------------------------------------------------- C. 틱택토 — 말한 낱말의 초성을 친다(확인은 학생이)
    ctxb = b.new_context(**NEW_CTX)
    ctxb.add_init_script(MOCK)
    pg = ctxb.new_page()
    wire(pg)
    staff_login(pg, BASE)
    pg.evaluate("(id)=>window.KorApp.openUnit(id)", UNIT)
    pg.wait_for_timeout(800)
    pg.evaluate("(id)=>{var u=window.KOR_UNITS[id]; window.KorApp.startGame('tictactoe', u);}", UNIT)
    pg.wait_for_timeout(500)
    pg.click(".ttt-cell")
    pg.wait_for_timeout(350)
    q = pg.evaluate("(function(){var g=window.KorApp.game(); var q=g.quizzes[g.state.cell]; return g.state.phase==='quiz' ? {a:q.a, cho:q.cho} : null;})()")
    ok("C1 빈 칸을 눌러 초성 문제가 열림", bool(q), q)
    ok("C2 초성 키판에 [🎤말로] 마이크 키 1개(자음 14 + 🎤말로 + ⌫ + 확인=2칸 = 17버튼·18칸·3줄 그대로)",
       pg.evaluate("document.querySelectorAll('[data-gmic=\"tictactoe\"]').length") == 1 and
       pg.inner_text('[data-gmic="tictactoe"]') == "🎤말로" and
       pg.evaluate("document.querySelector('.ttt-keys').children.length") == 17 and
       pg.evaluate("(function(){var k=document.querySelector('.ttt-keys'); var tops={}; Array.prototype.forEach.call(k.children,function(c){tops[Math.round(c.getBoundingClientRect().top)]=1;}); return Object.keys(tops).length;})()") == 3 and
       pg.evaluate("(function(){var k=document.querySelector('.ttt-keys'); return k.getBoundingClientRect().right <= window.innerWidth + 0.5;})()"),
       pg.evaluate("document.querySelector('.ttt-keys') ? document.querySelector('.ttt-keys').children.length : -1"))
    v = pg.evaluate("(t)=>window.__fuzzyVariant(t)", q["a"])
    pg.click('[data-gmic="tictactoe"]')
    pg.wait_for_timeout(250)
    ok("C3 마이크 키 터치 → ko-KR 듣기 · '🎤듣는중'", pg.evaluate("(window.__micMock.last||{}).lang") == "ko-KR" and
       "듣는중" in pg.inner_text('[data-gmic="tictactoe"]'), pg.inner_text('[data-gmic="tictactoe"]'))
    pg.evaluate("(v)=>window.__micMock.last.emit([{t:'그… '+v, final:true}])", v)
    pg.wait_for_timeout(400)
    ts = pg.evaluate("(function(){var g=window.KorApp.game(); return {typed:g.state.typed.slice(), phase:g.state.phase};})()")
    ok("C4 말한 닮은 발음 '…%s' → '%s' 보정 → 초성 %s 를 자음 키로 친다" % (v, q["a"], "".join(q["cho"])),
       ts["typed"] == q["cho"], (ts, q["cho"]))
    ok("C5 자동 제출 금지 — 아직 채점되지 않은 문제 상태(확인은 학생이 누른다)",
       ts["phase"] == "quiz" and not pg.query_selector(".ttt-fb.ok") and not pg.query_selector(".ttt-fb.no"))
    pg.click("[data-ttb]")                        # ⌫ — 제출 전 수정
    pg.wait_for_timeout(200)
    ok("C6 제출 전 ⌫ 로 고칠 수 있다", pg.evaluate("window.KorApp.game().state.typed.length") == len(q["cho"]) - 1)
    pg.click('[data-gmic="tictactoe"]')
    pg.wait_for_timeout(220)
    pg.evaluate("(v)=>window.__micMock.last.emit([{t:v, final:true}])", q["a"])
    pg.wait_for_timeout(350)
    pg.click("[data-ttgo]")
    pg.wait_for_timeout(400)
    tr = pg.evaluate("(function(){var g=window.KorApp.game(); return {board:g.state.board, correct:g.state.correct, score:g.score()};})()")
    ok("C7 [확인] → ⭕ 정답 처리 · 점수 +100", tr["correct"] == 1 and "o" in tr["board"] and tr["score"] == 100 and
       bool(pg.query_selector(".ttt-fb.ok")), tr)
    pg.screenshot(path=os.path.join(SHOTS, "kr_tictactoe_mic_390.png"))
    pg.wait_for_timeout(1400)                     # 채점 표시가 걷힌다(tttSettle)
    cells = pg.query_selector_all(".ttt-cell:not([disabled])")
    if cells:
        cells[0].click()
        pg.wait_for_timeout(350)
        q2 = pg.evaluate("(function(){var g=window.KorApp.game(); if(g.state.phase!=='quiz') return null; var q=g.quizzes[g.state.cell]; return {a:q.a, cho:q.cho};})()")
        if q2:
            pg.click('[data-gmic="tictactoe"]')
            pg.wait_for_timeout(220)
            pg.evaluate("()=>window.__micMock.last.emit([{t:'가나', final:true}])")
            pg.wait_for_timeout(350)
            w2t = pg.evaluate("(function(){var g=window.KorApp.game(); return {typed:g.state.typed.slice(), phase:g.state.phase};})()")
            ok("C8 다른 낱말 '가나' → 보정 없이 말한 대로 ㄱㄴ 만 쳐진다(제출 전) · 정답 '%s'" % q2["a"],
               w2t["typed"] == ["ㄱ", "ㄴ"] and w2t["phase"] == "quiz", w2t)
    ok("C9 틱택토 390px — 키판 가로 넘침 0", pg.evaluate("(function(){var gb=document.getElementById('gameBody'); var k=document.querySelector('.ttt-keys'); return gb.scrollWidth <= gb.clientWidth + 1 && (!k || k.getBoundingClientRect().right <= window.innerWidth + 0.5);})()"))

    # ---------------------------------------------------------------- D. 선택형 게임에는 마이크 버튼 없음
    for gt in ["sprint", "balloon", "match", "memory", "timeline"]:
        pg.evaluate("(t)=>{var u=window.KOR_UNITS['%s']; window.KorApp.startGame(t, u);}" % UNIT, gt)
        pg.wait_for_timeout(350)
        cnt = pg.evaluate("document.querySelectorAll('#gameView [data-gmic]').length")
        ok("D 제외 게임 %s — 마이크 버튼 0개" % gt, cnt == 0, cnt)
    ctxb.close()
    b.close()

ok("E1 콘솔·페이지 오류 0", len(errors) == 0, errors[:3])

print("\n=== 실패 %d개 ===" % len(fails))
if fails:
    print(", ".join(fails))
sys.exit(1 if fails else 0)

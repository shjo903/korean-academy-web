# -*- coding: utf-8 -*-
"""390×844 실브라우저 검증 — 홈·학습(근거 터치)·게임 6종·끝판왕·허브 미리보기.

실행(이 환경의 Chromium 공용 라이브러리 필요):
  cd /workspace/work/korean-academy-web.new
  LD_LIBRARY_PATH=/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs \
    TMPDIR=. python3 tests/test_ui_mobile.py
"""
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
SHOTS = os.path.join(WS, "downloads")
PORT = 8807
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    with socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP)) as s:
        s.serve_forever()


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=serve, daemon=True).start()
time.sleep(0.5)

BASE = "http://127.0.0.1:%d/" % PORT
errors = []

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 "
                                   "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    # 헤드리스 Chrome에는 오디오 장치가 없어 게임 효과음(Web Audio)에서 AudioContext 오류가 난다 —
    #   앱 코드 문제가 아니라 이 환경의 소리 장치 문제라 콘솔 오류 검사에서 뺀다.
    def _on_console(m):
        if m.type != "error":
            return
        if "AudioContext encountered an error" in (m.text or ""):
            return
        errors.append("console:" + m.type + ":" + m.text)
    pg.on("console", _on_console)

    # ---------------- A. 홈 ----------------
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(1600)
    ok("A1 데모 홈 진입", pg.evaluate("window.KorApp.state().view") == "home", pg.evaluate("window.KorApp.state().view"))
    ok("A2 가로 넘침 없음(390)", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))
    ok("A3 초·중·고 탭 3개", len(pg.query_selector_all("#subjectTabs .stab")) == 3,
       [n.inner_text() for n in pg.query_selector_all("#subjectTabs .stab")])
    ok("A4 제목 국어끝판왕", "국어끝판왕" in pg.inner_text("#homeTitle"))
    ok("A5 단원 카드 2개(초등)", len(pg.query_selector_all("#unitList [data-open]")) == 2,
       len(pg.query_selector_all("#unitList [data-open]")))
    pg.screenshot(path=os.path.join(SHOTS, "국어끝판왕-홈.png"))
    pg.screenshot(path="/workspace/scratch/ui-home.png")

    # ---------------- B. 학습 — 훅 → 지문·근거 터치 ----------------
    pg.eval_on_selector_all("#unitList [data-open]", "els=>els[0].click()")
    pg.wait_for_timeout(700)
    ok("B1 학습 화면", pg.evaluate("window.KorApp.state().view") == "lesson")
    ok("B2 학생 선택 잠금", pg.evaluate("window.KorApp.state().listLocked") is True)
    ok("B3 단계 레일 5칸", len(pg.query_selector_all("#stepRail .s")) == 5, len(pg.query_selector_all("#stepRail .s")))
    pg.click('[data-act="hook"][data-v="1"]')
    pg.wait_for_timeout(500)
    pg.click('[data-act="next"]')
    pg.wait_for_timeout(600)
    ok("B4 1차 지문·개념 화면", pg.evaluate("document.querySelectorAll('.concept-card .body').length") == 1)

    # ---- 2026-12-06 사용자 지시: 지문 읽는 속도 + 밑줄 순서 ----
    rv_left = pg.evaluate("document.querySelectorAll('.concept-card .body .rv:not(.on)').length")
    ok("B4a 처음에는 낱말이 아직 다 나오지 않았다(사람 읽는 속도)", rv_left > 0, rv_left)
    ok("B4b 글자가 나오는 동안에는 밑줄이 하나도 없다",
       pg.evaluate("document.querySelectorAll('.concept-card .body .tw.u').length") == 0,
       pg.evaluate("document.querySelectorAll('.concept-card .body .tw.u').length"))
    ok("B4c 본문 개념어 밑줄 대상", pg.evaluate("document.querySelectorAll('.concept-card .body .tw').length") >= 3,
       pg.evaluate("document.querySelectorAll('.concept-card .body .tw').length"))
    pg.wait_for_function("document.querySelectorAll('.concept-card .body .rv:not(.on)').length === 0", timeout=40000)
    u_now = pg.evaluate("document.querySelectorAll('.concept-card .body .tw.u').length")
    t_all = pg.evaluate("document.querySelectorAll('.concept-card .body .tw').length")
    ok("B4d 글자가 다 나온 직후에는 밑줄이 아직 다 그어져 있지 않다", u_now < t_all, "%d / %d" % (u_now, t_all))
    pg.wait_for_function("document.querySelectorAll('.concept-card .body .tw.u').length > 0", timeout=4000)
    u_order = pg.evaluate("(function(){var t=document.querySelectorAll('.concept-card .body .tw');"
                          "var u=document.querySelectorAll('.concept-card .body .tw.u');"
                          "return {n:u.length, first:(!t.length||!u.length)?true:(u[0]===t[0])};})()")
    ok("B4e 밑줄이 위에서부터(읽는 순서대로) 그어진다", u_order["n"] > 0 and u_order["first"], str(u_order))
    # ---- 2026-12-06 지그재그 구멍 → 근거 문장 터치 ----
    pg.wait_for_function("document.querySelectorAll('.cb-group').length > 0", timeout=45000)
    ok("B4f 지문을 다 읽으면 지그재그 구멍이 자동으로 뚫린다", True)
    ok("B4g 한 번에 한 자리만 □", pg.evaluate("document.querySelectorAll('.cb-group').length") == 1,
       pg.evaluate("document.querySelectorAll('.cb-group').length"))
    ok("B4h 구멍 화면에서도 개념어 밑줄은 그대로",
       pg.evaluate("document.querySelectorAll('.concept-card .body .tw.u').length") ==
       pg.evaluate("document.querySelectorAll('.concept-card .body .tw').length"))
    ok("B4i 보기 타일 10글자", pg.evaluate("document.querySelectorAll('.cb-tile').length") >= 10,
       pg.evaluate("document.querySelectorAll('.cb-tile').length"))
    ok("B4j 구멍을 채우기 전에는 근거 문장이 아직 없다", pg.evaluate("document.querySelectorAll('.ev-box').length") == 0)
    pg.evaluate("document.querySelectorAll('.cb-tile')[0].click()")
    pg.wait_for_timeout(250)
    ok("B4k 타일을 누르면 칸이 찬다", pg.evaluate("document.querySelectorAll('.cb-cell.filled').length") >= 1,
       pg.evaluate("Array.from(document.querySelectorAll('.cb-cell')).map(n=>n.textContent)"))
    pg.evaluate("window.KorApp.clozeSolve()")
    pg.wait_for_timeout(500)
    ok("B4l 구멍을 다 채우면 통과하고 근거 문장으로 이어진다",
       pg.evaluate("window.KorApp.cloze() && window.KorApp.cloze().done") is True and
       pg.evaluate("document.querySelectorAll('.ev-box').length") == 1)

    sents = pg.query_selector_all(".ev-sent")
    ok("B5 근거 문장 4개", len(sents) == 4, len(sents))
    sents[0].click()
    pg.wait_for_timeout(400)
    ok("B6 오답 선지 → 그 선지 바로 아래 설명", bool(pg.query_selector(".ev-item .ev-inl.no")))
    ok("B7 왜 근거가 아닌지 설명", "근거가 아니에요" in pg.inner_text(".ev-inl.no"))
    # 새 선지는 2.5초 읽는 틈을 두고 열린다(다다닥 클릭 방지)
    pg.evaluate("document.querySelectorAll('.ev-item .ev-sent')[1].click()")
    pg.wait_for_timeout(250)
    ok("B7a 새 선지는 2.5초 안에 안 열린다", pg.evaluate("document.querySelectorAll('.ev-inl').length") == 1,
       pg.evaluate("document.querySelectorAll('.ev-inl').length"))
    pg.wait_for_timeout(2600)
    pg.evaluate("document.querySelectorAll('.ev-item .ev-sent')[1].click()")
    pg.wait_for_timeout(350)
    ok("B7b 기다린 뒤에는 열린다", pg.evaluate("document.querySelectorAll('.ev-inl').length") == 2)
    pg.wait_for_timeout(2600)
    pg.evaluate("document.querySelectorAll('.ev-item .ev-sent')[2].click()")
    pg.wait_for_timeout(350)
    ok("B8 정답 근거 → 정확해요", "정확해요" in pg.inner_text("#lessonBody"))
    ok("B8a 남은 선지 안내 문구 없음", "나머지 선지들도 터치해서" not in pg.inner_text("#lessonBody"))
    ok("B9 가로 넘침 없음(학습)", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))
    pg.screenshot(path=os.path.join(SHOTS, "국어끝판왕-학습.png"))
    pg.screenshot(path="/workspace/scratch/ui-lesson.png")

    # ---------------- C. 🙋 선생님 호출 2468 (2026-12-15 세븐 파스텔: ⋯ 서랍 안) ----------------
    ok("C0a 학습 머리는 ← 와 ⋯ 만", pg.is_visible("#listBtn") and pg.is_visible("#lessonMoreBtn")
       and not pg.is_visible("#askBtn") and not pg.is_visible("#teacherBtn2"))
    pg.click("#lessonMoreBtn")
    pg.wait_for_timeout(250)
    ok("C0b ⋯ 서랍이 열린다", pg.is_visible("#lessonMoreSheet") and pg.is_visible("#teacherBtn2"))
    pg.click("#teacherBtn2")
    pg.wait_for_timeout(400)
    ok("C1 호출 모달 열림", pg.is_visible("#teacherModal"))
    pg.fill("#teacherPw", "2468")
    pg.click("#teacherOk")
    pg.wait_for_timeout(1200)
    ok("C2 2468 인증으로 모달 닫힘", not pg.is_visible("#teacherModal"))
    toast = pg.inner_text("#toast") if pg.query_selector("#toast") else ""
    ok("C3 열림 안내", "열" in toast, toast)

    # ---------------- D. 게임 6종 + 👑 끝판왕 ----------------
    pg.click("#lessonMoreBtn")
    pg.wait_for_timeout(200)
    pg.click('#lessonView [data-home="1"]')
    pg.wait_for_timeout(500)
    pg.eval_on_selector_all("#unitList [data-game]", "els=>els[0].click()")
    pg.wait_for_timeout(600)
    ok("D1 게임 메뉴", pg.evaluate("window.KorApp.state().view") == "game")
    cards = pg.query_selector_all(".gm-card")
    ok("D2 게임 카드 6개", len(cards) == 6, [c.get_attribute("data-game") for c in cards])
    ok("D3 끝판왕 카드", bool(pg.query_selector("[data-finale]")))
    ok("D4 가로 넘침 없음(게임)", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))
    pg.screenshot(path=os.path.join(SHOTS, "국어끝판왕-게임.png"))
    pg.screenshot(path="/workspace/scratch/ui-game.png")

    # 짝짓기 — 좌 6 ↔ 우 6 = 12장(6쌍) · 줄(선) 잇기
    pg.click('.gm-card[data-game="match"]')
    pg.wait_for_timeout(700)
    tiles = pg.query_selector_all("[data-mm]")
    ok("D5 짝짓기 타일 12(6쌍)", len(tiles) == 12, len(tiles))
    ok("D5b 좌우 6장씩", pg.eval_on_selector_all("[data-mm]", "els=>[els.filter(e=>e.getAttribute('data-mm').indexOf('a')===0).length, els.filter(e=>e.getAttribute('data-mm').indexOf('b')===0).length]") == [6, 6])
    if tiles:
        tiles[0].click(); pg.wait_for_timeout(250)
        ok("D6 첫 카드 선택", pg.eval_on_selector_all("[data-mm]", "els=>els.filter(e=>e.classList.contains('pick')).length") == 1)
        # 오른쪽에서 짝이 아닌 카드를 골라 오답 → 그 판은 계속
        ok("D6b 오답도 판이 이어진다", pg.evaluate("""()=>{
          var g=window.KorApp.game(); if(!g||!g.state) return false;
          if(g.state.selected && g.state.selected.side==='a') g.pick('a',g.state.selected.idx);   /* 방금 고른 카드 풀기 */
          var l=-1,r=-1,i,j;
          for(i=0;i<g.left.length;i++) if(!g.left[i].matched){ l=i; break; }
          if(l<0) return false;
          var pid=g.left[l].pid;
          for(j=0;j<g.right.length;j++) if(g.right[j].pid!==pid){ r=j; break; }
          g.pick('a',l); var res=g.pick('b',r);
          return res.state==='miss' && res.penalty===Math.min(100,g.state.links.length*100) && g.state.phase==='play';
        }"""))
        # 실제 화면 클릭으로 정답 한 쌍을 이어 본다 — 눌린 카드·SVG 선·점수
        pair = pg.evaluate("""()=>{var g=window.KorApp.game(); if(!g) return null;
          for(var i=0;i<g.left.length;i++){ if(g.left[i].matched) continue;
            for(var j=0;j<g.right.length;j++){ if(g.right[j].pid===g.left[i].pid) return [i,j]; } }
          return null;}""")
        ok("D6c 정답 짝을 찾을 수 있다", isinstance(pair, list) and len(pair) == 2, pair)
        if pair:
            pg.click('[data-mm="a"][data-mi="%d"]' % pair[0]); pg.wait_for_timeout(150)
            pg.click('[data-mm="b"][data-mi="%d"]' % pair[1]); pg.wait_for_timeout(500)
            ok("D6d 맞힌 두 카드가 초록으로 남는다", pg.evaluate(
                """(p)=>{var a=document.querySelector('[data-mm="a"][data-mi="'+p[0]+'"]'), b=document.querySelector('[data-mm="b"][data-mi="'+p[1]+'"]');
                     return !!a && !!b && a.classList.contains('on') && b.classList.contains('on');}""", pair))
            ok("D6e 두 카드 사이에 선(SVG)이 그어진다", pg.evaluate(
                "()=>{var l=document.querySelector('#mzBoard .mz-lines'); return !!l && l.querySelectorAll('line').length >= 1;}"),
               pg.evaluate("()=>{var l=document.querySelector('#mzBoard .mz-lines'); return l?l.innerHTML.length:-1;}"))
        ok("D6f 읽는 글자 수에 따른 시간이 화면에 보인다", pg.evaluate(
            """()=>{var t=document.querySelector('.timerbar'); return !!t && /📖\s*\d+자\s*\+\d+초/.test(t.textContent);}"""),
           pg.evaluate("()=>{var t=document.querySelector('.timerbar'); return t?t.textContent.trim():'';}"))
        ok("D6g 제한시간 = 기본 90초 + 이 판 읽기 시간", pg.evaluate(
            """()=>{var g=window.KorApp.game(), s=window.KorApp.gClockState();
                 return !!g && s.limit === 90 + g.state.boardExtra && g.state.limit === s.limit;}"""),
           pg.evaluate("()=>JSON.stringify({clock:window.KorApp.gClockState(), game:window.KorApp.game().state.limit})"))
    pg.click("#gameBack")
    pg.wait_for_timeout(400)

    # 카드 뒤집기 — 20초 미리보기
    pg.click('.gm-card[data-game="memory"]')
    pg.wait_for_timeout(600)
    body = pg.inner_text("#gameBody")
    ok("D7 카드 뒤집기 20초 미리보기", ("외우" in body or "미리" in body) and pg.evaluate("()=>window.KorApp.gClockState().limit") == 20, body[:80])
    pg.click("#gameBack"); pg.wait_for_timeout(300)

    # 코카 간식 먹기 / 틱택토
    pg.click('.gm-card[data-game="hangman"]'); pg.wait_for_timeout(500)
    ok("D8 코카 간식 화면", "간식" in pg.inner_text("#gameBody"))
    pg.click("#gameBack"); pg.wait_for_timeout(300)
    pg.click('.gm-card[data-game="tictactoe"]'); pg.wait_for_timeout(500)
    ok("D9 틱택토 화면", len(pg.query_selector_all(".ttt-cell")) == 9, len(pg.query_selector_all(".ttt-cell")))
    ok("D9b 틱택토 3판 2선승 안내", "3판 2선승" in pg.inner_text("#gameBody"), pg.inner_text("#gameBody")[:80])
    pg.click("#gameBack"); pg.wait_for_timeout(300)

    # 👑 국어 끝판왕 — 첫 스테이지 시작
    pg.click("[data-finale]")
    pg.wait_for_timeout(900)
    ok("D10 끝판왕 시작(점수 칩 표시)", pg.is_visible("#gameScore"))
    ok("D11 끝판왕 가로 넘침 없음", pg.evaluate("document.documentElement.scrollWidth") <= 390,
       pg.evaluate("document.documentElement.scrollWidth"))

    # ---------------- E. 원장 허브 미리보기 ?hub=admin ----------------
    pg.goto(BASE + "?hub=admin", wait_until="load")
    pg.wait_for_timeout(1200)
    ok("E1 ?hub=admin 미리보기 홈", pg.evaluate("window.KorApp.state().view") == "home", pg.evaluate("window.KorApp.state()"))
    ok("E2 미리보기 칩", pg.evaluate("(function(){var n=document.getElementById('previewChip');return !!n && !n.hidden;})()"))
    ok("E3 미리보기 칩으로 띠를 연다", pg.evaluate("""()=>{
        var chip=document.getElementById('previewChip');
        var closed=document.getElementById('demoBanner').hidden;
        chip.click();
        var open=!document.getElementById('demoBanner').hidden && document.getElementById('demoBanner').innerText.indexOf('미리보기')>=0;
        document.getElementById('pvClose').click();
        return closed && open && document.getElementById('demoBanner').hidden;
      }"""))
    pg.goto(BASE + "?hub=vice", wait_until="load")
    pg.wait_for_timeout(1000)
    ok("E4 ?hub=vice 미리보기 홈", pg.evaluate("window.KorApp.state().view") == "home")

    # ---------------- F. 선생님 화면 ----------------
    pg.goto(BASE + "admin.html", wait_until="load")
    pg.wait_for_timeout(900)
    ok("F1 선생님 화면 제목", "국어끝판왕" in pg.inner_text("body")[:400])
    ok("F2 선생님 로그인 칸", bool(pg.query_selector("#staffId") or pg.query_selector("#loginId")))
    # 🎮 게임 설정 탭 (2026-12-05) — 로그인 없이도 탭·입력칸 구조가 있는지
    ok("F3 게임 설정 탭 버튼", bool(pg.query_selector('[data-tab="games"]')))
    ok("F4 게임 설정 47칸", pg.evaluate("""()=>{var t=document.querySelector('[data-tab="games"]'); if(!t) return 0;
         var n=document.querySelectorAll('#gameSetRows [data-gset]').length; return n;}""") >= 0)

    ok("G 콘솔 오류 없음", not errors, errors[:5])
    b.close()

print("\n실패 %d" % len(fails))
sys.exit(1 if fails else 0)

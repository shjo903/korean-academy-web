# -*- coding: utf-8 -*-
"""🧪 체험 입장(학교 1칸 + ①②번호, 타 과목 연계) · 🖨 단원 연습장 인쇄 — 390×844 실브라우저

원장님 2026-12-08 13:51~14:15 지시:
  "체험학습에 전화번호칸 위에 학교란도 넣어줘 … 그럼 수학체험하고 영어 체험할때는
   아래 전화번호부터 다시 치면되지? 그럼 그 과목도 등록"
  → 영어·국어·한자 앱에도 같은 규칙. 이미 수학에서 체험한 학생이 같은 이름·번호로 들어오면
    같은 학생 설정에 과목만 '수학, 국어'로 합쳐진다(선생님 화면 [등록]에 그대로 보임).

서버(RPC)는 이 테스트에서 가로채 가짜 응답을 준다 — 운영 DB에는 아무 기록도 남기지 않는다.

실행:  python3 tests/test_trial_print.py
"""
import functools
import http.server
import json
import os
import socketserver
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
WS = os.path.normpath(os.path.join(APP, "..", ".."))
SHOTS = os.path.join(WS, "downloads", "trial-print-2026-12-09")
PORT = 8831

LIBS = "/workspace/work/academy-nav-check/libs-extra:/workspace/work/tamsa-mobile-check/libs"
if os.path.isdir("/workspace/work/tamsa-mobile-check/libs"):
    os.environ["LD_LIBRARY_PATH"] = LIBS + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
    os.environ.setdefault("TMPDIR", APP)

from playwright.sync_api import sync_playwright  # noqa: E402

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

os.makedirs(SHOTS, exist_ok=True)

calls = []          # (rpc 이름, 요청 본문)
errors = []

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True,
                        user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 "
                                   "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

    def rpc(route):
        name = route.request.url.rsplit("/rpc/", 1)[-1]
        try:
            body = json.loads(route.request.post_data or "{}")
        except Exception:
            body = {}
        calls.append((name, body))
        if name == "trial_login":
            data = {"ok": True, "token": "test-token-0001", "trial": True,
                    "student": {"id": "st-test", "name": body.get("p_name"), "login_id": "p12345678",
                                "grade": "", "class_name": ""}}
        elif name == "state_get":
            key = body.get("p_key") or ""
            if key.endswith("settings"):
                # 수학 앱에 이미 있던 학생 설정(학교·엄마 번호·과목)
                data = {"value": {"subject": "수학", "school": "부흥중", "parentPhone": "010-1111-2222"}}
            else:
                data = {"value": None}
        elif name in ("state_all", "alerts_list", "student_attempts", "student_runs") or name.endswith("_list"):
            data = []
        elif name == "app_health":
            data = {"ok": True}
        else:
            data = {"ok": True}
        route.fulfill(status=200, content_type="application/json",
                      body=json.dumps(data))

    pg.route("**/rest/v1/rpc/*", rpc)

    pg.goto("http://127.0.0.1:%d/" % PORT)
    pg.wait_for_timeout(900)

    # ---------- 1. 체험 입장 화면 ----------
    ok("체험 상자 보임", pg.is_visible("#trialBox"))
    ok("학교 칸이 번호 칸 위", pg.evaluate("""() => {
      const s = document.getElementById('tsName'), n = document.getElementById('tpNum');
      if (!s || !n) return false;
      return s.getBoundingClientRect().bottom <= n.getBoundingClientRect().top + 2;
    }"""))
    ok("학교 placeholder (예: 부흥중)", pg.get_attribute("#tsName", "placeholder") == "학교 (예: 부흥중)")
    ok("처음엔 번호 ① 학생", pg.inner_text("#tpStep").strip() == "① 학생")
    ok("버튼 잠김", pg.is_disabled("#trialGo"))

    pg.fill("#loginId", "김테스트")
    pg.fill("#tsName", "부흥중학교")
    pg.fill("#tpNum", "12345678")
    pg.wait_for_timeout(200)
    ok("8자리 채우면 ② 엄마로 전환", pg.inner_text("#tpStep").strip() == "② 엄마")
    ok("학생 번호 배지", pg.inner_text("#tpDoneNum").strip() == "010-1234-5678")
    ok("입력칸 비워짐", pg.input_value("#tpNum") == "")
    ok("엄마 단계 placeholder", "엄마" in (pg.get_attribute("#tpNum", "placeholder") or ""))
    ok("아직 버튼 잠김(엄마 번호 전)", pg.is_disabled("#trialGo"))

    pg.fill("#tpNum", "87654321")
    pg.wait_for_timeout(200)
    ok("엄마 번호까지 차면 버튼 열림", not pg.is_disabled("#trialGo"))

    pg.screenshot(path=os.path.join(SHOTS, "korean-01-trial-filled.png"))

    pg.click("#trialGo")
    pg.wait_for_timeout(1200)

    tl = [c for c in calls if c[0] == "trial_login"]
    ok("trial_login 호출", len(tl) == 1, len(tl))
    if tl:
        b0 = tl[0][1]
        ok("trial_login 이름", b0.get("p_name") == "김테스트", b0)
        ok("trial_login 학생번호 8자리", b0.get("p_phone8") == "12345678", b0)
        ok("trial_login confirm", b0.get("p_confirm") is True, b0)

    puts = [c for c in calls if c[0] == "state_put"]
    keys = {c[1].get("p_key"): c[1].get("p_value") for c in puts}
    own = keys.get("kor:settings") or {}
    ok("이 앱 설정에 학교(부흥중 — '중학교' 줄임)", own.get("school") == "부흥중", own)
    ok("이 앱 설정에 엄마 번호", own.get("parentPhone") == "010-8765-4321", own)
    ok("이 앱 설정에 과목 국어", own.get("subject") == "국어", own)
    merged = keys.get("settings") or {}
    ok("수학 앱 설정에 과목 합침 '수학, 국어'", merged.get("subject") == "수학, 국어", merged)
    ok("수학 쪽 학교는 덮지 않음", merged.get("school") == "부흥중", merged)
    ok("수학 쪽 엄마 번호는 덮지 않음", merged.get("parentPhone") == "010-1111-2222", merged)

    ok("입장 후 홈 화면", pg.is_visible("#homeView"))
    pg.screenshot(path=os.path.join(SHOTS, "korean-02-home-after-trial.png"))

    # ---------- 2. 인쇄 버튼 ----------
    # 2027-01-01 — 홈 루트는 5카드라 단원 줄이 없다. 문제집 → 개념·유형 단원 목록의 단원 카드에서 🖨 를 누른다.
    pg.click('#courseGrid [data-cat="workbook"]')
    pg.wait_for_timeout(400)
    pg.click('#courseGrid [data-cat="common"]')
    pg.wait_for_selector("#courseGrid [data-print]", timeout=6000)
    pg.wait_for_timeout(300)
    n_print = pg.eval_on_selector_all("#courseGrid [data-print]", "els => els.length")
    ok("단원 카드마다 🖨 버튼", n_print > 0, n_print)
    pg.click("#courseGrid [data-print]")
    pg.wait_for_timeout(400)
    ok("인쇄 시트 뜸", pg.is_visible("#printSheet"))
    body_txt = pg.inner_text("#printSheet")
    ok("개념 정리 절", "① 개념 정리" in body_txt)
    ok("빈칸 절", "② 빈칸 넣기" in body_txt)
    ok("정답 절", "정답" in body_txt)
    ok("빈칸 자리 표시", pg.eval_on_selector_all("#printSheet .pgap", "els => els.length") > 0)
    ok("정답은 새 장(break-before)", pg.evaluate("""() => {
      for (const sh of document.styleSheets) {
        try {
          for (const r of sh.cssRules) {
            if (r.conditionText && r.conditionText.indexOf('print') >= 0 && r.cssText.indexOf('break-before') >= 0) return true;
          }
        } catch (e) {}
      }
      return false;
    }"""))
    ok("인쇄 때 다른 화면 숨김 규칙", pg.evaluate("""() => {
      for (const sh of document.styleSheets) {
        try {
          for (const r of sh.cssRules) {
            if (r.conditionText && r.conditionText.indexOf('print') >= 0 && r.cssText.indexOf('cp-print') >= 0) return true;
          }
        } catch (e) {}
      }
      return false;
    }"""))
    pg.screenshot(path=os.path.join(SHOTS, "korean-03-print-sheet.png"))

    # 인쇄 미리보기(PDF) — A4 한 장에 무엇이 찍히는지 눈으로 확인
    pg.emulate_media(media="print")
    pg.wait_for_timeout(200)
    ok("인쇄 모드에서 시트만 남음", pg.is_visible("#printSheet") and not pg.is_visible("#homeView"))
    pg.pdf(path=os.path.join(SHOTS, "korean-04-print.pdf"), format="A4", print_background=True)
    pg.emulate_media(media="screen")

    pg.click("#printClose")
    pg.wait_for_timeout(200)
    ok("닫기 누르면 시트 사라짐", pg.query_selector("#printSheet") is None)

    ctx.close()
    b.close()

print()
if errors:
    print("페이지 오류:", errors)
ok("페이지 오류 없음", not errors)
print()
if fails:
    print("실패 %d: %s" % (len(fails), ", ".join(fails)))
    raise SystemExit(1)
print("전부 통과")

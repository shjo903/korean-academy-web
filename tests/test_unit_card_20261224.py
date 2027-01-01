# -*- coding: utf-8 -*-
"""🎨 단원 목록 카드 — 영어끝판왕식 통일 (2026-12-24 원장님 지시).

  원장님: "카드 디자인은 영어가 좋네 수학과 다른 과목들 영어처럼 바꿔줘"
  기준: work/english-academy-web/assets/grammar.css .gg-chap (천일문 문법 단원 카드)
    · 왼쪽 학년군 주색 세로 띠(border-left 5px · border-radius 4px 18px 18px 18px)
    · 연한 과목색 번호 박스(Ⅰ · Ⅲ …) · 진한 제목 + 부제(학년·문항 수 그대로)
    · 오른쪽 알약 — 시작 / N% / 완료 · 연습장 인쇄 단추(🖨) 그대로
  초등 살구 · 중등 코랄 · 고등 테라코타 주색은 그대로 이어받는다.
  (화면 실측은 Playwright 검증 — downloads/unit-cards-20261224/)

  python3 tests/test_unit_card_20261224.py
"""
import re

def _ver(src, name):
    mm = re.search(re.escape(name) + r'\?v=([0-9a-z]+)', src)
    return mm.group(1) if mm else ''
def _ver_ge(src, name, minv):
    v = _ver(src, name)
    return bool(v) and v >= minv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


def read(p):
    return open(os.path.join(APP, p), encoding="utf-8").read()


css = read("assets/bright-home.css")
js = read("js/student.js")
idx = read("index.html")

ok("1 왼쪽 학년군 주색 세로 띠 (5px · 4px 18px 18px 18px)",
   "border-left: 5px solid var(--bh-hue) !important" in css and
   "border-radius: 4px 18px 18px 18px !important" in css)
ok("2 연한 번호 박스 (.ic → --bh-wash 바탕 · --bh-deep 글자)",
   "background: var(--bh-wash) !important; color: var(--bh-deep) !important" in css)
ok("3 오른쪽 알약 (.cg-go · 완료 초록)", "#homeView #courseGrid .cg-go {" in css and
   ".cg-go.done { background: #EFF8EC" in css)
ok("4 예전 번호 배지 그라데이션 제거",
   "linear-gradient(160deg, var(--tc-a, var(--bh-hue)) 0%, var(--sc, var(--bh-hue)) 100%)" not in css)
ok("5 제목·부제 줄바꿈 허용 (글자 잘림 없음)",
   "white-space: normal; word-break: keep-all; overflow-wrap: anywhere" in css)
ok("6 인쇄 단추 자리 유지 (.mprint)", "#homeView #courseGrid .mrow:not(.cg-big):not(.cg-sub) .mprint" in css)
ok("7 student.js — miniGoOf · 진행률 · 카드 알약 · 인쇄 단추",
   "function miniGoOf(id)" in js and "function miniDonePctOf(id)" in js and
   "extra: '<span class=\"cg-go'" in js and "class=\"mprint\"" in js)
ok("8 단원 줄 클릭·인쇄 처리 그대로", "miniBindUnits" in js and "closest('[data-print]')" in js)
ok("9 학년군별 주색 유지 (초등 #EB9553 · 중등 #E07A5F · 고등 #D2694F)",
   'data-sub="ele"] {\n  --bh-hue: #EB9553' in css and 'data-sub="mid"] {\n  --bh-hue: #E07A5F' in css and
   'data-sub="hig"] {\n  --bh-hue: #D2694F' in css)
ok("10 캐시버스터 갱신 (2027-01-01 이후 버전)", _ver_ge(idx, "assets/bright-home.css", "20261224uc") and _ver_ge(idx, "js/student.js", "20261226c"))

print("\n=== 단원 카드 영어식 통일 : %s ===" % ("전부 통과" if not fails else "실패 %d" % len(fails)))
sys.exit(0 if not fails else 1)

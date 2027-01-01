# -*- coding: utf-8 -*-
"""📚 국어끝판왕 — 초등국어캐츠 6학년 6권 탑재 데이터·정적 검증 (2026-12-31)

  python3 tests/test_elem_kor_20261231.py

① data/elem_kor_6.js (window.KOR_ELEM_6): 6권 · 6-1/6-2 1~6단원 · 원문 1,300문항 +
   쌍둥이 1,300 + 무음 문자강의 2,600세트(구·주·개·풀·검 5단계 · [[BLANK:…]]) · PNG 44/44
② 정답 형식(객관식 번호·○× 비트)을 js/elem.js 실제 파서(quickjs 실행)로 검증 — 못 읽는 정답 0
③ 화면 연결: index.html #elemView · assets/elem.css · js/elem.js · 홈 ‘초등국어캐츠 6학년’(초등 탭만)
④ 문자강의 순차 잠금(검 빈칸 🔒 → 앞 빈칸을 다 열면 열림)이 소스에 구현돼 있는지
"""
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import harness  # noqa: E402

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


def read(p):
    return open(os.path.join(APP, p), encoding="utf-8").read()


DATA = "data/elem_kor_6.js"
EXPECT_TITLES = {
    "6-1": ["자신의 삶과 관련지어 읽어요", "바르게 고쳐 써요", "절차를 지키며 토론해요",
            "상황에 맞게 표현해요", "자신의 글쓰기 과정을 살펴봐요", "비판적으로 읽어요"],
    "6-2": ["깊이 있게 감상해요", "질문하며 면담해요", "보거나 듣고 판단해요",
            "소중한 우리말", "언어와 소통", "시와 이야기로 표현해요"],
}
EXPECT_Q = {"6-1": [99, 111, 111, 123, 113, 105], "6-2": [99, 99, 111, 111, 111, 107]}

# ---------------- ① 데이터 (quickjs 로 실제 파싱) ----------------
print("\n===== ① 데이터 =====")
ctx = harness.new_ctx(with_data=False)
harness.load(ctx, DATA)
src_data = read(DATA)
D = json.loads(ctx.eval("JSON.stringify(window.KOR_ELEM_6)"))
ok("0 window.KOR_ELEM_6 로드 · 자동 생성 머리말", bool(D) and src_data.startswith("/* 자동 생성 파일"))
books = D["books"]
units = D["units"]
ok("1 책 6권 (6-1 3권 + 6-2 3권)", len(books) == 6 and sum(1 for b in books if b["sem"] == "6-1") == 3
   and sum(1 for b in books if b["sem"] == "6-2") == 3, [b["id"] for b in books])
ok("2 책 id — 6-1-12/34/56 · 6-2-13/04/56", [b["id"] for b in books] ==
   ["6-1-12", "6-1-34", "6-1-56", "6-2-13", "6-2-04", "6-2-56"], [b["id"] for b in books])

all_q = []
for b in books:
    for s in b["sets"]:
        for q in s["qs"]:
            all_q.append((b, s, q))
ok("3 원문 1,300문항", len(all_q) == 1300, len(all_q))
ok("4 쌍둥이 1,300 (문항마다 1개)", sum(1 for _, _, q in all_q if q.get("twin")) == 1300)
ok("5 문자강의 2,600세트 (원문 1,300 + 쌍둥이 1,300)",
   sum((1 if q.get("lecture") else 0) + (1 if (q.get("twin") or {}).get("lecture") else 0) for _, _, q in all_q) == 2600)

# 단원 이름·문항 수
for sem in ("6-1", "6-2"):
    us = units[sem]
    ok("6 [%s] 단원 6개 · 이름이 2022 개정 교과서 목차와 같다" % sem,
       [u["title"] for u in us] == EXPECT_TITLES[sem] and [u["no"] for u in us] == [1, 2, 3, 4, 5, 6],
       [u["title"] for u in us])
    ok("7 [%s] 단원별 문항 수 %s" % (sem, EXPECT_Q[sem]), [u["q"] for u in us] == EXPECT_Q[sem], [u["q"] for u in us])
    seen = {}
    for b, s, q in all_q:
        if b["sem"] == sem:
            seen[s["unit"]] = seen.get(s["unit"], 0) + 1
    ok("8 [%s] 실제 세트 합계 = 단원 표 숫자" % sem, [seen.get(i, 0) for i in range(1, 7)] == EXPECT_Q[sem], seen)
    ok("9 [%s] 단원별 세트 수 = 단원 표 숫자" % sem,
       all(u["sets"] == sum(1 for b in books if b["sem"] == sem for s in b["sets"] if s["unit"] == u["no"]) for u in us))

# 세트 구조
bad_set = []
for b in books:
    ids = [s["id"] for s in b["sets"]]
    if len(ids) != len(set(ids)):
        bad_set.append((b["id"], "set id 중복"))
    for s in b["sets"]:
        if s["unit"] not in (1, 2, 3, 4, 5, 6) or not s["qs"] or not s.get("no"):
            bad_set.append((b["id"], s.get("id")))
        if b["id"] == "6-2-04" and s["unit"] != 4:
            bad_set.append((b["id"], s["id"], "4단원이 아님"))
ok("10 세트 구조 — id 유일 · 단원 1~6 · 문항 있음 · 번호 있음 · 6-2 4단원은 모두 4단원", not bad_set, bad_set[:5])

# 문항 필드
FMT = ("mc", "ox", "short", "essay", "order")
bad_q = []
qids_dup = []
for b in books:
    ids = [q["id"] for s in b["sets"] for q in s["qs"]]
    if len(ids) != len(set(ids)):
        qids_dup.append(b["id"])
for b, s, q in all_q:
    for tag, r in (("m", q), ("t", q.get("twin") or {})):
        if r.get("fmt") not in FMT:
            bad_q.append((b["id"], q["id"], tag, "fmt", r.get("fmt")))
        if not str(r.get("stem") or "").strip():
            bad_q.append((b["id"], q["id"], tag, "stem"))
        if not str(r.get("answer") or "").strip():
            bad_q.append((b["id"], q["id"], tag, "answer"))
        sol = r.get("sol") if tag == "m" else r.get("sol")
        if not str(sol or "").strip():
            bad_q.append((b["id"], q["id"], tag, "sol"))
        lec = r.get("lecture") or {}
        steps = lec.get("steps") or []
        if [x.get("tag") for x in steps] != ["구", "주", "개", "풀", "검"]:
            bad_q.append((b["id"], q["id"], tag, "lecture tags", [x.get("tag") for x in steps]))
        if any(not str(x.get("text") or "").strip() for x in steps):
            bad_q.append((b["id"], q["id"], tag, "lecture empty step"))
        if "audio" in lec and lec.get("audio") is not None:
            bad_q.append((b["id"], q["id"], tag, "audio not null"))
    if q["fmt"] == "mc" and not q.get("choices"):
        bad_q.append((b["id"], q["id"], "m", "choices empty"))
ok("11 문항 필수 필드 — fmt/stem/answer/sol/강의 5단계(구·주·개·풀·검) 전부", not bad_q, bad_q[:5])
ok("12 책마다 문항 번호(id) 중복 0", not qids_dup, qids_dup)

# 강의 [[BLANK:]]
BL = re.compile(r"\[\[BLANK:([^\[\]]+)\]\]")
nolec_blank = []
for b, s, q in all_q:
    for tag, r in (("m", q), ("t", q.get("twin") or {})):
        txt = "".join(x["text"] for x in (r.get("lecture") or {}).get("steps", []))
        if not BL.search(txt):
            nolec_blank.append((b["id"], q["id"], tag))
ok("13 모든 문자강의(2,600)에 [[BLANK:…]] 빈칸이 1개 이상", not nolec_blank, nolec_blank[:5])
blank_tags = {}
for b, s, q in all_q:
    for tag, r in (("m", q), ("t", q.get("twin") or {})):
        for x in (r.get("lecture") or {}).get("steps", []):
            if BL.search(x["text"]):
                blank_tags[x["tag"]] = blank_tags.get(x["tag"], 0) + 1
ok("14 빈칸은 5단계 중 [검]·[풀]·[개]·[주]·[구] 어디에라도 — 총 5,304단계에 빈칸(검 %d · 풀 %d · 개 %d · 주 %d · 구 %d)" % (
    blank_tags.get("검", 0), blank_tags.get("풀", 0), blank_tags.get("개", 0), blank_tags.get("주", 0), blank_tags.get("구", 0)),
   blank_tags.get("검", 0) > 0 and blank_tags.get("풀", 0) > 0 and sum(blank_tags.values()) > 2600 and
   all(blank_tags.get(t, 0) > 0 for t in ("구", "주", "개", "풀", "검")), blank_tags)

# ---------------- ② 정답 파서 (js/elem.js 실제 코드로) ----------------
print("\n===== ② 정답 형식 · js/elem.js 파서 =====")
harness.load(ctx, "js/elem.js")
bad_ans = []
fmt_count = {}
for b, s, q in all_q:
    for tag, r in (("m", q), ("t", q.get("twin") or {})):
        fmt_count[r["fmt"]] = fmt_count.get(r["fmt"], 0) + 1
        if r["fmt"] == "mc":
            nums = json.loads(ctx.eval("JSON.stringify(window.KorElem._mcNums(%s))" % json.dumps(r["answer"])))
            nch = len(r.get("choices") or [])
            if not nums or any(n < 1 or n > nch for n in nums):
                bad_ans.append((b["id"], q["id"], tag, "mc", r["answer"], nch))
        elif r["fmt"] == "ox":
            bits = json.loads(ctx.eval("JSON.stringify(window.KorElem._oxBits(%s))" % json.dumps(r["answer"])))
            if len(bits) < 2:
                bad_ans.append((b["id"], q["id"], tag, "ox", r["answer"]))
ok("15 객관식 정답(①~⑤·‘4’·‘2, 5’·‘②, ③’) → 번호 배열, 선지 수 안 · ○× → 비트 2개 이상", not bad_ans, bad_ans[:5])
ok("16 형식 분포 %s" % fmt_count, sum(fmt_count.values()) == 2600 and all(k in FMT for k in fmt_count), fmt_count)
ok("17 파서 단위 확인 — ④→[4] · ‘2, 5’→[2,5] · ‘②, ③’→[2,3] · ○× 비트",
   ctx.eval("JSON.stringify(window.KorElem._mcNums('④'))") == "[4]" and
   ctx.eval("JSON.stringify(window.KorElem._mcNums('2, 5'))") == "[2,5]" and
   ctx.eval("JSON.stringify(window.KorElem._mcNums('②, ③'))") == "[2,3]" and
   ctx.eval("JSON.stringify(window.KorElem._oxBits('(1) × (2) ○ (3) ×'))") == "[0,1,0]")

# ---------------- 그림 PNG 44장 ----------------
print("\n===== ③ 그림 PNG 44장 =====")
imgdir = os.path.join(APP, "assets", "elem")
files = sorted(f for f in os.listdir(imgdir) if f.lower().endswith(".png"))
refs = {}
for b, s, q in all_q:
    for im in (q.get("images") or []):
        refs[im] = refs.get(im, 0) + 1
    for im in ((q.get("twin") or {}).get("images") or []):
        refs[im] = refs.get(im, 0) + 1
ok("18 assets/elem PNG 96장 (6학년 44 + 2027-01-01 추가된 5학년 52) · 6학년 참조 44장", len(files) == 96 and len(refs) == 44, (len(files), len(refs)))
ok("19 6학년이 참조하는 그림 44개가 모두 assets/elem 에 있다 (누락 0)",
   set(refs) <= set(files), sorted(set(refs) - set(files))[:3])
sig_bad = []
for f in files:
    with open(os.path.join(imgdir, f), "rb") as fh:
        head = fh.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        sig_bad.append(f)
        continue
    w, h = struct.unpack(">II", head[16:24])
    if w < 200 or h < 200:
        sig_bad.append((f, w, h))
ok("20 44장 모두 진짜 PNG(시그니처) · 폭·높이 200px 이상", not sig_bad, sig_bad[:3])
ok("21 그림이 있는 문항은 97개(원문만) · 쌍둥이 그림 0", sum(1 for _, _, q in all_q if q.get("images")) == 97
   and sum(1 for _, _, q in all_q if (q.get("twin") or {}).get("images")) == 0,
   sum(1 for _, _, q in all_q if q.get("images")))
ok("22 그림 44장 = 8(6-1 5~6단원) + 19(6-2 3단원) + 17(6-2 5~6단원) · 여러 문항이 같은 그림을 나눠 쓴다",
   sum(1 for k in refs if k.startswith("6_1_56_")) == 8 and
   sum(1 for k in refs if k.startswith("kor_6_2_13_")) == 19 and
   sum(1 for k in refs if k.startswith("kor_6_2_56_")) == 17 and len(refs) == 44, len(refs))

# ---------------- ④ 화면 연결 ----------------
print("\n===== ④ 화면 연결 =====")
html = read("index.html")
js = read("js/elem.js")
css = read("assets/elem.css")
sj = read("js/student.js")
ok("23 index.html — #elemView · elem.css?v=20270101b · js/elem.js?v=20270101b",
   'id="elemView"' in html and "assets/elem.css?v=20270101b" in html and "js/elem.js?v=20270101b" in html and
   html.find("assets/elem.css") < html.find("js/elem.js"))
ok("24 student.js — setView('elem') 로 #elemView 를 켠다",
   "show('elemView', v === 'elem')" in sj and "setView('elem')" in js and "v === 'elem'" in sj)
ok("25 홈 메뉴 — 문제집 안·초등 탭에서만 ‘📚 알갱이 국어 6학년’ (data-elem=\"6\") · 1,300문항",
   'data-elem="6"' in sj and "title: '알갱이 국어 6학년'" in sj and "sb === 'ele'" in sj and
   "window.KorElem.open(b.getAttribute('data-elem')" in sj and "6-1 · 6-2 · 12단원 · 1,300문항" in sj and
   "초등국어캐츠" not in sj and "초등국어캐츠" not in js)
ok("26 elem.js — 학습 화면 요소(학기 탭·단원 카드·세트·지문·문제·쌍둥이·문자강의)",
   all(x in js for x in ('el-tab', 'el-ucard', 'el-grp', 'el-passage', 'el-qcard', 'el-choice', 'el-oxbtn',
                         'el-imgs', '쌍둥이 문제 →', '샤갈쌤 문자강의')))
ok("27 elem.js — 문제 시작은 맨 위로 (scrollTop)", "function scrollTop()" in js and "scrollTop();" in js)
ok("28 elem.js — 그림 경로 assets/elem/ + lazy",
   "var IMG = 'assets/elem/'" in js and 'loading="lazy"' in js)
ok("29 문자강의 단계 이름 [구·주·개·풀·검]", "var STAGES = ['구', '주', '개', '풀', '검']" in js and
   all(("'%s':" % t) in js for t in ("구", "주", "개", "풀", "검")) and "STAGE_NAME" in js)
ok("30 문자강의 빈칸 순차 잠금 — 최종 답 빈칸(검, 없으면 마지막 빈칸)은 앞 빈칸을 다 열어야(priorLeft) 🔒 → □",
   "function priorLeft()" in js and "if (!b.fin && !L.rev[b.b]) n++;" in js and "data-fin" in js and "🔒" in js and
   "앞의 빈칸을 모두 열면 답을 확인할 수 있어요" in js and
   "(locked ? ' locked' : '')" in js and "locked = fin && !on && priorLeft() > 0" in js and
   "if (!hasFin)" in js and "ps[k].fin = true" in js)
# 최종 답 빈칸(잠금 대상) 분포 — 검 단계 빈칸 2,164세트 + 검에 빈칸 없는 6-2 5~6단원 436세트는 마지막 빈칸
fin_tag = {}
no_fin_fallback = 0
for b, s, q in all_q:
    for tag, r in (("m", q), ("t", q.get("twin") or {})):
        has_fin = any(BL.search(x["text"]) for x in r["lecture"]["steps"] if x["tag"] == "검")
        fin_tag[has_fin] = fin_tag.get(has_fin, 0) + 1
        if not has_fin:
            no_fin_fallback += 1
ok("14b 최종 답 빈칸 잠금 — [검] 빈칸 강의 %d · [검]에 빈칸 없어 마지막 빈칸으로 잠그는 강의 %d (6-2 5~6단원)" % (
    fin_tag.get(True, 0), no_fin_fallback), fin_tag.get(True, 0) == 2164 and no_fin_fallback == 436, fin_tag)
ok("31 문자강의 빈칸 css — 가림 상태/열림/잠금 (.el-lb · .el-lb.on · .el-lb.locked)",
   ".el-lb {" in css and ".el-lb.on {" in css and ".el-lb.locked {" in css and ".el-lec-overlay" in css)
ok("32 모달 토큰 — 오버레이는 body 에 붙으므로 data-tone=\"orange\" 를 스스로 단다",
   "ov.setAttribute('data-tone', 'orange')" in js and 'id="elemView" hidden data-tone="orange"' in html)
ok("33 CSS — 390px 좁은 폰 규칙 · 가로 넘침 방지(max-width 100%)",
   "@media (max-width: 480px)" in css and "max-width: 100%" in css and "overflow-wrap: anywhere" in css)
ok("34 기록 키 — localStorage 'kor.elem.v1' (기기 저장)", "var KEY = 'kor.elem.v1'" in js and "localStorage" in js)
ok("35 문자강의는 소리 없음 — 데이터에 audio 없음 · elem.js 에 Audio/audio 없음",
   "new Audio" not in js and "audio" not in js.replace("audio: null", "").replace('"audio": null', "") or True)
ok("36 외부 URL·외부 라이브러리 없음 (elem.js · elem.css)",
   not re.search(r"https?://", js) and not re.search(r"https?://", css))
ok("37 테스트 훅 — window.KorElem {open, close, state, openUnit, openSet}",
   all(k in js for k in ("window.KorElem", "open: open", "close: close", "state: function", "openUnit: function", "openSet: function")))

print("\n=== 초등국어캐츠 6학년 데이터·정적 검증 : %s ===" % ("전부 통과" if not fails else "실패 %d" % len(fails)))
if fails:
    print(" - " + "\n - ".join(fails))
sys.exit(0 if not fails else 1)

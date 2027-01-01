# -*- coding: utf-8 -*-
"""📚 국어끝판왕 — 초등국어캐츠 5학년 4권 탑재 데이터·정적 검증 (2027-01-01)

  python3 tests/test_elem_kor5_20270101.py

① data/elem_kor_5.js (window.KOR_ELEM_5): 4권 · 5-1/5-2 1~6단원 · 원문 1,296문항 +
   쌍둥이 1,296 + 무음 문자강의 2,592세트(구·주·개·풀·검 5단계 · [[BLANK:…]]) · PNG 52/52
② 정답 형식(객관식 번호·○× 비트·○× 항목 (1)(2)(3))을 js/elem.js 실제 파서(quickjs 실행)로 검증 — 못 읽는 정답 0
③ 화면 연결: index.html #elemView · assets/elem.css · js/elem.js · 홈 ‘초등 탭’ 5학년/6학년 두 줄 · 학년 카드
④ 문자강의 순차 잠금(검 빈칸 — 없으면 마지막 빈칸 — 🔒 → 앞 빈칸을 다 열면 열림)이 소스에 구현돼 있는지
⑤ 기존 6학년 6권과 합산: 원문 2,596 · 쌍둥이 2,596 · 문자강의 5,192 · 그림 96/96 (누락 0)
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


DATA = "data/elem_kor_5.js"
DATA6 = "data/elem_kor_6.js"
EXPECT_TITLES = {
    "5-1": ["대화를 나누어요", "체험한 일을 글로 써요", "발표하고 질문해요",
            "대상을 설명해요", "의논하며 토의해요", "작품을 즐겨요"],
    "5-2": ["작품에 대한 의견을 나누어요", "올바른 문장으로 글을 써요", "표준어와 방언을 알아봐요",
            "의견을 조정해요", "추론하며 읽어요", "작품을 감상해요"],
}
EXPECT_Q = {"5-1": [99, 111, 111, 111, 111, 111], "5-2": [99, 111, 99, 111, 111, 111]}
EXPECT_SETS = {"5-1": [61, 69, 62, 49, 52, 49], "5-2": [45, 79, 46, 54, 50, 52]}
EXPECT_IMG = {"5-1": [12, 0, 6, 7, 4, 3], "5-2": [0, 11, 4, 2, 1, 2]}

# ---------------- ① 데이터 (quickjs 로 실제 파싱) ----------------
print("\n===== ① 데이터 (5학년) =====")
ctx = harness.new_ctx(with_data=False)
harness.load(ctx, DATA)
src_data = read(DATA)
D = json.loads(ctx.eval("JSON.stringify(window.KOR_ELEM_5)"))
ok("0 window.KOR_ELEM_5 로드 · 자동 생성 머리말 · v=20270101a",
   bool(D) and src_data.startswith("/* 자동 생성 파일") and D.get("v") == "20270101a", D.get("v"))
books = D["books"]
units = D["units"]
ok("1 책 4권 (5-1 2권 + 5-2 2권)",
   len(books) == 4 and sum(1 for b in books if b["sem"] == "5-1") == 2 and sum(1 for b in books if b["sem"] == "5-2") == 2,
   [b["id"] for b in books])
ok("2 책 id — 5-1-13/46 · 5-2-13/46 · 책 제목",
   [b["id"] for b in books] == ["5-1-13", "5-1-46", "5-2-13", "5-2-46"] and
   [b["title"] for b in books] == ["알갱이 국어 5-1 (1~3단원)", "알갱이 국어 5-1 (4~6단원)",
                                   "알갱이 국어 5-2 (1~3단원)", "알갱이 국어 5-2 (4~6단원)"],
   [b["title"] for b in books])

all_q = []
for b in books:
    for s in b["sets"]:
        for q in s["qs"]:
            all_q.append((b, s, q))
ok("3 원문 1,296문항 (5-1 654 + 5-2 642)",
   len(all_q) == 1296 and sum(1 for b, s, q in all_q if b["sem"] == "5-1") == 654
   and sum(1 for b, s, q in all_q if b["sem"] == "5-2") == 642,
   (len(all_q), sum(1 for b, s, q in all_q if b["sem"] == "5-1")))
ok("4 쌍둥이 1,296 (문항마다 1개)", sum(1 for _, _, q in all_q if q.get("twin")) == 1296)
ok("5 문자강의 2,592세트 (원문 1,296 + 쌍둥이 1,296)",
   sum((1 if q.get("lecture") else 0) + (1 if (q.get("twin") or {}).get("lecture") else 0) for _, _, q in all_q) == 2592)

# 단원 이름·문항 수
for sem in ("5-1", "5-2"):
    us = units[sem]
    ok("6 [%s] 단원 6개 · 이름이 2022 개정 교과서 목차와 같다" % sem,
       [u["title"] for u in us] == EXPECT_TITLES[sem] and [u["no"] for u in us] == [1, 2, 3, 4, 5, 6],
       [u["title"] for u in us])
    ok("7 [%s] 단원별 문항 수 %s" % (sem, EXPECT_Q[sem]), [u["q"] for u in us] == EXPECT_Q[sem], [u["q"] for u in us])
    ok("7b [%s] 단원별 세트 수 %s" % (sem, EXPECT_SETS[sem]), [u["sets"] for u in us] == EXPECT_SETS[sem], [u["sets"] for u in us])
    ok("7c [%s] 단원별 그림 수 %s" % (sem, EXPECT_IMG[sem]), [u["images"] for u in us] == EXPECT_IMG[sem], [u["images"] for u in us])
    seen = {}
    for b, s, q in all_q:
        if b["sem"] == sem:
            seen[s["unit"]] = seen.get(s["unit"], 0) + 1
    ok("8 [%s] 실제 세트 합계 = 단원 표 숫자" % sem, [seen.get(i, 0) for i in range(1, 7)] == EXPECT_Q[sem], seen)
    ok("9 [%s] 단원별 세트 수 = 단원 표 숫자" % sem,
       all(u["sets"] == sum(1 for b in books if b["sem"] == sem for s in b["sets"] if s["unit"] == u["no"]) for u in us))

# 세트 구조 · 원본 정리
bad_set = []
for b in books:
    ids = [s["id"] for s in b["sets"]]
    if len(ids) != len(set(ids)):
        bad_set.append((b["id"], "set id 중복"))
    for s in b["sets"]:
        if s["unit"] not in (1, 2, 3, 4, 5, 6) or not s["qs"] or not s.get("no"):
            bad_set.append((b["id"], s.get("id")))
        for k in ("title", "passage", "sec"):
            v = s.get(k)
            if v is None or str(v).strip() == "None":
                bad_set.append((b["id"], s["id"], k, "None 문자열"))
        if s.get("title") and s["title"] == str(s.get("passage") or "").strip():
            bad_set.append((b["id"], s["id"], "title==passage"))
ok("10 세트 구조 — id 유일 · 단원 1~6 · 문항 있음 · 번호 있음 · None 문자열 0 · 제목=지문 중복 0", not bad_set, bad_set[:5])

FMT = ("mc", "ox", "short", "essay", "order")
bad_q = []
qids_dup = []
for b in books:
    ids = [q["id"] for s in b["sets"] for q in s["qs"]]
    if len(ids) != len(set(ids)):
        qids_dup.append(b["id"])
    if any(not re.match(r"^\d{2,3}$", x) for x in ids):
        qids_dup.append((b["id"], "id 꼴", [x for x in ids if not re.match(r"^\d{2,3}$", x)][:3]))
for b, s, q in all_q:
    for tag, r in (("m", q), ("t", q.get("twin") or {})):
        if r.get("fmt") not in FMT:
            bad_q.append((b["id"], q["id"], tag, "fmt", r.get("fmt")))
        if not str(r.get("stem") or "").strip():
            bad_q.append((b["id"], q["id"], tag, "stem"))
        if not str(r.get("answer") or "").strip():
            bad_q.append((b["id"], q["id"], tag, "answer"))
        if not str(r.get("sol") or "").strip():
            bad_q.append((b["id"], q["id"], tag, "sol"))
        lec = r.get("lecture") or {}
        steps = lec.get("steps") or []
        if [x.get("tag") for x in steps] != ["구", "주", "개", "풀", "검"]:
            bad_q.append((b["id"], q["id"], tag, "lecture tags", [x.get("tag") for x in steps]))
        if any(not str(x.get("text") or "").strip() for x in steps):
            bad_q.append((b["id"], q["id"], tag, "lecture empty step"))
        if "audio" in lec and lec.get("audio") is not None:
            bad_q.append((b["id"], q["id"], tag, "audio not null"))
        if r["fmt"] == "mc" and not r.get("choices"):
            bad_q.append((b["id"], q["id"], tag, "choices empty"))
        if r["fmt"] == "mc" and any(str(c).strip() == "" for c in r.get("choices") or []):
            bad_q.append((b["id"], q["id"], tag, "choice blank"))
ok("11 문항 필수 필드 — fmt/stem/answer/sol/강의 5단계(구·주·개·풀·검) 전부", not bad_q, bad_q[:5])
ok("12 책마다 문항 번호(id) 중복 0 · 두세 자리 숫자 id (5-2 4~6단원 kor_… → 01~333 정리)", not qids_dup, qids_dup)

# 강의 [[BLANK:]]
BL = re.compile(r"\[\[BLANK:([^\[\]]+)\]\]")
nolec_blank = []
for b, s, q in all_q:
    for tag, r in (("m", q), ("t", q.get("twin") or {})):
        txt = "".join(x["text"] for x in (r.get("lecture") or {}).get("steps", []))
        if not BL.search(txt):
            nolec_blank.append((b["id"], q["id"], tag))
ok("13 모든 문자강의(2,592)에 [[BLANK:…]] 빈칸이 1개 이상", not nolec_blank, nolec_blank[:5])
blank_tags = {}
for b, s, q in all_q:
    for tag, r in (("m", q), ("t", q.get("twin") or {})):
        for x in (r.get("lecture") or {}).get("steps", []):
            if BL.search(x["text"]):
                blank_tags[x["tag"]] = blank_tags.get(x["tag"], 0) + 1
ok("14 빈칸은 5단계 [구·주·개·풀·검] 모두에 있다 (검 %d · 풀 %d · 개 %d · 주 %d · 구 %d)" % (
    blank_tags.get("검", 0), blank_tags.get("풀", 0), blank_tags.get("개", 0), blank_tags.get("주", 0), blank_tags.get("구", 0)),
   all(blank_tags.get(t, 0) > 0 for t in ("구", "주", "개", "풀", "검")), blank_tags)

# 최종 답 빈칸(잠금 대상) 분포 — 검 빈칸 1,494 + 검에 빈칸 없는 5-2 1,098은 마지막 빈칸
fin_tag = {}
no_fin_fallback = 0
for b, s, q in all_q:
    for tag, r in (("m", q), ("t", q.get("twin") or {})):
        has_fin = any(BL.search(x["text"]) for x in r["lecture"]["steps"] if x["tag"] == "검")
        fin_tag[has_fin] = fin_tag.get(has_fin, 0) + 1
        if not has_fin:
            no_fin_fallback += 1
ok("14b 최종 답 빈칸 잠금 — [검] 빈칸 강의 %d · [검]에 빈칸 없어 마지막 빈칸으로 잠그는 강의 %d (5-2)" % (
    fin_tag.get(True, 0), no_fin_fallback),
   fin_tag.get(True, 0) == 1494 and no_fin_fallback == 1098, fin_tag)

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
ok("16 형식 분포 %s" % fmt_count,
   fmt_count == {"mc": 1230, "short": 866, "order": 348, "essay": 100, "ox": 48} and sum(fmt_count.values()) == 2592, fmt_count)
ok("17 파서 단위 확인 — ④→[4] · ‘2, 5’→[2,5] · ‘②, ③’→[2,3] · ○× 비트",
   ctx.eval("JSON.stringify(window.KorElem._mcNums('④'))") == "[4]" and
   ctx.eval("JSON.stringify(window.KorElem._mcNums('2, 5'))") == "[2,5]" and
   ctx.eval("JSON.stringify(window.KorElem._mcNums('②, ③'))") == "[2,3]" and
   ctx.eval("JSON.stringify(window.KorElem._oxBits('(1) × (2) ○ (3) ×'))") == "[0,1,0]")


def ox_bits(ans):
    return [1 if c in "○◯Oo" else 0 for c in str(ans) if c in "○◯Oo×Xx"]


def ox_items(it, n):
    src = ""
    if it.get("box") and re.search(r"(^|\n)\s*\(1\)", it["box"]):
        src = it["box"]
    elif re.search(r"(^|\n)\s*\(1\)", it.get("stem") or ""):
        src = it["stem"]
    if not src:
        return []
    parts, prev = [], None
    for m in re.finditer(r"\((\d)\)\s*", src):
        if prev:
            parts.append(src[prev[1]:m.start()])
        prev = (int(m.group(1)), m.end())
    if prev:
        parts.append(src[prev[1]:])
    out = []
    for t in parts:
        t = re.sub(r"\n?\s*\(\s*\)\s*$", "", t).replace("\n", " ")
        t = re.sub(r"\s+", " ", t).strip()
        if t:
            out.append(t)
    return out if len(out) == n else []


bad_ox = []
for b, s, q in all_q:
    for tag, r in (("m", q), ("t", q.get("twin") or {})):
        if r.get("fmt") != "ox":
            continue
        bits = ox_bits(r.get("answer"))
        items = ox_items(r, len(bits))
        if not bits or len(items) != len(bits):
            bad_ox.append((b["id"], q["id"], tag, r.get("answer"), len(bits), len(items)))
ok("17b ○× 48문항 모두 (1)(2)… 항목을 발문에서 뽑아 개수가 정답 비트 수와 같다 (4항목 ○× 포함)", not bad_ox, bad_ox[:5])
ok("17c ‘차례대로 쓰시오’ order 답에 낱말 답(친구, 위로 · 해녀, 향토 …)이 있어도 기호 단추는 기호 답에만",
   "if (!/[㉠-㉺]/.test(String(it.answer || ''))) syms = [];" in read("js/elem.js"))

# ---------------- 그림 PNG 52장 + 6학년과 합산 96장 ----------------
print("\n===== ③ 그림 PNG 52장 · 합산 96장 =====")
imgdir = os.path.join(APP, "assets", "elem")
files = sorted(f for f in os.listdir(imgdir) if f.lower().endswith(".png"))
refs = {}
for b, s, q in all_q:
    for im in (q.get("images") or []):
        refs[im] = refs.get(im, 0) + 1
    for im in ((q.get("twin") or {}).get("images") or []):
        refs[im] = refs.get(im, 0) + 1
ok("18 5학년이 참조하는 그림 52개 · 모두 assets/elem 에 있다 (누락 0)", len(refs) == 52 and set(refs) <= set(files),
   (len(refs), sorted(set(refs) - set(files))[:3]))
ok("19 assets/elem PNG 96장 = 5학년 52 + 6학년 44", len(files) == 96 and len(set(refs) & set(files)) == 52, len(files))
sig_bad = []
for f in sorted(refs):
    with open(os.path.join(imgdir, f), "rb") as fh:
        head = fh.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        sig_bad.append(f)
        continue
    w, h = struct.unpack(">II", head[16:24])
    if w < 200 or h < 200:
        sig_bad.append((f, w, h))
ok("20 5학년 그림 52장 모두 진짜 PNG(시그니처) · 폭·높이 200px 이상", not sig_bad, sig_bad[:3])
qimg = sum(1 for _, _, q in all_q if q.get("images"))
ok("21 그림이 있는 문항은 96개(원문만) · 쌍둥이 그림 0 · 5-1 32장 + 5-2 20장 = 52장",
   qimg == 96 and sum(1 for _, _, q in all_q if (q.get("twin") or {}).get("images")) == 0 and
   sum(1 for k in refs if k.startswith("5_1_13_")) == 18 and sum(1 for k in refs if k.startswith("5_1_46_")) == 14 and
   sum(1 for k in refs if k.startswith("kor_5_2_13_")) == 15 and sum(1 for k in refs if k.startswith("kor_5_2_46_")) == 5,
   (qimg, sum(1 for k in refs if k.startswith("5_1_13_")), sum(1 for k in refs if k.startswith("5_1_46_" )),
    sum(1 for k in refs if k.startswith("kor_5_2_13_")), sum(1 for k in refs if k.startswith("kor_5_2_46_"))))

# 합산 — 6학년 6권 데이터와 함께
print("\n===== ④ 6학년과 합산 =====")
ctx6 = harness.new_ctx(with_data=False)
harness.load(ctx6, DATA6)
D6 = json.loads(ctx6.eval("JSON.stringify(window.KOR_ELEM_6)"))
all6 = [(b, s, q) for b in D6["books"] for s in b["sets"] for q in s["qs"]]
refs6 = set(im for _, _, q in all6 for im in (q.get("images") or []))
refs6 |= set(im for _, _, q in all6 for im in ((q.get("twin") or {}).get("images") or []))
n6 = len(all6)
n6t = sum(1 for _, _, q in all6 if q.get("twin"))
n6l = sum((1 if q.get("lecture") else 0) + (1 if (q.get("twin") or {}).get("lecture") else 0) for _, _, q in all6)
ok("22 6학년 6권 그대로 — 원문 1,300 · 쌍둥이 1,300 · 문자강의 2,600 · 그림 44", n6 == 1300 and n6t == 1300 and n6l == 2600 and len(refs6) == 44,
   (n6, n6t, n6l, len(refs6)))
ok("23 합산 — 원문 2,596 (=1,296+1,300) · 쌍둥이 2,596 (=1,296+1,300) · 문자강의 5,192 (=2,592+2,600)",
   len(all_q) + n6 == 2596 and 1296 + 1300 == 2596 and 2592 + 2600 == 5192 and n6t == 1300)
ok("24 합산 그림 96/96 — 5학년 52 + 6학년 44 = assets/elem 96장 전부가 데이터에 참조된다 (누락 0 · 남는 파일 0)",
   len(set(refs) | refs6) == 96 and set(refs) | refs6 == set(files), (len(set(refs) | refs6), sorted(set(files) - (set(refs) | refs6))[:3]))
f6_fin = sum(1 for _, _, q in all6 for tag, r in (("m", q), ("t", q.get("twin") or {}))
             if any(BL.search(x["text"]) for x in r["lecture"]["steps"] if x["tag"] == "검"))
ok("25 잠금 대상 강의 합산 5,192/5,192 (5학년 2,592 + 6학년 2,600 · 검 빈칸 %d세트 + 마지막 빈칸 대체 %d세트)" % (
    fin_tag.get(True, 0) + f6_fin, no_fin_fallback + (2600 - f6_fin)),
   fin_tag.get(True, 0) + f6_fin == 1494 + 2164 and no_fin_fallback + (2600 - f6_fin) == 1098 + 436)

# ---------------- ⑤ 화면 연결 ----------------
print("\n===== ⑤ 화면 연결 =====")
html = read("index.html")
js = read("js/elem.js")
css = read("assets/elem.css")
sj = read("js/student.js")
ok("26 index.html — #elemView · elem.css?v=20270101b · js/elem.js?v=20270101b · student.js?v=20270101b",
   'id="elemView"' in html and "assets/elem.css?v=20270101b" in html and "js/elem.js?v=20270101b" in html and
   "js/student.js?v=20270101b" in html and html.find("assets/elem.css") < html.find("js/elem.js"))
ok("27 student.js — setView('elem') 로 #elemView 를 켠다", "show('elemView', v === 'elem')" in sj and "setView('elem')" in js)
ok("28 홈 메뉴 — 문제집 안·초등 탭에서만 알갱이 국어 5학년(🌱)·6학년(📚) 두 줄, 누르면 그 학년으로 연다 (data-elem)",
   'data-elem="5"' in sj and 'data-elem="6"' in sj and
   "title: '알갱이 국어 5학년'" in sj and "title: '알갱이 국어 6학년'" in sj and
   "5-1 · 5-2 · 12단원 · 1,296문항 · 쌍둥이 · 문자강의" in sj and "6-1 · 6-2 · 12단원 · 1,300문항" in sj and
   "sb === 'ele'" in sj and
   "window.KorElem.open(b.getAttribute('data-elem'))" in sj and
   "초등국어캐츠" not in sj and "초등국어캐츠" not in js)
ok("29 elem.js — 학년별 데이터 지연 로딩 (window.KOR_ELEM_5 · window.KOR_ELEM_6 · 보는 학년만)",
   "window.KOR_ELEM_5 = " in src_data and "'5': 'data/elem_kor_5.js?v=20270101a'" in js and
   "'6': 'data/elem_kor_6.js?v=20261231e1'" in js and "function ensureGrade(g, cb)" in js and
   "var DATA = { '5': null, '6': null }" in js and "function dataOf(sem)" in js)
ok("30 elem.js — 학년 카드 [알갱이 국어 5학년][알갱이 국어 6학년] · 학기 탭 · 단원 카드",
   all(x in js for x in ("el-grades", "el-gcard", "data-grade", "function openGrade(g)", "el-tab", "el-ucard",
                         "알갱이 국어 5학년", "알갱이 국어 6학년", "5-1", "5-2")) and
   ".el-grades {" in css and ".el-gcard {" in css and ".el-gcard.on {" in css and
   "GRADES.map" in js and "\" data-grade=\"' + g.id" in js)
ok("31 elem.js — 학습 화면 요소(단원 카드·세트·지문·문제·쌍둥이·문자강의)",
   all(x in js for x in ('el-ucard', 'el-grp', 'el-passage', 'el-qcard', 'el-choice', 'el-oxbtn',
                         'el-imgs', '쌍둥이 문제 →', '샤갈쌤 문자강의')))
ok("32 elem.js — 문제 시작은 맨 위로 (scrollTop)", "function scrollTop()" in js and "scrollTop();" in js)
ok("33 elem.js — 그림 경로 assets/elem/ + lazy", "var IMG = 'assets/elem/'" in js and 'loading="lazy"' in js)
ok("34 문자강의 단계 이름 [구·주·개·풀·검]", "var STAGES = ['구', '주', '개', '풀', '검']" in js and
   all(("'%s':" % t) in js for t in ("구", "주", "개", "풀", "검")) and "STAGE_NAME" in js)
ok("35 문자강의 빈칸 순차 잠금 — 최종 답 빈칸(검, 없으면 마지막 빈칸)은 앞 빈칸을 다 열어야(priorLeft) 🔒 → □",
   "function priorLeft()" in js and "if (!b.fin && !L.rev[b.b]) n++;" in js and "data-fin" in js and "🔒" in js and
   "앞의 빈칸을 모두 열면 답을 확인할 수 있어요" in js and
   "(locked ? ' locked' : '')" in js and "locked = fin && !on && priorLeft() > 0" in js and
   "if (!hasFin)" in js and "ps[k].fin = true" in js)
ok("36 문자강의 빈칸 css — 가림 상태/열림/잠금 (.el-lb · .el-lb.on · .el-lb.locked)",
   ".el-lb {" in css and ".el-lb.on {" in css and ".el-lb.locked {" in css and ".el-lec-overlay" in css)
ok("37 모달 토큰 — 오버레이는 body 에 붙으므로 data-tone=\"orange\" 를 스스로 단다",
   "ov.setAttribute('data-tone', 'orange')" in js and 'id="elemView" hidden data-tone="orange"' in html)
ok("38 CSS — 390px 좁은 폰 규칙(학년 카드 세로) · 가로 넘침 방지(max-width 100%)",
   "@media (max-width: 480px)" in css and ".el-grades { flex-direction: column; }" in css and
   "max-width: 100%" in css and "overflow-wrap: anywhere" in css)
ok("39 기록 키 — localStorage 'kor.elem.v1' (기기 저장 · 5·6학년 같은 키·책id 로 구분)",
   "var KEY = 'kor.elem.v1'" in js and "localStorage" in js and "qkey(bid, sid, qid, mode)" in js)
ok("40 외부 URL·외부 라이브러리 없음 (elem.js · elem.css)",
   not re.search(r"https?://", js) and not re.search(r"https?://", css))
ok("41 테스트 훅 — window.KorElem {open, openGrade, state(grade), openUnit, openSet}",
   all(k in js for k in ("window.KorElem", "open: open", "openGrade: openGrade", "grade: S.grade",
                         "state: function", "openUnit: function", "openSet: function")))
ok("42 묶음 이름에 HTML 태그(<b>)·안내문 ‘다음을 보고…’ 노출 방지 (plainPassage · passageLabel 이 안내문 첫 줄을 버린다)",
   "function plainPassage(s) { return String(s == null ? '' : s).replace(/<[^>]+>/g, ''); }" in js and
   "function passageLabel(passage, title)" in js and "/^(다음|아래)/.test(lines[0])" in js and
   "function buildGroups(sem, unit)" in js)

print("\n=== 초등국어캐츠 5학년 데이터·정적 검증 : %s ===" % ("전부 통과" if not fails else "실패 %d" % len(fails)))
if fails:
    print(" - " + "\n - ".join(fails))
sys.exit(0 if not fails else 1)

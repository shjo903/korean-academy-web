# -*- coding: utf-8 -*-
"""초등국어캐츠 5학년 4권 → data/elem_kor_5.js (window.KOR_ELEM_5) 생성 + 검사.

실행: cd /workspace && python3 work/korean-academy-web/tools/build_elem_kor5.py
입력: tools/elem_data/kor_elem_5_*.json (검수 PASS 원본 그대로)
출력: data/elem_kor_5.js · 그림은 assets/elem/<원본 파일명>.png (5학년 52장, 6학년 44장과 함께)

원본 5학년 4권은 필드 이름이 조금씩 달라서(5-1: no·sol / 5-2: id·main_sol·sol_note·image)
여기서 한 가지 규격으로 맞춘다(6학년 data/elem_kor_6.js 와 같은 규격).
  set  = {id, no, unit, sec, title, passage, qs:[]}
  문항 = {id, fmt, stem, box, choices, answer, sol, images, lecture, twin}
  twin = {fmt, stem, box, choices, answer, sol, lecture}  (sol ← twin_sol)
  lecture = {steps:[{tag:'구|주|개|풀|검', text:'… [[BLANK:정답]] …'}]}  (audio 는 null → 뺀다)

원본 정리 두 가지(뜻은 그대로, 표기만):
  · 5-2 4~6단원 문항 id 가 'kor_5_2_46_001' 꼴 → 원본의 source_qnum('01'~'333', 유일)으로 맞춘다.
  · 5-2 4~6단원 일부 세트는 passage_title 이 passage 와 같은 안내문뿐 → 제목을 비운다(중복 표시 방지).
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
SRC = os.path.join(HERE, "elem_data")
OUT = os.path.join(APP, "data", "elem_kor_5.js")
IMG_DIR = os.path.join(APP, "assets", "elem")
VERSION = "20270101a"

# 2022 개정 초등 국어 5-1 · 5-2 단원 이름 (교과서 목차 — 한끝·EBS 만점왕·백점 공통)
UNIT_TITLES = {
    "5-1": ["대화를 나누어요", "체험한 일을 글로 써요", "발표하고 질문해요",
            "대상을 설명해요", "의논하며 토의해요", "작품을 즐겨요"],
    "5-2": ["작품에 대한 의견을 나누어요", "올바른 문장으로 글을 써요", "표준어와 방언을 알아봐요",
            "의견을 조정해요", "추론하며 읽어요", "작품을 감상해요"],
}
# 원본 5-2 1~3단원 unit 표기가 '2단원 매체를 활용해 글을 써요' 로 되어 있으나
# 2022 개정 교과서 2단원 이름은 '올바른 문장으로 글을 써요' (문장 성분·호응·매체 활용 글쓰기) → 교과서 목차를 쓴다.

# (원본 파일, 책 id, 학기, 학년 표기)
BOOKS = [
    ("kor_elem_5_1_13.json", "5-1-13", "5-1", "초5-1"),
    ("kor_elem_5_1_46.json", "5-1-46", "5-1", "초5-1"),
    ("kor_elem_5_2_13.json", "5-2-13", "5-2", "초5-2"),
    ("kor_elem_5_2_46.json", "5-2-46", "5-2", "초5-2"),
]
ROMAN = {"Ⅰ": 1, "Ⅱ": 2, "Ⅲ": 3, "Ⅳ": 4, "Ⅴ": 5, "Ⅵ": 6}

EXPECT_Q = {"5-1": [99, 111, 111, 111, 111, 111], "5-2": [99, 111, 99, 111, 111, 111]}

errors = []


def err(msg):
    errors.append(msg)


def unit_no(raw):
    """원본 unit('1단원' · '1단원 작품에…' · 'Ⅰ …') → 1~6 단원 번호."""
    s = str(raw or "").strip()
    if not s:
        return None
    m = re.match(r"^([ⅠⅡⅢⅣⅤⅥ])", s)
    if m:
        return ROMAN[m.group(1)]
    m = re.match(r"^(\d)\s*단원", s)
    if m:
        return int(m.group(1))
    m = re.match(r"^(\d)$", s)
    if m:
        return int(m.group(1))
    return None


def norm_range(r):
    s = str(r or "").strip().strip("[]").strip()
    s = s.replace("-", "~").replace("∼", "~").replace("～", "~")
    s = re.sub(r"\s+", "", s)
    return s


def norm_qid(q):
    raw = str(q.get("no") or q.get("id") or "").strip()
    if re.match(r"^kor_", raw):
        sq = str(q.get("source_qnum") or "").strip()
        if sq:
            return sq
        m = re.search(r"(\d+)$", raw)
        if m:
            n = int(m.group(1))
            return "%02d" % n
    return raw


def norm_lecture(lec, where):
    steps = (lec or {}).get("steps") or []
    tags = [s.get("tag") for s in steps]
    if tags != ["구", "주", "개", "풀", "검"]:
        err("%s 강의 5단계 아님: %s" % (where, tags))
    out = []
    for s in steps:
        t = str(s.get("text") or "").strip()
        if not t:
            err("%s 강의 빈 문장" % where)
        out.append({"tag": s.get("tag"), "text": t})
    return {"steps": out}


def norm_question(q, where):
    qid = norm_qid(q)
    if not qid:
        err("%s 문항 번호 없음" % where)
    fmt = q.get("fmt")
    if fmt not in ("mc", "ox", "short", "essay", "order"):
        err("%s 알 수 없는 fmt %r" % (where, fmt))
    stem = str(q.get("stem") or "").strip()
    if not stem:
        err("%s 발문 없음" % where)
    box = str(q.get("box") or "").strip()
    choices = [str(c) for c in (q.get("choices") or [])]
    ans = str(q.get("answer") or "").strip()
    if not ans:
        err("%s 정답 없음" % where)
    sol = str(q.get("sol") or q.get("main_sol") or "").strip()
    if not sol:
        err("%s 해설 없음" % where)
    images = [str(x) for x in (q.get("images") or [])]
    if q.get("image") and q.get("image") not in images:
        images = [str(q.get("image"))] + images
    for im in images:
        if not os.path.exists(os.path.join(IMG_DIR, im)):
            err("%s 그림 파일 없음: %s" % (where, im))
    tw = q.get("twin") or {}
    twin = None
    if not tw:
        err("%s 쌍둥이 없음" % where)
    else:
        tans = str(tw.get("answer") or "").strip()
        tsol = str(tw.get("twin_sol") or tw.get("sol") or "").strip()
        tstem = str(tw.get("stem") or "").strip()
        tfmt = tw.get("fmt") or fmt
        if tfmt not in ("mc", "ox", "short", "essay", "order"):
            err("%s 쌍둥이 fmt %r" % (where, tfmt))
        if not tstem:
            err("%s 쌍둥이 발문 없음" % where)
        if not tans:
            err("%s 쌍둥이 정답 없음" % where)
        if not tsol:
            err("%s 쌍둥이 해설 없음" % where)
        twin = {
            "fmt": tfmt,
            "stem": tstem,
            "box": str(tw.get("box") or "").strip(),
            "choices": [str(c) for c in (tw.get("choices") or [])],
            "answer": tans,
            "sol": tsol,
            "lecture": norm_lecture(tw.get("lecture"), where + " 쌍둥이"),
        }
    return {
        "id": qid,
        "fmt": fmt,
        "stem": stem,
        "box": box,
        "choices": choices,
        "answer": ans,
        "sol": sol,
        "images": images,
        "lecture": norm_lecture(q.get("lecture"), where),
        "twin": twin,
    }


def main():
    books = []
    unit_stats = {"5-1": {}, "5-2": {}}
    for fn, bid, sem, grade in BOOKS:
        path = os.path.join(SRC, fn)
        d = json.load(open(path, encoding="utf-8"))
        sets = []
        for si, s in enumerate(d["sets"]):
            u = unit_no(s.get("unit"))
            if u is None:
                us = set(unit_no(q.get("unit")) for q in s["questions"])
                us.discard(None)
                if len(us) == 1:
                    u = us.pop()
            if u is None or u < 1 or u > 6:
                err("%s set %s 단원 번호 모름: %r" % (bid, s.get("set_id"), s.get("unit")))
                continue
            sid = str(s.get("set_id") or ("s%02d" % (si + 1)))
            title = str(s.get("passage_title") or "").strip()
            passage = str(s.get("passage") or "")
            if title and title == passage.strip():
                title = ""
            if title.lower() == "none":
                title = ""
            if passage.strip().lower() == "none":
                passage = ""
            qs = []
            for q in s["questions"]:
                where = "%s/%s/%s" % (bid, sid, norm_qid(q))
                qq = norm_question(q, where)
                qq["unit"] = u
                qs.append(qq)
            sets.append({
                "id": sid,
                "no": norm_range(s.get("range")),
                "unit": u,
                "sec": str(s.get("section") or "").strip(),
                "title": title,
                "passage": passage,
                "qs": qs,
            })
        # 책 안에서 set id · 문항 id 유일
        sids = [x["id"] for x in sets]
        if len(sids) != len(set(sids)):
            err("%s set id 중복" % bid)
        qids = [q["id"] for x in sets for q in x["qs"]]
        if len(qids) != len(set(qids)):
            dup = sorted(set(x for x in qids if qids.count(x) > 1))[:5]
            err("%s 문항 id 중복: %s" % (bid, dup))
        for st in sets:
            k = unit_stats[sem].setdefault(st["unit"], {"sets": 0, "q": 0, "images": set()})
            k["sets"] += 1
            k["q"] += len(st["qs"])
            for q in st["qs"]:
                for im in q["images"]:
                    k["images"].add(im)
        books.append({"id": bid, "sem": sem, "title": str(d.get("title") or "").strip(), "grade": grade, "sets": sets})
        nq = sum(len(st["qs"]) for st in sets)
        print("%-24s %-7s %3d sets %4d문항  %s" % (fn, bid, len(sets), nq, d.get("title")))

    units = {"5-1": [], "5-2": []}
    for sem in ("5-1", "5-2"):
        for u in range(1, 7):
            st = unit_stats[sem].get(u, {"sets": 0, "q": 0, "images": set()})
            units[sem].append({"no": u, "title": UNIT_TITLES[sem][u - 1], "q": st["q"], "sets": st["sets"],
                               "images": len(st["images"])})
    data = {"v": VERSION, "units": units, "books": books}

    # ---- 전체 합계 확인 (5학년 전 4권) ----
    nq = sum(len(st["qs"]) for b in books for st in b["sets"])
    ntw = sum(1 for b in books for st in b["sets"] for q in st["qs"] if q["twin"])
    nlec = sum(1 + (1 if q["twin"] else 0) for b in books for st in b["sets"] for q in st["qs"])
    imgs = sorted(set(im for b in books for st in b["sets"] for q in st["qs"] for im in q["images"]))
    print("문항 %d · 쌍둥이 %d · 문자강의 %d · 그림 %d" % (nq, ntw, nlec, len(imgs)))
    if nq != 1296:
        err("문항 합계 %d (기대 1296)" % nq)
    if ntw != 1296:
        err("쌍둥이 합계 %d (기대 1296)" % ntw)
    if nlec != 2592:
        err("문자강의 세트 %d (기대 2592)" % nlec)
    if len(imgs) != 52:
        err("5학년 그림 %d개 (기대 52)" % len(imgs))
    for f in imgs:
        if not os.path.exists(os.path.join(IMG_DIR, f)):
            err("참조 그림이 assets/elem 에 없음: %s" % f)
    for sem in ("5-1", "5-2"):
        if [u["q"] for u in units[sem]] != EXPECT_Q[sem]:
            err("%s 단원별 문항 %s (기대 %s)" % (sem, [u["q"] for u in units[sem]], EXPECT_Q[sem]))
        for u in units[sem]:
            if u["q"] == 0:
                err("%s %d단원 문항 0" % (sem, u["no"]))
    if errors:
        print("\n오류 %d건:" % len(errors))
        for e in errors[:40]:
            print("  - " + e)
        return 1

    body = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("/* 자동 생성 파일 — tools/build_elem_kor5.py 로 tools/elem_data/*.json 을 정리해 만든다.\n"
                "   초등국어캐츠 5학년 4권(5-1 2권 + 5-2 2권) · 원문 1,296문항 + 쌍둥이 1,296 + 무음 문자강의 2,592세트 · PNG 52장\n"
                "   v%s */\n" % VERSION)
        f.write("window.KOR_ELEM_5 = %s;\n" % body)
    print("wrote", OUT, os.path.getsize(OUT), "bytes")
    for sem in ("5-1", "5-2"):
        for u in units[sem]:
            print("  %s %d단원 %-22s %4d문항 · %3d세트 · 그림 %d" % (sem, u["no"], u["title"], u["q"], u["sets"], u["images"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

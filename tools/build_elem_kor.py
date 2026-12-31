# -*- coding: utf-8 -*-
"""초등국어캐츠 6학년 6권 → data/elem_kor_6.js (window.KOR_ELEM_6) 생성 + 검사.

실행: cd /workspace && python3 work/kr-elem6-20261231/tools/build_elem_kor.py
입력: tools/elem_data/kor_elem_6_*.json (검수 PASS 원본 그대로)
출력: data/elem_kor_6.js · 그림은 assets/elem/<원본 파일명>.png (44장)

원본 6권은 필드 이름이 조금씩 달라서(6-1: no·sol / 6-2: id·main_sol·sol_note)
여기서 한 가지 규격으로 맞춘다.
  set  = {id, no, unit, sec, title, passage, qs:[]}
  문항 = {id, fmt, stem, box, choices, answer, sol, images, lecture, twin}
  twin = {fmt, stem, box, choices, answer, sol, lecture}  (sol ← twin_sol)
  lecture = {steps:[{tag:'구|주|개|풀|검', text:'… [[BLANK:정답]] …'}]}  (audio 는 null → 뺀다)
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
SRC = os.path.join(HERE, "elem_data")
OUT = os.path.join(APP, "data", "elem_kor_6.js")
IMG_DIR = os.path.join(APP, "assets", "elem")
VERSION = "20261231e1"

# 2022 개정 초등 국어 6-1 · 6-2 단원 이름 (교과서 목차)
UNIT_TITLES = {
    "6-1": ["자신의 삶과 관련지어 읽어요", "바르게 고쳐 써요", "절차를 지키며 토론해요",
            "상황에 맞게 표현해요", "자신의 글쓰기 과정을 살펴봐요", "비판적으로 읽어요"],
    "6-2": ["깊이 있게 감상해요", "질문하며 면담해요", "보거나 듣고 판단해요",
            "소중한 우리말", "언어와 소통", "시와 이야기로 표현해요"],
}

# (원본 파일, 책 id, 학기, 원본 제목, 학년 표기)
BOOKS = [
    ("kor_elem_6_1_12.json", "6-1-12", "6-1", "알갱이 국어 6-1 (1~2단원)", "초6-1"),
    ("kor_elem_6_1_34.json", "6-1-34", "6-1", "알갱이 국어 6-1 (3~4단원)", "초6-1"),
    ("kor_elem_6_1_56.json", "6-1-56", "6-1", "알갱이 국어 6-1 (5~6단원)", "초6-1"),
    ("kor_elem_6_2_13.json", "6-2-13", "6-2", "초등국어캐츠 6-2 평가 문제집 (1~3단원)", "초6-2"),
    ("kor_elem_6_2_04.json", "6-2-04", "6-2", "초등국어캐츠 6-2 평가 문제집 (4단원)", "초6-2"),
    ("kor_elem_6_2_56.json", "6-2-56", "6-2", "알갱이 국어 6-2 (5~6단원)", "초6-2"),
]
ROMAN = {"Ⅰ": 1, "Ⅱ": 2, "Ⅲ": 3, "Ⅳ": 4, "Ⅴ": 5, "Ⅵ": 6}

errors = []


def err(msg):
    errors.append(msg)


def unit_no(raw, book_id):
    """원본 set.unit → 1~6 단원 번호."""
    s = str(raw or "").strip()
    if not s:
        if book_id == "6-2-04":
            return 4          # 6-2 4단원(소중한 우리말) — 원본에 unit 값이 없고 section(20~23강 고유어)만 있다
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


def norm_question(q, book_id, uid, where):
    qid = str(q.get("no") or q.get("id") or "").strip()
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
        if not tstem:
            err("%s 쌍둥이 발문 없음" % where)
        if not tans:
            err("%s 쌍둥이 정답 없음" % where)
        if not tsol:
            err("%s 쌍둥이 해설 없음" % where)
        twin = {
            "fmt": tw.get("fmt"),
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
    unit_stats = {"6-1": {}, "6-2": {}}
    for fn, bid, sem, title, grade in BOOKS:
        path = os.path.join(SRC, fn)
        d = json.load(open(path, encoding="utf-8"))
        sets = []
        for si, s in enumerate(d["sets"]):
            u = unit_no(s.get("unit"), bid)
            if u is None and bid in ("6-2-13", "6-2-56"):
                # 6-2 쪽은 set.unit 이 아닌 문항 unit 에만 적혀 있을 수 있다
                us = set(unit_no(q.get("unit"), bid) for q in s["questions"])
                us.discard(None)
                if len(us) == 1:
                    u = us.pop()
            if u is None or u < 1 or u > 6:
                err("%s set %s 단원 번호 모름: %r" % (bid, s.get("set_id"), s.get("unit")))
                continue
            sid = str(s.get("set_id") or ("s%02d" % (si + 1)))
            qs = []
            for q in s["questions"]:
                where = "%s/%s/%s" % (bid, sid, q.get("no") or q.get("id"))
                qq = norm_question(q, bid, u, where)
                qq["unit"] = u
                qs.append(qq)
            sets.append({
                "id": sid,
                "no": norm_range(s.get("range")),
                "unit": u,
                "sec": str(s.get("section") or "").strip(),
                "title": str(s.get("passage_title") or "").strip(),
                "passage": str(s.get("passage") or ""),
                "qs": qs,
            })
        for st in sets:
            k = unit_stats[sem].setdefault(st["unit"], {"sets": 0, "q": 0, "images": set()})
            k["sets"] += 1
            k["q"] += len(st["qs"])
            for q in st["qs"]:
                for im in q["images"]:
                    k["images"].add(im)
        books.append({"id": bid, "sem": sem, "title": title, "grade": grade, "sets": sets})
        nq = sum(len(st["qs"]) for st in sets)
        print("%-22s %-7s %3d sets %4d문항" % (fn, bid, len(sets), nq))

    units = {"6-1": [], "6-2": []}
    for sem in ("6-1", "6-2"):
        for u in range(1, 7):
            st = unit_stats[sem].get(u, {"sets": 0, "q": 0, "images": set()})
            units[sem].append({"no": u, "title": UNIT_TITLES[sem][u - 1], "q": st["q"], "sets": st["sets"],
                               "images": len(st["images"])})
    data = {"v": VERSION, "units": units, "books": books}

    # ---- 전체 합계 확인 (6학년 전 6권) ----
    nq = sum(len(st["qs"]) for b in books for st in b["sets"])
    ntw = sum(1 for b in books for st in b["sets"] for q in st["qs"] if q["twin"])
    nlec = sum(1 + (1 if q["twin"] else 0) for b in books for st in b["sets"] for q in st["qs"])
    imgs = sorted(set(im for b in books for st in b["sets"] for q in st["qs"] for im in q["images"]))
    files = sorted(f for f in os.listdir(IMG_DIR) if f.endswith(".png"))
    print("문항 %d · 쌍둥이 %d · 문자강의 %d · 그림 %d/%d" % (nq, ntw, nlec, len(imgs), len(files)))
    if nq != 1300:
        err("문항 합계 %d (기대 1300)" % nq)
    if ntw != 1300:
        err("쌍둥이 합계 %d (기대 1300)" % ntw)
    if nlec != 2600:
        err("문자강의 세트 %d (기대 2600)" % nlec)
    if len(files) != 44:
        err("assets/elem PNG %d장 (기대 44)" % len(files))
    for f in imgs:
        if f not in files:
            err("참조 그림이 assets/elem 에 없음: %s" % f)
    for f in files:
        if f not in imgs:
            err("assets/elem 에 있지만 데이터가 참조하지 않는 그림: %s" % f)
    for sem in ("6-1", "6-2"):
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
        f.write("/* 자동 생성 파일 — tools/build_elem_kor.py 로 tools/elem_data/*.json 을 정리해 만든다.\n"
                "   초등국어캐츠 6학년 6권(6-1 3권 + 6-2 3권) · 원문 1,300문항 + 쌍둥이 1,300 + 무음 문자강의 2,600세트 · PNG 44장\n"
                "   v%s */\n" % VERSION)
        f.write("window.KOR_ELEM_6 = %s;\n" % body)
    print("wrote", OUT, os.path.getsize(OUT), "bytes")
    for sem in ("6-1", "6-2"):
        for u in units[sem]:
            print("  %s %d단원 %-22s %4d문항 · %3d세트 · 그림 %d" % (sem, u["no"], u["title"], u["q"], u["sets"], u["images"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

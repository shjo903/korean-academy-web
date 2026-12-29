# -*- coding: utf-8 -*-
"""국어끝판왕 — 2013~2015 학평 6회차 + 2016 09월 고3 모평 1회차(2012~2016 재추출 v2/v3 원문 그대로) 무결성 검사 (2026-12-29).

  python3 tests/test_mock_legacy_20261229.py

- 고1: 2015-03(서울) · 2015-09(인천)  / 고2: g2-2013-11(경기 A형) · g2-2014-09(인천 A형) · g2-2015-09(인천 A형)
- 고3: g3-2014-07(인천 A형) · g3-2016-09(09월 모평 평가원 국어 공통)
- 회차마다 45문항 · 선지 5개 · 정답 1~5 · 해설 · 출제의도 · EBSi 해설강의(mp4 500K·mp4hd 1M4·mp3·sec) · 지문(P1..) 연결
- 쌍둥이(t1·t2) 없음 · 오답률(wr) 없음(2013~2015 원문 그대로)
- 영역 화작 10 · 문법 5 · 독서 15 · 문학 15
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


def load(fn, var):
    s = open(os.path.join(APP, "data", fn), encoding="utf-8").read()
    m = re.search(r"window\." + var + r"\s*=\s*", s)
    return json.loads(s[m.end():s.rstrip().rfind(";")])


def main():
    d1, d2, d3 = load("mock_kor_g1.js", "KOR_MOCKS"), load("mock_kor_g2.js", "KOR_MOCKS_G2"), load("mock_kor_g3.js", "KOR_MOCKS_G3")
    allx = {e["id"]: e for e in d1 + d2 + d3}
    want = {
        "2015-03": ("2015학년도 고1 03월 학평(서울)", None),
        "2015-09": ("2015학년도 고1 09월 학평(인천)", None),
        "g2-2013-11": ("2013학년도 고2 11월 학평(경기) A형", "A형"),
        "g2-2014-09": ("2014학년도 고2 09월 학평(인천) A형", "A형"),
        "g2-2015-09": ("2015학년도 고2 09월 학평(인천) A형", "A형"),
        "g3-2014-07": ("2014학년도 고3 07월 학평(인천) A형", "A형"),
        "g3-2016-09": ("2016학년도 고3 09월 모평(평가원) 국어", None),
    }
    ok("L-1 7회차 모두 있음 (고1 2 · 고2 3 · 고3 2)", all(k in allx for k in want) and len([e for e in d1 if e["year"] < 2023]) == 2
       and len([e for e in d2 if e["year"] < 2023]) == 3 and len([e for e in d3 if e["year"] < 2023]) == 2,
       [k for k in want if k not in allx])
    bad = []
    for k, (title, el) in want.items():
        e = allx.get(k) or {}
        if e.get("title") != title:
            bad.append((k, "title", e.get("title")))
        if (e.get("elective") or None) != el:
            bad.append((k, "elective", e.get("elective")))
        if e.get("count") != 45 or len(e.get("questions") or []) != 45:
            bad.append((k, "count"))
        if e.get("areas") != {"화작": 10, "문법": 5, "독서": 15, "문학": 15}:
            bad.append((k, "areas", e.get("areas")))
        ps = {p["id"]: p for p in e.get("passages") or []}
        if sorted(ps, key=lambda x: int(x[1:])) != ["P%d" % i for i in range(1, len(ps) + 1)] or len(ps) < 10:
            bad.append((k, "passages", sorted(ps)[:3]))
        for p in ps.values():
            if not p.get("header", "").strip() or not p.get("text", "").strip() or not p.get("area"):
                bad.append((k, p["id"], "empty passage"))
            if not (isinstance(p.get("qs"), list) and len(p["qs"]) == 2 and p["qs"][0] <= p["qs"][1]):
                bad.append((k, p["id"], "qs"))
        for q in e.get("questions") or []:
            if len(q.get("choices") or []) != 5 or not all(c.strip() for c in q["choices"]):
                bad.append((k, q["no"], "choices"))
            if not isinstance(q.get("answer"), int) or not 1 <= q["answer"] <= 5:
                bad.append((k, q["no"], "answer"))
            if not (q.get("q") or "").strip() or not (q.get("sol") or "").strip() or not (q.get("intent") or "").strip():
                bad.append((k, q["no"], "text"))
            if q.get("points") not in (2, 3):
                bad.append((k, q["no"], "points"))
            if q.get("wr") is not None or q.get("t1") is not None or q.get("t2") is not None:
                bad.append((k, q["no"], "wr/twin"))
            L = q.get("lec") or {}
            if not (L.get("mp4", "").startswith("https://") and L.get("mp4hd", "").endswith(".mp4")
                    and "_1M4_" in L.get("mp4hd", "") and L.get("mp3", "").endswith(".mp3")
                    and isinstance(L.get("sec"), int) and L.get("label", "").startswith("문제 ")):
                bad.append((k, q["no"], "lec"))
            if q.get("pids") and any(pid not in ps for pid in q["pids"]):
                bad.append((k, q["no"], "pids"))
            if not q.get("pids") and q["no"] not in (3, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15):
                bad.append((k, q["no"], "pid missing"))
            if k == "g3-2016-09" and q["no"] == 28 and not (q.get("qimg") or "").endswith("g3_2016-09_28.webp"):
                bad.append((k, q["no"], "qimg"))
    ok("L-2 스키마·수치 — 제목·선택과목·45문항·영역(화작10·문법5·독서15·문학15)·지문 P1..·선지5·정답·해설·출제의도·EBSi 1M4 강의", not bad, bad[:8])

    noise = re.compile(r"(^|\n)\s*(?:.*전국연합?(?:학력평가)?|합?학력평가|학?력평가|어\s*영역|국어\s*영역|영역\)?|국어|고\s*[1-3])\s*(?=\n|$)")
    left = []
    for k in want:
        e = allx[k]
        for p in e["passages"]:
            if noise.search(p["text"]) or re.search(r"확인\s*사항|정답\s*및", p["text"]):
                left.append((k, p["id"]))
        for q in e["questions"]:
            for t in [q["q"], q["sol"], q["wx"]] + q["choices"]:
                if noise.search(t) or re.search(r"확인\s*사항|정답\s*및", t):
                    left.append((k, q["no"]))
                if re.search(r"<\s*보\s*기", t) and re.search(r"<\s*보\s*기[^>]{0,4}>", t) and not re.search(r"<보기[12]?>", t):
                    left.append((k, q["no"], "bogi"))
    ok("L-3 페이지 머리말·확인 사항·해설지 머리말 잔여 0 · <보기> 표기 통일", not left, left[:5])

    # 쌍둥이·오답률이 없어도 화면·채점이 돌아가는지(데이터 규칙): 모든 회차 wr/t1/t2 가 null 이면 TOP15 칸은 0문항
    n_null = sum(1 for k in want for q in allx[k]["questions"] if q.get("wr") is None)
    ok("L-4 315문항 전부 wr null · t1/t2 null (오답률 TOP15 없음)", n_null == 315)

    print("\n" + ("모두 통과" if not fails else "실패: " + ", ".join(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

# -*- coding: utf-8 -*-
"""국어끝판왕 — 모의고사(고1·고2·고3 88회차 · 2023~2026 학평·모평·수능) 데이터·화면 검증 (2026-12-18 · 고2 · 고3 2026-12-19 · 고3 56회차 2026-12-20)

  python3 tests/test_mock.py

① 데이터(data/mock_kor_g1.js): 16회차 × 45문항 = 720 · 5지선다 · 정답 · 해설 ·
   쌍둥이 2개 · EBSi 해설강의(시작초·영상) · 지문 · 오답률 TOP15(회차당 15)
② 회차 화면(원장님 #98017·#98035·#98109): 평소 = 전체 풀기 + [▦ 문항 선택] 아이콘 1개 +
   선택과목 칸(고1 공통) + 오답률 [상/중/하] TOP [□] + 선택한 문항 풀기 (N문항)
   → ▦ 누르면 1~45 번호판 복수 선택/해제 · 오답률 상/중/하 TOP N 자동 체크 ·
   번호판에서 수동 빼기/추가 · 선택한 문항 풀기(오답률 순) · 전체 풀기
③ 선택과목 칸: 고1은 공통 · 고3(선택과목 있는 회차)은 형제 회차(화법과 작문 ↔ 언어와 매체) 전환
④ 실브라우저(1024 태블릿 · 390 폰): 목록 → 회차 → 풀이 → 채점 → 해설 →
   쌍둥이 → 해설강의 → 기록 저장 → 가로 넘침 없음 · 페이지 오류 0
"""
import functools
import http.server
import json
import os
import re
import socketserver
import threading
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
WS = os.path.normpath(os.path.join(APP, "..", ".."))
SHOTS = os.path.join(WS, "downloads", "kor-mock-g2-local")
PORT = 8831
CHROME = os.environ.get("CHROME_BIN", "/workspace/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
os.makedirs(SHOTS, exist_ok=True)

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


def load_data():
    s = open(os.path.join(APP, "data", "mock_kor_g1.js"), encoding="utf-8").read()
    a = s.find("window.KOR_MOCKS = ") + len("window.KOR_MOCKS = ")
    b = s.rfind(";")
    return json.loads(s[a:b])


def load_data_g2():
    s = open(os.path.join(APP, "data", "mock_kor_g2.js"), encoding="utf-8").read()
    a = s.find("window.KOR_MOCKS_G2 = ") + len("window.KOR_MOCKS_G2 = ")
    b = s.rfind(";")
    return json.loads(s[a:b])


def data_tests():
    print("\n===== ① 데이터 =====")
    d = load_data()
    d23 = [x for x in d if x["year"] >= 2023]
    old = [x for x in d if x["year"] < 2023]   # 2026-12-29 추가 — 2015 학평 2회차(2012~2016 재추출 v2 · 쌍둥이·오답률 없음)
    ok("1-1 회차 22개 (2023~2026 16 + 2015 학평 2 + 2022 학평 4)", len(d) == 22 and len(d23) == 16 and len(old) == 6, (len(d), len(d23), len(old)))
    ok("1-2 회차마다 45문항 · 합 990", sum(e["count"] for e in d) == 990 and all(e["count"] == 45 for e in d))
    years = sorted(set(e["year"] for e in d23))
    ok("1-3 2023~2026 4개년 각 4회차", years == [2023, 2024, 2025, 2026] and all(sum(1 for e in d23 if e["year"] == y) == 4 for y in years), years)
    bad = []
    for e in d23:
        if not e.get("passages"):
            bad.append((e["id"], "no passages"))
        for q in e["questions"]:
            if len(q.get("choices") or []) != 5 or not isinstance(q.get("answer"), int) or not 1 <= q["answer"] <= 5:
                bad.append((e["id"], q["no"], "choice/answer"))
            if not (q.get("sol") or "").strip():
                bad.append((e["id"], q["no"], "sol"))
            for t in ("t1", "t2"):
                tw = q.get(t) or {}
                if len(tw.get("choices") or []) != 5 or not isinstance(tw.get("answer"), int) or not (tw.get("sol") or "").strip():
                    bad.append((e["id"], q["no"], t))
            L = q.get("lec") or {}
            if not L.get("mp4") or L.get("sec") is None:
                bad.append((e["id"], q["no"], "lec"))
    ok("1-4 2023~2026 720문항 선지5·정답·해설·쌍둥이2·해설강의 전부", not bad, bad[:5])
    # 2015 학평 2회차 — 원문 그대로(쌍둥이·오답률 없음) · 선지·정답·해설·출제의도·EBSi 해설강의(1M4)·지문은 전부
    obad = []
    for e in old:
        if len(e["questions"]) != 45 or len(e["passages"]) < 10:
            obad.append((e["id"], "count"))
        for q in e["questions"]:
            if len(q.get("choices") or []) != 5 or not all(c.strip() for c in q["choices"]) or not isinstance(q.get("answer"), int) or not 1 <= q["answer"] <= 5:
                obad.append((e["id"], q["no"], "choice/answer"))
            if not (q.get("sol") or "").strip() or not (q.get("intent") or "").strip():
                obad.append((e["id"], q["no"], "sol/intent"))
            if q.get("t1") is not None or q.get("t2") is not None or q.get("wr") is not None:
                obad.append((e["id"], q["no"], "twin/wr"))
            L = q.get("lec") or {}
            if not L.get("mp4") or not L.get("mp4hd") or L.get("sec") is None:
                obad.append((e["id"], q["no"], "lec"))
        if e["id"] not in ("2015-03", "2015-09", "2022-03", "2022-06", "2022-09", "2022-11"):
            obad.append((e["id"], "id"))
    ok("1-4b 2015·2022 학평 6회차 270문항 — 선지5·정답·해설·출제의도·해설강의(1M4)·지문 전부 · 쌍둥이·오답률 없음", not obad, obad[:5])
    # 2027-01-02 — 2022 학평 4회차 문항 그림(qimg) 보완: 03·11월 구제분 + 06·09월 누락분
    q22 = {e["id"]: sum(1 for q in e["questions"] if q.get("qimg")) for e in d if e["year"] == 2022}
    q22_miss = [q["qimg"] for e in d if e["year"] == 2022 for q in e["questions"] if q.get("qimg") and not (os.path.exists(os.path.join(APP, q["qimg"])) and os.path.getsize(os.path.join(APP, q["qimg"])) > 1500)]
    ok("1-4c 2022 학평 4회차 문항 그림 qimg — 03월 2·06월 6·09월 3·11월 4 = 15문항 · 파일 전부 존재",
       q22 == {"2022-03": 2, "2022-06": 6, "2022-09": 3, "2022-11": 4} and not q22_miss, (q22, q22_miss[:3]))
    # 문법 단독 문항(회차당 3~4개)만 지문이 없고, 나머지 문항은 지문에 연결된다
    orphan = [q["no"] for e in d23 for q in e["questions"] if not q.get("pids")]
    ok("1-5 지문 연결 문항 40개 이상 · 지문 없는 문항은 문법 단독만",
       all(e["count"] - sum(1 for q in e["questions"] if not q.get("pids")) >= 41 for e in d23) and len(orphan) <= 60, len(orphan))
    pbad = [e["id"] for e in d for q in e["questions"] if q.get("pids") and any(pid not in [p["id"] for p in e["passages"]] for pid in q["pids"])]
    ok("1-5b 연결된 지문 id 가 모두 passages 안에 있다", not pbad, pbad[:3])
    # 2023 06월 9번 — 그림 상자 선택지 보정 확인
    e = [x for x in d if x["id"] == "2023-06"][0]
    q9 = [q for q in e["questions"] if q["no"] == 9][0]
    ok("1-6 2023 06월 9번 선택지 5개 + 보기 그림", len(q9["choices"]) == 5 and q9.get("qimg", "").endswith(".webp"), q9.get("qimg"))
    # 오답률: 회차마다 EBSi TOP15 15문항(wr 있음) · 나머지 30문항(wr 없음)
    wrn = [sum(1 for q in x["questions"] if q.get("wr") is not None) for x in d23]
    ok("1-7 오답률 TOP15 — 회차마다 wr 있는 문항 15개 · 나머지 30개는 null", all(n == 15 for n in wrn) and len(wrn) == 16, wrn)
    # 고1은 공통(선택과목 없음) — examId 끝이 ‘국어’ (2023 11월은 ‘…-_12.19 시행 국어’)
    ok("1-8 고1 16회차는 공통(선택과목 없음) · 2015 2회차도 공통", all(str(x.get("examId", "")).rstrip().endswith("국어") for x in d23)
       and not any(w in str(x.get("examId", "")) for x in d for w in ("화법과 작문", "언어와 매체"))
       and not any(x.get("elective") for x in d),
       [x.get("examId") for x in d[:2]])


def data_tests_g2():
    print("\n===== ①-b 고2 데이터 =====\n")
    d = load_data_g2()
    d23 = [x for x in d if x["year"] >= 2023]
    old = [x for x in d if x["year"] < 2023]   # 2026-12-29 추가 — 2013~2015 학평 A/B형 5회차 + 2027-01-02 2022 학평 2회차(쌍둥이·오답률 없음)
    oldAB = [x for x in old if x["year"] < 2022]
    old22 = [x for x in old if x["year"] == 2022]
    ok("G2-1 회차 25개 (2023~2026 16 + 2013~2015 A/B형 5 + 2022 학평 4) · id 는 g2- · grade 2", len(d) == 25 and len(d23) == 16 and len(old) == 9 and len(oldAB) == 5 and len(old22) == 4 and all(x["id"].startswith("g2-") and x.get("grade") == 2 for x in d), [x["id"] for x in d[:2]])
    ok("G2-2 회차마다 45문항 · 합 1,125", sum(e["count"] for e in d) == 1125 and all(e["count"] == 45 and len(e["questions"]) == 45 for e in d))
    years = sorted(set(e["year"] for e in d23))
    ok("G2-3 2023~2026 4개년 각 4회차", years == [2023, 2024, 2025, 2026] and all(sum(1 for e in d23 if e["year"] == y) == 4 for y in years), years)
    bad = []
    for e in d23:
        if not e.get("passages"):
            bad.append((e["id"], "no passages"))
        for q in e["questions"]:
            if len(q.get("choices") or []) != 5 or not isinstance(q.get("answer"), int) or not 1 <= q["answer"] <= 5:
                bad.append((e["id"], q["no"], "choice/answer"))
            if not (q.get("sol") or "").strip() or not (q.get("intent") or "").strip():
                bad.append((e["id"], q["no"], "sol/intent"))
            for t in ("t1", "t2"):
                tw = q.get(t) or {}
                if len(tw.get("choices") or []) != 5 or not isinstance(tw.get("answer"), int) or not (tw.get("sol") or "").strip():
                    bad.append((e["id"], q["no"], t))
            L = q.get("lec") or {}
            if not L.get("mp4") or L.get("sec") is None:
                bad.append((e["id"], q["no"], "lec"))
    ok("G2-4 2023~2026 720문항 선지5·정답·해설·출제의도·쌍둥이2·해설강의 전부", not bad, bad[:5])
    # 2013~2015 학평 A형 3회차 — 원문 그대로(쌍둥이·오답률 없음) · 선지·정답·해설·출제의도·EBSi 해설강의(1M4)·지문은 전부
    obad = []
    for e in old:
        if e["year"] == 2022:
            if len(e["questions"]) != 45 or len(e["passages"]) < 10 or e.get("elective") or "국어" not in e["title"]:
                obad.append((e["id"], "meta"))
        elif len(e["questions"]) != 45 or len(e["passages"]) < 10 or e.get("elective") not in ("A형", "B형") or e["elective"] not in e["title"]:
            obad.append((e["id"], "meta"))
        for q in e["questions"]:
            if len(q.get("choices") or []) != 5 or not all(c.strip() for c in q["choices"]) or not isinstance(q.get("answer"), int) or not 1 <= q["answer"] <= 5:
                obad.append((e["id"], q["no"], "choice/answer"))
            if not (q.get("sol") or "").strip() or not (q.get("intent") or "").strip():
                obad.append((e["id"], q["no"], "sol/intent"))
            if q.get("t1") is not None or q.get("t2") is not None or q.get("wr") is not None:
                obad.append((e["id"], q["no"], "twin/wr"))
            L = q.get("lec") or {}
            if not L.get("mp4") or not L.get("mp4hd") or L.get("sec") is None:
                obad.append((e["id"], q["no"], "lec"))
        if e["id"] not in ("g2-2013-09-A", "g2-2013-09-B", "g2-2013-11", "g2-2014-09", "g2-2015-09", "g2-2022-03", "g2-2022-06", "g2-2022-09", "g2-2022-11"):
            obad.append((e["id"], "id"))
    ok("G2-4b 2013~2015 학평 A/B형 5 + 2022 학평 4회차 405문항 — 선지5·정답·해설·출제의도·해설강의(1M4)·지문 전부 · 쌍둥이·오답률 없음", not obad, obad[:5])
    # 2027-01-02 — 2022 학평 4회차 문항 그림(qimg) 보완(09·11월 구제분 + 03·06월 누락분)
    q22 = {e["id"]: sum(1 for q in e["questions"] if q.get("qimg")) for e in old22}
    q22_miss = [q["qimg"] for e in old22 for q in e["questions"] if q.get("qimg") and not (os.path.exists(os.path.join(APP, q["qimg"])) and os.path.getsize(os.path.join(APP, q["qimg"])) > 1500)]
    ok("G2-4c 2022 학평 4회차 문항 그림 qimg — 03월 7·06월 1·09월 5·11월 5 = 18문항 · 파일 전부 존재",
       q22 == {"g2-2022-03": 7, "g2-2022-06": 1, "g2-2022-09": 5, "g2-2022-11": 5} and not q22_miss, (q22, q22_miss[:3]))
    orphan = [q["no"] for e in d23 for q in e["questions"] if not q.get("pids")]
    ok("G2-5 지문 연결 문항 40개 이상 · 지문 없는 문항은 문법 단독만",
       all(e["count"] - sum(1 for q in e["questions"] if not q.get("pids")) >= 41 for e in d23) and len(orphan) <= 60, len(orphan))
    pbad = [e["id"] for e in d for q in e["questions"] if q.get("pids") and any(pid not in [p["id"] for p in e["passages"]] for pid in q["pids"])]
    ok("G2-5b 연결된 지문 id 가 모두 passages 안에 있다", not pbad, pbad[:3])
    wrn = [sum(1 for q in x["questions"] if q.get("wr") is not None) for x in d23]
    ok("G2-6 오답률 TOP15 — 회차마다 wr 있는 문항 15개 · 나머지 30개는 null", all(n == 15 for n in wrn) and len(wrn) == 16, wrn)
    ok("G2-7 고2 16회차는 공통(선택과목 없음) · 2013~2015 5회차는 A/B형 · 2022 2회차는 공통",
       all("go2" in str(x.get("examId", "")) and str(x.get("examId", "")).rstrip().endswith("국어") for x in d23)
       and not any(w in str(x.get("examId", "")) for x in d23 for w in ("화법과 작문", "언어와 매체"))
       and all(x.get("elective") in ("A형", "B형") for x in oldAB) and not any(x.get("elective") for x in old22), [x.get("examId") for x in d[:2]])
    # 그림 문항 — 원문 문제지 PDF 에서 잘라 붙인 WebP
    qimg = [(e["id"], q["no"], q["qimg"]) for e in d23 for q in e["questions"] if q.get("qimg")]
    missing = [p for _, _, p in qimg if not (os.path.exists(os.path.join(APP, p)) and os.path.getsize(os.path.join(APP, p)) > 3000)]
    per_exam = [sum(1 for q in e["questions"] if q.get("qimg")) for e in d23]
    ok("G2-8 그림 문항 39개 · 2023~2026 16회차 모두 1개 이상 · WebP 파일 전부 존재", len(qimg) == 39 and all(n >= 1 for n in per_exam) and not missing,
       (len(qimg), per_exam, missing[:3]))
    ok("G2-8b 그림 파일은 assets/mock/kor/g2_*.webp", all(p.startswith("assets/mock/kor/g2_") and p.endswith(".webp") for _, _, p in qimg), qimg[:2])
    # 손본 곳 ① 2024 06월 12번 — 흐름도 상자 글자가 선택지①에 섞였던 것 → 실제 선택지 5쌍 + 흐름도 그림
    e = [x for x in d if x["id"] == "g2-2024-06"][0]
    q12 = [q for q in e["questions"] if q["no"] == 12][0]
    ok("G2-9 2024 06월 12번 선택지 5쌍(ⓐ·ⓑ 짝) + 학습 활동 그림",
       len(q12["choices"]) == 5 and all("\n" in c for c in q12["choices"])
       and q12["choices"][0] == "눈높이, 치솟다\n풋사랑, 슬기롭다" and q12["choices"][4] == "치솟다, 풋사랑\n없이, 좁히다"
       and q12["answer"] == 5 and q12["qimg"].endswith("g2_2024-06_12.webp") and "학습 활동" not in "".join(q12["choices"]),
       (q12["choices"], q12["answer"], q12.get("qimg")))
    # 손본 곳 ② 2023 06월 35번 — 그래프 글자가 뒤섞였던 발문 → 원문 설명 글로 정리 + 그래프 그림
    e = [x for x in d if x["id"] == "g2-2023-06"][0]
    q35 = [q for q in e["questions"] if q["no"] == 35][0]
    ok("G2-10 2023 06월 35번 발문 정리(그림 축 글자 섞임 없음) + 그래프 그림",
       "한계수입곡선과 한계비용곡선은 수량 한 단위의 변화에 따른" in q35["q"].replace("\n", " ")
       and "P2" not in q35["q"] and "생산량(Q)" not in q35["q"] and q35["qimg"].endswith("g2_2023-06_35.webp")
       and len(q35["choices"]) == 5, q35["q"][:120])
    e = [x for x in d if x["id"] == "g2-2024-03"][0]
    q2 = [q for q in e["questions"] if q["no"] == 2][0]
    ok("G2-11 2024 03월 2번 발문에 [그림 1~3] 글자만 남지 않음 + 그림 상자",
       "[그림 1]" not in q2["q"] and q2["qimg"].endswith("g2_2024-03_02.webp") and q2["choices"][0].startswith("[그림 1]"), q2["q"])
    e = [x for x in d if x["id"] == "g2-2025-03"][0]
    q29 = [q for q in e["questions"] if q["no"] == 29][0]
    ok("G2-12 2025 03월 29번 열펌프 그림", q29["qimg"].endswith("g2_2025-03_29.webp") and "열펌프" in q29["q"])


def load_data_g3():
    s = open(os.path.join(APP, "data", "mock_kor_g3.js"), encoding="utf-8").read()
    a = s.find("window.KOR_MOCKS_G3 = ") + len("window.KOR_MOCKS_G3 = ")
    b = s.rfind(";")
    return json.loads(s[a:b])


def data_tests_g3():
    print("\n===== ①-c 고3 데이터 =====\n")
    d = load_data_g3()
    d23 = [x for x in d if x["year"] >= 2023 and x["id"] not in ("g3-2023-11-eon", "g3-2023-11-hwa")]   # 2027-01-02: 2023학년도 수능(옛 묶음)은 원문 세트로 본다
    old = [x for x in d if x not in d23]   # 2013~2016 7회차 + 2022 학평·모평 12 + 2023학년도 수능 2 = 21회차(쌍둥이·오답률 없음)
    ok("G3-1 회차 77개 (2023~2026 56 + 2013~2016 7 + 2022 12 + 2023학년도 수능 2) · id 는 g3- · grade 3", len(d) == 77 and len(d23) == 56 and len(old) == 21 and all(x["id"].startswith("g3-") and x.get("grade") == 3 for x in d), [x["id"] for x in d[:2]])
    ok("G3-2 회차마다 45문항 · 합 3,465 · 쌍둥이 5,040", sum(e["count"] for e in d) == 3465 and all(e["count"] == 45 and len(e["questions"]) == 45 for e in d))
    months = sorted(set((e["year"], e["monthNo"]) for e in d23))
    want_months = [(2023, 3), (2023, 4), (2023, 6), (2023, 7), (2023, 9), (2023, 10), (2024, 3), (2024, 4), (2024, 6), (2024, 7), (2024, 9), (2024, 10), (2024, 11),
                   (2025, 3), (2025, 5), (2025, 6), (2025, 7), (2025, 9), (2025, 10), (2025, 11), (2026, 3), (2026, 5), (2026, 6), (2026, 7), (2026, 9), (2026, 10), (2026, 11), (2027, 11)]
    ok("G3-3 28개 시험(2023~2026 학평·모평 + 2024~2027학년도 수능) × 화법과 작문/언어와 매체 = 56회차", months == want_months
       and all(sum(1 for e in d23 if e["year"] == y and e["monthNo"] == m) == 2 for y, m in months), months)
    bad = []
    for e in d23:
        if not e.get("passages") or len(e["passages"]) != 11:
            bad.append((e["id"], "passages"))
        for q in e["questions"]:
            if len(q.get("choices") or []) != 5 or not isinstance(q.get("answer"), int) or not 1 <= q["answer"] <= 5:
                bad.append((e["id"], q["no"], "choice/answer"))
            if not (q.get("sol") or "").strip() or not (q.get("intent") or "").strip():
                bad.append((e["id"], q["no"], "sol/intent"))
            for t in ("t1", "t2"):
                tw = q.get(t) or {}
                if len(tw.get("choices") or []) != 5 or not isinstance(tw.get("answer"), int) or not (tw.get("sol") or "").strip() or not (tw.get("check") or "").strip():
                    bad.append((e["id"], q["no"], t))
            L = q.get("lec") or {}
            if not L.get("mp4") or L.get("sec") is None:
                bad.append((e["id"], q["no"], "lec"))
    ok("G3-4 2023~2026 2,520문항 선지5·정답·해설·출제의도·쌍둥이2·해설강의 전부 · 쌍둥이 5,040", not bad, bad[:5])
    # 2014 07월 학평 A형(g3-2014-07) · 2016 09월 모평 국어(g3-2016-09) — 원문 그대로(쌍둥이·오답률 없음)
    leg_meta = {"g3-2013-06-A": (14, "A형"), "g3-2014-07": (14, "A형"), "g3-2014-09-A": (12, "A형"), "g3-2014-09-B": (12, "B형"), "g3-2015-09-A": (12, "A형"), "g3-2016-09": (12, None), "g3-2016-11": (11, None),
                "g3-2022-03-hwa": (11, "화법과 작문"), "g3-2022-03-eon": (11, "언어와 매체"), "g3-2022-04-hwa": (11, "화법과 작문"), "g3-2022-04-eon": (11, "언어와 매체"),
                "g3-2022-06-hwa": (11, "화법과 작문"), "g3-2022-06-eon": (11, "언어와 매체"), "g3-2022-07-hwa": (11, "화법과 작문"), "g3-2022-07-eon": (11, "언어와 매체"),
                "g3-2022-09-hwa": (11, "화법과 작문"), "g3-2022-09-eon": (11, "언어와 매체"), "g3-2022-10-hwa": (11, "화법과 작문"), "g3-2022-10-eon": (11, "언어와 매체"), "g3-2023-11-eon": (11, "언어와 매체"), "g3-2023-11-hwa": (11, "화법과 작문")}
    obad = []
    for e in old:
        npass, el = leg_meta.get(e["id"], (0, "?"))
        if len(e.get("passages") or []) != npass or (e.get("elective") or None) != el:
            obad.append((e["id"], "meta"))
        if el and el not in e["title"]:
            obad.append((e["id"], "title"))
        for q in e["questions"]:
            if len(q.get("choices") or []) != 5 or not all(c.strip() for c in q["choices"]) or not 1 <= q["answer"] <= 5:
                obad.append((e["id"], q["no"], "choice/answer"))
            if not (q.get("sol") or "").strip() or not (q.get("intent") or "").strip():
                obad.append((e["id"], q["no"], "sol/intent"))
            if q.get("t1") is not None or q.get("t2") is not None or q.get("wr") is not None:
                obad.append((e["id"], q["no"], "twin/wr"))
            L = q.get("lec") or {}
            if not L.get("mp4") or not L.get("mp4hd") or L.get("sec") is None:
                obad.append((e["id"], q["no"], "lec"))
    ok("G3-4b 2013~2016·2022~2023학년도 수능 21회차 945문항 — 선지5·정답·해설·출제의도·해설강의(1M4)·지문 전부 · 쌍둥이·오답률 없음", not obad, obad[:5])
    # 2027-01-02 — 2022학년도 14회차 문항 그림(qimg) 보완(04·06월 화작 구제분 + 10회차 누락분) · 페이지 머리글 배너 4건 제거
    ids22 = ("g3-2022-03-hwa", "g3-2022-03-eon", "g3-2022-04-hwa", "g3-2022-04-eon", "g3-2022-06-hwa", "g3-2022-06-eon", "g3-2022-07-hwa", "g3-2022-07-eon",
             "g3-2022-09-hwa", "g3-2022-09-eon", "g3-2022-10-hwa", "g3-2022-10-eon", "g3-2023-11-hwa", "g3-2023-11-eon")
    exm = {x["id"]: x for x in d}
    q22 = {i: sum(1 for q in exm[i]["questions"] if q.get("qimg")) for i in ids22}
    q22_miss = [q["qimg"] for i in ids22 for q in exm[i]["questions"] if q.get("qimg") and not (os.path.exists(os.path.join(APP, q["qimg"])) and os.path.getsize(os.path.join(APP, q["qimg"])) > 1500)]
    hdr = [q.get("qimg") for i in ("g3-2022-06-hwa", "g3-2023-11-hwa") for q in exm[i]["questions"] if q["no"] in (34, 35) and q.get("qimg")]
    ok("G3-4c 2022학년도 14회차 문항 그림 qimg — 03월 1·2 / 04월 7·5 / 06월 6·4 / 07월 6·7 / 09월 6·5 / 10월 4·4 / 수능 6·4 = 67문항 · 머리글 qimg 0 · 파일 전부 존재",
       q22 == {"g3-2022-03-hwa": 1, "g3-2022-03-eon": 2, "g3-2022-04-hwa": 7, "g3-2022-04-eon": 5, "g3-2022-06-hwa": 6, "g3-2022-06-eon": 4,
              "g3-2022-07-hwa": 6, "g3-2022-07-eon": 7, "g3-2022-09-hwa": 6, "g3-2022-09-eon": 5, "g3-2022-10-hwa": 4, "g3-2022-10-eon": 4,
              "g3-2023-11-hwa": 6, "g3-2023-11-eon": 4}
       and not q22_miss and not hdr, (q22, q22_miss[:3], hdr))
    orphan = [q["no"] for e in d23 for q in e["questions"] if not q.get("pids")]
    ok("G3-5 지문 연결 42개 이상 · 지문 없는 문항은 언어와 매체 문법 단독(37~39)만",
       all(45 - sum(1 for q in e["questions"] if not q.get("pids")) >= 42 for e in d23) and len(orphan) == 84, len(orphan))
    pbad = [e["id"] for e in d for q in e["questions"] if q.get("pids") and any(pid not in [p["id"] for p in e["passages"]] for pid in q["pids"])]
    ok("G3-5b 연결된 지문 id 가 모두 passages 안에 있다", not pbad, pbad[:3])
    wrn = [sum(1 for q in x["questions"] if q.get("wr") is not None) for x in d23]
    ok("G3-6 오답률 TOP15 — 회차마다 wr 있는 문항 15개 · 나머지 30개는 null", all(n == 15 for n in wrn) and len(wrn) == 56, wrn)
    ok("G3-7 선택과목 — 화법과 작문 28회차 · 언어와 매체 28회차 · 같은 시험 형제 회차는 examName 이 같다",
       sorted(set(x.get("elective") for x in d23)) == ["언어와 매체", "화법과 작문"]
       and sum(1 for x in d23 if x.get("elective") == "화법과 작문") == 28 and sum(1 for x in d23 if x.get("elective") == "언어와 매체") == 28
       and all(x.get("elective") in x.get("examId", "") for x in d23)
       and all(len(set(e["examName"] for e in d23 if (e["year"], e["monthNo"]) == ym)) == 1 and len([e for e in d23 if (e["year"], e["monthNo"]) == ym]) == 2 for ym in months)
       and all(("화법과 작문" in x["title"]) or ("언어와 매체" in x["title"]) for x in d23), [x.get("examName") for x in d[:2]])
    sun = [x for x in d23 if x["monthNo"] == 11]
    ok("G3-7b 수능 4개 학년도(2024~2027) × 두 과목 — 11월 수능(평가원) · 학년도를 연도로",
       len(sun) == 8 and all(x["examName"] == "11월 수능(평가원)" and x["title"].startswith("%d학년도 고3 11월 수능(평가원)" % x["year"]) for x in sun)
       and sorted(x["year"] for x in sun) == [2024, 2024, 2025, 2025, 2026, 2026, 2027, 2027]
       and [x["sourceLabel"] for x in sun if x["id"] == "g3-2027-11-hwa"][0] == "26 11 수능"
       and [x["sourceLabel"] for x in sun if x["id"] == "g3-2024-11-hwa"][0] == "23 11 수능", [x["title"] for x in sun])
    qimg = [(e["id"], q["no"], q["qimg"]) for e in d23 for q in e["questions"] if q.get("qimg")]
    missing = [p for _, _, p in qimg if not (os.path.exists(os.path.join(APP, p)) and os.path.getsize(os.path.join(APP, p)) > 1500)]
    per_exam = [sum(1 for q in e["questions"] if q.get("qimg")) for e in d23]
    ok("G3-8 그림 문항 224개 · 2023~2026 56회차 모두 1개 이상 · WebP 파일 전부 존재", len(qimg) == 224 and all(n >= 1 for n in per_exam) and not missing,
       (len(qimg), per_exam, missing[:3]))
    ok("G3-8b 그림 파일은 assets/mock/kor/g3_*.webp", all(p.startswith("assets/mock/kor/g3_") and p.endswith(".webp") for _, _, p in qimg), qimg[:2])

    def E(eid):
        return [x for x in d if x["id"] == eid][0]

    def Q(eid, n):
        return [q for q in E(eid)["questions"] if q["no"] == n][0]

    q2 = Q("g3-2026-03-hwa", 2)
    ok("G3-9 03월 화작 2번 메모 그림 + 발문 정리",
       q2["qimg"].endswith("g3_2026-03-hwa_02.webp") and q2["q"].startswith("다음은 학생이 윗글을 읽으며 작성한 메모이다")
       and "1문단-" not in q2["q"] and len(q2["choices"]) == 5 and q2["answer"] == 4, q2["q"][:60])
    ok("G3-9b 03월 언매 2번도 같은 메모 그림", Q("g3-2026-03-eon", 2)["qimg"].endswith("g3_2026-03-eon_02.webp"))
    q36 = Q("g3-2026-03-hwa", 36)
    ok("G3-9c 03월 화작 36번 자료 1~3 그림 · 발문에 [자료] 잔여 없음",
       q36["qimg"].endswith("g3_2026-03-hwa_36.webp") and "[자료" not in q36["q"] and q36["answer"] == 5, q36["q"])
    ok("G3-9d 03월 화작 45번 보기 상자(통계·신문 기사·인터뷰) 그림",
       Q("g3-2026-03-hwa", 45)["qimg"].endswith("g3_2026-03-hwa_45.webp") and "ㄴ. 신문 기사" not in Q("g3-2026-03-hwa", 45)["q"])
    ok("G3-9e 03월 언매 40번 실시간 인터넷 방송 화면(㉠~㉤) · 45번 스마트팜 앱 설정 그림",
       Q("g3-2026-03-eon", 40)["qimg"].endswith("g3_2026-03-eon_40.webp") and Q("g3-2026-03-eon", 45)["qimg"].endswith("g3_2026-03-eon_45.webp"))
    ok("G3-10 05월 11번 비점 수차 보기 그림(두 과목)",
       Q("g3-2026-05-hwa", 11)["qimg"].endswith("g3_2026-05-hwa_11.webp") and Q("g3-2026-05-eon", 11)["qimg"].endswith("g3_2026-05-eon_11.webp")
       and "비점 수차" not in Q("g3-2026-05-hwa", 11)["q"] and Q("g3-2026-05-hwa", 11)["answer"] == 3)
    ok("G3-10b 05월 화작 36번 자료 1~3 · 45번 보기 상자 그림",
       Q("g3-2026-05-hwa", 36)["qimg"].endswith("g3_2026-05-hwa_36.webp") and Q("g3-2026-05-hwa", 45)["qimg"].endswith("g3_2026-05-hwa_45.webp"))
    ok("G3-11 06월 화작 36·40·45번 그림",
       all(Q("g3-2026-06-hwa", n).get("qimg", "").endswith("g3_2026-06-hwa_%02d.webp" % n) for n in (36, 40, 45))
       and Q("g3-2026-06-hwa", 40)["q"].endswith("[3점]") and Q("g3-2026-06-hwa", 40)["answer"] == 3)
    ok("G3-11b 06월 언매 44번 화상 회의 화면 · 45번 영상 제작 계획 그림",
       Q("g3-2026-06-eon", 44)["qimg"].endswith("g3_2026-06-eon_44.webp") and Q("g3-2026-06-eon", 45)["qimg"].endswith("g3_2026-06-eon_45.webp"))
    ok("G3-12 07월 13·15·16번 보기 그림(두 과목)",
       all(Q(eid, n).get("qimg", "").endswith("%s_%02d.webp" % (eid.replace("g3-", "g3_"), n))
           for eid in ("g3-2026-07-hwa", "g3-2026-07-eon") for n in (13, 15, 16)))
    ok("G3-12b 07월 화작 36·40·45번 · 언매 44·45번 그림",
       all(Q(eid, n).get("qimg", "").endswith("%s_%02d.webp" % (eid.replace("g3-", "g3_"), n))
           for eid, ns in (("g3-2026-07-hwa", (36, 40, 45)), ("g3-2026-07-eon", (44, 45))) for n in ns))
    ok("G3-12c 07월 화작 15번 표 발문 정리 · 40번 전개 과정 그림",
       Q("g3-2026-07-hwa", 15)["q"].startswith("<보기>는 일정 기간의 날짜별 기초 지수를 기록한 표이다")
       and Q("g3-2026-07-hwa", 40)["qimg"].endswith("g3_2026-07-hwa_40.webp"))
    tail_bad = [(e["id"], n) for e in d for n in (34, 45) for c in [Q(e["id"], n)["choices"][4]] if re.search(r"확인\s*사항|답안지|하시오", c)]
    ok("G3-13 Q34·Q45 선택지 ⑤ 끝 ‘확인 사항’ 안내문 누출 0", not tail_bad, tail_bad[:3])
    art = re.compile(r"정답 및 해설|전국연합학력평가|대학수학능력시험 대비|확인 사항|답안지")
    leak = [(e["id"], q["no"]) for e in d for q in e["questions"] for txt in [q["sol"], q["wx"]] + q["choices"] if art.search(txt)]
    ok("G3-14 해설·발문에 페이지 머리말·정답표·확인 사항 누출 0", not leak, leak[:5])
    ok("G3-14b Q34 오답풀이가 정답표가 아니라 해설로 끝난다",
       Q("g3-2026-03-hwa", 34)["wx"].endswith("지연되는 원인으로 작용할 것이라 짐작할 수 있다.") and "35" not in Q("g3-2026-03-hwa", 34)["wx"][-60:])
    ok("G3-15 03월 언매 45번 선택지 ⑤ 끝 정리", Q("g3-2026-03-eon", 45)["choices"][4].endswith("변경하였군."))
    # 2026 09월 모평 (2026-12-19 추가)
    ok("G3-16 09월 13번 스위칭 어댑터 회로 <보기> 그림(두 과목) · 발문 정리",
       all(Q(eid, 13).get("qimg", "").endswith("%s_13.webp" % eid.replace("g3-", "g3_"))
           and Q(eid, 13)["q"] == "윗글을 바탕으로 <보기>를 이해한 내용으로 적절하지 않은 것은? [3점]"
           and "스위칭 방식" not in Q(eid, 13)["q"] and Q(eid, 13)["answer"] == 1
           for eid in ("g3-2026-09-hwa", "g3-2026-09-eon")))
    ok("G3-16b 09월 화작 36번 자료 목록 · 41번 사전 조사 결과 · 45번 <보기> 상자 그림 · 발문 정리",
       all(Q("g3-2026-09-hwa", n).get("qimg", "").endswith("g3_2026-09-hwa_%02d.webp" % n) for n in (36, 41, 45))
       and Q("g3-2026-09-hwa", 36)["q"].endswith("적절하지 않은 것은?") and "㉠은" not in Q("g3-2026-09-hwa", 36)["q"]
       and Q("g3-2026-09-hwa", 45)["q"] == "<보기>는 학생이 초고를 보완하기 위해 추가로 수집한 자료이다. 자료 활용 방안으로 적절하지 않은 것은? [3점]"
       and "전문가 인터뷰" not in Q("g3-2026-09-hwa", 45)["q"] and Q("g3-2026-09-hwa", 45)["answer"] == 5,
       Q("g3-2026-09-hwa", 45)["q"])
    q38 = Q("g3-2026-09-hwa", 38)
    ok("G3-16c 09월 화작 38번 메모 그림 + 선택지 5개(그림 상자 안에서 옮김) · 정답 ④",
       q38["qimg"].endswith("g3_2026-09-hwa_38.webp") and len(q38["choices"]) == 5
       and q38["choices"][0].startswith("수리 가능한 물품에 대한 안내가") and q38["choices"][3] == "적합한 운영 장소를 다시 선정하면 좋겠음."
       and q38["choices"][4].startswith("수리 배움터를 안내할 효과적 방법을")
       and q38["answer"] == 4 and q38["t1"]["answer"] == 3 and q38["t2"]["answer"] == 4, (q38["choices"], q38["answer"]))
    ok("G3-16d 09월 언매 36번 <학습 활동> 분류 그림 · 발문 정리",
       Q("g3-2026-09-eon", 36)["qimg"].endswith("g3_2026-09-eon_36.webp")
       and Q("g3-2026-09-eon", 36)["q"] == "윗글을 바탕으로 <학습 활동>을 수행한 결과로 적절한 것은?"
       and "아래 그림" not in Q("g3-2026-09-eon", 36)["q"] and Q("g3-2026-09-eon", 36)["answer"] == 2)
    ok("G3-16e 09월 언매 40번 방송 화면 · 41번 카드 뉴스 · 44번 (가)+(나) · 45번 (나) 그림",
       all(Q("g3-2026-09-eon", n).get("qimg", "").endswith("g3_2026-09-eon_%02d.webp" % n) for n in (40, 41, 44, 45))
       and Q("g3-2026-09-eon", 40)["answer"] == 1 and Q("g3-2026-09-eon", 41)["answer"] == 4
       and Q("g3-2026-09-eon", 44)["answer"] == 2 and Q("g3-2026-09-eon", 45)["answer"] == 5)
    ok("G3-16f 09월 언매 39번 ㉠～㉢ 메모 상자 그림(지문에 글자가 없어 그림으로 붙임)",
       Q("g3-2026-09-eon", 39)["qimg"].endswith("g3_2026-09-eon_39.webp")
       and Q("g3-2026-09-eon", 39)["q"] == "㉠～㉢을 분석한 내용으로 적절하지 않은 것은? [3점]"
       and Q("g3-2026-09-eon", 39)["answer"] == 4)

    # 2026 12-20 드라이브 신규 46회차(2023~2026 학평·모평·수능)
    ok("G3-17 신규 46회차 — 2023~2026 시험 전부 45문항 · 선택지 5개 비어 있지 않음 · 정답 ①~⑤",
       all(len(e["questions"]) == 45 and all(len(q["choices"]) == 5 and all(c.strip() for c in q["choices"]) and 1 <= q["answer"] <= 5 for q in e["questions"])
           for e in d if e["id"].split("-")[1] != "2027"), "ok")
    for eid, no, must in (("g3-2023-06-hwa", 40, "반대 측 입론: 일부 운전자가 초보 운전 표지를 붙인 차량"),
                          ("g3-2024-09-hwa", 39, "전시물의 형식은 어떻게 할 것인지?"),
                          ("g3-2025-11-hwa", 39, "○○고는 개교 60주년을 앞두고"),
                          ("g3-2025-09-hwa", 41, "나눔 지도의 실효성을 예측하고 확인한 점이 좋았어.")):
        q = Q(eid, no)
        ok("G3-17b 그림 상자 안 선택지 복원 — %s %d번 (5개 · ① %s…)" % (eid, no, must[:16]),
           len(q["choices"]) == 5 and q["choices"][0].startswith(must) and q.get("qimg"), (q["choices"][:1], q.get("qimg")))
    ok("G3-17c 신규 회차 그림 185개(합 224) · 발문은 '?' 줄까지(그림 내용 잔여 없음)",
       len(qimg) == 224 and not [1 for e in d23 for q in e["questions"] if q.get("qimg") and ("< 보 기 >" in q["q"] or "\n[자료" in q["q"] or "[자료 1]" in q["q"] or "[보 기]" in q["q"])])
    ok("G3-17d 2023 03월 화작 45번 <보기> 상자(통계·신문 기사·인터뷰) 그림 · 발문 정리 · 정답 ④",
       Q("g3-2023-03-hwa", 45).get("qimg", "").endswith("g3_2023-03-hwa_45.webp")
       and Q("g3-2023-03-hwa", 45)["q"].endswith("자료 활용 방안으로 적절하지 않은 것은? [3점]")
       and "신문 기사" not in Q("g3-2023-03-hwa", 45)["q"] and Q("g3-2023-03-hwa", 45)["answer"] == 4,
       (Q("g3-2023-03-hwa", 45)["q"], Q("g3-2023-03-hwa", 45)["answer"]))
    ok("G3-17e 2024학년도 수능(2024 11월) 화작 40번 메모 · 언매 44번·45번 화면 그림",
       Q("g3-2024-11-hwa", 40).get("qimg", "").endswith("g3_2024-11-hwa_40.webp")
       and Q("g3-2024-11-eon", 44).get("qimg", "").endswith("g3_2024-11-eon_44.webp")
       and Q("g3-2024-11-eon", 45).get("qimg", "").endswith("g3_2024-11-eon_45.webp"))
    ok("G3-17f 2024 09월 언매 43번 발문 복원(FIX_Q) · 그림",
       Q("g3-2024-09-eon", 43)["q"] == "‘준호’의 글에 나타난 정보 구성 및 제시 방법으로 적절하지 않은 것은?"
       and Q("g3-2024-09-eon", 43).get("qimg", "").endswith("g3_2024-09-eon_43.webp"))
    ok("G3-17g 2025학년도 수능(2025 11월) 화작 39번 선택지 복원 · 2025 09월 화작 41번 동료 평가 상자",
       len(Q("g3-2025-11-hwa", 39)["choices"]) == 5 and Q("g3-2025-11-hwa", 39)["answer"] == 5
       and Q("g3-2025-09-hwa", 41).get("qimg", "").endswith("g3_2025-09-hwa_41.webp")
       and Q("g3-2025-09-hwa", 41)["answer"] == 2 and len(Q("g3-2025-09-hwa", 41)["choices"]) == 5)
    ok("G3-17h 2027학년도 수능(2026 11월) 화작·언매 45번 <보기> 상자 그림 · 36번 자료",
       Q("g3-2027-11-hwa", 45).get("qimg", "").endswith("g3_2027-11-hwa_45.webp")
       and Q("g3-2027-11-hwa", 36).get("qimg", "").endswith("g3_2027-11-hwa_36.webp")
       and Q("g3-2027-11-eon", 45).get("qimg", "").endswith("g3_2027-11-eon_45.webp"))
    tail2 = [(e["id"], q["no"]) for e in d for q in e["questions"]
             for txt in [q["sol"], q["wx"], q["q"]] + q["choices"] if re.search(r"확인\s*사항|답안지의 해당란|해당란에 필요한 내용", txt)]
    ok("G3-17i 신규 46회차 포함 — 확인 사항·답안지 안내문 누출 0 (발문·해설·선지)", not tail2, tail2[:5])


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
threading.Thread(target=lambda: socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=APP)).serve_forever(),
                 daemon=True).start()
time.sleep(0.4)
BASE = "http://127.0.0.1:%d/" % PORT
errors = []


def shot(pg, name):
    pg.screenshot(path=os.path.join(SHOTS, name + ".png"))


def open_mock(pg):
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(1800)
    # 2027-01-01 — 모의고사는 고등 전용. 초등 탭 카드는 ‘이 과정에는 모의고사가 없습니다’ 안내라 고등 탭에서 연다.
    pg.click('#subjectTabs [data-sub="hig"]')
    pg.wait_for_timeout(350)
    pg.click('#courseGrid [data-cat="mock"]')
    pg.wait_for_selector("#mkBody .mk-row", timeout=8000)
    pg.wait_for_timeout(300)


def run(pg, label, vw, vh):
    print("\n===== %s (%dx%d) =====" % (label, vw, vh))
    pg.goto(BASE + "?demo=1", wait_until="load")
    pg.wait_for_timeout(1800)
    ok("[%s] 체험 홈" % label, pg.evaluate("window.KorApp.state().view") == "home")
    rows = pg.eval_on_selector_all("#courseGrid .mrow", "e=>e.map(x=>x.innerText.replace(/\\n/g,'|'))")
    ok("[%s] 홈 5카드(수학끝판왕 배치) — 문제집 → 교과서 → 모의고사 → 중간기말기출 → 학교 학습지" % label,
       len(rows) >= 5 and rows[0].startswith("문제집|") and rows[1].startswith("교과서|") and rows[2].startswith("모의고사|") and
       rows[3].startswith("중간기말기출|") and rows[4].startswith("학교 학습지|"), rows[:6])
    ok("[%s] 초등 탭 모의고사 카드 — 이 과정에는 모의고사가 없습니다 (고등 전용)" % label,
       "이 과정에는 모의고사가 없습니다" in rows[2], rows[2])
    pg.click('#courseGrid [data-cat="mock"]')
    pg.wait_for_timeout(400)
    ok("[%s] 초등 탭 모의고사 카드 → 안내 + [고등 모의고사 보기] 한 줄" % label,
       "이 과정에는 모의고사가 없습니다" in pg.inner_text("#courseGrid") and pg.query_selector('#courseGrid [data-goto="mock"]') is not None,
       pg.inner_text("#courseGrid")[:120])
    pg.click('#courseGrid [data-goto="mock"]')
    pg.wait_for_selector("#mkBody .mk-row", timeout=8000)
    pg.wait_for_timeout(300)
    ok("[%s] [고등 모의고사 보기] → 고등 탭으로 바뀌며 모의고사 화면 진입" % label,
       pg.evaluate("window.KorApp.state().view") == "mock" and pg.evaluate("window.KorApp.state().subject") == "hig")
    pg.click("#mkBack") if pg.query_selector("#mkBack") else pg.evaluate("window.KorMock.close()")
    pg.wait_for_timeout(500)
    pg.click('#subjectTabs [data-sub="hig"]')
    pg.wait_for_timeout(400)
    rows = pg.eval_on_selector_all("#courseGrid .mrow", "e=>e.map(x=>x.innerText.replace(/\\n/g,'|'))")
    ok("[%s] 고등 탭 모의고사 카드 설명 (고1·고2·고3 124회차)" % label, "124회차" in rows[2] and "고1·고2·고3" in rows[2], rows[2])
    pg.click('#courseGrid [data-cat="mock"]')
    pg.wait_for_selector("#mkBody .mk-row", timeout=8000)
    pg.wait_for_timeout(350)
    ok("[%s] 모의고사 화면 진입" % label,
       pg.evaluate("window.KorApp.state().view") == "mock" and pg.is_visible("#mockView") and not pg.is_visible("#homeView"))
    n = pg.eval_on_selector_all("#mkBody .mk-row", "e=>e.length")
    ok("[%s] 회차 목록 18개" % label, n == 18, n)
    ok("[%s] 가로 넘침 없음(목록)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))
    shot(pg, "01-list-%s" % label)

    pg.click("#mkBody .mk-row")
    pg.wait_for_timeout(400)
    ok("[%s] 회차 화면 · 문항 번호판 45칸(처음엔 접힘)" % label,
       pg.evaluate("window.KorMock.state().view") == "exam" and pg.eval_on_selector_all("#mkBody .mk-cell", "e=>e.length") == 45
       and pg.eval_on_selector("#mkWebBox", "e=>e.hidden"))
    shot(pg, "02-exam-default-%s" % label)

    pg.click("#mkSelToggle")
    pg.wait_for_timeout(250)
    ok("[%s] [▦ 문항 선택] → 번호판 펼침 1~45" % label,
       (not pg.eval_on_selector("#mkWebBox", "e=>e.hidden"))
       and pg.eval_on_selector_all("#mkBody .mk-cell", "e=>e.map(x=>+x.dataset.no)") == list(range(1, 46)))
    shot(pg, "02b-exam-board-%s" % label)

    pg.click("#mkStartAll")
    pg.wait_for_timeout(400)
    ok("[%s] 전체 풀기 → 풀이 화면 · 지문 + 발문 + 선지 5개" % label,
       pg.evaluate("window.KorMock.state().view") == "solve" and pg.query_selector(".mk-passage") is not None
       and len(pg.query_selector_all("#mkBody .mk-choice")) == 5)
    ok("[%s] 선지 번호 — 앞 원형 배지 1~5 (2026-12-26 번호를 앞으로)" % label,
       pg.eval_on_selector_all("#mkBody .mk-choice .mk-num", "e=>e.map(x=>x.textContent.trim()).join('')") == "12345")
    shot(pg, "03-solve-%s" % label)

    info = pg.evaluate("""()=>{var s=window.KorMock.state(); var e=window.KOR_MOCKS.find(x=>x.id===s.exam);
        var q=e.questions[0]; return {ans:q.answer, twins:!!(q.t1&&q.t2), mp4:(q.lec||{}).mp4, sec:(q.lec||{}).sec};}""")
    wrong = 1 if info["ans"] != 1 else 2
    pg.click('#mkBody [data-pick="%d"]' % (wrong - 1))
    pg.wait_for_timeout(500)
    ok("[%s] 오답 채점 → 정답 선지 초록 · 고른 선지 분홍" % label,
       pg.eval_on_selector_all("#mkBody .mk-choice.ok", "e=>e.length") == 1 and pg.eval_on_selector_all("#mkBody .mk-choice.no", "e=>e.length") == 1)
    ok("[%s] 채점 후에도 선지 번호 1~5 그대로" % label,
       pg.eval_on_selector_all("#mkBody .mk-choice .mk-num", "e=>e.map(x=>x.textContent.trim()).join('')") == "12345")
    ok("[%s] 해설·쌍둥이 버튼" % label, pg.query_selector("#mkExpl") is not None and pg.query_selector("#mkTwin1") is not None and pg.query_selector("#mkTwin2") is not None)
    ok("[%s] 기록이 기기에 저장됨" % label, pg.evaluate("!!JSON.parse(localStorage.getItem('kor.mock.v1')||'{}')[window.KorMock.state().exam]"))
    shot(pg, "04-graded-%s" % label)

    pg.click("#mkLecV")
    pg.wait_for_timeout(400)
    lec = pg.evaluate("""()=>{var b=document.getElementById('mkLecBox'); var v=b.querySelector('video');
        return {shown:!b.hidden, src:v?v.getAttribute('src'):''};}""")
    ok("[%s] EBSi 해설강의 영상 자리 열림(시작초 포함 · EBSi 영상 주소)" % label,
       lec["shown"] and "ebsi.co.kr/" in lec["src"] and info["mp4"].split("_")[-1][:12] in lec["src"] and
       ("#t=%d" % info["sec"]) in lec["src"], lec)
    shot(pg, "05-lecture-%s" % label)

    pg.click("#mkTwin1")
    pg.wait_for_timeout(300)
    ok("[%s] 쌍둥이 1 화면" % label, pg.evaluate("window.KorMock.state().twin") == 1 and pg.query_selector(".mk-twinbar") is not None)
    tans = pg.evaluate("""()=>{var s=window.KorMock.state(); var e=window.KOR_MOCKS.find(x=>x.id===s.exam); return e.questions[0].t1.answer;}""")
    twrong = 1 if tans != 1 else 2
    pg.click('#mkBody [data-tpick="%d"]' % (twrong - 1))
    pg.wait_for_timeout(400)
    ok("[%s] 쌍둥이 채점 → 해설" % label, pg.query_selector("#mkTwinBack2") is not None and "정답" in pg.inner_text("#mkBody"))
    shot(pg, "06-twin-%s" % label)
    pg.click("#mkTwinBack2")
    pg.wait_for_timeout(300)

    pg.click("#mkBarNext")
    pg.wait_for_timeout(400)
    ok("[%s] 다음 문제(2번)로 이동" % label, pg.evaluate("window.KorMock.state().no") == 2)
    ok("[%s] 가로 넘침 없음(풀이)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))

    pg.click("#mkBarList")
    pg.wait_for_timeout(300)
    pg.click("#mkSelToggle")
    pg.wait_for_timeout(200)
    ok("[%s] 문항 목록 → 맞음/틀림 칸 색" % label, pg.query_selector("#mkBody .mk-cell.no") is not None)
    pg.click("#mkBack")
    pg.wait_for_timeout(300)
    ok("[%s] ← 나가기 → 회차 목록" % label, pg.evaluate("window.KorMock.state().view") == "list")
    pg.click("#mkBack")
    pg.wait_for_timeout(400)
    ok("[%s] 목록에서 ← 나가기 → 홈" % label, pg.evaluate("window.KorApp.state().view") == "home" and pg.is_visible("#homeView"))
    # 기록이 목록에 보인다
    pg.click('#courseGrid [data-cat="mock"]')
    pg.wait_for_selector("#mkBody .mk-row", timeout=8000)
    pg.wait_for_timeout(300)
    first = pg.inner_text("#mkBody .mk-row")
    ok("[%s] 목록에 풀이 기록 표시" % label, "풀이 1/45" in first and "%" in first, first.replace("\n", " | "))
    shot(pg, "07-list-progress-%s" % label)


def rate_order(exam, nos, dirn, n=0):
    """오답률 순서 — EBSi TOP15 밖(wr 없음) 문항은 더 낮은 오답률로 본다(배점 낮은 순·번호 순).
    상: 공개 문항(높은 순) → TOP15 밖 / 하: TOP15 밖 → 공개 문항(낮은 순).
    중: 오답률 내림차순(상과 같은 순서)에서 양끝을 반반 제외한 가운데 N문항
        (skipTop = floor((M - N) / 2) → sorted[skipTop : skipTop + N])."""
    qs = [q for q in exam["questions"] if q["no"] in nos]
    pub = [q for q in qs if q.get("wr") is not None]
    out = [q for q in qs if q.get("wr") is None]
    tie = lambda q: (round(float(q["points"]), 1), q["no"])
    if dirn in ("up", "mid"):
        pub.sort(key=lambda q: (-q["wr"],) + tie(q))
        out.sort(key=tie)
        r = pub + out
        if dirn == "mid" and n:
            m = len(r)
            skip = max(0, (m - n) // 2)
            return [q["no"] for q in r[skip:skip + n]]
    else:
        out.sort(key=tie)
        pub.sort(key=lambda q: (q["wr"],) + tie(q))
        r = out + pub
    if n:
        r = r[:n]
    return [q["no"] for q in r]


def run_filter(pg, label, vw, vh):
    """문항 선택(▦ 번호판 복수 선택) + 선택과목 칸(공통) + 오답률 상/중/하 TOP□ — 원장님 #98017·#98035·#98109 (2026-12-18)."""
    print("\n===== %s 문항 선택 · 오답률 상/중/하 =====" % label)
    open_mock(pg)
    pg.click("#mkBody .mk-row")
    pg.wait_for_timeout(400)
    d = load_data()
    eid = pg.evaluate("window.KorMock.state().exam")
    exam = [e for e in d if e["id"] == eid][0]
    all_nos = [q["no"] for q in exam["questions"]]
    null_nos = [q["no"] for q in exam["questions"] if q.get("wr") is None]

    def st():
        return pg.evaluate("window.KorMock.state().filter")

    def sel_cells():
        return pg.eval_on_selector_all("#mkBody .mk-cell.sel", "e=>e.map(x=>+x.dataset.no)")

    def board_hidden():
        return pg.eval_on_selector("#mkWebBox", "e=>e.hidden")

    # ① 평소 화면 — 전체 풀기 · [▦ 문항 선택 아이콘] · 선택과목(공통) · 오답률 상/중/하 TOP□ · 선택한 문항 풀기 (N문항)
    ok("[%s·선택] 평소 화면 = 전체 풀기 + 문항 선택 아이콘 + 오답률 상/중/하 TOP□ + 선택한 문항 풀기 (0문항)" % label,
       pg.inner_text("#mkStartAll").strip() == "전체 풀기"
       and pg.get_attribute("#mkSelToggle", "aria-label") == "문항 선택"
       and len(pg.inner_text("#mkSelToggle").strip()) == 1
       and pg.inner_text("#mkStartSel").strip() == "선택한 문항 풀기 (0문항)"
       and pg.eval_on_selector("#mkStartSel", "e=>e.disabled")
       and pg.eval_on_selector_all("#mkFilter [data-dir]", "e=>e.map(x=>x.innerText.trim())") == ["상", "중", "하"]
       and pg.get_attribute("#mkTopN", "placeholder") == "□",
       pg.inner_text("#mkSelToggle"))
    ok("[%s·선택] 선택과목 칸 = 고1 공통 (선택과목 버튼 없음)" % label,
       pg.inner_text("#mkElectCur").strip() == "공통" and st()["elective"] == "공통"
       and pg.eval_on_selector_all("#mkElect [data-eid]", "e=>e.length") == 0
       and pg.eval_on_selector("#mkElectRow .mk-flabel", "e=>e.textContent.trim()") == "선택과목")
    # 2023 11월(‘…-_12.19 시행 국어’) 회차도 선택과목 칸은 공통이어야 한다
    pg.click("#mkBack")
    pg.wait_for_timeout(300)
    pg.click('#mkBody .mk-row[data-exam="2023-11"]')
    pg.wait_for_timeout(400)
    ok("[%s·선택] 2023 11월 회차도 선택과목 칸 = 공통" % label,
       pg.evaluate("window.KorMock.state().exam") == "2023-11"
       and pg.inner_text("#mkElectCur").strip() == "공통" and st()["elective"] == "공통"
       and pg.eval_on_selector_all("#mkElect [data-eid]", "e=>e.length") == 0)
    pg.click("#mkBack")
    pg.wait_for_timeout(300)
    pg.click("#mkBody .mk-row")
    pg.wait_for_timeout(400)
    eid = pg.evaluate("window.KorMock.state().exam")
    exam = [e for e in d if e["id"] == eid][0]
    all_nos = [q["no"] for q in exam["questions"]]
    null_nos = [q["no"] for q in exam["questions"] if q.get("wr") is None]
    ok("[%s·선택] 유형·배점 필터 칩 없음" % label,
       pg.eval_on_selector_all("#mkFilter .mk-fchip, #mkFilter [data-ftype], #mkFilter [data-fpt]", "e=>e.length") == 0)
    ok("[%s·선택] 처음엔 번호판 접힘" % label, board_hidden() and pg.get_attribute("#mkSelToggle", "aria-expanded") == "false")
    shot(pg, "10-filter-default-%s" % label)

    # ② [▦] 클릭 → 번호판 펼침 (1~45)
    pg.click("#mkSelToggle")
    pg.wait_for_timeout(250)
    ok("[%s·선택] [▦] → 번호판 펼침 · 1~45 45칸 · 전체 선택/해제" % label,
       (not board_hidden()) and pg.eval_on_selector_all("#mkBody .mk-cell", "e=>e.map(x=>+x.dataset.no)") == all_nos
       and pg.inner_text("#mkSelAll").strip() == "전체 선택" and pg.inner_text("#mkSelNone").strip() == "해제"
       and pg.get_attribute("#mkSelToggle", "aria-expanded") == "true")

    # ③ 번호판에서 직접 복수 선택/해제
    for n in (2, 5, 7):
        pg.click('#mkBody .mk-cell[data-no="%d"]' % n)
        pg.wait_for_timeout(120)
    ok("[%s·선택] 번호판 직접 선택 2·5·7 → 3문항" % label,
       sel_cells() == [2, 5, 7] and pg.inner_text("#mkStartSel").strip() == "선택한 문항 풀기 (3문항)"
       and st()["sel"] == [2, 5, 7] and st()["pool"] == [2, 5, 7], st())
    shot(pg, "11-filter-manual-%s" % label)
    pg.click('#mkBody .mk-cell[data-no="5"]')
    pg.wait_for_timeout(120)
    ok("[%s·선택] 5번 다시 누르면 해제 → 2·7" % label, sel_cells() == [2, 7] and st()["pool"] == [2, 7], sel_cells())
    pg.click("#mkSelAll")
    pg.wait_for_timeout(150)
    ok("[%s·선택] 전체 선택 → 45문항 전부 체크" % label,
       len(sel_cells()) == 45 and pg.inner_text("#mkStartSel").strip() == "선택한 문항 풀기 (45문항)")
    pg.click("#mkSelNone")
    pg.wait_for_timeout(150)
    ok("[%s·선택] 해제 → 0문항 · 선택한 문항 풀기 꺼짐" % label,
       sel_cells() == [] and pg.eval_on_selector("#mkStartSel", "e=>e.disabled")
       and pg.inner_text("#mkStartSel").strip() == "선택한 문항 풀기 (0문항)")

    # ④ 선택한 문항 + 오답률 조합 — 2·5·7 중 상 2 (많이 틀린 순)
    for n in (2, 5, 7):
        pg.click('#mkBody .mk-cell[data-no="%d"]' % n)
        pg.wait_for_timeout(100)
    pg.click('#mkFilter [data-dir="up"]')
    pg.fill("#mkTopN", "2")
    pg.wait_for_timeout(250)
    exp = rate_order(exam, {2, 5, 7}, "up", 2)
    ok("[%s·선택] 고른 문항 + 상 2 → 그 안에서 많이 틀린 2문항 자동 체크" % label,
       sel_cells() == sorted(exp) and st()["sel"] == exp and st()["pool"] == exp
       and pg.inner_text("#mkStartSel").strip() == "선택한 문항 풀기 (2문항)", (exp, sel_cells(), st()))
    shot(pg, "12-filter-sel-up2-%s" % label)

    # ⑤ 접힌 번호판에서도 오답률 자동 체크 — 해제하고 번호판 닫은 뒤 상 10
    pg.click("#mkSelNone")
    pg.wait_for_timeout(120)
    pg.fill("#mkTopN", "")
    pg.wait_for_timeout(120)
    pg.click('#mkFilter [data-dir="down"]')   # 상 → 꺼짐(→ 하)
    pg.wait_for_timeout(120)
    pg.click('#mkFilter [data-dir="up"]')     # 하 → 상
    pg.wait_for_timeout(120)
    pg.click("#mkSelToggle")                  # 번호판 닫기
    pg.wait_for_timeout(150)
    ok("[%s·선택] 번호판 닫힘" % label, board_hidden())
    pg.fill("#mkTopN", "10")
    pg.wait_for_timeout(250)
    exp_up = rate_order(exam, set(all_nos), "up", 10)
    ok("[%s·선택] 상 10 (번호판 닫힘) → 내부 선택 10문항 자동 체크" % label,
       st()["sel"] == exp_up and st()["pool"] == exp_up and board_hidden()
       and pg.inner_text("#mkStartSel").strip() == "선택한 문항 풀기 (10문항)"
       and sel_cells() == sorted(exp_up), (st(), exp_up))
    ok("[%s·선택] 상 10 = EBSi TOP15 안에서 많이 틀린 순 상위 10" % label,
       all(n not in null_nos for n in exp_up) and exp_up == sorted(exp_up, key=lambda n: (-[q for q in exam["questions"] if q["no"] == n][0]["wr"])),
       exp_up)
    ok("[%s·선택] 안내 = 많이 틀린 순 10문항" % label, "많이 틀린 순 10문항" in pg.inner_text("#mkFHint"), pg.inner_text("#mkFHint"))
    pg.click("#mkSelToggle")
    pg.wait_for_timeout(250)
    ok("[%s·선택] 번호판을 열면 해당 10문항이 체크된 상태" % label, sel_cells() == sorted(exp_up), sel_cells())
    shot(pg, "13-filter-up10-board-%s" % label)

    # ⑥ 체크된 상태에서 손으로 빼기/추가
    pg.click('#mkBody .mk-cell[data-no="%d"]' % exp_up[0])   # 가장 많이 틀린 문항 빼기
    pg.wait_for_timeout(150)
    add_no = [n for n in all_nos if n not in exp_up][0]
    pg.click('#mkBody .mk-cell[data-no="%d"]' % add_no)      # 다른 문항 추가
    pg.wait_for_timeout(150)
    want_sel = set(exp_up) - {exp_up[0]} | {add_no}
    exp_pool = [n for n in exp_up if n in want_sel] + [n for n in rate_order(exam, {add_no}, "up", 0) if n in want_sel and n not in exp_up]
    ok("[%s·선택] 체크된 10문항에서 1개 빼고 1개 추가 → 10문항 · 오답률 순 유지" % label,
       set(sel_cells()) == want_sel and set(st()["sel"]) == want_sel and st()["pool"] == exp_pool
       and pg.inner_text("#mkStartSel").strip() == "선택한 문항 풀기 (10문항)", (sel_cells(), st()["pool"], exp_pool))
    shot(pg, "14-filter-toggled-%s" % label)

    # ⑦ 해제 → 하 20 (TOP15 밖 30문항이 앞)
    pg.click("#mkSelNone")
    pg.wait_for_timeout(120)
    pg.click('#mkFilter [data-dir="down"]')
    pg.fill("#mkTopN", "20")
    pg.wait_for_timeout(250)
    exp_down = rate_order(exam, set(all_nos), "down", 20)
    ok("[%s·선택] 하 20 → 20문항 자동 체크 · TOP15 밖 문항이 앞" % label,
       len(exp_down) == 20 and len(null_nos) == 30 and all(n in null_nos for n in exp_down[:20])
       and st()["sel"] == exp_down and sel_cells() == sorted(exp_down)
       and pg.inner_text("#mkStartSel").strip() == "선택한 문항 풀기 (20문항)", (st()["sel"], exp_down))
    ok("[%s·선택] 안내 = 적게 틀린 순 20문항" % label, "적게 틀린 순 20문항" in pg.inner_text("#mkFHint"), pg.inner_text("#mkFHint"))
    ok("[%s·선택] 가로 넘침 없음(번호판 펼침)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw,
       pg.evaluate("document.documentElement.scrollWidth"))
    shot(pg, "15-filter-down20-%s" % label)

    # ⑧ 선택한 문항 풀기 → 오답률 순서(하: 적게 틀린 순)로 · 조건 1/20
    pg.click("#mkStartSel")
    pg.wait_for_timeout(400)
    ok("[%s·선택] 선택한 문항 풀기 → 조건 1번째 문항(%d번)" % (label, exp_down[0]),
       pg.evaluate("window.KorMock.state().no") == exp_down[0] and ("조건 1/20") in pg.inner_text("#mkSub"),
       (pg.evaluate("window.KorMock.state().no"), pg.inner_text("#mkSub")))
    pg.click("#mkBarNext")
    pg.wait_for_timeout(300)
    ok("[%s·선택] 다음 문제 → 조건 2번째 문항(%d번)" % (label, exp_down[1]),
       pg.evaluate("window.KorMock.state().no") == exp_down[1], pg.evaluate("window.KorMock.state().no"))
    shot(pg, "16-filter-down20-solve-%s" % label)
    pg.click("#mkBarList")
    pg.wait_for_timeout(300)
    ok("[%s·선택] 문항 목록 돌아와도 체크 20문항 유지" % label,
       sel_cells() == sorted(exp_down) and pg.inner_text("#mkStartSel").strip() == "선택한 문항 풀기 (20문항)")

    # ⑨ 전체 풀기 → 필터와 상관없이 1번부터(이어서) 전체 45문항
    pg.click("#mkStartAll")
    pg.wait_for_timeout(400)
    ok("[%s·선택] 전체 풀기 → 조건 없이 첫 문항(1번)" % label,
       pg.evaluate("window.KorMock.state().no") == 1 and "조건" not in pg.inner_text("#mkSub"), pg.inner_text("#mkSub"))
    pg.click("#mkBarNext")
    pg.wait_for_timeout(300)
    ok("[%s·선택] 전체 풀기 다음 → 2번" % label, pg.evaluate("window.KorMock.state().no") == 2)

    # ⑩ 오답률 [중] — 45문항 중 중 25 = 상위 10·하위 10 빼고 가운데 25 (skipTop = floor((45-25)/2) = 10)
    pg.click("#mkBarList")
    pg.wait_for_timeout(300)
    pg.click("#mkSelNone")
    pg.wait_for_timeout(120)
    pg.click('#mkFilter [data-dir="mid"]')
    pg.fill("#mkTopN", "25")
    pg.wait_for_timeout(250)
    exp_mid = rate_order(exam, set(all_nos), "mid", 25)
    ok("[%s·중] 중 25 → 가운데 25문항 자동 체크 (상위 10·하위 10 제외)" % label,
       len(exp_mid) == 25 and sel_cells() == sorted(exp_mid) and st()["sel"] == exp_mid and st()["pool"] == exp_mid
       and st()["dir"] == "mid" and pg.inner_text("#mkStartSel").strip() == "선택한 문항 풀기 (25문항)"
       and pg.eval_on_selector_all("#mkFilter [data-dir].on", "e=>e.map(x=>x.innerText.trim())") == ["중"],
       (st()["sel"], exp_mid))
    ok("[%s·중] 가운데 25 = 오답률 내림차순 10번째~34번째(0-based 10..34)" % label,
       exp_mid == rate_order(exam, set(all_nos), "up", 0)[10:35], exp_mid)
    ok("[%s·중] 안내 = 가운데(상·하 제외) 25문항" % label,
       "가운데(상·하 제외) 25문항" in pg.inner_text("#mkFHint"), pg.inner_text("#mkFHint"))
    shot(pg, "18-filter-mid25-%s" % label)
    # 번호판을 열면 중 25가 체크된 상태
    ok("[%s·중] 번호판을 열면 중 25가 체크된 상태" % label,
       (not board_hidden()) and sel_cells() == sorted(exp_mid), sel_cells())
    shot(pg, "19-filter-mid25-board-%s" % label)
    # 중 25로 풀기 → 오답률 내림차순 가운데 순서(가장 많이 틀린 쪽부터)
    pg.click("#mkStartSel")
    pg.wait_for_timeout(400)
    ok("[%s·중] 선택한 문항 풀기 → 가운데 첫 문항(%d번) · 조건 1/25" % (label, exp_mid[0]),
       pg.evaluate("window.KorMock.state().no") == exp_mid[0] and "조건 1/25" in pg.inner_text("#mkSub"),
       (pg.evaluate("window.KorMock.state().no"), pg.inner_text("#mkSub")))
    pg.click("#mkBarList")
    pg.wait_for_timeout(300)
    # 고른 문항 4개 + 중 2 → 그 4개 안에서 가운데 2개 (skipTop = floor((4-2)/2) = 1)
    pg.click("#mkSelNone")
    pg.wait_for_timeout(120)
    pg.fill("#mkTopN", "")
    pg.wait_for_timeout(120)
    pg.click('#mkFilter [data-dir="mid"]')   # 중 끄기
    pg.wait_for_timeout(120)
    for n in (2, 5, 7, 13):
        pg.click('#mkBody .mk-cell[data-no="%d"]' % n)
        pg.wait_for_timeout(100)
    pg.click('#mkFilter [data-dir="mid"]')
    pg.fill("#mkTopN", "2")
    pg.wait_for_timeout(250)
    exp_sel_mid = rate_order(exam, {2, 5, 7, 13}, "mid", 2)
    sorted4 = rate_order(exam, {2, 5, 7, 13}, "up", 0)
    ok("[%s·중] 고른 문항 4개 + 중 2 → 그 안에서 가운데 2개 자동 체크" % label,
       len(sorted4) == 4 and exp_sel_mid == sorted4[1:3] and st()["sel"] == exp_sel_mid
       and sel_cells() == sorted(exp_sel_mid) and pg.inner_text("#mkStartSel").strip() == "선택한 문항 풀기 (2문항)",
       (sorted4, exp_sel_mid, st()["sel"]))
    shot(pg, "19b-filter-mid2-sel-%s" % label)
    # 상/중/하 버튼은 하나만 켜진다 — 중 → 상 5 로 바꾸면 상 5 (45문항 기준)
    pg.click("#mkSelNone")
    pg.wait_for_timeout(120)
    pg.click('#mkFilter [data-dir="up"]')
    pg.fill("#mkTopN", "5")
    pg.wait_for_timeout(250)
    exp_up5 = rate_order(exam, set(all_nos), "up", 5)
    ok("[%s·중→상] 중에서 상 5로 바꾸면 상 5 자동 체크 · 켜진 버튼 하나" % label,
       st()["dir"] == "up" and st()["sel"] == exp_up5
       and pg.eval_on_selector_all("#mkFilter [data-dir].on", "e=>e.map(x=>x.innerText.trim())") == ["상"],
       (st(), exp_up5))


def run_elective(pg, label, vw, vh):
    """선택과목 칸 — 고3 회차(형제 회차: 화법과 작문 ↔ 언어와 매체)에서 바로 전환되는지 (합성 회차로 검증)."""
    print("\n===== %s 선택과목 칸(고3 합성 회차) =====" % label)
    open_mock(pg)
    pg.evaluate("""()=>{
      var base = window.KOR_MOCKS[0];
      function mk(id, eid, name, title) {
        var c = JSON.parse(JSON.stringify(base));
        c.id = id; c.examId = eid; c.elective = name; c.title = title; c.examName = base.examName.replace('고1 ', '');
        c.label = c.examName; return c;
      }
      window.KOR_MOCKS.push(
        mk('2026-10-hwa', '2026-go3-10월_학평(경기)-국어-화법과 작문', '화법과 작문', '2026학년도 고3 10월 학평(경기) 화법과 작문'),
        mk('2026-10-eon', '2026-go3-10월_학평(경기)-국어-언어와 매체', '언어와 매체', '2026학년도 고3 10월 학평(경기) 언어와 매체')
      );
      window.KorMock.open();
    }""")
    pg.wait_for_timeout(500)
    rows = pg.eval_on_selector_all("#mkBody .mk-row", "e=>e.map(x=>({id:x.dataset.exam, t:x.innerText.replace(/\\n/g,' | ')}))")
    ok("[%s·선택과목] 목록에 고3 선택과목 회차 2개 표시(화법과 작문 · 언어와 매체)" % label,
       len(rows) == 20 and any("화법과 작문" in r["t"] for r in rows if r["id"] == "2026-10-hwa")
       and any("언어와 매체" in r["t"] for r in rows if r["id"] == "2026-10-eon"), rows[-3:])
    pg.click('#mkBody .mk-row[data-exam="2026-10-hwa"]')
    pg.wait_for_timeout(400)
    ok("[%s·선택과목] 고3 회차 선택과목 칸 = [화법과 작문] [언어와 매체] · 지금 화법과 작문" % label,
       pg.eval_on_selector_all("#mkElect [data-eid]", "e=>e.map(x=>x.innerText.trim())") == ["화법과 작문", "언어와 매체"]
       and pg.eval_on_selector_all("#mkElect [data-eid].on", "e=>e.map(x=>x.innerText.trim())") == ["화법과 작문"]
       and pg.evaluate("window.KorMock.state().filter.elective") == "화법과 작문")
    shot(pg, "20-elective-hwa-%s" % label)
    # 문항 선택 후 선택과목을 바꾸면 새 회차로 깨끗하게 열린다
    pg.click("#mkSelToggle")
    pg.wait_for_timeout(150)
    pg.click('#mkBody .mk-cell[data-no="1"]')
    pg.wait_for_timeout(120)
    pg.click('#mkElect [data-eid="2026-10-eon"]')
    pg.wait_for_timeout(400)
    ok("[%s·선택과목] [언어와 매체] 누르면 그 회차로 전환 · 선택 초기화 · 45칸" % label,
       pg.evaluate("window.KorMock.state().exam") == "2026-10-eon"
       and pg.evaluate("window.KorMock.state().filter.elective") == "언어와 매체"
       and pg.evaluate("window.KorMock.state().filter.sel") == []
       and pg.eval_on_selector_all("#mkElect [data-eid].on", "e=>e.map(x=>x.innerText.trim())") == ["언어와 매체"]
       and pg.eval_on_selector_all("#mkBody .mk-cell", "e=>e.length") == 45
       and "언어와 매체" in pg.inner_text("#mkTitle"))
    shot(pg, "21-elective-eon-%s" % label)


def run_g2(pg, label, vw, vh):
    """학년 선택 [고1][고2] + 고2 16회차(720문항) · 그림 문항(2026-12-19)."""
    print("\n===== %s 고2 학년 선택 · 16회차 =====\n" % label)
    open_mock(pg)
    ok("[%s·고2] 목록 위 학년 칸 = [고1] [고2] [고3] · 처음엔 고1" % label,
       pg.eval_on_selector_all("#mkGrade [data-grade]", "e=>e.map(x=>x.innerText.trim())") == ["고1", "고2", "고3"]
       and pg.eval_on_selector_all("#mkGrade [data-grade].on", "e=>e.map(x=>x.innerText.trim())") == ["고1"]
       and pg.evaluate("window.KorMock.state().grade") == 1
       and pg.inner_text("#mkGradeRow .mk-flabel").strip() == "학년")
    ids1 = pg.eval_on_selector_all("#mkBody .mk-row", "e=>e.map(x=>x.dataset.exam)")
    ok("[%s·고2] 고1 목록 18개(id g2- 없음) · 810문항" % label,
       len(ids1) == 18 and not any(i.startswith("g2-") for i in ids1) and "810문항" in pg.inner_text("#mkSub"), ids1[:2])

    # [고2] 누르기 → data/mock_kor_g2.js 지연 로딩 → 고2 16회차
    pg.click('#mkGrade [data-grade="2"]')
    pg.wait_for_function("window.KorMock && window.KorMock.state().grade === 2 && document.querySelectorAll('#mkBody .mk-row').length === 19", timeout=20000)
    pg.wait_for_timeout(300)
    rows = pg.eval_on_selector_all("#mkBody .mk-row", "e=>e.map(x=>({id:x.dataset.exam,t:x.innerText.replace(/\\n/g,' | ')}))")
    ok("[%s·고2] [고2] → 고2 19회차 목록 · 첫 회차 g2-2026-10 · 855문항" % label,
       len(rows) == 19 and rows[0]["id"] == "g2-2026-10" and all(r["id"].startswith("g2-") for r in rows)
       and "고2" in pg.inner_text("#mkSub") and "19회차" in pg.inner_text("#mkSub") and "855문항" in pg.inner_text("#mkSub")
       and pg.eval_on_selector_all("#mkGrade [data-grade].on", "e=>e.map(x=>x.innerText.trim())") == ["고2"]
       and "고2 국어 모의고사" in pg.inner_text("#mkBody .mk-intro"), (rows[:2], pg.inner_text("#mkSub")))
    ok("[%s·고2] 가로 넘침 없음(고2 목록)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw, pg.evaluate("document.documentElement.scrollWidth"))
    shot(pg, "30-g2-list-%s" % label)

    # 고1 ↔ 고2 오가기
    pg.click('#mkGrade [data-grade="1"]')
    pg.wait_for_timeout(350)
    ids_back = pg.eval_on_selector_all("#mkBody .mk-row", "e=>e.map(x=>x.dataset.exam)")
    ok("[%s·고2] [고1] 로 돌아오면 고1 18회차 그대로" % label,
       pg.evaluate("window.KorMock.state().grade") == 1 and ids_back == ids1 and "고1" in pg.inner_text("#mkSub"), ids_back[:2])
    pg.click('#mkGrade [data-grade="2"]')
    pg.wait_for_timeout(350)
    ok("[%s·고2] [고2] 다시 누르면 재로딩 없이 고2 목록" % label,
       pg.evaluate("window.KorMock.state().grade") == 2 and pg.eval_on_selector_all("#mkBody .mk-row", "e=>e.length") == 19)

    # 2024 06월 회차 → 그림 문항 12번(학습 활동 흐름도 · 선택지 5쌍)
    pg.click('#mkBody .mk-row[data-exam="g2-2024-06"]')
    pg.wait_for_timeout(400)
    ok("[%s·고2] g2-2024-06 회차 화면 · 45칸 · 선택과목 공통 · 제목에 고2" % label,
       pg.evaluate("window.KorMock.state().view") == "exam" and pg.eval_on_selector_all("#mkBody .mk-cell", "e=>e.length") == 45
       and pg.inner_text("#mkElectCur").strip() == "공통" and "고2" in pg.inner_text("#mkTitle")
       and pg.evaluate("window.KorMock.state().filter.elective") == "공통"
       and pg.eval_on_selector_all("#mkFilter [data-dir]", "e=>e.map(x=>x.innerText.trim())") == ["상", "중", "하"],
       pg.inner_text("#mkTitle"))
    shot(pg, "31-g2-exam-%s" % label)
    pg.click("#mkSelToggle")
    pg.wait_for_timeout(200)
    pg.click('#mkBody .mk-cell[data-no="12"]')
    pg.wait_for_timeout(120)
    pg.click("#mkStartSel")
    pg.wait_for_timeout(500)
    ok("[%s·고2] 12번 그림 문항 풀이 화면 (.qfig img = g2_2024-06_12.webp)" % label,
       pg.evaluate("window.KorMock.state().no") == 12 and pg.query_selector("#mkQcard .qfig img") is not None
       and "g2_2024-06_12.webp" in pg.get_attribute("#mkQcard .qfig img", "src")
       and pg.eval_on_selector("#mkQcard .qfig img", "e=>e.complete && e.naturalWidth > 0"), pg.get_attribute("#mkQcard .qfig img", "src"))
    chtx = pg.eval_on_selector_all("#mkBody .mk-choice .mk-ctext", "e=>e.map(x=>x.innerText.replace(/\\n+/g,' / ').trim())")
    ok("[%s·고2] 12번 선택지 5쌍(학습 활동 글자 섞임 없음)" % label,
       len(chtx) == 5 and chtx[0] == "눈높이, 치솟다 / 풋사랑, 슬기롭다" and chtx[4] == "치솟다, 풋사랑 / 없이, 좁히다"
       and not any("학습 활동" in c for c in chtx), chtx)
    ok("[%s·고2] 가로 넘침 없음(고2 그림 문항)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw, pg.evaluate("document.documentElement.scrollWidth"))
    shot(pg, "32-g2-q12-%s" % label)
    pg.click('#mkBody [data-pick="0"]')   # 정답은 ⑤ → 일부러 오답
    pg.wait_for_timeout(500)
    ok("[%s·고2] 채점 · 해설 · 쌍둥이 · 기록(kor.mock.v1 안 g2-2024-06)" % label,
       pg.query_selector("#mkExpl") is not None and pg.query_selector("#mkTwin1") is not None
       and pg.eval_on_selector_all("#mkBody .mk-choice.ok", "e=>e.length") == 1
       and bool(pg.evaluate("(JSON.parse(localStorage.getItem('kor.mock.v1')||'{}'))['g2-2024-06']")))
    shot(pg, "33-g2-q12-graded-%s" % label)
    # 목록으로 → 고2 목록에 기록 표시
    pg.click("#mkBarList")
    pg.wait_for_timeout(300)
    pg.click("#mkBack")
    pg.wait_for_timeout(350)
    rowtxt = pg.inner_text('#mkBody .mk-row[data-exam="g2-2024-06"]')
    ok("[%s·고2] 고2 목록에 풀이 기록(풀이 1/45) 표시" % label, "풀이 1/45" in rowtxt, rowtxt.replace("\n", " | "))

    # 2023 06월 35번 — 그래프 그림 + 정리된 발문
    pg.click('#mkBody .mk-row[data-exam="g2-2023-06"]')
    pg.wait_for_timeout(400)
    pg.click("#mkSelToggle")
    pg.wait_for_timeout(200)
    pg.click('#mkBody .mk-cell[data-no="35"]')
    pg.wait_for_timeout(120)
    pg.click("#mkStartSel")
    pg.wait_for_timeout(500)
    qtxt = pg.inner_text("#mkQcard .mk-qt")
    ok("[%s·고2] 2023 06월 35번 그래프 그림 + 발문 정리(축 글자 섞임 없음)" % label,
       pg.evaluate("window.KorMock.state().no") == 35
       and "g2_2023-06_35.webp" in (pg.get_attribute("#mkQcard .qfig img", "src") or "")
       and "한계수입곡선과 한계비용곡선은" in qtxt.replace("\n", " ") and "생산량(Q)" not in qtxt
       and len(pg.query_selector_all("#mkBody .mk-choice")) == 5, qtxt[:100])
    shot(pg, "34-g2-q35-%s" % label)
    pg.click("#mkBarList")
    pg.wait_for_timeout(300)
    pg.click("#mkBack")
    pg.wait_for_timeout(350)
    # 고1로 돌아가면 고1 기록은 그대로 (방금 푼 고1 기록 없음 · id 충돌 없음)
    pg.click('#mkGrade [data-grade="1"]')
    pg.wait_for_timeout(350)
    rec = pg.evaluate("JSON.parse(localStorage.getItem('kor.mock.v1')||'{}')")
    g1rec = rec.get("2024-06") or {}
    g2recs = {k: v for k, v in rec.items() if k.startswith("g2-")}
    ok("[%s·고2] 고1 목록 복귀 · 기록 키 충돌 없음(g2- 와 고1 id 분리)" % label,
       pg.evaluate("window.KorMock.state().grade") == 1 and pg.eval_on_selector_all("#mkBody .mk-row", "e=>e.length") == 18
       and bool((rec.get("g2-2024-06") or {}).get("12")) and not g1rec.get("12")
       and len(g2recs) == 19 and sum(1 for v in g2recs.values() if v) == 1, (list(rec.keys())[:6], g1rec))
    shot(pg, "35-g2-back-g1-%s" % label)


def run_g3(pg, label, vw, vh):
    """학년 선택 [고1][고2][고3] + 고3 56회차(2,520문항 · 2023~2026 학평·모평·수능) · 선택과목(화법과 작문/언어와 매체) · 그림 문항(2026-12-20)."""
    print("\n===== %s 고3 학년 선택 · 56회차 =====\n" % label)
    open_mock(pg)
    ok("[%s·고3] 학년 칸 = [고1] [고2] [고3] · 처음엔 고1" % label,
       pg.eval_on_selector_all("#mkGrade [data-grade]", "e=>e.map(x=>x.innerText.trim())") == ["고1", "고2", "고3"])
    pg.click('#mkGrade [data-grade="3"]')
    pg.wait_for_function("window.KorMock && window.KorMock.state().grade === 3 && document.querySelectorAll('#mkBody .mk-row').length === 58", timeout=30000)
    pg.wait_for_timeout(300)
    rows = pg.eval_on_selector_all("#mkBody .mk-row", "e=>e.map(x=>({id:x.dataset.exam,t:x.innerText.replace(/\\n/g,' | ')}))")
    ok("[%s·고3] [고3] → 고3 58회차 목록 · 11월 수능(평가원) 화법과 작문/언어와 매체 · 2610문항" % label,
       len(rows) == 58 and rows[0]["id"] == "g3-2027-11-hwa" and rows[1]["id"] == "g3-2027-11-eon"
       and all(r["id"].startswith("g3-") for r in rows)
       and "고3" in pg.inner_text("#mkSub") and "58회차" in pg.inner_text("#mkSub") and "2610문항" in pg.inner_text("#mkSub")
       and "학평·모평·수능" in pg.inner_text("#mkSub")
       and pg.eval_on_selector_all("#mkGrade [data-grade].on", "e=>e.map(x=>x.innerText.trim())") == ["고3"]
       and "화법과 작문 · 언어와 매체" in pg.inner_text("#mkBody .mk-intro")
       and "11월 수능(평가원) · 화법과 작문" in rows[0]["t"] and "11월 수능(평가원) · 언어와 매체" in rows[1]["t"]
       and any(r["id"] == "g3-2026-09-hwa" for r in rows) and any(r["id"] == "g3-2023-03-eon" for r in rows), (rows[:2], pg.inner_text("#mkSub")))
    ok("[%s·고3] 가로 넘침 없음(고3 목록)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw, pg.evaluate("document.documentElement.scrollWidth"))
    shot(pg, "40-g3-list-%s" % label)

    # 회차 화면 — 선택과목 칸 [화법과 작문] [언어와 매체] · 문항 선택 · 오답률 상/중/하
    pg.click('#mkBody .mk-row[data-exam="g3-2026-07-hwa"]')
    pg.wait_for_timeout(400)
    ok("[%s·고3] g3-2026-07-hwa 회차 화면 · 45칸 · 선택과목 [화법과 작문][언어와 매체] · 오답률 상/중/하" % label,
       pg.evaluate("window.KorMock.state().view") == "exam" and pg.eval_on_selector_all("#mkBody .mk-cell", "e=>e.length") == 45
       and pg.eval_on_selector_all("#mkElect [data-eid]", "e=>e.map(x=>x.innerText.trim())") == ["화법과 작문", "언어와 매체"]
       and pg.eval_on_selector_all("#mkElect [data-eid].on", "e=>e.map(x=>x.innerText.trim())") == ["화법과 작문"]
       and pg.evaluate("window.KorMock.state().filter.elective") == "화법과 작문"
       and pg.eval_on_selector_all("#mkFilter [data-dir]", "e=>e.map(x=>x.innerText.trim())") == ["상", "중", "하"]
       and pg.get_attribute("#mkTopN", "placeholder") == "□"
       and pg.inner_text("#mkStartSel").strip() == "선택한 문항 풀기 (0문항)"
       and "고3 07월 학평(인천) 화법과 작문" in pg.inner_text("#mkTitle"), pg.inner_text("#mkTitle"))
    shot(pg, "41-g3-exam-hwa-%s" % label)

    # 선택과목 전환 — [언어와 매체]
    pg.click('#mkElect [data-eid="g3-2026-07-eon"]')
    pg.wait_for_timeout(400)
    ok("[%s·고3] [언어와 매체] 누르면 그 회차로 전환 · 선택 초기화 · 45칸" % label,
       pg.evaluate("window.KorMock.state().exam") == "g3-2026-07-eon"
       and pg.evaluate("window.KorMock.state().filter.elective") == "언어와 매체"
       and pg.evaluate("window.KorMock.state().filter.sel") == []
       and pg.eval_on_selector_all("#mkElect [data-eid].on", "e=>e.map(x=>x.innerText.trim())") == ["언어와 매체"]
       and pg.eval_on_selector_all("#mkBody .mk-cell", "e=>e.length") == 45
       and "언어와 매체" in pg.inner_text("#mkTitle"))
    shot(pg, "42-g3-exam-eon-%s" % label)

    # 07월 언매 44번 — 화상 회의 화면 그림(qimg) + 선택지 5개
    pg.click("#mkSelToggle")
    pg.wait_for_timeout(200)
    pg.click('#mkBody .mk-cell[data-no="44"]')
    pg.wait_for_timeout(120)
    pg.click("#mkStartSel")
    pg.wait_for_timeout(500)
    pg.eval_on_selector("#mkQcard .qfig img", "e=>e.scrollIntoView()")
    pg.wait_for_timeout(500)
    ok("[%s·고3] 07월 언매 44번 화상 회의 화면 그림 (.qfig img = g3_2026-07-eon_44.webp)" % label,
       pg.evaluate("window.KorMock.state().no") == 44 and pg.query_selector("#mkQcard .qfig img") is not None
       and "g3_2026-07-eon_44.webp" in pg.get_attribute("#mkQcard .qfig img", "src")
       and pg.eval_on_selector("#mkQcard .qfig img", "e=>e.complete && e.naturalWidth > 0")
       and len(pg.query_selector_all("#mkBody .mk-choice")) == 5, pg.get_attribute("#mkQcard .qfig img", "src"))
    shot(pg, "43-g3-q44-eon-%s" % label)

    # 회차 목록 → 07월 화작 40번(전개 과정 그림) · 채점 · 해설 · 쌍둥이 · 기록
    pg.click("#mkBarList")
    pg.wait_for_timeout(300)
    pg.click("#mkBack")
    pg.wait_for_timeout(350)
    pg.click('#mkBody .mk-row[data-exam="g3-2026-07-hwa"]')
    pg.wait_for_timeout(400)
    pg.click("#mkSelToggle")
    pg.wait_for_timeout(200)
    pg.click('#mkBody .mk-cell[data-no="40"]')
    pg.wait_for_timeout(120)
    pg.click("#mkStartSel")
    pg.wait_for_timeout(500)
    pg.eval_on_selector("#mkQcard .qfig img", "e=>e.scrollIntoView()")
    pg.wait_for_timeout(500)
    ok("[%s·고3] 07월 화작 40번 전개 과정 그림 + 발문 유지" % label,
       pg.evaluate("window.KorMock.state().no") == 40
       and "g3_2026-07-hwa_40.webp" in (pg.get_attribute("#mkQcard .qfig img", "src") or "")
       and "전개 과정" in pg.inner_text("#mkQcard .mk-qt")
       and pg.eval_on_selector("#mkQcard .qfig img", "e=>e.complete && e.naturalWidth > 0"), pg.inner_text("#mkQcard .mk-qt")[:80])
    shot(pg, "44-g3-q40-hwa-%s" % label)
    info = pg.evaluate("""()=>{var s=window.KorMock.state(); var e=(window.KOR_MOCKS_G3||[]).find(x=>x.id===s.exam) || null;
        return {ans: e ? e.questions.find(q=>q.no===40).answer : 5};}""")
    wrong = 1 if info["ans"] != 1 else 2
    pg.click('#mkBody [data-pick="%d"]' % (wrong - 1))
    pg.wait_for_timeout(500)
    ok("[%s·고3] 채점 → 해설 · 쌍둥이 1·2 · 기록(kor.mock.v1 안 g3-2026-07-hwa)" % label,
       pg.query_selector("#mkExpl") is not None and pg.query_selector("#mkTwin1") is not None and pg.query_selector("#mkTwin2") is not None
       and pg.eval_on_selector_all("#mkBody .mk-choice.ok", "e=>e.length") == 1
       and bool(pg.evaluate("(JSON.parse(localStorage.getItem('kor.mock.v1')||'{}'))['g3-2026-07-hwa']")))
    shot(pg, "45-g3-graded-%s" % label)
    pg.click("#mkTwin1")
    pg.wait_for_timeout(300)
    ok("[%s·고3] 쌍둥이 1 화면" % label, pg.evaluate("window.KorMock.state().twin") == 1 and pg.query_selector(".mk-twinbar") is not None)
    pg.click("#mkTwinBack")
    pg.wait_for_timeout(250)
    pg.click("#mkBarList")
    pg.wait_for_timeout(300)
    pg.click("#mkBack")
    pg.wait_for_timeout(350)
    rowtxt = pg.inner_text('#mkBody .mk-row[data-exam="g3-2026-07-hwa"]')
    ok("[%s·고3] 고3 목록에 풀이 기록(풀이 1/45) 표시" % label, "풀이 1/45" in rowtxt, rowtxt.replace("\n", " | "))

    # 오답률 [상] TOP 5 — 고3 회차에서도 자동 선택 → 선택한 문항 풀기
    pg.click('#mkBody .mk-row[data-exam="g3-2026-06-eon"]')
    pg.wait_for_timeout(400)
    pg.click('#mkFilter [data-dir="up"]')
    pg.fill("#mkTopN", "5")
    pg.wait_for_timeout(250)
    ok("[%s·고3] 오답률 상 5 → 5문항 자동 체크 · 선택한 문항 풀기 (5문항)" % label,
       len(pg.eval_on_selector_all("#mkBody .mk-cell.sel", "e=>e.map(x=>+x.dataset.no)")) == 5
       and pg.inner_text("#mkStartSel").strip() == "선택한 문항 풀기 (5문항)"
       and len(pg.evaluate("window.KorMock.state().filter.sel")) == 5
       and "많이 틀린 순 5문항" in pg.inner_text("#mkFHint"), pg.inner_text("#mkFHint"))
    pg.click("#mkStartSel")
    pg.wait_for_timeout(400)
    ok("[%s·고3] 선택한 문항 풀기 → 조건 1/5" % label, "조건 1/5" in pg.inner_text("#mkSub"), pg.inner_text("#mkSub"))
    pg.click("#mkBarList")
    pg.wait_for_timeout(300)
    pg.click("#mkBack")
    pg.wait_for_timeout(350)

    # 06월 화작 45번 보기 상자 그림
    pg.click('#mkBody .mk-row[data-exam="g3-2026-06-hwa"]')
    pg.wait_for_timeout(400)
    pg.click("#mkSelToggle")
    pg.wait_for_timeout(200)
    pg.click('#mkBody .mk-cell[data-no="45"]')
    pg.wait_for_timeout(120)
    pg.click("#mkStartSel")
    pg.wait_for_timeout(500)
    pg.eval_on_selector("#mkQcard .qfig img", "e=>e.scrollIntoView()")
    pg.wait_for_timeout(500)
    chtx = pg.eval_on_selector_all("#mkBody .mk-choice .mk-ctext", "e=>e.map(x=>x.innerText.trim())")
    ok("[%s·고3] 06월 화작 45번 보기 상자 그림 · 선택지 ⑤에 확인 사항 없음" % label,
       "g3_2026-06-hwa_45.webp" in (pg.get_attribute("#mkQcard .qfig img", "src") or "")
       and pg.eval_on_selector("#mkQcard .qfig img", "e=>e.complete && e.naturalWidth > 0")
       and len(chtx) == 5 and not any("확인" in c or "답안지" in c for c in chtx), chtx[-1][-40:])
    shot(pg, "46-g3-q45-hwa-%s" % label)
    ok("[%s·고3] 가로 넘침 없음(고3 그림 문항)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw, pg.evaluate("document.documentElement.scrollWidth"))

    # 09월 모평 — 화작 38번 메모 그림 + 선택지 5개 · 언매 44번 (가)+(나) 이어 붙인 그림
    pg.click("#mkBarList")
    pg.wait_for_timeout(300)
    pg.click("#mkBack")
    pg.wait_for_timeout(350)
    pg.click('#mkBody .mk-row[data-exam="g3-2026-09-hwa"]')
    pg.wait_for_timeout(400)
    pg.click("#mkSelToggle")
    pg.wait_for_timeout(200)
    pg.click('#mkBody .mk-cell[data-no="38"]')
    pg.wait_for_timeout(120)
    pg.click("#mkStartSel")
    pg.wait_for_timeout(500)
    pg.eval_on_selector("#mkQcard .qfig img", "e=>e.scrollIntoView()")
    pg.wait_for_timeout(500)
    c38 = pg.eval_on_selector_all("#mkBody .mk-choice .mk-ctext", "e=>e.map(x=>x.innerText.trim())")
    ok("[%s·고3] 09월 화작 38번 메모 그림 · 선택지 5개(그림 상자 안)" % label,
       pg.evaluate("window.KorMock.state().exam") == "g3-2026-09-hwa" and pg.evaluate("window.KorMock.state().no") == 38
       and "g3_2026-09-hwa_38.webp" in (pg.get_attribute("#mkQcard .qfig img", "src") or "")
       and pg.eval_on_selector("#mkQcard .qfig img", "e=>e.complete && e.naturalWidth > 0")
       and len(c38) == 5 and c38[0].startswith("수리 가능한 물품에 대한 안내가") and "적합한 운영 장소" in c38[3], c38)
    shot(pg, "47a-g3-09-q38-hwa-%s" % label)
    pg.click("#mkBarList")
    pg.wait_for_timeout(300)
    pg.click("#mkBack")
    pg.wait_for_timeout(350)
    pg.click('#mkBody .mk-row[data-exam="g3-2026-09-eon"]')
    pg.wait_for_timeout(400)
    pg.click("#mkSelToggle")
    pg.wait_for_timeout(200)
    pg.click('#mkBody .mk-cell[data-no="44"]')
    pg.wait_for_timeout(120)
    pg.click("#mkStartSel")
    pg.wait_for_timeout(500)
    pg.eval_on_selector("#mkQcard .qfig img", "e=>e.scrollIntoView()")
    pg.wait_for_timeout(500)
    ok("[%s·고3] 09월 언매 44번 (가)+(나) 이어 붙인 그림" % label,
       pg.evaluate("window.KorMock.state().exam") == "g3-2026-09-eon" and pg.evaluate("window.KorMock.state().no") == 44
       and "g3_2026-09-eon_44.webp" in (pg.get_attribute("#mkQcard .qfig img", "src") or "")
       and pg.eval_on_selector("#mkQcard .qfig img", "e=>e.complete && e.naturalWidth > 0")
       and pg.eval_on_selector("#mkQcard .qfig img", "e=>e.naturalWidth >= 600 && e.naturalHeight >= 1500")
       and len(pg.query_selector_all("#mkBody .mk-choice")) == 5,
       pg.eval_on_selector("#mkQcard .qfig img", "e=>[e.naturalWidth,e.naturalHeight]"))
    shot(pg, "47b-g3-09-q44-eon-%s" % label)
    ok("[%s·고3] 가로 넘침 없음(09월 그림 문항)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw, pg.evaluate("document.documentElement.scrollWidth"))

    # 신규 46회차 — 2025학년도 수능 화작 39번(그림 상자 안 선택지 ①~⑤ 복원) 그림 로드 · 선택지 5개
    pg.click("#mkBarList")
    pg.wait_for_timeout(300)
    pg.click("#mkBack")
    pg.wait_for_timeout(350)
    pg.click('#mkBody .mk-row[data-exam="g3-2025-11-hwa"]')
    pg.wait_for_timeout(400)
    pg.click("#mkSelToggle")
    pg.wait_for_timeout(200)
    pg.click('#mkBody .mk-cell[data-no="39"]')
    pg.wait_for_timeout(120)
    pg.click("#mkStartSel")
    pg.wait_for_timeout(500)
    pg.eval_on_selector("#mkQcard .qfig img", "e=>e.scrollIntoView()")
    pg.wait_for_timeout(500)
    c39 = pg.eval_on_selector_all("#mkBody .mk-choice .mk-ctext", "e=>e.map(x=>x.innerText.trim())")
    ok("[%s·고3] 2025학년도 수능 화작 39번 — 그림 상자 안에서 복원한 선택지 5개 · 그림 로드" % label,
       pg.evaluate("window.KorMock.state().exam") == "g3-2025-11-hwa" and pg.evaluate("window.KorMock.state().no") == 39
       and "g3_2025-11-hwa_39.webp" in (pg.get_attribute("#mkQcard .qfig img", "src") or "")
       and pg.eval_on_selector("#mkQcard .qfig img", "e=>e.complete && e.naturalWidth > 0")
       and len(c39) == 5 and c39[0].startswith("○○고는 개교 60주년을 앞두고") and c39[4].startswith("학생회 회의 전에 동문 선배들의 의견 수렴하기"), c39)
    shot(pg, "47c-g3-2025-suneung-q39-hwa-%s" % label)
    ok("[%s·고3] 가로 넘침 없음(수능 그림 문항)" % label, pg.evaluate("document.documentElement.scrollWidth") <= vw, pg.evaluate("document.documentElement.scrollWidth"))

    # [고2] 지연 로딩 → 16회차 유지 · [고3] 재로딩 없이 56회차 · [고1] 복귀
    pg.click("#mkBarList")
    pg.wait_for_timeout(250)
    pg.click("#mkBack")
    pg.wait_for_timeout(350)
    pg.click('#mkGrade [data-grade="2"]')
    pg.wait_for_function("window.KorMock && window.KorMock.state().grade === 2 && document.querySelectorAll('#mkBody .mk-row').length === 19", timeout=20000)
    ok("[%s·고3→고2] [고2] 19회차 그대로" % label, pg.evaluate("window.KorMock.state().grade") == 2 and "855문항" in pg.inner_text("#mkSub"))
    pg.click('#mkGrade [data-grade="3"]')
    pg.wait_for_timeout(350)
    ok("[%s·고2→고3] [고3] 다시 누르면 재로딩 없이 58회차" % label,
       pg.evaluate("window.KorMock.state().grade") == 3 and pg.eval_on_selector_all("#mkBody .mk-row", "e=>e.length") == 58)
    pg.click('#mkGrade [data-grade="1"]')
    pg.wait_for_timeout(350)
    rec = pg.evaluate("JSON.parse(localStorage.getItem('kor.mock.v1')||'{}')")
    g3recs = {k: v for k, v in rec.items() if k.startswith("g3-")}
    ok("[%s·고3] [고1] 복귀 · 기록 키 충돌 없음(g3- 와 고1·g2- 분리)" % label,
       pg.evaluate("window.KorMock.state().grade") == 1 and pg.eval_on_selector_all("#mkBody .mk-row", "e=>e.length") == 18
       and bool((rec.get("g3-2026-07-hwa") or {}).get("40")) and not (rec.get("2026-07") or {}).get("40")
       and sum(1 for v in g3recs.values() if v) == 1 and not any(k.startswith("g2-") for k in rec)
       and not any(k == "2026-07-hwa" or k == "2026-07-eon" for k in rec), (list(rec.keys())[-6:], {k: bool(v) for k, v in g3recs.items()}))
    shot(pg, "47-g3-back-g1-%s" % label)


with sync_playwright() as p:
    data_tests()
    data_tests_g2()
    data_tests_g3()
    b = p.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--disable-dev-shm-usage"])
    for label, vw, vh in [("tablet", 1024, 768), ("phone", 390, 844)]:
        ctx = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1, locale="ko-KR", has_touch=True,
                            is_mobile=(vw <= 480))
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        run(pg, label, vw, vh)
        ctx.close()
        ctx2 = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1, locale="ko-KR", has_touch=True,
                             is_mobile=(vw <= 480))
        pg2 = ctx2.new_page()
        pg2.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg2.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        run_filter(pg2, label, vw, vh)
        ctx2.close()
        ctx3 = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1, locale="ko-KR", has_touch=True,
                             is_mobile=(vw <= 480))
        pg3 = ctx3.new_page()
        pg3.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg3.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        run_elective(pg3, label, vw, vh)
        ctx3.close()
        ctx4 = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1, locale="ko-KR", has_touch=True,
                             is_mobile=(vw <= 480))
        pg4 = ctx4.new_page()
        pg4.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg4.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        run_g2(pg4, label, vw, vh)
        ctx4.close()
        ctx5 = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1, locale="ko-KR", has_touch=True,
                             is_mobile=(vw <= 480))
        pg5 = ctx5.new_page()
        pg5.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg5.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        run_g3(pg5, label, vw, vh)
        ctx5.close()
    ok("콘솔·페이지 오류 없음", not errors, errors[:5])
    b.close()

print("\n" + ("모의고사 검사 실패: " + ", ".join(fails) if fails else "모의고사 검사 모두 통과"))
raise SystemExit(1 if fails else 0)

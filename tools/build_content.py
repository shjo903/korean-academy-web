# -*- coding: utf-8 -*-
"""국어끝판왕 콘텐츠 검사 + data/content_kor.js · data/subjects.js 생성.

실행: cd /workspace && python3 work/korean-academy-web/tools/build_content.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import content_common as C  # noqa: E402
import content_ele  # noqa: E402
import content_mid  # noqa: E402
import content_bisang  # noqa: E402  (비상(박현숙) 중2-1 교과서 단원)
import content_hig  # noqa: E402

UNITS = content_ele.UNITS + content_mid.UNITS + content_bisang.UNITS + content_hig.UNITS

# 2026-12-03 국어끝판왕 — 한 화면 파스텔 1색 원칙.
#   · 앱 전체는 따뜻한 파스텔 피치/코랄 계열 1색만 쓴다(수학 스카이블루·과학 민트·사회 블루·
#     역사 라일락·영어 옐로/앰버와 확실히 갈라지게).
#   · 홈의 초등·중등·고등 탭에서만 같은 코랄 계열의 세 농도가 나란히 보이고,
#     반을 고르면 그 색 하나로 화면 전체가 바뀐다. 바탕은 #FFFDFB.
SUBJECTS = [
    {"id": "ele", "name": "초등", "mark": "🌱",
     "color": "#F2A26B", "soft": "#FDEBDD", "soft2": "#F9D6BE", "mid": "#F0B98D",
     "deep": "#A85A33", "deep2": "#C0743F", "tint": "#FFF7F0", "glow": "#FDEFE3",
     "tagline": "맞춤법·어휘·중심 문장부터 또박또박"},
    {"id": "mid", "name": "중등", "mark": "📘",
     "color": "#E07A5F", "soft": "#FBE4DC", "soft2": "#F6CFC2", "mid": "#E89B84",
     "deep": "#9C4530", "deep2": "#B85D42", "tint": "#FFF4F0", "glow": "#FBE9E2",
     "tagline": "문법·문학에 비상 교과서 단원까지"},
    {"id": "hig", "name": "고등", "mark": "🏆",
     "color": "#D2694F", "soft": "#F9DDD5", "soft2": "#F2C6B9", "mid": "#DE9280",
     "deep": "#8F3D2C", "deep2": "#A9503A", "tint": "#FFF3EF", "glow": "#F9E6DF",
     "tagline": "고전 어휘·비문학 구조·수능 함정까지"},
]

errors = []
warnings = []
SPLIT_CUE_RE = re.compile(r"않|아닌|틀린|잘못|거리가\s*먼|먼\s*것|없는|어려운|무관")


def err(uid, msg):
    errors.append("[%s] %s" % (uid, msg))


def check_text(uid, label, v, min_len=1):
    if not isinstance(v, str) or len(v.strip()) < min_len:
        err(uid, "%s가 비었습니다" % label)
        return False
    return True


def validate_unit(u):
    uid = u.get("id", "?")
    for key in ["title", "label", "summary", "goal", "grade", "publisher", "subject", "no"]:
        check_text(uid, key, u.get(key))
    if not str(uid).startswith({"ele": "ele-", "mid": "mid-", "hig": "hig-"}.get(u.get("subject"), "@")):
        err(uid, "id 접두어가 과목(학년군)과 다릅니다")

    h = u.get("hook") or {}
    check_text(uid, "hook.q", h.get("q"), 10)
    check_text(uid, "hook.why", h.get("why"), 5)
    check_text(uid, "hook.counter", h.get("counter"), 3)
    if not isinstance(h.get("answer"), bool):
        err(uid, "hook.answer는 true/false여야 합니다")
    if not (isinstance(h.get("options"), list) and len(h.get("options")) == 2):
        err(uid, "hook.options는 2개여야 합니다")

    concepts = u.get("concepts") or []
    if len(concepts) < 4:
        err(uid, "개념 카드가 4개 미만입니다(%d)" % len(concepts))
    for i, c in enumerate(concepts):
        check_text(uid, "concept[%d].h" % i, c.get("h"))
        check_text(uid, "concept[%d].b" % i, c.get("b"), 20)
        if not c.get("terms"):
            err(uid, "concept[%d]에 용어 풀이가 없습니다" % i)
        for t in c.get("terms") or []:
            for k in ("t", "hanja", "mean"):
                check_text(uid, "concept[%d].term.%s" % (i, k), t.get(k))
        if not c.get("tip"):
            err(uid, "concept[%d]에 1초 암기 팁이 없습니다" % i)
        ev = c.get("evidence")
        if ev is not None:
            check_text(uid, "concept[%d].evidence.ask" % i, ev.get("ask"), 6)
            ps = ev.get("passage") or []
            if not (3 <= len(ps) <= 6):
                err(uid, "concept[%d].evidence.passage는 3~6문장이어야 합니다(%d)" % (i, len(ps)))
            for j, s in enumerate(ps):
                check_text(uid, "concept[%d].evidence.passage[%d]" % (i, j), s, 4)
            if not isinstance(ev.get("answer"), int) or not (0 <= ev["answer"] < len(ps)):
                err(uid, "concept[%d].evidence.answer가 잘못됐습니다" % i)
            check_text(uid, "concept[%d].evidence.why" % i, ev.get("why"), 5)
            for k in (ev.get("trap") or {}):
                if not str(k).isdigit() or not (0 <= int(k) < len(ps)) or int(k) == ev.get("answer"):
                    err(uid, "concept[%d].evidence.trap 키가 잘못됐습니다: %s" % (i, k))
    if sum(1 for c in concepts if c.get("evidence")) < 3:
        warnings.append("%s: 근거 문장 터치가 3개 미만입니다" % uid)

    cmp_ = u.get("compare") or {}
    if not (cmp_.get("a") and cmp_.get("b") and cmp_.get("diff")):
        err(uid, "compare(a/b/diff)가 불완전합니다")
    else:
        if len(cmp_["a"].get("points") or []) < 2 or len(cmp_["b"].get("points") or []) < 2:
            err(uid, "compare points가 2개 미만입니다")

    v = u.get("video") or {}
    if not (v.get("channel") and v.get("query")):
        err(uid, "추천 강의(video) 정보가 없습니다")

    blanks = u.get("blanks") or []
    if len(blanks) < 10:
        err(uid, "빈칸이 10개 미만입니다(%d)" % len(blanks))
    seen = set()
    for b in blanks:
        bid = b.get("id", "?")
        if bid in seen:
            err(uid, "문항 id 중복: " + bid)
        seen.add(bid)
        if str(b.get("text", "")).count("@@") != 1:
            err(uid, "%s: 빈칸(@@)이 정확히 1개가 아닙니다" % bid)
        check_text(uid, bid + ".answer", b.get("answer"))
        ch = b.get("choices") or []
        if len(ch) != 3:
            err(uid, "%s: 오답 보기가 3개가 아닙니다" % bid)
        if b.get("answer") in ch:
            err(uid, "%s: 오답 보기에 정답이 들어 있습니다" % bid)
        if len(set(ch)) != len(ch):
            err(uid, "%s: 오답 보기가 중복됩니다" % bid)
        check_text(uid, bid + ".sol", b.get("sol"), 5)

    ox = u.get("ox") or []
    if len(ox) < 10:
        err(uid, "OX가 10개 미만입니다(%d)" % len(ox))
    xcount = 0
    for o in ox:
        oid = o.get("id", "?")
        if oid in seen:
            err(uid, "문항 id 중복: " + oid)
        seen.add(oid)
        check_text(uid, oid + ".text", o.get("text"), 5)
        check_text(uid, oid + ".why", o.get("why"), 5)
        if not isinstance(o.get("answer"), bool):
            err(uid, "%s: answer는 true/false여야 합니다" % oid)
        if o.get("answer") is False:
            xcount += 1
            fix = o.get("fix") or {}
            if str(fix.get("text", "")).count("@@") != 1:
                err(uid, "%s: X 문항에 바른 답 빈칸(fix)이 없습니다" % oid)
            check_text(uid, oid + ".fix.answer", fix.get("answer"))
            if len(fix.get("choices") or []) != 3:
                err(uid, "%s: fix 보기가 3개가 아닙니다" % oid)
            if fix.get("answer") in (fix.get("choices") or []):
                err(uid, "%s: fix 오답 보기에 정답이 있습니다" % oid)
    if xcount < 4:
        err(uid, "X 문항이 4개 미만입니다(%d)" % xcount)

    mc = u.get("mc") or []
    if len(mc) < 6:
        err(uid, "5지선다가 6개 미만입니다(%d)" % len(mc))
    for m in mc:
        mid = m.get("id", "?")
        if mid in seen:
            err(uid, "문항 id 중복: " + mid)
        seen.add(mid)
        check_text(uid, mid + ".stem", m.get("stem"), 10)
        if len(m.get("choices") or []) != 5:
            err(uid, "%s: 보기가 5개가 아닙니다" % mid)
        if len(set(m.get("choices") or [])) != 5:
            err(uid, "%s: 보기가 중복됩니다" % mid)
        if not isinstance(m.get("answerIndex"), int) or not (0 <= m["answerIndex"] < 5):
            err(uid, "%s: answerIndex가 잘못됐습니다" % mid)
        if "splitNeg" in m and not isinstance(m.get("splitNeg"), bool):
            err(uid, "%s: splitNeg는 true/false여야 합니다" % mid)
        if not m.get("splitNeg") and SPLIT_CUE_RE.search(str(m.get("stem") or "")):
            warnings.append("%s: 부정형 부문 후보 — 1차 쪼개기 O/X 방향을 확인하세요 (%s)" % (mid, m.get("stem")))
        check_text(uid, mid + ".sol", m.get("sol"), 10)
        check_text(uid, mid + ".tip", m.get("tip"), 3)
        for hk in ("hint1", "hint2"):
            hh = m.get(hk) or {}
            check_text(uid, "%s.%s.q" % (mid, hk), hh.get("q"), 5)
            if len(hh.get("options") or []) != 2:
                err(uid, "%s.%s: 보기가 2개가 아닙니다" % (mid, hk))
            if not isinstance(hh.get("answer"), int) or not (0 <= hh["answer"] < 2):
                err(uid, "%s.%s: answer가 잘못됐습니다" % (mid, hk))
        w = m.get("whatIf") or {}
        if len(w.get("options") or []) not in (3, 4):
            err(uid, "%s.whatIf: 보기가 3~4개가 아닙니다" % mid)
        if not isinstance(w.get("answer"), int) or not (0 <= w["answer"] < len(w.get("options") or [])):
            err(uid, "%s.whatIf: answer가 잘못됐습니다" % mid)
        tw = m.get("twin") or {}
        check_text(uid, mid + ".twin.stem", tw.get("stem"), 5)
        if len(tw.get("choices") or []) not in (4, 5):
            err(uid, "%s.twin: 보기가 4~5개가 아닙니다" % mid)
        if not isinstance(tw.get("answerIndex"), int) or not (0 <= tw["answerIndex"] < len(tw.get("choices") or [])):
            err(uid, "%s.twin: answerIndex가 잘못됐습니다" % mid)
        check_text(uid, mid + ".twin.sol", tw.get("sol"), 5)
        oxs = m.get("oxSet") or []
        if not (5 <= len(oxs) <= 6):
            err(uid, "%s.oxSet은 5~6개여야 합니다(%d)" % (mid, len(oxs)))
        for o in oxs:
            if not isinstance(o.get("answer"), bool):
                err(uid, "%s.oxSet: answer는 true/false" % mid)

    essays = u.get("essay") or []
    if len(essays) < 2:
        err(uid, "서술형이 2개 미만입니다(%d)" % len(essays))
    for e in essays:
        eid = e.get("id", "?")
        if eid in seen:
            err(uid, "문항 id 중복: " + eid)
        seen.add(eid)
        check_text(uid, eid + ".prompt", e.get("prompt"), 10)
        if not e.get("conditions"):
            err(uid, "%s: 조건이 없습니다" % eid)
        kw = e.get("keywords") or []
        if len(kw) < 2:
            err(uid, "%s: 필수 키워드가 2개 미만입니다" % eid)
        for k in kw:
            check_text(uid, "%s.keyword" % eid, k.get("k"))
        check_text(uid, eid + ".model", e.get("model"), 20)

    pairs = u.get("pairs") or []
    if len(pairs) < 8:
        err(uid, "짝맞추기 쌍이 8개 미만입니다(%d)" % len(pairs))
    for p in pairs:
        check_text(uid, "pair.a", p.get("a"))
        check_text(uid, "pair.b", p.get("b"))

    memo = u.get("memorize") or []
    if len(memo) < 8:
        err(uid, "암기 퀴즈가 8개 미만입니다(%d)" % len(memo))
    for m in memo:
        for k in ("q", "a", "tip"):
            check_text(uid, "memorize." + k, m.get(k))


CURRICULUM = """window.KOR_CURRICULUM = [
  {step: 1, grade: '초1~2', title: '읽기 유창성과 기초 어휘', desc: '끊어 읽기, 기초 어휘·속담, 그림 한자, 중심 낱말 찾기'},
  {step: 2, grade: '초3~4', title: '맞춤법·어휘 습관', desc: '되/돼·안/않, 교과서 한자어 짝꿍, 속담, 문장 부호와 띄어쓰기'},
  {step: 3, grade: '초5~6', title: '문해력 뼈대', desc: '중심 문장·근거 문장 터치, 접속어, 사실과 의견, 3줄 요약'},
  {step: 4, grade: '중1~3', title: '내신 문법·문학 (표준 5단계)', desc: '지문·개념 1차 → 빈칸 2차 → OX 3차 → 5지선다 4차 → 서술형 5차 + 게임 6종'},
  {step: 5, grade: '고1~3', title: '고전 어휘·비문학 실전', desc: '고전시가·소설 어휘, 한자성어, 음운 변동·중세국어, 선지 함정, 👑 국어 끝판왕'}
];
"""


def clean_quotes(v):
    """빈칸 정답·보기의 따옴표를 걷어 낸다 — 학생이 -지 를 직접 입력할 때 타이핑이 어긋나지 않게."""
    if isinstance(v, str):
        return v.replace("‘", "").replace("’", "").replace("“", "").replace("”", "")
    return v


def main():
    for u in UNITS:
        for b in u.get("blanks", []):
            b["answer"] = clean_quotes(b["answer"])
            b["choices"] = [clean_quotes(c) for c in b.get("choices", [])]
            b["accept"] = [clean_quotes(a) for a in b.get("accept", [])]
        for o in u.get("ox", []):
            f = o.get("fix")
            if f:
                f["answer"] = clean_quotes(f["answer"])
                f["choices"] = [clean_quotes(c) for c in f.get("choices", [])]
                f["accept"] = [clean_quotes(a) for a in f.get("accept", [])]
    for u in UNITS:
        for m in u.get("mc", []):
            if not m.get("recall"):
                h2 = m.get("hint2") or {}
                if h2.get("q"):
                    m["recall"] = {"q": "방금 풀이의 출발점 — " + h2["q"], "options": h2.get("options", []),
                                   "answer": h2.get("answer", 0), "why": m.get("tip", "")}

    ids = set()
    for u in UNITS:
        if u["id"] in ids:
            err(u["id"], "단원 id 중복")
        ids.add(u["id"])
        validate_unit(u)

    if errors:
        print("검사 실패 %d건:" % len(errors))
        for e in errors:
            print("  - " + e)
        return 1

    os.makedirs(os.path.join(APP, "data"), exist_ok=True)
    path = os.path.join(APP, "data", "content_kor.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write("/* 자동 생성 파일 — tools/content_ele.py · content_mid.py · content_hig.py 를 고치고 build_content.py 를 다시 실행하세요. */\n")
        f.write("window.KOR_UNITS = window.KOR_UNITS || {};\n")
        for u in UNITS:
            f.write("window.KOR_UNITS[%s] = " % json.dumps(u["id"]))
            f.write(json.dumps(u, ensure_ascii=False, separators=(",", ":")))
            f.write(";\n")
    print("wrote", path, len(UNITS), "units", os.path.getsize(path), "bytes")

    by_subject = {"ele": [], "mid": [], "hig": []}
    for u in UNITS:
        by_subject[u["subject"]].append(u)
    subjects = []
    for s in SUBJECTS:
        s2 = dict(s)
        s2["units"] = [u["id"] for u in by_subject[s["id"]]]
        subjects.append(s2)
    path = os.path.join(APP, "data", "subjects.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write("/* 자동 생성 파일 — build_content.py */\n")
        f.write("window.KOR_SUBJECTS = %s;\n" % json.dumps(subjects, ensure_ascii=False))
        f.write("window.KOR_CAUSES = %s;\n" % json.dumps(C.CAUSES, ensure_ascii=False))
        f.write(CURRICULUM)
    print("wrote", path, os.path.getsize(path), "bytes")
    if warnings:
        print("\n확인 권장 %d건(오류 아님):" % len(warnings))
        for w in warnings:
            print("  - " + w)
    print("\n검사 통과: %d개 단원, %d개 문항" % (
        len(UNITS),
        sum(len(u["blanks"]) + len(u["ox"]) + len(u["mc"]) * 2 + len(u["essay"]) for u in UNITS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

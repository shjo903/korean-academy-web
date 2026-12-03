# -*- coding: utf-8 -*-
"""국어끝판왕 콘텐츠를 만드는 작은 생성 도우미.

각 과목 파일(content_sci.py 등)은 이 도우미로 문항 dict를 만들고,
build_content.py 가 전체를 검사해 data/*.js 로 내보낸다.
"""
import re

# 4차 1차 쪼개기에서 '부정형 발문'을 가려내는 규칙.
# 부정형("옳지 않은 것은?" 등)은 정답 선지가 곧 '틀린 설명'이라 O/X 판정이 긍정형과 뒤집힌다.
SPLIT_NEG_RE = re.compile(
    r"(?:옳지|적절하지|바르지|맞지|알맞지|올바르지)\s*않은\s*(?:것|선지|보기|설명|내용|사례|진술|말)"
    r"|(?:틀린|잘못된|잘못\s*설명한|거짓인)\s*(?:것|선지|보기|설명|내용|사례|진술|말)"
    r"|(?:아닌|아니한)\s*(?:것|선지|보기|설명|내용|사례|진술|말)"
    r"|거리가\s*먼\s*(?:것|선지|보기|설명|내용|사례|진술|말)"
    r"|(?:관련이|관계가)\s*없는\s*(?:것|선지|보기|설명|내용|사례|진술|말)"
    r"|무관한\s*(?:것|선지|보기|설명|내용|사례|진술|말)"
    r"|(?:보기|여기기|생각하기)\s*어려운\s*(?:것|선지|보기|설명|내용|사례|진술|말)"
    r"|(?:해당하지|속하지)\s*않는\s*(?:것|선지|보기|설명|내용|사례|진술|말)"
)


def split_negative(stem):
    """발문이 '틀린 것/아닌 것'을 묻는 부정형이면 True."""
    return bool(SPLIT_NEG_RE.search(str(stem or "")))


CAUSES = [
    {"id": "concept", "label": "개념이 헷갈렸어요", "hint": "용어의 뜻을 다시 확인해요"},
    {"id": "condition", "label": "조건·자료를 잘못 읽었어요", "hint": "‘무엇이 같고 무엇이 다른가’를 먼저 봐요"},
    {"id": "term", "label": "어휘·한자어를 몰랐어요", "hint": "핵심 단어의 뜻을 풀어 봐요"},
    {"id": "careless", "label": "문제를 급히 읽었어요", "hint": "묻는 것을 동그라미 쳐요"},
]


def BL(i, text, answer, choices, sol, tip="", accept=None):
    """2차 빈칸 한 문항. text 안의 @@ 하나가 빈칸."""
    return {
        "id": i, "text": text, "answer": answer, "choices": choices,
        "sol": sol, "tip": tip, "accept": accept or [],
    }


def OX(i, text, answer, why, fix=None):
    """3차 선지 쪼개기. answer=False(X)면 fix(바른 답 빈칸)가 반드시 따라온다."""
    return {"id": i, "text": text, "answer": bool(answer), "why": why, "fix": fix}


def FIX(text, answer, choices, sol, tip="", accept=None):
    return {"text": text, "answer": answer, "choices": choices, "sol": sol, "tip": tip, "accept": accept or []}


def HINT(q, options, answer):
    return {"q": q, "options": options, "answer": answer}


def MC(i, stem, choices, ans, sol, tip, h1, h2, whatif, twin, oxset, level="중", option_why=None, split_neg=None):
    """4차 5지선다.
    whatif = (질문, [보기4], 정답, 해설)  — 경우를 바꿔 되묻는 2차 질문
    twin   = (발문, [보기5], 정답, 해설)  — 4차 쌍둥이 문제
    oxset  = [(문장, O/X, 해설), ... 5~6개] — 오답 직후 관련 OX
    split_neg = True/False 로 1차 쪼개기 정오 방향을 직접 지정(기본은 발문에서 자동 판별)
    """
    item = {
        "id": i, "stem": stem, "choices": choices, "answerIndex": ans,
        "level": level, "sol": sol, "tip": tip,
        "hint1": h1, "hint2": h2,
        "whatIf": {"q": whatif[0], "options": whatif[1], "answer": whatif[2], "why": whatif[3]},
        "twin": {"stem": twin[0], "choices": twin[1], "answerIndex": twin[2], "sol": twin[3]},
        "oxSet": [{"text": t, "answer": bool(a), "why": w} for (t, a, w) in oxset],
        "optionWhy": option_why or {},
    }
    neg = split_negative(stem) if split_neg is None else bool(split_neg)
    if neg:
        item["splitNeg"] = True
    return item


def ESSAY(i, prompt, conditions, keywords, model, min_length=30):
    """keywords = [(필수 키워드, [동의어...]), ...]"""
    return {
        "id": i, "prompt": prompt, "conditions": conditions,
        "keywords": [{"k": k, "aliases": a} for (k, a) in keywords],
        "model": model, "minLength": min_length,
    }


def CONCEPT(h, body, terms=None, tip="", strokes=None, evidence=None):
    """terms = [(용어, 한자, 한 줄 풀이), ...]
    evidence = EVID(...) — 지문 속 ‘정답 근거 문장’을 직접 터치하는 확인 문제(선택)."""
    c = {
        "h": h, "b": body,
        "terms": [{"t": t, "hanja": hj, "mean": m} for (t, hj, m) in (terms or [])],
        "tip": tip, "strokes": strokes or [],
    }
    if evidence:
        c["evidence"] = evidence
    return c


def EVID(ask, passage, answer, why, trap=None):
    """근거 문장 터치 — passage 속 문장 중 정답 근거 하나를 손가락으로 고른다.
    trap = {오답 문장 번호: '왜 근거가 아닌지 1줄'} — 틀리면 고른 문장과 정답 문장을 1:1로 비교한다."""
    return {"ask": ask, "passage": list(passage), "answer": int(answer), "why": why,
            "trap": {str(k): v for k, v in (trap or {}).items()}}


def UNIT(uid, subject, no, title, grade, publisher, label, summary, goal,
         hook, concepts, compare, video, blanks, ox, mc, essay, pairs, memorize,
         timeline=None, keys=None):
    return {
        "id": uid, "subject": subject, "no": no, "title": title,
        "grade": grade, "publisher": publisher, "label": label,
        "summary": summary, "goal": goal,
        "hook": hook, "concepts": concepts, "compare": compare, "video": video,
        "blanks": blanks, "ox": ox, "mc": mc, "essay": essay,
        "pairs": pairs, "memorize": memorize,
        "timeline": timeline or [], "keys": keys or [],
    }


def HOOK(q, answer, why, counter, options=None):
    """단원 진입 1문항 — 과학은 대표 오개념, 사회·역사는 그 시대 딜레마."""
    return {"q": q, "answer": bool(answer), "why": why, "counter": counter,
            "options": options or ["O", "X"]}


def PAIRS(items):
    return [{"a": a, "b": b} for (a, b) in items]


def MEMO(items):
    return [{"q": q, "a": a, "tip": t} for (q, a, t) in items]


def TIMELINE(items):
    return [{"year": y, "event": e} for (y, e) in items]

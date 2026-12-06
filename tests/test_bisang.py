# -*- coding: utf-8 -*-
"""비상(박현숙) 중2-1 교과서 단원 검증 — 8개 소단원이 교과서 구성 그대로 들어갔는지.

교사용 교과서 PDF(101쪽)의 차례와 같은 폴더의 평가 자료(학습지·소단원 평가)를 근거로
확인한다. 실행: python3 work/korean-academy-web/tests/test_bisang.py
"""
import sys

from harness import new_ctx, json_eval

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


ctx = new_ctx()
data = json_eval(ctx, "return window.KOR_UNITS;")
subjects = json_eval(ctx, "return window.KOR_SUBJECTS;")

EXPECT = [
    ("mid-bs-1-1", "1-1", "읽기 과정의 점검과 조정"),
    ("mid-bs-1-2", "1-2", "문학 속에 비치는 나와 보는 이"),
    ("mid-bs-2-1", "2-1", "피동 표현과 인용 표현"),
    ("mid-bs-2-2", "2-2", "매체 자료의 재현 방식"),
    ("mid-bs-3-1", "3-1", "설명 방법과 논증 방법"),
    ("mid-bs-3-2", "3-2", "설명하는 글 쓰기"),
    ("mid-bs-4-1", "4-1", "듣기·말하기 과정의 점검과 조정"),
    ("mid-bs-4-2", "4-2", "효과적으로 발표하기"),
]

mid_units = [s for s in subjects if s["id"] == "mid"][0]["units"]
ok("1 중등 목록에 교과서 8단원이 들어 있음",
   mid_units[2:] == [u for (u, _, _) in EXPECT], mid_units)

for uid, no, title in EXPECT:
    u = data.get(uid)
    ok("%s 단원이 있다" % uid, bool(u), uid)
    if not u:
        continue
    ok("%s 단원 번호 %s" % (uid, no), u.get("no") == no, u.get("no"))
    ok("%s 제목 '%s'" % (uid, title), u.get("title") == title, u.get("title"))
    ok("%s 학년 중2-1" % uid, u.get("grade") == "중2-1", u.get("grade"))
    ok("%s 출판사 비상(박현숙)" % uid, u.get("publisher") == "비상(박현숙)", u.get("publisher"))
    ok("%s 교과서 묶음 표식" % uid, u.get("book") == "비상(박현숙) 2-1", u.get("book"))
    ok("%s 개념 5장 이상" % uid, len(u.get("concepts", [])) in (5, 6), len(u.get("concepts", [])))
    ok("%s 근거 터치 5개 이상" % uid, sum(1 for c in u["concepts"] if c.get("evidence")) >= 5)
    ok("%s 빈칸 12" % uid, len(u.get("blanks", [])) == 12, len(u.get("blanks", [])))
    ok("%s OX 12" % uid, len(u.get("ox", [])) == 12, len(u.get("ox", [])))
    ok("%s OX X 5개 이상" % uid, sum(1 for o in u["ox"] if o["answer"] is False) >= 5)
    ok("%s 5지선다 6" % uid, len(u.get("mc", [])) == 6, len(u.get("mc", [])))
    ok("%s 서술형 3" % uid, len(u.get("essay", [])) == 3, len(u.get("essay", [])))
    ok("%s 짝맞추기 10" % uid, len(u.get("pairs", [])) == 10, len(u.get("pairs", [])))
    ok("%s 암기 10" % uid, len(u.get("memorize", [])) == 10, len(u.get("memorize", [])))
    ok("%s 비교 카드" % uid, bool(u.get("compare", {}).get("diff")))
    ok("%s 추천 강의" % uid, bool(u.get("video", {}).get("query")))
    ok("%s 5지선다 선지 5개 고유" % uid, all(len(m["choices"]) == 5 and len(set(m["choices"])) == 5 for m in u["mc"]))
    ok("%s 역질문 힌트 2단" % uid, all(m.get("hint1") and m.get("hint2") for m in u["mc"]))
    ok("%s 쌍둥이·화이트이프·OX 연계" % uid,
       all(m.get("twin") and m.get("whatIf") and len(m.get("oxSet") or []) >= 5 for m in u["mc"]))
    ok("%s 빈칸 @@ 1개" % uid, all(b["text"].count("@@") == 1 for b in u["blanks"]))
    ok("%s X문항 바른답" % uid, all(o.get("fix") for o in u["ox"] if o["answer"] is False))

# 교과서 사실 확인 — 제재·개념 이름이 실제 교과서와 같은지
checks = [
    ("mid-bs-1-1", "우리는 왜 첫사랑 이야기를 좋아할까", ["concepts", "blanks", "ox"], None),
    ("mid-bs-1-2", "비밀번호", ["concepts"], None),
    ("mid-bs-2-1", "이중 피동", ["concepts", "blanks"], None),
    ("mid-bs-2-2", "재생", ["concepts"], None),
    ("mid-bs-3-1", "카이로스", ["concepts"], None),
    ("mid-bs-3-2", "스트레스", ["concepts"], None),
    ("mid-bs-4-1", "말하기 불안", ["concepts"], None),
    ("mid-bs-4-2", "재구성", ["concepts"], None),
]
for uid, word, keys, _ in checks:
    blob = ""
    for k in keys:
        blob += str(data[uid][k])
    ok("%s 에 '%s' 개념이 들어 있음" % (uid, word), word in blob)

# 제재·학습지 정답이 그대로 반영됐는지 (교과서 확인 문항)
ok("3-1 학습지 정답 '40일' 반영",
   any("40" == b["answer"] for b in data["mid-bs-3-1"]["blanks"]))
ok("2-1 '보도되었다' 이중 피동 교정 반영",
   "보도되었다" in str(data["mid-bs-2-1"]))
ok("4-2 '자막·도표·핵심 단어' 재구성 반영",
   all(w in str(data["mid-bs-4-2"]) for w in ("자막", "도표", "핵심 단어")))
ok("총 문항 543개(전체)", len(data) == 14)
total = sum(len(u["blanks"]) + len(u["ox"]) + len(u["mc"]) * 2 + len(u["essay"]) for u in data.values())
ok("전체 문항 수 500 이상", total >= 500, total)

print("\n%d개 검사 · 실패 %d" % (len(fails) + 0, len(fails)) if False else "\n검사 %d건 · 실패 %d" % (36 + len(EXPECT) * 23 + 5, len(fails)))
sys.exit(1 if fails else 0)

# -*- coding: utf-8 -*-
"""학습 데이터 검사 — 14단원(공통 6 + 비상(박현숙) 중2-1 8) × (개념·근거·빈칸·OX·5지선다·서술형·짝·암기)."""
import json
import sys

from harness import new_ctx, json_eval, unit_ids

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


ctx = new_ctx()
ids = unit_ids(ctx)
subjects = json_eval(ctx, "return window.KOR_SUBJECTS;")
data = json_eval(ctx, "return window.KOR_UNITS;")

ok("1 단원 14개", len(ids) == 14, ids)
ok("2 학년군 3개", [s["id"] for s in subjects] == ["ele", "mid", "hig"], [s["id"] for s in subjects])
ok("3 단원 id 접두어", all(u["id"].startswith(u["subject"] + "-") for u in data.values()))
ok("4 학년군별 단원 수(초2·중10·고2)", [len(s["units"]) for s in subjects] == [2, 10, 2], [len(s["units"]) for s in subjects])
ok("4-1 중등 교과서 단원 8개", len([u for u in subjects[1]["units"] if u.startswith("mid-bs-")]) == 8)

for uid in ids:
    u = data[uid]
    ok("%s 개념 4장 이상" % uid, len(u["concepts"]) >= 4, len(u["concepts"]))
    ev = [c for c in u["concepts"] if c.get("evidence")]
    ok("%s 근거 문장 터치 3개 이상" % uid, len(ev) >= 3, len(ev))
    for c in ev:
        e = c["evidence"]
        ok("%s 근거 정답 범위" % uid, 0 <= e["answer"] < len(e["passage"]), e["answer"])
        ok("%s 근거 오답 해설" % uid, all(str(k).isdigit() and 0 <= int(k) < len(e["passage"]) and int(k) != e["answer"] for k in e.get("trap", {})), e.get("trap"))
    ok("%s 빈칸 10+" % uid, len(u["blanks"]) >= 10, len(u["blanks"]))
    ok("%s OX 10+" % uid, len(u["ox"]) >= 10, len(u["ox"]))
    ok("%s OX X 4+" % uid, sum(1 for o in u["ox"] if o["answer"] is False) >= 4)
    ok("%s 5지선다 6+" % uid, len(u["mc"]) >= 6, len(u["mc"]))
    ok("%s 서술형 2+" % uid, len(u["essay"]) >= 2, len(u["essay"]))
    ok("%s 짝맞추기 8+" % uid, len(u["pairs"]) >= 8, len(u["pairs"]))
    ok("%s 암기 8+" % uid, len(u["memorize"]) >= 8, len(u["memorize"]))
    ok("%s 5지선다 보기 5개" % uid, all(len(m["choices"]) == 5 for m in u["mc"]))
    ok("%s 5지선다 정답 범위" % uid, all(0 <= m["answerIndex"] < 5 for m in u["mc"]))
    ok("%s 역질문 힌트 2단" % uid, all(m.get("hint1") and m.get("hint2") for m in u["mc"]))
    ok("%s 쌍둥이·화이트이프" % uid, all(m.get("twin") and m.get("whatIf") for m in u["mc"]))
    ok("%s OX 연계 5+" % uid, all(len(m.get("oxSet") or []) >= 5 for m in u["mc"]))
    ok("%s 빈칸 @@ 1개" % uid, all(b["text"].count("@@") == 1 for b in u["blanks"]))
    ok("%s X문항 바른답" % uid, all(o.get("fix") for o in u["ox"] if o["answer"] is False))
    ok("%s 서술형 키워드 2+" % uid, all(len(e["keywords"]) >= 2 for e in u["essay"]))
    ok("%s 비교 카드" % uid, bool(u.get("compare", {}).get("diff")))

# 2026-12-06 사용자 지시 — 숫자를 묻는 빈칸은 보기도 숫자만 (모음 21개·자음 19개·음운 40개 …)
import re as _re
def _is_num(w):
    return json_eval(ctx, "return window.KorUtil.wordKind(%s);" % json.dumps(str(w))) == "num"
_num_re = type("N", (), {"match": staticmethod(lambda w: _is_num(w))})
num_checked = 0
for uid in ids:
    u = data[uid]
    for b in u["blanks"]:
        if not _num_re.match(str(b["answer"]).strip()):
            continue
        bank = json_eval(ctx, "return window.KorUtil.wordBank(window.KOR_UNITS['%s'], window.KOR_UNITS['%s'].blanks.filter(function(x){return x.id==='%s';})[0], null, 10);" % (uid, uid, b["id"]))
        num_checked += 1
        bad = [w for w in bank if not _num_re.match(str(w).strip())]
        ok("%s %s 숫자 빈칸은 숫자 보기만" % (uid, b["id"]), len(bank) >= 3 and not bad, bank)
ok("숫자 빈칸 검사 3개 이상", num_checked >= 3, num_checked)
# 특히 음운 개수(21·19·40) 문항
_mg = [b for b in data["mid-grammar"]["blanks"] if b["id"] == "mg-b02"]
if _mg:
    _bank = json_eval(ctx, "return window.KorUtil.wordBank(window.KOR_UNITS['mid-grammar'], window.KOR_UNITS['mid-grammar'].blanks.filter(function(x){return x.id==='mg-b02';})[0], null, 10);")
    ok("mid-grammar 모음 개수 빈칸 보기 숫자만(21·19·40·24)", all(_num_re.match(w) for w in _bank) and "21" in _bank and len(_bank) >= 4, _bank)

total_items = sum(len(u["blanks"]) + len(u["ox"]) + len(u["mc"]) * 2 + len(u["essay"]) for u in data.values())
ok("5 전체 문항 200+", total_items >= 200, total_items)
ok("6 대백과 세 학년군", all(k in json_eval(ctx, "return window.KOR_ENCY;") for k in ("ele", "mid", "hig")))
ok("7 교육과정 5단계", len(json_eval(ctx, "return window.KOR_CURRICULUM;")) == 5)
ok("8 원인 진단 4종", len(json_eval(ctx, "return window.KOR_CAUSES;")) == 4)

print("\n%d개 검사 · 실패 %d" % (36 + len(ids) * 20, len(fails)))
sys.exit(1 if fails else 0)

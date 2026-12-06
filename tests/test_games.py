# -*- coding: utf-8 -*-
"""게임 6종 · 👑 국어 끝판왕(1,000점 정규화) · 단원 랭킹 검사."""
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

# 1. 레지스트리 — 6종 + 게임마다 엔진 생성
reg = json_eval(ctx, r"""
var u=window.KOR_UNITS['ele-vocab'];
return window.KorGames.gamesFor(u);
""")
ok("1 게임 6종 등록", len(reg) == 6, reg)
ok("2 요청된 게임 포함", all(t in reg for t in ("match", "memory", "hangman", "tictactoe")), reg)

for uid in ids:
    r = json_eval(ctx, r"""
    var u=window.KOR_UNITS[%s];
    var out={};
    window.KorGames.registry.forEach(function(m){
      if(window.KorGames.gamesFor(u).indexOf(m.type)<0) return;
      var g=null; try{ g=m.build(u); }catch(e){ g=null; }
      out[m.type]=!!g;
    });
    out.stages=window.KorGames.finaleStages(u,{shuffle:false}).length;
    return out;
    """ % json.dumps(uid))
    built = [k for k, v in r.items() if k != "stages" and v]
    ok("%s 게임 엔진 6개 생성" % uid, len(built) == 6, r)
    ok("%s 끝판왕 스테이지 6" % uid, r["stages"] == 6, r["stages"])

# 3. 끝판왕 1,000점 정규화 — 만점/0점/게이트
sc = json_eval(ctx, r"""
/* 2026-12-04 — 제한시간이 모두 같아져 '남은 시간' 대신 '제한시간 안에 얼마나 많이 풀었나(progress)'로 속도 점수 */
function s(o){ return window.KorGames.stageScore(o); }
return {
 perfect: s({asked:10, correct:10, wrong:0, progress:1, combo:1}),
 zero: s({asked:10, correct:0, wrong:10, progress:0, combo:0}),
 fastWrong: s({asked:10, correct:1, wrong:9, progress:1, combo:0}),
 cap: s({asked:10, correct:10, wrong:0, progress:1.4, combo:1})
};
""")
ok("3 만점 1,000점", sc["perfect"]["total"] == 1000, sc["perfect"])
ok("4 정확도 700·진행량 200·콤보 100", (sc["perfect"]["accuracy"], sc["perfect"]["speed"], sc["perfect"]["combo"]) == (700, 200, 100), sc["perfect"])
ok("5 0점", sc["zero"]["total"] == 0, sc["zero"])
ok("6 정확도 60% 미만이면 진행 보너스 비례 축소", sc["fastWrong"]["speed"] <= 40, sc["fastWrong"])
ok("7 1,000점 상한(진행량이 넘쳐도)", sc["cap"]["total"] == 1000, sc["cap"])

# 4. 게임 → 점수 요약
res = json_eval(ctx, r"""
var u=window.KOR_UNITS['mid-grammar'];
var out=[];
window.KorGames.finaleStages(u,{shuffle:false}).forEach(function(t){
  var meta=window.KorGames.metaOf(t); var g=null;
  window.KorGames.registry.forEach(function(m){ if(m.type===t) g=m.build(u); });
  if(!g){ out.push({type:t, missing:true}); return; }
  var r=window.KorGames.stageResult(t,g);
  out.push({type:t, total:r.total, name:r.name, cleared:r.cleared});
});
return out;
""")
ok("8 6스테이지 모두 점수 계산", len(res) == 6 and not any(x.get("missing") for x in res), res)
ok("9 점수 0~1000", all(0 <= x["total"] <= 1000 for x in res), res)
ok("10 게임 이름 한국어", all(x.get("name") for x in res), res)

# 5. 랭킹 저장·조회
rank = json_eval(ctx, r"""
var G=window.KorGames;
G.rankSave('mid-grammar', {sid:'st-test', name:'테스트', total: 5432, stages: 6, at: '2026-12-03T10:00:00Z'});
G.rankSave('mid-grammar', {sid:'st-test', name:'테스트', total: 6120, stages: 6, at: '2026-12-03T11:00:00Z'});
return {top: G.rankTop('mid-grammar'), mine: G.rankMine('mid-grammar','st-test')};
""")
ok("11 랭킹 TOP 저장", bool(rank["top"]), rank["top"])
ok("12 내 최고 기록 유지", rank["mine"] and rank["mine"]["total"] == 6120, rank["mine"])

# 6. 게임 카드 메타 — 한 색 톤 이름과 아이콘
meta = json_eval(ctx, r"""
var out=[]; window.KorGames.gamesFor(window.KOR_UNITS['ele-vocab']).forEach(function(t){ var m=window.KorGames.metaOf(t); out.push({t:m.type, n:m.name, ico:m.ico, tone:m.tone}); });
return out;
""")
ok("13 6게임 메타", len(meta) == 6, meta)
ok("14 코카 간식·틱택토 이름", any("간식" in m["n"] for m in meta) and any("틱택토" in m["n"] for m in meta), meta)

print("\n실패 %d" % len(fails))
sys.exit(1 if fails else 0)

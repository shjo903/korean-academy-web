# -*- coding: utf-8 -*-
"""학습 엔진 검사 — 6단원을 정답으로 끝까지 걸어 100% 리포트가 나오는지."""
import json
import sys

from harness import new_ctx, json_eval, unit_ids

fails = []


def ok(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (("  — " + str(extra)) if extra and not cond else ""))
    if not cond:
        fails.append(name)


ctx = new_ctx()
ctx.eval(r"""
function walk(uid){
  var u=window.KOR_UNITS[uid], e=window.KorLesson(u), n=0, bad='';
  while(n++<500){
    var c=e.current(); if(!c || c.stage==='done') break;
    var r=null;
    if(c.stage==='hook'){ if(e.S().hook.answered){ e.next(); continue; } r=e.answerHook(u.hook.answer); if(!r.ok) bad='hook'; e.next(); }
    else if(c.stage==='concept'){ e.markConceptSeen(); e.nextConcept(); }
    else if(c.stage==='blank'){ r=e.answerBlank(c.item.answer); if(!r.ok) bad='blank:'+c.item.id; e.next(); }
    else if(c.stage==='ox'){ r=e.answerOx(c.item.answer); if(!r.ok) bad='ox:'+c.item.id;
      if(!bad && c.item.answer===false){ var f=e.answerFix(c.item.fix.answer); if(!f.ok) bad='fix:'+c.item.id; } e.next(); }
    else if(c.stage==='mc'){ r=e.answerMc(c.item.answerIndex); if(!r.ok) bad='mc:'+c.item.id; e.next(); }
    else if(c.stage==='essay'){ r=e.answerEssay(c.item.model); if(!r.ok) bad='essay:'+c.item.id; e.next(); }
    else e.next();
    if(bad) break;
  }
  var rep=e.report();
  return {bad:bad, stage:e.stage(), accuracy:rep.accuracy, blank:rep.blank, ox:rep.ox, mc:rep.mc, essay:rep.essay, pct:e.progress().pct};
}
""")

ids = unit_ids(ctx)
for uid in ids:
    r = json_eval(ctx, "return walk(%s);" % json.dumps(uid))
    ok("%s 정답 걸음 실패 없음" % uid, r["bad"] == "", r["bad"])
    ok("%s 최종 단계 done" % uid, r["stage"] == "done", r["stage"])
    ok("%s 정확도 100" % uid, r["accuracy"] == 100, r["accuracy"])
    ok("%s 서술형 통과" % uid, (r["essay"] or {}).get("passed", 0) >= 2, r["essay"])
    ok("%s 진행률 70퍼센트 이상" % uid, r["pct"] >= 70, r["pct"])

# 오답 처리 — 빈칸에 틀린 답을 넣으면 ok=false 이고 정답을 알려 준다
r = json_eval(ctx, r"""
var u=window.KOR_UNITS['ele-vocab'], e=window.KorLesson(u);
e.answerHook(u.hook.answer); e.next();
while(e.current().stage!=='blank'){ if(e.current().stage==='concept'){ e.markConceptSeen(); e.nextConcept(); } else e.next(); }
var it=e.current().item; var res=e.answerBlank('절대없는오답');
return {ok:res.ok, answer:(res.feedback||{}).answer||'', why:(res.feedback||{}).why||''};
""")
ok("오답 빈칸은 ok=false", r["ok"] is False)
ok("오답 빈칸에 정답 제시", bool(r["answer"]), r)

# 개념 건너뛰기·시간초과 API가 데이터에서 예외 없이 돈다
r = json_eval(ctx, r"""
var u=window.KOR_UNITS['hig-reading'], e=window.KorLesson(u); var n=0;
while(n++<500){ var c=e.current(); if(!c||c.stage==='done') break;
  if(c.stage==='concept'){ e.markConceptSeen(); e.nextConcept(); }
  else if(c.stage==='hook'){ e.answerHook(!u.hook.answer); e.next(); }
  else if(c.stage==='blank'){ e.timeout(); e.answerBlank(c.item.answer); e.next(); }
  else if(c.stage==='ox'){ e.timeout(); e.answerOx(c.item.answer); if(c.item.answer===false) e.answerFix(c.item.fix.answer); e.next(); }
  else if(c.stage==='mc'){ e.answerMc(0); e.next(); }
  else if(c.stage==='essay'){ e.timeout(); e.next(); }
  else e.next();
}
return {stage:e.stage(), wrong:e.report().wrong};
""")
ok("시간초과·오답이 오답으로 집계됨", r["wrong"] > 0, r)

print("\n실패 %d" % len(fails))
sys.exit(1 if fails else 0)

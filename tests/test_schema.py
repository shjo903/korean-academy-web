# -*- coding: utf-8 -*-
"""공용 DB 연동 점검 — 수학 앱과 같은 프로젝트/함수/키 분리 규칙을 쓰는지."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
ROOT = os.path.join(os.path.dirname(APP), "academy-web")

errors = []


def check(name, cond, detail=""):
    if not cond:
        errors.append("%s %s" % (name, detail))


tamsa_cfg = open(os.path.join(APP, "config.js"), encoding="utf-8").read()
math_cfg = open(os.path.join(ROOT, "config.js"), encoding="utf-8").read()
schema = open(os.path.join(ROOT, "supabase-schema.sql"), encoding="utf-8").read()
store = open(os.path.join(APP, "js", "store.js"), encoding="utf-8").read()

# 1. 같은 Supabase 프로젝트
u1 = re.search(r"SUPABASE_URL:\s*'([^']+)'", tamsa_cfg).group(1)
u2 = re.search(r"SUPABASE_URL:\s*'([^']+)'", math_cfg).group(1)
check("8-1 같은 Supabase URL", u1 == u2, u1 + " != " + u2)
check("8-2 프로젝트 ojkzilteoayhnznptskt", "ojkzilteoayhnznptskt" in u1, u1)
k1 = re.search(r"SUPABASE_ANON_KEY:\s*'([^']+)'", tamsa_cfg).group(1)
k2 = re.search(r"SUPABASE_ANON_KEY:\s*'([^']+)'", math_cfg).group(1)
check("8-3 같은 anon 키", k1 == k2, "key differs")
check("8-4 anon 키 형식", k1.count(".") == 2 and len(k1) > 100, len(k1))

# 2. 필요한 RPC가 서버 스키마에 존재
for fn in ["student_login", "staff_login", "start_run", "finish_run", "submit_attempt",
           "student_attempts", "student_runs", "staff_attempts", "state_get", "state_put",
           "state_all", "staff_state_put", "alerts_push", "alerts_list", "alerts_ack", "app_health",
           "app_post_chat_cards"]:
    check("8-5 RPC 존재 " + fn, ("function public." + fn) in schema, fn)

# 3. 함수 인자 이름이 클라이언트 호출과 일치
calls = set(re.findall(r"rpc\('([a-z_]+)',\s*\{([^}]*)\}", store, re.S))
check("8-6 RPC 호출 발견", len(calls) >= 10, len(calls))
need = {
    "state_get": ["p_kind", "p_key"],
    "state_put": ["p_kind", "p_key", "p_value"],
    "state_all": ["p_prefix", "p_days"],
    "alerts_push": ["p_payload"],
    "alerts_list": ["p_days"],
    "alerts_ack": ["p_ids"],
    "staff_state_put": ["p_student", "p_key", "p_value"],
}
for fn, params in need.items():
    m = re.search(r"create or replace function public\." + fn + r"\((.*?)\)\s*returns", schema, re.S)
    sig = m.group(1) if m else ""
    for p in params:
        check("8-7 %s 인자 %s" % (fn, p), p in sig, sig[:120])

# 4. app_state 키 분리
check("8-8 STATE_PREFIX tamsa:", "STATE_PREFIX: 'tamsa:'" in tamsa_cfg)
check("8-9 pKey 접두어 적용", "function pKey(key)" in store and "STATE_PREFIX + key" in store)
check("8-10 state_get에 pKey 사용", "p_key: pKey(key)" in store)
check("8-11 state_all 접두어(출석 raw 예외)", "pref.indexOf('raw:') === 0 ? pref.slice(4) : STATE_PREFIX + pref" in store)
check("8-12 수학 앱 기본 키와 다름", "'tamsa:'" in store and "stateGet('student', 'settings')" in store)

# 5. 알림 구분
check("8-13 ALERT_APP tamsa", "ALERT_APP: 'tamsa'" in tamsa_cfg)
check("8-14 알림 payload에 app", "data.app = String(cfg.ALERT_APP" in store)

# 6. 과목 course 접두어
check("8-15 COURSE_PREFIXES", "COURSE_PREFIXES: ['sci-', 'soc-', 'his-']" in tamsa_cfg)
subjects = open(os.path.join(APP, "data", "subjects.js"), encoding="utf-8").read()
check("8-16 과학 단원 id", '"sci-' in subjects)
units_js = open(os.path.join(APP, "data", "content_his.js"), encoding="utf-8").read()
check("8-17 역사 단원 id", '"his-prehistory"' in units_js)

# 7. 직접 표 접근 없이 RPC만 사용
js_files = ["js/store.js", "js/student.js", "js/admin.js", "js/lesson.js"]
for f in js_files:
    body = open(os.path.join(APP, f), encoding="utf-8").read()
    check("8-18 %s 표 직접 접근 없음" % f, ".from(" not in body)

# 8. PWA 아이콘·standalone
manifest = open(os.path.join(APP, "manifest.webmanifest"), encoding="utf-8").read()
check("8-19 standalone", '"display": "standalone"' in manifest)
check("8-20 코카 아이콘 192/512", "icon-192.png" in manifest and "icon-512.png" in manifest)
check("8-21 마스코트 파일", os.path.exists(os.path.join(APP, "assets", "mascot-coka.png")))
check("8-21b 코카 누끼(풍선 게임용)", os.path.exists(os.path.join(APP, "assets", "mascot-coka-cut.png")))
for icon in ["icon-192.png", "icon-512.png", "apple-touch-icon.png", "icon-maskable.png", "favicon-64.png"]:
    check("8-22 아이콘 " + icon, os.path.exists(os.path.join(APP, "assets", icon)))

# 9. index/admin 스크립트 순서
index = open(os.path.join(APP, "index.html"), encoding="utf-8").read()
for s in ["js/util.js", "js/store.js", "js/lesson.js", "js/student.js"]:
    check("8-23 index에 " + s, s in index)
admin = open(os.path.join(APP, "admin.html"), encoding="utf-8").read()
check("8-24 admin에 store", "js/store.js" in admin)
check("8-25 admin에 admin.js", "js/admin.js" in admin)

if errors:
    print("=== 공용 DB 연동 : 실패 %d건 ===" % len(errors))
    for e in errors:
        print("  [FAIL] " + e)
    sys.exit(1)
print("=== 공용 DB 연동 : 25개 항목 통과 ===")
for name in ["같은 프로젝트", "RPC 존재/인자", "app_state 키 분리(tamsa:)", "알림 app 표시",
             "course 접두어(sci-/soc-/his-)", "RPC만 사용", "PWA standalone·코카 아이콘"]:
    print("  [PASS] " + name)

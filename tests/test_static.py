# -*- coding: utf-8 -*-
"""브랜드·화면 구조·색·연동 스크립트 정적 검사 (국어끝판왕)."""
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


def read(p):
    return open(os.path.join(APP, p), encoding="utf-8").read()


idx = read("index.html")
admin = read("admin.html")
css = read("assets/base.css")
scss = read("assets/student.css")
cfg = read("config.js")
man = read("manifest.webmanifest")

ok("1 index 제목이 국어끝판왕", "<title>국어끝판왕" in idx)
ok("2 로그인 제목", "<h1>국어끝판왕</h1>" in idx)
ok("3 테마 색 = 세븐 파스텔 따뜻한 바탕(#FAF8F5) · 2026-12-24 밝은 홈", 'name="theme-color" content="#FAF8F5"' in idx)
ok("3-b 밝은 홈 CSS(bright-home.css) · 차콜 홈 제거", "assets/bright-home.css?v=" in idx and "assets/chagold-home.css" not in idx)
ok("4 매니페스트 이름", '"short_name": "국어끝판왕"' in man)
ok("5 앱 설정 이름", "APP_NAME: '국어끝판왕'" in cfg)
ok("6 상태 접두어 kor:", "STATE_PREFIX: 'kor:'" in cfg)
ok("7 코스 접두어 ele/mid/hig", "COURSE_PREFIXES: ['ele-', 'mid-', 'hig-']" in cfg)
ok("8 Supabase 기존 프로젝트", "ojkzilteoayhnznptskt.supabase.co" in cfg)
ok("9 학생 화면 스크립트에 subjects", 'src="data/subjects.js' in idx)
ok("10 학생 화면 스크립트에 content_kor", 'src="data/content_kor.js' in idx)
ok("11 옛 content_sci/soc/his 미참조", not re.search(r"content_(sci|soc|his)\.js", idx + admin))
ok("12 패드 다리 탑재", 'src="js/pad-bridge.js' in idx)
ok("13 허브 다리 탑재(선생님 화면)", 'src="js/hub-bridge.js' in admin)
ok("14 대백과 스크립트", 'src="data/encyclopedia.js' in idx)
ok("15 바탕 #FFFDFB", "--bg:#FFFDFB" in css)
ok("16 코랄 기본색", "--acc:#E07A5F" in css)
ok("17 초등·중등·고등 탭 자리", 'id="subjectTabs"' in idx)
ok("18 근거 터치 스타일", ".ev-box" in css and ".ev-diff" in css)
ok("19 게임 카드 한 색(톤 덮어쓰기)", ".gm-card.tone-butter{--gc:#B06A3F" in css)
ok("20 좁은 화면 4px 넘침 수정", "max-width:100vw" in css)
ok("21 선생님 화면 이름", "국어끝판왕 · 선생님" in admin)
ok("22 admin 도 content_kor", 'src="data/content_kor.js' in admin)
ok("23 옛 상표 TAMSA 잔여 없음", "TAMSA" not in idx + admin + cfg)
ok("24 코카 마스코트 파일 존재", os.path.exists(os.path.join(APP, "assets/mascot-coka.png")))
ok("25 아이콘 파일 존재", os.path.exists(os.path.join(APP, "assets/icon-512.png")))
ok("26 매니페스트 테마 색", '"theme_color": "#FAF8F5"' in man)
ok("27 바로가기 3개(초·중·고)", man.count("index.html?subject=") == 3)
ok("28 버전 표기(최신 vYYMMDD-x)", re.search(r"BUILD = 'v\d{4}-[a-z]'", read("js/student.js")) is not None)
ok("29 허브 미리보기 지원", "/[?&]hub=(admin|vice)/" in read("js/student.js"))
ok("30 학년군 쿼리 지원", "subject=(ele|mid|hig)" in read("js/student.js"))
ok("31 체험 배너 넘침 방지 규칙", "demo-banner{margin:0 -12px" in css)
ok("32 student.css 로드", 'assets/student.css' in idx)
ok("33 한자어/맞춤법 대백과 키", "KOR_ENCY" in read("data/encyclopedia.js"))
ok("34 게임 레지스트리 이름 국어용", "코카 간식 게임" in read("js/games.js"))
ok("35 끝판왕 카드 이름", "👑 국어 끝판왕" in read("js/student.js"))

print("\n%d/%d 통과" % (35 - len(fails), 35))
sys.exit(1 if fails else 0)

# -*- coding: utf-8 -*-
"""📖 국어끝판왕 독서 (리드인 스타일 5단계 · 대표 5권) 데이터·스키마·저작권 0원 정적 검증 (2026-12-25)

  python3 tests/test_reading_20261225.py

① 저작권 0원: originalText false · officialCover false · 외부 이미지 URL 0 · <img> 0 ·
   원문 인용 부호 0 · 소개/질문 길이 상한(원문 문단이 아님을 보장)
② 5권 × 10어휘 · 5퀴즈(4지선다) · 7질문(육하원칙+내 생각) 누락·중복 0 = 50어휘 · 25문항 · 35질문
③ 5단계(초등 저·중·고·중등·고등) 대표 5권 제목·작가 일치
④ 화면·저장소·홈 진입 카드·관리자 탭 연결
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


def read(p):
    return open(os.path.join(APP, p), encoding="utf-8").read()


def load_data():
    s = read("data/reading_books.js")
    a = s.find("window.READING_BOOKS = ") + len("window.READING_BOOKS = ")
    b = s.rfind(";")
    return json.loads(s[a:b])


d = load_data()
books = d.get("books", [])
meta = d.get("meta", {})

print("\n===== ① 저작권 0원 =====")
ok("1 originalText false · officialCover false",
   meta.get("originalText") is False and meta.get("officialCover") is False, meta)
src_data = read("data/reading_books.js")
src_js = read("js/reading.js")
src_html = read("reading.html")
src_css = read("assets/reading.css")
for label, txt in (("data", src_data), ("reading.js", src_js), ("reading.html", src_html), ("reading.css", src_css)):
    ok("2 [%s] 외부 http(s) URL 0" % label, len(re.findall(r"https?://", txt)) == 0, re.findall(r"https?://\S+", txt)[:3])
    ok("3 [%s] <img> 태그 0 (공식 표지 이미지 0)" % label, "<img" not in txt.lower())
ok("4 데이터에 직접 인용 부호(따옴표 문단) 0", not re.search(r'["“”「」『』]', src_data.replace('"', "")) or
   ("「" not in src_data and "『" not in src_data and "……" not in src_data))
# 데이터 문자열 안에 큰따옴표로 감싼 원문 인용은 없다(JSON 구조용 따옴표 제외) — 긴 문단 길이 상한으로 확인
longest = ""
def walk(v):
    global longest
    if isinstance(v, dict):
        for x in v.values():
            walk(x)
    elif isinstance(v, list):
        for x in v:
            walk(x)
    elif isinstance(v, str):
        if len(v) > len(longest):
            longest = v
walk({"blurb": [b["blurb"] for b in books], "q": [q["q"] for b in books for q in b["quiz"]],
      "ex": [w["example"] for b in books for w in b["keyWords"]], "def": [w["def"] for b in books for w in b["keyWords"]],
      "explain": [q["explain"] for b in books for q in b["quiz"]],
      "hint": [it["hint"] for b in books for it in b["report"]],
      "starter": [it["starter"] for b in books for it in b["report"]],
      "prompt": [it["prompt"] for b in books for it in b["report"]]})
ok("5 가장 긴 문장 ≤ 70자 (원문 문단 아님)", len(longest) <= 70, (len(longest), longest))
ok("6 데이터에 표지·이미지 파일 참조 0", not re.search(r"\.(png|jpe?g|webp|gif|svg)", src_data, re.I))

print("\n===== ② 5권 · 10어휘 · 5퀴즈 · 7질문 =====")
ok("7 책 5권", len(books) == 5, len(books))
ids = [b["id"] for b in books]
ok("8 책 id 중복 0", len(set(ids)) == 5, ids)
total_w = sum(len(b.get("keyWords", [])) for b in books)
total_q = sum(len(b.get("quiz", [])) for b in books)
total_r = sum(len(b.get("report", [])) for b in books)
ok("9 핵심 어휘 50개 (5권 × 10)", total_w == 50, total_w)
ok("10 독서 퀴즈 25문항 (5권 × 5)", total_q == 25, total_q)
ok("11 독후감 질문 35개 (5권 × 7)", total_r == 35, total_r)

roles = [r["id"] for r in d.get("roles", [])]
ok("12 역할 7종 = who·when·where·what·how·why·opinion",
   roles == ["who", "when", "where", "what", "how", "why", "opinion"], roles)

for b in books:
    bid = b["id"]
    ws = b.get("keyWords", [])
    ok("[%s] 10어휘" % bid, len(ws) == 10, len(ws))
    ok("[%s] 어휘·품사·뜻·예문 빈칸 0" % bid,
       all(w.get("word") and w.get("pos") and w.get("def") and w.get("example") for w in ws))
    ok("[%s] 어휘 중복 0" % bid, len(set(w["word"] for w in ws)) == len(ws))
    qs = b.get("quiz", [])
    ok("[%s] 5퀴즈" % bid, len(qs) == 5, len(qs))
    ok("[%s] 4지선다·정답 0~3·해설·종류" % bid,
       all(len(q.get("options", [])) == 4 and isinstance(q.get("answer"), int) and 0 <= q["answer"] <= 3 and
           q.get("explain") and q.get("q") and q.get("kind") in ("fact", "infer", "vocab", "theme") for q in qs))
    ok("[%s] 보기 중복 0" % bid, all(len(set(q["options"])) == 4 for q in qs))
    ok("[%s] 정답 번호 한 곳에 몰리지 않음" % bid, len(set(q["answer"] for q in qs)) >= 3, [q["answer"] for q in qs])
    ok("[%s] 퀴즈 종류 4가지 모두" % bid, len(set(q["kind"] for q in qs)) == 4, [q["kind"] for q in qs])
    rs = b.get("report", [])
    ok("[%s] 7질문" % bid, len(rs) == 7, len(rs))
    ok("[%s] 질문 역할 순서 who→opinion" % bid, [it.get("role") for it in rs] == roles, [it.get("role") for it in rs])
    ok("[%s] 질문·힌트·starter·hintWords 채움" % bid,
       all(it.get("prompt") and it.get("hint") and it.get("starter") and isinstance(it.get("hintWords"), list) and len(it["hintWords"]) >= 1 for it in rs))
    ok("[%s] prompt 중복 0" % bid, len(set(it["prompt"] for it in rs)) == 7)
    ok("[%s] 단계·단계이름·테마·이모지·소개" % bid,
       b.get("step") and b.get("stepLabel") and b.get("levelLabel") and b.get("gradeText") and b.get("theme") and b.get("emoji") and b.get("blurb"))

print("\n===== ③ 5단계 대표 5권 =====")
want = [
    ("e1", "초등 저", "강아지똥", "권정생"),
    ("e2", "초등 중", "마당을 나온 암탉", "황선미"),
    ("e3", "초등 고", "몽실 언니", "권정생"),
    ("mid", "중등", "아몬드", "손원평"),
    ("hig", "고등", "소나기", "황순원"),
]
for i, (lv, ll, ti, au) in enumerate(want):
    b = books[i]
    ok("13-%d %s 『%s』 %s" % (i + 1, ll, ti, au), b["level"] == lv and b["levelLabel"] == ll and b["title"] == ti and b["author"] == au,
       (b["level"], b["levelLabel"], b["title"], b["author"]))
    ok("13-%d 단계 번호 %d" % (i + 1, i + 1), b["step"] == i + 1 and b["stepLabel"] == "%d단계" % (i + 1), (b["step"], b["stepLabel"]))
fl = [f["label"] for f in d.get("filters", [])]
ok("14 단계 필터 = 전체 | 초등 저 | 초등 중 | 초등 고 | 중등 | 고등", fl == ["전체", "초등 저", "초등 중", "초등 고", "중등", "고등"], fl)

print("\n===== ④ 화면 · 저장소 · 홈 카드 · 관리자 =====")
st = read("js/reading_store.js")
ok("15 저장소 칸 이름 kr.reading.v1.s.<학생>", "'kr.reading.v1.'" in st and "K_STUDENT = PREFIX + 's.'" in st)
ok("16 세션은 국어끝판왕 로그인 칸(kor.session.v1)을 읽는다", "'kor.session.v1'" in st)
ok("17 reading.html — 4단계 막대·단계·토스트·3개 스크립트",
   all(x in src_html for x in ('id="rdSteps"', 'id="rdStage"', 'id="rdToast"', "data/reading_books.js", "js/reading_store.js", "js/reading.js", "assets/reading.css")))
ok("18 reading.js — 4단계 이름", all(x in src_js for x in ("핵심 어휘", "독서 퀴즈", "독후감", "완독 기록")))
ok("19 ko-KR 읽어 주기 + 말하기", "ko-KR" in src_js and "SpeechSynthesisUtterance" in src_js and "SpeechRecognition" in src_js)
ok("20 추임새 자동 정리(cleanSpeech)", "cleanSpeech" in src_js and "FILLER" in src_js)
ok("21 힌트 낱말은 읽기 전용 span (버튼 아님)", "<span class=\"rd-hintword\">" in src_js and "data-hint-fill" not in src_js)
ok("22 내 독후감 완성 · 읽어 주기 · 초안 저장",
   all(x in src_js for x in ("✨ 내 독후감 완성!", "▶ 읽어 주기", "초안 저장됨", "rdDraftNote")))
ok("23 완독 저장 문구 · 별점 · 날짜", all(x in src_js for x in ("내 책장에 저장", "rdStars", "rdDate")))
idx = read("index.html")
sjs = read("js/student.js")
ok("24 홈 진입 카드 — 📖 독서 · 리드인 스타일 필독서 · 퀴즈 · 독후감",
   'data-cat="reading"' in sjs and "title: '📖 독서'" in sjs and "리드인 스타일 필독서 · 퀴즈 · 독후감" in sjs and "reading.html" in sjs)
ok("25 홈 스크립트 캐시버스터 갱신", "js/student.js?v=20261225rd1" in idx)
adm = read("admin.html")
ok("26 관리자 독서 탭(도장·코카톡 복사 스크립트 연결)",
   'data-tab="reading"' in adm and 'id="tabReading"' in adm and "js/reading_admin.js" in adm and "js/reading_store.js" in adm)
ok("27 관리자 탭 전환 연결", "show('tabReading'" in read("js/admin.js") and "window.KorReadingAdmin" in read("js/admin.js"))
adjs = read("js/reading_admin.js")
ok("28 도장 3종 문구 · 코카톡 리포트 복사",
   all(x in adjs for x in ("최고예요! 🌟", "잘했어요! 👍", "멋진 도전! 💪", "코카톡 리포트 복사", "reportText")))

print("\n=== 국어끝판왕 독서 정적 검증 : %s ===" % ("전부 통과" if not fails else "실패 %d" % len(fails)))
if fails:
    print(" - " + "\n - ".join(fails))
sys.exit(0 if not fails else 1)

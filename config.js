/* 국어끝판왕(초등·중등·고등 국어) 학습관리 앱 설정
   수학을풀다학원과 같은 Supabase 프로젝트를 함께 씁니다(계정·출석·알림·학습기록 공유).
   app_state 키와 course id만 `kor:` / `ele-`·`mid-`·`hig-` 로 구분해 충돌을 막습니다. */
window.KOR_CONFIG = {
  ACADEMY_NAME: '수학을풀다학원',
  APP_NAME: '국어끝판왕',
  APP_TAGLINE: '맞춤법 · 문해력 · 내신 국어',

  /* 🎤 마이크 모드 — ✨ 오타 다듬기 AI 서버 주소(같은 도메인 상대경로 가능).
     빈 값이면 규칙 기반 다듬기만 쓰고, 서버를 붙이면 자동으로 AI 다듬기를 시도한다.
     ※ API 키는 절대 여기에 넣지 않는다 — 키는 서버(환경변수)에서만 쓴다. */
  MIC_POLISH_ENDPOINT: '',

  /* 🙋 선생님 호출 — 학생 화면 잠금 해제에 받는 선생님 아이디.
     2026-12-03 원장(admin)·부원장(vice) 공동 관리: 두 분 비밀번호를 모두 받는다.
     앞에서부터 차례로 확인하고, 하나라도 맞으면 열린다. */
  TEACHER_LOGINS: ['admin', 'vice'],

  /* 수학 앱(work/academy-web/config.js)과 동일한 프로젝트 */
  SUPABASE_URL: 'https://ojkzilteoayhnznptskt.supabase.co',
  SUPABASE_ANON_KEY: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9qa3ppbHRlb2F5aG56bnB0c2t0Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTU4NTg3NTQsImV4cCI6MjExMTQzNDc1NH0.GtbfkLdXlvVkhQCEbWlAbDl9Ju9HL7kCwN4zF5AivUQ',

  /* 'auto' — URL·키가 있으면 서버 모드, 없으면 이 기기 데모 모드
     'on'   — 항상 데모 모드 (수업 시연용)
     'off'  — 항상 서버 모드 */
  DEMO: 'auto',

  /* 같은 프로젝트를 쓰는 다른 앱과 저장 칸을 나누는 접두어 */
  STATE_PREFIX: 'kor:',

  /* 이 앱이 남기는 학습기록의 course id 접두어 (초등/중등/고등) */
  COURSE_PREFIXES: ['ele-', 'mid-', 'hig-'],

  /* 선생님 알림에 이 앱 기록임을 표시 */
  ALERT_APP: 'kor',

  /* 문제당 풀이 제한시간(초) — 단계/유형별 기본값.
     선생님 화면(admin.html) '⏱ 타이머' 탭에서 반 전체 학생 설정(kor:settings.limits)으로
     바꿀 수 있고, 학생 화면은 그 값을 읽어 기본값 위에 덮어쓴다.
     hook=1차 훅, blank=2차 빈칸, ox=3차 OX 판단, oxFix=3차 X 바른 답,
     mc=4차 5지선다(다시 풀기·쌍둥이 포함), essay=5차 서술형. 0이면 그 단계는 시간 제한 없음. */
  TIME_LIMITS: {
    hook: 30,
    blank: 45,
    ox: 30,
    oxFix: 40,
    mc: 60,
    essay: 120
  }
};

/* ?demo=1 로 열면 선생님·학부모 체험용으로 이 기기 데모 모드에서 바로 둘러볼 수 있다.
   (실제 학생 기록·출석·알림은 서버로 가지 않는다) */
if (window.KOR_DEMO_PREVIEW) window.KOR_CONFIG.DEMO = 'on';

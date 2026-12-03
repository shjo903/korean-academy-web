# -*- coding: utf-8 -*-
"""저장소 — 데모 로그인·출석·알림·학습기록·공용 DB 키 분리(순차 실행)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx(with_dom=False)
ctx.eval(H.RUNNER)

TEST_JS = r"""
var S = window.KorStore;

runMain(async function(){
  var mode = S.init();
  T('5-1 데모 모드 초기화', mode === 'demo', mode);
  T('5-2 저장 모드 표시', S.mode() === 'demo');

  /* ---------- 로그인 ---------- */
  var r = await S.loginStudent('minjun', '9999');
  T('5-3 잘못된 PIN 거부', r.ok === false, JSON.stringify(r));
  r = await S.loginStudent('없는사람', '1234');
  T('5-4 없는 학생 거부', r.ok === false && r.error === 'not_found', r.error);
  r = await S.loginStudent('minjun', '1234');
  T('5-5 정상 로그인', r.ok === true && r.student.name === '김민준', JSON.stringify(r.student));
  T('5-6 세션 학생 역할', S.session().role === 'student' && S.session().student.id === 'st-minjun');

  /* ---------- 출석 ---------- */
  var at = new Date().toISOString();
  var ra = await S.attendanceMark('in', at, { app: 'tamsa' });
  T('5-7 등원 기록', ra.ok === true && ra.record.in === at, JSON.stringify(ra.record));
  var today = await S.attendanceToday();
  T('5-8 오늘 출석 조회', !!today && !!today.in, JSON.stringify(today));

  /* ---------- 설정 · 키 접두어 ---------- */
  var rs = await S.settingsSave({ mode: 'all', dailyGoal: 20 });
  T('5-9 설정 저장', rs.ok === true && rs.settings.dailyGoal === 20);
  var raw = window.localStorage.getItem('tamsa.demo.v1') || '';
  T('5-10 app_state 키에 tamsa: 접두어', raw.indexOf('tamsa:settings') >= 0, 'prefix');

  /* ---------- 알림 ---------- */
  var rq = await S.alertPush({ kind: 'question', data: { text: '밀도가 궁금해요' } });
  T('5-11 알림 전송', rq.ok === true);
  var list = await S.alertsList(1);
  var last = list[list.length - 1] || {};
  T('5-12 알림 목록에 앱 표시', list.length >= 1 && last.payload && last.payload.app === 'tamsa', JSON.stringify(last));
  await S.alertAck([last.id]);
  list = await S.alertsList(1);
  T('5-13 알림 확인 처리', !!list[list.length - 1].ack_at);

  /* ---------- 학습기록 ---------- */
  var run = await S.startRun('sci-matter', 'all');
  T('5-14 응시 시작', !!run, run);
  var r1 = await S.submitAttempt('sci-matter', { item_id: 'sc-m-b01', kind: 'blank', fmt: 'blank', is_correct: true, answer_value: '물질의 특성' });
  T('5-15 채점 저장', r1.saved === true, JSON.stringify(r1));
  await S.submitAttempt('math-ls11', { item_id: 'm-1', kind: 'mc', fmt: 'mc', is_correct: false });
  var fin = await S.finishRun();
  T('5-16 응시 종료', fin === true);
  var mine = await S.myAttempts(1);
  T('5-17 내 기록 조회', mine.filter(function(a){ return a.course_id === 'sci-matter'; }).length >= 1, mine.length);

  /* ---------- 선생님 ---------- */
  var rl = await S.loginStaff('admin', '9999');
  T('5-18 선생님 잘못된 비번 거부', rl.ok === false);
  rl = await S.loginStaff('admin', '2468');
  T('5-19 선생님 로그인', rl.ok === true && rl.staff.role === 'owner', JSON.stringify(rl.staff));
  var sts = await S.listStudents();
  T('5-20 학생 목록', sts.length >= 3, sts.length);
  var att = await S.fetchAttempts({ days: 14 });
  T('5-21 과사역 기록만 기본 필터', att.every(function(a){ return /^(sci|soc|his)-/.test(a.course_id); }), att.length);
  T('5-22 수학 기록은 제외', !att.some(function(a){ return a.course_id === 'math-ls11'; }), att.length);
  var all = await S.fetchAttempts({ days: 14, appOnly: false });
  T('5-23 appOnly=false면 전체', all.some(function(a){ return a.course_id === 'math-ls11'; }), all.length);
  var states = await S.staffStateAll('raw:attendance:', 2);
  T('5-24 학생 출석 조회', states.some(function(s){ return s.student_id === 'st-minjun' && String(s.key).indexOf('tamsa:') !== 0; }), JSON.stringify(states.slice(0,2)));
  var rawDb = JSON.parse(window.localStorage.getItem('tamsa.demo.v1'));
  var attKey = Object.keys(rawDb.state).filter(function(k){ return k.indexOf('attendance:') >= 0; })[0] || '';
  T('5-24b 출석 키는 수학 앱과 공유(접두어 없음)', attKey.indexOf('|attendance:') >= 0, attKey);

  /* ---------- 로그아웃 ---------- */
  await S.logout();
  T('5-25 로그아웃', S.session() === null);

  /* ---------- 복습큐 · 이어하기 ---------- */
  await S.loginStudent('seoyeon', '1234');
  await S.reviewPut({ queue: [{ item: 'soc-c-b01', due: '2026-12-03' }] });
  var rev = await S.reviewGet();
  T('5-26 복습큐 저장/조회', !!rev && rev.queue.length === 1, JSON.stringify(rev));
  T('5-27 데모 학생 3명', (await S.listStudents()).length === 3);
});
"""

ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "저장소")
sys.exit(0 if ok else 1)

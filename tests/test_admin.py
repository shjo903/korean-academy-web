# -*- coding: utf-8 -*-
"""선생님 화면 — 로그인·현황 KPI·알림 필터/확인·학생별 기록."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx("admin.html")
ctx.eval(H.RUNNER)

TEST_JS = r"""
var S = window.KorStore;
var Admin = window.KorAdmin;

runMain(async function(){
  await settle(20);
  T('7-1 선생님 로그인 화면', !$('adminLogin').hidden && $('adminView').hidden);
  T('7-2 모드 표시', txt('adminMode').length > 0, txt('adminMode'));

  /* 학생이 남긴 알림 2건 + 수학 앱 알림 1건(흉내) 준비 */
  await S.loginStudent('minjun', '1234');
  await S.alertPush({ kind: 'question', data: { text: '밀도가 궁금해요' } });
  await S.alertPush({ kind: 'problem_error', data: { item: 'sc-m-q01', reasons: ['정답이 이상해요'] } });
  await S.logout();
  var raw = JSON.parse(window.localStorage.getItem('tamsa.demo.v1'));
  raw.alerts.push({ id: 999001, student_id: 'st-minjun', kind: 'question',
    payload: { text: '수학 앱 질문', app: 'academy' }, created_at: new Date().toISOString() });
  window.localStorage.setItem('tamsa.demo.v1', JSON.stringify(raw));

  /* ---------- 로그인 ---------- */
  $('staffId').value = 'admin';
  $('staffPin').value = '2468';
  $('staffLoginBtn').click();
  await settle(120);
  T('7-3 대시보드 진입', !$('adminView').hidden && $('adminLogin').hidden);
  T('7-4 KPI 5칸', $('kpiRow').querySelectorAll('.kpi').length === 5,
    $('kpiRow').querySelectorAll('.kpi').length);
  T('7-5 오늘 학습 KPI', txt('kpiRow').indexOf('오늘 학습') >= 0);
  T('7-6 학생 줄 3명', $('liveList').querySelectorAll('[data-student]').length === 3,
    $('liveList').querySelectorAll('[data-student]').length);
  T('7-7 등원 상태 표시', txt('liveList').indexOf('등원') >= 0 || txt('liveList').indexOf('미등원') >= 0);

  /* ---------- 알림 ---------- */
  $('adminTabs').querySelector('[data-tab="alerts"]').click();
  T('7-8 알림 탭 열림', !$('tabAlerts').hidden);
  T('7-9 과사역 알림만 표시', txt('alertList').indexOf('질문') >= 0 && txt('alertList').indexOf('오류 신고') >= 0);
  T('7-10 수학 앱 알림 제외', txt('alertList').indexOf('수학 앱 질문') < 0);
  var ackBtn = $('alertList').querySelector('[data-ack]');
  T('7-11 확인 버튼 있음', !!ackBtn);
  if (ackBtn) ackBtn.click();
  await settle(20);
  T('7-12 확인 처리 반영', txt('alertList').indexOf('확인함') >= 0);

  /* ---------- 학생별 기록 ---------- */
  $('adminTabs').querySelector('[data-tab="students"]').click();
  T('7-13 학생 탭', !$('tabStudents').hidden);
  T('7-14 학생 카드 3명', $('studentList').querySelectorAll('.student-card').length === 3,
    $('studentList').querySelectorAll('.student-card').length);
  T('7-15 단원 필터 옵션', $('unitFilter').querySelectorAll('option').length >= 10, $('unitFilter').querySelectorAll('option').length);

  /* 학생 상세 */
  $('adminTabs').querySelector('[data-tab="live"]').click();
  var row = $('liveList').querySelector('[data-student]');
  T('7-16 현황 줄 클릭 가능', !!row);
  row.click();
  await settle(10);
  T('7-17 상세 모달', $('detailModal').hidden === false);
  T('7-18 상세에 정답률', txt('detailBody').indexOf('정답률') >= 0);
  $('detailClose').click();
  T('7-19 상세 닫기', $('detailModal').hidden === true);

  /* ---------- 타이머(제한시간) 탭 ---------- */
  $('adminTabs').querySelector('[data-tab="limits"]').click();
  T('7-21 타이머 탭 열림', !$('tabLimits').hidden && $('tabStudents').hidden);
  T('7-22 제한시간 6종 입력', $('limitRows').querySelectorAll('[data-lim]').length === 6,
    $('limitRows').querySelectorAll('[data-lim]').length);
  var blankIn = $('limitRows').querySelector('[data-lim="blank"]');
  T('7-23 2차 빈칸 기본 45초', blankIn && blankIn.value === '45', blankIn ? blankIn.value : 'none');
  var oxIn = $('limitRows').querySelector('[data-lim="ox"]');
  T('7-24 3차 OX 기본 30초', oxIn && oxIn.value === '30', oxIn ? oxIn.value : 'none');
  blankIn.value = '30';
  $('limitSave').click();
  await settle(120);
  var srows = await S.staffStateAll('settings', 3);
  T('7-25 학생 설정에 제한시간 저장', srows.some(function(r){ return r.value && r.value.limits && r.value.limits.blank === 30; }),
    JSON.stringify(srows.map(function(r){ return r.value && r.value.limits; })));
  T('7-26 저장 안내', txt('limitNote').indexOf('저장') >= 0, txt('limitNote'));
  $('adminTabs').querySelector('[data-tab="live"]').click();
  T('7-27 현황 탭 복귀', !$('tabLive').hidden && $('tabLimits').hidden);

  /* 새로고침 */
  $('refreshBtn').click();
  await settle(60);
  T('7-20 새로고침 후 유지', $('liveList').querySelectorAll('[data-student]').length === 3);
});
"""

ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "선생님 화면")
sys.exit(0 if ok else 1)

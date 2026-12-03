# -*- coding: utf-8 -*-
"""선생님 화면 — 📚 진도 배정 탭 · 🏆 랭킹 탭 (2026-12-03)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx("admin.html")
ctx.eval(H.RUNNER)

TEST_JS = r"""
var S = window.KorStore;
runMain(async function(){
  await settle(20);
  /* 학생 두 명이 끝판왕 기록을 남겼다(데모 저장소) */
  await S.loginStudent('minjun', '1234');
  await S.statePut('student', 'rank:his-prehistory', { sid: 'st-minjun', name: '김민준', total: 5320, cleared: 6, stages: 7, seconds: 240 });
  await S.logout();
  await S.loginStudent('jihoon', '1234');
  await S.statePut('student', 'rank:his-prehistory', { sid: 'st-jihoon', name: '박지훈', total: 6100, cleared: 7, stages: 7, seconds: 300 });
  await S.logout();

  $('staffId').value = 'admin'; $('staffPin').value = '2468';
  $('staffLoginBtn').click();
  await settle(150);
  T('A1-1 선생님 화면 진입', !$('adminView').hidden);

  /* ---------- 📚 진도 배정 탭 ---------- */
  T('A2-1 탭 버튼이 있다', !!$('adminTabs').querySelector('[data-tab="assign"]') && !!$('adminTabs').querySelector('[data-tab="rank"]'));
  $('adminTabs').querySelector('[data-tab="assign"]').click();
  await settle(5);
  T('A2-2 배정 탭 열림', !$('tabAssign').hidden && $('tabLimits').hidden);
  T('A2-3 과목 3개', $('assignSubject').querySelectorAll('option').length === 3,
    $('assignSubject').querySelectorAll('option').length);
  T('A2-4 단원 체크 목록', $('assignUnits').querySelectorAll('[data-assign]').length === 3,
    $('assignUnits').querySelectorAll('[data-assign]').length);
  T('A2-5 처음엔 이 과목 전체가 순서대로', $('assignUnits').querySelectorAll('.assign-row.on').length === 3);

  /* 3번 단원 빼고, 2번을 1번으로 올린다 */
  var boxes = $('assignUnits').querySelectorAll('[data-assign]');
  boxes[2].checked = false; boxes[2].fire('change');
  await settle(3);
  T('A2-6 체크를 풀면 순서에서 빠진다', $('assignUnits').querySelectorAll('.assign-row.on').length === 2,
    $('assignUnits').querySelectorAll('.assign-row.on').length);
  var up = $('assignUnits').querySelector('[data-move="sci-electric"][data-dir="-1"]');
  T('A2-7 순서 올리기 버튼', !!up && up.disabled === false);
  up.click();
  await settle(3);
  $('assignSave').click();
  await settle(160);
  var srows = await S.staffStateAll('settings', 3);
  var saved = srows.filter(function(r){ return r.value && r.value.assign; });
  T('A3-1 학생 전원에게 배정 저장', saved.length === 3, saved.length + '명');
  T('A3-2 저장된 순서(올린 순서대로)', saved.length &&
    JSON.stringify(saved[0].value.assign.units) === JSON.stringify(['sci-electric','sci-matter']),
    saved.length ? JSON.stringify(saved[0].value.assign.units) : '');
  T('A3-3 잠금 사용이 함께 저장', saved.length && saved[0].value.assign.locked === true);
  T('A3-4 단계 순서는 진입→5차→게임', saved.length &&
    JSON.stringify(saved[0].value.assign.stages) === JSON.stringify(['hook','concept','blank','ox','mc','essay','game']),
    saved.length ? JSON.stringify(saved[0].value.assign.stages) : '');
  T('A3-5 저장 안내', txt('assignNote').indexOf('저장') >= 0, txt('assignNote'));
  T('A3-6 저장됨 표시', txt('assignSavedAt').indexOf('배정 저장') >= 0, txt('assignSavedAt'));

  /* ---------- 🏆 랭킹 탭 ---------- */
  $('adminTabs').querySelector('[data-tab="rank"]').click();
  await settle(10);
  T('A4-1 랭킹 탭 열림', !$('tabRank').hidden && $('tabAssign').hidden);
  T('A4-2 단원별 랭킹 카드', $('rankList').querySelectorAll('.rank-card').length === 1,
    $('rankList').querySelectorAll('.rank-card').length);
  T('A4-3 총점 높은 학생이 1위', txt('rankList').indexOf('박지훈') >= 0 && txt('rankList').indexOf('6,100') >= 0, txt('rankList').slice(0, 120));
  T('A4-4 클리어 스테이지·소요 시간', txt('rankList').indexOf('7/7') >= 0 && txt('rankList').indexOf('5분') >= 0, txt('rankList'));
  T('A4-5 두 학생 모두 보인다', txt('rankList').indexOf('김민준') >= 0 && $('rankList').querySelectorAll('.rr').length === 2);

  /* 새로고침해도 유지 */
  $('rankRefresh').click();
  await settle(120);
  T('A4-6 새로고침 후 유지', $('rankList').querySelectorAll('.rr').length === 2);
});
"""
ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "선생님 진도 배정·랭킹")
sys.exit(0 if ok else 1)

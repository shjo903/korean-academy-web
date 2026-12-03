# -*- coding: utf-8 -*-
"""🔒 학생 선택 잠금 · 설정대로 자동 진행 · 🙋 선생님 호출 (2026-12-03)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx("index.html")
ctx.eval(H.RUNNER)

TEST_JS = r"""
var App = window.KorApp;
var S = window.KorStore;
var ASSIGN = { subject: 'sci', units: ['sci-matter', 'sci-electric'], stages: ['hook','concept','blank','ox','mc','essay','game'],
               finale: true, locked: true };

runMain(async function(){
  await settle(20);
  $('loginId').value = 'minjun'; $('loginId').fire('input');
  App.pins('1234'); $('loginBtn').click();
  await settle(80);
  T('L1-1 홈 진입', !$('homeView').hidden && txt('homeName') === '김민준');

  /* ---------- 배정 전: 지금처럼 자유 ---------- */
  T('L1-2 배정이 없으면 잠그지 않는다', App.locked() === false && App.assign() === null);
  T('L1-3 과목 탭 3개 그대로', $('subjectTabs').querySelectorAll('[data-sub]').length === 3);
  App.openUnit('his-prehistory');
  await settle(5);
  T('L1-4 아무 단원이나 열린다', !$('lessonView').hidden && txt('lessonTitle').indexOf('선사') >= 0);
  App.tryList(); await settle(5);

  /* ---------- 선생님이 배정을 저장 ---------- */
  await S.settingsSave({ assign: ASSIGN });
  App.loadAssign();
  await settle(40);
  T('L2-1 배정을 읽었다', !!App.assign() && App.assign().units.length === 2, JSON.stringify(App.assign()));
  App.home();
  await settle(10);
  T('L2-2 잠금 켜짐', App.locked() === true);
  T('L2-3 지금 할 단원 = 1번째', App.currentUnit() === 'sci-matter', App.currentUnit());
  T('L2-4 단원 목록에 🔒 잠김 표시', txt('unitList').indexOf('🔒') >= 0, txt('unitList').slice(0, 120));
  T('L2-5 오늘의 진도 카드', txt('planCard').indexOf('오늘의 진도') >= 0 && txt('planCard').indexOf('물질의 특성') >= 0, txt('planCard'));
  T('L2-6 다른 과목 탭 잠김', $('subjectTabs').querySelector('.stab.locked') !== null,
    $('subjectTabs').querySelectorAll('.stab.locked').length + '개');
  T('L2-7 🙋 선생님 호출 버튼', !!$('teacherBtn') && $('teacherBtn').hidden === false, txt('teacherBtn'));

  /* ---------- 다른 단원·과목·게임 잠금 ---------- */
  App.openUnit('sci-electric');
  await settle(5);
  T('L3-1 다른 단원은 열리지 않는다', $('lessonView').hidden === true && !$('teacherModal').hidden);
  T('L3-2 인증 창에 이유 안내', txt('teacherWhy').indexOf('배정') >= 0, txt('teacherWhy'));
  $('teacherModal').querySelector('[data-close]').click();
  await settle(3);
  T('L3-3 인증 창 닫기', $('teacherModal').hidden === true);

  $('subjectTabs').querySelector('[data-sub="his"]').click();
  await settle(5);
  T('L3-4 다른 과목 탭은 눌러도 안 바뀐다', $('subjectTabs').querySelector('[data-sub="sci"]').classList.contains('on'));
  $('teacherModal').querySelector('[data-close]').click();

  App.openGameMenu(window.KOR_UNITS['sci-matter']);
  await settle(5);
  T('L3-5 5단계 전에는 게임도 잠김', $('gameView').hidden === true && !$('teacherModal').hidden, txt('teacherWhy'));
  $('teacherModal').querySelector('[data-close]').click();

  /* ---------- 인증: 틀린 비번 → 맞는 비번 ---------- */
  $('teacherBtn').click();
  await settle(3);
  T('L4-1 🙋 버튼으로 인증 창', $('teacherModal').hidden === false);
  $('teacherPw').value = '0000';
  $('teacherOk').click();
  await settle(40);
  T('L4-2 틀린 비번은 거부', txt('teacherErr').indexOf('맞지') >= 0 && App.teacherOpen() === false, txt('teacherErr'));
  $('teacherPw').value = '2468';
  $('teacherOk').click();
  await settle(60);
  T('L4-3 맞는 비번이면 8분 허가', App.teacherOpen() === true && $('teacherModal').hidden === true, txt('toast'));
  T('L4-4 잠금이 풀린다', App.locked() === false);
  T('L4-5 허가 중 버튼은 🔓 잠그기', txt('teacherBtn').indexOf('🔓') >= 0, txt('teacherBtn'));
  App.openUnit('sci-electric');
  await settle(5);
  T('L4-6 허가 중에는 다른 단원도 열린다', !$('lessonView').hidden && txt('lessonTitle').indexOf('전기') >= 0, txt('lessonTitle'));

  /* ---------- 다시 잠그기 ---------- */
  App.teacherLock();
  await settle(8);
  T('L4-7 잠그기를 누르면 다시 잠금', App.teacherOpen() === false && App.locked() === true);
  T('L4-8 배정 밖 학습 중이었다면 홈으로 돌려보낸다', !$('homeView').hidden && $('lessonView').hidden === true, txt('toast'));
  App.openUnit('sci-electric');
  await settle(5);
  T('L4-9 다시 잠기면 막힌다', $('lessonView').hidden === true && !$('teacherModal').hidden);
  $('teacherModal').querySelector('[data-close]').click();

  /* ---------- 5단계를 마치면 그 단원 게임은 배정 순서의 마지막 단계 ---------- */
  App.setProg('sci-matter', { lesson: true });
  await settle(3);
  T('L5-1 5단계를 마치면 다음 단원으로', App.currentUnit() === 'sci-electric', App.currentUnit());
  T('L5-2 마친 단원 게임은 열린다', App.gameAllowed(window.KOR_UNITS['sci-matter']) === true);
  T('L5-3 아직 안 한 단원 게임은 잠김', App.gameAllowed(window.KOR_UNITS['sci-electric']) === false);
  App.openGameMenu(window.KOR_UNITS['sci-matter']);
  await settle(5);
  T('L5-4 마친 단원 게임 모음이 열린다', !$('gameView').hidden && !!$('gameBody').querySelector('[data-finale]'));
  T('L5-5 그 게임 모음에서도 끝판왕 카드', txt('gameBody').indexOf('게임 끝판왕') >= 0);

  /* ---------- 5단계를 마치면 리포트가 다음 단계(게임)로 안내 ---------- */
  App.openUnit('sci-electric');
  await settle(6);
  T('L5-6 지금 할 단원을 연다', !$('lessonView').hidden && txt('lessonTitle').indexOf('전기') >= 0, txt('lessonTitle'));
  App.engine().S().stage = 'done';      /* 5단계 종료 상태로 만들어 finish 경로를 확인 */
  App.render();
  await settle(10);
  T('L5-7 리포트로 마무리', !$('reportView').hidden, txt('reportTitle'));
  T('L5-8 리포트에 다음은 게임 단계 안내', txt('reportBody').indexOf('다음은') >= 0 && txt('reportBody').indexOf('게임') >= 0,
    txt('reportBody').slice(-200));
  T('L5-9 진도 기록에 5단계 완료가 남는다', !!App.progOf('sci-electric') && App.progOf('sci-electric').lesson === true,
    JSON.stringify(App.progOf('sci-electric')));
  App.home();
  await settle(10);
  T('L5-10 단원 목록에 5단계 완료 표시', txt('unitList').indexOf('5단계 완료') >= 0, txt('unitList').slice(0, 140));

  /* ---------- 잠금을 끄면 다시 자유 ---------- */
  await S.settingsSave({ assign: { subject: 'sci', units: ['sci-matter', 'sci-electric'], locked: false } });
  App.loadAssign();
  await settle(40);
  T('L6-1 잠금 사용을 끄면 자유 선택', App.locked() === false && !!App.assign());
});
"""
ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "학생 잠금·선생님 호출")
sys.exit(0 if ok else 1)

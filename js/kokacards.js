/* 코카톡 카드 — 국어끝판왕(초등·중등·고등)의 등원 브리핑과 하원 리포트 (2026-12-02).
   수학 앱(work/academy-web/js/kokacards.js)과 같은 카드 모양(card_type·payload)을 쓴다.
     🎯 briefing    — 오늘의 수업 목표 · 진도 계획 (로그인 때)
     📋 dailyreport — 오늘의 수업 리포트 (하원·로그아웃 때)
   실제 전송은 수학 앱과 같은 서버 RPC `app_post_chat_cards` 가 한다.
   이 파일은 순수 계산만 한다 — 화면(store)이나 저장소를 모른다. */
window.KorKokaCards = (function(){
  'use strict';
  var APP = 'kor';

  function num(v){ return Number(v || 0); }
  function pct(c, t){ return t ? Math.round(c / t * 100) : 0; }
  function pad(n){ return (n < 10 ? '0' : '') + n; }
  function dayKey(iso){
    var d = iso ? new Date(iso) : new Date();
    return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  }
  function unitLabel(u){
    if (!u) return '';
    return u.label || ((u.no ? u.no + ' ' : '') + (u.title || u.id || ''));
  }

  /* 단원 안의 학습 단계별 문항 수 */
  function unitCounts(u){
    if (!u) return { concepts: 0, blanks: 0, ox: 0, mc: 0, essay: 0, total: 0 };
    var c = {
      concepts: (u.concepts || []).length,
      blanks: (u.blanks || []).length,
      ox: (u.ox || []).length,
      mc: (u.mc || []).length,
      essay: (u.essay || []).length
    };
    c.total = c.blanks + c.ox + c.mc + c.essay;
    return c;
  }
  function stepsText(c){
    var parts = [];
    if (c.concepts) parts.push('개념 ' + c.concepts);
    if (c.blanks) parts.push('빈칸 ' + c.blanks);
    if (c.ox) parts.push('OX ' + c.ox);
    if (c.mc) parts.push('5지선다 ' + c.mc);
    if (c.essay) parts.push('서술형 ' + c.essay);
    return parts.join(' · ');
  }

  var STAGE = { hook: '개념 확인', blank: '빈칸', ox: 'OX', oxFix: 'OX 고치기', ox_fix: 'OX 고치기',
                mc: '5지선다', whatif: '응용', step3: '다시 풀기', twin: '쌍둥이', recall: '되짚기',
                essay: '서술형', split: '쪼개기', split_fix: '쪼개기',
                main: '본 문제', hint: '힌트', cause: '오답 원인', related_ox: '관련 OX' };
  /* 알 수 없는 기록 종류는 기기 이름(main 등)을 그대로 보여 주지 않는다 — 학부모가 보는 리포트다 */
  function stageName(kind){ return STAGE[kind] || (kind ? '그 밖의 문제' : '문제'); }

  /* ---------- 🎯 등원 브리핑 ----------
     ctx: { unit, subject, attempts(오늘), inAt, student } */
  function briefing(ctx){
    ctx = ctx || {};
    var u = ctx.unit || {};
    var subj = ctx.subject || {};
    var c = unitCounts(u);
    var today = (ctx.attempts || []).filter(function(a){ return a && a.course_id === u.id; }).length;
    return { card_type: 'briefing', app: APP, payload: {
      title: '오늘의 수업 목표 · 진도 계획',
      date: dayKey(),
      textbook: u.publisher || (subj.name ? subj.name + ' 탐구 학습' : '과학사회끝판왕'),
      unit: unitLabel(u),
      units: u.id ? [unitLabel(u)] : [],
      steps: stepsText(c),
      items: c.total,
      goal: u.goal || u.summary || '',
      progress: today ? ('오늘 이미 ' + today + '문제 기록') : '오늘 첫 탐구',
      subject: subj.name || '',
      inAt: ctx.inAt || null,
      note: '등원은 태블릿 로그인 5분 전 시각으로 기록했습니다.'
    } };
  }

  /* ---------- 📋 하원 리포트 ----------
     ctx: { unitsById, attempts(오늘), subject, outAt, student } */
  function report(ctx){
    ctx = ctx || {};
    var units = ctx.unitsById || {};
    var list = (ctx.attempts || []).filter(function(a){ return a && a.course_id; });
    var items = 0, correct = 0, seconds = 0;
    var stages = {}, order = [], byUnit = {}, unitOrder = [], wrong = [];
    list.forEach(function(a){
      items += 1;
      if (a.is_correct) correct += 1;
      else if (wrong.length < 6) wrong.push(a);
      seconds += num(a.seconds);
      var sn = stageName(a.kind);
      if (!stages[sn]){ stages[sn] = { name: sn, tries: 0, ok: 0 }; order.push(sn); }
      stages[sn].tries += 1;
      if (a.is_correct) stages[sn].ok += 1;
      var ut = unitLabel(units[a.course_id]);
      if (ut && unitOrder.indexOf(ut) < 0){ unitOrder.push(ut); }
      byUnit[a.course_id] = (byUnit[a.course_id] || 0) + 1;
    });
    order.sort(function(a, b){
      var rank = { '빈칸': 1, 'OX': 2, '5지선다': 3, '서술형': 4 };
      return (rank[a] || 9) - (rank[b] || 9);
    });
    return { card_type: 'dailyreport', app: APP, payload: {
      title: '오늘의 수업 리포트',
      date: dayKey(),
      app: APP,
      subject: (ctx.subject && ctx.subject.name) || '과학사회',
      textbook: (ctx.subject && ctx.subject.name ? ctx.subject.name + ' 탐구 학습' : '과학사회끝판왕'),
      unit: unitOrder.slice(0, 3).join(' · '),
      units: unitOrder.slice(0, 6),
      items: items, correct: correct, accuracy: pct(correct, items), minutes: Math.round(seconds / 60),
      stages: order.map(function(k){ return stages[k]; }),
      wrong: wrong.map(function(a){
        return { no: unitLabel(units[a.course_id]).split(' ').slice(0, 2).join(' '), stage: stageName(a.kind),
                 seconds: num(a.seconds), timedOut: !!a.timed_out };
      }),
      inAt: ctx.inAt || null,
      outAt: ctx.outAt || null,
      note: '틀린 문제는 다음 탐구 시간에 다시 냅니다.',
      /* 학부모 앱(코카톡)은 이 카드를 📁 리포트 보관함에 날짜별로 모아 두고,
         채팅방에는 짧은 안내만 띄운다. */
      archive: true
    } };
  }

  return { briefing: briefing, report: report, unitCounts: unitCounts, stageName: stageName, unitLabel: unitLabel };
})();

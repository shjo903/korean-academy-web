# -*- coding: utf-8 -*-
"""👑 게임 끝판왕 — 게임 레지스트리에서 스테이지를 자동으로 모으고, 모든 게임을 1,000점 만점으로 정규화."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx(with_dom=False)
ctx.eval(H.RUNNER)

TEST_JS = r"""
var G = window.KorGames;
var U = window.KOR_UNITS;
var his = U['his-prehistory'], sci = U['sci-matter'];

/* ---------- 1. 레지스트리 ---------- */
var reg = G.registry;
T('F1-1 레지스트리 7게임', reg.length === 7, reg.map(function(r){ return r.type; }).join(','));
T('F1-2 메뉴 목록 = 레지스트리 순서', JSON.stringify(G.gamesFor(his)) === JSON.stringify(['match','timeline','sprint','balloon','memory','hangman','tictactoe']),
  JSON.stringify(G.gamesFor(his)));
T('F1-3 연표 없는 과학은 6게임', G.gamesFor(sci).length === 6, JSON.stringify(G.gamesFor(sci)));
/* F1-4 이하 — 2026-12-03 사용자 지정: 끝판왕 순서는 매번 랜덤(Fisher-Yates), 각 게임 1번씩 */
function sameSet(a, b){
  if (a.length !== b.length) return false;
  var x = a.slice().sort().join(','), y = b.slice().sort().join(',');
  return x === y;
}
T('F1-4 끝판왕 스테이지 = 메뉴 목록(같은 게임 집합)', sameSet(G.finaleStages(his), G.gamesFor(his)),
  JSON.stringify(G.finaleStages(his)));
var orders = {}, orderCount = 0, dup = false, fixed = G.finaleStageList(his);
for (var oi = 0; oi < 40; oi++) {
  var st = G.finaleStages(his);
  var key = st.join('>');
  if (!orders[key]) { orders[key] = 1; orderCount += 1; }
  if (!sameSet(st, fixed)) dup = true;
  var uniq = {}; st.forEach(function(t){ uniq[t] = 1; });
  if (Object.keys(uniq).length !== st.length) dup = true;
}
T('F1-4a 40번 셔플해도 게임은 각각 1번씩만', !dup, dup ? '중복/누락' : '중복 없음');
T('F1-4b 매번 순서가 달라진다(랜덤 셔플)', orderCount >= 3, orderCount + '가지 순서');
T('F1-4c 셔플은 원본 목록을 건드리지 않는다', JSON.stringify(G.finaleStageList(his)) === JSON.stringify(fixed));
T('F1-4d 순서 고정 옵션(shuffle:false)은 레지스트리 순서 그대로',
  JSON.stringify(G.finaleStages(his, { shuffle: false })) === JSON.stringify(G.gamesFor(his)),
  JSON.stringify(G.finaleStages(his, { shuffle: false })));
T('F1-5 역사 7,000점 · 과학 6,000점 만점',
  G.finaleStages(his).length * G.STAGE_MAX === 7000 && G.finaleStages(sci).length * G.STAGE_MAX === 6000);
T('F1-6 이름·아이콘·색이 레지스트리에 있다',
  G.metaOf('memory').name === '카드 뒤집기' && G.metaOf('memory').ico === '🃏' && G.metaOf('memory').tone === 'lilac' &&
  G.metaOf('tictactoe').tone === 'sage');
T('F1-7 등록되지 않은 게임은 null', G.metaOf('nope') === null);
/* 새 게임을 넣으면 메뉴·끝판왕에 자동으로 들어간다(배열에 한 줄 추가하는 구조) */
G.registry.push({ type: 'zzz-test', ico: '🧪', tone: 'mint', name: '테스트 게임', desc: 't',
                  need: function(){ return true; }, build: function(u){ return G.match(u); } });
T('F1-8 게임을 더하면 메뉴·끝판왕에 자동 삽입',
  G.gamesFor(sci).indexOf('zzz-test') === 6 && G.finaleStages(sci).indexOf('zzz-test') >= 0 &&
  G.finaleStages(sci).length === 7, JSON.stringify(G.finaleStages(sci)));
G.registry.pop();

/* ---------- 2. 점수 정규화 (정확도 700 · 속도 200 · 콤보 100) ---------- */
var perfect = G.stageScore({ asked: 8, correct: 8, wrong: 0, limit: 80, seconds: 0, combo: 1 });
T('F2-1 만점 플레이 = 1,000점', perfect.total === 1000 && perfect.accuracy === 700 && perfect.speed === 200 && perfect.combo === 100,
  JSON.stringify(perfect));
var zero = G.stageScore({ asked: 8, correct: 0, wrong: 8, limit: 80, seconds: 80, combo: 0 });
T('F2-2 전부 오답 = 0점', zero.total === 0, JSON.stringify(zero));
var half = G.stageScore({ asked: 10, correct: 5, wrong: 5, limit: 60, seconds: 30, combo: 0.6 });
T('F2-3 절반 정답 = 정확도 350점', half.accuracy === 350, JSON.stringify(half));
T('F2-4 정확도 60% 미만이면 속도 보너스도 깎인다', half.speed < 100, half.speed);
var fastWrong = G.stageScore({ asked: 10, correct: 2, wrong: 8, limit: 60, seconds: 1, combo: 0 });
var slowRight = G.stageScore({ asked: 10, correct: 10, wrong: 0, limit: 60, seconds: 55, combo: 0 });
T('F2-5 빨리 찍고 틀리기 < 느리게 다 맞히기', fastWrong.total < slowRight.total, fastWrong.total + ' / ' + slowRight.total);
var g60 = G.stageScore({ asked: 10, correct: 6, wrong: 4, limit: 60, seconds: 30, combo: 0 });
T('F2-6 정확도 60%면 속도 보너스 온전 반영', g60.speed === 100, g60.speed);
[0, 1, 5, 20].forEach(function(sec){
  var r = G.stageScore({ asked: 8, correct: 8, wrong: 0, limit: 80, seconds: sec, combo: 1 });
  T('F2-7 0~1,000 범위 (' + sec + '초)', r.total >= 0 && r.total <= 1000, r.total);
});
T('F2-8 클리어 기준 = 만점의 절반(500점)', G.CLEAR_MIN === 500 && G.stageScore({ asked: 4, correct: 3, wrong: 1, limit: 40, seconds: 20, combo: 0.5 }).cleared === true,
  JSON.stringify(G.stageScore({ asked: 4, correct: 3, wrong: 1, limit: 40, seconds: 20, combo: 0.5 })));

/* ---------- 3. 게임별 지표 → 점수 ---------- */
var m = G.match(his);
m.state.matched = 9; m.state.misses = 3; m.state.maxCombo = 5;
m.state.finishedAt = m.state.startedAt + 20000;
var ms = G.stageResult('match', m);
T('F3-1 짝맞추기 — 맞힌 쌍·오답·최대 콤보로 계산',
  ms.stats.correct === 9 && ms.stats.wrong === 3 && ms.stats.asked === 12 && ms.combo === 100 && ms.total > 700,
  JSON.stringify(ms));

var tl = G.timeline(his);
tl.state.solved = true; tl.state.tries = 1;
tl.state.finishedAt = tl.state.startedAt + 12000;
var ts = G.stageResult('timeline', tl);
T('F3-2 연표 — 한 번에 맞히면 정확도 만점', ts.accuracy === 700 && ts.combo === 100, JSON.stringify(ts));
tl.state.tries = 3;
T('F3-3 연표 — 여러 번 틀리면 콤보 보너스 절반', G.stageResult('timeline', tl).combo === 50);

var sp = G.sprint(sci);
sp.answer(sp.current().a); sp.answer(sp.current().a);
T('F3-4 스피드 — 연속 정답 수를 센다', sp.state.maxStreak === 2, sp.state.maxStreak);
var ss = G.stageResult('sprint', sp);
T('F3-5 스피드 — 8문항 기준 정답률, 문항당 7초', ss.stats.asked === 8 && ss.stats.limit === 56, JSON.stringify(ss.stats));

var bl = G.balloon(sci);
bl.state.hits = 6; bl.state.wrongs = 2; bl.state.lost = 1; bl.state.bestStreak = 4;
var bs = G.stageResult('balloon', bl);
T('F3-6 풍선 — 맞힘·오답·놓침으로 정답률', bs.stats.asked === 9 && bs.stats.timeouts === 1 && bs.stats.correct === 6, JSON.stringify(bs.stats));

var mem = G.memory(sci);
mem.state.matched = 6; mem.state.misses = 1;
var ms2 = G.stageResult('memory', mem);
T('F3-7 카드 뒤집기 — 6쌍·헛질 1번이면 콤보 0.9 이상', ms2.stats.correct === 6 && ms2.combo >= 90, JSON.stringify(ms2));

var hg = G.hangman(sci);
hg.state.solved = 4; hg.state.failed = 1; hg.state.cleanWords = 3;
var hs = G.stageResult('hangman', hg);
T('F3-8 행맨 — 노미스 단어 비율이 콤보 보너스', Math.abs(hs.combo - 60) <= 1, JSON.stringify(hs));
T('F3-9 행맨 — 단어마다 10초(10단어면 100초)', hs.stats.limit === hg.state.words.length * 10, hs.stats.limit);

var ttt = G.tictactoe(sci);
ttt.state.correct = 3; ttt.state.wrong = 1; ttt.state.rounds = 4; ttt.state.result = 'win';
var tts = G.stageResult('tictactoe', ttt);
T('F3-10 틱택토 — 이기면 콤보 만점', tts.combo === 100 && tts.stats.asked === 4, JSON.stringify(tts));

/* 모든 게임을 '그냥 끝낸' 상태로도 0~1,000 안에 들어온다 */
['match','timeline','sprint','balloon','memory','hangman','tictactoe'].forEach(function(t){
  var g = G[t](his);
  var r = G.stageResult(t, g);
  T('F3-11 ' + t + ' 시작 직후 점수도 범위 안', r.total >= 0 && r.total <= 1000 && r.name.length > 0, r.total);
});

/* ---------- 4. 랭킹 ---------- */
G.rankSave('his-prehistory', { sid: 's1', name: '가', total: 4000, cleared: 5, stages: 7, seconds: 400 });
G.rankSave('his-prehistory', { sid: 's2', name: '나', total: 6500, cleared: 7, stages: 7, seconds: 500 });
G.rankSave('his-prehistory', { sid: 's1', name: '가', total: 3000, cleared: 4, stages: 7, seconds: 100 });
var top = G.rankTop('his-prehistory', 5);
T('F4-1 총점 높은 순', top.length === 2 && top[0].sid === 's2' && top[1].sid === 's1', JSON.stringify(top));
T('F4-2 같은 학생은 최고 기록만 남는다', G.rankMine('his-prehistory', 's1').total === 4000, JSON.stringify(G.rankMine('his-prehistory','s1')));
T('F4-3 내 순위', G.rankRankOf('his-prehistory', 's2') === 1 && G.rankRankOf('his-prehistory', 's1') === 2);
G.rankSave('his-prehistory', { sid: 's1', name: '가', total: 7000, cleared: 7, stages: 7, seconds: 90 });
T('F4-4 더 좋은 기록이면 갱신 + 1위', G.rankTop('his-prehistory', 1)[0].sid === 's1');
T('F4-5 다른 단원은 따로', G.rankTop('sci-matter', 5).length === 0);
"""

ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "끝판왕 점수 밸런스·랭킹 엔진")
sys.exit(0 if ok else 1)

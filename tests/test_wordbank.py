# -*- coding: utf-8 -*-
"""개념어 단어 상자 — 2차 빈칸·3차 X 바른 답의 보기에 정답이 반드시 들어 있고,
나머지 보기가 정답과 같은 유형(숫자·단위·기호 / 서술어 / 명사)인지 전수 검사."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H  # noqa: E402

ctx = H.new_ctx(with_dom=False)
ctx.eval(H.RUNNER)

TEST_JS = r"""
var U = window.KOR_UNITS, W = window.KorUtil;
var ids = Object.keys(U);
var blankTotal = 0, fixTotal = 0, tenFull = 0;
var missing = [], over = [], dup = [], unstable = [], mixed = [], ownMissing = [];
var unsorted = [], tooSmall = [];

function audit(u, item, answer, own, tag) {
  var bank = W.wordBank(u, item, tag === 'fix' ? answer : undefined);
  var kind = W.wordKind(answer);
  if (!bank.length) missing.push(item.id + ':빈 상자');
  if (bank.indexOf(answer) < 0) missing.push(item.id + ':' + answer);
  if (bank.length > 10) over.push(item.id + ':' + bank.length);
  if (bank.length < 4) tooSmall.push(item.id + ':' + bank.length);
  if (bank.length === 10) tenFull += 1;
  var keys = bank.map(function (x) { return W.norm(x); });
  keys.forEach(function (k, i) { if (keys.indexOf(k) !== i) dup.push(item.id + ':' + bank[i]); });
  if (W.wordBank(u, item, tag === 'fix' ? answer : undefined).join('|') !== bank.join('|')) unstable.push(item.id);
  for (var bi = 1; bi < bank.length; bi++) {
    if (W.koCompare(bank[bi - 1], bank[bi]) > 0) unsorted.push(item.id + ': ' + bank[bi - 1] + ' > ' + bank[bi]);
  }
  /* 이 문항의 오답 3개는 언제나 포함 */
  own.forEach(function (c) { if (bank.indexOf(c) < 0) ownMissing.push(item.id + ':' + c); });
  /* 그 문항의 오답 3개를 뺸 다른 보기는 정답과 같은 유형이어야 함 */
  var ownKeys = own.map(function (c) { return W.norm(c); });
  bank.forEach(function (c) {
    if (ownKeys.indexOf(W.norm(c)) >= 0) return;
    if (W.wordKind(c) !== kind) mixed.push(item.id + ': ' + c + '(' + W.wordKind(c) + ') vs ' + answer + '(' + kind + ')');
  });
  return bank;
}

ids.forEach(function (id) {
  var u = U[id];
  (u.blanks || []).forEach(function (b) {
    blankTotal += 1;
    audit(u, b, b.answer, (b.choices || []).slice(0, 3), 'blank');
  });
  (u.ox || []).forEach(function (o) {
    if (!o.fix || !o.fix.answer) return;
    fixTotal += 1;
    audit(u, o, o.fix.answer, ((o.fix && o.fix.choices) || []).slice(0, 3), 'fix');
  });
});

T('9-1 빈칸 문항 전수', blankTotal >= 108, blankTotal);
T('9-2 X 바른 답 문항 전수', fixTotal >= 36, fixTotal);
T('9-3 모든 문항의 정답이 단어 상자 안에 있음', missing.length === 0, missing.slice(0, 12).join(', '));
T('9-4 단어 상자는 최대 10개', over.length === 0, over.slice(0, 12).join(', '));
T('9-5 단어 상자 중복 없음', dup.length === 0, dup.slice(0, 12).join(', '));
T('9-6 정답 + 그 문항 오답 3개는 항상 포함', ownMissing.length === 0, ownMissing.slice(0, 12).join(', '));
T('9-7 같은 문항은 늘 같은 순서(새로 그려도 안 바뀜)', unstable.length === 0, unstable.slice(0, 12).join(', '));
T('9-8 보기가 가나다순으로 정렬됨', unsorted.length === 0, unsorted.slice(0, 8).join(' | '));
T('9-9 오답 3개 밖의 보기는 정답과 같은 유형만', mixed.length === 0, mixed.slice(0, 8).join(' | '));
T('9-10 최소한 정답+오답 3개는 늘 보임', tooSmall.length === 0, tooSmall.slice(0, 12).join(', '));
T('9-11 열 칸을 채우는 문항이 대부분', tenFull >= (blankTotal + fixTotal) * 0.7, tenFull + '/' + (blankTotal + fixTotal));

/* 유형 판정 — 숫자/단위/기호 · 서술어 · 명사 */
T("9-12 해 숫자 676년은 숫자 유형", W.wordKind('676년') === 'num', W.wordKind('676년'));
T("9-13 단위 12Ω는 숫자 유형", W.wordKind('12Ω') === 'num', W.wordKind('12Ω'));
T("9-14 기호 A·Ω·V=IR는 숫자 유형", ['A', 'Ω', 'V=IR', '1 kWh'].every(function (x) { return W.wordKind(x) === 'num'; }),
  ['A', 'Ω', 'V=IR', '1 kWh'].map(W.wordKind).join(','));
T("9-15 서술어 증가한다·배우는·비판적으로는 서술어 유형",
  ['증가한다', '배우는', '비판적으로', '밤낮으로'].every(function (x) { return W.wordKind(x) === 'verb'; }),
  ['증가한다', '배우는', '비판적으로', '밤낮으로'].map(W.wordKind).join(','));
T("9-16 명사 단백질·언어·8조법은 명사 유형",
  ['단백질', '언어', '8조법', '훈요10조'].every(function (x) { return W.wordKind(x) === 'noun'; }),
  ['단백질', '언어', '8조법', '훈요10조'].map(W.wordKind).join(','));

/* 실제 문항별 — 숫자·서술어 문항에 명사가 섞이지 않는다 */
function bankOf(unitId, pred, kind) {
  var u = U[unitId], found = null;
  (u.blanks || []).forEach(function (b) { if (!found && pred(b)) found = b; });
  return found ? { item: found, bank: W.wordBank(u, found) } : null;
}
var numQ = bankOf('sci-electric', function (b) { return W.wordKind(b.answer) === 'num' && (b.choices || []).length === 3; });
T('9-17 숫자 문항 보기 전부 숫자·단위·기호',
  !!numQ && numQ.bank.every(function (c) { return W.wordKind(c) === 'num'; }),
  numQ ? numQ.item.answer + ' → ' + numQ.bank.join(' / ') : '숫자 문항 없음');
var verbQ = bankOf('sci-matter', function (b) { return b.answer === '증가한다'; });
T('9-18 서술어 문항 보기에 명사 없음',
  !!verbQ && verbQ.bank.every(function (c) { return W.wordKind(c) === 'verb'; }),
  verbQ ? verbQ.bank.join(' / ') : '문항 없음');

/* 개념어가 적거나 결이 맞는 후보가 모자란 단원 — 억지로 채우지 않음 */
var tiny = { id: 'tiny', blanks: [{ id: 't-b1', answer: '광합성', choices: ['호흡', '증산'] }], ox: [], concepts: [] };
var bankT = W.wordBank(tiny, tiny.blanks[0]);
T('9-19 후보가 적으면 있는 만큼만', bankT.length === 3 && bankT.indexOf('광합성') >= 0, bankT.join(' / '));
var numTiny = { id: 'tn', blanks: [{ id: 't-b2', answer: '676년', choices: ['698년', '660년'] }], ox: [], concepts: [] };
var bankN = W.wordBank(numTiny, numTiny.blanks[0]);
T('9-20 숫자 문항은 숫자 보기만', bankN.length === 3 && bankN.indexOf('676년') >= 0, bankN.join(' / '));
var mixUnit = {
  id: 'mx',
  blanks: [
    { id: 'm-b1', answer: '증가한다', choices: ['감소한다', '일정하다'] },
    { id: 'm-b2', answer: '사회화', choices: ['개인화'] },
    { id: 'm-b3', answer: '676년', choices: ['698년'] }
  ],
  ox: [], concepts: [{ h: 'x', b: '', terms: [{ t: '가족' }, { t: '배우는' }] }]
};
var mixedBank = W.wordBank(mixUnit, mixUnit.blanks[0]);
T('9-21 서술어 문항에 명사·숫자가 섞이지 않음',
  mixedBank.every(function (c) { return W.wordKind(c) === 'verb'; }), mixedBank.join(' / '));
T('9-22 빈 인자 안전', W.wordBank(null, null).length === 0 && W.wordBank(U['soc-socialization'], null).length === 0);

/* 가나다순 정렬 확인 — 한국어 사전순(자모 순서), 숫자·기호는 앞 */
var sortedSample = W.wordBank(U['soc-socialization'], U['soc-socialization'].blanks[0]);
T("9-23 가나다순 표본", sortedSample.length > 0, sortedSample.join(' / '));
T("9-24 가<나<다<라 순서", W.koCompare('가족', '나무') < 0 && W.koCompare('나무', '다람쥐') < 0 && W.koCompare('다람쥐', '라면') < 0);
T('9-25 같은 단어는 0', W.koCompare('사회화', '사회화') === 0);
T('9-26 숫자·기호가 한글보다 앞', W.koCompare('8조법', '가족') < 0, W.koCompare('8조법', '가족'));
T('9-27 정답이 맨 앞에 고정되지 않음(위치로 못 찍음)',
  Object.keys(U).some(function (id) {
    return (U[id].blanks || []).some(function (b) { var k = W.wordBank(U[id], b); return k.length > 3 && k[0] !== b.answer; });
  }));
"""

ctx.eval(TEST_JS)
H.pump(ctx)
ok = H.report(H.collect(ctx), "개념어 단어 상자")
sys.exit(0 if ok else 1)

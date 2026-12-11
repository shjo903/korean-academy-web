/* 국어끝판왕 5단계 학습 엔진 — 화면(DOM)을 전혀 모르는 순수 로직.
   단계: 1차 교과서(오개념/딜레마 → 개념 카드) → 2차 빈칸 → 3차 선지 쪼개기 OX(+X 바른 답)
          → 4차 5지선다 + 4단계 오답 스테퍼(+관련 OX·1줄 인출) → 5차 서술형 키워드 채점
   각 동작은 { ok, feedback, advance } 를 돌려주고, 채점 1건마다 event 를 남긴다.
   event 는 화면이 Store.submitAttempt 로 보내 학습기록이 된다. */
window.KorLesson = function (unit) {
  var U = window.KorUtil;
  if (!unit) throw new Error('unit_required');

  var S = null;

  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function ids(list) { return (list || []).map(function (x) { return x.id; }); }
  function find(list, id) {
    for (var i = 0; i < (list || []).length; i++) if (list[i].id === id) return list[i];
    return null;
  }
  function levelRank(level) {
    var map = { '하': 1, '중하': 2, '중': 3, '중상': 4, '상': 5 };
    return map[String(level || '중')] || 3;
  }
  function causeList() { return window.KOR_CAUSES || []; }

  function fresh() {
    var st = {
      stage: 'hook',
      startedAt: new Date().toISOString(),
      finishedAt: null,
      hook: { answered: false, ok: false, tries: 0 },
      concept: { idx: 0, viewed: {} },
      blank: { queue: ids(unit.blanks), pos: 0, tries: {}, requeued: {}, passed: 0, wrong: 0 },
      ox: { idx: 0, phase: 'ask', tries: 0, fixTries: 0, passed: 0, wrong: 0 },
      mc: { idx: 0, phase: 'ask', tries: 0, hint: 0, hintMiss: 0, split: {}, splitMiss: 0,
            cause: '', whatIfOk: false, related: [], rqi: 0, recallOk: false, solvedBy: '' },
      essay: { idx: 0, tries: 0, passed: 0, wrong: 0 },
      streak: 0,
      alerts: [],
      /* 단계별 '한 번도 안 틀림' 여부 — 단계를 끝낼 때 만점 측하(100)를 띄우는 데 쓴다 */
      clean: { blank: true, ox: true, mc: true, essay: true },
      celebrate: [],
      stats: { correct: 0, wrong: 0, mainCorrect: 0, mainWrong: 0, byKind: {} }
    };
    return st;
  }

  function log(kind, item, ok, extra) {
    var ev = {
      course: unit.id, type_id: unit.id, item_id: item ? item.id : (unit.id + '-' + kind),
      kind: kind, fmt: extra && extra.fmt ? extra.fmt : kind,
      is_correct: !!ok, answer_value: extra && extra.value !== undefined ? extra.value : (ok ? '정답' : '오답'),
      answer_text: extra && extra.answer !== undefined ? extra.answer : '',
      tries: (extra && extra.tries) || 1,
      seconds: (extra && extra.seconds) || 0,
      level: item && item.level ? item.level : '',
      cause: (extra && extra.cause) || '',
      hint_level: (extra && extra.hint_level) || 0,
      timed_out: !!(extra && extra.timedOut)
    };
    S.stats.byKind[kind] = S.stats.byKind[kind] || { correct: 0, wrong: 0 };
    if (ok) { S.stats.correct += 1; S.stats.byKind[kind].correct += 1; }
    else { S.stats.wrong += 1; S.stats.byKind[kind].wrong += 1; }
    if (kind === 'mc' || kind === 'step3' || kind === 'twin') {
      if (ok) S.stats.mainCorrect += 1; else S.stats.mainWrong += 1;
    }
    if (kind === 'mc') {
      if (ok) S.streak = 0;
      else {
        S.streak += 1;
        if (S.streak >= 3) S.alerts.push({ kind: 'streak_wrong_3', data: { count: S.streak, item: ev.item_id } });
      }
    }
    return ev;
  }

  /* ---------------- 단계 진행 ---------------- */
  function isEmptySection(name) {
    if (name === 'concept') return !(unit.concepts || []).length;
    if (name === 'blank') return !(unit.blanks || []).length;
    if (name === 'ox') return !(unit.ox || []).length;
    if (name === 'mc') return !(unit.mc || []).length;
    if (name === 'essay') return !(unit.essay || []).length;
    return false;
  }
  var ORDER = ['hook', 'concept', 'blank', 'ox', 'mc', 'essay', 'done'];
  var STAGE_NAME = { blank: '2차 빈칸', ox: '3차 OX', mc: '4차 5지선다', essay: '5차 서술형' };
  function markWrong(stage) { if (S.clean[stage] !== undefined) S.clean[stage] = false; }
  function moveStage() {
    var from = S.stage;
    var i = ORDER.indexOf(from);
    for (var j = i + 1; j < ORDER.length; j++) {
      if (ORDER[j] === 'done') { S.stage = 'done'; S.finishedAt = new Date().toISOString(); break; }
      if (!isEmptySection(ORDER[j])) { S.stage = ORDER[j]; break; }
    }
    if (S.stage === from) S.stage = 'done';   /* 방어: 다음 단계를 못 찾으면 종료 */
    /* 방금 끝낸 단계를 한 번도 안 틀렸으면 축하 목록에 올린다 */
    if (from !== S.stage && S.clean[from] === true && !isEmptySection(from) && STAGE_NAME[from]) {
      S.celebrate.push({ stage: from, label: STAGE_NAME[from] });
    }
  }

  /* ---------------- 1차 훅(오개념/딜레마) ---------------- */
  function answerHook(choice) {
    if (S.stage !== 'hook' || S.hook.answered) return { ok: false, advance: 'stay' };
    var h = unit.hook;
    var ok = !!choice === !!h.answer;
    S.hook.answered = true; S.hook.ok = ok; S.hook.tries += 1;
    var isOx = !h.options || (h.options[0] === 'O' && h.options[1] === 'X');
    var label = isOx ? (h.answer ? 'O' : 'X') : h.options[h.answer ? 0 : 1];
    var ev = log('hook', h, ok, { fmt: isOx ? 'ox' : 'choice', value: isOx ? (choice ? 'O' : 'X') : String(choice ? 1 : 2),
                                  answer: isOx ? (h.answer ? 'O' : 'X') : String(h.answer ? 1 : 2) });
    return {
      ok: ok, event: ev, advance: 'stay',
      feedback: {
        title: ok ? '정확합니다!' : '여기서 한 번 걸리는 지점이에요',
        verdict: ok ? '맞았어요' : '아쉬워요',
        answer: label,
        why: h.why || '',
        counter: h.counter || '',
        next: '개념 카드로 들어가요'
      }
    };
  }

  /* ---------------- 개념 카드 ---------------- */
  function conceptCard() {
    var list = unit.concepts || [];
    return list[S.concept.idx] || null;
  }
  function markConceptSeen() {
    if (S.stage !== 'concept') return;
    S.concept.viewed[S.concept.idx] = true;
  }
  function nextConcept() {
    if (S.stage !== 'concept') return { advance: 'stay' };
    S.concept.idx += 1;
    if (S.concept.idx >= (unit.concepts || []).length) {
      var ev = null;
      moveStage();
      return { advance: 'stage', event: ev, stage: S.stage };
    }
    return { advance: 'next' };
  }

  /* ---------------- 2차 빈칸 ---------------- */
  function blankItem() {
    var q = S.blank.queue;
    if (S.blank.pos >= q.length) return null;
    return find(unit.blanks, q[S.blank.pos]);
  }
  function answerBlank(value) {
    if (S.stage !== 'blank') return { ok: false, advance: 'stay' };
    var it = blankItem();
    if (!it) return { ok: true, advance: 'stage' };
    S.blank.tries[it.id] = (S.blank.tries[it.id] || 0) + 1;
    var ok = U.answerMatch(value, it.answer, it.accept);
    var ev = log('blank', it, ok, { fmt: 'blank', value: value, answer: it.answer, tries: S.blank.tries[it.id] });
    if (ok) {
      S.blank.passed += 1;
      return {
        ok: true, event: ev, advance: 'stay',
        feedback: { title: '정답!', verdict: '통과', answer: it.answer, why: it.sol || '', tip: it.tip || '', next: '다음 빈칸' }
      };
    }
    S.blank.wrong += 1;
    markWrong('blank');
    var canRequeue = !S.blank.requeued[it.id];
    if (canRequeue) { S.blank.requeued[it.id] = true; S.blank.queue.push(it.id); }
    return {
      ok: false, event: ev, advance: 'stay',
      feedback: { title: '한 번 더 볼 문장이에요', verdict: '오답', answer: it.answer, why: it.sol || '', tip: it.tip || '',
                  requeued: canRequeue, next: canRequeue ? '뒤에서 다시 만나요' : '해설을 보고 넘어가요' }
    };
  }
  function nextBlank() {
    if (S.stage !== 'blank') return { advance: 'stay' };
    S.blank.pos += 1;
    if (S.blank.pos >= S.blank.queue.length) { moveStage(); return { advance: 'stage', stage: S.stage }; }
    return { advance: 'next' };
  }
  /* 2026-12-11 원장님 지시 — "국과사도 그렇게 가도 되겠네" · "오답이 여러번이면 자동으로 본문 다시보기".
     빈칸을 0번으로 되돌린다 — [본문 보기]를 열거나, 오답이 3회 쌓였을 때 부른다. */
  function resetBlank() {
    if (S.stage !== 'blank') return { advance: 'stay' };
    S.blank.queue = ids(unit.blanks);
    S.blank.pos = 0;
    S.blank.tries = {};
    S.blank.requeued = {};
    S.blank.passed = 0;
    S.blank.wrong = 0;
    S.clean.blank = false;          /* 본문을 다시 봤으니 이 단계 만점은 아니다 */
    return { advance: 'stay', reset: true };
  }

  /* ---------------- 3차 선지 쪼개기 OX ---------------- */
  function oxItem() { return (unit.ox || [])[S.ox.idx] || null; }
  function answerOx(choice) {
    if (S.stage !== 'ox') return { ok: false, advance: 'stay' };
    var it = oxItem();
    if (!it) { moveStage(); return { ok: true, advance: 'stage', stage: S.stage }; }
    if (S.ox.phase !== 'ask') return { ok: false, advance: 'stay' };
    S.ox.tries += 1;
    var picked = !!choice, truth = !!it.answer;
    var ok = picked === truth;
    var ev = log('ox', it, ok, { fmt: 'ox', value: picked ? 'O' : 'X', answer: truth ? 'O' : 'X', tries: S.ox.tries });
    if (ok) {
      if (truth === false) {
        /* X 를 맞혔어도 진짜 바른 답을 아는지 그 자리에서 빈칸으로 확인한다 (1+1 세트) */
        S.ox.phase = 'fix';
        return {
          ok: true, event: ev, advance: 'stay',
          feedback: { title: 'X — 맞아요. 그런데 진짜 바른 답을 알고 있나요?', verdict: '바른 답 확인',
                      why: it.why || '', fix: it.fix || null, next: '바른 답을 채워요' }
        };
      }
      S.ox.passed += 1;
      S.ox.phase = 'done';
      return { ok: true, event: ev, advance: 'stay',
               feedback: { title: 'O — 통과!', verdict: '정답', why: it.why || '', next: '다음 선지' } };
    }
    S.ox.wrong += 1;
    markWrong('ox');
    if (S.ox.tries >= 2) S.ox.phase = 'fail';
    return {
      ok: false, event: ev, advance: 'stay',
      feedback: { title: '여기가 함정이에요', verdict: '오답', answer: truth ? 'O' : 'X', why: it.why || '',
                  retry: S.ox.tries < 2, next: S.ox.tries < 2 ? '설명을 보고 한 번 더' : '해설을 보고 넘어가요' }
    };
  }
  function answerFix(value) {
    if (S.stage !== 'ox' || S.ox.phase !== 'fix') return { ok: false, advance: 'stay' };
    var it = oxItem();
    var fix = it.fix || {};
    S.ox.fixTries += 1;
    var ok = U.answerMatch(value, fix.answer, fix.accept);
    var ev = log('ox_fix', { id: it.id + '-fix', level: it.level }, ok,
                 { fmt: 'blank', value: value, answer: fix.answer, tries: S.ox.fixTries });
    if (ok) {
      S.ox.passed += 1;
      S.ox.phase = 'done';
      return { ok: true, event: ev, advance: 'stay',
               feedback: { title: '바른 답까지 확인 완료!', verdict: '완전 통과', answer: fix.answer,
                           why: fix.sol || it.why || '', tip: fix.tip || '', next: '다음 선지' } };
    }
    if (S.ox.fixTries >= 2) S.ox.phase = 'fail';
    markWrong('ox');
    return { ok: false, event: ev, advance: 'stay',
             feedback: { title: '바른 답을 다시 확인해요', verdict: '오답', answer: fix.answer, why: fix.sol || '',
                         retry: S.ox.fixTries < 2, next: S.ox.fixTries < 2 ? '한 번 더' : '해설을 보고 넘어가요' } };
  }
  function nextOx() {
    if (S.stage !== 'ox') return { advance: 'stay' };
    var it = oxItem();
    if (S.ox.phase === 'ask') return { advance: 'stay' };        /* 아직 답하지 않음 */
    if (S.ox.phase === 'fail') { /* 넘어감 */ }
    S.ox.idx += 1;
    S.ox.phase = 'ask'; S.ox.tries = 0; S.ox.fixTries = 0;
    void it;
    if (S.ox.idx >= (unit.ox || []).length) { moveStage(); return { advance: 'stage', stage: S.stage }; }
    return { advance: 'next' };
  }

  /* ---------------- 4차 5지선다 + 4단계 스테퍼 ---------------- */
  function mcItem() { return (unit.mc || [])[S.mc.idx] || null; }
  function resetMcSteps() {
    S.mc.phase = 'ask'; S.mc.tries = 0; S.mc.hint = 0; S.mc.hintMiss = 0;
    S.mc.split = {}; S.mc.splitMiss = 0; S.mc.cause = ''; S.mc.whatIfOk = false;
    S.mc.related = []; S.mc.rqi = 0; S.mc.recallOk = false; S.mc.solvedBy = '';
  }
  function answerMc(idx) {
    if (S.stage !== 'mc') return { ok: false, advance: 'stay' };
    var it = mcItem();
    if (!it) { moveStage(); return { ok: true, advance: 'stage', stage: S.stage }; }
    if (S.mc.phase !== 'ask') return { ok: false, advance: 'stay' };
    S.mc.tries += 1;
    var ok = Number(idx) === Number(it.answerIndex);
    var ev = log('mc', it, ok, { fmt: 'mc', value: String(idx + 1), answer: String(Number(it.answerIndex) + 1), tries: 1 });
    if (ok) {
      S.mc.solvedBy = 'main';
      S.mc.phase = 'done';
      return { ok: true, event: ev, advance: 'stay',
               feedback: { title: '정답!', verdict: '통과', why: it.sol || '', tip: it.tip || '', next: '다음 문제' } };
    }
    /* 오답 → 역질문(중·중상·상) → 선지 쪼개기 */
    S.mc.solvedBy = '';
    markWrong('mc');
    if (levelRank(it.level) >= 3 && it.hint1 && it.hint1.q) {
      S.mc.phase = 'hint';
      return { ok: false, event: ev, advance: 'stay',
               feedback: { title: '정답은 아직이에요. 스스로 한 걸음만 짚어 봐요', verdict: '역질문 1',
                           hint: it.hint1, hintLevel: 1, next: '' } };
    }
    S.mc.phase = 'split';
    return { ok: false, event: ev, advance: 'stay',
             feedback: { title: '정답은 아직이에요. 선지를 하나씩 쪼개 봐요', verdict: '1차 쪼개기',
                         neg: splitNegative(it), split: splitChoices(it), next: '' } };
  }
  function answerHint(idx) {
    if (S.stage !== 'mc' || S.mc.phase !== 'hint') return { ok: false, advance: 'stay' };
    var it = mcItem();
    var h = S.mc.hint === 0 ? it.hint1 : it.hint2;
    var ok = Number(idx) === Number(h.answer);
    var ev = log('hint', { id: it.id + '-hint' + (S.mc.hint + 1), level: it.level }, ok,
                 { fmt: 'mc', value: String(idx + 1), hint_level: S.mc.hint + 1 });
    if (ok) {
      S.mc.hint += 1;
      if (S.mc.hint === 1) {
        S.mc.phase = 'split';
        return { ok: true, event: ev, advance: 'stay',
                 feedback: { title: '좋아요. 이제 선지를 하나씩 쪼개 봐요', verdict: '역질문 통과',
                             neg: splitNegative(it), split: splitChoices(it), next: '' } };
      }
      S.mc.phase = 'split';
      return { ok: true, event: ev, advance: 'stay', feedback: { title: '좋아요', verdict: '역질문 통과', next: '' } };
    }
    S.mc.hintMiss += 1;
    markWrong('mc');
    if (S.mc.hintMiss >= 2) {
      /* 2회 막히면 더 붙잡지 않고 해설 + 선생님 알림 */
      S.mc.phase = 'solution';
      S.alerts.push({ kind: 'step_stuck', data: { item: it.id, stage: 'hint', count: S.mc.hintMiss } });
      return { ok: false, event: ev, advance: 'stay',
               feedback: { title: '여기서는 바로 핵심만 볼게요', verdict: '15초 핵심 해설', answer: String(Number(it.answerIndex) + 1),
                           why: it.sol || '', tip: it.tip || '', solution: true, next: '한 줄만 다시 골라 봐요' } };
    }
    S.mc.hint += 1;
    return { ok: false, event: ev, advance: 'stay',
             feedback: { title: '한 번 더, 다른 각도로', verdict: '역질문 2', hint: it.hint2 || it.hint1, hintLevel: 2, next: '' } };
  }
  /* ---------------- 1차 쪼개기 정오 — 부정형 발문 처리 ----------------
     "옳지 않은 것은 / 틀린 것은 / 아닌 것은 / 거리가 먼 것은 / 관련이 없는 것은 / 보기 어려운 것은"처럼
     부정형으로 묻는 문항은, 정답 선지가 곧 '틀린 설명'이다. 그래서 그 선지는 X, 나머지 네 선지는 O.
     (2026-12-02 제보: 부정문에서 정답 선지에 O를 누르면 오답, X만 눌러야 통과되던 버그) */
  var SPLIT_NEG_RE = /(?:옳지|적절하지|바르지|맞지|알맞지|올바르지)\s*않은\s*(?:것|선지|보기|설명|내용|사례|진술|말)|(?:틀린|잘못된|잘못\s*설명한|거짓인)\s*(?:것|선지|보기|설명|내용|사례|진술|말)|(?:아닌|아니한)\s*(?:것|선지|보기|설명|내용|사례|진술|말)|거리가\s*먼\s*(?:것|선지|보기|설명|내용|사례|진술|말)|(?:관련이|관계가)\s*없는\s*(?:것|선지|보기|설명|내용|사례|진술|말)|무관한\s*(?:것|선지|보기|설명|내용|사례|진술|말)|(?:보기|여기기|생각하기)\s*어려운\s*(?:것|선지|보기|설명|내용|사례|진술|말)|(?:해당하지|속하지)\s*않는\s*(?:것|선지|보기|설명|내용|사례|진술|말)/;

  function splitNegative(it) {
    if (!it) return false;
    if (typeof it.splitNeg === 'boolean') return it.splitNeg;   /* 데이터가 명시하면 그 값을 따른다 */
    return SPLIT_NEG_RE.test(String(it.stem || it.q || ''));
  }
  /* 선지 하나의 정오 — true 면 '맞는 설명(O)', false 면 '틀린 설명(X)' */
  function splitTruth(it, no) {
    if (!it) return false;
    var isAnswer = Number(it.answerIndex) === Number(no);
    return splitNegative(it) ? !isAnswer : isAnswer;
  }
  function splitChoices(it) {
    return (it.choices || []).map(function (c, i) {
      return { no: i, text: c, truth: splitTruth(it, i) };
    });
  }
  function answerSplit(no, truth) {
    if (S.stage !== 'mc' || S.mc.phase !== 'split') return { ok: false, advance: 'stay' };
    var it = mcItem();
    /* 이미 맞힌 선지는 잠근다 — 다시 눌러 뒤집히면 진도가 꺼꾸로 가고 버튼이 먹통처럼 느껴진다 */
    if (S.mc.split[no] && S.mc.split[no].ok) return { ok: true, advance: 'stay', feedback: null, locked: true };
    var real = splitTruth(it, no);
    var picked = !!truth;
    var ok = real === picked;
    S.mc.split[no] = { picked: picked, ok: ok };
    if (ok) {
      var done = Object.keys(S.mc.split).filter(function (k) { return S.mc.split[k].ok; }).length;
      if (done >= (it.choices || []).length) S.mc.phase = 'cause';
      return { ok: true, advance: 'stay', feedback: { title: real ? 'O — 이 선지는 맞는 설명이에요' : 'X — 이 선지는 틀린 설명이에요',
               verdict: '쪼개기', neg: splitNegative(it), why: (it.optionWhy || {})[no] || '',
               done: done, total: (it.choices || []).length } };
    }
    S.mc.splitMiss += 1;
    markWrong('mc');
    return { ok: false, advance: 'stay', feedback: { title: splitNegative(it)
               ? '이 문제는 틀린 설명을 고르는 문제예요 — 이 선지가 옳은 설명인지 다시 봐요'
               : '이 선지의 정오를 다시 봐요', verdict: '다시',
             neg: splitNegative(it), why: (it.optionWhy || {})[no] || '', done: 0, total: (it.choices || []).length } };
  }
  function answerCause(cause) {
    if (S.stage !== 'mc' || S.mc.phase !== 'cause') return { ok: false, advance: 'stay' };
    S.mc.cause = String(cause || '');
    var ev = log('cause', { id: mcItem().id + '-cause', level: mcItem().level }, true,
                 { fmt: 'choice', value: S.mc.cause, cause: S.mc.cause });
    var wi = mcItem().whatIf;
    if (wi && wi.options && wi.options.length) {
      S.mc.phase = 'whatif';
      return { ok: true, event: ev, advance: 'stay', feedback: { title: '오답 원인을 골랐어요. 마지막으로 경우를 바꿔 봐요',
               verdict: '2차 되묻기', whatIf: wi, next: '' } };
    }
    S.mc.phase = 'retry';
    return { ok: true, event: ev, advance: 'stay', feedback: { title: '이제 같은 문제를 다시 풀어 봐요', verdict: '3차 다시 풀기', next: '' } };
  }
  function answerWhatIf(idx) {
    if (S.stage !== 'mc' || S.mc.phase !== 'whatif') return { ok: false, advance: 'stay' };
    var it = mcItem(), wi = it.whatIf;
    var ok = Number(idx) === Number(wi.answer);
    S.mc.whatIfOk = ok;
    if (!ok) markWrong('mc');
    var ev = log('whatif', { id: it.id + '-whatif', level: it.level }, ok, { fmt: 'mc', value: String(idx + 1) });
    S.mc.phase = 'retry';
    return { ok: ok, event: ev, advance: 'stay',
             feedback: { title: ok ? '경우를 바꿔도 헷갈리지 않네요' : '경우를 바꾸면 답도 달라져요',
                         verdict: ok ? '통과' : '확인', answer: wi.options[wi.answer], why: wi.why || '',
                         next: '같은 문제를 다시 풀어 봐요' } };
  }
  function answerStep3(idx) {
    if (S.stage !== 'mc' || S.mc.phase !== 'retry') return { ok: false, advance: 'stay' };
    var it = mcItem();
    var ok = Number(idx) === Number(it.answerIndex);
    if (!ok) markWrong('mc');
    var ev = log('step3', it, ok, { fmt: 'mc', value: String(idx + 1), answer: String(Number(it.answerIndex) + 1), tries: 2 });
    if (ok) {
      S.mc.solvedBy = 'retry';
      startRelated(it);
      return { ok: true, event: ev, advance: 'stay', feedback: { title: '다시 풀어서 맞혔어요!', verdict: '3차 통과',
               why: it.sol || '', tip: it.tip || '', next: '관련 OX로 굳혀요' } };
    }
    if (it.twin) {
      S.mc.phase = 'twin';
      return { ok: false, event: ev, advance: 'stay', feedback: { title: '한 번 더 다른 문제로 확인해요', verdict: '4차 쌍둥이',
               twin: it.twin, next: '' } };
    }
    S.mc.phase = 'solution';
    S.alerts.push({ kind: 'step_stuck', data: { item: it.id, stage: 'retry', count: 2 } });
    return { ok: false, event: ev, advance: 'stay', feedback: { title: '핵심 해설로 정리할게요', verdict: '해설',
             answer: String(Number(it.answerIndex) + 1), why: it.sol || '', tip: it.tip || '', solution: true, next: '한 줄 인출' } };
  }
  function answerTwin(idx) {
    if (S.stage !== 'mc' || S.mc.phase !== 'twin') return { ok: false, advance: 'stay' };
    var it = mcItem(), tw = it.twin;
    var ok = Number(idx) === Number(tw.answerIndex);
    if (!ok) markWrong('mc');
    var ev = log('twin', { id: it.id + '-twin', level: it.level }, ok,
                 { fmt: 'mc', value: String(idx + 1), answer: String(Number(tw.answerIndex) + 1) });
    if (ok) {
      S.mc.solvedBy = 'twin';
      startRelated(it);
      return { ok: true, event: ev, advance: 'stay', feedback: { title: '쌍둥이 문제까지 통과!', verdict: '4차 통과',
               why: tw.sol || '', next: '관련 OX로 굳혀요' } };
    }
    S.mc.phase = 'solution';
    S.alerts.push({ kind: 'step_stuck', data: { item: it.id, stage: 'twin', count: 2 } });
    return { ok: false, event: ev, advance: 'stay', feedback: { title: '핵심만 정리하고 넘어갈게요', verdict: '해설',
             answer: String(Number(tw.answerIndex) + 1), why: tw.sol || it.sol || '', solution: true, next: '한 줄 인출' } };
  }
  function startRelated(it) {
    var rel = it.oxSet && it.oxSet.length ? it.oxSet
      : (unit.ox || []).slice(0, 5).map(function (o) { return { text: o.text, answer: o.answer, why: o.why }; });
    S.mc.related = rel.slice(0, 6);
    S.mc.rqi = 0;
    S.mc.phase = S.mc.related.length ? 'related' : (it.recall ? 'recall' : 'done');
  }
  function answerRelated(choice) {
    if (S.stage !== 'mc' || S.mc.phase !== 'related') return { ok: false, advance: 'stay' };
    var it = mcItem();
    var q = S.mc.related[S.mc.rqi];
    var ok = !!choice === !!q.answer;
    var ev = log('related_ox', { id: it.id + '-rel' + (S.mc.rqi + 1), level: it.level }, ok,
                 { fmt: 'ox', value: choice ? 'O' : 'X', answer: q.answer ? 'O' : 'X' });
    if (ok) S.mc.rqi += 1;
    var left = S.mc.related.length - S.mc.rqi;
    if (!ok) markWrong('mc');
    if (S.mc.rqi >= S.mc.related.length) {
      S.mc.phase = it.recall ? 'recall' : 'done';
    }
    return { ok: ok, event: ev, advance: 'stay',
             feedback: { title: ok ? '정확해요' : '이 OX가 함정이에요', verdict: ok ? '통과' : '오답',
                         answer: q.answer ? 'O' : 'X', why: q.why || '', left: left,
                         next: left ? '관련 OX ' + left + '개 남음' : (it.recall ? '한 줄 인출' : '다음 문제') } };
  }
  function answerRecall(idx) {
    if (S.stage !== 'mc' || S.mc.phase !== 'recall') return { ok: false, advance: 'stay' };
    var it = mcItem(), rc = it.recall;
    var ok = Number(idx) === Number(rc.answer);
    S.mc.recallOk = ok;
    if (!ok) markWrong('mc');
    var ev = log('recall', { id: it.id + '-recall', level: it.level }, ok, { fmt: 'mc', value: String(idx + 1) });
    S.mc.phase = 'done';
    return { ok: ok, event: ev, advance: 'stay',
             feedback: { title: ok ? '출발점을 정확히 짚었어요' : '출발점만 다시 기억해요', verdict: ok ? '통과' : '확인',
                         answer: rc.options[rc.answer], why: rc.why || '', next: '다음 문제' } };
  }
  /* 2026-12-06 사용자 지시 — "해설볼때도 자동 넘김되어야됨"
     지금 상태에서 [다음]이 실제로 다음 문제·단계로 넘어갈 수 있는지(상태를 바꾸지 않고) 알려 준다.
     해설·오답 화면에서도 자동 넘김을 걸어도 되는지 판단하는 데 쓴다. */
  function canNext() {
    if (!S) return false;
    if (S.stage === 'hook') return !!S.hook.answered;
    if (S.stage === 'concept') return true;
    if (S.stage === 'blank') return true;
    if (S.stage === 'ox') return S.ox.phase === 'done' || S.ox.phase === 'fail';
    if (S.stage === 'mc') return S.mc.phase === 'done' || S.mc.phase === 'solution' || S.mc.phase === 'fail';
    if (S.stage === 'essay') return S.essay.idx + 1 < (unit.essay || []).length;   /* 마지막은 리포트 */
    return false;
  }
  function nextMc() {
    if (S.stage !== 'mc') return { advance: 'stay' };
    /* 해설을 본 뒤에는 1줄 인출 체크를 한 번 더 한다 */
    if (S.mc.phase === 'solution') {
      var cur = mcItem();
      if (cur && cur.recall && !S.mc.recallOk) { S.mc.phase = 'recall'; return { advance: 'next' }; }
    }
    if (S.mc.phase !== 'done' && S.mc.phase !== 'solution' && S.mc.phase !== 'fail') return { advance: 'stay' };
    S.mc.idx += 1;
    resetMcSteps();
    if (S.mc.idx >= (unit.mc || []).length) { moveStage(); return { advance: 'stage', stage: S.stage }; }
    return { advance: 'next' };
  }

  /* ---------------- 5차 서술형 ---------------- */
  function essayItem() { return (unit.essay || [])[S.essay.idx] || null; }
  function gradeEssay(text) {
    var it = essayItem();
    var body = String(text || '').trim();
    var keys = it.keywords || [];
    var matched = [], missing = [];
    keys.forEach(function (k) {
      if (U.hasKeyword(body, k.k, k.aliases)) matched.push(k.k); else missing.push(k);
    });
    var lengthOk = body.length >= (it.minLength || 20);
    var ok = missing.length === 0 && lengthOk;
    return { matched: matched, missing: missing, lengthOk: lengthOk, ok: ok, body: body };
  }
  function answerEssay(text) {
    if (S.stage !== 'essay') return { ok: false, advance: 'stay' };
    var it = essayItem();
    if (!it) { moveStage(); return { ok: true, advance: 'stage', stage: S.stage }; }
    var g = gradeEssay(text);
    S.essay.tries += 1;
    var ev = log('essay', it, g.ok, { fmt: 'essay', value: String(g.matched.length) + '/' + String((it.keywords || []).length),
                 answer: g.body, tries: S.essay.tries });
    if (g.ok) { S.essay.passed += 1; }
    else { S.essay.wrong += 1; markWrong('essay'); }
    return {
      ok: g.ok, event: ev, advance: 'stay',
      feedback: {
        title: g.ok ? '필수 키워드를 모두 담았어요!' : '빠진 키워드가 있어요',
        verdict: g.ok ? '통과' : '다시 다듬기',
        matched: g.matched, missing: g.missing, lengthOk: g.lengthOk, keywords: (it.keywords || []).slice(),
        model: it.model || '', conditions: it.conditions || [],
        next: g.ok ? '다음 서술형' : '모범답안과 비교해 다시 써 봐요'
      }
    };
  }
  function nextEssay() {
    if (S.stage !== 'essay') return { advance: 'stay' };
    S.essay.idx += 1;
    if (S.essay.idx >= (unit.essay || []).length) { moveStage(); return { advance: 'stage', stage: S.stage }; }
    return { advance: 'next' };
  }

  /* ---------------- 제한시간 초과 — 지금 문항을 자동 오답 처리 ----------------
     화면 타이머가 0초가 되면 부른다. 채점 이벤트에는 timed_out=true 가 남는다.
     이미 채점된 문항이면 null 을 돌려 아무 일도 하지 않는다(0초 재타임아웃 방지). */
  function timeout(seconds) {
    var sec = Number(seconds) || 0;
    var extra = { seconds: sec, timedOut: true };
    markWrong(S.stage);                    /* 시간 초과도 '틀림' — 단계 만점 측하에서 빠진다 */
    if (S.stage === 'hook') {
      if (S.hook.answered) return null;
      var h = unit.hook;
      S.hook.answered = true; S.hook.ok = false; S.hook.tries += 1;
      var isOx = !h.options || (h.options[0] === 'O' && h.options[1] === 'X');
      var label = isOx ? (h.answer ? 'O' : 'X') : h.options[h.answer ? 0 : 1];
      extra.fmt = isOx ? 'ox' : 'choice'; extra.value = 'timeout'; extra.answer = label;
      var evH = log('hook', h, false, extra);
      return { ok: false, event: evH, advance: 'stay', timedOut: true,
               feedback: { title: '⏱ 시간 초과', verdict: '자동 오답', answer: label, why: h.why || '',
                           counter: h.counter || '', timeout: true, next: '개념 카드로' } };
    }
    if (S.stage === 'blank') {
      var it = blankItem();
      if (!it) return null;
      S.blank.tries[it.id] = (S.blank.tries[it.id] || 0) + 1;
      S.blank.wrong += 1;
      extra.fmt = 'blank'; extra.value = ''; extra.answer = it.answer; extra.tries = S.blank.tries[it.id];
      var evB = log('blank', it, false, extra);
      return { ok: false, event: evB, advance: 'stay', timedOut: true,
               feedback: { title: '⏱ 시간 초과', verdict: '자동 오답', answer: it.answer, why: it.sol || '',
                           tip: it.tip || '', timeout: true, next: '다음 빈칸' } };
    }
    if (S.stage === 'ox') {
      var oi = oxItem();
      if (!oi) return null;
      if (S.ox.phase === 'ask') {
        S.ox.tries += 1; S.ox.wrong += 1; S.ox.phase = 'fail';
        extra.fmt = 'ox'; extra.value = 'timeout'; extra.answer = oi.answer ? 'O' : 'X'; extra.tries = S.ox.tries;
        var evO = log('ox', oi, false, extra);
        return { ok: false, event: evO, advance: 'stay', timedOut: true,
                 feedback: { title: '⏱ 시간 초과', verdict: '자동 오답', answer: oi.answer ? 'O' : 'X',
                             why: oi.why || '', timeout: true, next: '다음 선지' } };
      }
      if (S.ox.phase === 'fix') {
        var fix = oi.fix || {};
        S.ox.fixTries += 1; S.ox.phase = 'fail';
        extra.fmt = 'blank'; extra.value = ''; extra.answer = fix.answer || ''; extra.tries = S.ox.fixTries;
        var evF = log('ox_fix', { id: oi.id + '-fix', level: oi.level }, false, extra);
        return { ok: false, event: evF, advance: 'stay', timedOut: true,
                 feedback: { title: '⏱ 시간 초과', verdict: '자동 오답', answer: fix.answer || '',
                             why: fix.sol || oi.why || '', tip: fix.tip || '', timeout: true, next: '다음 선지' } };
      }
      return null;
    }
    if (S.stage === 'mc') {
      var mi = mcItem();
      if (!mi) return null;
      var ans = String(Number(mi.answerIndex) + 1);
      if (S.mc.phase === 'ask') {
        S.mc.tries += 1; S.mc.solvedBy = ''; S.mc.phase = 'solution';
        extra.fmt = 'mc'; extra.value = 'timeout'; extra.answer = ans; extra.tries = 1;
        var evM = log('mc', mi, false, extra);
        return { ok: false, event: evM, advance: 'stay', timedOut: true,
                 feedback: { title: '⏱ 시간 초과', verdict: '자동 오답', answer: ans + '번 ' + (mi.choices || [])[mi.answerIndex],
                             why: mi.sol || '', tip: mi.tip || '', solution: true, timeout: true, next: '다음 문제' } };
      }
      if (S.mc.phase === 'retry') {
        extra.fmt = 'mc'; extra.value = 'timeout'; extra.answer = ans; extra.tries = 2;
        var evR = log('step3', mi, false, extra);
        if (mi.twin) {
          S.mc.phase = 'twin';
          return { ok: false, event: evR, advance: 'stay', timedOut: true,
                   feedback: { title: '⏱ 시간 초과', verdict: '4차 쌍둥이', answer: ans, why: mi.sol || '',
                               twin: mi.twin, timeout: true, next: '' } };
        }
        S.mc.phase = 'solution';
        return { ok: false, event: evR, advance: 'stay', timedOut: true,
                 feedback: { title: '⏱ 시간 초과', verdict: '자동 오답', answer: ans + '번 ' + (mi.choices || [])[mi.answerIndex],
                             why: mi.sol || '', tip: mi.tip || '', solution: true, timeout: true, next: '다음 문제' } };
      }
      if (S.mc.phase === 'twin') {
        var tw = mi.twin || {};
        S.mc.phase = 'solution';
        extra.fmt = 'mc'; extra.value = 'timeout'; extra.answer = String(Number(tw.answerIndex) + 1);
        var evT = log('twin', { id: mi.id + '-twin', level: mi.level }, false, extra);
        return { ok: false, event: evT, advance: 'stay', timedOut: true,
                 feedback: { title: '⏱ 시간 초과', verdict: '자동 오답',
                             answer: String(Number(tw.answerIndex) + 1) + '번 ' + ((tw.choices || [])[tw.answerIndex] || ''),
                             why: tw.sol || mi.sol || '', solution: true, timeout: true, next: '한 줄 인출' } };
      }
      if (S.mc.phase === 'split') {
        /* 2026-12-02 — 쪼개기에도 제한시간을 보여 준다. 시간이 다 되면 해설로 넘어간다. */
        S.mc.phase = 'solution';
        extra.fmt = 'split'; extra.value = 'timeout'; extra.answer = ans + '번 ' + ((mi.choices || [])[mi.answerIndex] || '');
        var evS = log('split', mi, false, extra);
        return { ok: false, event: evS, advance: 'stay', timedOut: true,
                 feedback: { title: '⏱ 시간 초과', verdict: '해설로 넘어가요', answer: ans + '번 ' + ((mi.choices || [])[mi.answerIndex] || ''),
                             why: mi.sol || '', tip: mi.tip || '', solution: true, timeout: true, next: '다음 문제' } };
      }
      return null;
    }
    if (S.stage === 'essay') {
      var ei = essayItem();
      if (!ei) return null;
      S.essay.tries += 1; S.essay.wrong += 1;
      extra.fmt = 'essay'; extra.value = '0/' + String((ei.keywords || []).length); extra.answer = ''; extra.tries = S.essay.tries;
      var evE = log('essay', ei, false, extra);
      return { ok: false, event: evE, advance: 'stay', timedOut: true,
               feedback: { title: '⏱ 시간 초과', verdict: '자동 오답',
                           missing: (ei.keywords || []).slice(), keywords: (ei.keywords || []).slice(), model: ei.model || '',
                           conditions: ei.conditions || [], timeout: true, next: '모범답안과 비교해 보세요' } };
    }
    return null;
  }

  /* ---------------- 현재 상태 / 진행률 ---------------- */
  function progress() {
    var total = 4 + (unit.concepts || []).length + (unit.blanks || []).length + (unit.ox || []).length + (unit.mc || []).length + (unit.essay || []).length;
    var doneCount = {
      hook: S.hook.answered ? 1 : 0,
      concept: Object.keys(S.concept.viewed).length,
      blank: S.blank.passed,
      ox: S.ox.passed,
      mc: S.mc.idx,
      essay: S.essay.idx
    };
    var done = doneCount.hook + doneCount.concept + doneCount.blank + doneCount.ox + doneCount.mc + doneCount.essay;
    return { done: Math.min(done, total), total: total, pct: Math.round(Math.min(done, total) / Math.max(1, total) * 100) };
  }
  function current() {
    if (S.stage === 'hook') return { stage: 'hook', item: unit.hook, label: '1차 · 교과서 학습' };
    if (S.stage === 'concept') return { stage: 'concept', item: conceptCard(), idx: S.concept.idx,
      count: (unit.concepts || []).length, label: '1차 · 교과서 학습' };
    if (S.stage === 'blank') return { stage: 'blank', item: blankItem(), pos: Math.min(S.blank.pos + 1, S.blank.queue.length),
      count: S.blank.queue.length, label: '2차 · 빈칸 넣기' };
    if (S.stage === 'ox') return { stage: 'ox', item: oxItem(), phase: S.ox.phase, pos: Math.min(S.ox.idx + 1, (unit.ox || []).length),
      count: (unit.ox || []).length, label: '3차 · 선지 쪼개기 OX' };
    if (S.stage === 'mc') return { stage: 'mc', item: mcItem(), phase: S.mc.phase, pos: Math.min(S.mc.idx + 1, (unit.mc || []).length),
      count: (unit.mc || []).length, label: '4차 · 실전 5지선다' };
    if (S.stage === 'essay') return { stage: 'essay', item: essayItem(), pos: Math.min(S.essay.idx + 1, (unit.essay || []).length),
      count: (unit.essay || []).length, label: '5차 · 서술형 완성' };
    return { stage: 'done', item: null, label: '학습 완료' };
  }
  function report() {
    var secs = Math.max(1, Math.round(((S.finishedAt ? Date.parse(S.finishedAt) : Date.now()) - Date.parse(S.startedAt)) / 1000));
    var attempts = S.stats.correct + S.stats.wrong;
    return {
      unitId: unit.id, title: unit.title, stage: S.stage,
      seconds: secs, correct: S.stats.correct, wrong: S.stats.wrong,
      accuracy: attempts ? Math.round(S.stats.correct / attempts * 100) : 0,
      mainCorrect: S.stats.mainCorrect, mainWrong: S.stats.mainWrong,
      blank: { passed: S.blank.passed, wrong: S.blank.wrong, total: (unit.blanks || []).length },
      ox: { passed: S.ox.passed, wrong: S.ox.wrong, total: (unit.ox || []).length },
      mc: { solved: S.mc.idx + (S.mc.phase === 'done' ? 1 : 0), total: (unit.mc || []).length,
            byTwin: S.mc.solvedBy === 'twin' ? 1 : 0 },
      essay: { passed: S.essay.passed, wrong: S.essay.wrong, total: (unit.essay || []).length },
      byKind: S.stats.byKind,
      perfect: perfectInfo()
    };
  }
  function perfectInfo() {
    var stages = ['blank', 'ox', 'mc', 'essay'].filter(function (st) { return !isEmptySection(st); });
    /* 그 단계를 끝까지 다 풀었고(건너뛰지 않았고) + 한 번도 안 틀렸을 때만 만점 */
    var passed = stages.filter(function (st) { return S.clean[st] !== false && stageDone(st); });
    return { stages: passed, unit: stages.length > 0 && passed.length === stages.length };
  }
  function stageDone(st) {
    if (st === 'blank') return S.blank.passed >= (unit.blanks || []).length && S.blank.pos >= S.blank.queue.length;
    if (st === 'ox') return S.ox.idx >= (unit.ox || []).length;
    if (st === 'mc') return S.mc.idx >= (unit.mc || []).length;
    if (st === 'essay') return S.essay.idx >= (unit.essay || []).length;
    return false;
  }
  function drainAlerts() { var a = S.alerts.slice(); S.alerts = []; return a; }
  function drainCelebrate() { var a = (S.celebrate || []).slice(); S.celebrate = []; return a; }
  function state() { return clone(S); }
  function restore(saved) {
    if (!saved) return false;
    S = saved;
    if (!S.clean) S.clean = { blank: true, ox: true, mc: true, essay: true };
    if (!S.celebrate) S.celebrate = [];
    return true;
  }

  S = fresh();
  /* 훅·개념이 없는 단원도 바로 쓸 수 있게 빈 단계는 건너뛴다 */
  (function skipEmpty(){
    var guard = 0;
    while (S.stage !== 'done' && isEmptySection(S.stage) && guard < 8) { moveStage(); guard += 1; }
  })();

  return {
    unit: unit,
    start: function (opts) {
      S = fresh();
      if (opts && opts.restore) restore(opts.restore);
      else (function skipEmpty(){ var g = 0; while (S.stage !== 'done' && isEmptySection(S.stage) && g < 8) { moveStage(); g += 1; } })();
      return current();
    },
    current: current, progress: progress, report: report,
    answerHook: answerHook,
    markConceptSeen: markConceptSeen, nextConcept: nextConcept,
    answerBlank: answerBlank, nextBlank: nextBlank, resetBlank: resetBlank,
    answerOx: answerOx, answerFix: answerFix, nextOx: nextOx,
    answerMc: answerMc, answerHint: answerHint, answerSplit: answerSplit, answerCause: answerCause,
    splitNegative: splitNegative, splitTruth: splitTruth, splitChoices: splitChoices,
    answerWhatIf: answerWhatIf, answerStep3: answerStep3, answerTwin: answerTwin,
    answerRelated: answerRelated, answerRecall: answerRecall, nextMc: nextMc,
    canNext: canNext,
    answerEssay: answerEssay, nextEssay: nextEssay, timeout: timeout,
    next: function () {
      if (S.stage === 'hook') { if (!S.hook.answered) return { advance: 'stay' }; moveStage(); return { advance: 'stage', stage: S.stage }; }
      if (S.stage === 'concept') return nextConcept();
      if (S.stage === 'blank') return nextBlank();
      if (S.stage === 'ox') return nextOx();
      if (S.stage === 'mc') return nextMc();
      if (S.stage === 'essay') return nextEssay();
      return { advance: 'stay' };
    },
    drainAlerts: drainAlerts, drainCelebrate: drainCelebrate, state: state, restore: restore,
    stage: function () { return S.stage; },
    S: function () { return S; }
  };
};

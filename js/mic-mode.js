/* ==========================================================================
   js/mic-mode.js — 🎤 마이크 모드 (ko-KR) · 국어끝판왕 / 과학사회끝판왕 공통 (2026-12-24 원장님 확정)

   원장님 확정 규격
   · 상단(학습 화면 머리줄)에 🎤 마이크 모드 켜기/끄기 토글 버튼 딱 1개 — 빈칸마다 마이크를 달지 않는다.
     상태는 localStorage('koMicMode')에 저장해 끄기 전까지 유지한다.
   · ON 일 때 어떤 한국어 입력칸(input type=text / textarea)이든 터치(focus)하면
     SpeechRecognition(ko-KR)이 곧바로 켜지고 그 입력칸에 '🎤 듣는 중…' 배지가 붙는다 → 말하면 그대로 입력.
   · 마이크 ON 상태에서도 키보드 타이핑·오타 수정은 항상 100% 가능(키 입력을 가로채지 않는다).
   · 1단계 · 즉시 자동 정리(0원 · 지연 0초 · 기본 ON):
     '음... / 어... / 그... / 아... / 있잖아 / 저기 / 뭐지 / 그러니까' 같은 독립 추임새·연속 공백·더듬기만 지운다.
     실제 의미 단어·핵심 용어는 절대 바꾸지 않는다(지우기만 한다 · 치환 없음).
   · 2단계 · ✨ 오타 다듬기 버튼(입력칸 근처 1개 · 마이크 모드 ON + 글자가 있을 때만):
     - 규칙 기반(맞춤법·띄어쓰기·기호) 보정은 지금 바로 동작.
     - AI 다듬기는 서버 엔드포인트(window.MIC_POLISH_ENDPOINT 또는 config 의 MIC_POLISH_ENDPOINT)가
       연결돼 있을 때만 POST 로 시도한다. 프론트에 API 키를 절대 넣지 않는다.
     - AI 가 돌려준 글이 뜻이 달라 보이면(길이·유사도·숫자 가드) 버리고 규칙 결과를 유지한다.
   · 3단계 · 닮은 소리 보정(js/ko-mic-fuzzy.js 공용 모듈 · 2026-12-26 원장님 확정):
     정답 후보가 붙은 입력칸에만 적용한다 — data-ko-targets(빈칸·바른 답의 정답·인정 답안 JSON) ·
     data-ko-keywords(서술형 핵심어 JSON). 항문→학문처럼 소리만 닮은 오인식만 고치고,
     개념이 다른 오답(증가↔감소·고구려↔백제·양성자↔중성자·일차↔이차·찬성↔반대 등)은 절대 고치지 않는다.
     정답이 숫자·숫자+단위면 '십오→15 · 이천이십사년→2024년 · 셋→3 · one→1' 수사도 숫자로 바꾼다.
     마이크 결과는 칸에 글자만 채운다 — 자동 제출 금지(학생이 직접 고치고 제출한다).
   · 미지원 브라우저 / 권한 거부는 부드러운 1줄 토스트로만 알린다.
   ========================================================================== */
(function () {
  'use strict';
  if (window.MicMode) return;

  var KEY = 'koMicMode';
  var S = {
    on: false, rec: null, input: null, listening: false, want: false, fatal: false, restarts: 0,
    voiceStart: 0, voiceEnd: 0, lastApplied: '', applying: false, toastAt: 0, supportWarned: false
  };

  function readPref() { try { return localStorage.getItem(KEY) === '1'; } catch (e) { return false; } }
  function savePref(v) { try { localStorage.setItem(KEY, v ? '1' : '0'); } catch (e) {} }
  S.on = readPref();

  function SR() { return window.SpeechRecognition || window.webkitSpeechRecognition || null; }
  function supported() { return !!SR(); }

  /* ======================================================================
     스타일 (다른 CSS 파일을 건드리지 않고 모듈이 스스로 주입)
     ====================================================================== */
  function injectStyle() {
    if (document.getElementById('micModeStyle')) return;
    var st = document.createElement('style');
    st.id = 'micModeStyle';
    st.textContent =
      '.mic-toggle{flex:0 0 auto;display:inline-flex;align-items:center;gap:4px;border:0;cursor:pointer;' +
        'border-radius:999px;padding:5px 9px;background:#fff;color:#5C6577;font-family:inherit;font-size:11.5px;font-weight:900;' +
        'line-height:1;white-space:nowrap;box-shadow:0 2px 8px rgba(90,70,140,.10);box-sizing:border-box;transition:background .15s,color .15s,box-shadow .15s;}' +
      '.mic-toggle .mic-ic{font-size:12.5px;line-height:1;}' +
      '.mic-toggle .mic-st{font-size:9px;font-weight:900;border-radius:999px;padding:2px 5px;background:#EEF1F7;color:#6B7280;}' +
      '.mic-toggle.on{background:#E7F7EC;color:#1E7B3C;box-shadow:0 0 0 1.5px #37B24D inset;}' +
      '.mic-toggle.on .mic-st{background:#37B24D;color:#fff;}' +
      '.mic-toggle .mic-lb-short{display:none;}' +
      '@media (max-width:560px){.mic-toggle{padding:4px 7px;font-size:10.5px;gap:3px;}.mic-toggle .mic-ic{font-size:11.5px;}' +
        '.mic-toggle .mic-lb-long{display:none;}.mic-toggle .mic-lb-short{display:inline;}.mic-toggle .mic-st{font-size:8.5px;padding:1px 4px;}}' +
      '#rvOverlay .rv-head{position:relative;}' +
      '.mic-toggle.mic-rv{position:absolute;top:10px;right:12px;z-index:2;box-shadow:0 2px 10px rgba(90,70,140,.16);}' +
      '.mic-listening{box-shadow:0 0 0 3px rgba(55,178,77,.30) !important;border-color:#37B24D !important;}' +
      '#micDock{position:fixed;z-index:2147483000;display:flex;align-items:center;gap:6px;pointer-events:none;}' +
      '#micDock>*{pointer-events:auto;}' +
      '#micDock[hidden]{display:none !important;}' +
      '#micLive{display:inline-flex;align-items:center;gap:4px;background:#1E7B3C;color:#fff;border-radius:999px;padding:6px 11px;' +
        'font-size:12px;font-weight:900;line-height:1;white-space:nowrap;box-shadow:0 6px 18px rgba(0,0,0,.18);}' +
      '#micLive[hidden]{display:none !important;}' +
      '#micPolishBtn{display:inline-flex;align-items:center;gap:4px;border:1px solid #F0C46C;background:#FFF7E2;color:#7A4A00;' +
        'border-radius:999px;padding:6px 11px;font-family:inherit;font-size:12px;font-weight:900;line-height:1;cursor:pointer;' +
        'white-space:nowrap;box-shadow:0 6px 18px rgba(120,80,0,.16);}' +
      '#micPolishBtn:active{transform:translateY(1px);}' +
      '#micPolishBtn[disabled]{opacity:.55;}' +
      '#micPolishBtn[hidden]{display:none !important;}' +
      '#micToast{position:fixed;left:50%;bottom:calc(70px + env(safe-area-inset-bottom,0px));transform:translateX(-50%);' +
        'z-index:2147483002;background:#1A202C;color:#fff;border-radius:999px;padding:9px 15px;font-size:12.5px;font-weight:800;' +
        'box-shadow:0 8px 24px rgba(0,0,0,.22);max-width:88vw;text-align:center;pointer-events:none;}' +
      '#micToast[hidden]{display:none !important;}';
    (document.head || document.documentElement).appendChild(st);
  }

  var toastTimer = null;
  function toast(msg) {
    try {
      var el = document.getElementById('micToast');
      if (!el) { el = document.createElement('div'); el.id = 'micToast'; document.body.appendChild(el); }
      el.textContent = msg; el.hidden = false;
      clearTimeout(toastTimer);
      toastTimer = setTimeout(function () { el.hidden = true; }, 2800);
    } catch (e) {}
  }
  function warnSupportOnce() {
    var now = Date.now();
    if (now - S.toastAt < 1500) return;
    S.toastAt = now;
    toast('이 브라우저는 음성 인식을 지원하지 않아요. 키보드로 입력해 주세요.');
  }

  /* ======================================================================
     1단계 · 즉시 자동 정리 (규칙 기반 · 지우기만 한다)
     ====================================================================== */
  var ALWAYS_FILL = ['음', '으음', '으', '어', '아', '흠', '엄', '에', '저어', '그어'];
  var DISC_FILL = ['있잖아', '있잖아요', '있자나', '뭐지', '뭐랄까', '뭐랄까요', '그러니까', '그러니까요',
    '그니까', '그니까요', '뭐냐', '뭐냐면', '저기요'];
  var COND_FILL = ['그', '저', '뭐', '약간', '아니', '저기', '뭐야'];
  var KEEP_DUP = ['아주', '매우', '더', '점점', '자꾸', '계속', '각각', '서로', '다시', '하나', '둘', '셋',
    '많은', '여러', '빨리', '천천히', '정말', '진짜', '너무', '완전', '조금', '매일', '가끔', '자주', '모두', '같이', '함께'];
  var REDUP_KEEP = ['집집마다', '곳곳마다', '겹겹이', '층층이', '줄줄이', '알알이', '낱낱이', '틈틈이', '하나하나', '구석구석'];

  function coreOf(tok) {
    return String(tok || '').replace(/^[\s"'“”‘’(\[{|]+/, '').replace(/[\s.,!?;:~…"'“”‘’)\]}|]+$/, '');
  }
  function hasEllipsis(tok) { return /[…]{1,}|\.{2,}|·{2,}/.test(String(tok || '')); }
  function hasTrailPunct(tok) { return /[.,!?;:~…"'“”‘’)\]}|]+$/.test(String(tok || '')); }
  function isInterjection(core) {
    if (!core) return false;
    if (ALWAYS_FILL.indexOf(core) >= 0) return true;
    /* 같은 감탄사 반복(음음 · 어어어 · 아아) */
    return /^([음어아으흠엄에])\1+$/.test(core);
  }
  function isDiscourse(core) { return DISC_FILL.indexOf(core) >= 0; }

  function collapseStutterWord(core) {
    if (REDUP_KEEP.indexOf(core) >= 0) return core;
    var m = core.match(/^([가-힣])\1+([가-힣]{2,})$/);
    if (m) return m[1] + m[2];
    return core;
  }

  function cleanVoice(text) {
    var s = String(text == null ? '' : text).replace(/[\u00a0\t]+/g, ' ');
    s = s.replace(/\s+/g, ' ').trim();
    if (!s) return '';
    var toks = s.split(' ');
    var pass = [];
    var i, core, nxt;
    for (i = 0; i < toks.length; i++) {
      var raw = toks[i];
      core = coreOf(raw);
      if (!core) {
        /* 기호만 있는 토큰( , . … )은 앞말에 붙인다 — 기호를 잃지 않게 */
        if (pass.length) pass[pass.length - 1] += raw;
        continue;
      }
      /* ① 글자 더듬기(광광합성 → 광합성) — 반복어(집집마다·곳곳마다…)는 건드리지 않는다 */
      var fixed = collapseStutterWord(core);
      if (fixed !== core) {
        raw = raw.replace(core, fixed);
        core = fixed;
      }
      /* ② 추임새 */
      if (isInterjection(core) || isDiscourse(core)) { continue; }
      if (COND_FILL.indexOf(core) >= 0) {
        nxt = (i + 1 < toks.length) ? coreOf(toks[i + 1]) : '';
        var nextIsFill = !!(nxt && (isInterjection(nxt) || isDiscourse(nxt) || COND_FILL.indexOf(nxt) >= 0));
        var remove = false;
        if (core === '그' || core === '저') {
          remove = nextIsFill || hasEllipsis(raw);
        } else {
          remove = nextIsFill || hasTrailPunct(raw);
        }
        if (remove) continue;
      }
      pass.push(raw);
    }
    /* ③ 바로 붙은 같은 말 반복(세포 세포 → 세포) — 강조 반복(아주 아주 …)은 남긴다 */
    var out = [];
    for (i = 0; i < pass.length; i++) {
      if (out.length) {
        var pc = coreOf(out[out.length - 1]), cc = coreOf(pass[i]);
        if (pc && pc === cc && KEEP_DUP.indexOf(pc) < 0 && !hasTrailPunct(out[out.length - 1])) continue;
      }
      out.push(pass[i]);
    }
    s = out.join(' ');
    return tidySpaces(s);
  }

  /* 공백·기호 다듬기(내용은 그대로) */
  function tidySpaces(s) {
    s = String(s == null ? '' : s);
    s = s.replace(/\s+/g, ' ');
    s = s.replace(/\s+([,.!?;:)\]…~])/g, '$1');
    s = s.replace(/([(\[])\s+/g, '$1');
    s = s.replace(/,{2,}/g, ',');
    s = s.replace(/^[\s,.;:!?·~]+/, '');
    return s.trim();
  }

  /* ======================================================================
     2단계 · ✨ 오타 다듬기 (규칙 기반 + 서버 AI 훅 · 뜻·낱말 변경 금지)
     ====================================================================== */
  var WORD_FIX = {
    '되요': '돼요', '되서': '돼서', '되서는': '돼서는', '되서요': '돼서요', '되가지고': '돼 가지고',
    '됬어': '됐어', '됬어요': '됐어요', '됬다': '됐다', '됬고': '됐고', '됬는데': '됐는데', '됬습니다': '됐습니다', '됬죠': '됐죠',
    '할께': '할게', '할께요': '할게요', '갈께': '갈게', '갈께요': '갈게요', '올께': '올게', '올께요': '올게요',
    '볼께': '볼게', '볼께요': '볼게요', '먹을께': '먹을게', '먹을께요': '먹을게요', '줄께': '줄게', '줄께요': '줄게요',
    '드릴께': '드릴게', '드릴께요': '드릴게요', '만들께': '만들게', '만들께요': '만들게요',
    '알려줄께': '알려줄게', '알려줄께요': '알려줄게요',
    '몇일': '며칠', '오랫만에': '오랜만에', '오랫만': '오랜만', '역활': '역할', '역활을': '역할을', '역활은': '역할은', '역활이': '역할이',
    '금새': '금세', '왠일': '웬일', '왠일인지': '웬일인지', '어떻해': '어떡해', '어떻해요': '어떡해요',
    '어의없다': '어이없다', '어의없어': '어이없어', '어의없어요': '어이없어요',
    '않된다': '안 된다', '않되요': '안 돼요', '않돼요': '안 돼요', '않돼': '안 돼', '않되': '안 돼',
    '안된다': '안 된다', '안되고': '안 되고', '안되면': '안 되면', '안되는': '안 되는', '안되서': '안 돼서',
    '안되요': '안 돼요', '안돼요': '안 돼요', '안돼서': '안 돼서', '안돼': '안 돼'
  };
  var PUNCT = /[.,!?;:~…"'“”‘’()\[\]{}·]/;

  function applyWordFixes(s) {
    var changed = false;
    var toks = s.split(' ');
    for (var i = 0; i < toks.length; i++) {
      var tok = toks[i];
      var m = tok.match(/^([^가-힣A-Za-z0-9]*)(.*?)([^가-힣A-Za-z0-9]*)$/);
      if (!m) continue;
      var core = m[2];
      if (!core || PUNCT.test(core)) continue;
      if (Object.prototype.hasOwnProperty.call(WORD_FIX, core)) {
        var rep = WORD_FIX[core];
        if (rep !== core) { toks[i] = m[1] + rep + m[3]; changed = true; }
      }
    }
    return { text: toks.join(' '), changed: changed };
  }

  /* 받침 ㄹ로 끝나는 글자인지 (할·될·볼…) — '할수있다 → 할 수 있다' 처럼 확실할 때만 띄운다 */
  function endsRiel(ch) {
    var c = String(ch || '').charCodeAt(0);
    if (!(c >= 0xAC00 && c <= 0xD7A3)) return false;
    return (c - 0xAC00) % 28 === 8;
  }

  function applyPatternRules(s) {
    var changed = false, before = s;
    /* 할수있다 → 할 수 있다 / 볼수없어요 → 볼 수 없어요 */
    s = s.replace(/([가-힣])(수)(있|없)(?=[가-힣]|\s|[.,!?]|$)/g, function (m, a, b, c) {
      return endsRiel(a) ? a + ' ' + b + ' ' + c : m;
    });
    /* 할것이다 → 할 것이다 / 먹을것같다 → 먹을 것 같다 */
    s = s.replace(/([가-힣])(것)(같|이다|이에요|입니다|이었다|이지만|이므로|처럼|은|을|이)(?=[가-힣\s.,!?]|$)/g, function (m, a, b, c) {
      if (!endsRiel(a)) return m;
      if (c === '같') return a + ' ' + b + ' ' + c;
      return a + ' ' + b + c;
    });
    if (s !== before) changed = true;
    return { text: s, changed: changed };
  }

  function applyPunctRules(s) {
    var changed = false, before = s;
    s = s.replace(/\s+([,.!?;:)\]…~])/g, '$1');                 /* 기호 앞 공백 제거 */
    s = s.replace(/([(\[])\s+/g, '$1');                           /* 여는 괄호 뒤 공백 */
    s = s.replace(/,{2,}/g, ',');                                 /* ,, → , */
    s = s.replace(/([.!?])(?=[가-힣A-Za-z])/g, '$1 ');           /* 마침표 뒤 한 칸(3.14·e.g 는 그대로) */
    s = s.replace(/([가-힣A-Za-z]),(?=[가-힣A-Za-z])/g, '$1, '); /* 쉼표 뒤 한 칸(1,000 숫자 제외) */
    s = s.replace(/\s+/g, ' ').trim();
    /* 문장처럼 보일 때만(띄어쓴 말이 있고 10글자 이상) 끝에 마침표 — 단답형 낱말 답은 건드리지 않는다 */
    if (s && !/[.!?…~"')\]}」』]$/.test(s)) {
      var noSpace = s.replace(/\s/g, '');
      if (s.indexOf(' ') > 0 && noSpace.length >= 10) s += '.';
    }
    if (s !== before) changed = true;
    return { text: s, changed: changed };
  }

  function polish(text) {
    var notes = [];
    var s = String(text == null ? '' : text).replace(/\r\n?/g, '\n');
    var c = cleanVoice(s);
    if (c !== s) { notes.push('추임새·더듬기 정리'); s = c; }
    var r1 = applyWordFixes(s); if (r1.changed) { notes.push('맞춤법'); s = r1.text; }
    var r2 = applyPatternRules(s); if (r2.changed) { notes.push('띄어쓰기'); s = r2.text; }
    var r3 = applyPunctRules(s); if (r3.changed) { notes.push('기호'); s = r3.text; }
    if (!s && String(text || '').trim()) s = String(text).trim();
    return { text: s, changed: s !== String(text == null ? '' : text), notes: notes };
  }

  /* AI(서버) 응답 가드 — 뜻·낱말이 바뀌면 버린다 */
  function lev(a, b) {
    a = String(a); b = String(b);
    if (a === b) return 0;
    if (!a.length) return b.length;
    if (!b.length) return a.length;
    if (a.length > 400 || b.length > 400) {
      /* 아주 긴 글은 앞 400자만 비교(속도) */
      a = a.slice(0, 400); b = b.slice(0, 400);
    }
    var prev = [], cur = [], i, j;
    for (j = 0; j <= b.length; j++) prev[j] = j;
    for (i = 1; i <= a.length; i++) {
      cur[0] = i;
      for (j = 1; j <= b.length; j++) {
        var cost = a.charAt(i - 1) === b.charAt(j - 1) ? 0 : 1;
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost);
      }
      for (j = 0; j <= b.length; j++) prev[j] = cur[j];
    }
    return prev[b.length];
  }
  function guardSameMeaning(a, b) {
    var x = String(a || '').replace(/\s+/g, ' ').trim();
    var y = String(b || '').replace(/\s+/g, ' ').trim();
    if (!y) return false;
    if (!x) return true;
    if (y.length < x.length * 0.55 || y.length > x.length * 1.6) return false;
    var dx = x.replace(/\s/g, ''), dy = y.replace(/\s/g, '');
    if (!dx.length) return !!dy.length;
    var sim = 1 - lev(dx, dy) / Math.max(dx.length, dy.length);
    if (sim < 0.6) return false;
    var nums = x.match(/\d+(?:\.\d+)?/g) || [], k;
    for (k = 0; k < nums.length; k++) if (y.indexOf(nums[k]) < 0) return false;
    return true;
  }

  function endpoint() {
    try {
      if (typeof window.MIC_POLISH_ENDPOINT === 'string' && window.MIC_POLISH_ENDPOINT) return window.MIC_POLISH_ENDPOINT;
      var c1 = window.KOR_CONFIG || window.TAMSA_CONFIG || null;
      if (c1 && typeof c1.MIC_POLISH_ENDPOINT === 'string' && c1.MIC_POLISH_ENDPOINT) return c1.MIC_POLISH_ENDPOINT;
    } catch (e) {}
    return '';
  }

  function polishAsync(text) {
    var base = polish(text);
    var ep = endpoint();
    var fallback = { text: base.text, source: 'rules', changed: base.text !== text, notes: base.notes };
    if (!ep || typeof fetch !== 'function') return Promise.resolve(fallback);
    var ctl = null, timer = null;
    try {
      if (typeof AbortController === 'function') { ctl = new AbortController(); timer = setTimeout(function () { try { ctl.abort(); } catch (e) {} }, 6000); }
    } catch (e) {}
    var opt = { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: base.text, lang: 'ko-KR', mode: 'proofread' }) };
    if (ctl) opt.signal = ctl.signal;
    return fetch(ep, opt).then(function (r) {
      if (timer) clearTimeout(timer);
      return r && r.ok ? r.json() : null;
    }).then(function (j) {
      var out = j && typeof j.text === 'string' ? String(j.text).replace(/\s+/g, ' ').trim() : '';
      if (!out) return fallback;
      if (!guardSameMeaning(base.text || text, out)) {
        return { text: base.text, source: 'rules', guard: true, changed: base.text !== text, notes: base.notes };
      }
      return { text: out, source: 'ai', changed: out !== text, notes: base.notes };
    }).catch(function () {
      if (timer) clearTimeout(timer);
      return fallback;
    });
  }

  /* ======================================================================
     입력칸 · 듣기
     ====================================================================== */
  function isTarget(el) {
    if (!el || !el.tagName) return false;
    var tag = el.tagName.toLowerCase();
    if (tag !== 'input' && tag !== 'textarea') return false;
    if (tag === 'input') {
      var t = (el.getAttribute('type') || 'text').toLowerCase();
      if (t !== 'text' && t !== 'search' && t !== '') return false;
    }
    if (el.disabled || el.readOnly) return false;
    var im = (el.getAttribute('inputmode') || '').toLowerCase();
    if (im === 'numeric' || im === 'decimal' || im === 'tel' || im === 'none') return false;
    if (el.id && /login|pin|passw|teacher|pw|tsName|tpNum/i.test(el.id)) return false;
    if (el.className && typeof el.className === 'string' && /\bmk-topn\b/.test(el.className)) return false;
    if (el.getAttribute('data-mic') === 'off') return false;
    return true;
  }

  function fireInput(el) {
    try { el.dispatchEvent(new Event('input', { bubbles: true })); } catch (e) {}
  }

  /* ======================================================================
     3단계 · 닮은 소리 보정 — 정답 후보(data-ko-targets · data-ko-keywords)가 있는 칸에만
     ====================================================================== */
  function attrList(el, name) {
    try {
      var raw = el && el.getAttribute ? el.getAttribute(name) : '';
      if (!raw) return [];
      var v = JSON.parse(raw);
      if (!Array.isArray(v)) v = [v];
      var out = [], i, s;
      for (i = 0; i < v.length; i++) {
        s = String(v[i] === null || v[i] === undefined ? '' : v[i]).trim();
        if (s) out.push(s);
      }
      return out;
    } catch (e) { return []; }
  }

  /* 말한 글자 → 답안에 맞게 보정. 고친 것이 있으면 1줄 안내(제출은 학생이 직접 누른다) */
  function fuzzyVoice(el, voice) {
    var F = window.KoMicFuzzy;
    if (!F || !voice || !el || !el.getAttribute) return voice;
    var out = voice, i, t;
    var kws = attrList(el, 'data-ko-keywords');
    if (kws.length && F.normalizeInText) {
      t = F.normalizeInText(out, kws);
      if (t && t !== out) out = t;
    }
    var tg = attrList(el, 'data-ko-targets');
    if (tg.length && F.match) {
      var m = F.match(out, tg);
      if (m && m.changed && m.text) out = m.text;
    }
    if (out !== voice) {
      toast('🎤 소리를 보정했어요: “' + voice + '” → “' + out + '” · 제출 전에 직접 고칠 수 있어요');
    }
    return out;
  }

  function applyVoice(el, voice) {
    voice = fuzzyVoice(el, voice);
    var cur = String(el.value == null ? '' : el.value);
    var vs = Math.max(0, Math.min(S.voiceStart, cur.length));
    var ve = Math.max(vs, Math.min(S.voiceEnd, cur.length));
    var ins = voice;
    if (ins) {
      /* 앞말·뒷말과 붙어 있으면 한 칸 띄운다(한국어는 띄어쓰기로 뜻이 갈리므로) */
      var before = cur.slice(0, vs), after = cur.slice(ve);
      if (before && !/\s$/.test(before) && !/^\s/.test(ins)) ins = ' ' + ins;
      if (after && !/^\s/.test(after) && !/\s$/.test(ins)) ins = ins + ' ';
    }
    var next = cur.slice(0, vs) + ins + cur.slice(ve);
    var caret = vs + ins.length;
    S.voiceStart = vs; S.voiceEnd = caret;
    if (next === cur) { S.lastApplied = cur; syncDock(); return; }
    S.applying = true;
    el.value = next;
    S.lastApplied = next;
    try { el.setSelectionRange(caret, caret); } catch (e) {}
    fireInput(el);
    S.applying = false;
    syncDock();
  }

  function joinParts(arr) {
    var out = '';
    for (var i = 0; i < arr.length; i++) {
      var p = String(arr[i] || '').replace(/^\s+|\s+$/g, '');
      if (!p) continue;
      if (out && !/\s$/.test(out)) out += ' ';
      out += p;
    }
    return out;
  }

  function onResult(el, ev) {
    var finParts = [], interParts = [];
    try {
      for (var i = 0; i < ev.results.length; i++) {
        var r = ev.results[i];
        var t = (r && r[0] && r[0].transcript) || '';
        if (r.isFinal) finParts.push(t); else interParts.push(t);
      }
    } catch (e) {}
    S.restarts = 0;
    var fin = joinParts(finParts), inter = joinParts(interParts);
    var raw = fin && inter ? (fin + ' ' + inter) : (fin || inter);
    var voice = cleanVoice(raw);
    applyVoice(el, voice);
  }

  function detachRec(silent) {
    var rec = S.rec;
    S.rec = null;
    S.listening = false;
    if (rec) {
      try { rec.onstart = null; rec.onresult = null; rec.onerror = null; rec.onend = null; } catch (e) {}
      try { if (rec.abort) rec.abort(); else rec.stop(); } catch (e) {}
    }
    if (!silent && S.input && S.input.classList) S.input.classList.remove('mic-listening');
  }

  function startRec(el) {
    if (!S.on || !S.want || !el) return;
    var Rec = SR();
    if (!Rec) { warnSupportOnce(); return; }
    detachRec(true);
    var rec;
    try { rec = new Rec(); } catch (e) { return; }
    rec.lang = 'ko-KR';
    rec.interimResults = true;
    rec.continuous = true;
    rec.maxAlternatives = 1;
    rec.onstart = function () {
      if (S.rec !== rec) return;
      S.listening = true;
      if (el.classList) el.classList.add('mic-listening');
      syncDock();
    };
    rec.onresult = function (ev) { if (S.rec === rec) onResult(el, ev); };
    rec.onerror = function (ev) {
      var er = ev && ev.error;
      if (er === 'not-allowed' || er === 'service-not-allowed' || er === 'audio-capture') {
        S.fatal = true;
        toast('마이크 권한을 허용해 주세요. (주소창의 마이크 설정)');
      } else if (er === 'language-not-supported') {
        S.fatal = true;
        toast('이 브라우저에서는 한국어 음성 인식을 쓸 수 없어요.');
      }
      if (S.rec === rec) { S.listening = false; if (el.classList) el.classList.remove('mic-listening'); syncDock(); }
    };
    rec.onend = function () {
      if (S.rec === rec) S.rec = null;
      S.listening = false;
      if (el.classList) el.classList.remove('mic-listening');
      syncDock();
      /* 한 번 터치로 계속 말할 수 있게 — 아직 그 칸에 커서가 있고 마이크 모드가 켜져 있으면 다시 듣는다 */
      if (S.on && S.want && S.input === el && !S.fatal && document.activeElement === el) {
        S.restarts += 1;
        if (S.restarts <= 60) {
          setTimeout(function () {
            if (S.on && S.want && S.input === el && !S.rec && !S.fatal && document.activeElement === el) startRec(el);
          }, 220);
        }
      }
    };
    S.rec = rec;
    /* 이번 인식 세션의 기준점 = 지금 커서 자리(새 세션이 시작되면 앞 세션 글자 뒤에 이어 붙인다) */
    var cv = String(el.value == null ? '' : el.value);
    var ca = (typeof el.selectionStart === 'number') ? el.selectionStart : cv.length;
    var cb = (typeof el.selectionEnd === 'number') ? el.selectionEnd : ca;
    S.voiceStart = Math.max(0, Math.min(ca, cv.length));
    S.voiceEnd = Math.max(S.voiceStart, Math.min(cb, cv.length));
    S.lastApplied = cv;
    try { rec.start(); } catch (e) {
      S.rec = null;
      toast('마이크를 시작하지 못했어요. 입력칸을 다시 눌러 주세요.');
      return;
    }
    S.listening = true;
    if (el.classList) el.classList.add('mic-listening');
    syncDock();
  }

  function start(el) {
    if (!S.on || !el || !isTarget(el)) return;
    if (!supported()) { warnSupportOnce(); return; }
    if (S.input === el && S.rec) return;
    S.input = el;
    S.fatal = false; S.want = true; S.restarts = 0;
    var v = String(el.value == null ? '' : el.value);
    var a = (typeof el.selectionStart === 'number') ? el.selectionStart : v.length;
    var b = (typeof el.selectionEnd === 'number') ? el.selectionEnd : a;
    S.voiceStart = a; S.voiceEnd = b; S.lastApplied = v;
    startRec(el);
  }

  function stop() {
    S.want = false;
    detachRec(false);
    if (S.input && S.input.classList) S.input.classList.remove('mic-listening');
    syncDock();
  }

  function activeTarget() {
    var a = document.activeElement;
    return (a && isTarget(a)) ? a : null;
  }

  /* ======================================================================
     화면: 토글 1개 · 입력칸 옆 도크(🎤 듣는 중… / ✨ 오타 다듬기) · 토스트
     ====================================================================== */
  function ensureDock() {
    var dock = document.getElementById('micDock');
    if (dock) return dock;
    dock = document.createElement('div');
    dock.id = 'micDock';
    dock.hidden = true;
    dock.innerHTML = '<span id="micLive" hidden>🎤 듣는 중…</span>' +
      '<button id="micPolishBtn" type="button" hidden title="말한 내용의 뜻은 그대로 두고 맞춤법·띄어쓰기·기호만 다듬어요">✨ 오타 다듬기</button>';
    document.body.appendChild(dock);
    var pb = dock.querySelector('#micPolishBtn');
    if (pb) {
      /* 버튼을 눌러도 입력칸 포커스가 풀리지 않게(듣기 계속) */
      pb.addEventListener('pointerdown', function (e) { if (e && e.preventDefault) e.preventDefault(); });
      pb.addEventListener('mousedown', function (e) { if (e && e.preventDefault) e.preventDefault(); });
      pb.addEventListener('click', function (e) {
        if (e) { e.preventDefault(); e.stopPropagation(); }
        doPolish();
      });
    }
    return dock;
  }

  function placeDock(el) {
    var dock = ensureDock();
    dock.hidden = false;
    var r = el.getBoundingClientRect();
    var dw = dock.offsetWidth || 0, dh = dock.offsetHeight || 32;
    var vv = window.visualViewport;
    var viewTop = vv ? vv.offsetTop : 0;
    var viewH = vv ? vv.height : (window.innerHeight || 800);
    var top = r.bottom + 6;
    if (top + dh > viewTop + viewH - 6) top = Math.max(viewTop + 6, r.top - dh - 6);
    var left = Math.max(8, Math.min(r.left, (window.innerWidth || 390) - dw - 8));
    dock.style.top = Math.round(top) + 'px';
    dock.style.left = Math.round(left) + 'px';
  }

  function syncDock() {
    var dock = document.getElementById('micDock');
    if (!dock) { ensureDock(); dock = document.getElementById('micDock'); }
    var el = activeTarget();
    var live = dock.querySelector('#micLive');
    var pb = dock.querySelector('#micPolishBtn');
    var showLive = !!(S.listening && el && S.input === el);
    var hasText = !!(el && String(el.value || '').trim().length > 0);
    var showPolish = !!(S.on && el && hasText);
    if (live) live.hidden = !showLive;
    if (pb) pb.hidden = !showPolish;
    if (el && (showLive || showPolish)) {
      placeDock(el);
    } else {
      dock.hidden = true;
    }
  }

  function doPolish() {
    var el = activeTarget() || S.input;
    if (!el || !isTarget(el)) return;
    var before = String(el.value == null ? '' : el.value);
    if (!before.trim()) return;
    var pb = document.getElementById('micPolishBtn');
    if (pb) pb.disabled = true;
    polishAsync(before).then(function (res) {
      if (pb) pb.disabled = false;
      var txt = res && typeof res.text === 'string' ? res.text : before;
      if (txt && txt !== before) {
        S.applying = true;
        el.value = txt;
        S.lastApplied = txt;
        var pos = txt.length;
        S.voiceStart = pos; S.voiceEnd = pos;
        try { el.setSelectionRange(pos, pos); } catch (e) {}
        fireInput(el);
        S.applying = false;
        toast(res && res.source === 'ai'
          ? '✨ AI가 표기만 다듬었어요 — 말한 뜻·낱말은 그대로'
          : '✨ 규칙 기반으로 다듬었어요 · AI 다듬기는 서버 연결 시 자동');
      } else if (res && res.guard) {
        toast('내용이 달라질 수 있어 원래 글로 두었어요.');
      } else {
        toast('✨ 이미 깔끔해요!');
      }
      syncDock();
    });
  }

  function updateBtn() {
    var b = document.getElementById('micModeBtn');
    if (!b) return;
    if (b.classList) b.classList.toggle('on', !!S.on);
    b.setAttribute('aria-pressed', S.on ? 'true' : 'false');
    var st = b.querySelector('.mic-st');
    if (st) st.textContent = S.on ? 'ON' : 'OFF';
    b.title = S.on ? '마이크 모드 켜짐 — 입력칸을 누르고 말하면 글로 써져요 (키보드도 그대로)' : '마이크 모드 꺼짐 — 누르면 켜져요';
  }

  function setOn(v) {
    v = !!v;
    if (v && !supported()) {
      S.on = false; savePref(false); updateBtn(); stop();
      warnSupportOnce();
      return false;
    }
    S.on = v; savePref(S.on); updateBtn();
    if (!S.on) {
      stop();
      return false;
    }
    var a = activeTarget();
    if (a) start(a);
    syncDock();
    return true;
  }
  function toggle() { return setOn(!S.on); }

  function ensureHost() {
    var btn = document.getElementById('micModeBtn');
    if (!btn) return;
    var rv = document.querySelector('.rv-wrap');
    var rvHead = rv ? (rv.querySelector('.rv-head') || rv) : null;
    var host = rvHead || document.querySelector('#lessonView .lesson-head');
    if (!host) return;
    if (btn.parentNode !== host) {
      if (btn.classList) {
        if (rvHead) btn.classList.add('mic-rv'); else btn.classList.remove('mic-rv');
      }
      host.appendChild(btn);
    }
  }

  function placeButton() {
    injectStyle();
    if (!document.getElementById('micModeBtn')) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.id = 'micModeBtn';
      btn.className = 'mic-toggle';
      btn.setAttribute('aria-pressed', S.on ? 'true' : 'false');
      btn.innerHTML = '<span class="mic-ic" aria-hidden="true">🎤</span>' +
        '<span class="mic-lb mic-lb-long">마이크 모드</span>' +
        '<span class="mic-lb mic-lb-short">마이크</span>' +
        '<b class="mic-st">' + (S.on ? 'ON' : 'OFF') + '</b>';
      btn.addEventListener('click', function (e) {
        if (e) { e.preventDefault(); e.stopPropagation(); }
        toggle();
      });
      document.body.appendChild(btn);
    }
    ensureDock();
    ensureHost();
    updateBtn();
    /* 다른 화면(복습 전체화면 등)이 새로 그려지면 토글 자리를 다시 잡는다 */
    try {
      var mo = new MutationObserver(function () {
        if (mo._t) return;
        mo._t = setTimeout(function () { mo._t = null; ensureHost(); }, 30);
      });
      mo.observe(document.body, { childList: true, subtree: true });
    } catch (e) {}
  }

  /* ---------- 이벤트 ---------- */
  document.addEventListener('focusin', function (e) {
    ensureHost();
    if (!S.on) { syncDock(); return; }
    if (isTarget(e.target)) start(e.target);
    syncDock();
  }, true);
  document.addEventListener('focusout', function (e) {
    if (S.input && e.target === S.input) {
      setTimeout(function () {
        if (S.input && document.activeElement !== S.input) stop();
        syncDock();
      }, 0);
    }
  }, true);
  document.addEventListener('input', function (e) {
    if (S.applying) return;
    if (!S.input || e.target !== S.input) { syncDock(); return; }
    /* 키보드로 직접 고치면 그 커서 자리 뒤에 이어쓰게 기준을 옮긴다(타이핑을 덮어쓰지 않는다) */
    var el = e.target;
    var cur = String(el.value == null ? '' : el.value);
    var pos = (typeof el.selectionStart === 'number') ? el.selectionStart : cur.length;
    S.voiceStart = pos; S.voiceEnd = pos; S.lastApplied = cur;
    syncDock();
  }, true);
  window.addEventListener('resize', function () { syncDock(); });
  window.addEventListener('scroll', function () { syncDock(); }, true);
  if (window.visualViewport) {
    try {
      window.visualViewport.addEventListener('resize', function () { syncDock(); });
      window.visualViewport.addEventListener('scroll', function () { syncDock(); });
    } catch (e) {}
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', placeButton);
  else placeButton();

  window.MicMode = {
    KEY: KEY,
    isOn: function () { return !!S.on; },
    setOn: setOn,
    toggle: toggle,
    supported: supported,
    isTarget: isTarget,
    start: start,
    stop: stop,
    isListening: function () { return !!S.listening; },
    cleanVoice: cleanVoice,
    polish: polish,
    polishAsync: polishAsync,
    guardSameMeaning: guardSameMeaning,
    fuzzyVoice: fuzzyVoice,
    state: function () {
      return { on: !!S.on, listening: !!S.listening, inputId: S.input && S.input.id ? S.input.id : '',
        voiceStart: S.voiceStart, voiceEnd: S.voiceEnd, lastApplied: S.lastApplied };
    }
  };
})();

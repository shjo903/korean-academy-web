/* ==========================================================================
   js/ko-mic-fuzzy.js — 🎤 한글(ko-KR) 마이크 답안 · 닮은 소리 보정 (2026-12-26 원장님 확정)
   국어끝판왕 / 과학사회끝판왕 공용 · window.KoMicFuzzy.normalize(spoken, targets)

   원장님 지시
   · "한글 답안 입력도 마찬가지야 항문이라고 들려도 답안에 학문이 있으면 학문으로 타이핑 되게"
   · 제출 버튼 누르기 전에 본인이 직접 타이핑으로 고칠 수 있어야 한다(자동 제출 금지 — 이 모듈은 글자만 고친다).
   · "개념 자체가 다른 오답은 절대 보정하면 안 됨"
   · "숫자는 수로 인식되지?" → 정답이 순수 숫자·숫자+단위일 때만 수사(한글·영어)를 아라비아 숫자로 바꾼다.

   보정 순서 (match)
   ① 띄어쓰기·문장부호만 다른 경우 → 정답 그대로
   ② 정답이 숫자(예: 15 · 1945 · 3 · 2024년)면 "십오 / 이천이십사년 / 삼 / 셋 / one / two" 같은 수사를 숫자로 바꿔 비교
      (정답이 숫자가 아니면 '삼국지 · 하나님 · 일제' 같은 일반 명사 속 글자는 절대 건드리지 않는다)
   ③ 자모 음운 규칙(비음화·유음화·연음·ㅎ 흡수)으로 같은 소리면 보정
      — 학문↔항문 · 국물↔궁물 · 독립↔동닙 · 신라↔실라
   ④ 소리가 거의 같은 자모 한 개 차이만 허용
      — ㅐ/ㅔ · ㅒ/ㅖ · ㄱ/ㄲ/ㅋ · ㄷ/ㄸ/ㅌ · ㅂ/ㅃ/ㅍ · ㅈ/ㅉ/ㅊ · ㅅ/ㅆ · ㄴ/ㄹ · 받침 중화(ㄷ/ㅅ/ㅆ/ㅈ/ㅊ/ㅌ)
      — 한 글자(1음절) 정답은 ④를 쓰지 않는다(규칙으로 같은 소리인 ③만).
   ⑤ 절대 보정 금지 — 반의어·대비 개념(증가↔감소, 고구려↔백제↔신라, 양성자↔중성자↔전자 …),
      숫자·연도·부호(+/-)가 다르면 보정하지 않는다. ㅎ 받침만 다른 맞춤법(안↔않, 되↔돼)도 보정하지 않는다.

   API
   · KoMicFuzzy.normalize(spoken, targets)  → 고친 글자(문자열). 못 고치면 spoken 그대로
   · KoMicFuzzy.match(spoken, targets)      → { text, changed, matched, reason: 'exact'|'number'|'phonetic'|'fuzzy'|'' }
   · KoMicFuzzy.normalizeInText(text, keywords) → 서술형 문장 속에서 핵심어와 닮은 낱말만 바꾼다
   · KoMicFuzzy.phoneticCost(spoken, target) → 자모 비용(0 = 같은 소리, 1 = 혼동 자모 1개, 2 이상 = 다름)
   targets 는 배열 또는 단일 문자열.
   ========================================================================== */
(function (root) {
  'use strict';
  if (root.KoMicFuzzy) return;

  /* ---------- 한글 자모 ------------------------------------------------------ */
  var JONG_REP = (function () {
    var a = [], i;
    for (i = 0; i < 28; i++) a[i] = i;
    a[3] = 1;     /* ㄳ → ㄱ */
    a[5] = 4;     /* ㄵ → ㄴ */
    a[9] = 1;     /* ㄺ → ㄱ */
    a[10] = 16;   /* ㄻ → ㅁ */
    a[11] = 8;    /* ㄼ → ㄹ */
    a[12] = 8;    /* ㄽ → ㄹ */
    a[13] = 8;    /* ㄾ → ㄹ */
    a[14] = 17;   /* ㄿ → ㅂ */
    a[18] = 17;   /* ㅄ → ㅂ */
    return a;
  })();

  function isVelar(j) { return j === 1 || j === 2 || j === 24; }
  function isCoronal(j) { return j === 7 || j === 19 || j === 20 || j === 22 || j === 23 || j === 25; }
  function isLabial(j) { return j === 17 || j === 26; }

  /* 연음 — 종성 하나가 뒤 모음 초성(ㅇ) 자리로 넘어갈 때 그 초성 */
  function jongToCho(j) {
    switch (j) {
      case 1: return 0; case 2: return 1; case 24: return 15;
      case 7: return 3; case 19: return 9; case 20: return 10; case 22: return 12; case 23: return 14; case 25: return 16;
      case 17: return 7; case 26: return 17;
      case 4: return 2; case 16: return 6; case 8: return 5;
      default: return -1;
    }
  }

  /* 글자 → 자모(초성·중성·종성) 배열. 한글이 아닌 글자(영문·숫자·기호)는 그대로 둔다 */
  function decompose(str) {
    var out = [], i, ch, c, k;
    for (i = 0; i < str.length; i++) {
      ch = str.charAt(i);
      c = ch.charCodeAt(0);
      if (c >= 0xAC00 && c <= 0xD7A3) {
        k = c - 0xAC00;
        out.push({ h: true, cho: Math.floor(k / 588), jung: Math.floor((k % 588) / 28), jong: JONG_REP[k % 28] });
      } else if (/[A-Za-z0-9+\-%=]/.test(ch)) {
        out.push({ h: false, ch: ch.toLowerCase() });
      }
    }
    return out;
  }

  /* 음운 규칙 — 두 글자의 경계마다 받침·초성을 소리 나는 대로 맞춘다(비용 0) */
  function phonRules(toks) {
    var i, a, b, j, c, nc;
    for (i = 0; i < toks.length - 1; i++) {
      a = toks[i]; b = toks[i + 1];
      if (!a.h || !b.h) continue;
      j = a.jong; c = b.cho;

      /* ① ㅎ 종성 */
      if (j === 27) {
        if (c === 2) a.jong = 4;              /* ㅎ+ㄴ → ㄴ (좋네 [존네]) */
        else if (c === 6) a.jong = 16;        /* ㅎ+ㅁ → ㅁ */
        else if (c === 11) a.jong = 0;        /* ㅎ+모음 → ㅎ 사라짐 (좋아 → 조아) */
        else a.jong = 0;                      /* 놓고→노고(노코와 같은 자리) · 좋다→조다(조타와 같은 자리) */
        continue;
      }
      if (j === 6) { a.jong = 4; continue; }  /* ㄶ — ㅎ 묵음, ㄴ만 (않아 → 아나) */
      if (j === 15) { a.jong = 8; continue; } /* ㅀ — ㅎ 묵음, ㄹ만 (싫어 → 실어) */

      /* ② ㄹ 초성 */
      if (c === 5) {
        if (isVelar(j)) { a.jong = 21; b.cho = 2; }        /* 국립 → 궁닙 */
        else if (isCoronal(j)) { a.jong = 4; b.cho = 2; }
        else if (isLabial(j)) { a.jong = 16; b.cho = 2; }
        else if (j === 4) { a.jong = 8; }                  /* 신라 → 실라 */
        else if (j === 8) { b.cho = 5; }
        else if (j === 21 || j === 16) { b.cho = 2; }      /* 대통령 → 대통녕 */
        continue;
      }
      /* ③ ㄴ·ㅁ 초성 — 비음화 */
      if (c === 2 || c === 6) {
        if (isVelar(j)) a.jong = 21;                       /* 학문 → 항문 · 국물 → 궁물 */
        else if (isCoronal(j)) a.jong = 4;
        else if (isLabial(j)) a.jong = 16;
        else if (j === 8 && c === 2) b.cho = 5;            /* 설날 → 설랄 */
        continue;
      }
      /* ④ 연음 — 받침이 뒤 모음 초성으로 넘어간다 (국어 → 구거) */
      if (j && j !== 21 && c === 11) {
        nc = jongToCho(j);
        if (nc >= 0) { b.cho = nc; a.jong = 0; }
      }
    }
    return toks;
  }

  /* 비교용 자모 토큰 — 초성·중성·종성마다 한 칸(빈 받침은 0) */
  function tokensOf(str) {
    var syls = phonRules(decompose(str)), out = [], i, s;
    for (i = 0; i < syls.length; i++) {
      s = syls[i];
      if (s.h) out.push({ k: 'cho', v: s.cho }, { k: 'jung', v: s.jung }, { k: 'jong', v: s.jong });
      else out.push({ k: 'lit', v: s.ch });
    }
    return out;
  }

  function choClass(v) {
    switch (v) {
      case 0: case 1: case 15: return 'g';          /* ㄱ ㄲ ㅋ */
      case 2: return 'n';
      case 3: case 4: case 16: return 'd';          /* ㄷ ㄸ ㅌ */
      case 5: return 'r';
      case 6: return 'm';
      case 7: case 8: case 17: return 'b';          /* ㅂ ㅃ ㅍ */
      case 9: case 10: return 's';                  /* ㅅ ㅆ */
      case 11: return '';                           /* ㅇ (소리 없음) */
      case 12: case 13: case 14: return 'j';        /* ㅈ ㅉ ㅊ */
      case 18: return 'h';
      default: return '?';
    }
  }
  function jongClass(v) {
    switch (v) {
      case 0: return '';
      case 1: case 2: case 24: return 'k';          /* ㄱ ㄲ ㅋ → [ㄱ] 중화 */
      case 7: case 19: case 20: case 22: case 23: case 25: return 't';  /* ㄷ ㅅ ㅆ ㅈ ㅊ ㅌ → [ㄷ] 중화 */
      case 17: case 26: return 'p';                 /* ㅂ ㅍ → [ㅂ] 중화 */
      case 4: return 'n';
      case 16: return 'm';
      case 21: return 'ng';
      case 8: return 'r';
      case 6: return 'nh';                          /* ㄶ */
      case 15: return 'lh';                         /* ㅀ */
      case 27: return 'h';
      default: return '?';
    }
  }
  function costCho(a, b) {
    if (a === b) return 0;
    var ca = choClass(a), cb = choClass(b);
    if (ca === cb) return ca === '' ? 2 : 1;
    if ((ca === 'n' && cb === 'r') || (ca === 'r' && cb === 'n')) return 1;
    return 2;
  }
  function costJung(a, b) {
    if (a === b) return 0;
    if ((a === 1 && b === 5) || (a === 5 && b === 1)) return 1;   /* ㅐ ↔ ㅔ */
    if ((a === 3 && b === 7) || (a === 7 && b === 3)) return 1;   /* ㅒ ↔ ㅖ */
    return 2;
  }
  function costJong(a, b) {
    if (a === b) return 0;
    var ca = jongClass(a), cb = jongClass(b);
    if (ca === cb && ca !== '' && ca !== '?') return 0;         /* 받침 중화 — 같은 소리 */
    if ((ca === 'n' && cb === 'r') || (ca === 'r' && cb === 'n')) return 1;
    return 2;
  }

  function phoneticCost(spoken, target) {
    var ta = tokensOf(String(spoken == null ? '' : spoken)), tb = tokensOf(String(target == null ? '' : target));
    if (!ta.length || ta.length !== tb.length) return 99;
    var total = 0, i, x, y, c;
    for (i = 0; i < ta.length; i++) {
      x = ta[i]; y = tb[i];
      if (x.k !== y.k) return 99;
      if (x.v === y.v) c = 0;
      else if (x.k === 'cho') c = costCho(x.v, y.v);
      else if (x.k === 'jung') c = costJung(x.v, y.v);
      else if (x.k === 'jong') c = costJong(x.v, y.v);
      else c = 2;
      total += c;
      if (total > 1) return total;
    }
    return total;
  }

  /* ---------- 글자 정리 ------------------------------------------------------ */
  function loose(s) {
    var t = String(s == null ? '' : s).toLowerCase();
    t = t.replace(/(\d)\.(\d)/g, '$1\u0001$2');
    t = t.replace(/[\s\u00a0]+/g, '').replace(/[.,!?~'"`“”‘’·ㆍ:;()\[\]{}<>…]/g, '');
    return t.replace(/\u0001/g, '.');
  }
  function hangulCount(s) {
    var m = String(s == null ? '' : s).match(/[가-힣]/g);
    return m ? m.length : 0;
  }
  function digitsOf(s) { var m = String(s == null ? '' : s).match(/\d+(?:\.\d+)?/g); return m ? m.join('|') : ''; }
  function signsOf(s) { var m = String(s == null ? '' : s).match(/[+\-]/g); return m ? m.join('') : ''; }
  function normNum(s) {
    s = String(s == null ? '' : s).trim();
    var neg = false;
    if (s.charAt(0) === '+') s = s.slice(1);
    if (s.charAt(0) === '-') { neg = true; s = s.slice(1); }
    var parts = s.split('.');
    var ip = parts[0].replace(/^0+(?=\d)/, '');
    if (ip === '') ip = '0';
    var fp = parts.length > 1 ? parts[1].replace(/0+$/, '') : '';
    return (neg ? '-' : '') + ip + (fp ? '.' + fp : '');
  }

  /* ㅎ 받침만 다른 맞춤법(안↔않 · 되↔돼 같은 개념 구분)은 절대 보정하지 않는다 */
  function hOnlyDiff(a, b) {
    var da = decompose(a), db = decompose(b);
    if (!da.length || da.length !== db.length) return false;
    var diff = 0, i, x, y, p;
    for (i = 0; i < da.length; i++) {
      x = da[i]; y = db[i];
      if (!x.h || !y.h) { if (x.ch !== y.ch) return false; continue; }
      if (x.cho === y.cho && x.jung === y.jung && x.jong === y.jong) continue;
      if (x.cho !== y.cho || x.jung !== y.jung) return false;
      p = x.jong + ':' + y.jong;
      if (p === '6:4' || p === '4:6' || p === '15:8' || p === '8:15' || p === '27:0' || p === '0:27' || p === '27:4' || p === '4:27') diff++;
      else return false;
    }
    return diff > 0;
  }

  /* 개념 자체가 다른 반의어·대비쌍 — 한쪽이 다른 쪽으로 바뀌는 보정 금지 */
  var CONTRAST = [
    ['증가', '감소'], ['상승', '하강', '하락'], ['찬성', '반대'], ['양성자', '중성자', '전자'],
    ['산화', '환원'], ['흡열', '발열'], ['북한', '남한'], ['고구려', '백제', '신라', '가야'],
    ['수입', '수출'], ['공급', '수요'], ['일차', '이차'], ['유리수', '무리수'],
    ['최대', '최소'], ['정비례', '반비례'], ['기울기', '절편'], ['가속', '감속'],
    ['융해', '응고'], ['수축', '팽창'], ['안', '않'], ['되', '돼'], ['데', '대']
  ];
  var CONTRAST_IDX = null;
  function contrastBlock(a, b) {
    if (!CONTRAST_IDX) {
      CONTRAST_IDX = {};
      for (var i = 0; i < CONTRAST.length; i++) {
        for (var j = 0; j < CONTRAST[i].length; j++) CONTRAST_IDX[loose(CONTRAST[i][j])] = i;
      }
    }
    var x = loose(a), y = loose(b);
    return CONTRAST_IDX[x] !== undefined && CONTRAST_IDX[x] === CONTRAST_IDX[y];
  }

  /* ---------- 숫자 수사 → 아라비아 숫자 ---------------------------------------- */
  var KO_UNITS = ['년대', '년', '월', '일', '시간', '시', '분', '초', '개', '명', '권', '쪽', '번', '층', '세', '살',
    '도', '가지', '배', '회', '원', '점', '퍼센트', '%', '％', 'km', 'cm', 'mm', 'kg', 'mL', 'm', 'g', 'L', '℃', '°C', '°'];
  var KO_UNITS_SORTED = KO_UNITS.slice().sort(function (a, b) { return b.length - a.length; });
  var EN_UNIT = {
    year: 1, years: 1, month: 1, months: 1, day: 1, days: 1, hour: 1, hours: 1, minute: 1, minutes: 1,
    second: 1, seconds: 1, percent: 1, people: 1, times: 1, degrees: 1, degree: 1
  };

  function parseNumTarget(t) {
    var s = String(t == null ? '' : t).replace(/[,\s\u00a0]+/g, '');
    var m = s.match(/^([+-]?\d+(?:\.\d+)?)([가-힣A-Za-z%℃°]*)$/);
    if (!m) return null;
    var unit = m[2] || '';
    if (unit && KO_UNITS.indexOf(unit) < 0) return null;
    return { num: normNum(m[1]), unit: unit };
  }

  var SINO_DIG = { '영': 0, '공': 0, '일': 1, '이': 2, '삼': 3, '사': 4, '오': 5, '육': 6, '륙': 6, '칠': 7, '팔': 8, '구': 9 };
  var SINO_SMALL = { '십': 10, '백': 100, '천': 1000 };
  var SINO_BIG = { '만': 10000, '억': 100000000, '조': 1000000000000 };
  function parseSino(str) {
    if (!str) return null;
    var total = 0, section = 0, num = -1, saw = false, i, ch;
    for (i = 0; i < str.length; i++) {
      ch = str.charAt(i);
      if (SINO_DIG[ch] !== undefined) {
        if (num >= 0) return null;                  /* '일이'처럼 붙은 숫자 두 개는 수사가 아니다 */
        num = SINO_DIG[ch]; saw = true;
      } else if (SINO_SMALL[ch]) {
        section += (num < 0 ? 1 : num) * SINO_SMALL[ch];
        num = -1; saw = true;
      } else if (SINO_BIG[ch]) {
        var sec = section + (num < 0 ? 0 : num);
        if (!sec) sec = 1;
        total += sec * SINO_BIG[ch];
        section = 0; num = -1; saw = true;
      } else {
        return null;
      }
    }
    if (!saw) return null;
    return total + section + (num < 0 ? 0 : num);
  }

  var NATIVE_ONE = { '하나': 1, '한': 1, '둘': 2, '두': 2, '셋': 3, '세': 3, '석': 3, '넷': 4, '네': 4, '넉': 4,
    '다섯': 5, '여섯': 6, '일곱': 7, '여덟': 8, '아홉': 9 };
  var NATIVE_TEN = { '열': 10, '스물': 20, '스무': 20, '서른': 30, '마흔': 40, '쉰': 50, '예순': 60, '일흔': 70, '여든': 80, '아흔': 90 };
  function parseNative(str) {
    if (!str) return null;
    if (NATIVE_ONE[str] !== undefined) return NATIVE_ONE[str];
    if (NATIVE_TEN[str] !== undefined) return NATIVE_TEN[str];
    var i, pre, rest;
    for (i = str.length - 1; i >= 1; i--) {
      pre = str.slice(0, i); rest = str.slice(i);
      if (NATIVE_TEN[pre] !== undefined && NATIVE_ONE[rest] !== undefined) return NATIVE_TEN[pre] + NATIVE_ONE[rest];
    }
    return null;
  }

  var EN_ONES = { zero: 0, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10,
    eleven: 11, twelve: 12, thirteen: 13, fourteen: 14, fifteen: 15, sixteen: 16, seventeen: 17, eighteen: 18, nineteen: 19 };
  var EN_TENS = { twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60, seventy: 70, eighty: 80, ninety: 90 };
  function parseEnStandard(words, allowOh) {
    var total = 0, cur = 0, saw = false, i, w;
    for (i = 0; i < words.length; i++) {
      w = words[i];
      if (w === 'and') continue;
      if (allowOh && (w === 'oh' || w === 'o')) continue;
      if (EN_ONES[w] !== undefined) { cur += EN_ONES[w]; saw = true; }
      else if (EN_TENS[w] !== undefined) { cur += EN_TENS[w]; saw = true; }
      else if (w === 'hundred') { cur = (cur || 1) * 100; saw = true; }
      else if (w === 'thousand') { total += (cur || 1) * 1000; cur = 0; saw = true; }
      else if (w === 'million') { total += (cur || 1) * 1000000; cur = 0; saw = true; }
      else return null;
    }
    return saw ? total + cur : null;
  }
  function parseEn(words) {
    if (!words.length) return null;
    var hasBig = false, i;
    for (i = 0; i < words.length; i++) if (words[i] === 'hundred' || words[i] === 'thousand' || words[i] === 'million') hasBig = true;
    if (!hasBig && words.length >= 2) {
      var first = words[0], f = null;
      if (EN_ONES[first] !== undefined && EN_ONES[first] >= 13) f = EN_ONES[first];       /* nineteen forty-five */
      else if (EN_TENS[first] !== undefined) {
        var second = words[1];
        if (EN_TENS[second] !== undefined || (EN_ONES[second] !== undefined && EN_ONES[second] >= 10)) f = EN_TENS[first];  /* twenty twenty-four */
      }
      if (f !== null) {
        var rest = parseEnStandard(words.slice(1), true);
        if (rest !== null && rest >= 0 && rest < 100) return f * 100 + rest;
      }
    }
    return parseEnStandard(words, false);
  }

  function parseKoreanNumStr(c) {
    if (!c) return null;
    if (/^\d+(?:\.\d+)?$/.test(c)) return normNum(c);
    var v = parseSino(c);
    if (v !== null) return String(v);
    v = parseNative(c);
    if (v !== null) return String(v);
    return null;
  }

  /* 말한 수사가 정답 숫자와 같은가 — 정답이 숫자/숫자+단위일 때만 부른다 */
  function numberMatches(spoken, tinfo) {
    var s = String(spoken == null ? '' : spoken).trim().replace(/[.,!?~'"`…。]+$/g, '').trim();
    if (!s) return false;
    var isEn = !/[가-힣]/.test(s) && /[A-Za-z]/.test(s);
    var cands = [], i;
    if (isEn) {
      var toks = s.toLowerCase().replace(/-/g, ' ').replace(/\s+/g, ' ').trim().split(' ');
      var full = parseEn(toks);
      if (full !== null) cands.push(String(full));
      if (toks.length > 1 && EN_UNIT[toks[toks.length - 1]] !== undefined) {
        var r = parseEn(toks.slice(0, -1));
        if (r !== null) cands.push(String(r));
      }
      if (full === null && toks.length > 1 && EN_UNIT[toks[toks.length - 1]] === undefined) {
        var r2 = parseEn(toks.slice(0, -1));
        if (r2 !== null) cands.push(String(r2));
      }
    } else {
      var c = s.replace(/\s+/g, '');
      var fullK = parseKoreanNumStr(c);
      if (fullK !== null) cands.push(fullK);
      if (tinfo.unit && c.length > tinfo.unit.length && c.slice(-tinfo.unit.length) === tinfo.unit) {
        var k2 = parseKoreanNumStr(c.slice(0, -tinfo.unit.length));
        if (k2 !== null) cands.push(k2);
      }
      if (fullK === null) {
        for (i = 0; i < KO_UNITS_SORTED.length; i++) {
          var u = KO_UNITS_SORTED[i];
          if (c.length > u.length && c.slice(-u.length) === u) {
            var k3 = parseKoreanNumStr(c.slice(0, -u.length));
            if (k3 !== null) { cands.push(k3); break; }
          }
        }
      }
    }
    for (i = 0; i < cands.length; i++) if (cands[i] === tinfo.num) return true;
    return false;
  }

  /* ---------- targets 정리 --------------------------------------------------- */
  function targetList(targets) {
    var list = [];
    if (targets === null || targets === undefined) return list;
    if (Array.isArray(targets)) list = targets.slice();
    else list = [targets];
    var out = [], i, s;
    for (i = 0; i < list.length; i++) {
      s = String(list[i] === null || list[i] === undefined ? '' : list[i]).trim();
      if (s) out.push(s);
    }
    return out;
  }

  /* ---------- 대표 API ------------------------------------------------------- */
  function match(spoken, targets) {
    var raw = spoken === null || spoken === undefined ? '' : String(spoken);
    var list = targetList(targets);
    var res = { text: raw, changed: false, matched: null, reason: '' };
    if (!list.length || !raw.trim()) return res;
    var nRaw = loose(raw);
    if (!nRaw) return res;
    var i, t;

    /* ① 띄어쓰기·문장부호만 다르면 정답 그대로 */
    for (i = 0; i < list.length; i++) {
      t = list[i];
      if (loose(t) === nRaw) return { text: t, changed: t !== raw, matched: t, reason: 'exact' };
    }
    /* ② 숫자·연도 — 정답이 순수 숫자·숫자+단위일 때만 수사를 숫자로 */
    for (i = 0; i < list.length; i++) {
      t = list[i];
      var ti = parseNumTarget(t);
      if (ti && numberMatches(raw, ti)) return { text: t, changed: t !== raw, matched: t, reason: 'number' };
    }
    /* ③④ 닮은 소리 보정 */
    for (i = 0; i < list.length; i++) {
      t = list[i];
      if (!hangulCount(t)) continue;
      if (parseNumTarget(t)) continue;                            /* 숫자 정답은 ②에서만 */
      if (digitsOf(raw) !== digitsOf(t)) continue;                /* 숫자가 다르면 보정 금지 */
      if (signsOf(raw) !== signsOf(t)) continue;                  /* 부호가 다르면 보정 금지 */
      if (contrastBlock(raw, t)) continue;                        /* 반의어·대비쌍 금지 */
      if (hOnlyDiff(raw, t)) continue;                            /* ㅎ 받침 맞춤법 금지 */
      var cost = phoneticCost(raw, t);
      if (cost === 0 || (cost === 1 && hangulCount(t) >= 2)) {
        return { text: t, changed: t !== raw, matched: t, reason: cost === 0 ? 'phonetic' : 'fuzzy' };
      }
    }
    return res;
  }

  function normalize(spoken, targets) {
    return match(spoken, targets).text;
  }

  /* 낱말 뒤에 붙은 조사·어미 — 핵심어 앞부분이 닮은 소리면 이 꼬리는 그대로 두고 앞만 바꾼다 */
  var JOSA_RE = /^(?:은|는|이|가|을|를|의|에|에서|에게|께|으로|로|와|과|도|만|부터|까지|처럼|보다|이나|나|이란|란|이며|이고|이지만|입니다|이다|이에요|예요|이든지|인지|이요|요|다|으로서|으로써|로서|로써|한테|한테서|에게서|보다는|에서는|에서도|으로는|로는|와는|과는|마저|조차|밖에|대로|뿐|쯤|야|이야|이|가)?$/;

  /* 서술형 문장 속 — 핵심어와 닮게 들린 낱말만 바꾼다(문장 전체는 건드리지 않는다) */
  function normalizeInText(text, keywords) {
    var src = text === null || text === undefined ? '' : String(text);
    var list = targetList(keywords);
    if (!src || !list.length) return src;
    var parts = src.split(/(\s+)/), i, k, m, core, kw, cost;
    var kws = [];
    for (k = 0; k < list.length; k++) {
      kw = list[k];
      if (/\s/.test(kw) || !hangulCount(kw) || parseNumTarget(kw)) continue;
      kws.push({ raw: kw, low: loose(kw), n: hangulCount(kw), len: kw.length });
    }
    if (!kws.length) return src;
    for (i = 0; i < parts.length; i++) {
      if (!parts[i] || /^\s+$/.test(parts[i])) continue;
      m = parts[i].match(/^([^가-힣A-Za-z0-9]*)([가-힣A-Za-z0-9]+)([^가-힣A-Za-z0-9]*)$/);
      if (!m) continue;
      core = m[2];
      if (!hangulCount(core)) continue;
      for (k = 0; k < kws.length; k++) {
        kw = kws[k];
        if (core === kw.raw) break;
        if (loose(core) === kw.low) { parts[i] = m[1] + kw.raw + m[3]; break; }
        if (digitsOf(core) !== digitsOf(kw.raw)) continue;
        if (contrastBlock(core, kw.raw) || hOnlyDiff(core, kw.raw)) continue;
        /* ① 낱말 전체가 핵심어와 닮았을 때 */
        cost = phoneticCost(core, kw.raw);
        if (cost === 0 || (cost === 1 && kw.n >= 2)) { parts[i] = m[1] + kw.raw + m[3]; break; }
        /* ② '항문이 · 항문은'처럼 조사가 붙었을 때 — 뒷 조사는 그대로 두고 앞 핵심어만 */
        if (core.length > kw.len) {
          var head = core.slice(0, kw.len), tail = core.slice(kw.len);
          if (!digitsOf(head) && !contrastBlock(head, kw.raw) && !hOnlyDiff(head, kw.raw) && JOSA_RE.test(tail)) {
            cost = phoneticCost(head, kw.raw);
            if (cost === 0 || (cost === 1 && kw.n >= 2)) { parts[i] = m[1] + kw.raw + tail + m[3]; break; }
          }
        }
      }
    }
    return parts.join('');
  }

  root.KoMicFuzzy = {
    version: '20261226a',
    normalize: normalize,
    match: match,
    normalizeInText: normalizeInText,
    phoneticCost: phoneticCost,
    parseNumTarget: parseNumTarget,
    contrastBlock: contrastBlock
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = root.KoMicFuzzy;
})(typeof window !== 'undefined' ? window : (typeof globalThis !== 'undefined' ? globalThis : this));

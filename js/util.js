/* 공통 도우미 — 화면·엔진·저장소가 함께 쓰는 작은 함수들 */
window.KorUtil = (function () {
  function uid() {
    return 'x' + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
  }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function dayKey(iso) {
    var d = iso ? new Date(iso) : new Date();
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
  }
  function sinceISO(days) {
    if (!days || days <= 0) return '';
    var d = new Date();
    d.setDate(d.getDate() - Number(days));
    return d.toISOString();
  }
  function esc(s) {
    return String(s === null || s === undefined ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  /* 채점용 문자열 정규화: 공백·문장부호·가운뎃점 제거, 소문자 */
  function norm(s) {
    return String(s === null || s === undefined ? '' : s)
      .toLowerCase()
      .replace(/[\s\u00a0]+/g, '')
      .replace(/[.,!?~'"`·ㆍ:;()\[\]{}<>]/g, '')
      .replace(/[‐-―]/g, '-');
  }
  /* 정답 인정: 정답과 같거나, accept 목록 중 하나와 같으면 통과.
     숫자·단위가 섞인 답은 숫자만 비교하는 느슨한 규칙을 한 번 더 둔다. */
  function answerMatch(input, answer, accept) {
    var v = norm(input);
    if (!v) return false;
    var list = [answer].concat(accept || []);
    for (var i = 0; i < list.length; i++) {
      var a = norm(list[i]);
      if (a && v === a) return true;
    }
    /* '3개' ↔ '3', '12Ω' ↔ '12' 같은 단위 차이 허용 */
    var num = v.match(/^-?\d+(\.\d+)?/);
    if (num) {
      for (var j = 0; j < list.length; j++) {
        var b = norm(list[j]).match(/^-?\d+(\.\d+)?/);
        if (b && b[0] === num[0]) return true;
      }
    }
    return false;
  }
  /* 부분 포함(서술형 키워드) 판정 */
  function hasKeyword(text, keyword, aliases) {
    var body = norm(text);
    var list = [keyword].concat(aliases || []);
    for (var i = 0; i < list.length; i++) {
      var k = norm(list[i]);
      if (k && body.indexOf(k) >= 0) return true;
    }
    return false;
  }
  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  /* 같은 문항은 늘 같은 순서로 섞이게 하는 시드 난수(xorshift32) */
  function hashSeed(str) {
    var h = 2166136261;
    for (var i = 0; i < String(str).length; i++) {
      h ^= String(str).charCodeAt(i);
      h = (h * 16777619) >>> 0;
    }
    return (h || 1) >>> 0;
  }
  function shuffleBy(arr, seed) {
    var a = arr.slice(), s = (seed >>> 0) || 1;
    function rnd() {
      s ^= (s << 13); s >>>= 0;
      s ^= (s >>> 17);
      s ^= (s << 5); s >>>= 0;
      return s / 4294967296;
    }
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(rnd() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  /* 개념어 유형 — 보기끼리 결이 맞게 묶기 위해 숫자·단위·기호 / 서술어·부사 / 명사로 나눈다.
     예: '676년'·'12Ω'·'V=IR'·'A' → num, '가라앉는다'·'배우는'·'비판적으로' → verb, 나머지 → noun */
  var UNIT_WORDS = /^(년|개|명|번|회|배|초|분|시간|일|월|%|℃|도|원|m|km|cm|mm|g|kg|L|mL|Ω|V|A|W|kWh|단계|가지)$/;
  function wordKind(s) {
    var t = String(s === null || s === undefined ? '' : s).trim();
    if (!t) return 'etc';
    if (/[=<>×÷±]/.test(t)) return 'num';                       /* V=IR 같은 수식 */
    if (/^[A-Za-z]{1,3}$/.test(t) || /^[Ω°%]+$/.test(t)) return 'num';  /* A, V, Ω, IR */
    var m = t.match(/^([\d.,]+)\s*([가-힣A-Za-z%℃°Ω\/]*)$/);
    if (m) {
      var unitPart = m[2];
      if (!unitPart) return 'num';
      if (UNIT_WORDS.test(unitPart) || /^[A-Za-z%℃°Ω\/]+$/.test(unitPart)) return 'num';
      return 'noun';                                           /* '8조법'·'훈요10조' 처럼 숫자가 들어간 제도명 */
    }
    if (/(다|는|은|게|히|로)$/.test(t)) return 'verb';               /* 서술어·관형형·부사 */
    if (/(되어|하여|지어|시어)$/.test(t)) return 'verb';
    if (/(아|어|해|되|러|려)질$/.test(t)) return 'verb';            /* '높아질' — '단백질'·'물질'은 명사 */
    if (/적으로/.test(t) || /^모든$/.test(t) || /(같은|어떤)$/.test(t)) return 'verb';
    return 'noun';
  }
  /* 가나다순(한국어 사전순) — 칩을 눈으로 빨리 찾게 하되 위치로 답을 찍지 못하게 한다 */
  function koCompare(a, b) {
    var x = String(a === null || a === undefined ? '' : a), y = String(b === null || b === undefined ? '' : b);
    try { return x.localeCompare(y, 'ko'); }
    catch (e) { return x < y ? -1 : (x > y ? 1 : 0); }
  }
  /* 같은 유형 안에서 정답과 길이가 비슷한 것을 앞에 두고, 같은 길이는 문항 id 시드로 섞는다 */
  function rankByLength(arr, target, seed) {
    var sh = shuffleBy(arr, seed);
    var rows = sh.map(function (v, i) { return { v: v, i: i, d: Math.abs(String(v).length - target) }; });
    rows.sort(function (a, b) { return a.d - b.d || a.i - b.i; });
    return rows.map(function (r) { return r.v; });
  }
  /* 2차 빈칸·3차 X 바른 답의 '개념어 단어 상자' — 기본 최대 10개(max로 줄일 수 있다).
     정답과 그 문항의 오답 3개를 먼저 넣고, 나머지는 같은 단원의 다른 빈칸 정답 · OX 바른 답 ·
     개념어 용어에서 '정답과 같은 유형(숫자·단위·기호 / 서술어 / 명사)'이면서 길이가 비슷한 것만 채운다.
     결이 맞는 후보가 모자라면 엉뚱한 단어를 넣지 않고 있는 만큼만 보여 준다.
     보기는 위치로 답을 찍지 못하도록 가나다순으로 정렬해 나열한다.
     2026-12-02 z7: 10초 스피드 게임은 보기 6개까지만 쓰도록 max를 받는다(2차 빈칸은 그대로 10개). */
  /* 2026-12-06 사용자 지시 — "모음 갯수 묻는 경우 숫자만 보기에 있게"
     숫자를 묻는 빈칸의 보기는 같은 단위의 숫자만 만든다(개념어를 섞지 않는다). */
  function numParts(s) {
    var m = String(s === null || s === undefined ? '' : s).trim().match(/^([\d.,]+)\s*(.*)$/);
    if (!m) return null;
    var v = parseFloat(m[1].replace(/,/g, ''));
    if (!isFinite(v)) return null;
    return { v: v, suf: m[2] || '', comma: m[1].indexOf(',') >= 0 };
  }
  function numericNeighbors(answer, extras) {
    var base = numParts(answer), out = [], seen = {};
    if (!base) return out;
    function push(v, suf) {
      if (!(v > 0)) return;
      var s = String(Math.round(v * 100) / 100);
      if (base.comma && s.length > 3) s = s.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
      s += (suf || '');
      if (!s || s === String(answer).trim() || seen[s]) return;
      seen[s] = 1; out.push(s);
    }
    (extras || []).forEach(function (e) {
      var p = numParts(e);
      if (p && p.suf === base.suf) push(p.v, p.suf);      /* 단원의 다른 숫자 먼저(19·40 같은 실제 숫자) */
    });
    [1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, 7, 8, 9, 10].forEach(function (d) { push(base.v + d, base.suf); });
    return out;
  }
  function wordBank(unit, item, answerOverride, max) {
    if (!unit || !item) return [];
    var cap = Math.max(2, Number(max) || 10);
    var answer = answerOverride || (typeof item.answer === 'string' ? item.answer : '');
    var seen = {}, picked = [];
    function add(w) {
      var t = (w === null || w === undefined) ? '' : String(w).trim();
      if (!t) return false;
      var k = norm(t);
      if (!k || seen[k]) return false;
      seen[k] = 1;
      picked.push(t);
      return true;
    }
    add(answer);                                   /* 정답은 언제나 포함 */
    var own = (answerOverride ? ((item.fix && item.fix.choices) || []) : (item.choices || [])).slice(0, 3);
    own.forEach(add);                              /* 같은 문항의 오답 개념어(가까운 함정) 3개 */
    var kind = wordKind(answer), lenTarget = String(answer).length;
    /* 숫자 답이면 숫자 보기만 — 단원의 다른 숫자와 앞뒤 숫자로 채운다 */
    if (kind === 'num') {
      var extraNums = [];
      (unit.blanks || []).forEach(function (b) { extraNums.push(b.answer); (b.choices || []).forEach(function (c) { extraNums.push(c); }); });
      (unit.ox || []).forEach(function (o) { if (o.fix && o.fix.answer) extraNums.push(o.fix.answer); });
      numericNeighbors(answer, extraNums).forEach(add);
    }
    var others = [], oxFix = [], terms = [], filler = [];
    (unit.blanks || []).forEach(function (b) {
      if (b.id !== item.id) others.push(b.answer);
      (b.choices || []).forEach(function (c) { filler.push(c); });
    });
    (unit.ox || []).forEach(function (o) {
      if (o.id !== item.id && o.fix && o.fix.answer) oxFix.push(o.fix.answer);
    });
    (unit.concepts || []).forEach(function (c) {
      (c.terms || []).forEach(function (t) { terms.push(t.t); });
    });
    var seed = hashSeed(String(item.id || '') + '|' + String(answer));
    /* 채우는 순서: 같은 단원 다른 빈칸 정답 → OX 바른 답 → 개념어 용어 → 남는 오답 개념어.
       각 층에서 정답과 유형이 다르면 버리고, 같은 유형은 길이가 가까운 순으로 채운다. */
    var tiers = [others, oxFix, terms, filler];
    for (var t = 0; t < tiers.length && picked.length < cap; t++) {
      var tier = tiers[t].filter(function (w) { return wordKind(w) === kind; });
      var ranked = rankByLength(tier, lenTarget, seed + t * 101);
      for (var i = 0; i < ranked.length && picked.length < cap; i++) add(ranked[i]);
    }
    return picked.slice(0, cap).sort(koCompare);   /* 가나다순으로 나열 */
  }
  function clamp(n, lo, hi) { return Math.max(lo, Math.min(hi, n)); }
  function hhmmss(sec) {
    sec = Math.max(0, Math.round(sec || 0));
    var m = Math.floor(sec / 60), s = sec % 60;
    return (m < 10 ? '0' : '') + m + ':' + (s < 10 ? '0' : '') + s;
  }
  function mmssMin(sec) {
    var m = Math.floor(Math.max(0, sec) / 60);
    var s = Math.max(0, sec) % 60;
    return m + '분 ' + (s < 10 ? '0' : '') + s + '초';
  }
  function nowISO() { return new Date().toISOString(); }
  function addMinutes(iso, min) { return new Date(new Date(iso).getTime() + min * 60000).toISOString(); }
  function timeHM(iso) {
    var d = new Date(iso);
    return pad2(d.getHours()) + ':' + pad2(d.getMinutes());
  }
  function dateKo(iso) {
    var d = new Date(iso);
    return (d.getMonth() + 1) + '월 ' + d.getDate() + '일';
  }
  /* 서술형 모범답안 강조 — 채점 핵심어(키워드·별칭)를 굵고 진한 색으로 표시한다.
     사용자 지정(2026-12-02): "서술형 모범답안에 개념어 포함 중요한 부분을 밑줄쳐주면 좋겠다
     글이 너무 길면 아이들이 잘 못외움" → "밑줄보다 진하게 다른색으로 강조".
     · 긴 말부터 잡아 '잉여 생산물'이 '생산물'로 잘리지 않게 하고, 겹치는 구간은 하나로 합친다.
     · 같은 말이 여러 번 나오면 모두 강조한다(모범답안 전체가 한눈에 들어오게).
     · 글자는 반드시 esc로 escape — 데이터 문장을 그대로 innerHTML에 넣지 않는다. */
  function emphasize(text, keywords) {
    var raw = String(text === null || text === undefined ? '' : text);
    if (!raw) return '';
    var terms = [];
    (keywords || []).forEach(function (k) {
      if (!k) return;
      if (typeof k === 'string') { terms.push(k); return; }
      if (k.k) terms.push(k.k);
      (k.aliases || []).forEach(function (a) { if (a) terms.push(a); });
    });
    terms = terms.filter(function (t, i, arr) { return t && arr.indexOf(t) === i; })
      .sort(function (a, b) { return b.length - a.length; });
    if (!terms.length) return esc(raw);
    var marks = [];
    terms.forEach(function (t) {
      var from = 0, at;
      while ((at = raw.indexOf(t, from)) >= 0) {
        marks.push([at, at + t.length]);
        from = at + t.length;
      }
    });
    if (!marks.length) return esc(raw);
    marks.sort(function (a, b) { return a[0] - b[0] || b[1] - a[1]; });
    var merged = [marks[0]];
    for (var i = 1; i < marks.length; i++) {
      var last = merged[merged.length - 1];
      if (marks[i][0] <= last[1]) { if (marks[i][1] > last[1]) last[1] = marks[i][1]; }
      else merged.push(marks[i]);
    }
    var out = '', pos = 0;
    merged.forEach(function (m) {
      out += esc(raw.slice(pos, m[0]));
      out += '<b class="hl">' + esc(raw.slice(m[0], m[1])) + '</b>';
      pos = m[1];
    });
    return out + esc(raw.slice(pos));
  }

  return {
    uid: uid, dayKey: dayKey, sinceISO: sinceISO, esc: esc, norm: norm, emphasize: emphasize,
    answerMatch: answerMatch, hasKeyword: hasKeyword, shuffle: shuffle, shuffleBy: shuffleBy,
    wordKind: wordKind, wordBank: wordBank, koCompare: koCompare, clamp: clamp,
    hhmmss: hhmmss, mmssMin: mmssMin, nowISO: nowISO, addMinutes: addMinutes,
    timeHM: timeHM, dateKo: dateKo, pad2: pad2
  };
})();

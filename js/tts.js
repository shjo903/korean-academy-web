/* 자체 음성(Web Speech) + 전자펜 판서 스트로크.
   SPEC 7장: 무거운 영상 대신 밝고 빠른 하이텐션 음성과 카드 위 판서로 개념을 설명한다. */
window.KorTTS = (function () {
  var lastVoice = null;
  function synth() {
    try { return window.speechSynthesis || null; } catch (e) { return null; }
  }
  function supported() { return !!(synth() && window.SpeechSynthesisUtterance); }
  function pickVoice() {
    var s = synth();
    if (!s) return null;
    if (lastVoice) return lastVoice;
    var list = [];
    try { list = s.getVoices() || []; } catch (e) { list = []; }
    var ko = list.filter(function (v) { return /ko(-|_)?KR/i.test(v.lang || ''); });
    /* 여성·밝은 음색을 우선 고른다(이름에 female/Yuna/Google 이 들어간 것) */
    ko.sort(function (a, b) {
      var score = function (v) {
        var n = String(v.name || '');
        var s2 = 0;
        if (/female|yuna|google|여성/i.test(n)) s2 += 2;
        if (/male|남성/i.test(n)) s2 -= 1;
        return s2;
      };
      return score(b) - score(a);
    });
    lastVoice = ko[0] || list[0] || null;
    return lastVoice;
  }
  function stop() {
    var s = synth();
    if (s) { try { s.cancel(); } catch (e) {} }
  }
  /* text: 읽을 문장, opts.onend */
  function speak(text, opts) {
    opts = opts || {};
    stop();
    var s = synth();
    if (!s || !window.SpeechSynthesisUtterance) { if (opts.onend) opts.onend(); return false; }
    var clean = String(text || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
    if (!clean) { if (opts.onend) opts.onend(); return false; }
    var u = new window.SpeechSynthesisUtterance(clean);
    u.lang = 'ko-KR';
    var v = pickVoice();
    if (v) u.voice = v;
    u.rate = opts.rate || 1.42;      /* 하이텐션: 빠르게 */
    u.pitch = opts.pitch || 1.32;    /* 밝게 */
    u.volume = 1;
    if (opts.onend) u.onend = opts.onend;
    if (opts.onerror) u.onerror = opts.onerror;
    try { s.speak(u); } catch (e) { if (opts.onend) opts.onend(); return false; }
    return true;
  }
  /* 판서 스트로크 — 카드 내용에 맞춰 밑줄·동그라미·화살표를 그린다.
     viewBox 0 0 300 100 기준의 path 문자열 배열. */
  function strokes(kind) {
    if (kind === 'circle') return ['M150 20 C210 18 246 42 244 60 C242 80 198 90 148 88 C96 86 58 72 60 54 C62 34 104 22 152 22'];
    if (kind === 'arrow') return ['M40 70 C90 66 150 52 210 34', 'M210 34 l-14 2 M210 34 l-6 13'];
    if (kind === 'underline') return ['M36 72 C110 68 190 68 264 70'];
    return ['M36 30 C120 26 200 28 264 30'];
  }
  return { supported: supported, speak: speak, stop: stop, strokes: strokes };
})();

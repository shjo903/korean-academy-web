/* ==========================================================================
   국어끝판왕 — 홈·첫 화면 '차콜×골드' 테마 전환 (2026-12-24)
   --------------------------------------------------------------------------
   · 기본은 다크(A안). 헤더·로그인 화면 오른쪽의 [☀ 라이트] / [☾ 다크] 알약을
     누르면 html[data-theme] 이 바뀌고 localStorage('gongbu.home.theme') 에 저장된다.
   · 화면이 로그인·홈일 때만 html.cg-on 을 켠다 —
     수업·문제풀이·게임·모의고사 화면의 세븐 파스텔 색은 그대로 둔다.
   · 공부끝판왕 허브(work/gongbu-hub 78c8aec)의 전환 버튼과 같은 규칙.
   ========================================================================== */
(function () {
  var THEME_KEY = 'gongbu.home.theme';
  var root = document.documentElement;

  function currentTheme() { return root.getAttribute('data-theme') === 'light' ? 'light' : 'dark'; }

  function paintToggle() {
    var dark = currentTheme() === 'dark';
    var tip = dark ? '라이트 모드로 바꾸기' : '다크 모드로 바꾸기';
    var btns = document.querySelectorAll('[data-cg-toggle]');
    for (var i = 0; i < btns.length; i++) {
      var b = btns[i];
      var t = b.querySelector('.cg-tt-t');
      if (t) t.textContent = dark ? '라이트' : '다크';
      b.setAttribute('aria-label', tip);
      b.setAttribute('title', tip);
      b.setAttribute('aria-pressed', dark ? 'true' : 'false');
    }
    var meta = document.getElementById('metaThemeColor');
    if (meta) meta.setAttribute('content', dark ? '#1B1B1E' : '#FAF8F3');
  }

  function apply(t, save) {
    var theme = t === 'light' ? 'light' : 'dark';
    root.setAttribute('data-theme', theme);
    paintToggle();
    if (save) { try { localStorage.setItem(THEME_KEY, theme); } catch (e) {} }
  }

  function cgOn() {
    var home = document.getElementById('homeView');
    var login = document.getElementById('loginView');
    var on = (home && !home.hidden) || (login && !login.hidden);
    if (on) root.classList.add('cg-on'); else root.classList.remove('cg-on');
  }

  function boot() {
    apply(currentTheme(), false);
    var btns = document.querySelectorAll('[data-cg-toggle]');
    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener('click', function () {
        apply(currentTheme() === 'dark' ? 'light' : 'dark', true);
      });
    }
    cgOn();
    if (typeof MutationObserver === 'function') {
      var mo = new MutationObserver(cgOn);
      ['homeView', 'loginView'].forEach(function (id) {
        var n = document.getElementById(id);
        if (n) mo.observe(n, { attributes: true, attributeFilter: ['hidden'] });
      });
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();

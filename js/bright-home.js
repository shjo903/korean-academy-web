/* ==========================================================================
   국어끝판왕 — 홈·첫 화면 '영어끝판왕식 밝은 홈' (2026-12-24)
   --------------------------------------------------------------------------
   · 화면이 로그인·홈일 때만 html.bh-on 을 켠다 —
     수업·문제풀이·게임·모의고사 화면의 세븐 파스텔 색은 그대로 둔다.
   · 홈이 열려 있을 때만 html.bh-on 이라서, bright-home.css 의 새하얀 바탕·
     과목 주색깔 타일이 홈·첫 화면에만 걸린다.
   ========================================================================== */
(function () {
  var root = document.documentElement;

  function homeOn() {
    var home = document.getElementById('homeView');
    var login = document.getElementById('loginView');
    var show = (home && !home.hidden) || (login && !login.hidden);
    if (show) root.classList.add('bh-on'); else root.classList.remove('bh-on');
  }

  function boot() {
    homeOn();
    if (typeof MutationObserver === 'function') {
      var mo = new MutationObserver(homeOn);
      ['homeView', 'loginView'].forEach(function (id) {
        var n = document.getElementById(id);
        if (n) mo.observe(n, { attributes: true, attributeFilter: ['hidden'] });
      });
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();

/* 👑 코카톡 원장 통합 허브 ↔ 이 앱 다리 (2026-12-03)
   허브(koka-parent.vercel.app/admin.html)의 iframe 안에서 열렸을 때만 동작한다.

   · 허브가 보낸 선생님 아이디·비밀번호를 이 앱의 로그인 화면에 채우고 [들어가기]를 대신 누른다.
     → 원장님·부원장님이 허브에 한 번 로그인하면 수학·과학사회·영어·진단검사도 다시 넣지 않는다.
   · 보낸 사람이 허브(부모 창)이고 그 주소가 코카톡 허브일 때만 받는다. 값은 어디에도 저장하지 않는다.
   · 허브 밖(주소를 직접 연 경우)에서는 아무 일도 하지 않는다.
   · 이 파일은 네 앱(수학·과학사회·영어·진단검사)에 같은 내용으로 들어간다. */
(function(){
  if (typeof window === 'undefined' || typeof document === 'undefined') return;
  if (window.self === window.top) return;                       /* 허브 안에서만 */

  var HUB_ORIGINS = ['https://koka-parent.vercel.app', 'http://localhost:8080', 'http://127.0.0.1:8080'];
  var ID_SEL  = ['staffId', 'adminId', 'admin-id', 'loginId', 'login-id'];
  var PIN_SEL = ['staffPin', 'pinInput', 'adminPin', 'admin-pin', 'pin'];
  var BTN_SEL = ['loginBtn', 'staffLoginBtn', 'pinBtn', 'btnLogin', 'btn-login'];

  function el(ids){
    for (var i = 0; i < ids.length; i++){
      var n = document.getElementById(ids[i]);
      if (n) return n;
    }
    return null;
  }
  function shown(n){
    if (!n) return false;
    if (n.hidden) return false;
    if (n.offsetParent !== null) return true;                   /* 화면에 그려졌다 */
    return !!(n.getClientRects && n.getClientRects().length);   /* 레이아웃 전이면 0 */
  }
  function setVal(n, v){
    try {
      var d = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(n), 'value');
      if (d && d.set) d.set.call(n, v); else n.value = v;
    } catch (e) { try { n.value = v; } catch (e2) { return; } }
    try {
      n.dispatchEvent(new Event('input', {bubbles: true}));
      n.dispatchEvent(new Event('change', {bubbles: true}));
    } catch (e3) {}
  }
  var didFill = false;                                          /* 이미 채워 넣었으면 안내를 덮지 않는다 */
  function post(state){
    try { window.parent.postMessage({kokaHub: 'status', state: state}, '*'); } catch (e) {}
  }
  /* 로그인 화면을 채운다. 이미 값이 적혀 있거나 이미 들어가 있으면 건드리지 않는다. */
  function attempt(login, pin){
    var p = el(PIN_SEL);
    if (!shown(p)){ post('login-needed'); return false; }       /* 로그인 화면이 아직 안 보임 = 이미 들어감 */
    if (String(p.value || '')) { post('login-needed'); return false; }
    var id = el(ID_SEL);
    if (id && shown(id) && !String(id.value || '')) setVal(id, login || 'admin');
    setVal(p, pin);
    didFill = true;
    var b = el(BTN_SEL);
    if (b && shown(b)){ try { b.click(); } catch (e) {} }
    post('filled');
    /* 로그인이 끝나 로그인 화면이 사라졌는지 잠깐 지켜본다 — 허브에 '로그인됨'을 알린다 */
    (function watch(n){
      setTimeout(function(){
        if (!shown(el(PIN_SEL))){ post('logged-in'); return; }
        if (n < 6) watch(n + 1);
      }, 700);
    })(0);
    return true;
  }

  window.addEventListener('message', function(e){
    if (e.source !== window.parent) return;                     /* 부모 창이 보낸 것만 */
    if (HUB_ORIGINS.indexOf(String(e.origin)) < 0) return;      /* 코카톡 허브만 */
    var d = e.data || {};
    if (d.kokaHub !== 'auth') return;
    var login = String(d.login || 'admin'), pin = String(d.pin || '');
    if (!pin) return;
    var n = 0;
    (function tick(){
      if (attempt(login, pin)) return;
      if (++n >= 8) return;
      setTimeout(tick, 400);                                    /* 화면 스크립트가 늦게 뜨는 경우 */
    })();
  }, false);

  /* 허브에 지금 상태를 알린다 — 허브가 아이디·비밀번호를 보낼지 정한다 */
  function hello(){
    if (!window.parent || window.parent === window) return;
    if (didFill) return;
    post(shown(el(PIN_SEL)) ? 'login-needed' : 'logged-in');
  }
  if (document.readyState === 'loading')
    document.addEventListener('DOMContentLoaded', function(){ setTimeout(hello, 700); });
  else setTimeout(hello, 700);
})();

/* 📱 학생용 통합 학습 패드 ↔ 과학사회끝판왕 앱 다리 (2026-12-03)
   패드(study.html, koka-parent)의 iframe 안에서 열렸을 때만 동작한다.

   · 패드가 보낸 학생 아이디·비밀번호로 로그인 화면을 대신 채우고 [학습 시작하기]까지 누른다.
     → 학생은 패드에서 한 번만 로그인하면 과목을 바꿔도 다시 입력하지 않는다.
   · 원장·부원장(role=owner/vice)이면 [원장님 미리보기]로 연다(기록은 저장되지 않는다).
   · 패드가 "이 과목 수업을 마쳐 달라"고 하면(finish):
       그 과목의 오늘 수업 리포트를 학부모 코카톡 방으로 보내고(이미 보냈으면 건너뜀)
       서버 세션을 닫은 뒤 패드에 'finished' 를 알린다.
     → 패드에서 하원을 깜박하고 과목을 바꿔도 리포트가 빠지지 않는다.
   · 보낸 사람이 패드(부모 창)이고 그 주소가 코카톡 패드일 때만 받는다. 값은 저장하지 않는다.
   · 패드 밖(주소를 직접 연 경우)에서는 아무 일도 하지 않는다. */
(function(){
  if (typeof window === 'undefined' || typeof document === 'undefined') return;
  if (window.self === window.top) return;                       /* 패드 안에서만 */

  var SELF = String((typeof location !== 'undefined' && location.origin) || '');
  var PAD_ORIGINS = ['https://koka-parent.vercel.app'];
  function isPad(origin){
    var o = String(origin || '');
    if (PAD_ORIGINS.indexOf(o) >= 0) return true;
    return /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(o);   /* 작업용 컴퓨터 */
  }

  function $(id){ return document.getElementById(id); }
  function shown(n){
    if (!n) return false;
    if (n.hidden) return false;
    if (n.offsetParent !== null) return true;
    return !!(n.getClientRects && n.getClientRects().length);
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
  function post(kind, extra){
    var m = {kokaPad: kind};
    if (extra) for (var k in extra) m[k] = extra[k];
    try { window.parent.postMessage(m, '*'); } catch (e) {}
  }
  function isStaff(role){ return role === 'owner' || role === 'vice' || role === 'teacher'; }
  function currentStudentName(){
    try {
      var S = window.KorStore;
      var s = S && S.session ? S.session() : null;
      return s && s.student ? String(s.student.name || '') : '';
    } catch (e) { return ''; }
  }

  var auth = null, filled = false, finishing = null, watching = false;

  function fillStudent(){
    var idEl = $('loginId');
    if (!idEl) return false;
    if (String(idEl.value || '').trim().toLowerCase() !== String(auth.login || '').toLowerCase()) setVal(idEl, auth.login);
    var clr = document.querySelector('.key[data-k="clr"]');
    if (clr) clr.click();
    var digits = String(auth.pin || '').split('');
    for (var i = 0; i < digits.length; i++){
      var k = document.querySelector('.key[data-k="' + digits[i] + '"]');
      if (!k) return false;
      k.click();
    }
    filled = true;
    post('filled');
    if (!shown($('loginView'))){ post('logged-in'); return true; }   /* 바로 들어간 경우 */
    watchLogin();
    return true;
  }

  function fillStaff(){
    /* 선생님 칸이 없는 앱(수학)은 학생 로그인 칸에 그대로 넣는다 —
       아이디가 학생이 아니면 앱이 스스로 [원장님 미리보기]로 넘어간다. */
    if (!$('staffPw')) return fillStudent();
    var idEl = $('loginId');
    if (idEl && String(idEl.value || '').trim().toLowerCase() !== String(auth.login || 'admin').toLowerCase()) setVal(idEl, auth.login || 'admin');
    var box = $('staffLogin');
    if (box && box.hidden){
      var tg = $('staffToggle');
      if (tg) tg.click();
    }
    var pw = $('staffPw');
    if (!shown(pw)) return false;
    setVal(pw, auth.pin);
    var b = $('staffOpen');
    if (b) b.click();
    filled = true;
    post('filled');
    if (!shown($('loginView'))){ post('logged-in'); return true; }   /* 바로 들어간 경우 */
    watchLogin();
    return true;
  }

  /* 로그인 화면이 사라졌는지 잠깐 지켜보고 패드에 알린다 */
  function watchLogin(){
    if (watching || typeof setTimeout !== 'function') return;
    watching = true;
    (function tick(n){
      setTimeout(function(){
        if (!shown($('loginView'))){ watching = false; post('logged-in'); return; }
        if (n < 14) tick(n + 1);
        else { watching = false; filled = false; post('error', {message: '로그인하지 못했습니다. 아이디·비밀번호를 확인해 주세요.'}); }
      }, 700);
    })(0);
  }

  function attempt(){
    if (!auth) return false;
    var lv = $('loginView');
    if (!shown(lv)){
      /* 이미 들어가 있음 — 같은 학생이면 그대로, 다른 학생이면 마치고 새로 로그인 */
      var cur = currentStudentName();
      var want = String(auth.name || '');
      if (cur && want && cur !== want && !isStaff(auth.role)){
        finish('switch').then(function(){ filled = false; retry(0); });
        return true;
      }
      post('logged-in');
      return true;
    }
    return isStaff(auth.role) ? fillStaff() : fillStudent();
  }

  function retry(n){
    if (!auth) return;
    if (attempt()) return;
    if (n < 12 && typeof setTimeout === 'function') setTimeout(function(){ retry(n + 1); }, 400);
  }

  function finish(reason){
    if (finishing) return finishing;
    finishing = new Promise(function(resolve){
      var T = window.KorPadTarget;
      var fn = T && T.finish;
      if (!fn){ post('finished', {ok: false, error: 'no_target'}); resolve({ok: false}); return; }
      var done = false;
      function end(r){
        if (done) return;
        done = true;
        post('finished', r || {ok: true});
        resolve(r || {ok: true});
      }
      try {
        var p = fn(reason || 'switch');
        if (p && typeof p.then === 'function') p.then(end, function(){ end({ok: true, report: 'error'}); });
        else end({ok: true});
      } catch (e){ end({ok: false, error: 'exception'}); }
    }).then(function(r){ finishing = null; return r; });
    return finishing;
  }

  function onMessage(e){
    if (!e || !e.source || e.source !== window.parent) return;      /* 부모 창이 보낸 것만 */
    if (!isPad(e.origin)) return;                                   /* 코카톡 패드만 */
    var d = e.data || {};
    if (!d || typeof d !== 'object' || !d.kokaPad) return;
    if (d.kokaPad === 'auth'){
      var pin = String(d.pin || '');
      if (!pin) return;
      auth = {login: String(d.login || ''), pin: pin, name: String(d.name || ''), role: String(d.role || '')};
      retry(0);
    } else if (d.kokaPad === 'finish'){
      finish(d.reason);
    }
  }
  window.addEventListener('message', onMessage, false);

  /* 화면 스크립트가 늦게 떠도 패드가 먼저 로그인 정보를 보낼 수 있게, 준비되면 hello 로 알린다 */
  function hello(){
    if (typeof window.parent === 'undefined' || window.parent === window) return;
    post('hello');
    /* 패드가 아직 안 보냈으면 한 번 더 */
    retry(0);
  }
  if (document.readyState === 'loading' && document.addEventListener){
    document.addEventListener('DOMContentLoaded', function(){ if (typeof setTimeout === 'function') setTimeout(hello, 600); });
  } else if (typeof setTimeout === 'function') setTimeout(hello, 600);

  window.KorPadBridge = {version: '20261203a', finish: finish, isPad: isPad, state: function(){
    return {auth: auth ? {login: auth.login, name: auth.name, role: auth.role} : null, filled: filled};
  }};
})();

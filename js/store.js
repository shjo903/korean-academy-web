/* 저장소 계층 — 화면은 이 모듈만 알면 된다.
   서버 모드: Supabase RPC (학생 PIN 로그인은 서버에서 검증, 토큰으로만 기록 접근)
   데모 모드: 이 브라우저의 localStorage (수업 시연·화면 확인용, 실제 배포에서는 쓰지 않음)
   네트워크가 끊겨도 채점 결과는 대기열에 쌓아 두었다가 다시 보낸다. */
window.KorStore = (function(){
  var U = window.KorUtil;
  var cfg = window.KOR_CONFIG || {};
  var SESSION_KEY = 'kor.session.v1';
  var QUEUE_KEY = 'kor.queue.v1';
  var DEMO_KEY = 'kor.demo.v1';
  var RUN_KEY = 'kor.run.v1';

  var client = null;
  var mode = 'demo';
  var session = null;
  var lastError = '';

  function ls(){ return window.localStorage; }
  function readJSON(k, dflt){
    try { var v = ls().getItem(k); return v ? JSON.parse(v) : dflt; } catch (e) { return dflt; }
  }
  function writeJSON(k, v){ try { ls().setItem(k, JSON.stringify(v)); } catch (e) {} }

  function hasKeys(){
    var u = String(cfg.SUPABASE_URL || '').trim();
    var k = String(cfg.SUPABASE_ANON_KEY || '').trim();
    return /^https?:\/\/.+\.supabase\.(co|in)$/.test(u.replace(/\/$/, '')) && k.length > 20;
  }
  function init(){
    if (cfg.DEMO === 'on' || !hasKeys()){
      mode = 'demo';
    } else if (cfg.DEMO === 'off' || hasKeys()){
      mode = 'supabase';
    }
    if (mode === 'supabase'){
      try {
        var g = window.supabase;
        var factory = (g && g.createClient) ? g.createClient : null;
        if (!factory) throw new Error('supabase-js 라이브러리를 불러오지 못했습니다.');
        client = factory(String(cfg.SUPABASE_URL).replace(/\/$/, ''), String(cfg.SUPABASE_ANON_KEY), {
          auth: { persistSession: false, autoRefreshToken: false }
        });
      } catch (e) {
        lastError = e.message;
        mode = 'demo';
      }
    }
    session = readJSON(SESSION_KEY, null);
    if (session && !session.token && mode === 'supabase') session = null;
    /* 체험(?demo=1)으로 만든 이 기기 세션이 서버 모드에 남아 있으면 지운다 */
    if (session && mode === 'supabase' && /^demo-/.test(String(session.token || ''))) {
      session = null;
      try { ls().removeItem(SESSION_KEY); } catch (e) {}
    }
    if (mode === 'demo') demoDb();
    return mode;
  }
  function modeName(){ return mode; }
  /* 원장님 미리보기 — 선생님 계정으로 들어왔을 때 학생 화면을 자유롭게 보되,
     채점·알림·출석·설정 어느 것도 서버(또는 이 기기 통계)에 남기지 않는다. */
  var preview = false;
  function setPreview(on){ preview = !!on; }
  function inPreview(){ return preview; }
  function currentSession(){ return session; }
  function saveSession(s){ session = s; if (s) writeJSON(SESSION_KEY, s); else { try { ls().removeItem(SESSION_KEY); } catch (e) {} } }

  /* ---------------- Supabase RPC ---------------- */
  function rpc(fn, args){
    if (!client) return Promise.reject(new Error('서버에 연결되어 있지 않습니다.'));
    return client.rpc(fn, args || {}).then(function(res){
      if (res.error) throw new Error(res.error.message || 'server_error');
      return res.data;
    });
  }
  function token(){ return session && session.token ? session.token : null; }

  /* ---------------- 데모 저장소 ---------------- */
  function mulberry(seed){
    var a = seed >>> 0;
    return function(){
      a += 0x6D2B79F5;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function isoAt(daysAgo, hour, min){
    var d = new Date();
    d.setDate(d.getDate() - daysAgo);
    d.setHours(hour, min || 0, 0, 0);
    return d.toISOString();
  }
  function seedDemoDb(){
    var now = new Date();
    function daysAgo(n, h, m){
      var d = new Date(now.getTime() - n * 86400000);
      d.setHours(h, m || 0, 0, 0);
      return d.toISOString();
    }
    var students = [
      { id: 'st-minjun', login_id: 'minjun', name: '김민준', grade: '중2', class_name: 'A반', pin: '1234',
        memo: '맞춤법은 강점, 문법 용어는 조금 더 연습이 필요합니다.', active: true, created_at: daysAgo(60, 10) },
      { id: 'st-seoyeon', login_id: 'seoyeon', name: '이서연', grade: '중1', class_name: 'B반', pin: '1234',
        memo: '', active: true, created_at: daysAgo(55, 11) },
      { id: 'st-jihoon', login_id: 'jihoon', name: '박지훈', grade: '중2', class_name: 'A반', pin: '1234',
        memo: '현대시 표현법을 게임 모드로 반복 중입니다.', active: true, created_at: daysAgo(48, 14) }
    ];
    /* 원장(admin)·부원장(vice) 공동 관리자 — 2026-12-03. 비밀번호는 처음에 같다. */
    var staff = [{ id: 'staff-owner', login_id: 'admin', name: '원장', role: 'owner', pin: '2468', active: true },
                 { id: 'staff-vice', login_id: 'vice', name: '부원장', role: 'vice', pin: '2468', active: true }];
    var attempts = [], runs = [];
    var seed = [
      { st: 'st-minjun', unit: 'ele-vocab', unitName: '헷갈리는 맞춤법과 기초 어휘', n: 1, ok: 0.78, kinds: ['mc','blank','ox'] },
      { st: 'st-minjun', unit: 'mid-grammar', unitName: '음운과 품사 — 중학 문법의 뼈대', n: 3, ok: 0.86, kinds: ['mc','blank'] },
      { st: 'st-seoyeon', unit: 'ele-read', unitName: '중심 문장과 근거 찾기', n: 2, ok: 0.9, kinds: ['blank','ox'] },
      { st: 'st-jihoon', unit: 'mid-lit', unitName: '현대시와 소설 — 표현법·시점·갈등', n: 4, ok: 0.62, kinds: ['mc','ox'] },
      { st: 'st-jihoon', unit: 'hig-reading', unitName: '비문학 구조 독해와 문법 함정', n: 1, ok: 0.74, kinds: ['mc','blank'] }
    ];
    seed.forEach(function(row, ri){
      var runId = 'run-demo-' + ri;
      var t0 = daysAgo(row.n, 19, 0);
      runs.push({ id: runId, student_id: row.st, course_id: row.unit, mode: 'all',
                  started_at: t0, finished_at: new Date(Date.parse(t0) + 35 * 60000).toISOString() });
      row.kinds.forEach(function(kind, i){
        var ok = (i % 3 !== 2) ? true : (row.ok > 0.8);
        attempts.push({
          id: 'a' + (ri * 10 + i), client_id: 'demo-' + ri + '-' + i, student_id: row.st, run_id: runId,
          course_id: row.unit, type_id: row.unit, item_id: row.unit + '-' + kind + (i + 1), kind: kind,
          fmt: kind === 'mc' ? 'mc' : (kind === 'ox' ? 'ox' : 'blank'),
          is_correct: ok, answer_value: ok ? '정답' : '오답', answer_text: '',
          tries: ok ? 1 : 2, seconds: 35 + i * 12, timed_out: false,
          cause: ok ? '' : (i % 2 ? 'concept' : 'condition'), hint_level: ok ? 0 : 1,
          level: '중', created_at: new Date(Date.parse(t0) + i * 4 * 60000).toISOString()
        });
      });
    });
    return { v: 1, created_at: new Date().toISOString(), students: students, staff: staff,
             attempts: attempts, runs: runs };
  }
  function demoDb(){
    var d = readJSON(DEMO_KEY, null);
    if (d && d.v === 1 && d.students && d.students.length) return demoEnsure(d);
    d = seedDemoDb();
    writeJSON(DEMO_KEY, d);
    return demoEnsure(d);
  }
  /* 새로 붙은 저장 칸(설정 · 복습큐 · 출결 · 알림)은 예전 저장본에도 없을 수 있어 채워 준다 */
  function demoEnsure(d){
    if (!d) return d;
    if (!d.settings) d.settings = {};
    if (!d.state) d.state = {};
    if (!d.attendance) d.attendance = [];
    if (!d.alerts) d.alerts = [];
    return d;
  }
  function demoSave(d){ writeJSON(DEMO_KEY, d); }
  function demoReset(){ try { ls().removeItem(DEMO_KEY); } catch (e) {} demoDb(); }
  function demoStudent(id){ return demoDb().students.filter(function(s){ return s.id === id; })[0] || null; }

  /* ---------------- 세션/로그인 ---------------- */
  function normLogin(v){ return String(v === null || v === undefined ? '' : v).trim(); }
  function loginStudent(loginId, pin){
    var id = normLogin(loginId), p = normLogin(pin);
    if (!id) return Promise.resolve({ok: false, error: 'id_required', message: '이름 또는 아이디를 입력하세요.'});
    if (!/^\d{4}$/.test(p)) return Promise.resolve({ok: false, error: 'pin_format', message: 'PIN은 숫자 4자리입니다.'});

    if (mode === 'demo'){
      var db = demoDb();
      var hits = db.students.filter(function(s){
        return String(s.login_id).toLowerCase() === id.toLowerCase() || s.name === id;
      });
      if (!hits.length) return Promise.resolve({ok: false, error: 'not_found', message: '등록된 학생을 찾을 수 없습니다. 선생님께 확인하세요.'});
      if (hits.length > 1) return Promise.resolve({ok: false, error: 'ambiguous', message: '같은 이름의 학생이 여러 명입니다. 아이디로 로그인하세요.'});
      var st = hits[0];
      if (st.active === false) return Promise.resolve({ok: false, error: 'inactive', message: '사용이 중지된 계정입니다. 선생님께 문의하세요.'});
      if (String(st.pin) !== p) return Promise.resolve({ok: false, error: 'pin', message: 'PIN이 맞지 않습니다.'});
      saveSession({role: 'student', token: 'demo-' + st.id, student: publicStudent(st), at: new Date().toISOString()});
      return Promise.resolve({ok: true, student: publicStudent(st)});
    }
    return rpc('student_login', {p_login: id, p_pin: p}).then(function(d){
      if (!d || !d.ok) return {ok: false, error: (d && d.error) || 'fail', message: (d && d.message) || '로그인하지 못했습니다.'};
      saveSession({role: 'student', token: d.token, student: d.student, at: new Date().toISOString()});
      return {ok: true, student: d.student};
    }).catch(function(e){
      return {ok: false, error: 'network', message: '서버에 연결하지 못했습니다. (' + e.message + ')'};
    });
  }
  function publicStudent(s){
    return {id: s.id, name: s.name, login_id: s.login_id, grade: s.grade || '', class_name: s.class_name || ''};
  }

  /* =====================================================================
     🧪 처음 온 학생 체험 입장 (2026-12-08 원장님 지시 — 수학·과사역과 같은 규칙)
     서버는 수학 앱과 **같은 Supabase·같은 RPC(trial_login)** 를 쓴다.
     · 이름 + 휴대폰 번호 8자리로 trial_students 를 대조하고, 처음이면 students 행을 하나 만든다.
     · 이미 수학·영어·과사역에서 체험한 학생이 같은 이름·번호로 들어오면 같은 student_id·같은 기록으로
       이어진다 — 이 앱의 과목('국어')만 더해진다.
     · 입장에 성공한 뒤에만 엄마(보호자) 번호·학교·과목을 학생 설정에 적는다 — 실패해도 입장은 그대로.
       이 앱 설정은 'kor:' 접두어(kor:settings), 과목을 합치는 칸은 수학 앱이 읽는 접두어 없는 'settings'.
     · 학년·학기는 묻지 않는다(체험한 단원을 보고 선생님 화면 [등록]이 잡는다).
     · 원장님이 [삭제]한 조합은 서버가 입장을 거부한다. */
  var MY_SUBJECT = '국어';
  function subjectParts(v){
    return String(v === null || v === undefined ? '' : v).split(',')
      .map(function(x){ return x.replace(/^\s+|\s+$/g, ''); }).filter(Boolean);
  }
  /* 과목 합치기 — 이미 적힌 과목에서 이 앱의 과목만 빼고 뒤에 붙인다('수학' → '수학, 국어') */
  function mergeSubject(prev, mine){
    var out = [], parts = subjectParts(prev);
    for (var i = 0; i < parts.length; i++){
      if (parts[i] === mine || parts[i].split('·').indexOf(mine) >= 0) continue;
      out.push(parts[i]);
    }
    if (mine) out.push(mine);
    return out.join(', ');
  }
  /* 다른 과목 앱(수학)의 학생 설정은 접두어 없는 'settings' 키다 — 과목을 합칠 때만 읽고 쓴다 */
  function otherSettingsGet(){
    if (preview) return Promise.resolve(null);
    if (mode === 'demo'){
      var db = demoDb();
      var v = db.state['student|' + myId() + '|settings'];
      return Promise.resolve(v === undefined ? null : v);
    }
    return rpc('state_get', {p_token: token(), p_kind: 'student', p_key: 'settings'})
      .then(function(d){ return d && d.value !== undefined ? d.value : d; })
      .catch(function(){ return null; });
  }
  function otherSettingsPut(obj){
    if (mode === 'demo'){
      var db = demoDb();
      db.state['student|' + myId() + '|settings'] = obj;
      demoSave(db);
      return Promise.resolve({ok: true});
    }
    return rpc('state_put', {p_token: token(), p_kind: 'student', p_key: 'settings', p_value: obj})
      .then(function(d){ return d || {ok: true}; })
      .catch(function(e){ return {ok: false, message: e.message}; });
  }

  function trialLogin(name, phone8, confirm, guardian8, profile){
    var n = normLogin(name);
    var p = String(phone8 === null || phone8 === undefined ? '' : phone8).replace(/\D/g, '');
    var g = String(guardian8 === null || guardian8 === undefined ? '' : guardian8).replace(/\D/g, '');
    if (!/^\d{8}$/.test(g)) g = '';                 /* 엄마 번호는 8자리일 때만 적는다 */
    var pf = profile || {};
    var pfSchool = String(pf.school || '').replace(/\s+/g, '');
    if (pfSchool.length > 20) pfSchool = pfSchool.slice(0, 20);
    var pfSubject = String(pf.subject || MY_SUBJECT).trim();
    if (!n) return Promise.resolve({ok: false, error: 'id_required', message: '이름 또는 아이디를 입력하세요.'});
    if (!/^\d{8}$/.test(p)) return Promise.resolve({ok: false, error: 'pin_format', message: '전화번호 8자리를 다시 확인해 주세요.'});
    function keepProfile(res){
      if (!res || !res.ok) return Promise.resolve(res);
      var patch = {};
      if (g) patch.parentPhone = '010-' + g.slice(0, 4) + '-' + g.slice(4);
      if (pfSchool) patch.school = pfSchool;
      if (pfSubject) patch.subject = pfSubject;      /* 이 앱(국어)의 과목 */
      if (!Object.keys(patch).length) return Promise.resolve(res);
      return settingsSave(patch).then(function(){
        if (!pfSubject) return res;
        return otherSettingsGet().then(function(cur){
          if (cur && typeof cur !== 'object') cur = null;
          if (cur && cur.ok === false) cur = null;      /* 토큰 오류 응답은 없는 것으로 본다 */
          var prev = cur ? String(cur.subject || '') : '';
          var merged = mergeSubject(prev, pfSubject);
          if (cur && merged === prev) return res;
          var next = {};
          if (cur) for (var k in cur) next[k] = cur[k];
          next.subject = merged;
          /* 학교·엄마 번호는 비어 있을 때만 적는다 — 수학 쪽에 이미 있던 값을 덮지 않는다 */
          if (!next.school && pfSchool) next.school = pfSchool;
          if (!next.parentPhone && g) next.parentPhone = '010-' + g.slice(0, 4) + '-' + g.slice(4);
          next.updatedAt = new Date().toISOString();
          return otherSettingsPut(next).then(function(){ return res; }, function(){ return res; });
        }, function(){ return res; });
      }, function(){ return res; });
    }

    if (mode === 'demo'){
      var db = demoDb();
      var tr = (db.trials || []).filter(function(t){ return t.name === n && t.phone8 === p; })[0];
      if (tr){
        if (tr.state === 'blocked') return Promise.resolve({ok: false, error: 'blocked', message: '체험 입장이 제한되었습니다. 선생님께 문의하세요.'});
        var st0 = db.students.filter(function(s){ return s.id === tr.student_id; })[0];
        if (!st0 || st0.active === false) return Promise.resolve({ok: false, error: 'blocked', message: '체험 입장이 제한되었습니다. 선생님께 문의하세요.'});
        tr.last_seen_at = new Date().toISOString();
        demoSave(db);
        saveSession({role: 'student', token: 'demo-' + st0.id, student: publicStudent(st0), trial: true, at: new Date().toISOString()});
        return keepProfile({ok: true, student: publicStudent(st0)});
      }
      if (!confirm) return Promise.resolve({ok: false, need_confirm: true, error: 'confirm', message: '전화번호를 한 번 더 확인해 주세요.'});
      var sid = 'st-' + String(U.uid()).slice(-8);
      var guard = 1;
      while (db.students.filter(function(x){ return x.id === sid; }).length > 0 && guard < 100){
        sid = 'st-' + String(U.uid()).slice(-8) + guard; guard += 1;
      }
      var rec = {id: sid, login_id: 'p' + p, name: n, grade: '', class_name: '', pin: '',
                 memo: '', active: true, created_at: new Date().toISOString()};
      db.students.push(rec);
      db.trials = db.trials || [];
      db.trials.push({name: n, phone8: p, student_id: sid, state: 'trial',
                      created_at: new Date().toISOString(), last_seen_at: new Date().toISOString()});
      demoSave(db);
      saveSession({role: 'student', token: 'demo-' + sid, student: publicStudent(rec), trial: true, at: new Date().toISOString()});
      return keepProfile({ok: true, student: publicStudent(rec)});
    }
    function fromServer(d){
      if (!d) return {ok: false, error: 'fail', message: '로그인하지 못했습니다.'};
      if (d.ok && d.token){
        saveSession({role: 'student', token: d.token, student: d.student, trial: true, at: new Date().toISOString()});
        return {ok: true, student: d.student};
      }
      return {ok: false, error: (d && d.error) || 'fail', need_confirm: !!(d && d.need_confirm),
              message: (d && d.message) || '로그인하지 못했습니다.'};
    }
    return rpc('trial_login', {p_name: n, p_phone8: p, p_confirm: !!confirm}).then(function(d){
      return keepProfile(fromServer(d));
    }, function(){
      /* 서버에 체험 입장 함수가 없거나 연결이 끊긴 경우 — 내부 오류 문구를 학생에게 보이지 않는다 */
      return {ok: false, error: 'network', message: '지금은 체험 입장을 할 수 없습니다. 선생님께 확인하세요.'};
    });
  }
  /* 가드 — 체험 세션인가 */
  function isTrial(){ return !!(session && session.trial); }
  function loginStaff(loginId, pin){
    var id = normLogin(loginId), p = normLogin(pin);
    if (!id) return Promise.resolve({ok: false, error: 'id_required', message: '아이디를 입력하세요.'});
    if (!/^\d{4,12}$/.test(p)) return Promise.resolve({ok: false, error: 'pin_format', message: '비밀번호는 숫자 4자리 이상입니다.'});
    if (mode === 'demo'){
      var db = demoDb();
      var s = db.staff.filter(function(x){ return x.login_id.toLowerCase() === id.toLowerCase(); })[0];
      if (!s) return Promise.resolve({ok: false, error: 'not_found', message: '등록되지 않은 선생님 계정입니다.'});
      if (String(s.pin) !== p) return Promise.resolve({ok: false, error: 'pin', message: '비밀번호가 맞지 않습니다.'});
      var staff = {id: s.id, name: s.name, login_id: s.login_id, role: s.role};
      saveSession({role: 'staff', token: 'demo-' + s.id, staff: staff, at: new Date().toISOString()});
      return Promise.resolve({ok: true, staff: staff});
    }
    return rpc('staff_login', {p_login: id, p_pin: p}).then(function(d){
      if (!d || !d.ok) return {ok: false, error: (d && d.error) || 'fail', message: (d && d.message) || '로그인하지 못했습니다.'};
      saveSession({role: 'staff', token: d.token, staff: d.staff, at: new Date().toISOString()});
      return {ok: true, staff: d.staff};
    }).catch(function(e){
      return {ok: false, error: 'network', message: '서버에 연결하지 못했습니다. (' + e.message + ')'};
    });
  }
  /* 2026-12-14 원장님(#73770) — 원장님 번호(010-8157-2002)로 연 '원장님 기기' 세션.
     서버 계정이 아니라 이 기기에만 남는 표시다. 부트에서 role:staff 를 보면
     로그인 없이 바로 미리보기(체험모드)로 들어간다 — 폰에서 다시 로그인하지 않는다. */
  function saveDirectorSession(staff){
    var s = staff || {id: 'dir-owner', name: '원장님', login_id: 'admin', role: 'owner'};
    saveSession({role: 'staff', token: 'dir-local', staff: s, director: true, at: new Date().toISOString()});
    return s;
  }
  function logout(){
    var t = token(), m = mode;
    saveSession(null);
    if (m === 'supabase' && t){
      return rpc('app_logout', {p_token: t}).catch(function(){}).then(function(){ return true; });
    }
    return Promise.resolve(true);
  }
  function restoreSession(role){
    if (!session) return null;
    if (role && session.role !== role) return null;
    if (mode === 'demo'){
      if (session.role === 'student'){
        var st = demoStudent(session.student && session.student.id);
        if (!st || st.active === false){ saveSession(null); return null; }
        session.student = publicStudent(st);
      } else if (session.role === 'staff'){
        var s = demoDb().staff.filter(function(x){ return x.id === (session.staff && session.staff.id); })[0];
        if (!s){ saveSession(null); return null; }
      }
    }
    return session;
  }

  /* ---------------- 학생 기록 ---------------- */
  function myRunId(){ var r = readJSON(RUN_KEY, {}); return (session && r[session.student ? session.student.id : '']) || null; }
  function setRunId(id){
    var r = readJSON(RUN_KEY, {});
    if (!session || !session.student) return;
    if (id) r[session.student.id] = id; else delete r[session.student.id];
    writeJSON(RUN_KEY, r);
  }
  function startRun(courseId, runMode){
    if (preview) return Promise.resolve(null);
    if (!session || session.role !== 'student') return Promise.resolve(null);
    if (mode === 'demo'){
      var id = 'run-' + U.uid();
      var db = demoDb();
      db.runs.push({id: id, student_id: session.student.id, course_id: courseId, mode: runMode || 'all',
                    started_at: new Date().toISOString(), finished_at: null});
      demoSave(db);
      setRunId(id);
      return Promise.resolve(id);
    }
    return rpc('start_run', {p_token: token(), p_course: courseId, p_mode: runMode || 'all'})
      .then(function(d){ setRunId(d); return d; })
      .catch(function(){ setRunId(null); return null; });
  }
  function finishRun(runId){
    if (preview) return Promise.resolve(true);
    if (!session || session.role !== 'student') return Promise.resolve(false);
    runId = runId || myRunId();
    if (!runId) return Promise.resolve(false);
    if (mode === 'demo'){
      var db = demoDb();
      db.runs.forEach(function(r){ if (r.id === runId) r.finished_at = new Date().toISOString(); });
      demoSave(db);
      setRunId(null);
      return Promise.resolve(true);
    }
    return rpc('finish_run', {p_token: token(), p_run: runId})
      .then(function(){ setRunId(null); return true; })
      .catch(function(){ return false; });
  }
  function queuePush(rec){
    var q = readJSON(QUEUE_KEY, []);
    q.push(rec);
    writeJSON(QUEUE_KEY, q);
  }
  function queueAll(){ return readJSON(QUEUE_KEY, []); }
  /* 대기열 중 지금 로그인한 학생의 것만 (다른 학생 기록을 섞어 보내지 않는다) */
  function myQueue(){
    var sid = session && session.student ? session.student.id : null;
    if (!sid) return [];
    return queueAll().filter(function(r){ return r.student_id === sid; });
  }
  function queueSize(){ return myQueue().length; }
  /* 채점 결과 1건 저장 — 실패하면 대기열에 넣고 queued:true */
  function submitAttempt(courseId, ev){
    /* 원장님 미리보기 — 채점 기록을 서버·대기열 어디에도 남기지 않는다 */
    if (preview) return Promise.resolve({saved: false, queued: false, preview: true});
    var rec = {
      client_id: U.uid(),
      student_id: session && session.student ? session.student.id : '',
      run_id: myRunId(),
      course_id: courseId,
      type_id: ev.type_id || '',
      item_id: ev.item_id,
      kind: ev.kind || 'main',
      fmt: ev.fmt || '',
      is_correct: !!ev.is_correct,
      answer_value: String(ev.answer_value === null || ev.answer_value === undefined ? '' : ev.answer_value).slice(0, 400),
      answer_text: String(ev.answer_text === null || ev.answer_text === undefined ? '' : ev.answer_text).slice(0, 400),
      tries: ev.tries || 1,
      seconds: Number(ev.seconds || 0),
      timed_out: !!ev.timed_out,
      cause: ev.cause ? String(ev.cause).slice(0, 20) : '',
      hint_level: Number(ev.hint_level || 0),
      level: ev.level ? String(ev.level).slice(0, 12) : '',
      created_at: new Date().toISOString()
    };
    if (mode === 'demo'){
      var db = demoDb();
      db.attempts.push({id: 'a' + (db.attempts.length + 1) + '-' + rec.client_id.slice(0, 6), client_id: rec.client_id,
                        student_id: rec.student_id, run_id: rec.run_id, course_id: rec.course_id,
                        type_id: rec.type_id, item_id: rec.item_id, kind: rec.kind, fmt: rec.fmt,
                        is_correct: rec.is_correct, answer_value: rec.answer_value,
                        answer_text: rec.answer_text, tries: rec.tries, seconds: rec.seconds,
                        timed_out: rec.timed_out, cause: rec.cause, hint_level: rec.hint_level,
                        level: rec.level, created_at: rec.created_at});
      demoSave(db);
      return Promise.resolve({saved: true, queued: false});
    }
    if (!session || !session.token){
      queuePush(rec);
      return Promise.resolve({saved: false, queued: true, error: 'no_session'});
    }
    return rpc('submit_attempt', {
      p_token: token(), p_client_id: rec.client_id, p_run: rec.run_id, p_course: rec.course_id,
      p_type: rec.type_id, p_item: rec.item_id, p_kind: rec.kind, p_fmt: rec.fmt,
      p_ok: rec.is_correct, p_value: rec.answer_value, p_answer: rec.answer_text,
      p_tries: rec.tries, p_at: rec.created_at,
      p_seconds: rec.seconds, p_timed_out: rec.timed_out, p_cause: rec.cause, p_hint_level: rec.hint_level
    }).then(function(d){
      if (d && d.ok === false){
        queuePush(rec);
        return {saved: false, queued: true, error: d.error};
      }
      return {saved: true, queued: false};
    }).catch(function(e){
      queuePush(rec);
      return {saved: false, queued: true, error: e.message};
    });
  }
  function queuedCount(){ return queueSize(); }
  /* 대기열 비우기 — 지금 로그인한 학생의 기록만, 성공한 것만 지운다 */
  function flush(){
    if (preview) return Promise.resolve({sent: 0, left: 0});
    if (mode === 'demo') { try { ls().removeItem(QUEUE_KEY); } catch (e) {} return Promise.resolve({sent: 0, left: 0}); }
    var mine = myQueue();
    if (!mine.length) return Promise.resolve({sent: 0, left: 0});
    if (!session || !session.token) return Promise.resolve({sent: 0, left: mine.length});
    var sent = 0;
    function removeClient(id){
      var all = queueAll().filter(function(r){ return r.client_id !== id; });
      writeJSON(QUEUE_KEY, all);
    }
    function step(){
      if (!mine.length) return Promise.resolve({sent: sent, left: 0});
      var rec = mine[0];
      return rpc('submit_attempt', {
        p_token: token(), p_client_id: rec.client_id, p_run: rec.run_id, p_course: rec.course_id,
        p_type: rec.type_id, p_item: rec.item_id, p_kind: rec.kind, p_fmt: rec.fmt,
        p_ok: rec.is_correct, p_value: rec.answer_value, p_answer: rec.answer_text,
        p_tries: rec.tries, p_at: rec.created_at,
        p_seconds: rec.seconds, p_timed_out: rec.timed_out, p_cause: rec.cause, p_hint_level: rec.hint_level
      }).then(function(d){
        if (d && d.ok === false){
          return {sent: sent, left: mine.length, error: d.error};
        }
        removeClient(rec.client_id);
        mine.shift(); sent += 1;
        return step();
      }).catch(function(){ return {sent: sent, left: mine.length}; });
    }
    return step();
  }
  function myAttempts(days){
    if (preview) return Promise.resolve([]);
    if (!session || !session.student) return Promise.resolve([]);
    if (mode === 'demo'){
      var sid = session.student.id;
      var since = U.sinceISO(days || 0);
      return Promise.resolve(demoDb().attempts.filter(function(a){
        return a.student_id === sid && (!since || a.created_at >= since);
      }));
    }
    return rpc('student_attempts', {p_token: token(), p_days: days || 0})
      .then(function(d){ return d || []; })
      .catch(function(){ return []; });
  }
  function myRuns(days){
    if (preview) return Promise.resolve([]);
    if (!session || !session.student) return Promise.resolve([]);
    if (mode === 'demo'){
      var sid = session.student.id;
      var since = U.sinceISO(days || 0);
      return Promise.resolve(demoDb().runs.filter(function(r){
        return r.student_id === sid && (!since || r.started_at >= since);
      }));
    }
    return rpc('student_runs', {p_token: token(), p_days: days || 0})
      .then(function(d){ return d || []; })
      .catch(function(){ return []; });
  }

  /* ---------------- 선생님 ---------------- */
  function listStudents(){
    if (mode === 'demo'){
      return Promise.resolve(demoDb().students.map(function(s){
        return {id: s.id, login_id: s.login_id, name: s.name, grade: s.grade, class_name: s.class_name,
                active: s.active !== false, memo: s.memo || '', created_at: s.created_at};
      }));
    }
    return rpc('staff_students', {p_token: token()}).then(function(d){ return d || []; });
  }
  function inAppCourses(courseId, prefixes){
    var list = prefixes || cfg.COURSE_PREFIXES || [];
    if (!list.length) return true;
    var id = String(courseId || '');
    for (var i = 0; i < list.length; i++) if (id.indexOf(list[i]) === 0) return true;
    return false;
  }
  function fetchAttempts(opts){
    opts = opts || {};
    if (mode === 'demo'){
      var since = U.sinceISO(opts.days || 0);
      return Promise.resolve(demoDb().attempts.filter(function(a){
        if (opts.studentId && a.student_id !== opts.studentId) return false;
        if (opts.courseId && a.course_id !== opts.courseId) return false;
        if (opts.appOnly !== false && !inAppCourses(a.course_id, opts.prefixes)) return false;
        return !since || a.created_at >= since;
      }));
    }
    return rpc('staff_attempts', {p_token: token(), p_student: opts.studentId || null, p_days: opts.days || 0})
      .then(function(d){
        var out = d || [];
        if (opts.appOnly !== false) out = out.filter(function(a){ return inAppCourses(a.course_id, opts.prefixes); });
        if (opts.courseId) out = out.filter(function(a){ return a.course_id === opts.courseId; });
        return out;
      });
  }
  function saveStudent(p){
    var payload = {
      id: p.id || null, name: String(p.name || '').trim(), login_id: String(p.login_id || '').trim().toLowerCase(),
      grade: String(p.grade || '').trim(), class_name: String(p.class_name || '').trim(),
      pin: p.pin ? String(p.pin) : null, active: p.active === false ? false : true,
      memo: p.memo === undefined ? null : String(p.memo)
    };
    if (!payload.name) return Promise.resolve({ok: false, message: '학생 이름을 입력하세요.'});
    if (!/^[a-z0-9._-]{3,20}$/.test(payload.login_id)) return Promise.resolve({ok: false, message: '아이디는 영문 소문자·숫자 3~20자로 만드세요.'});
    if (!payload.id && !/^\d{4}$/.test(String(payload.pin || ''))) return Promise.resolve({ok: false, message: '새 학생의 PIN은 숫자 4자리로 정하세요.'});
    if (payload.pin !== null && payload.pin !== '' && !/^\d{4}$/.test(payload.pin)) return Promise.resolve({ok: false, message: 'PIN은 숫자 4자리입니다.'});

    if (mode === 'demo'){
      var db = demoDb();
      var dup = db.students.filter(function(s){
        return s.login_id.toLowerCase() === payload.login_id && s.id !== payload.id;
      });
      if (dup.length) return Promise.resolve({ok: false, message: '이미 쓰고 있는 아이디입니다.'});
      if (payload.id){
        var st = db.students.filter(function(s){ return s.id === payload.id; })[0];
        if (!st) return Promise.resolve({ok: false, message: '학생을 찾을 수 없습니다.'});
        st.name = payload.name; st.login_id = payload.login_id; st.grade = payload.grade;
        st.class_name = payload.class_name; st.active = payload.active;
        if (payload.memo !== null) st.memo = payload.memo;
        if (payload.pin) st.pin = payload.pin;
        demoSave(db);
        return Promise.resolve({ok: true, student: st});
      }
      var rec = {id: 'st-' + U.uid().slice(0, 8), login_id: payload.login_id, name: payload.name,
                 grade: payload.grade, class_name: payload.class_name, pin: payload.pin,
                 memo: payload.memo || '', active: payload.active, created_at: new Date().toISOString()};
      db.students.push(rec);
      demoSave(db);
      return Promise.resolve({ok: true, student: rec});
    }
    return rpc('staff_save_student', {p_token: token(), p_payload: payload})
      .then(function(d){ return d || {ok: false, message: '저장하지 못했습니다.'}; })
      .catch(function(e){ return {ok: false, message: '저장하지 못했습니다. (' + e.message + ')'}; });
  }
  function setStudentActive(id, active){
    if (mode === 'demo'){
      var db = demoDb();
      db.students.forEach(function(s){ if (s.id === id) s.active = !!active; });
      demoSave(db);
      return Promise.resolve({ok: true});
    }
    return rpc('staff_set_active', {p_token: token(), p_student: id, p_active: !!active})
      .then(function(d){ return d || {ok: false}; })
      .catch(function(e){ return {ok: false, message: e.message}; });
  }
  function resetStudentPin(id, pin){
    if (!/^\d{4}$/.test(String(pin || ''))) return Promise.resolve({ok: false, message: 'PIN은 숫자 4자리입니다.'});
    if (mode === 'demo'){
      var db = demoDb();
      db.students.forEach(function(s){ if (s.id === id) s.pin = String(pin); });
      demoSave(db);
      return Promise.resolve({ok: true});
    }
    return rpc('staff_reset_pin', {p_token: token(), p_student: id, p_pin: String(pin)})
      .then(function(d){ return d || {ok: false}; })
      .catch(function(e){ return {ok: false, message: e.message}; });
  }
  function changeStaffPin(oldPin, newPin){
    if (!/^\d{4,12}$/.test(String(newPin || ''))) return Promise.resolve({ok: false, message: '새 비밀번호는 숫자 4자리 이상입니다.'});
    if (mode === 'demo'){
      var db = demoDb();
      var id = session && session.staff ? session.staff.id : null;
      var s = db.staff.filter(function(x){ return x.id === id; })[0];
      if (!s) return Promise.resolve({ok: false, message: '계정을 찾을 수 없습니다.'});
      if (String(s.pin) !== String(oldPin)) return Promise.resolve({ok: false, message: '지금 비밀번호가 맞지 않습니다.'});
      s.pin = String(newPin);
      demoSave(db);
      return Promise.resolve({ok: true});
    }
    return rpc('staff_change_pin', {p_token: token(), p_old: String(oldPin), p_new: String(newPin)})
      .then(function(d){ return d || {ok: false}; })
      .catch(function(e){ return {ok: false, message: e.message}; });
  }
  /* 🙋 선생님 호출 — 학생 화면에서 선생님 비밀번호만 확인한다.
     선생님 계정으로 '들어가는' 것이 아니라 인증만 하고 바로 세션을 지운다(학생 세션은 그대로).
     서버 모드: staff_login 으로 토큰을 받은 뒤 app_logout 으로 즉시 반납 — saveSession 을 쓰지 않는다. */
  function unlockStaff(loginId, pin){
    var id = normLogin(loginId) || 'admin', p = normLogin(pin);
    if (!/^\d{4,12}$/.test(p)) return Promise.resolve({ok: false, message: '비밀번호는 숫자 4자리 이상입니다.'});
    if (mode === 'demo'){
      var db = demoDb();
      var s = db.staff.filter(function(x){ return String(x.login_id).toLowerCase() === id.toLowerCase(); })[0];
      if (!s) return Promise.resolve({ok: false, message: '등록되지 않은 선생님 계정입니다.'});
      if (s.active === false || String(s.pin) !== p) return Promise.resolve({ok: false, message: '비밀번호가 맞지 않습니다.'});
      return Promise.resolve({ok: true, staff: {id: s.id, name: s.name, login_id: s.login_id, role: s.role}});
    }
    return rpc('staff_login', {p_login: id, p_pin: p}).then(function(d){
      if (!d || !d.ok) return {ok: false, message: (d && d.message) || '비밀번호가 맞지 않습니다.'};
      var t = d.token;
      var done = function(){ return {ok: true, staff: d.staff}; };
      return rpc('app_logout', {p_token: t}).then(done, done);
    }).catch(function(e){
      return {ok: false, message: '인증하지 못했습니다. (' + e.message + ')'};
    });
  }
  function health(){
    if (mode === 'demo') return Promise.resolve({ok: true, mode: 'demo'});
    return rpc('app_health', {}).then(function(d){ return {ok: true, mode: 'supabase', info: d}; })
      .catch(function(e){ return {ok: false, mode: 'supabase', message: e.message}; });
  }  /* ======================================================================
     개편 저장 — 학생 설정 · 복습큐 · 출결 · 실시간 알림
     서버 모드: app_state / alerts 표를 RPC(state_get·state_put·state_all·
     alerts_push·alerts_list·alerts_ack)로만 다룬다. 표는 직접 열 수 없다.
     데모 모드: 같은 모양을 이 브라우저(demoDb)에 둔다.
     ====================================================================== */
  function myId(){ return session && session.student ? session.student.id : (session && session.staff ? session.staff.id : 'anon'); }
  /* 이 앱의 app_state 키는 모두 'kor:' 로 시작한다 — 같은 Supabase 프로젝트를 쓰는
     수학·영어 앱의 'settings'·'review'·'attendance:...' 와 절대 겹치지 않게 한다. */
  var STATE_PREFIX = String(cfg.STATE_PREFIX || 'kor:');
  /* 'raw:' 로 시작하는 키는 접두어 없이 저장한다 — 출석은 수학·국어끝판왕 앱이 같은 기록을 함께 본다. */
  function pKey(key){
    key = String(key || '');
    if (key.indexOf('raw:') === 0) return key.slice(4);
    return key.indexOf(STATE_PREFIX) === 0 ? key : STATE_PREFIX + key;
  }
  function dKey(kind, key, owner){ return kind + '|' + (owner || myId()) + '|' + pKey(key); }
  function stateGet(kind, key, owner){
    if (preview) return Promise.resolve(null);
    if (mode === 'demo'){
      var db = demoDb();
      var v = db.state[dKey(kind || 'student', key, owner)];
      return Promise.resolve(v === undefined ? null : v);
    }
    return rpc('state_get', {p_token: token(), p_kind: kind || 'student', p_key: pKey(key)})
      .then(function(d){ return d && d.value !== undefined ? d.value : d; })
      .catch(function(){ return null; });
  }
  function statePut(kind, key, value, owner){
    if (preview) return Promise.resolve({ok: true, preview: true});
    if (mode === 'demo'){
      var db = demoDb();
      db.state[dKey(kind || 'student', key, owner)] = value;
      demoSave(db);
      return Promise.resolve({ok: true});
    }
    return rpc('state_put', {p_token: token(), p_kind: kind || 'student', p_key: pKey(key), p_value: value})
      .then(function(d){ return d || {ok: true}; })
      .catch(function(e){ return {ok: false, message: e.message}; });
  }
  /* 선생님이 다른 학생의 설정을 저장할 때 */
  function staffStatePut(studentId, key, value){
    if (mode === 'demo') return statePut('student', key, value, studentId);
    return rpc('staff_state_put', {p_token: token(), p_student: studentId, p_key: pKey(key), p_value: value})
      .then(function(d){ return d || {ok: true}; })
      .catch(function(e){ return {ok: false, message: e.message}; });
  }
  function staffStateAll(prefix, days){
    if (mode === 'demo'){
      var db = demoDb();
      var out = [];
      Object.keys(db.state).forEach(function(k){
        var p = k.split('|');
        if (p[0] !== 'student') return;
        var want = String(prefix || '');
        if (want && want.indexOf('raw:') === 0) want = want.slice(4);
        else want = STATE_PREFIX + want;
        if (want && p[2].indexOf(want) !== 0) return;
        out.push({student_id: p[1], key: p[2], value: db.state[k]});
      });
      return Promise.resolve(out);
    }
    var pref = String(prefix || '');
    pref = pref.indexOf('raw:') === 0 ? pref.slice(4) : STATE_PREFIX + pref;
    return rpc('state_all', {p_token: token(), p_kind: 'student', p_prefix: pref, p_days: days || 0})
      .then(function(d){ return d || []; })
      .catch(function(){ return []; });
  }

  /* ---------- 학생 설정 ---------- */
  function settingsGet(){ return stateGet('student', 'settings').then(function(v){ return v || {}; }); }
  function settingsSave(patch, owner){
    var base = owner ? Promise.resolve(null) : settingsGet();
    return base.then(function(cur){
      var next = {};
      for (var k in (cur || {})) next[k] = cur[k];
      for (var j in (patch || {})) next[j] = patch[j];
      next.updatedAt = new Date().toISOString();
      return (owner ? staffStatePut(owner, 'settings', next) : statePut('student', 'settings', next))
        .then(function(r){ return r && r.ok === false ? r : {ok: true, settings: next}; });
    });
  }
  /* 선생님이 학생 설정을 읽고, 다른 항목은 건드리지 않고 합쳐 저장한다(반 전체 타이머 설정 등). */
  function studentSettings(studentId){
    return staffStateAll('settings', 3).then(function(list){
      for (var i = 0; i < (list || []).length; i++){
        if (String(list[i].student_id) === String(studentId)) return list[i].value || {};
      }
      return {};
    });
  }
  function settingsSaveFor(studentId, patch){
    return studentSettings(studentId).then(function(cur){
      var next = {}, k;
      for (k in (cur || {})) next[k] = cur[k];
      for (k in (patch || {})) next[k] = patch[k];
      next.updatedAt = new Date().toISOString();
      return staffStatePut(studentId, 'settings', next).then(function(r){
        return r && r.ok === false ? r : {ok: true, settings: next};
      });
    });
  }

  /* ---------- 망각곡선 복습큐 ---------- */
  function reviewGet(){ return stateGet('student', 'review').then(function(v){ return v || null; }); }
  function reviewPut(state){ return statePut('student', 'review', state); }

  /* ---------- 출결(등·하원, ±5분 보정은 화면에서 계산) ---------- */
  function attendanceMark(kind, at, extra){
    if (preview) return Promise.resolve({ok: true, preview: true});
    var day = U.dayKey(at || new Date().toISOString());
    var key = 'raw:attendance:' + day;
    return stateGet('student', key).then(function(cur){
      var rec = cur || { day: day, in: null, out: null, notes: [] };
      if (kind === 'in') rec.in = at || new Date().toISOString();
      else if (kind === 'out') rec.out = at || new Date().toISOString();
      if (extra) rec.notes.push(extra);
      return statePut('student', key, rec).then(function(r){ return r && r.ok === false ? r : {ok: true, record: rec}; });
    });
  }
  function attendanceToday(){
    if (preview) return Promise.resolve(null);
    var day = U.dayKey(new Date().toISOString());
    return stateGet('student', 'raw:attendance:' + day).then(function(v){ return v || null; });
  }
  function attendanceAll(days){
    return staffStateAll('raw:attendance:', days || 0);
  }

  /* ---------- 실시간 알림 ---------- */
  function alertPush(payload){
    if (preview) return Promise.resolve({ok: true, preview: true});
    var data = {};
    var src = (payload && payload.data) || {};
    for (var k in src) data[k] = src[k];
    data.app = String(cfg.ALERT_APP || 'kor');          /* 이 앱 알림 표시(선생님 화면 필터) */
    var rec = {
      student_id: myId(), kind: String((payload && payload.kind) || 'event'),
      payload: data, created_at: new Date().toISOString()
    };
    if (mode === 'demo'){
      var db = demoDb();
      rec.id = 'al-' + U.uid().slice(0, 8);
      db.alerts.push(rec);
      demoSave(db);
      return Promise.resolve({ok: true, id: rec.id});
    }
    return rpc('alerts_push', {p_token: token(), p_payload: rec})
      .then(function(d){ return d || {ok: true}; })
      .catch(function(e){ return {ok: false, message: e.message}; });
  }
  function alertsList(days){
    var since = U.sinceISO(days || 1);
    if (mode === 'demo'){
      return Promise.resolve(demoDb().alerts.filter(function(a){ return !since || a.created_at >= since; }));
    }
    return rpc('alerts_list', {p_token: token(), p_days: days || 1})
      .then(function(d){ return d || []; })
      .catch(function(){ return []; });
  }
  function alertAck(ids){
    var list = Object.prototype.toString.call(ids) === '[object Array]' ? ids : [ids];
    if (mode === 'demo'){
      var db = demoDb();
      db.alerts.forEach(function(a){ if (list.indexOf(a.id) >= 0) a.ack_at = new Date().toISOString(); });
      demoSave(db);
      return Promise.resolve({ok: true});
    }
    return rpc('alerts_ack', {p_token: token(), p_ids: list})
      .then(function(d){ return d || {ok: true}; })
      .catch(function(e){ return {ok: false, message: e.message}; });
  }

  /* ---------------- 코카톡 카드 (등원 브리핑 · 하원 리포트) ----------------
     수학 앱과 같은 서버 RPC `app_post_chat_cards` 를 쓴다.
     서버는 같은 앱(kor)·같은 카드 종류를 하루 한 장만 받는다. */
  function postChatCards(cards){
    var list = (cards || []).filter(function(c){ return c && c.card_type; });
    if (!list.length) return Promise.resolve({ok: true, posted: 0, skipped: true});
    if (preview) return Promise.resolve({ok: true, posted: 0, skipped: true, reason: 'preview'});
    if (mode === 'demo'){
      var db = demoDb();
      db.chatCards = db.chatCards || [];
      var sid = session && session.student ? session.student.id : 'anon';
      var today = U.dayKey(new Date().toISOString());
      var have = {};
      db.chatCards.forEach(function(c){
        if (c.student_id === sid && U.dayKey(c.created_at) === today)
          have[(c.app || '') + '|' + c.card_type] = 1;
      });
      var add = [];
      list.forEach(function(c){
        var k = (c.app || '') + '|' + c.card_type;
        if (have[k]) return;
        have[k] = 1;
        add.push(c);
      });
      if (!add.length) return Promise.resolve({ok: true, posted: 0, skipped: true, reason: 'already_posted'});
      var now = new Date().toISOString();
      add.forEach(function(c){
        db.chatCards.push({ student_id: sid, app: c.app || '', card_type: c.card_type,
                            payload: c.payload || {}, created_at: now });
      });
      demoSave(db);
      return Promise.resolve({ok: true, posted: add.length});
    }
    if (!session || !session.token) return Promise.resolve({ok: false, error: 'no_session'});
    return rpc('app_post_chat_cards', {p_token: token(), p_cards: list})
      .then(function(d){ return d || {ok: false}; })
      .catch(function(e){ return {ok: false, error: 'network', message: e && e.message}; });
  }

  /* ---------------- 📘 과목별 수업 시작·전환 알림 (2026-12-03) ----------------
     오늘 첫 수업이면 "📖 국어 수업을 시작합니다.", 다른 과목을 했으면
       "📘 수학 수업을 마치고 📖 국어 수업을 시작합니다!"
     국어끝판왕은 초·중·고가 한 앱에 있어 학년군 탭을 바꿔도 과목은 ‘국어’ 하나로 알린다.
     서버(app_post_class_event)가 오늘의 과목 기록으로 판단하고 같은 과목은 건너뛴다. */
  var CLASS_EMOJI = {'수학': '📘', '과학': '🧪', '사회': '🌏', '역사': '🏛️',
                     '국어': '📖', '영어': '🔤', '과학사회': '🧪'};
  function classEventText(prev, subject){
    var subj = String(subject || '').trim();
    if (!subj) return '';
    var e = CLASS_EMOJI[subj] || '📚';
    var p = String(prev || '').trim();
    if (!p) return e + ' ' + subj + ' 수업을 시작합니다.';
    return (CLASS_EMOJI[p] || '📚') + ' ' + p + ' 수업을 마치고 ' + e + ' ' + subj + ' 수업을 시작합니다!';
  }
  function postClassEvent(subject){
    var subj = String(subject || '').trim();
    if (!subj) return Promise.resolve({ok: false, error: 'bad_request'});
    if (preview) return Promise.resolve({ok: true, skipped: true, reason: 'preview'});
    if (mode === 'demo'){
      var db = demoDb();
      var sid = session && session.student ? session.student.id : 'anon';
      var day = U.dayKey(new Date().toISOString());
      db.classLog = db.classLog || {};
      var key = sid + '|' + day;
      var log = db.classLog[key] || {last: '', order: []};
      if (log.last === subj) return Promise.resolve({ok: true, skipped: true, reason: 'same', subject: subj});
      var prev = log.last || '';
      log.last = subj;
      log.order.push(subj);
      db.classLog[key] = log;
      demoSave(db);
      return Promise.resolve({ok: true, skipped: false, action: prev ? 'switch' : 'start',
                              subject: subj, prev: prev || null, body: classEventText(prev, subj)});
    }
    if (!session || !session.token) return Promise.resolve({ok: false, error: 'no_session'});
    return rpc('app_post_class_event', {p_token: token(), p_app: 'kor', p_subject: subj})
      .then(function(d){ return d || {ok: false}; })
      .catch(function(e){ return {ok: false, error: 'network', message: e && e.message}; });
  }

  function demoInfo(){ return {seededAt: demoDb().created_at, students: demoDb().students.length,
                               attempts: demoDb().attempts.length}; }  function resetDemo(){ demoReset(); }

  return {
    init: init, mode: modeName, session: currentSession, restoreSession: restoreSession,
    setPreview: setPreview, inPreview: inPreview,
    loginStudent: loginStudent, loginStaff: loginStaff, trialLogin: trialLogin, isTrial: isTrial, logout: logout,
    saveDirectorSession: saveDirectorSession,
    startRun: startRun, finishRun: finishRun, submitAttempt: submitAttempt,
    flush: flush, queuedCount: queuedCount,
    myAttempts: myAttempts, myRuns: myRuns,
    listStudents: listStudents, fetchAttempts: fetchAttempts,
    saveStudent: saveStudent, setStudentActive: setStudentActive, resetStudentPin: resetStudentPin,
    changeStaffPin: changeStaffPin, health: health, demoInfo: demoInfo, resetDemo: resetDemo,
    unlockStaff: unlockStaff,
    stateGet: stateGet, statePut: statePut, staffStatePut: staffStatePut, staffStateAll: staffStateAll,
    settingsGet: settingsGet, settingsSave: settingsSave,
    studentSettings: studentSettings, settingsSaveFor: settingsSaveFor,
    reviewGet: reviewGet, reviewPut: reviewPut,
    attendanceMark: attendanceMark, attendanceToday: attendanceToday, attendanceAll: attendanceAll,
    postChatCards: postChatCards, postClassEvent: postClassEvent, classEventText: classEventText,
    alertPush: alertPush, alertsList: alertsList, alertAck: alertAck,
    lastError: function(){ return lastError; }
  };
})();

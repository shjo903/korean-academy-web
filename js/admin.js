/* 선생님 화면 — 국어 학습 현황 · 알림 · 학생별 기록
   수학 앱과 같은 Supabase 프로젝트의 staff 계정/표를 쓰되, course id 접두어(sci-/soc-/his-)와
   알림 payload.app='kor' 로 이 앱의 기록만 골라 보여 준다. */
(function () {
  var U = window.KorUtil;
  var Store = window.KorStore;
  var cfg = window.KOR_CONFIG || {};
  var UNITS = window.KOR_UNITS || {};
  var SUBJECTS = window.KOR_SUBJECTS || [];
  var students = [];
  var attempts = [];
  var alerts = [];
  var attend = [];
  var settingsRows = [];
  var rankRows = [];
  var reviewRows = [];        /* 학생별 누적오답 큐(kor:review) — 🔁 누적오답 탭 */
  var explainRows = [];       /* 학생별 오답 풀이 읽기 시간(kor:explain) — 2026-12-09 */
  var limitsDraft = null;
  var assignDraft = null;
  var gameDraft = null;
  var tab = 'live';
  var filterUnit = '';
  var search = '';

  function $(id) { return document.getElementById(id); }
  function esc(v) { return U.esc(v); }
  function toast(msg, kind) {
    var t = $('toast'); if (!t) return;
    t.textContent = msg; t.className = 'toast on' + (kind ? ' ' + kind : '');
    if (window.setTimeout) window.setTimeout(function () { t.className = 'toast'; }, 2400);
  }
  function show(id, on) { var n = $(id); if (n) n.hidden = !on; }
  function unitTitle(id) { return UNITS[id] ? UNITS[id].title : id; }
  function unitSubject(id) {
    for (var i = 0; i < SUBJECTS.length; i++) if (String(id).indexOf(SUBJECTS[i].id + '-') === 0) return SUBJECTS[i];
    return { mark: '·', name: '기타', color: '#64748b' };
  }
  function today() { return U.dayKey(); }
  function studentOf(id) {
    for (var i = 0; i < students.length; i++) if (students[i].id === id) return students[i];
    return { id: id, name: '(알 수 없음)', grade: '', class_name: '' };
  }
  function hm(iso) { try { return U.timeHM(iso); } catch (e) { return '–'; } }
  /* created_at은 UTC ISO — 기기(한국) 날짜로 비교해야 자정~오전 9시에도 '오늘'이 맞다 */
  function isToday(iso) { return !!iso && U.dayKey(iso) === today(); }

  var KIND_LABEL = {
    question: '✋ 질문', problem_error: '🚨 오류 신고', away: '👀 화면 이탈', fs_exit: '⛶ 전체화면 이탈',
    idle: '💤 멈춤', streak_wrong_3: '🔁 3연속 오답', step_stuck: '🧱 스테퍼 막힘',
    attendance_in: '🟢 등원', attendance_out: '🔵 하원', lesson_done: '✅ 단원 완료',
    timeout: '⏱ 시간 초과', perfect_stage: '🌟 단계 만점'
  };

  /* 단계/유형별 제한시간 — config.js 기본값을 선생님이 조절한다 */
  var LIMIT_ROWS = [
    { k: 'hook', label: '1차 훅 (오개념·딜레마)', hint: 'O/X·선택지 한 문항' },
    { k: 'blank', label: '2차 빈칸', hint: '빈칸 한 문항' },
    { k: 'ox', label: '3차 OX 판단', hint: '선지 하나 O/X' },
    { k: 'oxFix', label: '3차 X 바른 답', hint: 'X를 맞힌 뒤 빈칸' },
    { k: 'mc', label: '4차 5지선다', hint: '다시 풀기·쌍둥이 포함' },
    { k: 'essay', label: '5차 서술형', hint: '키워드 채점' }
  ];

  /* ---------------- 로그인 ---------------- */
  function doLogin() {
    var id = String($('staffId').value || '').trim();
    var pin = String($('staffPin').value || '').trim();
    var e = $('staffErr');
    if (!id || !pin) { if (e) { e.hidden = false; e.textContent = '아이디와 비밀번호를 입력하세요.'; } return; }
    Store.loginStaff(id, pin).then(function (r) {
      if (!r.ok) { if (e) { e.hidden = false; e.textContent = r.message || '로그인하지 못했습니다.'; } return; }
      enter();
    });
  }

  function enter() {
    show('adminLogin', false);
    show('adminView', true);
    var s = Store.session();
    if ($('adminSub')) $('adminSub').textContent = (s && s.staff ? s.staff.name : '선생님') + ' · 국어 학습 기록';
    loadAll();
  }

  /* ---------------- 데이터 ---------------- */
  function loadAll() {
    var sync = $('adminSync');
    if (sync) sync.textContent = '불러오는 중…';
    Store.listStudents().then(function (list) {
      students = list || [];
      return Store.fetchAttempts({ days: 14, appOnly: false, prefixes: cfg.COURSE_PREFIXES });
    }).then(function (list) {
      attempts = (list || []).filter(function (a) { return String(a.course_id || '').indexOf('sci-') === 0 || String(a.course_id || '').indexOf('soc-') === 0 || String(a.course_id || '').indexOf('his-') === 0; });
      return Store.alertsList(3);
    }).then(function (list) {
      alerts = (list || []).filter(function (a) { return a && a.payload && a.payload.app === 'kor'; });
      return Store.staffStateAll('raw:attendance:', 2);
    }).then(function (list) {
      attend = list || [];
      return Store.staffStateAll('settings', 3);
    }).then(function (list) {
      settingsRows = list || [];
      return Store.staffStateAll('rank:', 60);
    }).then(function (list) {
      rankRows = list || [];
      return Store.staffStateAll('review', 90);
    }).then(function (list) {
      reviewRows = list || [];
      return Store.staffStateAll('explain', 90);
    }).then(function (list) {
      explainRows = list || [];
      if (sync) sync.textContent = '국어 기록 ' + attempts.length + '건 · 알림 ' + alerts.filter(function (a) { return !a.ack_at; }).length + '건';
      renderAll();
    }).catch(function () {
      if (sync) sync.textContent = '불러오지 못했습니다';
    });
  }

  function attendOf(studentId) {
    var day = today();
    for (var i = 0; i < attend.length; i++) {
      if (attend[i].student_id === studentId && String(attend[i].key || '') === 'attendance:' + day) return attend[i].value;
    }
    return null;
  }

  /* 오답 풀이 읽기 시간 — 기기에서 올린 kor:explain 집계 */
  function explainOf(id) {
    for (var i = 0; i < explainRows.length; i++) {
      if (explainRows[i].student_id !== id) continue;
      var v = explainRows[i].value || {};
      var days = v.days || {}, items = v.items || {}, sum = 0, n = 0;
      for (var k in items) { sum += Number(items[k].sec || 0); n += Number(items[k].n || 0); }
      var keys = Object.keys(days).sort();
      var todayKey = new Date(Date.now() + 9 * 3600 * 1000).toISOString().slice(0, 10);
      return { n: n, avg: n ? Math.round(sum / n * 10) / 10 : 0, sec: Math.round(sum),
               today: Number(days[todayKey] || (keys.length ? days[keys[keys.length - 1]] : 0)) };
    }
    return null;
  }

  function studentStats(id) {
    var list = attempts.filter(function (a) { return a.student_id === id; });
    var todayList = list.filter(function (a) { return isToday(a.created_at); });
    var correct = list.filter(function (a) { return a.is_correct; }).length;
    var units = {};
    list.forEach(function (a) { units[a.course_id] = (units[a.course_id] || 0) + 1; });
    var last = list.slice().sort(function (a, b) { return String(b.created_at).localeCompare(String(a.created_at)); })[0];
    return { total: list.length, today: todayList.length, correct: correct,
             accuracy: list.length ? Math.round(correct / list.length * 100) : 0,
             units: units, last: last ? last.created_at : '' };
  }

  /* ---------------- 렌더 ---------------- */
  function renderAll() {
    renderKpi();
    renderLive();
    renderAlerts();
    renderStudents();
    renderLimits();
    renderAssign();
    renderGames();
    renderRank();
    renderReview();
    var unacked = alerts.filter(function (a) { return !a.ack_at; }).length;
    if ($('alertCount')) $('alertCount').textContent = unacked;
  }

  function renderKpi() {
    var n = $('kpiRow');
    if (!n) return;
    var todayAll = attempts.filter(function (a) { return isToday(a.created_at); });
    var bySub = { ele: 0, mid: 0, hig: 0 };
    todayAll.forEach(function (a) { var k = String(a.course_id).slice(0, 3); if (bySub[k] !== undefined) bySub[k] += 1; });
    var active = {};
    todayAll.forEach(function (a) { active[a.student_id] = true; });
    var unacked = alerts.filter(function (a) { return !a.ack_at; });
    n.innerHTML = [
      kpi('오늘 학습', todayAll.length + '문제', '학생 ' + Object.keys(active).length + '명'),
      kpi('🌱 초등', bySub.ele + '문제', '오늘'),
      kpi('📘 중등', bySub.mid + '문제', '오늘'),
      kpi('🏆 고등', bySub.hig + '문제', '오늘'),
      kpi('미확인 알림', unacked.length + '건', unacked.length ? '확인 필요' : '모두 확인')
    ].join('');
  }
  function kpi(label, value, sub) {
    return '<div class="kpi"><span>' + esc(label) + '</span><b>' + esc(value) + '</b><i>' + esc(sub) + '</i></div>';
  }

  function renderLive() {
    var n = $('liveList');
    if (!n) return;
    var rows = students.map(function (s) {
      var st = studentStats(s.id);
      var att = attendOf(s.id);
      var state = att && att.out ? '하원' : (att && att.in ? '등원 중' : '미등원');
      var cls = att && att.in ? (att.out ? 'out' : 'in') : 'none';
      return { s: s, st: st, att: att, state: state, cls: cls };
    }).sort(function (a, b) {
      var rank = { 'in': 0, 'none': 1, 'out': 2 };
      return (rank[a.cls] - rank[b.cls]) || (b.st.today - a.st.today);
    });
    n.innerHTML = rows.map(function (r) {
      return '<button class="live-row" data-student="' + esc(r.s.id) + '">' +
        '<span class="dot ' + r.cls + '"></span>' +
        '<span class="nm"><b>' + esc(r.s.name) + '</b><i>' + esc([r.s.grade, r.s.class_name].filter(Boolean).join(' · ')) + '</i></span>' +
        '<span class="st">' + esc(r.state) + (r.att && r.att.in ? ' ' + hm(r.att.in) : '') + '</span>' +
        '<span class="num">' + (r.st.today ? '오늘 ' + r.st.today + '문제' : '오늘 기록 없음') + '</span>' +
        '<span class="acc">' + (r.st.total ? r.st.accuracy + '%' : '–') + '</span>' +
        '</button>';
    }).join('') || '<p class="muted small">학생이 없습니다.</p>';
    n.querySelectorAll('[data-student]').forEach(function (b) {
      b.addEventListener('click', function () { openDetail(b.getAttribute('data-student')); });
    });
    if ($('liveUpdated')) $('liveUpdated').textContent = U.timeHM(U.nowISO()) + ' 기준';
  }

  function renderAlerts() {
    var n = $('alertList');
    if (!n) return;
    var list = alerts.slice().sort(function (a, b) {
      return (a.ack_at ? 1 : 0) - (b.ack_at ? 1 : 0) || String(b.created_at).localeCompare(String(a.created_at));
    });
    n.innerHTML = list.map(function (a) {
      var p = a.payload || {};
      var stu = studentOf(a.student_id);
      var label = KIND_LABEL[a.kind] || a.kind;
      var detail = p.text || p.note || '';
      if (!detail && p.reasons && p.reasons.length) detail = p.reasons.join(', ');
      if (!detail && p.item) detail = p.item;
      if (!detail && p.unit) detail = unitTitle(p.unit);
      return '<div class="alert-card' + (a.ack_at ? ' ack' : '') + '">' +
        '<div class="row" style="justify-content:space-between"><b>' + esc(label) + '</b>' +
        '<span class="tiny muted">' + esc(hm(a.created_at)) + '</span></div>' +
        '<div class="small">' + esc(stu.name) + (p.unit ? ' · ' + esc(unitTitle(p.unit)) : '') + '</div>' +
        (detail ? '<div class="detail">' + esc(String(detail).slice(0, 200)) + '</div>' : '') +
        (a.ack_at ? '<span class="chip ok">확인함</span>' :
          '<button class="btn sm soft" data-ack="' + a.id + '">확인</button>') +
        '</div>';
    }).join('') || '<p class="muted small">알림이 없습니다.</p>';
    n.querySelectorAll('[data-ack]').forEach(function (b) {
      b.addEventListener('click', function () {
        var id = b.getAttribute('data-ack');
        Store.alertAck([id]).then(function () {
          alerts.forEach(function (a) { if (String(a.id) === String(id)) a.ack_at = U.nowISO(); });
          renderAll();
        });
      });
    });
  }

  function renderStudents() {
    var n = $('studentList');
    var sel = $('unitFilter');
    if (sel && sel.querySelectorAll('option').length === 0) {
      sel.innerHTML = '<option value="">전체 단원</option>' + Object.keys(UNITS).map(function (id) {
        return '<option value="' + esc(id) + '">' + esc(UNITS[id].title) + '</option>';
      }).join('');
      sel.addEventListener('change', function () { filterUnit = sel.value; renderStudents(); });
    }
    var q = String(search || '').toLowerCase();
    var list = students.filter(function (s) {
      if (q && String(s.name).toLowerCase().indexOf(q) < 0 && String(s.login_id).toLowerCase().indexOf(q) < 0) return false;
      if (filterUnit) {
        var has = attempts.some(function (a) { return a.student_id === s.id && a.course_id === filterUnit; });
        if (!has) return false;
      }
      return true;
    });
    if (!n) return;
    n.innerHTML = list.map(function (s) {
      var st = studentStats(s.id);
      var unitRows = Object.keys(st.units).map(function (uid) {
        var u = UNITS[uid];
        var sub = unitSubject(uid);
        var list2 = attempts.filter(function (a) { return a.student_id === s.id && a.course_id === uid; });
        var ok = list2.filter(function (a) { return a.is_correct; }).length;
        return '<div class="urow"><span class="mk" style="color:' + sub.color + '">' + sub.mark + '</span>' +
          '<span class="grow">' + esc(u ? u.title : uid) + '</span>' +
          '<span class="tiny muted">' + ok + '/' + list2.length + '</span></div>';
      }).join('');
      return '<div class="student-card"><div class="row" style="justify-content:space-between">' +
        '<div><b>' + esc(s.name) + '</b> <span class="tiny muted">' + esc([s.grade, s.class_name].filter(Boolean).join(' · ')) + '</span></div>' +
        '<span class="chip">' + (st.total ? '정답률 ' + st.accuracy + '%' : '기록 없음') + '</span></div>' +
        '<div class="tiny muted" style="margin:4px 0 8px">' + (st.last ? '최근 ' + esc(String(st.last).slice(5, 16).replace('T', ' ')) : '아직 학습 기록이 없습니다') + '</div>' +
        (unitRows || '<p class="tiny muted">국어 학습 기록이 없습니다.</p>') +
        '</div>';
    }).join('') || '<p class="muted small">조건에 맞는 학생이 없습니다.</p>';
  }

  /* ---------- 타이머(제한시간) 탭 ---------- */
  function limitsBase() {
    var d = cfg.TIME_LIMITS || {};
    var out = {};
    LIMIT_ROWS.forEach(function (r) { out[r.k] = Math.max(0, Math.round(Number(d[r.k]) || 0)); });
    return out;
  }
  function savedLimitsOf(row) {
    var v = row && row.value;
    return (v && v.limits && typeof v.limits === 'object') ? v.limits : null;
  }
  function currentLimits() {
    var base = limitsBase(), pick = null, at = '';
    (settingsRows || []).forEach(function (r) {
      var l = savedLimitsOf(r);
      if (!l) return;
      var t = String((r.value && r.value.updatedAt) || '');
      if (!pick || t > at) { pick = l; at = t; }
    });
    var out = {};
    LIMIT_ROWS.forEach(function (row) {
      var raw = pick && pick[row.k] !== undefined ? Math.round(Number(pick[row.k])) : null;
      out[row.k] = (raw !== null && raw >= 5 && raw <= 900) ? raw : base[row.k];
    });
    return out;
  }
  function renderLimits() {
    var n = $('limitRows');
    if (!n) return;
    var cur = limitsDraft || currentLimits();
    var base = limitsBase();
    n.innerHTML = LIMIT_ROWS.map(function (row) {
      return '<label class="limit-row"><span class="lr-name"><b>' + esc(row.label) + '</b><i>' + esc(row.hint) + '</i></span>' +
        '<span class="lr-default">기본 ' + base[row.k] + '초</span>' +
        '<input class="input lr-input" type="number" min="5" max="900" step="5" inputmode="numeric" data-lim="' + row.k + '" value="' + cur[row.k] + '">' +
        '<span class="lr-unit">초</span></label>';
    }).join('');
    n.querySelectorAll('[data-lim]').forEach(function (inp) {
      var k = inp.getAttribute('data-lim');
      if (!inp.value) inp.value = String(cur[k]);
      inp.addEventListener('input', function () {
        limitsDraft = limitsDraft || currentLimits();
        var v = Math.round(Number(inp.value));
        if (v >= 5 && v <= 900) limitsDraft[inp.getAttribute('data-lim')] = v;
      });
    });
    var count = (settingsRows || []).filter(function (r) { return savedLimitsOf(r); }).length;
    if ($('limitSavedAt')) $('limitSavedAt').textContent = count ? count + '명 설정 저장됨' : '아직 저장된 학생 설정 없음';
  }
  function saveLimits() {
    var n = $('limitRows');
    if (!n) return;
    var limits = {}, bad = '';
    n.querySelectorAll('[data-lim]').forEach(function (inp) {
      var k = inp.getAttribute('data-lim');
      var v = Math.round(Number(inp.value));
      if (!(v >= 5 && v <= 900)) { bad = bad || '제한시간은 5~900초로 넣어 주세요.'; v = limitsBase()[k] || 30; }
      limits[k] = v;
    });
    if (bad) { toast(bad, 'no'); return; }
    var ids = students.map(function (s) { return s.id; });
    if (!ids.length) { toast('저장할 학생이 없습니다.', 'no'); return; }
    if ($('limitNote')) $('limitNote').textContent = '저장 중…';
    Promise.all(ids.map(function (id) { return Store.settingsSaveFor(id, { limits: limits }); })).then(function (res) {
      var ok = res.filter(function (r) { return !(r && r.ok === false); }).length;
      limitsDraft = null;
      if ($('limitNote')) $('limitNote').textContent = ok + '명에게 저장했어요. 다음 학습부터 적용됩니다.';
      toast('제한시간을 ' + ok + '명에게 저장했어요.', 'ok');
      loadAll();
    }, function () {
      if ($('limitNote')) $('limitNote').textContent = '저장하지 못했습니다.';
      toast('저장하지 못했습니다.', 'no');
    });
  }

  /* ---------- 🎮 게임 설정 탭 (2026-12-05 사용자 지시) ----------
     "게임 관리자 설정할수 있게해줘 지금 세팅한건 기본값으로 하고 시간 횟수, 점수,감점등"
     · 칸 목록과 기본값은 games.js(GAME_SETTING_ROWS · GAME_DEFAULTS)가 유일한 원본이다.
     · 저장하면 ①이 기기(localStorage → 학생 화면 미리보기에 바로 적용)
                ②학생 설정(kor:settings.games → Supabase app_state, 학생 기기에 적용)에 함께 들어간다.
     · 지금까지 저장된 값이 없으면 기본값이 곧 적용값이다. */
  function gameApi() { return window.KorGames || null; }
  function gameRows() { var G = gameApi(); return (G && G.gameSettingRows) ? G.gameSettingRows : []; }
  function gameDefaults() { var G = gameApi(); return (G && G.gameDefaults) ? G.gameDefaults() : {}; }
  function savedGamesOf(row) {
    var v = row && row.value;
    return (v && v.games && typeof v.games === 'object') ? v.games : null;
  }
  function gameValuesOf(raw) {
    if (!raw || typeof raw !== 'object') return null;
    return (raw.values && typeof raw.values === 'object') ? raw.values : raw;
  }
  function currentGameValues() {
    var G = gameApi(), pick = null, at = '';
    (settingsRows || []).forEach(function (r) {
      var g = savedGamesOf(r);
      if (!g) return;
      var t = String(g.updatedAt || (r.value && r.value.updatedAt) || '');
      if (!pick || t > at) { pick = g; at = t; }
    });
    var base = (G && G.gameSettings) ? G.gameSettings() : gameDefaults();
    var v = gameValuesOf(pick), out = {};
    gameRows().forEach(function (row) {
      var raw = (v && v[row.k] !== undefined) ? Math.round(Number(v[row.k])) : Math.round(Number(base[row.k]));
      out[row.k] = (isFinite(raw) && raw >= row.min && raw <= row.max) ? raw : Math.round(Number(gameDefaults()[row.k]));
    });
    return out;
  }
  function sameAsDefaults(cur) {
    var base = gameDefaults(), rows = gameRows();
    for (var i = 0; i < rows.length; i++) if (Number(cur[rows[i].k]) !== Number(base[rows[i].k])) return false;
    return true;
  }
  function renderGames() {
    var n = $('gameSetRows');
    if (!n) return;
    var rows = gameRows();
    if (!rows.length) { n.innerHTML = '<p class="muted small">게임 설정을 불러오지 못했습니다.</p>'; return; }
    var cur = gameDraft || currentGameValues(), base = gameDefaults(), html = '', group = '';
    rows.forEach(function (row) {
      if (row.g !== group) { group = row.g; html += '<div class="set-group">' + esc(group) + '</div>'; }
      html += '<label class="limit-row set-row"><span class="lr-name"><b>' + esc(row.label) + '</b><i>' + esc(row.hint) + '</i></span>' +
        '<span class="lr-default">기본 ' + esc(base[row.k]) + esc(row.unit) + '</span>' +
        '<input class="input lr-input" type="number" min="' + row.min + '" max="' + row.max + '" step="' + row.step +
        '" inputmode="numeric" data-gset="' + row.k + '" value="' + cur[row.k] + '">' +
        '<span class="lr-unit">' + esc(row.unit) + '</span></label>';
    });
    n.innerHTML = html;
    n.querySelectorAll('[data-gset]').forEach(function (inp) {
      var k0 = inp.getAttribute('data-gset');
      if (cur[k0] !== undefined) { inp.value = String(cur[k0]); inp.setAttribute('value', String(cur[k0])); }
      inp.addEventListener('input', function () {
        gameDraft = gameDraft || currentGameValues();
        var v = Math.round(Number(inp.value));
        if (isFinite(v)) gameDraft[inp.getAttribute('data-gset')] = v;
      });
    });
    var cnt = (settingsRows || []).filter(function (r) { return savedGamesOf(r); }).length;
    if ($('gameSetSavedAt')) {
      $('gameSetSavedAt').textContent = (sameAsDefaults(cur) ? '지금 세팅 = 기본값' : '선생님 설정 적용 중') +
        (cnt ? ' · ' + cnt + '명 저장됨' : ' · 아직 저장한 학생 없음');
    }
  }
  function collectGameValues() {
    var n = $('gameSetRows'), base = gameDefaults(), out = {}, bad = '';
    gameRows().forEach(function (row) {
      var inp = n ? n.querySelector('[data-gset="' + row.k + '"]') : null;
      var v = Math.round(Number(inp ? inp.value : base[row.k]));
      if (!isFinite(v) || v < row.min || v > row.max) {
        bad = bad || (row.label + '은(는) ' + row.min + '~' + row.max + row.unit + ' 사이로 넣어 주세요.');
        v = Math.round(Number(base[row.k]));
      }
      out[row.k] = v;
    });
    return { values: out, bad: bad };
  }
  function saveGames() {
    var c = collectGameValues();
    if (c.bad) { toast(c.bad, 'no'); return; }
    var G = gameApi();
    if (G && G.saveGameSettings) G.saveGameSettings(c.values);      /* 이 기기 — 지금 보고 있는 화면에 바로 적용 */
    var payload = { values: c.values, updatedAt: new Date().toISOString() };
    var ids = students.map(function (s) { return s.id; });
    if (!ids.length) {
      gameDraft = null; renderGames();
      if ($('gameSetNote')) $('gameSetNote').textContent = '이 기기에만 저장했어요(등록된 학생 없음).';
      toast('게임 설정을 저장했어요.', 'ok');
      return;
    }
    if ($('gameSetNote')) $('gameSetNote').textContent = '저장 중…';
    Promise.all(ids.map(function (id) { return Store.settingsSaveFor(id, { games: payload }); })).then(function (res) {
      var ok = res.filter(function (r) { return !(r && r.ok === false); }).length;
      gameDraft = null;
      if ($('gameSetNote')) $('gameSetNote').textContent = ok + '명에게 저장했어요. 학생이 게임을 열 때 바로 적용됩니다.';
      toast('게임 설정을 ' + ok + '명에게 저장했어요.', 'ok');
      loadAll();
    }, function () {
      if ($('gameSetNote')) $('gameSetNote').textContent = '저장하지 못했습니다.';
      toast('저장하지 못했습니다.', 'no');
    });
  }
  function resetGames() {
    var base = gameDefaults(), rows = gameRows();
    gameDraft = {};
    rows.forEach(function (r) { gameDraft[r.k] = Math.round(Number(base[r.k])); });
    renderGames();
    if ($('gameSetNote')) $('gameSetNote').textContent = '기본값을 채웠어요 — [학생들에게 저장]을 누르면 그 값으로 적용됩니다.';
    toast('기본값을 채웠어요. 저장을 누르면 적용됩니다.');
  }

  /* ---------- 📚 진도 배정 탭 (2026-12-03) ----------
     학생 화면의 진입 → 1차 → … → 5차 → 게임/끝판왕 순서를 원장님이 정한다.
     저장 위치는 학생 설정(kor:settings.assign) — 제한시간(limits)과 같이 합쳐 저장된다. */
  var ASSIGN_STAGES = ['hook', 'concept', 'blank', 'ox', 'mc', 'essay', 'game'];
  function commaNum(n) {
    var s = String(Math.round(Number(n) || 0)), out = '';
    for (var i = 0; i < s.length; i++) {
      if (i && (s.length - i) % 3 === 0) out += ',';
      out += s.charAt(i);
    }
    return out;
  }
  function savedAssignOf(row) {
    var v = row && row.value;
    return (v && v.assign && v.assign.units && v.assign.units.length) ? v.assign : null;
  }
  function currentAssign() {
    var pick = null, at = '';
    (settingsRows || []).forEach(function (r) {
      var a = savedAssignOf(r);
      if (!a) return;
      var t = String((r.value && r.value.updatedAt) || '');
      if (!pick || t > at) { pick = a; at = t; }
    });
    return pick;
  }
  function unitsOfSubject(sub) {
    var s = null, i;
    for (i = 0; i < SUBJECTS.length; i++) if (SUBJECTS[i].id === sub) s = SUBJECTS[i];
    var ids = (s && s.units) ? s.units.filter(function (id) { return !!UNITS[id]; }) : [];
    if (!ids.length) ids = Object.keys(UNITS).filter(function (k) { return UNITS[k].subject === sub; });
    return ids;
  }
  function assignState() {
    if (assignDraft) return assignDraft;
    var cur = currentAssign();
    var sub = (cur && cur.subject) || (SUBJECTS[0] && SUBJECTS[0].id) || 'ele';
    var units = cur
      ? cur.units.filter(function (id) { return !!UNITS[id] && UNITS[id].subject === sub; })
      : unitsOfSubject(sub).slice();
    assignDraft = { subject: sub, units: units, locked: cur ? cur.locked !== false : true };
    return assignDraft;
  }
  function renderAssign() {
    var sel = $('assignSubject'), box = $('assignUnits');
    if (!sel || !box) return;
    var a = assignState();
    sel.innerHTML = SUBJECTS.map(function (s) {
      return '<option value="' + s.id + '"' + (s.id === a.subject ? ' selected' : '') + '>' +
        s.mark + ' ' + esc(s.name) + '</option>';
    }).join('');
    var lk = $('assignLock'); if (lk) lk.checked = a.locked !== false;
    var ids = unitsOfSubject(a.subject);
    box.innerHTML = ids.map(function (id) {
      var u = UNITS[id];
      var pos = a.units.indexOf(id), on = pos >= 0;
      return '<div class="assign-row' + (on ? ' on' : '') + '">' +
        '<input type="checkbox" data-assign="' + esc(id) + '"' + (on ? ' checked' : '') + '>' +
        '<span class="ar-no">' + (on ? (pos + 1) : '–') + '</span>' +
        '<span class="ar-name">' + esc(u.title) + '<i>' + esc(u.no) + ' · ' + esc(u.grade) + '</i></span>' +
        '<span class="ar-move">' +
        '<button type="button" data-move="' + esc(id) + '" data-dir="-1"' + (on && pos > 0 ? '' : ' disabled') + '>↑</button>' +
        '<button type="button" data-move="' + esc(id) + '" data-dir="1"' + (on && pos < a.units.length - 1 ? '' : ' disabled') + '>↓</button>' +
        '</span></div>';
    }).join('');
    box.querySelectorAll('[data-assign]').forEach(function (cb) {
      cb.addEventListener('change', function () {
        var id = cb.getAttribute('data-assign');
        var i = a.units.indexOf(id);
        if (cb.checked) { if (i < 0) a.units.push(id); }
        else if (i >= 0) a.units.splice(i, 1);
        renderAssign();
      });
    });
    box.querySelectorAll('[data-move]').forEach(function (b) {
      b.addEventListener('click', function () {
        var id = b.getAttribute('data-move'), dir = Number(b.getAttribute('data-dir'));
        var i = a.units.indexOf(id), j = i + dir;
        if (i < 0 || j < 0 || j >= a.units.length) return;
        var t = a.units[i]; a.units[i] = a.units[j]; a.units[j] = t;
        renderAssign();
      });
    });
    var cnt = (settingsRows || []).filter(function (r) { return savedAssignOf(r); }).length;
    if ($('assignSavedAt')) $('assignSavedAt').textContent = cnt ? cnt + '명 배정 저장됨' : '아직 배정 없음(학생 자유 선택)';
  }
  function saveAssign() {
    var a = assignState();
    if (!a.units.length) { toast('단원을 하나 이상 골라 주세요.', 'no'); return; }
    var payload = { subject: a.subject, units: a.units.slice(), stages: ASSIGN_STAGES.slice(), finale: true, locked: a.locked !== false };
    var ids = students.map(function (s) { return s.id; });
    if (!ids.length) { toast('저장할 학생이 없습니다.', 'no'); return; }
    if ($('assignNote')) $('assignNote').textContent = '저장 중…';
    Promise.all(ids.map(function (id) { return Store.settingsSaveFor(id, { assign: payload }); })).then(function (res) {
      var ok = res.filter(function (r) { return !(r && r.ok === false); }).length;
      assignDraft = null;
      if ($('assignNote')) $('assignNote').textContent = ok + '명에게 저장했어요. 다음 로그인부터 적용됩니다.';
      toast('진도 배정을 ' + ok + '명에게 저장했어요.', 'ok');
      loadAll();
    }, function () {
      if ($('assignNote')) $('assignNote').textContent = '저장하지 못했습니다.';
      toast('저장하지 못했습니다.', 'no');
    });
  }

  /* ---------- 🏆 랭킹 탭 — 👑 끝판왕 기록 모아 보기 ---------- */
  /* ---------- 🔁 누적오답 탭 — 학생별 현재 학기 · 이전 학기 보관 · 이어 풀기 토글 ---------- */
  function settingOf(sid) {
    for (var i = 0; i < settingsRows.length; i++) {
      if (String(settingsRows[i].student_id) === String(sid)) return settingsRows[i].value || {};
    }
    return {};
  }
  function reviewOf(sid) {
    for (var i = 0; i < reviewRows.length; i++) {
      if (String(reviewRows[i].student_id) === String(sid)) return reviewRows[i].value || null;
    }
    return null;
  }
  function termOptions(cur) {
    var list = [''], out = [];
    ['초', '중', '고'].forEach(function (sch) {
      var max = sch === '초' ? 6 : 3;
      for (var g = 1; g <= max; g++) for (var t = 1; t <= 2; t++) list.push(sch + g + '-' + t);
    });
    list.forEach(function (v) {
      out.push('<option value="' + v + '"' + (String(cur) === v ? ' selected' : '') + '>' +
        (v ? v : '학기 미정') + '</option>');
    });
    return out.join('');
  }
  function renderReview() {
    var n = $('reviewList');
    if (!n) return;
    var R = window.KorReview;
    var html = students.map(function (s) {
      var set = settingOf(s.id);
      var term = String(set.term || s.grade || '');
      var keep = !!set.keepPrevGradeReview;
      var targets = R && R.targetsOf ? R.targetsOf(set.reviewTargets) : {};   /* 누적오답 대상 ON/OFF (#127188) */
      var state = R && R.norm(reviewOf(s.id));
      var has = !!(reviewOf(s.id));
      var rows = (R && has) ? R.byTerm(state, term, keep) : [];
      var due = (R && has) ? R.due(state, { studentStage: term, keepPrev: keep, limit: 999, targets: targets }).length : 0;
      var arch = (R && has) ? R.archived(state, { studentStage: term, keepPrev: keep }) : 0;
      var catBoxes = (R && R.CAT_NAMES) ? Object.keys(R.CAT_NAMES).map(function (c) {
        return '<label class="row" style="gap:5px;align-items:center"><input type="checkbox" data-rvt="' + esc(s.id) + '" data-cat="' + esc(c) + '"' +
          (targets[c] ? ' checked' : '') + '><span class="small">' + esc(R.CAT_NAMES[c]) +
          (R.CAT_GAP && R.CAT_GAP[c] ? ' <span class="tiny muted">(' + esc(R.CAT_GAP[c]) + ')</span>' : '') + '</span></label>';
      }).join('') : '';
      var termRows = rows.filter(function (r) { return r.total > 0; }).map(function (r) {
        return '<div class="urow"><span class="grow">' + esc(r.label) + '</span>' +
          '<span class="tiny muted">오늘 복습 ' + r.dueNow + ' · 대기 ' + r.queued + ' · 완료 ' + r.cleared +
          (r.archived ? ' · 보관 ' + r.archived : '') + '</span></div>';
      }).join('') || '<div class="tiny muted" style="margin-top:4px">아직 누적오답 기록이 없습니다.</div>';
      return '<div class="student-card" data-rvcard="' + esc(s.id) + '">' +
        '<div class="row" style="justify-content:space-between;gap:8px;flex-wrap:wrap">' +
        '<div><b>' + esc(s.name) + '</b> <span class="tiny muted">' + esc(s.class_name || '') + '</span></div>' +
        '<div class="row" style="gap:8px;align-items:center;flex-wrap:wrap">' +
        '<select class="input" data-rvterm="' + esc(s.id) + '" style="max-width:132px">' + termOptions(set.term || '') + '</select>' +
        '<label class="row" style="gap:6px;align-items:center"><input type="checkbox" data-rvkeep="' + esc(s.id) + '"' + (keep ? ' checked' : '') + '>' +
        '<span class="small">이전 학기 오답 이어 풀기</span></label></div></div>' +
        '<div class="row" style="gap:12px;align-items:center;flex-wrap:wrap;margin:2px 0 4px"><span class="tiny muted">누적오답 대상</span>' + catBoxes + '</div>' +
        '<div class="tiny muted" style="margin:6px 0 8px">지금 복습할 문항 <b>' + due + '</b>개' +
        (set.term ? '' : ' (학기 미정 — 학생 학년 ' + esc(s.grade || '?') + ' 기준)') +
        (arch ? ' · 보관된 이전 학기 오답 <b>' + arch + '</b>개' : '') + '</div>' +
        termRows + '</div>';
    }).join('') || '<p class="muted small">학생이 없습니다.</p>';
    n.innerHTML = html;
    n.querySelectorAll('[data-rvterm]').forEach(function (sel) {
      sel.addEventListener('change', function () {
        var sid = sel.getAttribute('data-rvterm');
        Store.settingsSaveFor(sid, { term: sel.value }).then(function (r) {
          if (r && r.ok === false) { toast('저장하지 못했습니다.'); return; }
          mergeSettingRow(sid, { term: sel.value });
          renderReview();
          toast('현재 학기를 바꿨습니다. 이전 학기 오답은 보관됩니다.', 'ok');
        });
      });
    });
    n.querySelectorAll('[data-rvkeep]').forEach(function (box) {
      box.addEventListener('change', function () {
        var sid = box.getAttribute('data-rvkeep');
        var on = !!box.checked;
        Store.settingsSaveFor(sid, { keepPrevGradeReview: on }).then(function (r) {
          if (r && r.ok === false) { toast('저장하지 못했습니다.'); return; }
          mergeSettingRow(sid, { keepPrevGradeReview: on });
          renderReview();
          toast(on ? '이전 학기 오답도 함께 냅니다.' : '이전 학기 오답은 보관합니다.', 'ok');
        });
      });
    });
    n.querySelectorAll('[data-rvt]').forEach(function (box) {
      box.addEventListener('change', function () {
        var sid = box.getAttribute('data-rvt');
        var cat = box.getAttribute('data-cat');
        var cur = R && R.targetsOf ? R.targetsOf(settingOf(sid).reviewTargets) : {};
        cur[cat] = !!box.checked;
        Store.settingsSaveFor(sid, { reviewTargets: cur }).then(function (r) {
          if (r && r.ok === false) { toast('저장하지 못했습니다.'); return; }
          mergeSettingRow(sid, { reviewTargets: cur });
          renderReview();
          toast(box.checked ? (R.CAT_NAMES[cat] || cat) + ' — 누적오답에 냅니다.' : (R.CAT_NAMES[cat] || cat) + ' — 누적오답에서 뺍니다.', 'ok');
        });
      });
    });
    if ($('reviewSavedAt')) $('reviewSavedAt').textContent = '학생 ' + students.length + '명 · 누적오답 기록 ' + reviewRows.length + '명';
  }
  function mergeSettingRow(sid, patch) {
    for (var i = 0; i < settingsRows.length; i++) {
      if (String(settingsRows[i].student_id) === String(sid)) {
        var v = settingsRows[i].value || {};
        for (var k in patch) v[k] = patch[k];
        settingsRows[i].value = v;
        return;
      }
    }
    var nv = {};
    for (var j in patch) nv[j] = patch[j];
    settingsRows.push({ student_id: sid, key: 'kor:settings', value: nv });
  }

  function renderRank() {
    var n = $('rankList');
    if (!n) return;
    var byUnit = {};
    (rankRows || []).forEach(function (r) {
      var key = String(r.key || '').replace(/^kor:/, '');
      if (key.indexOf('rank:') !== 0) return;
      var uid = key.slice(5), v = r.value || {};
      if (!v || typeof v.total !== 'number') return;
      (byUnit[uid] = byUnit[uid] || []).push({ sid: r.student_id, name: studentOf(r.student_id).name,
        total: v.total, cleared: v.cleared || 0, stages: v.stages || 0, seconds: v.seconds || 0 });
    });
    var keys = Object.keys(byUnit).filter(function (k) { return !!UNITS[k]; });
    keys.sort(function (x, y) { return String(UNITS[x].subject + x).localeCompare(String(UNITS[y].subject + y)); });
    n.innerHTML = keys.map(function (uid) {
      var list = byUnit[uid].slice().sort(function (x, y) { return (y.total - x.total) || (x.seconds - y.seconds); }).slice(0, 10);
      return '<div class="rank-card"><div class="rc-h"><b>' + esc(UNITS[uid].title) + '</b><span>' + list.length + '명</span></div>' +
        list.map(function (r, i) {
          return '<div class="rr"><span class="rk">' + (i + 1) + '</span><span>' + esc(r.name) + '</span>' +
            '<span class="pt">' + commaNum(r.total) + '</span>' +
            '<span class="cs">' + r.cleared + '/' + r.stages + ' · ' + Math.floor(r.seconds / 60) + '분</span></div>';
        }).join('') + '</div>';
    }).join('') || '<p class="muted small">아직 끝판왕 기록이 없습니다. 학생이 👑 게임 끝판왕을 하면 여기에 쌓입니다.</p>';
  }

  function openDetail(id) {
    var s = studentOf(id);
    var st = studentStats(id);
    var att = attendOf(id);
    var list = attempts.filter(function (a) { return a.student_id === id; }).slice(-40).reverse();
    var ex = explainOf(id);
    var html = '<h3>' + esc(s.name) + ' <span class="tiny muted">' + esc([s.grade, s.class_name].filter(Boolean).join(' · ')) + '</span></h3>' +
      '<p class="small muted">오늘 ' + st.today + '문제 · 전체 ' + st.total + '문제 · 정답률 ' + st.accuracy + '%' +
      (att && att.in ? ' · 등원 ' + hm(att.in) + (att.out ? ' / 하원 ' + hm(att.out) : '') : ' · 오늘 미등원') + '</p>' +
      (ex && ex.n ? '<p class="small muted">🧠 오답 풀이 읽기 — 평균 ' + ex.avg + '초 · ' + ex.n + '번 · 최근 ' + Math.round(ex.today) + '초</p>'
        : '<p class="small muted">🧠 오답 풀이 읽기 — 기록 없음</p>') +
      '<div class="detail-list">' + (list.map(function (a) {
        var sub = unitSubject(a.course_id);
        return '<div class="drow"><span>' + sub.mark + '</span><span class="grow">' + esc(unitTitle(a.course_id)) +
          ' <i class="tiny muted">' + esc(a.kind) + '</i></span>' +
          '<span class="' + (a.is_correct ? 'ok' : 'no') + '">' + (a.is_correct ? 'O' : 'X') + '</span>' +
          '<span class="tiny muted">' + esc(hm(a.created_at)) + '</span></div>';
      }).join('') || '<p class="muted small">기록이 없습니다.</p>') + '</div>';
    $('detailBody').innerHTML = html;
    show('detailModal', true);
  }

  /* ---------------- 이벤트 ---------------- */
  function bind() {
    var b;
    if ((b = $('staffLoginBtn'))) b.addEventListener('click', doLogin);
    if ((b = $('staffPin'))) b.addEventListener('keydown', function (e) { if (e.key === 'Enter') doLogin(); });
    if ((b = $('refreshBtn'))) b.addEventListener('click', function () { loadAll(); toast('새로고침했어요.'); });
    if ((b = $('adminLogout'))) b.addEventListener('click', function () {
      Store.logout().then(function () { show('adminView', false); show('adminLogin', true); });
    });
    if ((b = $('ackAllBtn'))) b.addEventListener('click', function () {
      var ids = alerts.filter(function (a) { return !a.ack_at; }).map(function (a) { return a.id; });
      if (!ids.length) { toast('확인할 알림이 없어요.'); return; }
      Store.alertAck(ids).then(function () {
        alerts.forEach(function (a) { if (ids.indexOf(a.id) >= 0) a.ack_at = U.nowISO(); });
        renderAll(); toast(ids.length + '건을 확인 처리했어요.', 'ok');
      });
    });
    if ((b = $('studentSearch'))) b.addEventListener('input', function () { search = b.value; renderStudents(); });
    if ((b = $('limitSave'))) b.addEventListener('click', saveLimits);
    /* 🎮 게임 설정 */
    if ((b = $('gameSetSave'))) b.addEventListener('click', saveGames);
    if ((b = $('gameSetReset'))) b.addEventListener('click', resetGames);
    /* 📚 진도 배정 */
    if ((b = $('assignSave'))) b.addEventListener('click', saveAssign);
    if ((b = $('assignAll'))) b.addEventListener('click', function () {
      var a = assignState();
      a.units = unitsOfSubject(a.subject).slice();
      assignDraft = a;
      renderAssign();
      toast('이 과목 전체 단원을 순서대로 넣었어요.');
    });
    if ((b = $('assignSubject'))) b.addEventListener('change', function () {
      var a = assignState();
      a.subject = b.value;
      a.units = unitsOfSubject(a.subject).slice();
      assignDraft = a;
      renderAssign();
    });
    if ((b = $('assignLock'))) b.addEventListener('change', function () {
      assignState().locked = !!b.checked;
    });
    if ((b = $('rankRefresh'))) b.addEventListener('click', function () { loadAll(); toast('새로고침했어요.'); });
    if ((b = $('limitReset'))) b.addEventListener('click', function () {
      limitsDraft = null; renderLimits();
      toast('기본값을 보여 줍니다. 저장해야 학생에게 적용됩니다.');
    });
    if ((b = $('detailClose'))) b.addEventListener('click', function () { show('detailModal', false); });
    document.querySelectorAll('#adminTabs [data-tab]').forEach(function (t) {
      t.addEventListener('click', function () {
        tab = t.getAttribute('data-tab');
        document.querySelectorAll('#adminTabs .tab').forEach(function (x) { x.classList.toggle('on', x === t); });
        show('tabLive', tab === 'live'); show('tabAlerts', tab === 'alerts'); show('tabStudents', tab === 'students');
        show('tabLimits', tab === 'limits'); show('tabAssign', tab === 'assign'); show('tabRank', tab === 'rank');
        show('tabGames', tab === 'games'); show('tabReview', tab === 'review'); show('tabReading', tab === 'reading');
        if (tab === 'assign') renderAssign();
        if (tab === 'games') { gameDraft = null; renderGames(); }
        if (tab === 'rank') renderRank();
        if (tab === 'review') renderReview();
        if (tab === 'reading' && window.KorReadingAdmin) window.KorReadingAdmin.render();
      });
    });
    var modal = $('detailModal');
    if (modal) modal.addEventListener('click', function (e) { if (e.target === modal) modal.hidden = true; });
  }

  function boot() {
    Store.init();
    var m = $('adminMode');
    if (m) m.textContent = Store.mode() === 'demo' ? '데모 모드(이 기기 저장)' : '서버 연결 · 수학 앱 공유';
    bind();
    var sess = Store.restoreSession('staff');
    if (sess && sess.role === 'staff') enter();
    else { show('adminLogin', true); show('adminView', false); }
    if (window.setInterval) window.setInterval(function () { if (!$('adminView').hidden) loadAll(); }, 30000);
  }

  if (document.readyState === 'loading' && document.addEventListener) document.addEventListener('DOMContentLoaded', boot);
  else boot();

  window.KorAdmin = { refresh: loadAll, renderReview: renderReview, state: function () { return { students: students, attempts: attempts, alerts: alerts, settings: settingsRows, review: reviewRows }; } };
})();

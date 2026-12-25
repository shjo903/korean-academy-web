/* ================================================================
   js/reading_store.js — 📖 국어끝판왕 독서 저장소 ReadingStore (2026-12-25)

   · 학생 화면(reading.html · js/reading.js)과 선생님 화면(admin.html · js/reading_admin.js)은
     오직 이 객체를 통해서만 읽고 쓴다.
   · 지금은 localStorage. 학생 이름마다 한 칸씩 나눈다.
       kr.reading.v1.index            -> ["김민준", ...] 학생 칸 이름들
       kr.reading.v1.s.<학생>          -> { studentId, name, entries:[...] }  ← 내 책장
       kr.reading.v1.draft.<학생>      -> { "<bookId>": { ... 쓰다 만 독후감 ... } }
       kr.reading.v1.filter           -> 마지막으로 고른 단계 탭 (all | e1 | e2 | e3 | mid | hig)
       kr.reading.v1.name             -> 마지막으로 들어온 학생 이름 (로그인 없이 열었을 때 기억)
   · 나중에 서버(Supabase)로 옮길 때는 이 파일의 함수 몸통만 바꾸면 된다.

   entry = {
     id, studentId, studentName,
     bookId, title, author, step, stepLabel, level, levelLabel, gradeText, emoji, theme,
     date: 'YYYY-MM-DD' (완독 날짜),
     rating: 1..5,
     guided: [ '누가 답', '언제 답', ... 7 ],
     answers: { g0:'', g1:'', ... },
     report: '합쳐진 내 독후감 한 문단',
     quiz: { total: 5, firstTry: 4 },
     status: 'pending' | 'approved', stamp: 'best'|'great'|'nice'|'', comment: '', reviewedAt: ISO|''
   }
   ================================================================ */
(function () {
  'use strict';
  if (window.ReadingStore) return;

  var PREFIX = 'kr.reading.v1.';
  var K_INDEX = PREFIX + 'index';
  var K_STUDENT = PREFIX + 's.';
  var K_DRAFT = PREFIX + 'draft.';
  var K_NAME = PREFIX + 'name';
  var K_FILTER = PREFIX + 'filter';
  var K_SESSION = 'kor.session.v1';     /* 국어끝판왕 로그인 세션 (js/store.js 와 같은 칸) */

  function readJSON(key, fallback) {
    try {
      var raw = localStorage.getItem(key);
      if (!raw) return fallback;
      var v = JSON.parse(raw);
      return (v === null || v === undefined) ? fallback : v;
    } catch (e) { return fallback; }
  }
  function writeJSON(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); return true; }
    catch (e) { return false; }
  }
  function nowISO() { return new Date().toISOString(); }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function todayISO(d) {
    d = d || new Date();
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
  }

  /* 학생 이름 -> 저장 칸 이름 (같은 이름 = 같은 책장) */
  function studentIdOf(name) {
    var s = String(name == null ? '' : name).replace(/\s+/g, ' ').trim();
    if (!s) return 'guest';
    return s.toLowerCase().replace(/[^\w\uac00-\ud7a3-]+/g, '_').slice(0, 40) || 'guest';
  }

  /* 지금 이 기기에 로그인한 학생 (국어끝판왕 kor.session.v1) */
  function currentStudent() {
    var ses = readJSON(K_SESSION, null);
    var name = '';
    if (ses && ses.role === 'student' && ses.student && ses.student.name) name = String(ses.student.name).trim();
    if (!name) {
      try { name = String(localStorage.getItem(K_NAME) || '').trim(); } catch (e) { name = ''; }
    }
    if (!name) name = '친구';
    return { id: studentIdOf(name), name: name };
  }
  function rememberName(name) {
    try { localStorage.setItem(K_NAME, String(name || '').trim()); } catch (e) {}
  }

  function loadFilter() {
    try { var v = localStorage.getItem(K_FILTER) || ''; return /^(all|e1|e2|e3|mid|hig)$/.test(v) ? v : 'all'; }
    catch (e) { return 'all'; }
  }
  function saveFilter(id) {
    try { if (/^(all|e1|e2|e3|mid|hig)$/.test(id)) localStorage.setItem(K_FILTER, id); } catch (e) {}
  }

  /* ---------- 학생 칸 목록 · 내 책장 ---------- */
  function listStudentIds() {
    var idx = readJSON(K_INDEX, []);
    if (!Array.isArray(idx)) idx = [];
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf(K_STUDENT) === 0) {
          var id = k.slice(K_STUDENT.length);
          if (idx.indexOf(id) < 0) idx.push(id);
        }
      }
    } catch (e) {}
    return idx;
  }
  function addToIndex(id) {
    var idx = readJSON(K_INDEX, []);
    if (!Array.isArray(idx)) idx = [];
    if (idx.indexOf(id) < 0) { idx.push(id); writeJSON(K_INDEX, idx); }
  }
  function emptyShelf(id, name) { return { studentId: id, name: name || id, entries: [] }; }
  function loadShelf(studentId) {
    var id = studentId || currentStudent().id;
    var shelf = readJSON(K_STUDENT + id, null);
    if (!shelf || typeof shelf !== 'object') shelf = emptyShelf(id, id);
    if (!Array.isArray(shelf.entries)) shelf.entries = [];
    shelf.studentId = id;
    return shelf;
  }
  function saveShelf(shelf) {
    if (!shelf || !shelf.studentId) return false;
    var ok = writeJSON(K_STUDENT + shelf.studentId, shelf);
    if (ok) addToIndex(shelf.studentId);
    return ok;
  }
  function listStudents() {
    return listStudentIds().map(function (id) {
      var b = loadShelf(id);
      return { id: id, name: b.name || id, count: b.entries.length };
    }).filter(function (s) { return s.count > 0; });
  }

  /* ---------- 완독 기록 한 줄 ---------- */
  function listEntries(studentId) { return loadShelf(studentId).entries.slice(); }
  function findByBook(studentId, bookId) {
    var list = loadShelf(studentId).entries;
    for (var i = 0; i < list.length; i++) if (list[i].bookId === bookId) return list[i];
    return null;
  }
  function newId(bookId, date) {
    var b = String(bookId || 'book').replace(/[^a-z0-9]+/gi, '').slice(0, 14) || 'book';
    return 'rd_' + b + '_' + String(date || todayISO()).replace(/-/g, '') + '_' + Math.random().toString(36).slice(2, 6);
  }
  function saveEntry(studentId, entry) {
    entry = entry || {};
    var id = studentId || entry.studentId || currentStudent().id;
    var shelf = loadShelf(id);
    var cur = currentStudent();
    if (shelf.name === id && cur && cur.id === id) shelf.name = cur.name;
    if (entry.studentName) shelf.name = entry.studentName;
    else if (!shelf.name || shelf.name === id) shelf.name = cur.name || id;

    var existing = null;
    for (var i = 0; i < shelf.entries.length; i++) {
      var e = shelf.entries[i];
      if (entry.id && e.id === entry.id) { existing = e; break; }
      if (!entry.id && entry.bookId && e.bookId === entry.bookId) { existing = e; break; }
    }
    var saved = {
      id: existing ? existing.id : (entry.id || newId(entry.bookId, entry.date)),
      studentId: id,
      studentName: shelf.name,
      bookId: entry.bookId || (existing && existing.bookId) || '',
      title: entry.title || (existing && existing.title) || '',
      author: entry.author || (existing && existing.author) || '',
      step: entry.step !== undefined ? entry.step : (existing ? existing.step : 1),
      stepLabel: entry.stepLabel || (existing && existing.stepLabel) || '',
      level: entry.level || (existing && existing.level) || '',
      levelLabel: entry.levelLabel || (existing && existing.levelLabel) || '',
      gradeText: entry.gradeText || (existing && existing.gradeText) || '',
      emoji: entry.emoji || (existing && existing.emoji) || '📖',
      theme: entry.theme || (existing && existing.theme) || 'cream',
      date: entry.date || (existing && existing.date) || todayISO(),
      rating: Number(entry.rating || (existing && existing.rating) || 0),
      guided: Array.isArray(entry.guided) ? entry.guided.slice() : ((existing && existing.guided) || []),
      answers: entry.answers || (existing && existing.answers) || {},
      report: (entry.report !== undefined && entry.report !== null) ? String(entry.report) : ((existing && existing.report) || ''),
      quiz: entry.quiz || (existing && existing.quiz) || { total: 5, firstTry: 0 },
      status: existing ? (existing.status || entry.status || 'pending') : (entry.status || 'pending'),
      stamp: (entry.stamp !== undefined && entry.stamp !== null) ? entry.stamp : (existing ? existing.stamp || '' : ''),
      comment: (entry.comment !== undefined && entry.comment !== null) ? entry.comment : (existing ? existing.comment || '' : ''),
      createdAt: existing ? (existing.createdAt || nowISO()) : nowISO(),
      updatedAt: nowISO(),
      reviewedAt: (entry.reviewedAt !== undefined) ? entry.reviewedAt : (existing ? existing.reviewedAt || '' : '')
    };
    if (existing) {
      for (var j = 0; j < shelf.entries.length; j++) if (shelf.entries[j].id === saved.id) { shelf.entries[j] = saved; break; }
    } else {
      shelf.entries.push(saved);
    }
    saveShelf(shelf);
    return saved;
  }

  /* 선생님 원클릭 도장 + 한 줄 칭찬 */
  function approve(studentId, entryId, review) {
    review = review || {};
    var shelf = loadShelf(studentId);
    for (var i = 0; i < shelf.entries.length; i++) {
      var e = shelf.entries[i];
      if (e.id !== entryId) continue;
      if (review.stamp !== undefined) e.stamp = review.stamp || '';
      if (review.comment !== undefined) e.comment = String(review.comment || '').trim();
      e.status = 'approved';
      e.reviewedAt = nowISO();
      e.updatedAt = nowISO();
      saveShelf(shelf);
      return e;
    }
    return null;
  }
  function removeEntry(studentId, entryId) {
    var shelf = loadShelf(studentId);
    var before = shelf.entries.length;
    shelf.entries = shelf.entries.filter(function (e) { return e.id !== entryId; });
    if (shelf.entries.length !== before) { saveShelf(shelf); return true; }
    return false;
  }

  /* 선생님 화면: 모든 학생의 독서 기록 (도장 기다리는 것 먼저, 날짜 최신 먼저) */
  function allEntries() {
    var out = [];
    listStudentIds().forEach(function (id) {
      var b = loadShelf(id);
      b.entries.forEach(function (e) {
        var c = {};
        for (var k in e) c[k] = e[k];
        c.studentId = id;
        c.studentName = e.studentName || b.name || id;
        out.push(c);
      });
    });
    out.sort(function (a, b) {
      var sa = a.status === 'approved' ? 1 : 0, sb = b.status === 'approved' ? 1 : 0;
      if (sa !== sb) return sa - sb;
      if (a.date !== b.date) return a.date < b.date ? 1 : -1;
      return String(b.updatedAt || '').localeCompare(String(a.updatedAt || ''));
    });
    return out;
  }

  /* ---------- 쓰다 만 독후감 (책마다 하나) ---------- */
  function allDrafts(studentId) { return readJSON(K_DRAFT + (studentId || currentStudent().id), {}) || {}; }
  function saveDraft(studentId, bookId, draft) {
    var all = allDrafts(studentId);
    all[String(bookId || '')] = draft;
    return writeJSON(K_DRAFT + (studentId || currentStudent().id), all);
  }
  function loadDraft(studentId, bookId) {
    var all = allDrafts(studentId);
    return all[String(bookId || '')] || null;
  }
  function clearDraft(studentId, bookId) {
    var all = allDrafts(studentId);
    delete all[String(bookId || '')];
    writeJSON(K_DRAFT + (studentId || currentStudent().id), all);
  }

  /* ---------- 내 책장 통계: 완독 권수 · 별점 · 도장 · 퀴즈 평균 ---------- */
  function stats(entries) {
    entries = entries || [];
    var stars = 0, stamps = 0, approved = 0, quizFirst = 0, quizTotal = 0;
    entries.forEach(function (e) {
      if (!e) return;
      stars += Number(e.rating || 0);
      if (e.stamp) stamps++;
      if (e.status === 'approved') approved++;
      quizFirst += Number((e.quiz && e.quiz.firstTry) || 0);
      quizTotal += Number((e.quiz && e.quiz.total) || 0);
    });
    return {
      total: entries.length, stars: stars, starAvg: entries.length ? Math.round(stars / entries.length * 10) / 10 : 0,
      stampCount: stamps, approved: approved, pending: entries.length - approved,
      quizFirst: quizFirst, quizTotal: quizTotal,
      quizPct: quizTotal ? Math.round(quizFirst / quizTotal * 100) : 0
    };
  }

  function clearAll() {
    try {
      var kill = [];
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k && k.indexOf(PREFIX) === 0) kill.push(k);
      }
      kill.forEach(function (k) { localStorage.removeItem(k); });
    } catch (e) {}
  }

  window.ReadingStore = {
    PREFIX: PREFIX,
    KEY_STUDENT: K_STUDENT,
    todayISO: todayISO,
    studentIdOf: studentIdOf,
    currentStudent: currentStudent,
    rememberName: rememberName,
    loadFilter: loadFilter,
    saveFilter: saveFilter,
    nsKey: function (studentId) { return K_STUDENT + (studentId || currentStudent().id); },
    listStudents: listStudents,
    loadShelf: loadShelf,
    saveShelf: saveShelf,
    listEntries: listEntries,
    findByBook: findByBook,
    saveEntry: saveEntry,
    approve: approve,
    removeEntry: removeEntry,
    allEntries: allEntries,
    saveDraft: saveDraft,
    loadDraft: loadDraft,
    clearDraft: clearDraft,
    stats: stats,
    clearAll: clearAll
  };
})();

/* ================================================================
   js/reading_admin.js — 📖 독서 선생님 화면 탭 (admin.html #tabReading) 2026-12-25

   · 학생 화면(reading.html · js/reading.js)이 localStorage kr.reading.v1.s.<학생> 에
     저장한 완독 기록을 읽어 보여 준다 (ReadingStore.allEntries).
   · 원클릭 도장 — 최고예요! 🌟 / 잘했어요! 👍 / 멋진 도전! 💪  + 한 줄 칭찬
     -> ReadingStore.approve() (학생 화면 '내 책장'에 바로 보인다)
   · 코카톡 리포트 복사 — 학부모님께 보낼 한 줄을 클립보드에 복사.
   · ⚠ 지금은 이 브라우저(localStorage)에 저장된 기록만 보인다. 다른 기기 학생의 기록은
     서버(Supabase) 동기화를 붙인 뒤에 보인다 — 화면 안내에도 그렇게 적는다.
   ================================================================ */
(function () {
  'use strict';

  var STAMP = [
    { id: 'best', label: '최고예요! 🌟', cls: 'rd-st-best' },
    { id: 'great', label: '잘했어요! 👍', cls: 'rd-st-great' },
    { id: 'nice', label: '멋진 도전! 💪', cls: 'rd-st-nice' }
  ];
  var LABEL = { best: '최고예요! 🌟', great: '잘했어요! 👍', nice: '멋진 도전! 💪' };
  var filter = 'all';            /* all | pending | approved */
  var drafts = {};               /* entryId -> { stamp, comment } */
  var copied = '';               /* 방금 복사한 entryId */

  function $(s) { return document.querySelector(s); }
  function $$(s) { return Array.prototype.slice.call(document.querySelectorAll(s)); }
  function esc(s) {
    return String(s === undefined || s === null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function starStr(n) {
    var out = '';
    for (var i = 1; i <= 5; i++) out += (i <= n ? '★' : '☆');
    return out;
  }
  function dateKo(iso) {
    var p = String(iso || '').split('-');
    if (p.length !== 3) return String(iso || '');
    return p[0] + '년 ' + Number(p[1]) + '월 ' + Number(p[2]) + '일';
  }
  function draftOf(e) {
    if (!drafts[e.id]) drafts[e.id] = { stamp: e.stamp || '', comment: e.comment || '' };
    return drafts[e.id];
  }
  function reportText(e) {
    var q = e.quiz || {};
    var lines = [];
    var total = Number(q.total || 5), first = Number(q.firstTry || 0);
    var pct = total ? Math.round(first / total * 100) : 0;
    lines.push('[국어끝판왕 독서] ' + (e.studentName || e.studentId) + ' · ' + dateKo(e.date));
    lines.push('📖 ' + (e.title || '') + ' (' + (e.author || '') + ') · ' + (e.levelLabel || '') + ' · ' + starStr(Number(e.rating || 0)) + ' ' + Number(e.rating || 0) + '/5');
    lines.push('🧠 독서 퀴즈 첫 시도 ' + first + '/' + total + ' · ' + pct + '점' +
      (pct >= 60 ? ' (통과)' : '') + (pct >= 70 ? ' · 독서노트 완성 추천' : ''));
    if (q.domains) {
      var order = ['vocab', 'fact', 'inference', 'critical'];
      var names = { vocab: '어휘', fact: '사실', inference: '추론', critical: '비판' };
      lines.push('📊 4영역: ' + order.map(function (k) {
        var s = q.domains[k];
        return s && s.total ? names[k] + ' ' + s.ok + '/' + s.total : names[k] + ' –';
      }).join(' · '));
    }
    if (e.report) lines.push('📝 내 독후감: ' + e.report);
    if (e.stamp) lines.push('🏅 ' + (LABEL[e.stamp] || e.stamp) + (e.comment ? ' — ' + e.comment : ''));
    return lines.join('\n');
  }
  function copyText(txt, done) {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(txt).then(function () { done(true); }, function () { done(fallbackCopy(txt)); });
        return;
      }
    } catch (e) {}
    done(fallbackCopy(txt));
  }
  function fallbackCopy(txt) {
    try {
      var ta = document.createElement('textarea');
      ta.value = txt; ta.style.position = 'fixed'; ta.style.left = '-9999px';
      document.body.appendChild(ta); ta.select();
      var ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return !!ok;
    } catch (e) { return false; }
  }

  function cardHtml(e) {
    var d = draftOf(e);
    var approved = e.status === 'approved' && e.stamp;
    var q = e.quiz || {};
    var stamps = STAMP.map(function (s) {
      return '<button type="button" class="rd-ad-stamp ' + s.cls + (d.stamp === s.id ? ' on' : '') + '" data-stamp="' + s.id + '" data-entry="' + esc(e.id) + '">' + esc(s.label) + '</button>';
    }).join('');
    return '<article class="rd-ad-card' + (approved ? ' approved' : '') + '" data-entry="' + esc(e.id) + '" data-student="' + esc(e.studentId) + '" data-status="' + esc(e.status || 'pending') + '">' +
      '<header class="rd-ad-head">' +
        '<span class="rd-ad-who">' + esc(e.studentName || e.studentId) + '</span>' +
        '<span class="rd-ad-date">' + esc(dateKo(e.date)) + '</span>' +
        '<span class="rd-ad-book">📖 ' + esc(e.title || '') + ' · ' + esc(e.author || '') + '</span>' +
        '<span class="rd-ad-lv">' + esc(e.levelLabel || '') + '</span>' +
        '<span class="rd-ad-stars">' + starStr(Number(e.rating || 0)) + ' <b>' + Number(e.rating || 0) + '/5</b></span>' +
        '<span class="rd-ad-quiz">🧠 첫 시도 ' + Number(q.firstTry || 0) + '/' + Number(q.total || 5) + '</span>' +
        '<span class="rd-ad-st' + (approved ? ' ok' : '') + '">' + (approved ? '✅ 도장 완료' : '⏳ 도장 기다림') + '</span>' +
      '</header>' +
      (e.report ? '<p class="rd-ad-report">' + esc(e.report) + '</p>' : '') +
      '<div class="rd-ad-review">' +
        '<div class="rd-ad-stamps">' + stamps + '</div>' +
        '<div class="rd-ad-commentrow">' +
          '<input class="input rd-ad-comment" type="text" data-entry="' + esc(e.id) + '" maxlength="80" placeholder="한 줄 칭찬 (예: 주인공의 마음을 잘 헤아렸어요!)" value="' + esc(d.comment) + '">' +
        '</div>' +
        '<div class="rd-ad-actions">' +
          '<button type="button" class="btn primary sm" data-save="' + esc(e.id) + '" data-student="' + esc(e.studentId) + '">도장 저장</button>' +
          '<button type="button" class="btn soft sm" data-copy="' + esc(e.id) + '">📋 코카톡 리포트 복사</button>' +
          '<span class="rd-ad-saved" data-saved="' + esc(e.id) + '">' + (copied === e.id ? '✓ 복사했어요!' : (approved ? '✓ 도장 저장됨' : '')) + '</span>' +
        '</div>' +
      '</div>' +
    '</article>';
  }

  function render() {
    var box = $('#readingAdminBody');
    if (!box) return;
    var Store = window.ReadingStore;
    if (!Store) { box.innerHTML = '<p class="small muted">독서 저장소를 불러오지 못했습니다.</p>'; return; }
    var all = Store.allEntries();
    var pending = all.filter(function (e) { return e.status !== 'approved'; }).length;
    var approved = all.length - pending;

    var tabs = [
      { id: 'all', label: '전체', n: all.length },
      { id: 'pending', label: '도장 기다림', n: pending },
      { id: 'approved', label: '도장 완료', n: approved }
    ].map(function (t) {
      return '<button type="button" class="' + (filter === t.id ? 'on' : '') + '" data-rd-filter="' + t.id + '">' + esc(t.label) + ' <b>' + t.n + '</b></button>';
    }).join('');

    var list = all.filter(function (e) {
      if (filter === 'pending') return e.status !== 'approved';
      if (filter === 'approved') return e.status === 'approved';
      return true;
    });

    var cnt = $('#rdAdCount');
    if (cnt) cnt.textContent = all.length + '건 · 도장 기다림 ' + pending + '건';

    box.innerHTML =
      '<p class="rd-ad-note">💡 지금은 <b>이 브라우저에 저장된 독서 기록</b>만 보입니다(학생 화면과 같은 기기·같은 브라우저). 다른 기기 학생의 기록은 서버 동기화를 붙인 뒤에 보여요.</p>' +
      '<div class="rd-ad-tabs" role="tablist">' + tabs + '</div>' +
      (list.length
        ? '<div class="rd-ad-list">' + list.map(cardHtml).join('') + '</div>'
        : '<div class="rd-empty"><span class="em">📖</span><b>' + (all.length ? '이 분류에는 기록이 없어요.' : '아직 저장된 독서 기록이 없어요.') + '</b><span>' + (all.length ? '다른 분류를 눌러 보세요.' : '학생이 reading.html에서 독후감을 저장하면 여기에 떠요.') + '</span></div>');

    $$('#readingAdminBody [data-rd-filter]').forEach(function (b) {
      b.onclick = function () { filter = b.getAttribute('data-rd-filter'); render(); };
    });
    $$('#readingAdminBody [data-stamp]').forEach(function (b) {
      b.onclick = function () {
        var id = b.getAttribute('data-entry');
        var e = findEntry(id);
        if (!e) return;
        var d = draftOf(e);
        var s = b.getAttribute('data-stamp');
        d.stamp = (d.stamp === s) ? '' : s;
        render();
      };
    });
    $$('#readingAdminBody .rd-ad-comment').forEach(function (inp) {
      inp.oninput = function () {
        var id = inp.getAttribute('data-entry');
        var e = findEntry(id);
        if (e) draftOf(e).comment = inp.value;
      };
    });
    $$('#readingAdminBody [data-save]').forEach(function (b) {
      b.onclick = function () {
        var id = b.getAttribute('data-save');
        var sid = b.getAttribute('data-student');
        var e = findEntry(id);
        if (!e) return;
        var d = draftOf(e);
        var inp = document.querySelector('#readingAdminBody .rd-ad-comment[data-entry="' + id + '"]');
        var comment = inp ? inp.value : d.comment;
        if (!d.stamp) { markSaved(id, '도장을 먼저 하나 골라 주세요!'); return; }
        var r = Store.approve(sid, id, { stamp: d.stamp, comment: comment });
        if (!r) { markSaved(id, '저장하지 못했어요.'); return; }
        d.comment = comment;
        copied = '';
        render();
        markSaved(id, '✓ 도장을 저장했어요!');
      };
    });
    $$('#readingAdminBody [data-copy]').forEach(function (b) {
      b.onclick = function () {
        var id = b.getAttribute('data-copy');
        var e = findEntry(id);
        if (!e) return;
        var d = draftOf(e);
        var c = { studentName: e.studentName, studentId: e.studentId, date: e.date, title: e.title, author: e.author,
          levelLabel: e.levelLabel, rating: e.rating, quiz: e.quiz, report: e.report,
          stamp: d.stamp || e.stamp, comment: (d.comment !== undefined ? d.comment : e.comment) };
        copyText(reportText(c), function (ok) {
          if (ok) { copied = id; markSaved(id, '✓ 복사했어요!'); }
          else markSaved(id, '복사하지 못했어요. 길게 눌러 직접 복사해 주세요.');
        });
      };
    });
  }
  function findEntry(id) {
    var all = window.ReadingStore ? window.ReadingStore.allEntries() : [];
    for (var i = 0; i < all.length; i++) if (all[i].id === id) return all[i];
    return null;
  }
  function markSaved(id, msg) {
    var s = document.querySelector('#readingAdminBody [data-saved="' + id + '"]');
    if (s) s.textContent = msg;
  }

  window.KorReadingAdmin = { render: render, reportText: reportText };
})();

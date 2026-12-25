#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""국어 모의고사 2단계 C — 밑줄(㉠~㉤ · ⓐ~ⓔ · ㉮~㉱) 벡터선 → <u>…</u> 복원 (2026-12-26)

  python3 tools/restore_mock_kor_underline_20261226.py [--dry-run] [--exam g3-2026-07-hwa]

원본 문제지 PDF 의 밑줄 벡터선(얇은 가로선, stroke≈0.36)을 그 위 글자와 맞춰
‘기호 + 밑줄 친 구절’을 찾고, 지문 본문(정규화 글자 기준)에서 그 구절을 찾아 <u>…</u> 로 감싼다.
  · 기호(㉠·ⓐ·㉮ …)는 밑줄에 포함하지 않는다.
  · 줄 끝까지 닿은 밑줄은 다음 줄의 밑줄 조각(줄머리, 이어지는 글자)까지 이어 붙인다.
  · ‘기호+구절’이 지문 안에서 유일하게 확인될 때만 넣는다 — 확실하지 않으면 넣지 않는다.
"""
import glob
import json
import os
import re
import sys

import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
COMPACT_DIRS = {1: os.path.join(HERE, 'mock_data', '국어'), 2: os.path.join(HERE, 'mock_data', '국어_고2'), 3: os.path.join(HERE, 'mock_data', '국어_고3')}
DATA_FILES = {1: (os.path.join(APP, 'data', 'mock_kor_g1.js'), 'KOR_MOCKS'), 2: (os.path.join(APP, 'data', 'mock_kor_g2.js'), 'KOR_MOCKS_G2'), 3: (os.path.join(APP, 'data', 'mock_kor_g3.js'), 'KOR_MOCKS_G3')}

CIRC = re.compile(r'[\u3200-\u32FF\u24B6-\u24E9]')


def norm(s):
    return re.sub(r'\s+', '', s or '')


def pdf_for(eid):
    if eid.startswith('g3-'):
        m = re.match(r'g3-(\d{4})-(\d{2})-(eon|hwa)$', eid)
        y, mo, s = int(m.group(1)), int(m.group(2)), m.group(3)
        subj = {'eon': '언어와매체', 'hwa': '화법과작문'}[s]
        c = glob.glob('/workspace/tmp_kor_g3/raw/%d_고3_%d학년도_수능_%s*' % (y - 1, y, subj)) if mo == 11 else []
        if not c:
            c = glob.glob('/workspace/tmp_kor_g3/raw/%d_고3_%02d월_*%s' % (y, mo, subj))
        return c[0] + '/01_문제지.pdf'
    if eid.startswith('g2-'):
        m = re.match(r'g2-(\d{4})-(\d{2})$', eid)
        y, mo = int(m.group(1)), int(m.group(2))
        c = glob.glob('/workspace/tmp_kor_g2/raw/%d_고2_%02d월_*' % (y, mo))
        if not c and mo == 11:
            c = glob.glob('/workspace/tmp_kor_g2/raw/%d_고2_*시행*11월_*' % y)
        return c[0] + '/01_문제지.pdf'
    y, mo = map(int, eid.split('-'))
    return glob.glob('/workspace/work/ebsi_exams/pdfs/%d/go1/%02d월_*/*국어_문제.pdf' % (y, mo))[0]


def page_edges(pg, ws):
    W = pg.rect.width
    half = W * 0.5
    L = [w[2] for w in ws if w[0] < half]
    R = [w[2] for w in ws if w[0] >= half]
    return (max(L) if L else 0), (max(R) if R else 0), half


def segs_of_page(pg):
    ws = pg.get_text('words')
    le, re_, half = page_edges(pg, ws)
    out = []
    for dr in pg.get_drawings():
        r = dr['rect']
        w = dr.get('width') or 0
        if r.height < 1.0 and 4 <= r.width <= 340 and w < 0.9:
            line = [x for x in ws if abs(x[3] - r.y0) <= 3.5]
            above = [x for x in line if x[0] < r.x1 - 1 and x[2] > r.x0 + 1]
            if above:
                above.sort(key=lambda x: x[0])
                txt = ' '.join(x[4] for x in above)
                col = 0 if (r.x0 < half) else 1
                lc = [x for x in line if (0 if x[0] < half else 1) == col]
                out.append({'x0': r.x0, 'y0': r.y0, 'x1': r.x1, 'txt': txt, 'col': col,
                            'edge': le if col == 0 else re_, 'half': half,
                            'line_left': min(x[0] for x in lc) if lc else 0,
                            'line_right': max(x[2] for x in lc) if lc else 0})
    return out


def exam_spans(e, doc, pagetext, pcache):
    """지문별 <u> 범위(원문 인덱스)와 시도/실패 수."""
    res = {}
    for p in e['passages']:
        t = p['text']
        nt = norm(t)
        if not CIRC.search(t):
            continue
        chunks = [nt[i:i + 30] for i in range(0, max(1, len(nt) - 30), max(1, len(nt) // 6)) if len(nt[i:i + 30]) >= 20]
        pages = [i + 1 for i, pt in enumerate(pagetext) if any(c in pt for c in chunks)]
        segs = []
        for pn in pages:
            if pn not in pcache:
                pcache[pn] = segs_of_page(doc[pn - 1])
            segs += [dict(s, pn=pn) for s in pcache[pn]]
        segs.sort(key=lambda s: (s['pn'], s['col'], s['y0'], s['x0']))
        bpos = [i for i, ch in enumerate(t) if not ch.isspace()]
        spans = []
        ok = fail = 0
        for si, sg in enumerate(segs):
            txt = sg['txt']
            m = CIRC.match(txt)
            if not m:
                continue
            found = None
            for cut in range(len(txt), m.end() + 1, -1):
                key = norm(txt[0]) + norm(txt[m.end():cut])
                i = nt.find(key)
                if i >= 0 and nt.count(key) == 1:
                    found = (i, key)
                    break
            if not found:
                fail += 1
                continue
            i, key = found
            cur = i + len(key)
            if sg['x1'] >= sg['line_right'] - 2:          # 밑줄이 그 줄 끝까지 닿았다 → 다음 줄 이어 붙이기
                prev_pn, prev_y = sg['pn'], sg['y0']
                while True:
                    nxt = [s2 for s2 in segs if s2['pn'] == prev_pn and prev_y + 4 < s2['y0'] < prev_y + 24 and s2['col'] == sg['col']]
                    if not nxt:
                        break
                    hit = None
                    for s2 in nxt:
                        if s2['x0'] <= s2['line_left'] + 3:      # 다음 줄 줄머리에서 시작하는 밑줄 조각
                            st = norm(s2['txt'])
                            if len(st) >= 1 and nt.startswith(st, cur):
                                hit = s2
                                break
                    if not hit:
                        break
                    cur += len(norm(hit['txt']))
                    prev_y = hit['y0']
                    if hit['x1'] >= hit['line_right'] - 2:
                        continue
                    break
            if cur <= i + 1:
                fail += 1
                continue
            st, en = bpos[i + 1], bpos[cur - 1] + 1
            if spans and st < spans[-1][1]:
                fail += 1
                continue
            spans.append((st, en))
            ok += 1
        res[p['id']] = {'spans': spans, 'ok': ok, 'fail': fail, 'markers': len(CIRC.findall(t))}
    return res


def save(grade, items):
    for path, exam in items:
        json.dump(exam, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    js_path, var = DATA_FILES[grade]
    cur = open(js_path, encoding='utf-8').read()
    i = cur.find('window.%s = ' % var)
    head = cur[:i]
    arr = [e for _, e in items]
    if grade == 3:
        arr.sort(key=lambda e: (-e['year'], -e['monthNo'], 0 if e.get('elective') == '화법과 작문' else 1))
    else:
        arr.sort(key=lambda e: (-e['year'], -e['monthNo']))
    open(js_path, 'w', encoding='utf-8').write(head + 'window.%s = ' % var + json.dumps(arr, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print('wrote', os.path.basename(js_path), os.path.getsize(js_path), 'bytes')


def main():
    dry = '--dry-run' in sys.argv
    only = None
    if '--exam' in sys.argv:
        only = sys.argv[sys.argv.index('--exam') + 1]
    rep = {'grades': {}, 'leftover': [], 'examples': []}
    for grade in (1, 2, 3):
        items = []
        for f in sorted(glob.glob(os.path.join(COMPACT_DIRS[grade], '*.json'))):
            items.append((f, json.load(open(f, encoding='utf-8'))))
        gs = {'exams': 0, 'passages_with_spans': 0, 'spans': 0, 'markers': 0, 'fail': 0}
        changed = False
        for path, e in items:
            if only and e['id'] != only:
                continue
            if not any(CIRC.search(p['text']) for p in e['passages']):
                continue
            doc = fitz.open(pdf_for(e['id']))
            pagetext = [norm(pg.get_text()) for pg in doc]
            pcache = {}
            res = exam_spans(e, doc, pagetext, pcache)
            gs['exams'] += 1
            for p in e['passages']:
                r = res.get(p['id'])
                if not r:
                    continue
                gs['markers'] += r['markers']
                gs['fail'] += r['fail']
                if r['spans']:
                    t = p['text']
                    if '<u>' in t:
                        continue
                    for (st, en) in reversed(r['spans']):
                        t = t[:st] + '<u>' + t[st:en] + '</u>' + t[en:]
                    p['text'] = t
                    gs['passages_with_spans'] += 1
                    gs['spans'] += len(r['spans'])
                    changed = True
                    if len(rep['examples']) < 40 and e['id'] in ('g3-2026-07-hwa', 'g2-2026-10', '2026-10'):
                        for (st, en) in r['spans'][:6]:
                            rep['examples'].append([e['id'], p['id'], t[st:en + 8][:60]])
                if r['fail']:
                    rep['leftover'].append([e['id'], p['id'], r['fail'], r['markers']])
        rep['grades'][grade] = gs
        if changed and not dry:
            save(grade, items)
    print(json.dumps({'grades': rep['grades']}, ensure_ascii=False))
    if not dry:
        os.makedirs('/workspace/downloads/korean-mock-phase2-20261226', exist_ok=True)
        json.dump(rep, open('/workspace/downloads/korean-mock-phase2-20261226/underline_report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()

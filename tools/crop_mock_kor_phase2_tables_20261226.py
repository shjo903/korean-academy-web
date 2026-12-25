#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""국어 모의고사 2단계 B — 평문으로 뭉개진 표를 원본 문제지 PDF에서 다시 잘라 붙인다 (2026-12-26)

  python3 tools/crop_mock_kor_phase2_tables_20261226.py

대상 (2026-12-25 점검의 표 뭉개짐 목록 중 실제 표):
  문항  — 2025-09(고1) 13 · g2-2025-10 25 · g2-2023-11 27 · g3-2025-11-eon 38 · g3-2025-09 hwa/eon 17
          (g3-2026-07 hwa/eon 15 는 이미 qimg 있음 · g1 2023-06 39 는 아래 지문 P10 그림으로 해결)
  지문  — 2025-03(고1) P5 〈튀김과 초밥의 한계 효용〉표 · 2023-06(고1) P10 〈표〉(선호 순위)
          (g2-2025-03 36 · g1 2023-11 P1 은 ‘표(상소문)·(표 제시)’ 오탐 — 실제 표 없음)
쌍둥이 표는 수치가 달라 원문제 표를 보여 줄 수 없는 문항은 qimg_conflict=1 로 표시한다.
"""
import glob
import json
import os
import re
import sys

import fitz
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
FIGDIR = os.path.join(APP, 'assets', 'mock', 'kor')
COMPACT_DIRS = {1: os.path.join(HERE, 'mock_data', '국어'), 2: os.path.join(HERE, 'mock_data', '국어_고2'), 3: os.path.join(HERE, 'mock_data', '국어_고3')}
DATA_FILES = {1: (os.path.join(APP, 'data', 'mock_kor_g1.js'), 'KOR_MOCKS'), 2: (os.path.join(APP, 'data', 'mock_kor_g2.js'), 'KOR_MOCKS_G2'), 3: (os.path.join(APP, 'data', 'mock_kor_g3.js'), 'KOR_MOCKS_G3')}
SCALE = 2.2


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
    m = re.match(r'(\d{4})-(\d{2})$', eid)
    y, mo = int(m.group(1)), int(m.group(2))
    return glob.glob('/workspace/work/ebsi_exams/pdfs/%d/go1/%02d월_*/*국어_문제.pdf' % (y, mo))[0]


def crop(pdf, page, rect, out):
    doc = fitz.open(pdf)
    pg = doc[page - 1]
    pix = pg.get_pixmap(matrix=fitz.Matrix(SCALE, SCALE), clip=fitz.Rect(*rect))
    img = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
    img.save(out, 'WEBP', quality=86, method=4)
    return img.size


# (examId, no, grade, pdf page, rect, 새 발문, 쌍둥이에 같은 그림 허용?)
QSPEC = [
    ('2025-09', 13, 1, 5, [294, 119, 520, 288], '<학습 활동>을 수행한 결과로 적절하지 않은 것은?', False),
    ('g2-2025-10', 25, 2, 9, [94, 495, 413, 868], '윗글을 참고하여 <보기>를 이해한 반응으로 적절하지 않은 것은? [3점]', False),
    ('g2-2023-11', 27, 2, 10, [94, 650, 413, 937], '윗글을 참고하여 <보기>를 이해한 반응으로 적절하지 않은 것은? [3점]', False),
    ('g3-2025-11-eon', 38, 3, 14, [97, 180, 409, 447], '<학습 활동>을 수행한 결과로 적절한 것은?', True),
    ('g3-2025-09-hwa', 17, 3, 6, [96, 181, 409, 347], '윗글을 바탕으로 <보기>를 이해한 내용으로 적절한 것은? [3점]', True),
    ('g3-2025-09-eon', 17, 3, 6, [96, 181, 409, 347], '윗글을 바탕으로 <보기>를 이해한 내용으로 적절한 것은? [3점]', True),
]

# (examId, pid, grade, page, rect, 지문 본문에서 걷어 낼 평문 표 조각 → 바꿀 글)
PSPEC = [
    ('2025-03', 'P5', 1, 6, [466, 301, 736, 384],
     '\n<튀김과 초밥의 한계 효용>\n번째12345튀김168421초밥54321', '\n'),
    ('2023-06', 'P10', 1, 14, [212, 528, 404, 652],
     '결정한 후 남은 한 가선호순위투표자1순위2순위3순위지 대안과 다수결로 승자를 결정하면 최종적갑병원학교경찰서으로 하나의 대안이 결을학교경찰서병원정된다. 즉, 비교하는 대안의 순서에 따라 <표>병경찰서병원학교의 투표 결과는 달라지\n<표>\n게 된다.',
     '결정한 후 남은 한 가지 대안과 다수결로 승자를 결정하면 최종적으로 하나의 대안이 결정된다. 즉, 비교하는 대안의 순서에 따라 <표>의 투표 결과는 달라지게 된다.'),
]


def qimg_name(eid, no, grade):
    if grade == 1:
        return 'assets/mock/kor/q_%s_%02d.webp' % (eid, no)
    return 'assets/mock/kor/%s_%02d.webp' % (eid.replace('-', '_'), no)


def fig_name(eid, pid):
    return 'assets/mock/kor/fig_%s_%s.webp' % (eid.replace('-', '_'), pid)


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
    rep = {'q': [], 'passage': [], 'missing': []}
    for grade in (1, 2, 3):
        items = []
        for f in sorted(glob.glob(os.path.join(COMPACT_DIRS[grade], '*.json'))):
            items.append((f, json.load(open(f, encoding='utf-8'))))
        byid = {e['id']: e for _, e in items}
        changed = False
        for (eid, no, g, page, rect, newq, twin_ok) in QSPEC:
            if g != grade:
                continue
            e = byid.get(eid)
            if not e:
                rep['missing'].append([eid, no])
                continue
            q = [x for x in e['questions'] if x['no'] == no][0]
            out = os.path.join(APP, qimg_name(eid, no, grade))
            sz = crop(pdf_for(eid), page, rect, out)
            q['qimg'] = qimg_name(eid, no, grade)
            q['q'] = newq
            for tk in ('t1', 't2'):
                t = q.get(tk)
                if not t:
                    continue
                t['qimg'] = q['qimg']
                if twin_ok:
                    t.pop('qimg_conflict', None)
                else:
                    t['qimg_conflict'] = 1
            rep['q'].append([eid, no, q['qimg'], sz, os.path.getsize(out) // 1024])
            print('  q', eid, no, q['qimg'], sz, os.path.getsize(out) // 1024, 'KB')
            changed = True
        for (eid, pid, g, page, rect, old, new) in PSPEC:
            if g != grade:
                continue
            e = byid.get(eid)
            if not e:
                rep['missing'].append([eid, pid])
                continue
            p = [x for x in e['passages'] if x['id'] == pid][0]
            out = os.path.join(APP, fig_name(eid, pid))
            sz = crop(pdf_for(eid), page, rect, out)
            figs = p.get('figs') or []
            nm = fig_name(eid, pid)
            if nm not in figs:
                figs.append(nm)
            p['figs'] = figs
            if old in p['text']:
                p['text'] = p['text'].replace(old, new)
                rep.setdefault('text_fixed', []).append([eid, pid])
            else:
                rep.setdefault('text_miss', []).append([eid, pid])
            rep['passage'].append([eid, pid, nm, sz, os.path.getsize(out) // 1024])
            print('  passage', eid, pid, nm, sz, os.path.getsize(out) // 1024, 'KB')
            changed = True
        if changed and '--dry-run' not in sys.argv:
            save(grade, items)
    os.makedirs('/workspace/downloads/korean-mock-phase2-20261226', exist_ok=True)
    if '--dry-run' not in sys.argv:
        json.dump(rep, open('/workspace/downloads/korean-mock-phase2-20261226/tables_report.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False))


if __name__ == '__main__':
    main()

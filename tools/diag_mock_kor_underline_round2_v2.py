#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""round2 진단 v2 — 원본 알고리즘(clean text)을 그대로 재현해 실패 세그먼트마다 원인 분류.

  python3 tools/diag_mock_kor_underline_round2_v2.py
"""
import glob
import importlib.util
import json
import os
import re
import sys
import difflib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location('base', os.path.join(HERE, 'restore_mock_kor_underline_20261226.py'))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
import fitz

PUA = re.compile(r'[\uE000-\uF8FF\u25A1]')
REPORT = '/workspace/downloads/korean-mock-phase2-20261226/underline_report.json'
OUT = '/workspace/downloads/korean-mock-phase2-20261226/underline_round2_diagnosis.json'


def strip_tags(t):
    return t.replace('<u>', '').replace('</u>', '')


def clean_exam(e):
    for p in e['passages']:
        p['text'] = strip_tags(p['text'])


def fuzzy_in(nt, key):
    """key 와 같은 길이 창에서 다른 글자 수가 가장 적은 위치."""
    if len(key) > len(nt):
        return None
    best = (10 ** 9, None)
    K = key
    for st in range(0, len(nt) - len(K) + 1):
        sub = nt[st:st + len(K)]
        if sub == K:
            return (0, st)
        # 빠른 프리필터: 첫 3글자 공통
        d = sum(1 for a, b in zip(sub, K) if a != b)
        if d < best[0]:
            best = (d, st)
    return best


def trace_exam(e, doc, pagetext, pcache):
    """exam_spans 를 재현하되 실패마다 기록."""
    nt_by_pid = {p['id']: base.norm(p['text']) for p in e['passages']}
    fails_all = []
    for p in e['passages']:
        t = p['text']
        nt = nt_by_pid[p['id']]
        if not base.CIRC.search(t):
            continue
        chunks = [nt[i:i + 30] for i in range(0, max(1, len(nt) - 30), max(1, len(nt) // 6)) if len(nt[i:i + 30]) >= 20]
        pages = [i + 1 for i, pt in enumerate(pagetext) if any(c in pt for c in chunks)]
        segs = []
        for pn in pages:
            if pn not in pcache:
                pcache[pn] = base.segs_of_page(doc[pn - 1])
            segs += [dict(s, pn=pn) for s in pcache[pn]]
        segs.sort(key=lambda s: (s['pn'], s['col'], s['y0'], s['x0']))
        bpos = [i for i, ch in enumerate(t) if not ch.isspace()]
        spans = []
        for sg in segs:
            txt = sg['txt']
            m = base.CIRC.match(txt)
            if not m:
                continue
            found = None
            for cut in range(len(txt), m.end() + 1, -1):
                key = base.norm(txt[0]) + base.norm(txt[m.end():cut])
                i = nt.find(key)
                if i >= 0 and nt.count(key) == 1:
                    found = (i, key, cut)
                    break
            if not found:
                # 왜? cut 하나씩 보며 최대 일치
                cnts = []
                for cut in range(len(txt), m.end(), -1):
                    key = base.norm(txt[0]) + base.norm(txt[m.end():cut])
                    c = nt.count(key)
                    if c:
                        cnts.append((cut, c, key))
                oth = []
                for q in e['passages']:
                    if q['id'] != p['id']:
                        k = base.norm(txt[0]) + base.norm(txt[m.end():])
                        if len(k) > 2 and nt_by_pid[q['id']].count(k) == 1:
                            oth.append(q['id'])
                full_key = base.norm(txt[0]) + base.norm(txt[m.end():])
                fz = fuzzy_in(nt, full_key) if len(full_key) >= 4 else None
                pua_hit = None
                if len(full_key) >= 4:
                    for st in range(0, len(nt) - len(full_key) + 1):
                        sub = nt[st:st + len(full_key)]
                        if all(a == b or PUA.match(a) or PUA.match(b) for a, b in zip(sub, full_key)):
                            pua_hit = {'at': st, 'sub': sub[:60]}
                            break
                fails_all.append({
                    'eid': e['id'], 'pid': p['id'], 'pn': sg['pn'], 'col': sg['col'],
                    'y0': round(sg['y0'], 1), 'x0': round(sg['x0'], 1), 'x1': round(sg['x1'], 1),
                    'line_right': round(sg['line_right'], 1), 'txt': txt[:90], 'full_key': full_key[:90],
                    'key_len': len(full_key), 'any_found': cnts[:2], 'other_passage': oth,
                    'fuzzy': None if not fz else {'dist': fz[0], 'at': fz[1], 'sub': nt[fz[1]:fz[1] + len(full_key)]},
                    'pua_hit': pua_hit,
                    'reason': 'other_passage' if oth else ('ambiguous' if any(c >= 2 for _, c, _ in cnts) else
                              ('pua' if pua_hit else 'mismatch')),
                })
                continue
            i, key, cut = found
            cur = i + len(key)
            if sg['x1'] >= sg['line_right'] - 2:
                prev_pn, prev_y = sg['pn'], sg['y0']
                while True:
                    nxt = [s2 for s2 in segs if s2['pn'] == prev_pn and prev_y + 4 < s2['y0'] < prev_y + 24 and s2['col'] == sg['col']]
                    if not nxt:
                        break
                    hit = None
                    for s2 in nxt:
                        if s2['x0'] <= s2['line_left'] + 3:
                            st_ = base.norm(s2['txt'])
                            if len(st_) >= 1 and nt.startswith(st_, cur):
                                hit = s2
                                break
                    if not hit:
                        break
                    cur += len(base.norm(hit['txt']))
                    prev_y = hit['y0']
                    if hit['x1'] >= hit['line_right'] - 2:
                        continue
                    break
            if cur <= i + 1:
                fails_all.append({'eid': e['id'], 'pid': p['id'], 'reason': 'empty', 'txt': txt[:90]})
                continue
            st, en = bpos[i + 1], bpos[cur - 1] + 1
            if spans and st < spans[-1][1]:
                fails_all.append({
                    'eid': e['id'], 'pid': p['id'], 'pn': sg['pn'], 'col': sg['col'],
                    'y0': round(sg['y0'], 1), 'x0': round(sg['x0'], 1), 'x1': round(sg['x1'], 1),
                    'line_right': round(sg['line_right'], 1), 'txt': txt[:90],
                    'full_key': key[:90], 'key_len': len(key), 'reason': 'overlap',
                    'span': [st, en], 'prev_span': list(spans[-1]),
                    'span_txt': t[st:en][:80], 'prev_txt': t[spans[-1][0]:spans[-1][1]][:80],
                })
                continue
            spans.append((st, en))
    return fails_all


def main():
    rep = json.load(open(REPORT, encoding='utf-8'))
    eids = sorted(set(x[0] for x in rep['leftover']))
    left_by_e = {}
    for eid, pid, fail, markers in rep['leftover']:
        left_by_e.setdefault(eid, {})[pid] = (fail, markers)
    out = {'summary': {}, 'by_reason': {}, 'fails': [], 'passage_recheck': []}
    from collections import Counter, defaultdict
    c = Counter()
    for eid in eids:
        g = 1
        path = None
        for gg in (1, 2, 3):
            pth = os.path.join(base.COMPACT_DIRS[gg], eid + '.json')
            if os.path.exists(pth):
                g, path = gg, pth
                break
        e = json.load(open(path, encoding='utf-8'))
        orig_has_u = {p['id']: '<u>' in p['text'] for p in e['passages']}
        clean_exam(e)
        doc = fitz.open(base.pdf_for(eid))
        pagetext = [base.norm(pg.get_text()) for pg in doc]
        fails = trace_exam(e, doc, pagetext, {})
        for f in fails:
            f['grade'] = g
            c[f['reason']] += 1
            out['fails'].append(f)
        # 원래 leftover 와 대조: 실패 0 인데 leftover 에 있던 지문
        by_pid = Counter(f['pid'] for f in fails)
        for pid, (fail, markers) in left_by_e[eid].items():
            # clean 후 새로 넣지 않은 원래 span 수
            pass
    out['summary'] = dict(c)
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(out['summary'], ensure_ascii=False))
    for r in ('other_passage', 'ambiguous', 'pua', 'mismatch', 'overlap', 'empty'):
        ex = [f for f in out['fails'] if f['reason'] == r][:4]
        print('---', r, len([f for f in out['fails'] if f['reason'] == r]))
        for f in ex:
            print('   ', f['eid'], f['pid'], f.get('pn'), '|', f.get('txt', '')[:60], '|', f.get('any_found'), '|', f.get('fuzzy'), '|', f.get('pua_hit'), '|', f.get('span_txt', '')[:40])


if __name__ == '__main__':
    main()

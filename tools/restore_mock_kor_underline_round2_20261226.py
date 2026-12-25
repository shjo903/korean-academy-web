#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""국어 모의고사 2단계 ② 밑줄 미적용 618개 round2 복원 (2026-12-26)

  python3 tools/restore_mock_kor_underline_round2_20261226.py [--dry-run]

1차 복원(restore_mock_kor_underline_20261226.py) 뒤 남은 밑줄 벡터선을 다시 훑는다.

1차가 놓친 실제 원인 (underline_round2_diagnosis.json):
  ① 문항 <보기>·선지 속 밑줄 (지문 본문과 무관) — 311+ (되면 안 되는 것, 자연 제외)
  ② 같은 줄에서 공백에서 끊긴 밑줄 조각 (예: '㉤집' + '넘어가는 …') — 1차는 기호 있는
     첫 조각만 봤다 → 기존 <u> 가 앞부분만 붙거나 통째로 누락
  ③ 기호+1글자 키 off-by-one (range(len, m.end()+1, -1) 이 1글자를 건너뜀)
  ④ 지문 페이지를 6~7개 표본으로 찾아, 다음 쪽으로 이어지는 지문 뒷부분을 놓침
  ⑤ 옛한글 PUA(U+E000~F8FF)·□·제로폭 문자 차이

round2:
  · 페이지의 얇은 가로 벡터선을 같은 줄에서 이어 붙여(간격 ≤5pt) ‘밑줄 실행(run)’ 을 만들고
    (기호가 두 개 이상 들어간 run 은 버림)
  · 시험지 모든 지문 글자열과 공백·제로폭 제거 + PUA/□ 와일드카드로 대조해
    유일하게 확인될 때만 채택. 키는 기호+1글자까지 내려간다.
  · 줄 끝까지 닿은 밑줄은 다음 줄 줄머리 밑줄 조각으로 이어 붙인다(1차와 같은 규칙).
  · 이미 붙은 <u>…</u> 와 같거나 그 안이면 건드리지 않고, 기존 <u> 가 이 run 의 앞부분뿐이면
    run 전체로 늘린다(늘릴 근거가 벡터선 그 자체). 겹치거나 애매하면 넣지 않는다.
"""
import glob
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location('base', os.path.join(HERE, 'restore_mock_kor_underline_20261226.py'))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)

import fitz

ZW = '\u200b\u200c\u200d\ufeff\u00ad'
CIRC = base.CIRC
OUT_DIR = '/workspace/downloads/korean-mock-phase2-20261226'
MERGE_GAP = 5.0


def is_wild(ch):
    o = ord(ch)
    return (0xE000 <= o <= 0xF8FF) or ch in ('\u25a1', '\ufffd')


def nk(s):
    return re.sub(r'[\s' + ZW + r']+', '', s or '')


def build_nt(t):
    """태그를 뺀 글자열(nt) · nt→원문 위치 · 기존 <u> 점유 구간(nt 좌표)."""
    nt, pos, occ = [], [], []
    k, open_at = 0, None
    while k < len(t):
        if t.startswith('<u>', k):
            if open_at is None:
                open_at = len(nt)
            k += 3
        elif t.startswith('</u>', k):
            if open_at is not None:
                occ.append((open_at, len(nt)))
                open_at = None
            k += 4
        else:
            ch = t[k]
            if not ch.isspace():
                nt.append(ch)
                pos.append(k)
            k += 1
    return ''.join(nt), pos, occ


def tolerant_find(nt, key):
    out = []
    L = len(key)
    if L == 0 or L > len(nt):
        return out
    n = len(nt)
    i = 0
    while i <= n - L:
        j = nt.find(key[0], i) if not is_wild(key[0]) else i
        if j < 0 or j > n - L:
            break
        ok = True
        for d in range(1, L):
            a, b = nt[j + d], key[d]
            if a != b and not (is_wild(a) and is_wild(b)):
                ok = False
                break
        if ok:
            out.append(j)
        i = j + 1
    return out


def tolerant_startswith(nt, frag, at):
    if at + len(frag) > len(nt):
        return False
    for d, b in enumerate(frag):
        a = nt[at + d]
        if a != b and not (is_wild(a) and is_wild(b)):
            return False
    return True


def runs_of_page(pg):
    """페이지의 얇은 가로 벡터선을 같은 줄에서 이어 붙인 밑줄 실행(run)."""
    ws = pg.get_text('words')
    half = pg.rect.width * 0.5
    draws = []
    for dr in pg.get_drawings():
        r = dr['rect']
        w = dr.get('width') or 0
        if r.height < 1.0 and 4 <= r.width <= 340 and w < 0.9:
            draws.append((r.y0, r.x0, r.x1))
    draws.sort()
    groups = []
    for y, x0, x1 in draws:
        if groups and abs(groups[-1][0] - y) < 1.0 and x0 <= groups[-1][2] + MERGE_GAP:
            groups[-1][2] = max(groups[-1][2], x1)
            groups[-1][0] = (groups[-1][0] + y) / 2.0
        else:
            groups.append([y, x0, x1])
    out = []
    for y, x0, x1 in groups:
        line = [w for w in ws if abs(w[3] - y) <= 3.5]
        above = sorted([w for w in line if w[0] < x1 - 1 and w[2] > x0 + 1], key=lambda w: w[0])
        if not above:
            continue
        txt = ' '.join(w[4] for w in above)
        col = 0 if x0 < half else 1
        lc = [w for w in line if (0 if w[0] < half else 1) == col]
        before = ' '.join(w[4] for w in sorted([w for w in lc if w[2] <= x0 + 1.5], key=lambda w: w[0]))
        after = ' '.join(w[4] for w in sorted([w for w in lc if w[0] >= x1 - 1.5], key=lambda w: w[0]))
        out.append({'x0': x0, 'x1': x1, 'y0': y, 'txt': txt, 'col': col,
                    'half': half, 'before': before, 'after': after,
                    'edge': (max([w[2] for w in line if w[0] < half] or [0]) if col == 0
                             else max([w[2] for w in line if w[0] >= half] or [0])),
                    'line_left': min([w[0] for w in lc]) if lc else 0,
                    'line_right': max([w[2] for w in lc]) if lc else 0})
    return out


def all_runs(doc):
    out = []
    for pi, pg in enumerate(doc):
        for s in runs_of_page(pg):
            s = dict(s)
            s['pn'] = pi + 1
            out.append(s)
    out.sort(key=lambda s: (s['pn'], s['col'], s['y0'], s['x0']))
    return out


def modify_exam(e, doc, log, apply_changes):
    """한 시험지의 지문 글자열을 갱신. 변경 없으면 None."""
    runs = all_runs(doc)
    P = {}
    for p in e['passages']:
        nt, pos, occ = build_nt(p['text'])
        P[p['id']] = {'nt': nt, 'pos': pos, 'occ': list(occ), 'span': list(occ),
                      'p': p, 'changed': False}
    for sg in runs:
        txt = sg['txt']
        m = CIRC.match(txt)
        if not m:
            continue
        if CIRC.search(txt[1:]):
            log.append(['multi_marker', e['id'], sg['pn'], txt[:80]])
            continue
        key_full = nk(txt)
        hit = None
        for cut in range(len(key_full), 1, -1):
            key = key_full[:cut]
            hits = []
            for pid, D in P.items():
                for at in tolerant_find(D['nt'], key):
                    hits.append((pid, at, len(key)))
            if len(hits) == 1:
                hit = hits[0] + (key,)
                break
            if len(hits) > 1:
                # 애매하면 같은 줄 앞말(없으면 뒷말) 문맥으로 후보를 좁힌다 — 1건만 남을 때만 채택
                bc = nk(sg.get('before', ''))[-12:]
                ac = nk(sg.get('after', ''))[:12]
                if len(bc) >= 4:
                    f2 = [h for h in hits if P[h[0]]['nt'][:h[1]].endswith(bc)]
                    hits = f2
                if len(hits) > 1 and len(ac) >= 4:
                    f2 = [h for h in hits if P[h[0]]['nt'].startswith(ac, h[1] + len(key))]
                    hits = f2
                if len(hits) == 1:
                    hit = hits[0] + (key,)
                else:
                    log.append(['ambiguous', e['id'], sg['pn'], txt[:80], len(hits)])
                break
        if not hit:
            continue
        pid, i, L, key = hit
        D = P[pid]
        nt = D['nt']
        cur = i + L
        if sg['x1'] >= sg['line_right'] - 2:       # 줄 끝까지 닿음 → 다음 줄 머리 조각 이어 붙이기
            prev_pn, prev_y = sg['pn'], sg['y0']
            while True:
                nxt = [s2 for s2 in runs if s2['pn'] == prev_pn and prev_y + 4 < s2['y0'] < prev_y + 24
                       and s2['col'] == sg['col']]
                h2 = None
                for s2 in nxt:
                    if s2['x0'] <= s2['line_left'] + 3:
                        fr = nk(s2['txt'])
                        if len(fr) >= 1 and tolerant_startswith(nt, fr, cur):
                            h2 = s2
                            break
                if not h2:
                    break
                cur += len(nk(h2['txt']))
                prev_y = h2['y0']
                if h2['x1'] >= h2['line_right'] - 2:
                    continue
                break
        st, en = i + 1, cur
        if en <= st:
            continue
        ov = [(a, b) for (a, b) in D['span'] if a < en and st < b]
        if not ov:
            # 완전히 새 밑줄 — 단, 다른 점유 구간과 겹치지 않음
            D['span'].append((st, en))
            D['changed'] = True
            log.append(['new', e['id'], pid, nt[st:en][:200], txt[:100], sg['pn']])
        elif any(a == st and b < en for a, b in ov) and all(st <= a and b <= en for a, b in ov):
            # 기존 <u> 가 이 run 의 앞부분뿐 → run 전체로 늘림
            for (a, b) in ov:
                D['span'].remove((a, b))
            D['span'].append((st, en))
            D['changed'] = True
            log.append(['extend', e['id'], pid, nt[st:en][:200], txt[:100], sg['pn']])
        else:
            # 이미 덮였거나(같음·부분) 다른 구간과 부분 겹침 → 손대지 않음
            if not all(any(a2 <= a and b <= b2 for a2, b2 in D['span']) for a, b in ov):
                log.append(['conflict', e['id'], pid, nt[st:en][:120], txt[:100], ov])
    # 다시 쓰기
    changed_any = False
    for pid, D in P.items():
        if not D['changed']:
            continue
        p = D['p']
        t = p['text']
        # 태그 없는 원문(ct)과 ct→nt 위치
        ct = t.replace('<u>', '').replace('</u>', '')
        cpos = [i for i, ch in enumerate(ct) if not ch.isspace()]
        spans = sorted(set(tuple(s) for s in D['span']))
        # 겹침·중첩 최종 점검
        for (a, b), (c, d) in zip(spans, spans[1:]):
            if c < b:
                raise RuntimeError('overlap %s %s %s' % (e['id'], pid, (a, b, c, d)))
        out = []
        prev = 0
        for a, b in spans:
            sa, ea = cpos[a], cpos[b - 1] + 1
            if sa < prev:
                raise RuntimeError('overlap in chars %s %s' % (e['id'], pid))
            out.append(ct[prev:sa])
            out.append('<u>' + ct[sa:ea] + '</u>')
            prev = ea
        out.append(ct[prev:])
        p['text'] = ''.join(out)
        changed_any = True
    return changed_any


def main():
    dry = '--dry-run' in sys.argv
    log = []
    stats = {}
    for grade in (1, 2, 3):
        items = []
        for f in sorted(glob.glob(os.path.join(base.COMPACT_DIRS[grade], '*.json'))):
            items.append((f, json.load(open(f, encoding='utf-8'))))
        gs = {'exams': 0, 'new': 0, 'extend': 0, 'conflict': 0, 'multi_marker': 0, 'changed_exams': 0}
        for path, e in items:
            if not any(CIRC.search(p['text']) for p in e['passages']):
                continue
            doc = fitz.open(base.pdf_for(e['id']))
            sub = []
            ch = modify_exam(e, doc, sub, not dry)
            log.extend(sub)
            for row in sub:
                gs[row[0]] = gs.get(row[0], 0) + 1
            if ch:
                gs['changed_exams'] += 1
                if not dry:
                    json.dump(e, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        stats[str(grade)] = gs
    if not dry:
        # data/mock_kor_g*.js 다시 쓰기 (compact 와 같은 내용)
        for grade in (1, 2, 3):
            items = []
            for f in sorted(glob.glob(os.path.join(base.COMPACT_DIRS[grade], '*.json'))):
                items.append((f, json.load(open(f, encoding='utf-8'))))
            base.save(grade, items)
    rep = {'stats': stats, 'log': log}
    json.dump(rep, open(os.path.join(OUT_DIR, 'underline_round2_report.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""국어 모의고사 1단계 수정 전후 자동 검증 — 2026-12-25

  python3 tools/verify_mock_kor_phase1_20261225.py --save baseline.json
  python3 tools/verify_mock_kor_phase1_20261225.py --compare baseline.json

측정: 문항·지문·쌍둥이·qimg 보존, <보기> 라벨, <u>, [A]~[E] 독립 줄, 시·대화 줄 수,
      잔여물(페이지 꼬리·━·제어문자·PUA·제로폭).
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
DATA = {1: 'mock_kor_g1.js', 2: 'mock_kor_g2.js', 3: 'mock_kor_g3.js'}

BOGI = re.compile(r'<\s*보\s*기\s*>')
BOGI_LINE = re.compile(r'^<\s*보\s*기\s*(\d)?\s*>$')
BOGI_GLUED = re.compile(r'[^\n<]\s*보\s+기[\s\n]|[\]점)]\s*보\s*기')
BRACKET = re.compile(r'\[([A-E])\]')
UL = re.compile(r'<u>|</u>')
BOX_DRAW = re.compile(r'[\u2500-\u257F]')
PAGEFOOT = re.compile(r'고[123]\s+\d{1,2}\s*[─━]|━{5,}')
CTRL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')
PUA = re.compile(r'[\ue000-\uf8ff]')
ZERO = re.compile(r'[\u200b\u00ad]')
SPEAKER = re.compile(r'^(?:[가-힣A-Za-z0-9·]{1,8}(?:\s*,\s*[가-힣A-Za-z0-9·]{1,8})*)\s*:')
LABEL_LINE = re.compile(r'^[\[\(][^\n]{0,20}[\]\)]$|^<[^<>]{1,24}>$')


def load_grade(g):
    s = open(os.path.join(APP, 'data', DATA[g]), encoding='utf-8').read()
    i = s.find('= '); j = s.rstrip().rfind(';')
    return json.loads(s[i + 2:j])


def texts_of(e):
    for p in e['passages']:
        yield 'P', p['id'], p.get('text', '')
    for q in e['questions']:
        yield 'Q', q['no'], q.get('q', '')
        for i, c in enumerate(q.get('choices') or []):
            yield 'C', q['no'], c
        yield 'S', q['no'], q.get('sol', '')
        yield 'W', q['no'], q.get('wx', '')
        for tk in ('t1', 't2'):
            t = q.get(tk) or {}
            yield tk + 'q', q['no'], t.get('q', '')
            yield tk + 's', q['no'], t.get('sol', '')
            yield tk + 'k', q['no'], t.get('check', '')
            for c in t.get('choices') or []:
                yield tk + 'c', q['no'], c


def measure():
    m = {}
    ex = []
    for g in (1, 2, 3):
        ex += load_grade(g)
    m['exams'] = len(ex)
    m['q_count'] = sum(len(e['questions']) for e in ex)
    m['passage_count'] = sum(len(e['passages']) for e in ex)
    m['twins'] = sum(1 for e in ex for q in e['questions'] for tk in ('t1', 't2') if q.get(tk))
    qimg = [(e['id'], q['no'], q) for e in ex for q in e['questions'] if q.get('qimg')]
    m['qimg_q'] = len(qimg)
    m['qimg_twin'] = sum(1 for _, _, q in qimg for tk in ('t1', 't2') if (q.get(tk) or {}).get('qimg'))
    m['qimg_twin_conflict'] = sum(1 for _, _, q in qimg for tk in ('t1', 't2') if (q.get(tk) or {}).get('qimg_conflict'))
    m['qimg_file_missing'] = sum(1 for _, _, q in qimg if not os.path.exists(os.path.join(APP, q['qimg'])))

    bogi_q = set(); bogi_twin = set(); bogi_line = 0; bogi_glued = 0; bogi_line_q = 0
    for e in ex:
        for q in e['questions']:
            if BOGI.search(q['q']):
                bogi_q.add((e['id'], q['no']))
            if any(BOGI_LINE.match(l.strip()) for l in q['q'].split('\n')):
                bogi_line_q += 1
            if BOGI_GLUED.search(q['q']):
                bogi_glued += 1
            for l in q['q'].split('\n'):
                if BOGI_LINE.match(l.strip()):
                    bogi_line += 1
            for tk in ('t1', 't2'):
                t = q.get(tk) or {}
                if BOGI.search(t.get('q', '')):
                    bogi_twin.add((e['id'], q['no'], tk))
    m['bogi_mention_q'] = len(bogi_q)
    m['bogi_label_line_q'] = bogi_line_q
    m['bogi_label_lines'] = bogi_line
    m['bogi_glued_q'] = bogi_glued
    m['bogi_mention_twin'] = len(bogi_twin)

    ul = 0; ul_fields = set()
    for e in ex:
        for kind, ident, t in texts_of(e):
            if UL.search(t or ''):
                ul += len(UL.findall(t))
                ul_fields.add((e['id'], ident))
    m['u_tag_occurrences'] = ul
    m['u_tag_fields'] = len(ul_fields)

    br_total = 0; br_standalone = 0; br_para = 0; br_inline = 0; br_passages = set()
    para_total = 0; para_after_breaks = 0
    sk_speaker = 0; line_total = 0
    for e in ex:
        for p in e['passages']:
            t = p.get('text', '')
            lines = [l for l in t.split('\n') if l.strip()]
            para_total += len(lines)
            for i, l in enumerate(lines):
                if i > 0 and SPEAKER.match(l.strip()):
                    sk_speaker += 1
            for mm in BRACKET.finditer(t):
                br_total += 1
                br_passages.add((e['id'], p['id']))
                s = mm.start()
                pre = t[:s]
                at_start = (s == 0 or pre.endswith('\n'))
                seg = t[s:].split('\n', 1)[0]
                if re.fullmatch(r'\s*\[[A-E]\]\s*', seg):
                    br_standalone += 1
                elif at_start:
                    br_para += 1
                else:
                    br_inline += 1
    m['bracket_markers'] = br_total
    m['bracket_passages'] = len(br_passages)
    m['bracket_standalone'] = br_standalone
    m['bracket_para_start'] = br_para
    m['bracket_inline'] = br_inline
    m['passage_lines_total'] = para_total
    m['passage_speaker_lines'] = sk_speaker

    lit_lines = 0; lit_passages = 0
    for e in ex:
        for p in e['passages']:
            if p.get('area') == '문학':
                lit_passages += 1
                lit_lines += len([l for l in p.get('text', '').split('\n') if l.strip()])
    m['lit_passages'] = lit_passages
    m['lit_lines'] = lit_lines

    # 잔여물
    pagefoot = 0; boxdraw = 0; ctrl = 0; pua = 0; zero = 0
    pua_passage_fields = 0; pua_q_fields = 0
    for e in ex:
        for kind, ident, t in texts_of(e):
            t = t or ''
            if PAGEFOOT.search(t): pagefoot += 1
            boxdraw += len(BOX_DRAW.findall(t))
            ctrl += len(CTRL.findall(t))
            if PUA.search(t):
                pua += len(PUA.findall(t))
                if kind == 'P': pua_passage_fields += 1
                if kind == 'Q': pua_q_fields += 1
            zero += len(ZERO.findall(t))
    m['res_pagefoot_fields'] = pagefoot
    m['res_boxdraw_chars'] = boxdraw
    m['res_ctrl_chars'] = ctrl
    m['res_pua_chars'] = pua
    m['res_pua_passage_fields'] = pua_passage_fields
    m['res_pua_q_fields'] = pua_q_fields
    m['res_zero_chars'] = zero
    return m


def main():
    m = measure()
    if '--save' in sys.argv:
        p = sys.argv[sys.argv.index('--save') + 1]
        json.dump(m, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('saved', p)
    if '--compare' in sys.argv:
        b = json.load(open(sys.argv[sys.argv.index('--compare') + 1], encoding='utf-8'))
        print('%-28s %12s %12s %10s' % ('metric', 'before', 'after', 'diff'))
        for k in m:
            print('%-28s %12s %12s %10s' % (k, b.get(k), m[k], (m[k] - b.get(k, 0)) if isinstance(m[k], (int, float)) else ''))
    else:
        print(json.dumps(m, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""국어 모의고사 2단계 A — 잔여물 정리 (2026-12-26)

  python3 tools/fix_mock_kor_phase2_20261226.py

하는 일
  ① <보기> 태그 정리 — ‘< 보 기 >’ · ‘<보기 1>’ 같은 띄어쓴 태그를 <보기> / <보기1> 로 통일하고,
     태그 바로 뒤에 본문이 붙은 곳(<보기>선생님: … · <보기>수사는 …)은 줄을 끊어 <보기> 글상자로
     그려지게 한다. (참조 표현 <보기>는 · <보기>를 … 은 그대로 둔다)
  ② 전각 꺾쇠 ＜보기> · ＜학습 자료＞ → 반각 <보기> · <학습 자료>
  ③ 해설(sol)·오답풀이(wx)·쌍둥이 해설(check)에 섞여 들어간 해설지 페이지 머리말
     (‘2026학년도 9월 고1 전국연합학력평가 정답 및 해설’ · ‘고1정답 및 해설 …’ + 페이지 번호
     ‘고1316’ · ‘2 16’ 등)을 전수 제거한다. 줄이 끊긴 자리는 앞뒤 글자를 보고 공백/붙임을 고른다
     (수동 검수 표 OVERRIDE).
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
COMPACT_DIRS = {
    1: os.path.join(HERE, 'mock_data', '국어'),
    2: os.path.join(HERE, 'mock_data', '국어_고2'),
    3: os.path.join(HERE, 'mock_data', '국어_고3'),
}
DATA_FILES = {
    1: (os.path.join(APP, 'data', 'mock_kor_g1.js'), 'KOR_MOCKS'),
    2: (os.path.join(APP, 'data', 'mock_kor_g2.js'), 'KOR_MOCKS_G2'),
    3: (os.path.join(APP, 'data', 'mock_kor_g3.js'), 'KOR_MOCKS_G3'),
}

# ------------------------------------------------------------------ ① <보기> 태그
BOGI_TAG = re.compile(r'<\s*보\s*기\s*(\d)?\s*>')
# 태그 뒤에 바로 붙은 말이 ‘조사·서술어 어미’면 참조(<보기>를·<보기>는 …)로 보고 줄을 끊지 않는다.
REF_HEAD = re.compile(r'^(?:에서|에는|에도|으로|부터|까지|처럼|보다|같이|하고|이라는|라는|'
                      r'[를는의에와과로서도만가은])')
REF_EXCEPT = ('을은', '을이', '을의', '을에', '이 작품', '이 글', '이 자료')   # 인물 이름 ‘을’ · 지시어 ‘이’


def norm_bogi(s):
    """< 보 기 > → <보기> · 붙은 본문은 줄바꿈. 바뀐 개수 반환."""
    cnt = [0]

    def rep(m):
        d = m.group(1) or ''
        out = '<보기%s>' % d
        if m.group(0) != out:
            cnt[0] += 1
        return out

    t = BOGI_TAG.sub(rep, s)
    # 태그 바로 뒤 본문이 붙은 곳 — 줄을 끊는다
    def glued(m):
        rest = t[m.end():]
        if not rest or rest[0] in ' \t\n':
            return m.group(0)
        if not rest.startswith(REF_EXCEPT) and REF_HEAD.match(rest):
            return m.group(0)
        cnt[0] += 1
        return m.group(0) + '\n'

    t = re.sub(r'<\s*보\s*기\s*(?:\d)?\s*>', glued, t)
    return t, cnt[0]


def fix_fullwidth(s):
    n = s.count('＜') + s.count('＞')
    if not n:
        return s, 0
    t = s.replace('＜', '<').replace('＞', '>')
    return t, n


# ------------------------------------------------------------------ ③ 해설지 머리말
YR = r'\d{4}\s*학년도\s*\d{1,2}\s*월\s*(?:고[123]\s*)?전국연합학력평가'
HEAD = re.compile(r'(?:(?:고[123]\s*)?정답\s*및\s*해설\s*)?' + YR + r'\s*(?:(?:고[123]\s*)?정답\s*및\s*해설)?')
JUNK = re.compile(r'[\n ]*(?:고[123]\s*)?\d{1,2}(?:[ ]?\d{1,2})?(?=[^\d]|$)(?!\s*학년도)')
WS = re.compile(r'[\n ]*')
CLAUSE = set('①②③④⑤◐㉠㉡㉢㉣㉤㉥㉦㉧㉨㉩㉪㉫㉬㉭ⓐⓑⓒⓓⓔ㉮㉯㉰㉱㉲㉳◎◦•※▷▶[') | {'\n'}

# 수동 검수 — 줄이 끊긴 자리에서 앞뒤 글자를 보고 정한 이음 (key: 회차|문항|필드|차례)
#   ' ' = 공백 · '' = 그대로 붙임 · '\n' = 줄바꿈
OVERRIDE = {
    '2026-10|9|sol|0': '',
    '2026-09|18|sol|0': '\n',
    '2026-09|35|sol|0': '\n',
    '2025-06|13|wx|0': '',
    '2025-06|24|wx|0': ' ',
    '2024-06|22|wx|0': ' ',
    '2024-03|9|wx|0': '',
    '2023-09|11|sol|0': '',
    '2023-06|38|wx|0': '',
    'g2-2025-09|25|sol|0': '',
    'g2-2025-06|45|wx|0': ' ',
    'g2-2024-09|25|sol|0': ' ',
    'g2-2024-09|34|sol|0': ' ',
    'g2-2024-06|37|wx|0': ' ',
    'g2-2024-03|9|wx|0': '',
    'g2-2023-09|34|sol|0': ' ',
    'g2-2023-06|34|sol|0': '',
}


def smart_sep(a, b, gap_pre, gap_post):
    if a[-1] in '.?!' or a[-1] in '”’」』)':
        return '\n' if ('\n' in gap_pre or '\n' in gap_post) else ' '
    if b[0] in CLAUSE or b[0] in '‘“「『':
        return '\n' if ('\n' in gap_pre or '\n' in gap_post) else ' '
    if ' ' in gap_pre.replace('\n', '') or ' ' in gap_post.replace('\n', ''):
        return ' '
    return ''


def strip_headers(t, key):
    """해설지 페이지 머리말 블록을 걷어 낸다. 바뀐 개수 반환."""
    n = 0
    k = 0
    while True:
        m = HEAD.search(t)
        if not m:
            break
        s, e = m.start(), m.end()
        while True:
            j = JUNK.match(t, e)
            has_j = bool(j and j.end() > e)
            cand_e = j.end() if has_j else e
            w = WS.match(t, cand_e)
            m2 = HEAD.match(t, w.end())
            if m2:
                e = m2.end()
                continue
            if has_j:
                e = j.end()
            break
        pre, post = t[:s], t[e:]
        a, b = pre.rstrip(), post.lstrip()
        gap_pre, gap_post = pre[len(a):], post[:len(post) - len(b)]
        ov = OVERRIDE.get('%s|%d' % (key, k))
        if ov is None:
            k += 1
            if not a:
                t = b
            elif not b:
                t = a
            else:
                t = a + smart_sep(a, b, gap_pre, gap_post) + b
        else:
            k += 1
            t = a + ov + b
        n += 1
    return t, n


# ------------------------------------------------------------------ 빌드
def load_compact(grade):
    out = []
    for f in sorted(glob.glob(os.path.join(COMPACT_DIRS[grade], '*.json'))):
        out.append((f, json.load(open(f, encoding='utf-8'))))
    return out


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
    body = json.dumps(arr, ensure_ascii=False, separators=(',', ':'))
    open(js_path, 'w', encoding='utf-8').write(head + 'window.%s = ' % var + body + ';\n')
    print('wrote', os.path.basename(js_path), os.path.getsize(js_path), 'bytes')


def main():
    st = {'bogi_fixed': 0, 'bogi_fields': 0, 'fw_fixed': 0, 'hdr_removed': 0, 'hdr_fields': 0, 'hdr_examples': []}
    for grade in (1, 2, 3):
        items = load_compact(grade)
        for path, exam in items:
            for p in exam['passages']:
                t, n = fix_fullwidth(p.get('text', ''))
                st['fw_fixed'] += n
                t, n = norm_bogi(t)
                if n:
                    st['bogi_fixed'] += n
                    st['bogi_fields'] += 1
                p['text'] = t
            for q in exam['questions']:
                fields = [('q', q, 'q'), ('sol', q, 'sol'), ('wx', q, 'wx'),
                          ('intent', q, 'intent')]
                for tk in ('t1', 't2'):
                    t = q.get(tk)
                    if t:
                        fields += [(tk + '.q', t, 'q'), (tk + '.sol', t, 'sol'), (tk + '.check', t, 'check')]
                for name, obj, key in fields:
                    s = obj.get(key) or ''
                    s2, n1 = fix_fullwidth(s)
                    s2, n2 = norm_bogi(s2)
                    if n1 or n2:
                        st['fw_fixed'] += n1
                        st['bogi_fixed'] += n2
                        st['bogi_fields'] += 1 if n2 else 0
                        obj[key] = s2
                    if '학년도' in s2 or '전국연합학력평가' in s2:
                        s3, n3 = strip_headers(s2, '%s|%d|%s' % (exam['id'], q['no'], name))
                        if n3:
                            st['hdr_removed'] += n3
                            st['hdr_fields'] += 1
                            if len(st['hdr_examples']) < 6:
                                st['hdr_examples'].append((exam['id'], q['no'], name, s3[:80]))
                            obj[key] = s3
                for i, c in enumerate(q.get('choices') or []):
                    s2, n1 = fix_fullwidth(c)
                    s2, n2 = norm_bogi(s2)
                    if n1 or n2:
                        st['fw_fixed'] += n1
                        st['bogi_fixed'] += n2
                        q['choices'][i] = s2
                for tk in ('t1', 't2'):
                    t = q.get(tk)
                    if not t:
                        continue
                    for i, c in enumerate(t.get('choices') or []):
                        s2, n1 = fix_fullwidth(c)
                        s2, n2 = norm_bogi(s2)
                        if n1 or n2:
                            st['fw_fixed'] += n1
                            st['bogi_fixed'] += n2
                            t['choices'][i] = s2
        if '--dry-run' not in sys.argv:
            save(grade, items)
    print(json.dumps({k: v for k, v in st.items() if k != 'hdr_examples'}, ensure_ascii=False))
    for x in st['hdr_examples']:
        print('  ', x)


if __name__ == '__main__':
    main()

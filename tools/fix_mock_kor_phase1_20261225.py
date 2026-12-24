#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""국어 모의고사 1단계(렌더링·줄복원·쓰레기정리) 데이터 재빌드 — 2026-12-25

  python3 tools/fix_mock_kor_phase1_20261225.py            # 데이터 재빌드
  python3 tools/fix_mock_kor_phase1_20261225.py --dry-run  # 수치만 확인

하는 일
  ① 줄 구조 복원 — 원천 뼈대 JSON(work/ebsi_korean/skeletons, 88회차)의 줄 경계를
     앱 본문(공백은 이미 PDF 로 복원된 정리본)에 되살린다. 정규화 글자가 100% 같을 때만
     (지문 969/969, 발문 3,827/3,960). 규칙:
       · 운문(시) 블록 = 뼈대 줄마다 줄바꿈 (문학 지문을 (가)/(나)/(다) 블록으로 나눠 판단)
       · 대화 = ‘이름:’ 으로 시작하는 줄 앞에서 끊음
       · [A]~[E] · (가)/(나) · <보기> · <자료> · [조건] 등 라벨 줄 = 독립 줄
       · 문단 들여쓰기(2칸) · PARA_START(ㄱ.·①·◦·※·…·숫자) · 각주(*) · 출전(- … -) = 새 문단
  ② <보기> 라벨 정리 — ‘보 기’ · ‘< 보 기 >’ · ‘<보기 1>’ 등을 한 줄짜리 <보기> 로 통일
  ③ 추출 잔여물 정리 — 페이지 꼬리(고1 13 / ━━━), 선지 끝 ━, 제어문자(\\x01 공백 ·
     \\x03…\\x04 「」 · \\x02 제거), 제로폭/소프트하이픈 제거, 사설영역(PUA) 복원·안전 처리
  ④ 쌍둥이 그림(qimg) — qimg 가 있는 259문항의 쌍둥이 1·2 에 같은 qimg 를 연결하고,
     쌍둥이 본문이 다른 수치 자료를 들고 있어 원문제 그림과 어긋날 수 있는 경우
     (qimg_conflict)를 표시한다.
"""
import glob
import hashlib
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
SKEL = os.environ.get('KOR_SKEL', '/workspace/work/ebsi_korean/skeletons')
BACKUP = os.environ.get('KOR_BACKUP', '/workspace/downloads/korean-mock-phase1-20261225/backup_compact')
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

DRY = '--dry-run' in sys.argv

# ---------------------------------------------------------------- 줄 복원 규칙
SPEAKER = re.compile(r'^[가-힣A-Za-z0-9·]{1,8}(?:\s*,\s*[가-힣A-Za-z0-9·]{1,8})*\s*:')
SPEAKER_SKIP = {'https', 'http', '21'}
BOGI_LINE = re.compile(r'^<?\s*보\s*기\s*(\d)?\s*>?$')
BLOCK_LABEL = re.compile(r'^\(\s*[가-힣]\s*\)$')
BRACKET_LINE = re.compile(r'^\[[A-E]\]$')
DOTS_BRACKET = re.compile(r'^(?:…|\.{2,})\s*\[[A-E]\]$')
ANGLE_LINE = re.compile(r'^<[^<>]{1,24}>$')
PARA_START = re.compile(r'^(?:<[^>]*>|[ㄱ-ㅎ]\.|[①-⑤]|[◦•\-]|\[[^\]]*\]|\([가-힣]\)|[〔(]|…|※|▷|▶|\d+\))')
FOOT = re.compile(r'^\*')
ATTR = re.compile(r'^[-–]\s*.{1,40}\s[-–]$')

# 문학 블록 중 ‘산문시’(줄바꿈이 아니라 줄 이어붙임으로 인쇄된 글) — 김기림 ｢금붕어｣
PROSE_POEM_KEYS = {'ce8e880b50'}


def norm(s):
    return re.sub(r'\s+', '', s or '')


def norm_positions(s):
    """norm(s) 의 k번째 글자가 s 에서 있는 위치"""
    return [i for i, ch in enumerate(s) if not ch.isspace()]


def is_bogi_label(s):
    return bool(BOGI_LINE.match(s))


def is_label(s):
    return bool(BLOCK_LABEL.match(s) or BRACKET_LINE.match(s) or DOTS_BRACKET.match(s)
                or BOGI_LINE.match(s) or ANGLE_LINE.match(s))


def is_speaker(s):
    m = SPEAKER.match(s)
    if not m:
        return False
    return m.group(0)[:-1].strip() not in SPEAKER_SKIP


def verse_blocks(skel_lines):
    """문학 지문을 (가)/(나)/(다) 블록으로 나눠 각 블록이 운문(시)인지 판단."""
    blocks = []
    cur_label = None
    cur = []
    for l in skel_lines:
        if BLOCK_LABEL.match(l.strip()):
            blocks.append((cur_label, cur))
            cur_label = l.strip()
            cur = []
        else:
            cur.append(l)
    blocks.append((cur_label, cur))
    if blocks and blocks[0][0] is None and not any(x.strip() for x in blocks[0][1]):
        blocks = blocks[1:]
    out = []
    for label, lines in blocks:
        body = [l.strip() for l in lines if l.strip() and not FOOT.match(l.strip())
                and not re.fullmatch(r'-\s.*\s-', l.strip())
                and not re.fullmatch(r'<\s*제?\s*\d+\s*수[^>]*>', l.strip())
                and '중략' not in l]
        if len(body) < 3:
            out.append(False)
            continue
        lens = [len(x) for x in body]
        short = sum(1 for x in lens if x <= 25) / len(lens)
        W = sorted(lens)[max(0, int(len(lens) * 0.9) - 1)]
        fr = sum(1 for x in lens if x >= 0.85 * W) / len(lens)
        key = hashlib.md5(norm(''.join(body)).encode()).hexdigest()[:10]
        out.append(short >= 0.6 or (short < 0.6 and fr < 0.55 and key not in PROSE_POEM_KEYS))
    return out


def break_flags(skel_lines, verse_flags=None):
    """각 줄 i 앞에서 끊을지."""
    flags = []
    has_label = any(BLOCK_LABEL.match(l.strip()) for l in skel_lines)
    bidx = -1
    prev_label = False
    for i, raw in enumerate(skel_lines):
        s = raw.strip()
        if BLOCK_LABEL.match(s):
            bidx += 1
        if verse_flags is not None:
            verse = (0 <= bidx < len(verse_flags) and verse_flags[bidx]) if has_label else bool(verse_flags and verse_flags[0])
        else:
            verse = False
        if i == 0:
            flags.append(True)
            prev_label = is_label(s)
            continue
        if verse or prev_label:
            flags.append(True)
        elif is_label(s) or re.match(r'^\s{2,}', raw) or PARA_START.match(s) or is_speaker(s) \
                or FOOT.match(s) or ATTR.match(s):
            flags.append(True)
        else:
            flags.append(False)
        prev_label = is_label(s)
    return flags


def bogi_canonical(line):
    """‘보 기’ · ‘< 보 기 >’ · ‘<보기 1>’ → <보기> / <보기1>"""
    m = re.fullmatch(r'<?\s*보\s*기\s*(\d)?\s*>?', line.strip())
    if not m:
        return line
    return '<보기%s>' % (m.group(1) or '')


def apply_breaks(base, skel_lines, flags):
    """base(공백 정리본)에 뼈대 줄 경계를 끊어 넣는다. 정규화 글자가 다르면 None."""
    if norm(base) != ''.join(norm(l) for l in skel_lines):
        return None
    bpos = norm_positions(base)
    starts = []
    cur = 0
    for l in skel_lines:
        starts.append(cur)
        cur += len(norm(l))
    breaks = set()
    for i in range(1, len(skel_lines)):
        if flags[i]:
            k = starts[i]
            if k < len(bpos):
                breaks.add(bpos[k])
    out = []
    for i, ch in enumerate(base):
        if i in breaks:
            out.append('\n')
        out.append(ch)
    text = ''.join(out)
    lines = [bogi_canonical(x.strip()) for x in text.split('\n')]
    return '\n'.join(x for x in lines if x)


# ---------------------------------------------------------------- 잔여물 정리
BOX_DRAW = re.compile(r'[\u2500-\u257F\u2580-\u259F]')
PAGE_HEAD = re.compile(r'^고[123]\s+\d{1,2}$')
CTRL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')
ZERO = re.compile(r'[\u200b\u200c\u200d\u200e\u200f\u00ad\u2060\ufeff]')
PUA_ANY = re.compile(r'[\ue000-\uf8ff]')
F000 = '\uf000'
ENDING_PAIRS = {
    '았', '었', '았/었', '이', 'ㄹ', '(으)ㄹ', '면', '습니까', '다', '히', '음', 'ㅁ', '냐',
    '습니까→', 'ㅂ니다→', '시(었) ', '시(었)', '과 ', '아', '어', '게', '고', '네', '지', '여', '워', '아/어',
}
HYPHEN_NEXT = ('(으)', '습니', '았', '었', '면', '다', '이', '히', '음', 'ㅁ', '냐', '게', '고', '네', '지', '어', '아', '여')
# 복원 못 한 PUA 목록 (보고용)
PUA_LEFT = []


def _title_inner_ok(inner):
    s = inner.strip()
    if not s or len(s) > 40 or '\n' in inner:
        return False
    if re.search(r'[.?!]', s) or s in ENDING_PAIRS:
        return False
    if re.search(r'[‘’]', s) and not re.match(r"^[^‘’]*(?:‘[^‘’]+’[^‘’]*)*$", s):
        return False
    if re.search(r'[“”「」『』\[\]【】]', s):
        return False
    return True


def fix_f000(t, where=''):
    """U+F000 — 글꼴 매핑에 실패한 기호 자리.
       · ‘\uf000제목\uf000’ 쌍 → 『제목』
       · ‘\uf000았\uf000’ 같은 어미 쌍 · 어미/조사 앞뒤의 홑 \uf000 → 하이픈(-)
       · 문단 머리·줄머리의 홑 \uf000 → ◦
       · 짝 맞은 『 가 있으면 → 』
       · 나머지 → □ (목록에 남긴다)
    """
    def rep_pair(m):
        inner = m.group(1)
        s = inner.strip()
        if s in ENDING_PAIRS:
            return '-' + s + '-'
        if _title_inner_ok(inner):
            return '『' + s + '』'
        return m.group(0)
    t = re.sub(r'\uf000([^\uf000\n]{0,40})\uf000', rep_pair, t)
    if F000 not in t:
        return t
    out = []
    i = 0
    n = len(t)
    while i < n:
        if t[i] != F000:
            out.append(t[i]); i += 1; continue
        prev = t[i - 1] if i > 0 else '\n'
        rest = t[i + 1:i + 8]
        nxt = rest[:1]
        # 1) 하이픈: 어미·조사 앞 — ‘-(으)ㄹ’ · ‘-’ · ‘기쁘-+-ㅁ’
        if rest.startswith('(으)'):
            out.append('-'); i += 1; continue
        if prev == '‘' and nxt == '’':
            out.append('-'); i += 1; continue
        if prev and '가' <= prev <= '힣' and nxt in ('+', '–'):
            out.append('-'); i += 1; continue
        if nxt and ('가' <= nxt <= '힣' or 'ㄱ' <= nxt <= 'ㅣ') and (
                rest.startswith(HYPHEN_NEXT) or ('ㄱ' <= nxt <= 'ㅣ') or (nxt in '았었')) and prev not in '가-힣' and prev not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz':
            out.append('-'); i += 1; continue
        if nxt and ('ㄱ' <= nxt <= 'ㅣ') and prev in '가-힣':
            out.append('-'); i += 1; continue
        # 2) 사전 표제어 뒤 하이픈: ‘가늘다\uf000’ / ‘뒤\uf000’ / ‘하\uf000’
        if prev and '가' <= prev <= '힣' and (nxt in ('’', '」', "'", '’') or rest.startswith('’')):
            out.append('-'); i += 1; continue
        if prev.isalpha() and nxt.isalpha() and prev.isascii() and nxt.isascii():
            out.append('-'); i += 1; continue
        # 3) 닫는 책괄호: 앞에 짝 없는 『 가 있으면
        joined = ''.join(out)
        if joined.count('『') > joined.count('』'):
            out.append('』'); i += 1; continue
        # 4) 줄머리 불릿
        if prev in ('\n', ' ') and re.match(r'^ ?[가-힣]', rest):
            out.append('◦ '); i += 1
            if nxt == ' ':
                i += 1
            continue
        # 5) 복원 불가 → □
        out.append('□')
        PUA_LEFT.append({'where': where, 'ctx': t[max(0, i - 12):i + 12].replace('\n', ' ')})
        i += 1
    return ''.join(out)


def clean_text(t, where=''):
    """추출 잔여물 정리 — 페이지 꼬리·상자선·제어문자·제로폭·PUA."""
    if not t:
        return t
    t = str(t)
    t = re.sub(r'고[123]\s+\d{1,2}\s*(?=[\u2500-\u257F])', '', t)
    t = BOX_DRAW.sub('', t)
    t = t.replace('\x03', '「').replace('\x04', '」')
    t = t.replace('\x01', ' ')
    t = t.replace('\x02', '')
    t = CTRL.sub('', t)
    t = ZERO.sub('', t)
    t = re.sub(r' {2,}', ' ', t)
    t = fix_f000(t, where)
    # 남은 PUA(옛한글 글꼴 매핑) → □
    if PUA_ANY.search(t):
        for m in PUA_ANY.finditer(t):
            PUA_LEFT.append({'where': where, 'ctx': t[max(0, m.start() - 12):m.start() + 12].replace('\n', ' '),
                             'ch': 'U+%04X' % ord(m.group(0))})
        t = PUA_ANY.sub('□', t)
    # 줄마다 앞뒤 공백 정리 (빈 줄 제거)
    t = '\n'.join(x.strip() for x in t.split('\n') if x.strip())
    return t


# ---------------------------------------------------------------- 빌드
def load_compact(grade):
    out = []
    for f in sorted(glob.glob(os.path.join(COMPACT_DIRS[grade], '*.json'))):
        out.append((f, json.load(open(f, encoding='utf-8'))))
    return out


def load_skel():
    idx = {}
    for f in sorted(glob.glob(os.path.join(SKEL, '*.json'))):
        d = json.load(open(f, encoding='utf-8'))
        idx[d['exam']['examId']] = d
    return idx


def build(dry=False):
    skel = load_skel()
    stats = {'passages_rebuilt': 0, 'passages_fail': 0, 'q_rebuilt': 0, 'q_skip': 0,
             'breaks_before': 0, 'breaks_after': 0, 'bogi_lines': 0,
             'twin_qimg': 0, 'twin_qimg_conflict': 0, 'conflict_examples': []}
    for grade in (1, 2, 3):
        items = load_compact(grade)
        for path, exam in items:
            s = skel[exam['examId']]
            sp = {p['id']: p for p in s['passages']}
            sq = {q['no']: q for q in s['questions']}
            for p in exam['passages']:
                spx = sp.get(p['id'])
                old = p['text']
                stats['breaks_before'] += len([x for x in old.split('\n') if x.strip()])
                if spx is not None:
                    skel_lines = spx['text'].split('\n')
                    verse = verse_blocks(skel_lines) if p.get('area') == '문학' else None
                    new = apply_breaks(old, skel_lines, break_flags(skel_lines, verse))
                    if new is None:
                        stats['passages_fail'] += 1
                        new = old
                    else:
                        stats['passages_rebuilt'] += 1
                else:
                    stats['passages_fail'] += 1
                    new = old
                new = clean_text(new, '%s/%s' % (exam['id'], p['id']))
                stats['breaks_after'] += len([x for x in new.split('\n') if x.strip()])
                p['text'] = new
                for ln in new.split('\n'):
                    if ln.strip() == '<보기>' or re.fullmatch(r'<보기\d+>', ln.strip()):
                        stats['bogi_lines'] += 1
                p['header'] = clean_text(p.get('header', ''), '%s/%s:header' % (exam['id'], p['id']))

            for q in exam['questions']:
                sqx = sq.get(q['no'])
                old = q['q']
                if sqx is not None:
                    skel_lines = sqx['q'].split('\n')
                    new = apply_breaks(old, skel_lines, break_flags(skel_lines, None))
                    if new is None:
                        stats['q_skip'] += 1
                        new = old
                    else:
                        stats['q_rebuilt'] += 1
                else:
                    stats['q_skip'] += 1
                    new = old
                new = clean_text(new, '%s/Q%d' % (exam['id'], q['no']))
                q['q'] = new
                for ln in new.split('\n'):
                    if ln.strip() == '<보기>' or re.fullmatch(r'<보기\d+>', ln.strip()):
                        stats['bogi_lines'] += 1
                q['choices'] = [clean_text(c, '%s/Q%d.c%d' % (exam['id'], q['no'], i)) for i, c in enumerate(q.get('choices') or [])]
                q['sol'] = clean_text(q.get('sol', ''), '%s/Q%d.sol' % (exam['id'], q['no']))
                q['wx'] = clean_text(q.get('wx', ''), '%s/Q%d.wx' % (exam['id'], q['no']))
                q['intent'] = clean_text(q.get('intent', ''), '%s/Q%d.intent' % (exam['id'], q['no']))
                # 쌍둥이
                for tk in ('t1', 't2'):
                    t = q.get(tk)
                    if not t:
                        continue
                    t['q'] = clean_text(t.get('q', ''), '%s/Q%d.%s.q' % (exam['id'], q['no'], tk))
                    t['choices'] = [clean_text(c, '%s/Q%d.%s.c%d' % (exam['id'], q['no'], tk, i)) for i, c in enumerate(t.get('choices') or [])]
                    t['sol'] = clean_text(t.get('sol', ''), '%s/Q%d.%s.sol' % (exam['id'], q['no'], tk))
                    t['check'] = clean_text(t.get('check', ''), '%s/Q%d.%s.check' % (exam['id'], q['no'], tk))
                    if q.get('qimg'):
                        t['qimg'] = q['qimg']
                        stats['twin_qimg'] += 1
                        # 원문제 q(또는 뼈대 발문) 에 없는 수치가 쌍둥이 본문에 있으면 불일치 위험
                        base_nums = set(re.findall(r'\d+(?:\.\d+)?', (old or '') + ' ' + (sqx['q'] if sqx else '')
                                                   + ' ' + (q.get('sol') or '')))
                        twin_nums = set(re.findall(r'\d+(?:\.\d+)?', t['q']))
                        extra = {n for n in twin_nums - base_nums if len(n) >= 2 and not re.fullmatch(r'0\d', n)}
                        if len(norm(t['q'])) - len(norm(old)) > 12 and extra:
                            t['qimg_conflict'] = 1
                            stats['twin_qimg_conflict'] += 1
                            if len(stats['conflict_examples']) < 60:
                                stats['conflict_examples'].append([exam['id'], q['no'], tk, sorted(extra)[:6]])
        if dry:
            continue
        # 정리본 저장 + 앱 데이터 JS 다시 쓰기
        os.makedirs(BACKUP, exist_ok=True)
        for path, exam in items:
            bp = os.path.join(BACKUP, '%d_%s' % (grade, os.path.basename(path)))
            if not os.path.exists(bp):
                shutil.copy2(path, bp)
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
    return stats


def main():
    st = build(DRY)
    print(json.dumps({k: v for k, v in st.items() if k != 'conflict_examples'}, ensure_ascii=False, indent=1))
    left = {}
    for x in PUA_LEFT:
        left.setdefault(x.get('ch', 'U+F000'), 0)
        left[x.get('ch', 'U+F000')] += 1
    print('PUA left □:', len(PUA_LEFT), left)
    print('conflict examples:', st['conflict_examples'][:20])


if __name__ == '__main__':
    main()

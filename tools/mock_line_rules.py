# -*- coding: utf-8 -*-
"""국어 모의고사 줄 구조 복원 규칙 (2026-12-25 1단계)

  tools/build_mock_kor.py · build_mock_kor_g2.py · build_mock_kor_g3.py 의 join_lines() 와
  tools/fix_mock_kor_phase1_20261225.py 가 함께 쓴다.

원래 join_lines() 는 줄바꿈으로 찢어진 본문을 문단으로 너무 세게 합쳤다
(시 29,298줄 → 3,255문단, [A]~[E] 606개 중 534개가 본문 첫 글자에 붙고 36개가 지문 끝에 떨어짐).
여기서는 아래 줄 앞에서 반드시 끊는다.

  · 문학(area=문학) 운문 블록 — 뼈대 줄마다 (시 행)
  · (가)/(나)/(다) · [A]~[E] · <보기> · <자료> · [조건] … 라벨 줄 = 독립 줄
  · 대화 — ‘이름:’ 으로 시작하는 줄
  · 라벨 바로 다음 줄(‘[A]’ 다음 본문 등)
  · 각주(*) · 출전(- … -)
  · 2칸 들여쓰기 · PARA_START (원래 join_lines 규칙)
"""
import hashlib
import re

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

# 문학 블록 중 줄바꿈이 아니라 줄 이어붙임으로 인쇄된 산문시 — 김기림 ｢금붕어｣
PROSE_POEM_KEYS = {'ce8e880b50'}


def norm(s):
    return re.sub(r'\s+', '', s or '')


def is_label(s):
    return bool(BLOCK_LABEL.match(s) or BRACKET_LINE.match(s) or DOTS_BRACKET.match(s)
                or BOGI_LINE.match(s) or ANGLE_LINE.match(s))


def is_speaker(s):
    m = SPEAKER.match(s)
    if not m:
        return False
    return m.group(0)[:-1].strip() not in SPEAKER_SKIP


def bogi_canonical(line):
    """‘보 기’ · ‘< 보 기 >’ · ‘<보기 1>’ → <보기> / <보기1>"""
    m = re.fullmatch(r'<?\s*보\s*기\s*(\d)?\s*>?', line.strip())
    if not m:
        return line
    return '<보기%s>' % (m.group(1) or '')


def verse_flags(lines):
    """문학 지문을 (가)/(나)/(다) 블록으로 나눠 각 블록이 운문(시)인지 판단."""
    blocks = []
    cur_label = None
    cur = []
    for l in lines:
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
    for label, body_lines in blocks:
        body = [l.strip() for l in body_lines if l.strip() and not FOOT.match(l.strip())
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


def break_flags(lines, area=None):
    """각 줄 i 앞에서 끊을지 (True = 새 문단/줄)"""
    vf = verse_flags(lines) if area == '문학' else None
    has_label = any(BLOCK_LABEL.match(l.strip()) for l in lines)
    bidx = -1
    prev_label = False
    flags = []
    for i, raw in enumerate(lines):
        s = raw.strip()
        if BLOCK_LABEL.match(s):
            bidx += 1
        if vf is not None:
            verse = (0 <= bidx < len(vf) and vf[bidx]) if has_label else bool(vf and vf[0])
        else:
            verse = False
        if i == 0:
            flags.append(True)
        elif verse or prev_label or is_label(s) or re.match(r'^\s{2,}', raw) \
                or PARA_START.match(s) or is_speaker(s) or FOOT.match(s) or ATTR.match(s):
            flags.append(True)
        else:
            flags.append(False)
        prev_label = is_label(s)
    return flags

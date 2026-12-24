# -*- coding: utf-8 -*-
"""고2 국어 모의고사 16회차(2023~2026) 쌍둥이 JSON → data/mock_kor_g2.js

입력: tools/mock_data/국어_고2_원본/<회차>/ … (구글 드라이브에서 회수한 원본 쌍둥이/문제지/해설지)
      문제지 · 해설지 PDF의 줄바꿈 뒤 공백을 되살리고, 그림 문항은 문제지 PDF에서 WebP로 잘라 붙인다.
      (고1 build_mock_kor.py 와 같은 방식 · 2026-12-19 탑재)
"""
import fitz, json, glob, os, re, sys
from collections import defaultdict
import mock_line_rules

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
SRC = os.environ.get('MOCK_SRC', os.path.join(HERE, 'mock_data', '국어_고2_원본'))
COMPACT = os.path.join(HERE, 'mock_data', '국어_고2')   # 회차별 정리본(재빌드용)
OUT = os.path.join(APP, 'data', 'mock_kor_g2.js')
FIX_FIG = os.path.join(APP, 'assets', 'mock', 'kor')

# ---------------------------------------------------------------------------
# 손본 곳 (2026-12-19 경량 검수)
# ① 2024 고2 06월 12번 — <학습 활동> 흐름도 상자 안의 글자가 선택지①로 섞여 들어가
#    실제 선택지 5쌍이 4쌍만 남았던 문항. 문제지 5쪽에서 ①~⑤를 옮겨 적고 흐름도를 그림으로 붙임.
# ② 2023 고2 06월 35번 — <그림> 그래프의 축·곡선 이름 글자가 발문 사이에 뒤섞여 들어온 문항.
#    발문은 문제지 <보기> 설명 글 그대로 다시 적고 그래프는 그림으로 붙임.
# ③ 자료/그림 상자 글자가 발문에 섞이지 않도록 안내 글자만 남기고 상자를 그림으로 붙임.
# ---------------------------------------------------------------------------
FIX_CHOICES = {
    ('2024_고2_06월_학평(부산)_국어', 12): [
        '눈높이, 치솟다\n풋사랑, 슬기롭다',
        '눈높이, 슬기롭다\n없이, 좁히다',
        '좁히다, 슬기롭다\n없이, 풋사랑',
        '치솟다, 풋사랑\n좁히다, 슬기롭다',
        '치솟다, 풋사랑\n없이, 좁히다',
    ],
}
FIX_Q = {
    ('2023_고2_06월_학평(부산)_국어', 35):
        '[A]를 바탕으로 <보기>를 이해한 내용으로 적절하지 않은 것은? [3점]\n< 보기 >\n'
        '<그림>은 가상의 독점기업 ‘갑’이 생산하는 제품의 가격과 생산량을 그래프로 나타낸 것이다. '
        '한계수입곡선과 한계비용곡선은 수량 한 단위의 변화에 따른 총수입과 총비용의 변화를 보여 주고, '
        '수요곡선은 제품에 대한 수요자의 최대 지불 용의를 나타낸다.',
    ('2024_고2_03월_학평(서울)_국어', 2):
        '다음은 발표자가 제시한 그림이다. 발표자의 그림 활용에 대한\n계획 중 발표에 반영되지 않은 것은? [3점]',
    ('2023_고2_09월_학평(인천)_국어', 2):
        '다음은 발표자가 제시한 자료이다. 발표자의 자료 활용에 대한\n설명으로 적절하지 않은 것은?',
    ('2025_고2_03월_학평(서울)_국어', 2):
        '다음은 발표자가 보여 준 자료이다. 발표자의 자료 활용에 대\n한 설명으로 적절하지 않은 것은? [3점]',
    ('2025_고2_09월_학평(인천)_국어', 2):
        '다음은 발표자가 제시한 자료이다. 발표자의 자료 활용에 대한\n설명으로 적절하지 않은 것은?',
    ('2025_고2_10월_학평(경기)_국어', 2):
        '다음은 발표자가 제시한 자료이다. 발표자의 자료 활용에 대한 설명\n으로 적절하지 않은 것은?',
}

# 그림 문항 — 문제지 PDF에서 잘라 WebP로 붙인다 (page 1-based, [x0,y0,x1,y1] pt)
FIG = {
    ('2023_고2_03월_학평(서울)_국어', 9): (4, [93, 430, 420, 680]),
    ('2023_고2_03월_학평(서울)_국어', 19): (7, [438, 322, 758, 518]),
    ('2023_고2_03월_학평(서울)_국어', 29): (10, [438, 205, 758, 355]),
    ('2023_고2_06월_학평(부산)_국어', 3): (1, [432, 630, 758, 905]),
    ('2023_고2_06월_학평(부산)_국어', 9): (4, [100, 228, 400, 418]),
    ('2023_고2_06월_학평(부산)_국어', 35): (13, [92, 630, 272, 790]),
    ('2023_고2_09월_학평(인천)_국어', 2): (1, [425, 268, 760, 445]),
    ('2023_고2_09월_학평(인천)_국어', 10): (4, [445, 368, 752, 545]),
    ('2023_고2_12.19시행_11월_학평(경기)_국어', 9): (4, [98, 225, 415, 420]),
    ('2024_고2_03월_학평(서울)_국어', 2): (1, [440, 260, 755, 400]),
    ('2024_고2_03월_학평(서울)_국어', 10): (4, [445, 342, 750, 520]),
    ('2024_고2_03월_학평(서울)_국어', 19): (7, [445, 628, 755, 812]),
    ('2024_고2_06월_학평(부산)_국어', 9): (4, [98, 228, 410, 420]),
    ('2024_고2_06월_학평(부산)_국어', 12): (5, [92, 208, 426, 545]),
    ('2024_고2_06월_학평(부산)_국어', 41): (15, [165, 730, 345, 895]),
    ('2024_고2_09월_학평(인천)_국어', 3): (1, [432, 688, 758, 895]),
    ('2024_고2_09월_학평(인천)_국어', 9): (4, [105, 248, 408, 412]),
    ('2024_고2_09월_학평(인천)_국어', 34): (13, [108, 695, 408, 798]),
    ('2024_고2_10월_학평(경기)_국어', 9): (4, [98, 215, 412, 395]),
    ('2024_고2_10월_학평(경기)_국어', 27): (10, [105, 852, 412, 968]),
    ('2024_고2_10월_학평(경기)_국어', 28): (10, [440, 308, 755, 472]),
    ('2025_고2_03월_학평(서울)_국어', 2): (1, [420, 243, 757, 357]),
    ('2025_고2_03월_학평(서울)_국어', 9): (4, [92, 231, 414, 412]),
    ('2025_고2_03월_학평(서울)_국어', 29): (10, [75, 475, 412, 625]),
    ('2025_고2_06월_학평(부산)_국어', 10): (4, [445, 205, 750, 395]),
    ('2025_고2_09월_학평(인천)_국어', 2): (1, [315, 192, 535, 285]),
    ('2025_고2_09월_학평(인천)_국어', 9): (4, [70, 145, 292, 258]),
    ('2025_고2_09월_학평(인천)_국어', 25): (9, [72, 208, 290, 350]),
    ('2025_고2_10월_학평(경기)_국어', 2): (1, [420, 258, 757, 402]),
    ('2025_고2_10월_학평(경기)_국어', 9): (4, [98, 208, 414, 368]),
    ('2026_고2_03월_학평(서울)_국어', 17): (6, [440, 222, 600, 312]),
    ('2026_고2_06월_학평(부산)_국어', 17): (6, [445, 660, 760, 820]),
    ('2026_고2_06월_학평(부산)_국어', 19): (7, [280, 680, 395, 802]),
    ('2026_고2_06월_학평(부산)_국어', 29): (10, [440, 248, 598, 378]),
    ('2026_고2_09월_학평(인천)_국어', 20): (7, [100, 278, 412, 515]),
    ('2026_고2_10월_학평(경기)_국어', 20): (7, [100, 225, 410, 405]),
    ('2026_고2_10월_학평(경기)_국어', 23): (8, [105, 370, 405, 515]),
}

CIRC = '①②③④⑤'

def norm(s):
    return re.sub(r'\s+', '', str(s or ''))

class LineMatcher:
    """PDF(문제지·해설지) 글자를 한 줄기로 이어 두고, JSON 줄이 원문에서
       어느 줄에서 끝나는지 찾아 그 줄 끝의 공백을 되살린다."""
    def __init__(self, pdfs):
        self.seqs = []
        for path in pdfs:
            if not os.path.exists(path):
                continue
            S = ''
            line_of = []
            flags = []
            doc = fitz.open(path)
            for page in doc:
                for ln in page.get_text('text').split('\n'):
                    t = ln.strip()
                    if not t:
                        continue
                    n = norm(t)
                    S += n
                    line_of.extend([len(flags)] * len(n))
                    flags.append(ln != t and ln.endswith((' ', '\t')))
            self.seqs.append({'S': S, 'line_of': line_of, 'flags': flags, 'ptr': 0})

    def flag(self, s):
        n = norm(s)
        if not n:
            return None
        last = n[-14:] if len(n) > 14 else n
        for st in self.seqs:
            S = st['S']
            i = S.find(last, st['ptr'])
            if i < 0:
                i = S.find(last)
            if i >= 0:
                e = i + len(last) - 1
                li = st['line_of'][e]
                if e >= st['ptr']:
                    st['ptr'] = e + 1
                return st['flags'][li]
        return None

SENT_END = ('.', '?', '!')
PARA_START = re.compile(r'^(?:<[^>]*>|[ㄱ-ㅎ]\.|[①-⑤]|[◦•\-]|\[[^\]]*\]|\([가-힣]\)|[〔(]|…|※|▷|▶|\d+\))')

def join_lines(text, matcher, prefer_para=True, area=None):
    """줄바꿈으로 찢어진 본문을 공백 규칙에 맞게 잇는다.
       - PDF에서 그 줄 끝에 공백이 있었다면 공백을 넣고, 없었다면 붙인다.
       - 새 문단/보기/선지는 문단으로 나눈다.
       - (2026-12-25 1단계) 시(운문)·대화(이름: …)·[A]~[E]·<보기>·(가)/(나) 라벨 줄은
         문단으로 합치지 않고 줄을 살린다 — mock_line_rules.break_flags 참고."""
    lines = str(text or '').split('\n')
    ex = mock_line_rules.break_flags(lines, area=area)
    paras = []
    cur = None
    prev_flag = False
    for i, raw in enumerate(lines):
        s = raw.strip()
        if not s:
            if cur is not None:
                paras.append(cur); cur = None
            continue
        flag = matcher.flag(s)
        newpara = False
        if cur is None:
            newpara = True
        elif prefer_para and ex[i]:
            newpara = True
        elif re.match(r'^\s{2,}', raw):
            newpara = True
        elif prefer_para and PARA_START.match(s):
            newpara = True
        if newpara:
            if cur is not None:
                paras.append(cur)
            cur = s
        else:
            sp = prev_flag or (cur.endswith(SENT_END) and not s.startswith(SENT_END))
            cur += (' ' if sp else '') + s
        prev_flag = (flag is True)
    if cur is not None:
        paras.append(cur)
    out = '\n'.join(paras)
    # 원문에서 꺾쇠가 빠진 '보 기' 표시를 <보기> 로 통일한다 (2026-12-25)
    out = re.sub(r'(^|\n)<?\s*보\s*기\s*(\d)?\s*>?\s*(?=\n|$)', lambda m: m.group(1) + '<보기%s>' % (m.group(2) or ''), out)
    out = re.sub(r'(?<=[가-힣\)\]])([◦•])', r'\n\1', out)   # '도입◦…' 처럼 붙은 줄머리 표시
    return out

def exam_meta(sess, d):
    m = re.match(r'^(\d{4})_고2_(?:(.+?)_)?(\d{1,2})월_학평\(([^)]+)\)_국어', sess)
    year = int(m.group(1)); pre = m.group(2); month = int(m.group(3)); city = m.group(4)
    examName = '%02d월 학평(%s)' % (month, city)
    label = examName + (' · %s' % pre.rstrip('_').replace('시행', ' 시행') if pre else '')
    return {
        'id': 'g2-%d-%02d' % (year, month), 'grade': 2, 'year': year, 'monthNo': month, 'month': '%d월' % month,
        'examName': examName, 'label': label,
        'title': '%d학년도 고2 %s' % (year, label),
        'sourceLabel': d.get('sourceLabel', ''),
        'examId': d.get('examId', ''),
    }

def fig_path(meta, no):
    return 'assets/mock/kor/g2_%s_%02d.webp' % (meta['id'][3:], no)

def build():
    raw = sorted(glob.glob(os.path.join(SRC, '*', '*_쌍둥이.json')))
    exams = []
    if not raw:
        for f in sorted(glob.glob(os.path.join(COMPACT, '*.json'))):
            exams.append(json.load(open(f, encoding='utf-8')))
            print('compact', exams[-1]['title'], exams[-1]['count'])
    else:
        os.makedirs(COMPACT, exist_ok=True)
        _build_from_raw(raw, exams)

    exams.sort(key=lambda e: (-e['year'], -e['monthNo']))
    out = '/* 자동 생성 파일 — tools/build_mock_kor_g2.py · 고2 국어 모의고사 16회차(2023~2026 학평)\n   쌍둥이 JSON + 문제지·해설지 PDF(줄바꿈 공백 복원) + 그림 문항 WebP · 조성호 검수 · 2026-12-19 탑재 */\n'
    out += 'window.KOR_MOCKS_G2 = ' + json.dumps(exams, ensure_ascii=False, separators=(',', ':')) + ';\n'
    open(OUT, 'w', encoding='utf-8').write(out)
    print('wrote', OUT, os.path.getsize(OUT), 'bytes')

def _build_from_raw(raw, exams):
    os.makedirs(FIX_FIG, exist_ok=True)
    from PIL import Image
    for f in raw:
        sess = os.path.basename(os.path.dirname(f))
        d = json.load(open(f, encoding='utf-8'))
        pdfp = os.path.join(os.path.dirname(f), '01_문제지.pdf')
        pdfs = [pdfp, os.path.join(os.path.dirname(f), '02_해설지.pdf')]
        matcher = LineMatcher(pdfs)
        meta = exam_meta(sess, d)

        passages = []
        for p in d.get('passages', []):
            txt = join_lines(p.get('text', ''), matcher, area=p.get('area', ''))
            passages.append({'id': p['id'], 'qs': p.get('questions', []), 'header': p.get('header', ''), 'text': txt, 'area': p.get('area', '')})

        doc = fitz.open(pdfp) if os.path.exists(pdfp) else None
        qs = []
        for q in d['questions']:
            no = q['no']
            ch = q.get('choices')
            if (sess, no) in FIX_CHOICES:
                ch = FIX_CHOICES[(sess, no)]
            qtext = FIX_Q.get((sess, no)) or join_lines(q.get('q', ''), matcher)
            ans = q.get('answerChoiceNo')
            if not ans and q.get('answer') in CIRC:
                ans = CIRC.index(q['answer']) + 1
            def tw(t):
                if not t:
                    return None
                a = t.get('answer')
                ai = CIRC.index(a) + 1 if a in CIRC else None
                return {'q': join_lines(t.get('q', ''), matcher), 'choices': [join_lines(c, matcher, False) for c in (t.get('choices') or [])], 'answer': ai,
                        'sol': join_lines(t.get('sol', ''), matcher), 'check': join_lines(t.get('check', ''), matcher)}
            lec = q.get('lecture') or {}
            item = {
                'no': no, 'area': q.get('area', ''), 'points': q.get('points', 2),
                'wr': q.get('wrongRate'),
                'pids': q.get('passageIds', []),
                'q': qtext, 'choices': (FIX_CHOICES[(sess, no)] if (sess, no) in FIX_CHOICES else [join_lines(c, matcher) for c in (ch or [])]), 'answer': ans,
                'intent': q.get('intent', ''),
                'sol': join_lines(q.get('solution', ''), matcher),
                'wx': join_lines(q.get('wrongExplain', ''), matcher),
                't1': tw(q.get('twin1')), 't2': tw(q.get('twin2')),
                'lec': {'sec': lec.get('startSec'), 'label': lec.get('label', ''), 'part': lec.get('part', ''),
                        'mp4': lec.get('mp4_500k') or lec.get('mp4_1m4') or '', 'mp3': lec.get('mp3_128k', '')} if lec else None,
            }
            if (sess, no) in FIG:
                pn, rc = FIG[(sess, no)]
                item['qimg'] = fig_path(meta, no)
                if doc is not None:
                    pg = doc[pn - 1]
                    pix = pg.get_pixmap(matrix=fitz.Matrix(2.2, 2.2), clip=fitz.Rect(*rc))
                    img = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
                    fp = os.path.join(APP, item['qimg'])
                    img.save(fp, 'WEBP', quality=86, method=4)
                    print('  crop', item['qimg'], img.size)
            qs.append(item)

        areas = {}
        for q in qs:
            areas[q['area']] = areas.get(q['area'], 0) + 1
        exam = dict(meta)
        exam.update({'count': len(qs), 'areas': areas, 'passages': passages, 'questions': qs})
        exams.append(exam)
        json.dump(exam, open(os.path.join(COMPACT, meta['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(meta['title'], len(qs), 'questions', len(passages), 'passages')

if __name__ == '__main__':
    build()

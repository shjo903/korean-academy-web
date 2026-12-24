# -*- coding: utf-8 -*-
"""고1 국어 모의고사 16회차(2023~2026) 쌍둥이 JSON → data/mock_kor_g1.js

입력: tools/mock_data/국어/<회차>/ … (구글 드라이브에서 회수한 원본 쌍둥이/문제지/해설지)
      문제지 · 해설지 PDF의 줄바꿈 뒤 공백을 되살려 본문을 앱에 맞게 정리한다.
"""
import fitz, json, glob, os, re, sys
from collections import defaultdict
import mock_line_rules

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
SRC = os.environ.get('MOCK_SRC', os.path.join(HERE, 'mock_data', '국어'))
COMPACT = os.path.join(HERE, 'mock_data', '국어')   # 회차별 정리본(재빌드용)
OUT = os.path.join(APP, 'data', 'mock_kor_g1.js')
FIX_FIG = os.path.join(APP, 'assets', 'mock', 'kor')

# 2023 06월(부산) 9번 — 선택지가 그림 상자 안에 있어 뼈대 choices가 비어 있던 문항.
# 문제지 4쪽 상자에서 옮겨 적은 선택지(검수: 2026-12-18).
FIX_CHOICES = {
    ('2023_고1_06월_학평(부산)_국어', 9): [
        '(가)를 3문단에서 활용하여, 생활권 수목이 증가하고 있음을 뒷받침하는 근거로 제시한다.',
        '(나)를 2문단에서 활용하여, 나무의사와 유사한 제도를 이미 운영하고 있는 나라들이 있다는 내용을 뒷받침하는 근거로 제시한다.',
        '(나)를 4문단에서 활용하여, 나무의사 자격시험 합격률이 저조하다는 내용을 뒷받침하기 위해 구체적인 수치를 제시한다.',
        '(다)를 3문단에서 활용하여, 비전문가가 수목을 치료하는 현황과 그 부작용의 사례를 제시한다.',
        '(다)를 5문단에서 활용하여, 나무의사가 없이는 나무병원을 운영할 수 없기 때문에 나무의사에 대한 수요가 증가한다는 근거로 제시한다.',
    ],
}
FIX_Q = {
    ('2023_고1_06월_학평(부산)_국어', 9): '<보기>는 초고를 보완하기 위해 수집한 자료들이다. 자료의 활용 방안으로 적절하지 않은 것은? [3점]',
}

CIRC = '①②③④⑤'

def norm(s):
    return re.sub(r'\s+', '', str(s or ''))

class LineMatcher:
    """PDF(문제지·해설지) 글자를 한 줄기로 이어 두고, JSON 줄이 원문에서
       어느 줄에서 끝나는지 찾아 그 줄 끝의 공백을 되살린다.
       (JSON 줄은 PDF의 여러 물리 줄이 합쳐진 것일 수도 있다.)"""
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
    m = re.match(r'^(\d{4})_고1_(?:(.+?)_)?(\d{1,2})월_학평\(([^)]+)\)_국어', sess)
    year = int(m.group(1)); pre = m.group(2); month = int(m.group(3)); city = m.group(4)
    examName = '%02d월 학평(%s)' % (month, city)
    label = examName + (' · %s' % pre.rstrip('_').replace('시행', ' 시행') if pre else '')
    return {
        'id': '%d-%02d' % (year, month), 'year': year, 'monthNo': month, 'month': '%d월' % month,
        'examName': examName, 'label': label,
        'title': '%d학년도 고1 %s' % (year, label),
        'sourceLabel': d.get('sourceLabel', ''),
        'examId': d.get('examId', ''),
    }

def build():
    raw = sorted(glob.glob(os.path.join(SRC, '*', '*_쌍둥이.json')))
    exams = []
    if not raw:
        # 정리본에서 다시 빌드
        for f in sorted(glob.glob(os.path.join(COMPACT, '*.json'))):
            exams.append(json.load(open(f, encoding='utf-8')))
            print('compact', exams[-1]['title'], exams[-1]['count'])
    else:
        os.makedirs(COMPACT, exist_ok=True)
        _build_from_raw(raw, exams)

    exams.sort(key=lambda e: (-e['year'], -e['monthNo']))
    out = '/* 자동 생성 파일 — tools/build_mock_kor.py · 고1 국어 모의고사 16회차(2023~2026 학평)\n   쌍둥이 JSON + 문제지·해설지 PDF(줄바꿈 공백 복원) · 조성호 검수 · 2026-12-18 탑재 */\n'
    out += 'window.KOR_MOCKS = ' + json.dumps(exams, ensure_ascii=False, separators=(',', ':')) + ';\n'
    open(OUT, 'w', encoding='utf-8').write(out)
    print('wrote', OUT, os.path.getsize(OUT), 'bytes')


def _build_from_raw(raw, exams):
    for f in raw:
        sess = os.path.basename(os.path.dirname(f))
        d = json.load(open(f, encoding='utf-8'))
        pdfs = [os.path.join(os.path.dirname(f), '01_문제지.pdf'), os.path.join(os.path.dirname(f), '02_해설지.pdf')]
        matcher = LineMatcher(pdfs)
        meta = exam_meta(sess, d)

        passages = []
        for p in d.get('passages', []):
            txt = join_lines(p.get('text', ''), matcher, area=p.get('area', ''))
            passages.append({'id': p['id'], 'qs': p.get('questions', []), 'header': p.get('header', ''), 'text': txt, 'area': p.get('area', '')})

        qs = []
        for q in d['questions']:
            no = q['no']
            ch = q.get('choices')
            if not ch:
                ch = FIX_CHOICES.get((sess, no))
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
                'q': qtext, 'choices': [join_lines(c, matcher) for c in (ch or [])], 'answer': ans,
                'intent': q.get('intent', ''),
                'sol': join_lines(q.get('solution', ''), matcher),
                'wx': join_lines(q.get('wrongExplain', ''), matcher),
                't1': tw(q.get('twin1')), 't2': tw(q.get('twin2')),
                'lec': {'sec': lec.get('startSec'), 'label': lec.get('label', ''), 'part': lec.get('part', ''),
                        'mp4': lec.get('mp4_500k') or lec.get('mp4_1m4') or '', 'mp3': lec.get('mp3_128k', '')} if lec else None,
            }
            if (sess, no) in FIX_CHOICES:
                item['qimg'] = 'assets/mock/kor/q_%s_%02d.webp' % (meta['id'], no)
            qs.append(item)

        areas = {}
        for q in qs:
            areas[q['area']] = areas.get(q['area'], 0) + 1
        exam = dict(meta)
        exam.update({'count': len(qs), 'areas': areas, 'passages': passages, 'questions': qs})
        exams.append(exam)
        json.dump(exam, open(os.path.join(COMPACT, meta['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(meta['title'], len(qs), 'questions', len(passages), 'passages')

        # 선택지가 그림 상자 안에 있던 9번(2023 06월)은 <보기> 상자를 그림으로 잘라 둔다
        if (sess, 9) in FIX_CHOICES:
            os.makedirs(FIX_FIG, exist_ok=True)
            doc = fitz.open(pdfs[0])
            page = doc[3]
            clip = fitz.Rect(96, 210, 420, 738)
            pix = page.get_pixmap(matrix=fitz.Matrix(2.2, 2.2), clip=clip)
            from PIL import Image
            img = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
            img.save(os.path.join(FIX_FIG, 'q_%s_09.webp' % meta['id']), 'WEBP', quality=86, method=4)
            print('  crop', 'q_%s_09.webp' % meta['id'], img.size)

if __name__ == '__main__':
    build()

# -*- coding: utf-8 -*-
"""고3 국어 모의고사 10회차(2026 03·05·06·07·09월 × 화법과 작문 / 언어와 매체) 쌍둥이 JSON → data/mock_kor_g3.js

입력: /workspace/tmp_kor_g3/raw/<회차폴더>/ … (구글 드라이브에서 회수한 원본 쌍둥이/문제지/해설지)
      문제지 · 해설지 PDF의 줄바꿈 뒤 공백을 되살리고,
      문항 그림(자료 상자 · 그래프 · 표 · 화면)은 문제지 PDF 2.2배 해상도 WebP로 잘라 붙인다.
      (고2 build_mock_kor_g2.py 와 같은 방식 · 2026-12-19 탑재)
"""
import fitz, json, glob, os, re, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
SRC = os.environ.get('MOCK_SRC', '/workspace/tmp_kor_g3/raw')
COMPACT = os.path.join(HERE, 'mock_data', '국어_고3')
OUT = os.path.join(APP, 'data', 'mock_kor_g3.js')
FIX_FIG = os.path.join(APP, 'assets', 'mock', 'kor')

CIRC = '①②③④⑤'
SUBJECT = {'화법과작문': '화법과 작문', '언어와매체': '언어와 매체'}
SUBJ_CODE = {'화법과작문': 'hwa', '언어와매체': 'eon'}

# ---------------------------------------------------------------------------
# 경량 검수 손본 곳 (2026-12-19)
# ① 해설지 · 문제지 페이지 머리말/꼬리말 · 정답표가 해설/선지 끝에 섞여 들어온 문항 정리
#    · Q34 · Q45 선택지 ⑤ 끝의 ‘* 확인 사항 …’ 안내문 잘라 냄 (전 회차 공통)
#    · 해설(solution/wrongExplain)에 섞인 다음 지문 머리글([4 ~ 9] …), 정답표([화법과 작문] 35 ① …),
#      페이지 번호(2·3·40 …) 줄 제거
# ② 그림 문항 — <보기>/자료 상자를 그림으로 붙이고 발문을 그 앞까지로 정리 (FIX_Q)
#    · 지문 속 화면(실시간 방송 · 화상 회의 · (나) 자료)에만 표시된 ㉠~㉤을 묻는 문항에도 해당 화면을 붙임
# ③ 2026 03월 · 05월 · 06월 · 07월 그림 문항 = 아래 FIG
# ④ 2026 09월 모평 (2026-12-19 경량 검수)
#    · 화작 38번 — 선택지가 메모 그림 상자 안에 있어 뼈대 choices 가 비어 있음 → FIX_CHOICES (14쪽 메모에서 옮김)
#    · 13번(두 과목) 스위칭 어댑터 회로 <보기>, 화작 36번 자료 목록 · 38번 메모 · 41번 사전 조사 결과 · 45번 <보기>,
#      언매 36번 <학습 활동> 분류 그림 · 40번 (가) 방송 화면 3컷 · 41번 (나) 카드 뉴스 · 44번 (가)+(나) · 45번 (나) 대화
#      — 화면/그림에만 있는 정보를 묻는 문항이라 문제지 PDF 에서 WebP 로 잘라 붙임 (두 단에 걸친 (나) 는 이어 붙임)
# ---------------------------------------------------------------------------

# 선택지가 그림 상자 안에 있어 뼈대 choices 가 비어 있던 문항 — 문제지에서 옮겨 적은 선택지(검수: 2026-12-19)
FIX_CHOICES = {
    ('g3-2026-09-hwa', 38): [
        '수리 가능한 물품에 대한 안내가 미흡함.',
        '누구에게 도움을 요청해야 할지 알기 어려움.',
        '수리용 부품이 부족함.',
        '적합한 운영 장소를 다시 선정하면 좋겠음.',
        '수리 배움터를 안내할 효과적 방법을 마련하면 좋겠음.',
    ],
}

# 발문 정리 — 그림을 붙이는 문항은 발문만 남긴다
FIX_Q = {
    ('g3-2026-03-hwa', 2): '다음은 학생이 윗글을 읽으며 작성한 메모이다. 윗글을 바탕으로 ⓐ~ ⓔ를 이해한 내용으로 적절하지 않은 것은? [3점]',
    ('g3-2026-03-eon', 2): '다음은 학생이 윗글을 읽으며 작성한 메모이다. 윗글을 바탕으로 ⓐ~ ⓔ를 이해한 내용으로 적절하지 않은 것은? [3점]',
    ('g3-2026-03-hwa', 36): '다음은 발표자가 제시한 자료이다. 발표자의 자료 활용에 대한 설명으로 적절하지 않은 것은?',
    ('g3-2026-03-hwa', 45): '<보기>는 학생이 초고를 보완하기 위해 추가로 수집한 자료이다. 자료의 활용 방안으로 적절하지 않은 것은? [3점]',
    ('g3-2026-03-eon', 40): '㉠~ ㉤에 대한 설명으로 적절하지 않은 것은?',
    ('g3-2026-03-eon', 45): '위 대화 내용을 반영하여 앱 설정을 <보기>와 같이 변경했다고 할 때, 변경한 내용에 대한 설명으로 가장 적절한 것은? [3점]',
    ('g3-2026-05-hwa', 11): '<보기>는 윗글을 이해하기 위한 학습 자료의 일부이다. 학생의 반응으로 적절하지 않은 것은? [3점]',
    ('g3-2026-05-eon', 11): '<보기>는 윗글을 이해하기 위한 학습 자료의 일부이다. 학생의 반응으로 적절하지 않은 것은? [3점]',
    ('g3-2026-05-hwa', 36): '다음은 발표자가 제시한 자료이다. 발표자의 자료 활용에 대한 설명으로 적절하지 않은 것은?',
    ('g3-2026-05-hwa', 45): '<보기>는 학생이 ‘초고’를 보완하기 위해 추가로 수집한 자료이다. 자료 활용 방안으로 적절하지 않은 것은? [3점]',
    ('g3-2026-06-hwa', 36): '다음은 발표자가 제시한 자료이다. 발표자의 자료 활용에 대한 설명으로 가장 적절한 것은?',
    ('g3-2026-06-hwa', 40): '다음은 (가)의 ‘학생1’이 대화에 참여하며 떠올린 생각을 작성한 메모이다. ⓐ～ⓔ를 바탕으로 (나)를 작성했다고 할 때, 이에 대한 설명으로 적절하지 않은 것은? [3점]',
    ('g3-2026-06-hwa', 45): '<보기>는 학생이 초고를 보완하기 위해 추가로 수집한 자료이다. 자료 활용 방안으로 적절하지 않은 것은? [3점]',
    ('g3-2026-06-eon', 44): '(가)의 ㉠～㉤에 대한 설명으로 가장 적절한 것은?',
    ('g3-2026-06-eon', 45): '(가)를 반영하여 (나)를 구성했다고 할 때, (나)에 대한 설명으로 적절하지 않은 것은? [3점]',
    ('g3-2026-07-hwa', 13): '윗글을 바탕으로 <보기>를 이해한 내용으로 적절하지 않은 것은? [3점]',
    ('g3-2026-07-eon', 13): '윗글을 바탕으로 <보기>를 이해한 내용으로 적절하지 않은 것은? [3점]',
    ('g3-2026-07-hwa', 15): '<보기>는 일정 기간의 날짜별 기초 지수를 기록한 표이다. ㉠~㉣을 바탕으로 <보기>를 이해한 내용으로 적절하지 않은 것은?',
    ('g3-2026-07-eon', 15): '<보기>는 일정 기간의 날짜별 기초 지수를 기록한 표이다. ㉠~㉣을 바탕으로 <보기>를 이해한 내용으로 적절하지 않은 것은?',
    ('g3-2026-07-hwa', 16): '윗글을 바탕으로 <보기>를 이해한 내용으로 적절하지 않은 것은? [3점]',
    ('g3-2026-07-eon', 16): '윗글을 바탕으로 <보기>를 이해한 내용으로 적절하지 않은 것은? [3점]',
    ('g3-2026-07-hwa', 36): '다음은 발표자가 제시한 자료이다. 발표자의 자료 활용에 대한 설명으로 적절하지 않은 것은?',
    ('g3-2026-07-hwa', 40): '다음은 (다)를 쓸 때 계획한 내용 전개 과정이다. ㉠～㉤의 담화 내용이 ㉮～㉱를 고려하여 (다)에 반영되었다고 할 때, 이에 대한 설명으로 가장 적절한 것은? [3점]',
    ('g3-2026-07-hwa', 45): '<보기>는 학생이 초고를 보완하기 위해 추가로 수집한 자료이다. 자료의 활용 방안으로 적절하지 않은 것은? [3점]',
    # 2026 09월 모평
    ('g3-2026-09-hwa', 13): '윗글을 바탕으로 <보기>를 이해한 내용으로 적절하지 않은 것은? [3점]',
    ('g3-2026-09-eon', 13): '윗글을 바탕으로 <보기>를 이해한 내용으로 적절하지 않은 것은? [3점]',
    ('g3-2026-09-hwa', 36): '다음은 강연자가 강연에 활용한 자료의 목록이다. 강연 내용을 고려할 때, 자료 활용에 대한 설명으로 적절하지 않은 것은?',
    ('g3-2026-09-eon', 36): '윗글을 바탕으로 <학습 활동>을 수행한 결과로 적절한 것은?',
    ('g3-2026-09-eon', 39): '㉠～㉢을 분석한 내용으로 적절하지 않은 것은? [3점]',
    ('g3-2026-09-hwa', 45): '<보기>는 학생이 초고를 보완하기 위해 추가로 수집한 자료이다. 자료 활용 방안으로 적절하지 않은 것은? [3점]',
}

# 그림 문항 — 문제지 PDF에서 잘라 WebP로 붙인다 (page 1-based, [x0,y0,x1,y1] pt · 2.2배)
FIG = {
    ('g3-2026-03-hwa', 2): (1, [308, 180, 535, 388]),
    ('g3-2026-03-eon', 2): (1, [308, 180, 535, 388]),
    ('g3-2026-03-hwa', 36): (13, [308, 182, 535, 280]),
    ('g3-2026-03-hwa', 45): (16, [307, 144, 537, 425]),
    ('g3-2026-03-eon', 40): (14, [306, 135, 530, 290]),
    ('g3-2026-03-eon', 45): (16, [306, 334, 536, 480]),
    ('g3-2026-05-hwa', 11): (4, [445, 544, 765, 902]),
    ('g3-2026-05-eon', 11): (4, [445, 544, 765, 902]),
    ('g3-2026-05-hwa', 36): (13, [438, 252, 762, 382]),
    ('g3-2026-05-hwa', 45): (16, [446, 206, 762, 930]),
    ('g3-2026-06-hwa', 36): (13, [458, 275, 750, 450]),
    ('g3-2026-06-hwa', 40): (15, [94, 664, 411, 805]),
    ('g3-2026-06-hwa', 45): (16, [448, 200, 760, 648]),
    ('g3-2026-06-eon', 44): (16, [94, 224, 400, 1068]),
    ('g3-2026-06-eon', 45): (16, [440, 170, 752, 468]),
    ('g3-2026-07-hwa', 13): (4, [300, 484, 538, 624]),
    ('g3-2026-07-eon', 13): (4, [300, 484, 538, 624]),
    ('g3-2026-07-hwa', 15): (6, [68, 144, 294, 244]),
    ('g3-2026-07-eon', 15): (6, [68, 144, 294, 244]),
    ('g3-2026-07-hwa', 16): (6, [68, 426, 294, 640]),
    ('g3-2026-07-eon', 16): (6, [68, 426, 294, 640]),
    ('g3-2026-07-hwa', 36): (13, [311, 188, 530, 306]),
    ('g3-2026-07-hwa', 40): (15, [68, 322, 293, 418]),
    ('g3-2026-07-hwa', 45): (16, [304, 145, 538, 448]),
    ('g3-2026-07-eon', 44): (16, [66, 172, 292, 754]),
    ('g3-2026-07-eon', 45): (16, [306, 222, 532, 380]),
    # 2026 09월 모평 — ('v', […]) 위→아래 · ('h', […]) 좌→우 로 조각을 이어 붙인 한 장
    ('g3-2026-09-hwa', 13): (5, [97, 196, 412, 428]),
    ('g3-2026-09-eon', 13): (5, [97, 196, 412, 428]),
    ('g3-2026-09-hwa', 36): (13, [452, 264, 750, 390]),
    ('g3-2026-09-eon', 36): (13, [436, 250, 755, 612]),
    ('g3-2026-09-eon', 39): (14, [100, 792, 410, 906]),
    ('g3-2026-09-hwa', 38): (14, [444, 878, 758, 1038]),
    ('g3-2026-09-hwa', 41): (15, [95, 820, 409, 1073]),
    ('g3-2026-09-hwa', 45): (16, [443, 198, 754, 604]),
    ('g3-2026-09-eon', 40): ('v', [(14, [472, 232, 719, 375]), (14, [472, 473, 719, 616]), (14, [472, 916, 719, 1059])]),
    ('g3-2026-09-eon', 41): (15, [93, 556, 400, 834]),
    ('g3-2026-09-eon', 44): ('v', [(16, [94, 250, 400, 484]), (16, [95, 529, 398, 1059]), (16, [443, 150, 747, 505])]),
    ('g3-2026-09-eon', 45): ('v', [(16, [95, 529, 398, 1059]), (16, [443, 150, 747, 505])]),
}

# 해설지에 섞여 들어온 다음 지문 머리글 · 정답표에서 해설을 끊는다
SPILL_RE = re.compile(r'^\[\s*\d+\s*[~～∼〜]\s*\d+\s*\]|^\[\s*(?:화법과\s?작문|언어와\s?매체)\s*\]\s*$|^(?:화법과\s?작문|언어와\s?매체)\s*(?:정답|해설)\s*$')
# 페이지 머리말/꼬리말 · 페이지 번호 줄
ART_RE = re.compile(r'정답 및 해설|전국연합학력평가|대학수학능력시험 대비|^\d{4}학년도\s*\d{1,2}월?$|^고\s?3$|^\d{1,2}$')
# 선택지 끝에 섞인 ‘확인 사항’ 안내문
NOTICE_RE = re.compile(r'^[*※]?\s*확인\s*사항|^답안지|기입\s*\(표기\)|과목인지\s*확인|확인하시오|^하시오\.?\s*$')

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

def join_lines(text, matcher, prefer_para=True):
    lines = str(text or '').split('\n')
    paras = []
    cur = None
    prev_flag = False
    for raw in lines:
        s = raw.strip()
        if not s:
            if cur is not None:
                paras.append(cur); cur = None
            continue
        flag = matcher.flag(s)
        newpara = False
        if cur is None:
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
    out = re.sub(r'(^|\n)보\s*기(\n|$)', lambda m: m.group(1) + '< 보 기 >' + m.group(2), out)
    out = re.sub(r'(?<=[가-힣\)\]])([◦•])', r'\n\1', out)
    return out

def clean_expl(raw):
    """해설지에 섞여 들어온 다음 지문 머리글·정답표·페이지 머리말/번호 줄을 걸러 낸다."""
    out = []
    for ln in str(raw or '').split('\n'):
        s = ln.strip()
        if s and SPILL_RE.match(s):
            break
        if s and ART_RE.search(s):
            continue
        out.append(ln)
    return '\n'.join(out)

def strip_notice(raw):
    """선택지 끝에 따라붙은 ‘* 확인 사항 …’ 안내문을 잘라 낸다."""
    out = []
    for ln in str(raw or '').split('\n'):
        s = ln.strip()
        if s and NOTICE_RE.search(s):
            break
        out.append(ln)
    return '\n'.join(out).rstrip()

def exam_meta(sess, d):
    m = re.match(r'^(\d{4})_고3_(.+)_(화법과작문|언어와매체)$', sess)
    year = int(m.group(1)); mon = m.group(2); subj = m.group(3)
    mm = re.match(r'^(\d{1,2})월', mon)
    month = int(mm.group(1))
    examName = mon.replace('_', ' ')
    elective = SUBJECT[subj]
    code = SUBJ_CODE[subj]
    eid = 'g3-%d-%02d-%s' % (year, month, code)
    return {
        'id': eid, 'grade': 3, 'year': year, 'monthNo': month, 'month': '%d월' % month,
        'examName': examName, 'label': examName, 'elective': elective,
        'title': '%d학년도 고3 %s %s' % (year, examName, elective),
        'sourceLabel': d.get('sourceLabel', ''), 'examId': d.get('examId', ''),
    }

def fig_path(meta, no):
    return 'assets/mock/kor/%s_%02d.webp' % (meta['id'].replace('g3-', 'g3_'), no)


def render_fig(doc, spec, Image, scale=2.2, pad=16):
    """FIG 값 — (쪽, [x0,y0,x1,y1]) 한 장, 또는 ('v'|'h', [하위 값…]) 로 조각을 이어 붙인 한 장.
       (문제지 두 단에 걸친 (나) 대화처럼 여러 조각을 한 그림으로 묶을 때 · 2026 09월)"""
    if isinstance(spec[0], str):
        lay, parts = spec
        imgs = [render_fig(doc, p, Image, scale, pad) for p in parts]
        if lay == 'h':
            w = sum(i.width for i in imgs) + pad * (len(imgs) - 1); h = max(i.height for i in imgs)
            c = Image.new('RGB', (w, h), (255, 255, 255)); x = 0
            for i in imgs:
                c.paste(i, (x, 0)); x += i.width + pad
            return c
        w = max(i.width for i in imgs); h = sum(i.height for i in imgs) + pad * (len(imgs) - 1)
        c = Image.new('RGB', (w, h), (255, 255, 255)); y = 0
        for i in imgs:
            c.paste(i, ((w - i.width) // 2, y)); y += i.height + pad
        return c
    pn, rc = spec
    pg = doc[pn - 1]
    pix = pg.get_pixmap(matrix=fitz.Matrix(scale, scale), clip=fitz.Rect(*rc))
    return Image.frombytes('RGB', (pix.width, pix.height), pix.samples)

def build():
    sessions = sorted(os.listdir(SRC))
    exams = []
    os.makedirs(COMPACT, exist_ok=True)
    os.makedirs(FIX_FIG, exist_ok=True)
    from PIL import Image
    for sess in sessions:
        d0 = os.path.join(SRC, sess)
        fs = glob.glob(os.path.join(d0, '*_쌍둥이.json'))
        if not fs:
            continue
        d = json.load(open(fs[0], encoding='utf-8'))
        pdfp = os.path.join(d0, '01_문제지.pdf')
        matcher = LineMatcher([pdfp, os.path.join(d0, '02_해설지.pdf')])
        meta = exam_meta(sess, d)
        eid = meta['id']

        passages = []
        for p in d.get('passages', []):
            txt = join_lines(p.get('text', ''), matcher)
            passages.append({'id': p['id'], 'qs': p.get('questions', []), 'header': p.get('header', ''), 'text': txt, 'area': p.get('area', '')})

        doc = fitz.open(pdfp) if os.path.exists(pdfp) else None
        qs = []
        for q in d['questions']:
            no = q['no']
            def tw(t):
                if not t:
                    return None
                a = t.get('answer')
                ai = CIRC.index(a) + 1 if a in CIRC else (a if isinstance(a, int) else None)
                return {'q': join_lines(strip_notice(t.get('q', '')), matcher),
                        'choices': [join_lines(strip_notice(c), matcher, False) for c in (t.get('choices') or [])],
                        'answer': ai,
                        'sol': join_lines(clean_expl(t.get('sol', '')), matcher),
                        'check': join_lines(clean_expl(t.get('check', '')), matcher)}
            lec = q.get('lecture') or {}
            qtext = FIX_Q.get((eid, no)) or join_lines(q.get('q', ''), matcher)
            choices = FIX_CHOICES.get((eid, no)) or [join_lines(strip_notice(c), matcher) for c in (q.get('choices') or [])]
            ans = q.get('answerChoiceNo')
            if not ans and q.get('answer') in CIRC:
                ans = CIRC.index(q['answer']) + 1
            item = {
                'no': no, 'area': q.get('area', ''), 'points': q.get('points', 2),
                'wr': q.get('wrongRate'),
                'pids': q.get('passageIds', []),
                'q': qtext, 'choices': choices, 'answer': ans,
                'intent': q.get('intent', ''),
                'sol': join_lines(clean_expl(q.get('solution', '')), matcher),
                'wx': join_lines(clean_expl(q.get('wrongExplain', '')), matcher),
                't1': tw(q.get('twin1')), 't2': tw(q.get('twin2')),
                'lec': {'sec': lec.get('startSec'), 'label': lec.get('label', ''), 'part': lec.get('part', ''),
                        'mp4': lec.get('mp4_500k') or lec.get('mp4_1m4') or '', 'mp3': lec.get('mp3_128k', '')} if lec else None,
            }
            if (eid, no) in FIG:
                item['qimg'] = fig_path(meta, no)
                if doc is not None:
                    img = render_fig(doc, FIG[(eid, no)], Image)
                    fp = os.path.join(APP, item['qimg'])
                    img.save(fp, 'WEBP', quality=86, method=4)
                    print('  crop', item['qimg'], img.size, os.path.getsize(fp) // 1024, 'KB')
            qs.append(item)

        areas = {}
        for q in qs:
            areas[q['area']] = areas.get(q['area'], 0) + 1
        exam = dict(meta)
        exam.update({'count': len(qs), 'areas': areas, 'passages': passages, 'questions': qs})
        exams.append(exam)
        json.dump(exam, open(os.path.join(COMPACT, eid + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(meta['title'], len(qs), 'questions', len(passages), 'passages')

    exams.sort(key=lambda e: (-e['year'], -e['monthNo'], 0 if e['elective'] == '화법과 작문' else 1))
    out = '/* 자동 생성 파일 — tools/build_mock_kor_g3.py · 고3 국어 모의고사 10회차(2026 03~09월 · 450문항 · 쌍둥이 900문항)\n   화법과 작문 / 언어와 매체 선택과목별 회차 · 쌍둥이 JSON + 문제지·해설지 PDF(줄바꿈 공백 복원) + 그림 문항 WebP · 조성호 검수 · 2026-12-19 탑재 */\n'
    out += 'window.KOR_MOCKS_G3 = ' + json.dumps(exams, ensure_ascii=False, separators=(',', ':')) + ';\n'
    open(OUT, 'w', encoding='utf-8').write(out)
    print('wrote', OUT, os.path.getsize(OUT), 'bytes')

if __name__ == '__main__':
    build()

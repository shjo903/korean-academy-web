# -*- coding: utf-8 -*-
"""과학사회끝판왕(과학·사회·역사) 앱 홈 화면 아이콘 생성 (PIL).

코카(접힌 귀 고양이) 얼굴을 원형으로 넣고, 과목 색(과학 파랑 · 사회 초록 · 역사 주황)을
세 줄 띠로 둘러 '탐구' 앱임을 한눈에 보이게 한다.
실행: python3 work/tamsa-academy-web/tools/make_icons.py
"""
import os

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
OUT = os.path.join(APP, "assets")
SRC = os.path.join(OUT, "mascot-coka.png")


def gradient(size, c1, c2):
    img = Image.new("RGB", (size, size), c1)
    d = ImageDraw.Draw(img)
    for i in range(size):
        t = i / max(1, size - 1)
        d.line([(0, i), (size, i)], fill=(
            int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t)))
    return img


def rounded_mask(size, radius):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return m


def circle_photo(size, box):
    """고양이 얼굴을 정사각으로 잘라 원형 마스크와 함께 돌려준다."""
    src = Image.open(SRC).convert("RGB")
    w, h = src.size
    side = min(w, h)
    left = (w - side) // 2
    top = int((h - side) * 0.18)          # 얼굴이 위쪽에 있어 조금 위를 기준으로 자른다
    crop = src.crop((left, top, left + side, top + side)).resize((box, box), Image.LANCZOS)
    mask = Image.new("L", (box, box), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, box - 1, box - 1], fill=255)
    return crop, mask


def make_icon(size, path, rounded=True):
    bg = gradient(size, (18, 42, 74), (13, 118, 110))
    mask = rounded_mask(size, int(size * 0.22)) if rounded else Image.new("L", (size, size), 255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(bg.convert('RGBA'), (0, 0), mask)

    d = ImageDraw.Draw(out)
    # 과목 삼색 띠 (과학·사회·역사)
    band = max(2, int(size * 0.035))
    colors = [(96, 165, 250), (52, 211, 153), (251, 191, 36)]
    for i, c in enumerate(colors):
        d.rectangle([0, size - band * (3 - i) - int(size * 0.02), size, size - band * (2 - i) - int(size * 0.02)],
                    fill=c + (255,))

    box = int(size * 0.66)
    photo, pmask = circle_photo(box, box)
    ring = int(size * 0.028)
    cx = cy = size // 2
    half = box // 2
    d.ellipse([cx - half - ring, cy - half - ring, cx + half + ring - 1, cy + half + ring - 1],
              fill=(255, 255, 255, 255))
    out.paste(photo, (cx - half, cy - half), pmask)

    # 부드러운 아래 그림자
    shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse(
        [cx - half, cy + half - int(size * 0.05), cx + half, cy + half + int(size * 0.04)],
        fill=(0, 0, 0, 70))
    shadow = shadow.filter(ImageFilter.GaussianBlur(max(2, size // 90)))
    out = Image.alpha_composite(out, shadow)
    out.save(path)
    print("wrote", path, size)


if __name__ == "__main__":
    make_icon(192, os.path.join(OUT, "icon-192.png"))
    make_icon(512, os.path.join(OUT, "icon-512.png"))
    make_icon(180, os.path.join(OUT, "apple-touch-icon.png"))
    make_icon(64, os.path.join(OUT, "favicon-64.png"))
    make_icon(512, os.path.join(OUT, "icon-maskable.png"), rounded=False)

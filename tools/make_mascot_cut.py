# -*- coding: utf-8 -*-
"""코카 얼굴 누끼(투명 PNG) 생성 (PIL).

`assets/mascot-coka.png`(흰 배경 정사각)에서 흰 배경만 지워, 풍선 게임의 하늘 위에
아이콘과 똑같은 얼굴을 그대로 올릴 수 있게 만든다.

- 흰 배경은 네 모서리에서 플러드필로 지운다(눈 흰자처럼 얼굴 안쪽 흰색은 남는다).
- 테두리의 회색 빛 번짐은 알파를 1px 정도 침식·페더해 없앤다.
- 얼굴 영역만 남기고 잘라 `assets/mascot-coka-cut.png`로 저장한다.

실행: python3 work/tamsa-academy-web/tools/make_mascot_cut.py
"""
import os

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
OUT = os.path.join(APP, "assets")
SRC = os.path.join(OUT, "mascot-coka.png")
DST = os.path.join(OUT, "mascot-coka-cut.png")
WIDTH = 480                       # 저장 폭(px) — 화면에서는 60~200px로 쓴다
MARGIN = 0.02                     # 얼굴 둘레 여백


def cutout():
    src = Image.open(SRC).convert("RGB")
    w, h = src.size
    # 흰 배경(테두리에서 이어진 흰색)을 표식 색으로 칠해 지도로 쓴다
    bg = src.copy()
    key = (255, 0, 255)
    for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1)]:
        ImageDraw.floodfill(bg, seed, key, thresh=26)
    alpha = Image.new("L", (w, h), 255)
    px = bg.load()
    ap = alpha.load()
    for y in range(h):
        for x in range(w):
            if px[x, y] == key:
                ap[x, y] = 0
    # 테두리 회색 번짐 제거 — 1px 침식 후 살짝 부드럽게
    alpha = alpha.filter(ImageFilter.MinFilter(3))
    alpha = alpha.filter(ImageFilter.GaussianBlur(0.6))
    rgba = src.convert("RGBA")
    rgba.putalpha(alpha)
    box = alpha.point(lambda v: 255 if v > 8 else 0).getbbox()
    if box:
        pad = int(min(w, h) * MARGIN)
        box = (max(0, box[0] - pad), max(0, box[1] - pad), min(w, box[2] + pad), min(h, box[3] + pad))
        rgba = rgba.crop(box)
    return rgba


def main():
    img = cutout()
    w, h = img.size
    img = img.resize((WIDTH, round(h * WIDTH / w)), Image.LANCZOS)
    img.save(DST, optimize=True)
    print("wrote", DST, img.size)


if __name__ == "__main__":
    main()

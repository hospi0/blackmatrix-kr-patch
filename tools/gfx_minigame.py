# -*- coding: utf-8 -*-
r"""미니게임 시작 안내 «START：開始 / Ⓩ：説明» (2026-12-15 하스피 스샷·스테이트 시작설명_1215)
  MINIGAME.DAT(CMP 묶음, 압축 없음) 안 4비트 그림 32×16 — 미니게임 4개에 사본 4벌(모두 같은 바이트). 색 = 1 검은 테두리 · 2 흰 글자(3~6 회색 음영)
  python tools/gfx_minigame.py → 미리보기 work/check/그림미리보기_미니게임시작.png · apply(files) 는 build.py 에서"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import gfx_sprite as GS
from PIL import Image
DISC = os.path.join(ROOT, 'work', 'disc1')
JOBS = [((0xad8, 0x2aa60, 0x55240, 0x74b40), 32, 16, '시작'), ((0xbd8, 0x2abe0, 0x553c0, 0x74c40), 32, 16, '설명')]


def make(d, o, w, h, text):
    px = GS.W4(d, o, w, h)
    for font in ('Galmuri11', 'Galmuri9'):
        r = GS.render(px, text, {}, font)
        if r is not None: return px, r
    raise SystemExit('⛔ %s 안 들어감' % text)


def apply(files):
    d = files['MINIGAME.DAT']; n = 0
    for offs, w, h, text in JOBS:
        first = bytes(d[offs[0]:offs[0] + w * h // 2])
        for o in offs:
            assert bytes(d[o:o + w * h // 2]) == first, ('사본 다름', hex(o))
            _, r = make(d, o, w, h, text); d[o:o + w * h // 2] = GS.pack4(r); n += 1
    return n


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    d = bytearray(open(os.path.join(DISC, 'MINIGAME.DAT'), 'rb').read())
    pal = {0: (0, 0, 0), 1: (8, 8, 8), 2: (230, 230, 230), 3: (180, 180, 180), 4: (140, 140, 140), 5: (100, 100, 100), 6: (66, 66, 66)}
    S = 8; tiles = []
    for offs, w, h, text in JOBS:
        px, r = make(d, offs[0], w, h, text)
        for a in (px, r):
            im = Image.new('RGB', (w, h))
            for y in range(h):
                for x in range(w): im.putpixel((x, y), pal.get(int(a[y, x]), (255, 0, 255)))
            tiles.append(im.resize((w * S, h * S), Image.NEAREST))
    sh = Image.new('RGB', (sum(t.width for t in tiles) + 30 * len(tiles), 16 * S), (40, 40, 80)); x = 0
    for t in tiles: sh.paste(t, (x, 0)); x += t.width + 30
    p = os.path.join(ROOT, 'work', 'check', '그림미리보기_미니게임시작.png'); sh.save(p); print('→', p)


if __name__ == '__main__':
    main()

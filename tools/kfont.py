# -*- coding: utf-8 -*-
r"""한글 글자 → 대사 폰트 칸(12행 × u16 BE, 왼쪽 12비트, 1비트) (2026-12-14)
  갈무리11(BDF 그대로, TTF 래스터 금지) · 칸 위쪽 정렬(원본 가나 잉크 범위에 맞춤 — 미리보기로 확인)
  python tools/kfont.py 글자들 → work/font/미리보기_한글.png (원본 글자와 나란히 4배)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import bdf
FONT = 'Galmuri11'; TOP = 0


def rows(ch):
    b = bdf.bitmap(FONT, ch, cell_w=16, cell_h=12, top=TOP)
    if b is None: raise SystemExit('⛔ 글꼴에 없는 글자 %r' % ch)
    return b                                        # 16비트, MSB = 왼쪽


def glyph_bytes(ch):
    return b''.join(r.to_bytes(2, 'big') for r in rows(ch))


if __name__ == '__main__':
    from PIL import Image, ImageDraw
    import ocrmap
    s = sys.argv[1] if len(sys.argv) > 1 else '매일쓰다보니점좋은물건'
    G = ocrmap.glyphs(400)
    ref = [G[i] for i in (113, 131, 137, 208, 304, 305)]          # い て の ア 哀 愛
    S = 6; cells = [r for r in ref] + [None] + [[[(rw >> (15 - x)) & 1 for x in range(16)] for rw in rows(c)] for c in s]
    im = Image.new('L', (len(cells) * 17 * S, 14 * S), 40); d = ImageDraw.Draw(im)
    for k, g in enumerate(cells):
        if g is None: continue
        for y in range(12):
            for x in range(16):
                if g[y][x]: d.rectangle((k * 17 * S + x * S, S + y * S, k * 17 * S + x * S + S - 1, S + y * S + S - 1), fill=255)
    im.save(os.path.join(ROOT, 'work', 'font', '미리보기_한글.png')); print('ok')

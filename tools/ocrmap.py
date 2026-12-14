# -*- coding: utf-8 -*-
r"""SYSTEM.DAT 0x2E000 폰트(12행×16, 1비트, 24 B/글자) 칸 → 문자 표 (2026-12-14, 데빌 서머너 ocrmap.py 에서)
  JIS 전각 문자를 MS 고딕·메이리오·유고딕으로 그려 모양 대조 → 칸마다 상위 후보.
  python tools/ocrmap.py → work/font/match.npz (점수 상위 K)"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
BASE = 0x2E000; N = 1800


def glyphs(n=N):
    d = open(os.path.join(ROOT, 'work', 'disc1', 'SYSTEM.DAT'), 'rb').read()
    g = np.zeros((n, 12, 16), np.uint8)
    for c in range(n):
        for y in range(12):
            o = BASE + c * 24 + y * 2; w = d[o] << 8 | d[o + 1]
            for x in range(16): g[c, y, x] = w >> (15 - x) & 1
    return g


def candidates():
    chars = []
    for hi in list(range(0x81, 0x85)) + list(range(0x88, 0xA0)) + list(range(0xE0, 0xEB)):
        for lo in range(0x40, 0xFD):
            if lo == 0x7F: continue
            try: chars.append(bytes([hi, lo]).decode('cp932'))
            except UnicodeDecodeError: pass
    return chars


def norm(img, size=14):
    ys, xs = np.nonzero(img)
    if len(ys) == 0: return np.zeros(size * size, np.float32), 1.0
    crop = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32) * 255
    h, w = crop.shape
    v = np.asarray(Image.fromarray(crop.astype(np.uint8)).resize((size, size), Image.BILINEAR), np.float32).reshape(-1)
    v -= v.mean(); v /= (np.linalg.norm(v) + 1e-6)
    return v, (w + 1) / (h + 1)


def main(K=8):
    raw = glyphs()
    G, GA = zip(*[norm(raw[i]) for i in range(N)]); G = np.stack(G); GA = np.array(GA)
    chars = candidates()
    S = None
    for path in (r'C:\Windows\Fonts\msgothic.ttc', r'C:\Windows\Fonts\meiryo.ttc', r'C:\Windows\Fonts\YuGothM.ttc'):
        F = ImageFont.truetype(path, 32); R = []; RA = []
        for ch in chars:
            im = Image.new('L', (44, 44)); ImageDraw.Draw(im).text((4, 2), ch, font=F, fill=255)
            v, ar = norm(np.array(im) / 255.0); R.append(v); RA.append(ar)
        R = np.stack(R); RA = np.array(RA)
        s1 = G @ R.T - 0.3 * np.abs(np.log(GA[:, None] / RA[None, :]))
        S = s1 if S is None else np.maximum(S, s1)
    top = np.argsort(-S, axis=1)[:, :K]
    np.savez(os.path.join(ROOT, 'work', 'font', 'match.npz'), top=top, sc=np.take_along_axis(S, top, 1),
             chars=np.array(chars), S=S.astype(np.float16), blank=~raw.reshape(N, -1).any(1))
    print('ok')


if __name__ == '__main__':
    main()

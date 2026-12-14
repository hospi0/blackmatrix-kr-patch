# -*- coding: utf-8 -*-
r"""메뉴·시스템 문구 미리보기 (2026-12-14 밤) — work/build 의 글꼴(SYSTEM.DAT)로 menu_ko.tsv 각 줄을 실제 워드 그대로 그림
  한 칸 13px · 원문(왼쪽, 원본 디스크) / 한글(오른쪽, work/build) 나란히 · BSD 는 16칸 줄로 접음
  python tools/preview_menu.py → work/check/미리보기_메뉴.png (3배)"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import menu_text as M
from PIL import Image, ImageDraw
B = os.path.join(ROOT, 'work', 'build'); CW = 13; LH = 14; S = 3


def glyph(dr, sd, w, x, y, col):
    if w in (0, 0x20) or w >= 2048: return
    for r in range(12):
        bits = struct.unpack_from('>H', sd, 0x2E000 + w * 24 + r * 2)[0]
        for c in range(12):
            if bits >> (15 - c) & 1: dr.rectangle([(x + c) * S, (y + r) * S, (x + c + 1) * S - 1, (y + r + 1) * S - 1], fill=col)


def lines_of(ws, kind, cap):
    if kind == 'bsd': return [ws[i:i + M.BSD_W] for i in range(0, len(ws), M.BSD_W)]
    if kind == 'items': return [ws[i:i + cap] for i in range(0, len(ws), cap)]
    return [ws]


def main():
    org = {f: open(os.path.join(M.DISC, f), 'rb').read() for f in ('1ST.BIN', 'SYSTEM.DAT', 'CHAR.DAT')}
    new = {f: open(os.path.join(B, f), 'rb').read() for f in ('1ST.BIN', 'SYSTEM.DAT', 'CHAR.DAT')}
    R = M.load(); jobs = []
    for sid, f, o, kind, cap in M.specs():
        if sid.startswith('S_') and ('場所' in R[sid][5] or '第' in R[sid][5]) and sid not in ('S_8082C', 'S_80800', 'S_809E4'): continue
        a = lines_of(M.words_of(org[f], o, kind, cap), kind, cap); b = lines_of(M.words_of(new[f], o, kind, cap), kind, cap)
        jobs.append((sid, a, b))
    COLW = 18 * CW; GAP = 70
    H = sum(max(len(a), len(b)) * LH + 6 for _, a, b in jobs) + 10
    im = Image.new('RGB', ((GAP + 2 * COLW + 10) * S, H * S), (16, 16, 28)); dr = ImageDraw.Draw(im)
    sdo, sdn = org['SYSTEM.DAT'], new['SYSTEM.DAT']; y = 5
    for sid, a, b in jobs:
        dr.text((4 * S, y * S), sid, fill=(150, 150, 150))
        for side, (L, sd) in enumerate(((a, sdo), (b, sdn))):
            x0 = GAP + side * (COLW + 10)
            dr.rectangle([x0 * S - 2, y * S - 2, (x0 + COLW - 13 + (13 if len(L[0]) > 16 else 0)) * S, (y + len(L) * LH) * S], outline=(90, 60, 20))
            for li, ln in enumerate(L):
                for k, w in enumerate(ln): glyph(dr, sd, w, x0 + k * CW, y + li * LH, (235, 235, 235))
        y += max(len(a), len(b)) * LH + 6
    out = os.path.join(ROOT, 'work', 'check', '미리보기_메뉴.png'); im.save(out); print('→', out, im.size)


if __name__ == '__main__':
    main()

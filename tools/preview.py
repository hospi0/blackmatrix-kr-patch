# -*- coding: utf-8 -*-
r"""빌드 결과 미리보기 (2026-12-14) — work/build 의 SYSTEM.DAT 글꼴 + SCENARIO.DAT 메시지를 대사 창처럼(17칸 × 13px, 12px 글자) 그림
  python tools/preview.py [항목 번호…] → work/check/미리보기_대사_<항목>.png (4배)"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import psi
from PIL import Image, ImageDraw
B = os.path.join(ROOT, 'work', 'build')


def main():
    sd = open(os.path.join(B, 'SYSTEM.DAT'), 'rb').read(); sc = open(os.path.join(B, 'SCENARIO.DAT'), 'rb').read()
    E = {ei: blk for ei, blk, b in psi.entries(sc)}
    for ei in map(int, sys.argv[1:] or ['6']):
        blk = E[ei]; L, _, _ = psi.disasm(blk); msgs = [(r[3]['t'], r[2]) for r in L if r[0] == 'msg'][:12]
        S = 3; W, H = 17 * 13 + 8, 4 * 14 + 8
        im = Image.new('RGB', (W * S * 2, ((len(msgs) + 1) // 2) * (H + 4) * S), (20, 20, 40)); dr = ImageDraw.Draw(im)
        for k, (a, b) in enumerate(msgs):
            ox, oy = (k % 2) * W * S, (k // 2) * (H + 4) * S
            dr.rectangle([ox, oy, ox + W * S - 6, oy + H * S], outline=(180, 120, 40))
            x = y = 0
            for o in range(a, b, 2):
                w = blk[o] << 8 | blk[o + 1]
                if w == 0xF000: x = 0; y += 1; continue
                if w >= 0xF100: w = 304      # 이름 변수 자리 표시
                if w != 0x20 and w < 2048:
                    for r in range(12):
                        bits = struct.unpack_from('>H', sd, 0x2E000 + w * 24 + r * 2)[0]
                        for c in range(12):
                            if bits >> (15 - c) & 1:
                                px, py = ox + (4 + x * 13 + c) * S, oy + (4 + y * 14 + r) * S
                                dr.rectangle([px, py, px + S - 1, py + S - 1], fill=(230, 230, 230))
                x += 1
        out = os.path.join(ROOT, 'work', 'check', '미리보기_대사_%d.png' % ei); im.save(out); print(out)


if __name__ == '__main__':
    main()

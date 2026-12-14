# -*- coding: utf-8 -*-
r"""SCL4 그림 묶음(새턴 Black/Matrix) 읽기 (2026-12-14)
  머리 0x20(«SCL4» … +0x1C u16 색 수 nc) · 0x20 팔레트 nc 색(RGB15, 16색씩 여러 벌 가능) · 0x20+2nc u16 그림 수 N · 그 +4 부터 N × [u32 위치 · u16 VDP1 크기(w/8<<8|h) · u16 0] · 끝 8바이트 0
  화소 = 0x44 + N*8 + 8 + 위치, 4bpp(왼쪽 화소 = 위 니블) — EVENT.DAT 料理(0x57894 = 항목 2 ANP 조각 0xB648, 위치 0x30C0, 40×24)로 확인
  python tools/scl4.py <파일> → 파일 안 SCL4 전부의 (자리, 그림 수) 목록"""
import struct, sys


def parse(d, c):
    if d[c:c + 4] != b'SCL4': return None
    nc = struct.unpack_from('>H', d, c + 0x1C)[0]            # 색 수(16·32 …) — 팔레트 여러 벌(SYSTEM.DAT 저장 머리 그림 = 32)
    if nc not in (16, 32, 48, 64, 128, 256): return None
    t = c + 0x20 + nc * 2
    n = struct.unpack_from('>H', d, t)[0]
    if not 0 < n < 4096: return None
    pal = struct.unpack_from('>%dH' % nc, d, c + 0x20)
    base = t + 4 + n * 8 + 8; out = []
    for k in range(n):
        o, sz, z = struct.unpack_from('>IHH', d, t + 4 + 8 * k)
        w, h = (sz >> 8) * 8, sz & 0xFF
        out.append((base + o, w, h))
    return pal, out


def find_all(d):
    i = d.find(b'SCL4'); res = []
    while i >= 0:
        p = parse(d, i)
        if p: res.append((i, p))
        i = d.find(b'SCL4', i + 4)
    return res


def image(d, off, w, h, pal):
    from PIL import Image
    im = Image.new('RGBA', (w, h))
    for y in range(h):
        for x in range(w):
            b = d[off + (y * w + x) // 2]; v = b >> 4 if x % 2 == 0 else b & 15
            c = pal[v]
            im.putpixel((x, y), (0, 0, 0, 0) if v == 0 else ((c & 31) << 3, ((c >> 5) & 31) << 3, ((c >> 10) & 31) << 3, 255))
    return im


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    for c, (pal, ims) in find_all(d): print('%08X %d' % (c, len(ims)))

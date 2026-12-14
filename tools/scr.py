# -*- coding: utf-8 -*-
r"""«SEGA SATURN SCR» 화면 그림(MAP.DAT 항목) 읽기 (2026-12-14, 검은 화면 문구 それから三日後 = MAP.DAT 항목 692)
  머리 0x20 부터 16 B 구역 표 [u32 위치 · u32 크기 · 8 B] — 구역 0 = 맵(+0x10, 64×64 u16, 칸 번호 = w&0xFFF) · 1 = 칸 화소(+0x10, 256색 8×8 = 64 B)
  · 2 = 팔레트(+0x10, RGB15 256) · 3 = 기타. 파일 맵 칸 번호 0 = 칸 구역 첫 칸(게임이 +0x100 해서 VDP2 VRAM 0x62000 에 올림), 칸 번호 단위 0x20 B(256색 칸 = 2 단위)
  python tools/scr.py <MAP.DAT> <항목 번호…> → work/check/scr_<번호>.png"""
import struct, sys
import numpy as np


def entries(m):
    n = struct.unpack_from('>H', m, 8)[0]
    return [(struct.unpack_from('>H', m, 16 + 4 * k)[0] * 0x800, struct.unpack_from('>H', m, 18 + 4 * k)[0] * 0x800) for k in range(n)]


def sections(m, s):
    out = []
    for k in range(8):
        o, l = struct.unpack_from('>II', m, s + 0x20 + 16 * k)
        if not o: break
        out.append((s + o, l))
    return out


def render(m, s, idx=False):
    from PIL import Image
    sec = sections(m, s)
    mp = np.array(struct.unpack_from('>4096H', m, sec[0][0] + 0x10)).reshape(64, 64) & 0xFFF
    cells = m[sec[1][0] + 0x10:sec[1][0] + sec[1][1]]
    pal = np.array(struct.unpack_from('>256H', m, sec[2][0] + 0x10))
    out = np.zeros((512, 512), int)
    for cy in range(64):
        for cx in range(64):
            a = mp[cy, cx] * 0x20                                   # 파일 맵 칸 번호는 0부터(VRAM 에 올릴 때 +0x100)
            if 0 <= a and a + 64 <= len(cells): out[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8] = np.frombuffer(cells[a:a + 64], np.uint8).reshape(8, 8)
    if idx:                                                   # 팔레트가 검게 든 문구 화면(밝기 연출) — 색 번호를 밝기로
        g = out.clip(0, 255).astype(np.uint8); return Image.fromarray(np.stack([g, g, g], -1)), mp
    e = pal[out]
    rgb = np.stack([(e & 31) << 3, ((e >> 5) & 31) << 3, ((e >> 10) & 31) << 3], -1).astype(np.uint8)
    return Image.fromarray(rgb), mp


if __name__ == '__main__':
    m = open(sys.argv[1], 'rb').read(); E = entries(m)
    for k in map(int, sys.argv[2:]):
        im, mp = render(m, E[k][0]); im.crop((0, 0, 352, 240)).save('work/check/scr_%d.png' % k)

# -*- coding: utf-8 -*-
r"""동영상 AVI 꺼내기 (2026-12-14 밤) — 트랙 2(MODE2/2352, Form1 2048 B) · 디렉터리 LBA = 트랙 1 섹터 수(148,725) + 트랙 2 안 섹터
  python tools/get_movies.py → work/movie/<이름>.AVI"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import iso
T2 = iso.ROMS[1].replace('(Track 1)', '(Track 2)')
T1SEC = os.path.getsize(iso.ROMS[1]) // 2352


def read(lba, size):
    f = open(T2, 'rb'); n = (size + 2047) // 2048; f.seek((lba - T1SEC) * 2352); raw = f.read(n * 2352)
    out = b''.join(raw[k * 2352 + 24:k * 2352 + 24 + 2048] for k in range(n))
    assert raw[15] == 2 and raw[18] & 0x20 == 0, '형식 확인(MODE2 Form1)'
    return out[:size]


def avis():
    return [(p.strip('/'), l, s) for p, l, s in iso.Disc(1).files if p.upper().endswith('.AVI')]


if __name__ == '__main__':
    os.makedirs(os.path.join(ROOT, 'work', 'movie'), exist_ok=True)
    for nm, l, s in avis():
        d = read(l, s); assert d[:4] == b'RIFF' and d[8:12] == b'AVI ', nm
        open(os.path.join(ROOT, 'work', 'movie', nm), 'wb').write(d); print(nm, l, s)

# -*- coding: utf-8 -*-
r"""트랙 1 만들기 (2026-12-14) — work/build/ 의 파일을 원본 트랙 1 «사본»에 제자리로 쓰고 EDC/ECC 다시 계산
  원본(D:, iso.ROMS[1])은 읽기만 · 결과 work/out/build/Black-Matrix (Japan) (Rerelease) (Track 1).bin · F: 설치는 따로(허락 후, 원래 폴더 트랙 덮어쓰기)
  크기가 원본보다 크면 멈춤(트랙 끝 재배치는 아직 — 지금 SCENARIO 는 −4 섹터라 제자리로 됨), 작으면 남는 섹터를 0 으로
  검산: 새 트랙에서 파일을 다시 읽어 work/build 와 바이트 비교
  python tools/disc.py"""
import os, sys, shutil, hashlib, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import iso, track2
from cdrom_ecc import recalc_sector
FILES = ('SYSTEM.DAT', 'SCENARIO.DAT', 'PARAMETA.DAT', '1ST.BIN', 'CHAR.DAT', 'EVENT.DAT', 'MAP.DAT', 'GRAPHIC.DAT', 'MINIGAME.DAT')
OUT = os.path.join(ROOT, 'work', 'out', 'build')


def make(build_dir=os.path.join(ROOT, 'work', 'build')):
    sys.stdout.reconfigure(encoding='utf-8')
    D = iso.Disc(1); os.makedirs(OUT, exist_ok=True)
    src = iso.ROMS[1]; dst = os.path.join(OUT, os.path.basename(src)); shutil.copyfile(src, dst)
    with open(dst, 'r+b') as f:
        for name in FILES:
            data = open(os.path.join(build_dir, name), 'rb').read()
            p, lba, size = next(x for x in D.files if x[0].lstrip('/').upper() == name)
            nsec = (size + 2047) // 2048
            if len(data) > nsec * 2048: raise SystemExit('⛔ %s %d B > 자리 %d B (재배치 필요)' % (name, len(data), nsec * 2048))
            data = data.ljust(size, b'\0')
            for k in range(nsec):
                f.seek((lba + k) * 2352); raw = bytearray(f.read(2352))
                raw[16:2064] = data[k * 2048:(k + 1) * 2048].ljust(2048, b'\0')
                f.seek((lba + k) * 2352); f.write(recalc_sector(bytes(raw)))
            print('  %-13s LBA %6d %8d B (자리 %d)' % (name, lba, len(data), size))
        # 트랙 2(동영상) 다시 깔기 → 디렉터리 기록(LBA·크기, LE/BE) 고침
        t2 = os.path.join(OUT, os.path.basename(src).replace('(Track 1)', '(Track 2)'))
        table = track2.make(t2)
        for nm, (lba, size) in table.items():
            sl, so = D.record(nm)
            f.seek(sl * 2352); raw = bytearray(f.read(2352)); i = 16 + so
            struct.pack_into('<I', raw, i + 2, lba); struct.pack_into('>I', raw, i + 6, lba)
            struct.pack_into('<I', raw, i + 10, size); struct.pack_into('>I', raw, i + 14, size)
            f.seek(sl * 2352); f.write(recalc_sector(bytes(raw)))
    # 검산
    iso.ROMS[1] = dst; N = iso.Disc(1)
    got = {p.strip('/'): (l, s) for p, l, s in N.files if p.upper().endswith('.AVI')}
    assert got == table, '디렉터리 LBA 표 불일치'
    import get_movies as GM
    keep = GM.T2; GM.T2 = t2
    for nm, (lba, size) in table.items():
        a = GM.read(lba, size); p_ = os.path.join(track2.SUB, nm)
        b = open(p_, 'rb').read() if os.path.exists(p_) else None
        assert a[:4] == b'RIFF' and (b is None or a == b), nm
    GM.T2 = keep
    for name in FILES:
        a = N.read(name); b = open(os.path.join(build_dir, name), 'rb').read()
        assert a[:len(b)] == b and not any(a[len(b):]), name
    iso.ROMS[1] = src
    h = hashlib.md5(open(dst, 'rb').read()).hexdigest(); h2 = hashlib.md5(open(t2, 'rb').read()).hexdigest()
    print('트랙 1 →', dst, 'md5', h); print('트랙 2 →', t2, 'md5', h2)
    return dst, h, t2, h2


if __name__ == '__main__':
    make()

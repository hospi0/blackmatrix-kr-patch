# -*- coding: utf-8 -*-
r"""트랙 2(동영상) 다시 깔기 (2026-12-14 밤) — 자막 구운 AVI 는 커지므로 차례대로 다시 붙이고 새 LBA 를 돌려줌
  원본 트랙 2: 앞 225섹터(프리갭) + AVI 20편 빈틈없이(Form1, 서브헤더 00 00 08 00 · 마지막 섹터 88) + 끝 150섹터(0)
  새 트랙 2: 앞 225섹터 그대로 + AVI(work/movsub/<이름>.AVI 있으면 그것, 없으면 원본) 같은 차례 + 끝 150섹터(헤더 MSF 만 새로)
  섹터 머리 MSF = 절대 LBA + 150(BCD) · EDC/ECC = MODE2 Form1(baroque cdecc 규약, numpy 로 한꺼번에)
  디렉터리(트랙 1 ISO) LBA·크기 고침은 tools/disc.py 가 이 표로 함 · 게임은 이름으로 엶(1ST.BIN 에 LBA 상수 없음 확인)
  make(out_path) → {이름: (LBA, 크기)}"""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import get_movies as GM
SUB = os.path.join(ROOT, 'work', 'movsub')
PRE = 225; POST = 150

# ── EDC(CRC32 0xD8018001) · ECC(P/Q, GF(2^8) 0x11D)
_EDC = np.zeros(256, np.uint32)
for i in range(256):
    e = i
    for _ in range(8): e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
    _EDC[i] = e
_F = np.zeros(256, np.uint8); _B = np.zeros(256, np.uint8)
for i in range(256):
    f = ((i << 1) ^ (0x11D if i & 0x80 else 0)) & 0xFF; _F[i] = f; _B[i ^ f] = i


def edc_many(blocks):                                  # blocks: (N, L) uint8 → (N,) uint32
    e = np.zeros(blocks.shape[0], np.uint32)
    for j in range(blocks.shape[1]): e = (e >> np.uint32(8)) ^ _EDC[(e ^ blocks[:, j]) & 0xFF]
    return e


def ecc_many(S):
    """S: (N, 2352) uint8 (헤더 0 으로 둔 상태) — P(86×24)·Q(52×43) 를 제자리 계산"""
    for mc, nc, mm, mi, doff in ((86, 24, 2, 86, 2076), (52, 43, 86, 88, 2248)):
        size = mc * nc
        for major in range(mc):
            index = (major >> 1) * mm + (major & 1); a = np.zeros(S.shape[0], np.uint8); b = np.zeros(S.shape[0], np.uint8)
            for _ in range(nc):
                t = S[:, 12 + index]; index += mi
                if index >= size: index -= size
                a ^= t; b ^= t; a = _F[a]
            a = _B[_F[a] ^ b]
            S[:, doff + major] = a; S[:, doff + major + mc] = a ^ b


def bcd(v): return (v // 10) << 4 | v % 10


def msf(lba):
    a = lba + 150; return bytes([bcd(a // 4500), bcd(a // 75 % 60), bcd(a % 75)])


def form1(data, lba0, last_sub=0x88):
    """data(2048 배수로 채움) → Form1 섹터들"""
    n = len(data) // 2048; S = np.zeros((n, 2352), np.uint8)
    S[:, 1:11] = 0xFF
    S[:, 16:24] = np.frombuffer(bytes([0, 0, 8, 0, 0, 0, 8, 0]), np.uint8)
    S[n - 1, 16:24] = np.frombuffer(bytes([0, 0, last_sub, 0, 0, 0, last_sub, 0]), np.uint8)
    S[:, 24:2072] = np.frombuffer(data, np.uint8).reshape(n, 2048)
    e = edc_many(S[:, 16:2072]); S[:, 2072:2076] = e.view(np.uint8).reshape(n, 4)
    ecc_many(S)                                         # 헤더(12~15)는 아직 0
    for k in range(n): S[k, 12:15] = np.frombuffer(msf(lba0 + k), np.uint8); S[k, 15] = 2
    return S.tobytes()


def make(out_path, log=print):
    src = open(GM.T2, 'rb').read(); T1 = GM.T1SEC
    avis = sorted(GM.avis(), key=lambda x: x[1])
    assert avis[0][1] == T1 + PRE
    out = bytearray(src[:PRE * 2352]); lba = T1 + PRE; table = {}
    for nm, l0, s0 in avis:
        p = os.path.join(SUB, nm); d = open(p, 'rb').read() if os.path.exists(p) else GM.read(l0, s0)
        pad = d + bytes((-len(d)) % 2048)
        out += form1(pad, lba); table[nm] = (lba, len(d)); log('  %-12s LBA %6d %9d B%s' % (nm, lba, len(d), ' (자막)' if os.path.exists(p) else ''))
        lba += len(pad) // 2048
    tail_src = len(src) // 2352 - POST                  # 끝 150섹터: 원본 꼴(서브헤더 0·데이터 0·EDC/ECC 0) + 새 MSF
    for k in range(POST):
        sec = bytearray(src[(tail_src + k) * 2352:(tail_src + k + 1) * 2352]); sec[12:15] = msf(lba + k); out += sec
    open(out_path, 'wb').write(out)
    return table


def selftest():
    """무변경 다시 깔기 = 원본 트랙 2 와 바이트 같음(EDC/ECC 규약 검산)"""
    import tempfile, hashlib
    t = os.path.join(tempfile.gettempdir(), 'bm_t2_selftest.bin')
    keep = SUB; globals()['SUB'] = os.path.join(ROOT, 'work', '_none_')
    try: make(t, log=lambda *a: None)
    finally: globals()['SUB'] = keep
    a = open(t, 'rb').read(); b = open(GM.T2, 'rb').read()
    print('무변경 왕복:', '같음' if a == b else '다름 %d/%d' % (len(a), len(b)))
    if a != b:
        diff = next(i for i in range(min(len(a), len(b))) if a[i] != b[i]); print('  첫 차이', diff, diff // 2352, diff % 2352)
    os.remove(t)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    selftest()

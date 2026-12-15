# -*- coding: utf-8 -*-
r"""전투 카드 글자 밝히기 확장 (2026-12-15 하스피 «가장자리도 같이 떠오르게») — 1ST.BIN 0x0603A1BA(팔레트를 한 목표 색으로 밝히는 공용 함수)의 반복문만 제자리에서 다시 씀
  원래: out = src + (목표 − src) × 비율/255 (칸마다 같은 목표·비율)
  새로: «목표 0x7FFF(흰색) · 시작 칸 ≥ 160(전투 결과 화면 = 160~, 카드 = 192~) · 그 칸 원본 색의 bit15 가 꺼짐» 인 칸만 칸 번호 & 3 으로 가름
        0 = 흰색 쪽 1/4 · 1 = 3/8 · 3 = 1/2 (글자 가장자리) · 2 = 검은색 쪽 9/16 (그림자). 나머지 칸은 원래와 바이트까지 같은 결과
  ★22시 실기 고침: 게임은 16칸씩 따로 밝힘(장 번호 192~207 → 제목 208~223 → 조건 224~255 함께 60·60·180프레임) 뒤 240~255(원문 勝·件)만 현재 색에서 빨강 0x001F 로 60프레임.
    그래서 특별 칸은 결과에도 bit15 를 꺼 둬(현재 색 → 원본 색 복사 뒤에도 구분) 빨강 때는 «흰색이 빨강으로 바뀐 만큼 × 덮임» 만 뺌(그림자는 그대로)
  전투 결과 화면(상태기 0x0600C7C0): 160~191 흰색 120프레임 → 160~175 만 어두운 빨강 0x0C76 → 192·208·224·240 묶음 차례로 흰색
  bit15 는 이 게임 카드 51장 팔레트에서 모두 켜져 있음(꺼진 칸은 우리가 만든 칸뿐) · VDP2 특수 색 계산도 안 씀(SFCCMD=0)
  apply(1ST.BIN bytearray) · python tools/card_fade.py → 흉내기로 원래 함수와 비교"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import sh2asm
BASE = 0x06008400; LOOP, BOTTOM = 0x0603A224, 0x0603A308
LEVEL = {0: 1 / 4, 1: 3 / 8, 3: 1 / 2}; SHADOW = 9 / 16
SRC = """
mov r10,r0
shll r0
add #0x1a,r0
mov.w @(r0,r12),r9
mov.w @(0x18,r12),r0
extu.w r0,r8
exts.w r4,r14
mov.l #0x8000,r3
mov.l r3,@r15
cmp/pz r9
bf norm
mov.w @(0xa,r12),r0
mov #0x50,r1
shll r1
cmp/ge r1,r0
bf norm
mov.l #0x7fff,r1
cmp/eq r1,r8
bt spec
mov #0x1f,r1
cmp/eq r1,r8
bt red
mov.l #0xc76,r1
cmp/eq r1,r8
bf norm
red:
mov r6,r7
spec:
mov #0,r1
mov.l r1,@r15
mov r10,r0
and #3,r0
mov r14,r1
shlr r1
shlr2 r14
cmp/eq #2,r0
bt dark
cmp/eq #0,r0
bt norm
cmp/eq #3,r0
bt half
mov r14,r1
shlr r1
bra norm
add r1,r14
half:
bra norm
mov r1,r14
dark:
tst r7,r7
bt dk1
bra norm
mov #0,r14
dk1:
mov #0,r8
shlr2 r14
add r1,r14
norm:
mov #0,r11
mov #3,r5
comp:
mov r9,r2
and r6,r2
mov r8,r1
and r6,r1
mov r2,r3
tst r7,r7
bt nb
mov r7,r3
nb:
sub r3,r1
mul.l r14,r1
sts macl,r1
mov.l #0x06065a04,r3
jsr @r3
mov r13,r0
add r0,r2
cmp/pz r2
bt pos
mov #0,r2
pos:
cmp/gt r6,r2
bf low
mov r6,r2
low:
shlr2 r9
shlr2 r9
shlr r9
shlr2 r8
shlr2 r8
shlr r8
shlr2 r11
shlr2 r11
shlr r11
shll8 r2
shll2 r2
or r2,r11
dt r5
bf comp
mov.l @r15,r3
or r3,r11
mov #0,r7
mov.l #0x21a,r1
add r12,r1
mov r10,r0
shll r0
add r1,r0
mov.w r11,@r0
add #1,r10
bra end_
nop
.pool
"""


def code():
    for pad in range(120):
        b = sh2asm.assemble(SRC + 'nop\n' * pad + 'end_:\n', LOOP)
        if len(b) == BOTTOM - LOOP and b[-2:] == b'\0\x09': return b          # 마지막이 nop = 꼬리 라벨이 정확히 BOTTOM
        if len(b) > BOTTOM - LOOP: break
    raise SystemExit('⛔ 새 반복문이 자리(%d B)에 안 맞음 %d B' % (BOTTOM - LOOP, len(b)))


def apply(fb):
    o = LOOP - BASE; old = bytes(fb[o:o + BOTTOM - LOOP])
    import hashlib
    assert hashlib.md5(old).hexdigest() == OLD_MD5, '1ST.BIN 밝히기 함수가 원본과 다름'
    fb[o:o + BOTTOM - LOOP] = code(); return BOTTOM - LOOP


OLD_MD5 = '7bd57af8ebe06ce8c1d6a9ce3086ac88'


def simulate(h, struct_bytes, ratio, orig=False):
    """WorkRAMH 사본 h 위에서 0x0603A1BA(비율) 실행 → 구조체(0x060873F0~) 바이트"""
    import sh2sim
    m = sh2sim.Mem(); m.map(0x06000000, h); d = m.regions[0][1]
    if not orig: d[LOOP - 0x06000000:BOTTOM - 0x06000000] = code()
    d[0x873F0:0x873F0 + len(struct_bytes)] = struct_bytes
    c = sh2sim.CPU(m, 0x0603A1BA, {4: ratio}, 0x060FF000); c.pr = 0x06000002
    for k in range(8, 15): c.r[k] = 0x11110000 + k
    c.run(0x06000002, 3000000)
    assert c.r[15] == 0x060FF000 and all(c.r[k] == 0x11110000 + k for k in range(8, 15)), '레지스터 보존'
    return bytes(d)


def main():
    import random
    sys.stdout.reconfigure(encoding='utf-8'); random.seed(1)
    h = open(os.path.join(ROOT, 'work', 'mem', 'card', 'WorkRAMH.bin'), 'rb').read()
    print('새 반복문', len(code()), 'B')
    S0 = bytearray(h[0x873F0:0x8780E])
    def mk(start, end, tgt, flagoff):
        s = bytearray(S0); struct.pack_into('>HH', s, 0xA, start, end); struct.pack_into('>H', s, 0x18, tgt)
        src = [random.randrange(0x8000) | (0 if flagoff and random.random() < .5 else 0x8000) for _ in range(256)]
        struct.pack_into('>256H', s, 0x1A, *src); return bytes(s), src
    n = 0
    for start, end, tgt, fo in ((0, 256, 0x7FFF, 0), (0xC0, 0xE0, 0x7FFF, 0), (0, 256, 0, 1), (0x10, 0x100, 0x7FFF, 1), (0xC0, 0x100, 0x1234, 1), (0xE0, 0x100, 0x8000, 0)):
        for r in (0, 1, 77, 128, 254, 255, -20, 300):
            s, src = mk(start, end, tgt, fo); a = simulate(h, s, r, True); b = simulate(h, s, r)
            x, y = LOOP - 0x06000000, BOTTOM - 0x06000000
            diff = [i for i in range(len(a)) if a[i] != b[i] and not x <= i < y and not 0xFE000 <= i < 0xFF000]
            assert not diff, (start, tgt, r, [hex(i) for i in diff[:5]]); n += 1
    print('보통 밝히기 — 원래 함수와 같은 결과', n, '경우')
    for r in (0, 60, 128, 255):
        s, src = mk(0xC0, 0x100, 0x7FFF, 1); b = simulate(h, s, r); out = struct.unpack_from('>256H', b, 0x873F0 + 0x21A); worst = 0
        for i in range(0xC0, 0x100):
            assert (out[i] & 0x8000) == (src[i] & 0x8000), '특별 칸 표시가 안 남음'
            if src[i] & 0x8000: t, q = 31, r
            elif i & 3 == 2: t, q = 0, r * SHADOW
            else: t, q = 31, r * LEVEL[i & 3]
            for sh in (0, 5, 10):
                v = src[i] >> sh & 31; worst = max(worst, abs((out[i] >> sh & 31) - (v + (t - v) * q / 255)))
        print('가장자리·그림자 칸 비율', r, '최대 오차 %.2f/31' % worst); assert worst < 1.6

    # 흰색 → (현재 색을 원본으로 복사) → 빨강
    s, src = mk(0xF0, 0x100, 0x7FFF, 1); w = struct.unpack_from('>256H', simulate(h, s, 255), 0x873F0 + 0x21A)
    s2 = bytearray(s); struct.pack_into('>H', s2, 0x18, 0x1F); struct.pack_into('>256H', s2, 0x1A, *w); o = struct.unpack_from('>256H', simulate(h, bytes(s2), 255), 0x873F0 + 0x21A)
    for i in range(0xF0, 0x100):
        b = [src[i] >> k & 31 for k in (0, 5, 10)]; g = [o[i] >> k & 31 for k in (0, 5, 10)]
        if src[i] & 0x8000: e = [31, 0, 0]
        elif i & 3 == 2: e = [v * (1 - SHADOW) for v in b]
        else: c = LEVEL[i & 3]; e = [b[0] + (31 - b[0]) * c, b[1] * (1 - c), b[2] * (1 - c)]
        assert max(abs(x - y) for x, y in zip(e, g)) < 2.6, (i, b, e, g)
    s, src = mk(0xA0, 0xB0, 0x7FFF, 1); w = struct.unpack_from('>256H', simulate(h, s, 255), 0x873F0 + 0x21A)
    s2 = bytearray(s); struct.pack_into('>H', s2, 0x18, 0xC76); struct.pack_into('>256H', s2, 0x1A, *w); o = struct.unpack_from('>256H', simulate(h, bytes(s2), 255), 0x873F0 + 0x21A)
    for i in range(0xA0, 0xB0):
        b = [src[i] >> k & 31 for k in (0, 5, 10)]; g = [o[i] >> k & 31 for k in (0, 5, 10)]; c = LEVEL.get(i & 3)
        e = [22, 3, 3] if src[i] & 0x8000 else [v * (1 - SHADOW) for v in b] if c is None else [v * (1 - c) + t * c for v, t in zip(b, (22, 3, 3))]
        assert max(abs(x - y) for x, y in zip(e, g)) < 2.6, (i, b, e, g)
    print('흰색 뒤 빨강 두 가지 — 가장자리·그림자 맞음')


if __name__ == '__main__': main()

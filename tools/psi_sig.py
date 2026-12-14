# -*- coding: utf-8 -*-
r"""PSI 스크립트 명령별 인자 읽기 순서 뽑기 (2026-12-14) — 대사 스테이트 WorkRAM-H 의 해석기(0x06062E5E, 표 0x0607B18C 188칸)
  읽기 함수: 0x06062FE2 b(1) · 0x06062FF0 w(2) · 0x0606300E l3?(4) · 0x06063044 l(4) · 0x06063098 e(식) — PC 변수 0x0607E270
  처리 루틴을 RTS 까지 직선으로 훑어 호출 순서를 모으고(하위 함수 3단 재귀), PC 를 직접 읽는 루틴은 '!' 표시"""
import struct, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = open(os.path.join(ROOT, 'work', 'mem', '대사', 'WorkRAMH.bin'), 'rb').read(); B = 0x06000000
w = lambda a: struct.unpack_from('>H', H, a - B)[0]
l = lambda a: struct.unpack_from('>I', H, a - B)[0]
HELP = {0x06062FE2: 'b', 0x06062FF0: 'w', 0x0606300E: 'L', 0x06063044: 'l', 0x06063098: 'e'}
PCVAR = 0x0607E270
TABLE = [l(0x0607B18C + 4 * k) for k in range(188)]


def scan(f, depth=0, seen=None):
    seen = seen if seen is not None else set()
    if f in seen or depth > 3: return []
    seen.add(f); out = []; regs = {}; a = f; n = 0
    while n < 400:
        x = w(a); n += 1
        if x >> 12 == 0xD:                                   # mov.l @(disp,pc),Rn
            lit = (a & ~3) + 4 + (x & 0xFF) * 4; regs[(x >> 8) & 0xF] = l(lit)
            if l(lit) == PCVAR: out.append('!')
        elif x & 0xF0FF == 0x400B or x & 0xF0FF == 0x402B:   # jsr/jmp @Rn
            t = regs.get((x >> 8) & 0xF)
            if t in HELP: out.append(HELP[t])
            elif t and B <= t < B + len(H): out += scan(t, depth + 1, seen)
            if x & 0xF0FF == 0x402B: break
        elif x >> 12 == 0xB:                                 # bsr
            d = x & 0xFFF; d = d - 0x1000 if d & 0x800 else d; t = a + 4 + d * 2
            if t in HELP: out.append(HELP[t])
            else: out += scan(t, depth + 1, seen)
        elif x == 0x000B: break                              # rts
        a += 2
    return out


if __name__ == '__main__':
    for k, f in enumerate(TABLE):
        if f: print('%02X %08X %s' % (k, f, ''.join(scan(f))))


def paths(f, depth=0, limit=4000):
    """분기 따라가기: 함수 f 의 모든 경로별 읽기 순서 집합 (하위 함수는 그 함수의 경로 집합을 이어 붙임)"""
    res = set(); cnt = [0]
    memo = {}

    def sub(t):
        if t in HELP: return {HELP[t]}
        if depth >= 3 or not (B <= t < B + len(H)): return {''}
        if t not in memo: memo[t] = paths(t, depth + 1)
        return memo[t]

    SEEN = set()

    def walk(a, regs, acc, seen):
        cnt[0] += 1
        if cnt[0] > limit or len(acc) > 24: res.add(acc + '?'); return
        while True:
            if (a, acc) in SEEN: return
            SEEN.add((a, acc))
            x = w(a)
            if x >> 12 == 0xD:
                lit = (a & ~3) + 4 + (x & 0xFF) * 4; regs = dict(regs); regs[(x >> 8) & 0xF] = l(lit)
                if l(lit) == PCVAR: acc += '!'
            elif x & 0xF0FF in (0x400B, 0x402B):
                t = regs.get((x >> 8) & 0xF)
                if x & 0xF0FF == 0x402B:                 # jmp = 꼬리 호출
                    for s in (sub(t) if t else {''}): res.add(acc + s)
                    return
                outs = sub(t) if t else {''}
                if len(outs) > 1:
                    for s in outs: walk(a + 4, regs, acc + s, seen)
                    return
                acc += next(iter(outs)); a += 2            # 지연 슬롯 건너뜀
            elif x >> 12 == 0xB:
                d = x & 0xFFF; d = d - 0x1000 if d & 0x800 else d; t = a + 4 + d * 2
                outs = sub(t)
                if len(outs) > 1:
                    for s in outs: walk(a + 4, regs, acc + s, seen)
                    return
                acc += next(iter(outs)); a += 2
            elif x >> 12 == 0xA:                         # bra
                d = x & 0xFFF; d = d - 0x1000 if d & 0x800 else d; a = a + 4 + d * 2; continue
            elif x >> 8 in (0x89, 0x8B, 0x8D, 0x8F):     # bt bf bt/s bf/s
                d = x & 0xFF; d = d - 0x100 if d & 0x80 else d; t = a + 4 + d * 2
                walk(t, regs, acc, seen); a += 2; continue
            elif x == 0x000B: res.add(acc); return
            a += 2
    walk(f, {}, '', frozenset())
    return res

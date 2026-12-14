# -*- coding: utf-8 -*-
r"""SCENARIO.DAT 메시지 열거 (2026-12-14)
  메시지 = 명령 바이트 0x14/0x16 + 플래그 u8(0/1) + (짝수 맞춤) u16 인자 + 글 워드들 + 0x1718(끝, 짝수 자리)
  글 워드: 폰트 번호(<1792) · 0xF000 줄바꿈 · 0xF1xx 이름 변수
  python tools/scen.py → 통계"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
SRC = os.path.join(ROOT, 'work', 'disc1', 'SCENARIO.DAT')
END = 0x1718; NL = 0xF000
OPS = (0x14, 0x15, 0x16)


def istext(x): return x < 1792 or x == NL or (x & 0xFF00) == 0xF100


def messages(d):
    W = lambda o: d[o] << 8 | d[o + 1]
    out = []; miss = []
    for e in range(0, len(d) - 1, 2):
        if W(e) != END: continue
        s = e
        while s >= 2 and istext(W(s - 2)): s -= 2
        found = None
        for p in range(max(0, s - 6), e):                     # 가장 앞 후보 = 머리(글 안 «？»0x0014 와 구별)
            if d[p] not in OPS or d[p + 1] not in (0, 1): continue
            q = p + 2; q += q & 1
            if q + 2 <= e and all(istext(W(o)) for o in range(q + 2, e, 2)): found = (p, q, q + 2); break
        if found: out.append((found[0], found[1], found[2], e))
        else: miss.append(e)
    return out, miss


def decode(d, a, b, T):
    s = []
    for o in range(a, b, 2):
        x = d[o] << 8 | d[o + 1]
        if x == NL: s.append('\n')
        elif x < 1792 and len(T[x]) == 1: s.append(T[x] if x != 32 else '{sp}')
        else: s.append('{%04X}' % x)
    return ''.join(s)


if __name__ == '__main__':
    import fontmap
    sys.stdout.reconfigure(encoding='utf-8')
    d = open(SRC, 'rb').read(); T = fontmap.table()
    M, miss = messages(d)
    print('메시지', len(M), '못 찾음', len(miss))
    for e in miss[:20]:
        print(hex(e), d[e - 40:e + 2].hex(' '))

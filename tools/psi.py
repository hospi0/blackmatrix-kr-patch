# -*- coding: utf-8 -*-
r"""PSI 스크립트 디스어셈블러 (2026-12-14) — 문법은 해석기(대사 스테이트 0x06062E5E)에서 뽑은 것(tools/psi_sig.py)
  명령 = 바이트 하나(홀수 자리 가능) + 인자(b u8 · w u16 BE · L/l u32 BE · e 식).  식 = 토큰 열: 00 끝 · 01 w(변수) · 02 L(상수) · 0x80~0x97 연산자
  0x0E / 0x0F = 확장(다음 바이트 = 하위 명령) · 0x02 = 조건 점프(L 대상, e 조건) · 0x03 = 점프(L) — 대상 = 항목 시작 + 0x10 + L
  0x14/0x15/0x16 메시지 = b 채움 수 + 채움 + w 인자 + 글 워드(폰트 번호 <1792 · F000 · F1xx)…
  0x20 선택지 = b 채움 수 + 채움 + w 개수 + w 칸 수 + 항목 글(칸 수 워드)"""
import os, sys, struct
sys.setrecursionlimit(20000)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import psi_sig

AMBIG = {}
def _sig(f, key):
    if f == 0x06064D2A: return 'C'                       # w, w n, 워드 n개 (0x0E.38 · 0x0F.4B)
    ps = {x.replace('!', '') for x in psi_sig.paths(f)}
    ne = {x for x in ps if x}
    if len(ne) > 1: AMBIG[key] = sorted(ps)
    return max(ne, key=len) if ne else ''
SIG = {k: _sig(f, '%02X' % k) for k, f in enumerate(psi_sig.TABLE[:0x48]) if f}
def _sub(lit, n):
    t = psi_sig.l(lit); out = {}
    for k in range(n):
        v = psi_sig.l(t + 4 * k)
        if v: out[k] = _sig(v, '%02X.%02X' % (lit & 0xFF, k))
    return out
SUB = {0x0E: _sub(0x060647F0, 97), 0x0F: _sub(0x06064060, 116)}
MSG = (0x14, 0x15, 0x16)


def istext(x): return x < 1792 or x == 0xF000 or (x & 0xFF00) == 0xF100


class Bad(Exception): pass


def expr(d, p):
    s = p
    while True:
        t = d[p]; p += 1
        if t == 0: return p
        if t == 1: p += 2
        elif t == 2: p += 4
        elif 0x80 <= t <= 0x97: pass
        else: raise Bad('식 토큰 %02X @%X' % (t, p - 1))
        if p - s > 200: raise Bad('식 너무 김 @%X' % s)


def step(d, p):
    """명령 하나 → (종류, 시작, 끝, 정보)"""
    s = p; op = d[p]; p += 1
    if op in MSG or op == 0x20:
        pad = d[p]; p += 1 + pad
        if pad > 3: raise Bad('채움 %d @%X' % (pad, s))
        if op == 0x20:
            cnt = d[p] << 8 | d[p + 1]; tot = d[p + 2] << 8 | d[p + 3]; t = p + 4; e = t + 2 * tot
            return ('sel', s, e, dict(t=t, cnt=cnt, tot=tot))
        param = d[p] << 8 | d[p + 1]; t = p + 2; e = t
        while e + 1 < len(d) and istext(d[e] << 8 | d[e + 1]): e += 2
        return ('msg', s, e, dict(t=t, op=op, param=param))
    sig = None
    if op in (0x0E, 0x0F):
        sub = d[p]; p += 1
        if sub not in SUB[op]: raise Bad('하위 %02X %02X @%X' % (op, sub, s))
        sig = SUB[op][sub]
    elif op in SIG: sig = SIG[op]
    else: return ('unk', s, p, dict(op=op))              # 표에 없는 명령 = 해석기가 오류 처리 후 1바이트 넘김
    tgt = None
    for c in sig.replace('!', ''):
        if c == 'b': p += 1
        elif c == 'w': p += 2
        elif c in 'Ll':
            if op in (2, 3) and tgt is None: tgt = struct.unpack_from('>I', d, p)[0]
            p += 4
        elif c == 'e': p = expr(d, p)
        elif c == 'C': n = d[p + 2] << 8 | d[p + 3]; p += 4 + 2 * n
    return ('op', s, p, dict(op=op, tgt=tgt))


def entries(path):
    d = open(path, 'rb').read() if isinstance(path, str) else path
    n = struct.unpack_from('>H', d, 8)[0]
    for i in range(n):
        st, cnt = struct.unpack_from('>HH', d, 16 + 4 * i)
        if cnt: yield i, d[st * 0x800:(st + cnt) * 0x800], st * 0x800


def disasm(blk):
    """항목 하나 → 명령 목록. 끝 = 0 채움만 남은 곳"""
    out = []; p = 0x10
    end = struct.unpack_from('>I', blk, 8)[0]                # 머리 +8 = 항목 전체 길이(400개 확인)
    while p < end:
        r = step(blk, p); out.append(r); p = r[2]
    return out, p, end


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    path = os.path.join(os.path.dirname(HERE), 'work', 'disc1', 'SCENARIO.DAT')
    UNK = {}; ok = bad = 0; nmsg = 0; jumps = 0; badj = 0
    for i, blk, base in entries(path):
        try:
            L, p, end = disasm(blk)
            starts = {r[1] for r in L}
            for r in L:
                if r[0] == 'unk': UNK[r[3]['op']] = UNK.get(r[3]['op'], 0) + 1
                if r[0] == 'msg': nmsg += 1
                if r[0] == 'op' and r[3]['tgt'] is not None:
                    jumps += 1
                    if r[3]['tgt'] + 0x10 not in starts: badj += 1
            ok += 1
        except Bad as ex:
            bad += 1
            if bad <= 15: print('항목', i, ex)
        except IndexError:
            bad += 1; print('항목', i, '끝 넘음')
    print('표에 없는 명령', {'%02X' % k: v for k, v in UNK.items()})
    print('항목 성공', ok, '실패', bad, '· 메시지', nmsg, '· 점프', jumps, '· 대상이 명령 시작 아님', badj)

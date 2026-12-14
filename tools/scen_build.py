# -*- coding: utf-8 -*-
r"""SCENARIO.DAT 다시 짜기 (2026-12-14) — 글 길이를 바꿔도 되게
  항목마다 tools/psi.py 로 명령을 풀고 다시 씀: 메시지·선택지는 채움 바이트를 새 위치에 맞춰 다시 계산(글 워드는 짝수 자리),
  점프(0x02·0x03) 대상 u32 는 «옛 명령 시작 → 새 명령 시작» 표로 고침, 머리 +8(항목 길이) 갱신.
  묶음(CMP)은 섹터 1부터 차례로 다시 깔고 (시작 섹터, 섹터 수) 표 갱신. 항목 한도 32 KB(적재 버퍼 0x204000~0x20C000).
  rebuild(src, msg={(항목, 글 시작): [워드…] 또는 [[쪽1 워드…],[쪽2 워드…]]}, sel={(항목, 글 시작): (개수, [워드…])}) → 새 바이트
  python tools/scen_build.py → 무변경 왕복 검사"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import psi
SRC = os.path.join(ROOT, 'work', 'disc1', 'SCENARIO.DAT')
ENTRY_MAX = 0x8000


def rebuild_entry(blk, ei, msg, sel):
    L, p, end = psi.disasm(blk)
    assert p == end, (ei, p, end)
    out = bytearray(blk[:0x10]); newpos = {}; fix = []; last36 = b''
    for r in L:
        kind, s, e, info = r
        newpos[s] = len(out)
        if kind == 'msg':
            words = msg.get((ei, info['t']))
            if words is None: words = [blk[i] << 8 | blk[i + 1] for i in range(info['t'], e, 2)]
            pages = words if words and isinstance(words[0], list) else [words]     # 쪽 목록이면 쪽 사이에 0x17(대기)·0x18(창 비움) — 원문 메시지 뒤 관례
            for k, pw in enumerate(pages):
                # ★12-15 실기: 대사(0x16) 쪽 사이엔 원본처럼 0x36(얼굴·화자) 명령을 다시 — 없으면 0x17 이 안 기다리고 넘어감(원본 연속 대사 2,4xx곳 전부 «17 18 36»)
                if k: out += b'\x17\x18' + (last36 if blk[s] == 0x16 else b'')
                out.append(blk[s]); q = len(out) + 1; pad = q & 1
                out.append(pad); out += b'\0' * pad
                # ★인자 = 글 워드 수(원본 5,970개 전부 일치). 원본 값을 남기면 나레이션(0x15)이 옛 수만큼만 읽고 나머지를 명령으로 읽어 크래시(2026-12-15 하스피 S00003)
                assert info['param'] == (e - info['t']) // 2, (ei, hex(s), info['param'])
                out += struct.pack('>H', len(pw)); out += struct.pack('>%dH' % len(pw), *pw)
        elif kind == 'sel':
            v = sel.get((ei, info['t']))
            cnt, words = v if v else (info['cnt'], [blk[i] << 8 | blk[i + 1] for i in range(info['t'], e, 2)])
            out.append(blk[s]); q = len(out) + 1; pad = q & 1
            out.append(pad); out += b'\0' * pad
            out += struct.pack('>HH', cnt, len(words)); out += struct.pack('>%dH' % len(words), *words)
        else:
            seg = bytearray(blk[s:e])
            if kind == 'op' and blk[s] == 0x36: last36 = bytes(seg)
            if kind == 'op' and info['tgt'] is not None:
                fix.append((len(out) + 1, info['tgt']))       # 0x02·0x03 모두 명령 바로 뒤 u32
            out += seg
    newpos[end] = len(out)
    for at, old in fix:
        struct.pack_into('>I', out, at, newpos[old + 0x10] - 0x10)
    struct.pack_into('>I', out, 8, len(out))
    if len(out) > ENTRY_MAX: raise SystemExit('⛔ 항목 %d 길이 %d > %d' % (ei, len(out), ENTRY_MAX))
    out += blk[end:end + ((-len(out)) % 0x800)] if len(out) == end else b'\0' * ((-len(out)) % 0x800)
    return bytes(out)


def rebuild(src, msg=None, sel=None):
    msg = msg or {}; sel = sel or {}
    d = open(src, 'rb').read() if isinstance(src, str) else src
    n = struct.unpack_from('>H', d, 8)[0]
    hdr = bytearray(d[:0x800]); body = bytearray(); sec = 1
    for ei, blk, base in psi.entries(d):
        nb = rebuild_entry(blk, ei, msg, sel)
        cnt = len(nb) // 0x800
        struct.pack_into('>HH', hdr, 16 + 4 * ei, sec, cnt); sec += cnt; body += nb
    return bytes(hdr + body)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    d = open(SRC, 'rb').read()
    out = rebuild(d)
    print('무변경 왕복', '✅ 같음' if out == d else '✗ 다름', len(out), len(d))
    if out != d:
        k = next(i for i in range(min(len(out), len(d))) if out[i] != d[i]); print('첫 차이', hex(k))

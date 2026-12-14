# -*- coding: utf-8 -*-
r"""SCENARIO.DAT 글 추출 (2026-12-14)
  메시지: 0x14/0x15/0x16 머리 + 글 워드 + 다음 명령 / 선택지: 0x01/0x20 + 개수 + 전체 칸 수 + 고정 폭 항목
  → work/scen/msgs.tsv (id · 종류 · 글 시작 · 워드 수 · 끝 워드 · ja) · work/scen/orphans.tsv(머리 없는 글 조각)
  ja 표기: 줄바꿈 \n · 반 칸 공백 {sp} · 이름 변수 {F100} · 그림 칸 〈..〉"""
import os, sys, re, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import scen, fontmap
OUT = os.path.join(ROOT, 'work', 'scen')
KANA = set(range(112, 304))


def runs(d):
    W = lambda o: d[o] << 8 | d[o + 1]
    R = []; o = 0; n = len(d) - 1
    while o < n:
        if scen.istext(W(o)):
            s = o
            while o < n and scen.istext(W(o)): o += 2
            R.append((s, o))
        else: o += 2
    return R


def header(d, s, e):
    """글 덩어리 [s,e) 앞의 메시지 머리 → 글 시작 t (없으면 None)"""
    W = lambda o: d[o] << 8 | d[o + 1]
    for p in range(max(0, s - 6), e - 3):
        if d[p] not in scen.OPS or d[p + 1] not in (0, 1): continue
        q = p + 2; q += q & 1
        if W(q) == 0: continue                                   # «36 00 00 NN 14 00 00 00 01» = 0x36 명령 인자 안의 14~16
        if q + 2 <= e and q + 2 >= s: return ('msg', p, q + 2)
    return None


def choice(d, s, e):
    W = lambda o: d[o] << 8 | d[o + 1]
    for p in range(max(0, s - 6), s + 6, 2):
        if d[p] in (0x01, 0x20) and d[p + 1] in (0, 1):
            cnt = W(p + 2); wid = W(p + 4)
            if 2 <= cnt <= 8 and wid % cnt == 0 and 4 <= wid // cnt <= 20 and p + 6 + 2 * wid <= e + 2 * 0 + 2 * wid:
                t = p + 6
                if all(scen.istext(W(o)) for o in range(t, t + 2 * wid, 2)): return ('sel', p, t, wid, cnt)
    return None


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    os.makedirs(OUT, exist_ok=True)
    d = open(scen.SRC, 'rb').read(); T = fontmap.table()
    W = lambda o: d[o] << 8 | d[o + 1]
    rows = []; orph = []; used = bytearray(len(d))
    for s, e in runs(d):
        o = s
        while o < e:
            h = choice(d, o, e)
            if h:
                _, p, t, wid, cnt = h; te = t + 2 * wid
                rows.append(('sel%d' % cnt, t, wid, W(te) if te < len(d) - 1 else 0, scen.decode(d, t, te, T)))
                o = te; continue
            h = header(d, o, e)
            if h and h[2] < e:
                _, p, t = h
                # 덩어리 안에 다음 메시지 머리가 또 있을 수 있음(머리 인자가 글처럼 보임) → 다음 머리 찾기
                te = e
                ok = (W(te) >> 8) in (0x17, 0x38, 0x20) and (te - t) // 2 >= 3 if te < len(d) - 1 else False
                if not ok: o = te; continue
                rows.append(('msg', t, (te - t) // 2, W(te) if te < len(d) - 1 else 0, scen.decode(d, t, te, T)))
                o = te; continue
            # 머리 없음
            cs = [W(x) for x in range(o, e, 2)]
            if sum(1 for c in cs if c in KANA) >= 2:
                orph.append((o, len(cs), scen.decode(d, o, e, T), d[max(0, o - 8):o].hex(' ')))
            break
    with open(os.path.join(OUT, 'msgs.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('id\t종류\t시작\t워드\t끝\tja\n')
        for i, (k, t, n, en, s) in enumerate(rows):
            f.write('%d\t%s\t%X\t%d\t%04X\t%s\n' % (i, k, t, n, en, s.replace('\n', '\\n')))
    with open(os.path.join(OUT, 'orphans.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('시작\t워드\tja\t앞 8바이트\n')
        for o, n, s, h in orph: f.write('%X\t%d\t%s\t%s\n' % (o, n, s.replace('\n', '\\n'), h))
    c = collections.Counter(r[0] for r in rows); ce = collections.Counter('%02X' % (r[3] >> 8) for r in rows if r[0] == 'msg')
    print('행', len(rows), dict(c), '· 머리 없는 조각', len(orph), '· 끝 명령', ce.most_common(12))
    print('워드 합', sum(r[2] for r in rows))


if __name__ == '__main__':
    main()

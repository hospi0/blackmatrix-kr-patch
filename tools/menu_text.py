# -*- coding: utf-8 -*-
r"""메뉴·시스템 문구 (2026-12-14 밤, 하스피 «메뉴 시스템 번역») — 1ST.BIN 메뉴 · SYSTEM.DAT 0x80800 저장 문구 · CHAR.DAT 0x10000 BSD 확인 문구
  표 = data/trans/menu_ko.tsv (id · 파일 · 위치 · 형식 · 칸 · JP · KO · 메모)
  형식  n      u16 글자 수 + 글(칸 = 최대 글자 수). 짧아지면 남는 자리는 원래 채움 워드
        items  u16 글자 수(고정) + 항목 «／» 로 나눔, 항목마다 칸 수 고정(3칸 메뉴 등) — 2글자는 «가␣나» 처럼 벌려 씀(원문·드캐 관례)
        fixed  글자 수 머리 없이 칸 고정(마법 이름 6칸 ×32)
        bsd    CHAR.DAT 확인 문구 — 16칸 줄 고정 배치, KO 는 ⏎ 로 줄 나눔(각 줄 16칸까지 ␣ 채움, 기록 길이 그대로)
               ０ 은 코드가 숫자를 채우는 자리 → 원문과 같은 칸에 있어야 함(검사) · {0000} = 원문의 끝 표시
  python tools/menu_text.py --extract   → 표 다시 뽑기(KO 열은 기존 표에서 이어받음)
  python tools/menu_text.py --check     → 원문 왕복·칸·숫자 자리·부호 뒤 공백 검사"""
import os, sys, re, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import fontmap
DISC = os.path.join(ROOT, 'work', 'disc1'); TSV = os.path.join(ROOT, 'data', 'trans', 'menu_ko.tsv')
BSD_W = 16


def W(d, i): return d[i] << 8 | d[i + 1]


def specs():
    """(id, 파일, 위치, 형식, 칸) — 위치 = 글자 수 워드(n·items) 또는 첫 글자(fixed·bsd)"""
    S = []
    def add(f, o, k, c, tag): S.append(('%s_%05X' % (tag, o), f, o, k, c))
    # 1ST.BIN
    for o, w in ((0x70E3C, 3), (0x715A2, 3), (0x715C2, 3), (0x715D6, 3), (0x715F0, 3), (0x72758, 3), (0x72766, 3),
                 (0x72794, 4), (0x72B4C, 3), (0x72B78, 3)):
        add('1ST.BIN', o, 'items', w, 'B')
    for i in range(32): add('1ST.BIN', 0x71604 + 12 * i, 'fixed', 6, 'B')
    for o, c in ((0x72748, 3), (0x72750, 3), (0x72774, 15)): add('1ST.BIN', o, 'n', c, 'B')
    for k in range(6): add('1ST.BIN', 0x727B6 + 0x20 * k, 'n', 15, 'B')
    # SYSTEM.DAT 0x2C 칸
    for o in range(0x80800, 0x81300, 0x2C): add('SYSTEM.DAT', o, 'n', 21, 'S')
    # CHAR.DAT BSD (첫 기록 97칸, 나머지 48칸)
    for o, c in ((0x10012, 97), (0x100D6, 48), (0x10138, 48), (0x1019A, 48), (0x101FC, 48), (0x1025E, 48), (0x102C0, 48), (0x10322, 48)):
        add('CHAR.DAT', o, 'bsd', c, 'C')
    return S


def words_of(d, o, kind, cap):
    if kind in ('n', 'items'): n = W(d, o); return [W(d, o + 2 + 2 * k) for k in range(n)]
    return [W(d, o + 2 * k) for k in range(cap)]


def show(ws, T):
    return ''.join('{0000}' if w == 0 else ' ' if w == 0x20 else '⏎' if w == 0xF000 else T[w] for w in ws)


def jp_text(ws, kind, cap, T):
    if kind == 'items': return '／'.join(show(ws[i:i + cap], T) for i in range(0, len(ws), cap))
    if kind == 'bsd': return '⏎'.join(show(ws[i:i + BSD_W], T) for i in range(0, len(ws), BSD_W))
    if kind == 'fixed': return show(ws, T).rstrip(' ')
    return show(ws, T)


def load():
    R = {}
    if os.path.exists(TSV):
        for l in open(TSV, encoding='utf-8').read().splitlines()[1:]:
            c = l.split('\t'); R[c[0]] = c
    return R


def layout(kind, cap, ko, enc, n0):
    """KO 글 → 워드 목록(검사 실패면 ValueError)"""
    if kind == 'items':
        items = ko.split('／'); per = n0 // cap
        if len(items) != per: raise ValueError('항목 %d ≠ %d' % (len(items), per))
        out = []
        for it in items:
            w = enc(it)
            if len(w) > cap: raise ValueError('항목 %r %d칸 > %d' % (it, len(w), cap))
            out += w + [0x20] * (cap - len(w))
        return out
    if kind == 'fixed':
        w = enc(ko)
        if len(w) > cap: raise ValueError('%d칸 > %d' % (len(w), cap))
        return w + [0x20] * (cap - len(w))
    if kind == 'bsd':
        out = []
        for ln in ko.split('⏎'):
            w = enc(ln)
            if len(w) > BSD_W: raise ValueError('줄 %r %d칸 > %d' % (ln, len(w), BSD_W))
            out += w + [0x20] * (BSD_W - len(w))
        while len(out) > cap and out[-1] == 0x20: out.pop()
        if len(out) > cap: raise ValueError('%d칸 > %d' % (len(out), cap))
        return out + [0x20] * (cap - len(out))
    w = enc(ko)
    if len(w) > cap: raise ValueError('%d칸 > %d' % (len(w), cap))
    return w


def write(d, o, kind, cap, ws, n0):
    if kind == 'n':
        fill = W(d, o + 2 + 2 * n0) if n0 < cap else 0x20
        struct.pack_into('>H', d, o, len(ws)); struct.pack_into('>%dH' % len(ws), d, o + 2, *ws)
        for k in range(len(ws), max(n0, len(ws))): struct.pack_into('>H', d, o + 2 + 2 * k, fill)
    elif kind == 'items':
        assert len(ws) == n0; struct.pack_into('>%dH' % n0, d, o + 2, *ws)
    else:
        assert len(ws) == cap; struct.pack_into('>%dH' % cap, d, o, *ws)


def apply(files, enc, bad):
    """build.py 에서 부름 — KO 있는 줄만 씀. 돌려줌: 쓴 줄 수"""
    R = load(); n = 0
    for sid, f, o, kind, cap in specs():
        r = R.get(sid)
        if not r or len(r) < 7 or not r[6]: continue
        d = files[f]; ws0 = words_of(d, o, kind, cap); n0 = len(ws0)
        try:
            if sid == 'C_10012':                                         # ★12-15 실기 크래시: 이 기록은 «48워드(3줄) · 워드48 = 길이 0x20(32) · 32워드(2줄) · 나머지»
                ls = r[6].split('⏎')                                    #   사슬 — 워드48·81 자리에 글자를 넣으면 길이로 읽혀 글이 어긋나고 남의 데이터까지 찍다 멈춤
                if len(ls) != 5: raise ValueError('C_10012 는 3줄+2줄(⏎ 4개)')
                a = layout('bsd', 48, '⏎'.join(ls[:3]), enc, 48); b = layout('bsd', 32, '⏎'.join(ls[3:]), enc, 32)
                ws = a + [ws0[48]] + b + list(ws0[81:])
                assert len(ws) == cap and ws[48] == ws0[48] and ws[81] == ws0[81]
                write(d, o, kind, cap, ws, n0); n += 1; continue
            ws = layout(kind, cap, r[6], enc, n0)
            if kind == 'bsd':
                for i, w in enumerate(ws0):
                    if (w == 0x30) != (ws[i] == 0x30) or (w == 0) != (ws[i] == 0): raise ValueError('숫자·끝 자리 %d 어긋남' % i)
        except ValueError as e: bad.append('%s %s' % (sid, e)); continue
        write(d, o, kind, cap, ws, n0); n += 1
    return n


def untranslated_codes(files):
    """KO 없는 줄이 쓰는 글꼴 번호(보호용)"""
    R = load(); s = set()
    for sid, f, o, kind, cap in specs():
        r = R.get(sid)
        if r and len(r) >= 7 and r[6]: continue
        s |= {w for w in words_of(files[f], o, kind, cap) if 112 <= w < 1792}
    return s


def extract():
    T = fontmap.table(); old = load(); rows = []
    for sid, f, o, kind, cap in specs():
        d = open(os.path.join(DISC, f), 'rb').read(); ws = words_of(d, o, kind, cap)
        jp = jp_text(ws, kind, cap, T)
        o_ = old.get(sid, [])
        rows.append([sid, f, '%X' % o, kind, str(cap), jp, o_[6] if len(o_) > 6 else '', o_[7] if len(o_) > 7 else ''])
    with open(TSV, 'w', encoding='utf-8', newline='\n') as fp:
        fp.write('id\t파일\t위치\t형식\t칸\tJP\tKO\t메모\n')
        for r in rows: fp.write('\t'.join(r) + '\n')
    print('→', TSV, len(rows), '줄')


PUNCT = '．，。、！？：；…'


def check():
    sys.stdout.reconfigure(encoding='utf-8')
    import build
    files = {n: bytearray(open(os.path.join(DISC, n), 'rb').read()) for n in ('1ST.BIN', 'SYSTEM.DAT', 'CHAR.DAT')}
    R = load(); T = fontmap.table()
    # ① 원문 왕복: JP 글을 원래 글꼴표로 다시 만들면 원본 워드와 같아야 함(표·형식 검산)
    C = build.Codec([], set()); badrt = 0
    for sid, f, o, kind, cap in specs():
        ws0 = words_of(files[f], o, kind, cap)
        try: ws = layout(kind, cap, R[sid][5], C.encode, len(ws0))
        except ValueError as e: print('  왕복 ✗', sid, e); badrt += 1; continue
        if ws != ws0: print('  왕복 ✗', sid, show(ws0, T), '≠', show(ws, T)); badrt += 1
    print('원문 왕복 어긋남', badrt)
    # ② 번역 규칙
    ko = [r for r in R.values() if len(r) > 6 and r[6]]
    sp = [r[0] for r in ko if r[3] != 'bsd' and re.search('[%s] ' % PUNCT, r[6])]   # bsd 고정 배치의 칸 맞춤 공백은 원문 그대로라 뺌
    print('KO %d / %d줄 · 부호 뒤 공백 %d %s' % (len(ko), len(R), len(sp), sp[:5]))


if __name__ == '__main__':
    if '--extract' in sys.argv: extract()
    if '--check' in sys.argv: check()

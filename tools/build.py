# -*- coding: utf-8 -*-
r"""Black/Matrix 새턴 한글 빌더 (2026-12-14, 하스피 «새턴 적재기 빌더 만들어줘»)
  입력  data/trans/scen_ko.tsv(대본, tools/merge_scen.py 병합본) · my files/tsv/bm_param_*.tsv(아이템·시스템) · data/nameentry.tsv(이름 입력)
  출력  work/build/{SYSTEM.DAT, SCENARIO.DAT, PARAMETA.DAT, 1ST.BIN} + work/build/report.txt
  ① 한글 음절 → 글꼴 칸 배정: 한자 칸 304~1743 부터(모자라면 가나 칸 112~185·208~282) ·
     메뉴·시스템·BSD 문구(data/trans/menu_ko.tsv, tools/menu_text.py) 중 번역 안 된 줄이 쓰는 칸은 «보호»(12-14 밤 — 전에는 구역 통째)
     · 곡명 글자 그림 칸 1792~2041 은 손대지 않음 · 글꼴 = tools/kfont.py(갈무리11, 12×12)
  ② 인코딩: 반각 영숫자·부호 → 글꼴표의 전각 칸 · 반각/전각 공백 → 0x20(반 칸) · ⏎ → F000 · {F100}{F101} 그대로 · 〈STR1〉 같은 그림 칸 이름 그대로
     대본 줄 첫머리 {sp} 들여쓰기는 «원문 같은 줄 번호의 들여쓰기 수» 그대로(화자 줄 【】 는 0) · 선택지 항목 = 원문 칸 수(10)만큼 0x20 채움
  ③ 적재: SCENARIO = tools/scen_build.py(길이 자유) · PARAMETA = 고정 칸 제자리(글자 수 워드 + 글 + 원래 채움 워드로 칸 끝까지)
     · 이름 입력 표(PARAMETA 0x16000~)·기본 이름(1ST.BIN 0x70EC4~) · 글꼴 = SYSTEM.DAT 0x2E000 + 번호×24
  ④ 검사(빌드 멈춤): 글꼴 밖 글자 · 칸 넘침(PARAMETA·선택지) · 대본 다시 풀기(명령·점프 1:1) · 보호 칸 충돌 · 항목 32 KB
     경고: 대사 줄 수 > 예산(쪽 나누기 미구현) · 줄 폭 > 17
  python tools/build.py            → work/build/ 파일 + 검사 (디스크 안 씀)
  python tools/build.py --disc     → tools/disc.py 로 트랙 1 만들기 ⛔하스피 허락 후"""
import os, sys, re, glob, struct, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import gfx_minigame
import psi, scen, fontmap, kfont, scen_build, extract_psi, extract_tsv, extract_param_tsv as XP, menu_text, gfx_sprite, gfx_scr, gfx_card, card_fade, gfx_song
DISC = os.path.join(ROOT, 'work', 'disc1'); OUT = os.path.join(ROOT, 'work', 'build')
FONT_OFF = 0x2E000; SONG = range(1792, 2042)
PROTECT_REGIONS = (('1ST.BIN', 0x70E00, 0x72C00), ('SYSTEM.DAT', 0x80800, 0x81300), ('CHAR.DAT', 0x10000, 0x10400))
SLOTS = list(range(304, 1744)) + list(range(112, 186)) + list(range(208, 283))
HALF = {' ': None, '~': '～', '-': '−', '\'': '’', '"': '”', '·': '・', '…': '…', '○': '〇', '―': 'ー', '─': 'ー'}
WIDTH = 17
# ★실기(12-15 하스피 스샷): 대사 창 한 줄 = 들여쓰기 포함 16칸 + 끝에 닫는 부호 1칸만 매달 수 있음(원본 17워드 줄은 전부 끝이 、！ 등).
#   넘치면 엔진이 저절로 줄을 넘겨 3줄을 넘고, 그러면 기다리지 않고 다음 쪽으로 넘어가 버린다 → 빌더에서 다시 접음(ss_wrap)
PAGED = []
PUNCT_SP = re.compile(r'([,.!?…，．！？、。])[ 　]+(?=\S)')   # ★12-15 하스피: 다시 접은 뒤 부호 뒤 공백 무조건 지움(전 프로젝트 규칙)
BOX = 16; HANG = set(',，.．!！?？、。)）』」~～')


def W(d, i): return d[i] << 8 | d[i + 1]


class Codec:
    def __init__(self, texts, protect):
        self.T = fontmap.table()
        self.rev = {}
        for k in range(1792):
            c = self.T[k]
            if c not in self.rev and c not in ('⁂',) and k != 32: self.rev[c] = k
        self.multi = sorted([c for c in self.rev if len(c) > 1], key=len, reverse=True)
        syl = sorted({c for t in texts for c in t if '가' <= c <= '힣'})
        free = [s for s in SLOTS if s not in protect]
        if len(syl) > len(free): raise SystemExit('⛔ 한글 음절 %d > 빈 칸 %d' % (len(syl), len(free)))
        self.slot = dict(zip(syl, free))
        for c, k in self.slot.items(): self.rev[c] = k

    def encode(self, s):
        out = []; i = 0
        while i < len(s):
            if s.startswith('{sp}', i): out.append(0x20); i += 4; continue
            m = re.match(r'\{([0-9A-F]{4})\}', s[i:])
            if m: out.append(int(m.group(1), 16)); i += 6; continue
            hit = next((t for t in self.multi if s.startswith(t, i)), None)
            if hit: out.append(self.rev[hit]); i += len(hit); continue
            c = s[i]; i += 1
            if c in ('⏎', '\n'): out.append(0xF000); continue
            if c in (' ', '　'): out.append(0x20); continue
            if c in self.rev: out.append(self.rev[c]); continue
            f = HALF.get(c) or (chr(ord(c) + 0xFEE0) if '!' <= c <= '~' else None)
            if f and f in self.rev: out.append(self.rev[f]); continue
            raise ValueError('글꼴 밖 글자 %r' % c)
        return out


def load_scen():
    K = {}
    for l in open(os.path.join(ROOT, 'data', 'trans', 'scen_ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t'); K[c[0]] = c
    return K


def load_param():
    P = {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'my files', 'tsv', 'bm_param_0*.tsv'))):
        for l in open(f, encoding='utf-8').read().splitlines()[1:]:
            c = l.split('\t')
            if len(c) >= 5 and c[4]: P[c[3]] = c[4]
    return P


def load_token():
    return [(int(c[0], 16), c[1], c[2]) for c in (l.split('\t') for l in open(os.path.join(ROOT, 'data', 'trans', 'param_token_ko.tsv'), encoding='utf-8').read().splitlines()[1:])]


def load_nameentry():
    N = {}; names = []
    for l in open(os.path.join(ROOT, 'data', 'nameentry.tsv'), encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t')
        if c[0] == '기본이름': names.append((int(c[1].split()[1], 16), c[4]))
        else: N[c[0]] = c[4]
    return N, names


def protected_codes(files):
    """12-14 밤: 메뉴·시스템·BSD 문구가 data/trans/menu_ko.tsv 로 번역됨 → 구역 통째 대신 «번역 안 된 줄»이 쓰는 칸만 보호"""
    return menu_text.untranslated_codes(files)


def lead_sp(line):
    m = re.match(r'^((?:\{sp\})*)', line); return len(m.group(1)) // 4


def cells(x):
    return len(re.sub(r'\{F10[01]\}', 'XXXXXX', re.sub(r'^(\{sp\})+', '', x)).replace('{sp}', ' '))


def bwidth(x):
    """창 폭으로 셀 때의 길이 — 끝의 닫는 부호 하나는 매달리므로 빼고 셈"""
    n = cells(x); t = x.rstrip()
    return n - 1 if t and t[-1] in HANG else n


def _flow(lines, lead, last, keep):
    """낱말(공백) 단위 다시 흘리기 — (줄 수, −살린 번역자 줄바꿈, 가장 긴 줄) 최소. lead = 줄마다 들여쓰기 칸"""
    words = []; brk = set()
    for x in lines:
        if words: brk.add(len(words))
        words += [w for w in x.split(' ') if w]
    n = len(words); INF = (10 ** 9, 0, 0)
    best = [INF] * (n + 1); best[n] = (0, 0, 0); cut = [n] * (n + 1)
    for i in range(n - 1, -1, -1):
        for j in range(i + 1, n + 1):
            ln = ' '.join(words[i:j]); w = bwidth(ln) + lead
            if w > BOX and j > i + 1: break
            r = best[j]; c = (r[0] + 1, r[1] - (j in brk and keep), max(r[2], w))
            if c < best[i]: best[i] = c; cut[i] = j
    out = []; i = 0
    while i < n:
        out.append(' '.join(words[i:cut[i]])); i = cut[i]
    return out


def ss_wrap(kb, leads, nmax):
    """줄 넘치면 다시 접음: A = 번역자 줄마다 · B = 통째로 → 쪽 수(nmax 줄/쪽) 같으면 A. 반환 (줄, 들여쓰기)"""
    if all(bwidth(x) + l <= BOX for x, l in zip(kb, leads)):
        return kb, leads
    L = max(set(leads), key=leads.count) if leads else 1
    a = []; al = []
    for x, l in zip(kb, leads):
        if bwidth(x) + l <= BOX: a.append(x); al.append(l); continue
        part = _flow([x], l, False, True); a += part; al += [l] * len(part)
    b = _flow(kb, L, True, True); bl = [L] * len(b)
    pa, pb = -(-len(a) // nmax), -(-len(b) // nmax)
    return (a, al) if pa <= pb else (b, bl)


def leads_for(jb, kb):
    """줄 첫머리 {sp}(한 칸) — 원문 꼴을 따라 한글 줄 길이로 다시 계산. 창 폭 = 들여쓰기 포함 17칸
       덩어리 가운데 맞춤(모든 줄 같은 들여쓰기 = (17-가장 긴 줄)//2, 2칸 이상) → 한글 가장 긴 줄로 다시 가운데
       같은 들여쓰기 → 그대로 · 줄마다 다름 → 줄 번호대로 · 넘치면 들여쓰기를 줄여 17칸 안"""
    jl = [lead_sp(x) for x in jb] or [1]; jn = [cells(x) for x in jb] or [0]
    kn = [cells(x) for x in kb]
    if len(set(jl)) == 1 and jl[0] >= 2 and jl[0] == max(0, (WIDTH - max(jn)) // 2):
        L = [max(0, (BOX - max(kn or [0])) // 2)] * len(kb)
    elif len(set(jl)) == 1: L = [jl[0]] * len(kb)
    else: L = [jl[min(i, len(jl) - 1)] for i in range(len(kb))]
    return [max(0, min(l, BOX - bwidth(x))) for l, x in zip(L, kb)]


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    os.makedirs(OUT, exist_ok=True); rep = []; warn = collections.Counter(); wex = collections.defaultdict(list)
    files = {n: bytearray(open(os.path.join(DISC, n), 'rb').read()) for n in ('SYSTEM.DAT', 'SCENARIO.DAT', 'PARAMETA.DAT', '1ST.BIN', 'CHAR.DAT', 'EVENT.DAT', 'MAP.DAT', 'GRAPHIC.DAT', 'MINIGAME.DAT')}
    K = load_scen(); P = load_param(); NE, NAMES = load_nameentry()
    # 대본 위치 → id (extract_tsv 와 같은 차례)
    R = list(extract_psi.rows(os.path.join(DISC, 'SCENARIO.DAT')))
    where = collections.OrderedDict()
    for key, kind, op, par, n, ja in R: where.setdefault((kind, ja), []).append(key)
    ids = {}
    for k, (kj, keys) in enumerate(where.items(), 1): ids[kj] = 'S%05d' % k
    miss = [kj for kj in where if ids[kj] not in K or not K[ids[kj]][5]]
    if miss: raise SystemExit('⛔ 번역 없는 대사 %d' % len(miss))
    MK = [r[6] for r in menu_text.load().values() if len(r) > 6 and r[6]]
    TOK = load_token()
    texts = [K[i][5] for i in K] + list(P.values()) + list(NE.values()) + [n for _, n in NAMES] + MK + [t[2] for t in TOK]
    prot = protected_codes(files)
    C = Codec(texts, prot)
    rep.append('한글 음절 %d · 보호 칸 %d · 배정 범위 %d~%d' % (len(C.slot), len(prot), min(C.slot.values()), max(C.slot.values())))
    # ── 대본
    msg = {}; sel = {}; bad = []
    for (kind, ja), keys in where.items():
        row = K[ids[(kind, ja)]]; ko = row[5]
        try:
            if kind == 'msg':
                jl = ja.split('\n'); kl = ko.split('⏎')
                spk = bool(re.fullmatch(r'【[^】]*】', jl[0])) and bool(re.fullmatch(r'【[^】]*】', kl[0]))
                jb = jl[1:] if spk else jl; kb = kl[1:] if spk else kl
                out = kl[:1] if spk else []
                m = re.match(r'(\d+)줄', row[3]); nmax = int(m.group(1)) if m else 3   # 원본 줄 수 그대로(원본 4·5줄 대사는 원본처럼 한 메시지 — 12-15 하스피 «음성 대사랑 안 맞을 위험», 3줄 제한 되돌림)
                ld = leads_for(jb, kb); kb2, ld2 = ss_wrap(kb, ld, nmax)
                kb2 = [PUNCT_SP.sub(r'\1', x) for x in kb2]
                if kb2 != kb: warn['창 폭 다시 접음'] += 1
                out += ['{sp}' * n + x for n, x in zip(ld2, kb2)]
                body = out[1:] if spk else out
                if len(body) > nmax:                  # 쪽 나누기: 고르게(꼬리 한 줄 쪽 없음), 화자 줄은 쪽마다 되풀이
                    np_ = -(-len(body) // nmax); sz = [len(body) // np_ + (1 if i < len(body) % np_ else 0) for i in range(np_)]
                    pages = []; at = 0
                    for z in sz: pages.append((out[:1] if spk else []) + body[at:at + z]); at += z
                    words = [C.encode('\n'.join(pg)) for pg in pages]
                    warn['쪽 나눔'] += 1; wex['쪽'].append(row[0]); PAGED.append(row[0])
                else:
                    words = C.encode('\n'.join(out))
                if any(bwidth(x) + lead_sp(x) > BOX for x in body): warn['창 폭 넘침'] += 1; wex['줄 폭'].append(row[0])
                for key in keys:
                    ei, t = key.split(':'); msg[(int(ei), int(t, 16))] = words
            else:
                cnt = int(kind[3:]); per = len(ja.replace('{sp}', '　')) // cnt
                items = ko.split('／')
                if len(items) != cnt: raise ValueError('선택지 개수 %d ≠ %d' % (len(items), cnt))
                words = []
                for it in items:
                    w = C.encode(it)
                    if len(w) > per: raise ValueError('선택지 항목 %r %d칸 > %d' % (it, len(w), per))
                    words += w + [0x20] * (per - len(w))
                for key in keys:
                    ei, t = key.split(':'); sel[(int(ei), int(t, 16))] = (cnt, words)
        except ValueError as e:
            bad.append('%s %s' % (row[0], e))
    # ── PARAMETA (고정 칸 제자리)
    pd = files['PARAMETA.DAT']; ch = fontmap.table(); np_ = 0
    for off, n, cap, s in XP.scan(bytes(pd), XP.charmap()):
        if s not in P: continue
        try: w = C.encode(P[s])
        except ValueError as e: bad.append('PARAMETA %X %s' % (off, e)); continue
        if len(w) > cap: bad.append('PARAMETA %X %d칸 > %d: %s' % (off, len(w), cap, P[s])); continue
        e = off + 2 + 2 * n; fill = W(pd, e) if cap > n and e + 1 < len(pd) else 0x20
        struct.pack_into('>H', pd, off, len(w)); struct.pack_into('>%dH' % len(w), pd, off + 2, *w)
        for k in range(len(w), cap): struct.pack_into('>H', pd, off + 2 + 2 * k, fill)
        np_ += 1
    rep.append('PARAMETA 문자열 %d곳' % np_)
    # ★12-15 하스피 «『포션』を퍼석»: 이름·숫자를 끼우는 코드(F1xx)가 든 시스템 문구는 XP.scan 이 건너뜀 → 따로(0x80 바이트 고정 칸)
    o0 = open(os.path.join(DISC, 'PARAMETA.DAT'), 'rb').read()
    for off, jp, ko in TOK:
        n = W(o0, off); src = [W(o0, off + 2 + 2 * k) for k in range(n)]; w = C.encode(ko)
        show = ''.join(ch[x] if x < 1792 and x not in (32, 0xCE) else {32: ' ', 0xF000: '⏎'}.get(x, '{%04X}' % x) for x in src)
        if show != jp: bad.append('PARAMETA %X 원문이 표와 다름 %r' % (off, show)); continue
        if sorted(x for x in src if x > 0xF000 or x == 0xCE) != sorted(x for x in w if x > 0xF000 or x == 0xCE): bad.append('PARAMETA %X 끼움 코드가 원문과 다름' % off); continue
        if len(w) > 63: bad.append('PARAMETA %X 칸 넘침' % off); continue
        struct.pack_into('>H', pd, off, len(w)); struct.pack_into('>63H', pd, off + 2, *(w + [0] * (63 - len(w))))
    for off in range(0x14800, 0x16000, 0x80):                              # 이 구간에 가나·한자가 원문 그대로 남으면 멈춤
        n = W(o0, off); src = [W(o0, off + 2 + 2 * k) for k in range(min(n, 63))]
        if pd[off:off + 0x80] == o0[off:off + 0x80] and any(x < 1792 and re.match('[ぁ-ヶ一-鿿]', ch[x] or '') for x in src): bad.append('PARAMETA %X 시스템 문구 번역 빠짐' % off)
    rep.append('끼움 문구 %d곳' % len(TOK))
    # ── 이름 입력
    for key, (a, b) in (('표1', (0x16080, 0x16100)), ('표2', (0x16180, 0x16200))):
        t = C.encode(NE[key]); assert len(t) == 90
        for off, part in ((a, t[:50]), (b, t[50:])):
            assert W(pd, off) == len(part), (hex(off), W(pd, off))
            struct.pack_into('>%dH' % len(part), pd, off + 2, *part)
    bt = C.encode(NE['단추']); assert W(pd, 0x16000) == len(bt) == 10; struct.pack_into('>10H', pd, 0x16002, *bt)
    fb = files['1ST.BIN']
    for off, nm in NAMES:
        w = C.encode(nm); assert len(w) <= 8 and 1 <= W(fb, off) <= 8
        struct.pack_into('>H', fb, off, len(w)); struct.pack_into('>8H', fb, off + 2, *(w + [0x20] * (8 - len(w))))
    rep.append('이름 입력 표·단추·기본 이름 %d' % len(NAMES))
    # ── 메뉴·시스템·BSD 문구 (tools/menu_text.py)
    nm = menu_text.apply(files, C.encode, bad)
    rep.append('메뉴·시스템 문구 %d줄(1ST.BIN·SYSTEM.DAT·CHAR.DAT)' % nm)
    # ── 글꼴
    sd = files['SYSTEM.DAT']
    for c, k in C.slot.items():
        assert k not in prot and k not in SONG
        sd[FONT_OFF + k * 24:FONT_OFF + k * 24 + 24] = kfont.glyph_bytes(c)
    # ── 그림(12-14 밤): 스프라이트 SCL4 · 화면 SCR · 전투 카드·결과·순위 · 곡명 글꼴 칸
    ng = gfx_sprite.apply(files); ns = gfx_scr.apply(files); nc = gfx_card.apply(files); card_fade.apply(fb); nso = gfx_song.apply(sd); nmg = gfx_minigame.apply(files)
    rep.append('그림: 스프라이트 %d · 화면 %d · 카드·결과 %d · 곡명 %d' % (ng, ns, nc, nso))
    # ── 대본 다시 짜기 + 다시 풀기
    if bad:
        for b in bad[:30]: print('  ⛔', b)
        raise SystemExit('⛔ 막힘 %d' % len(bad))
    old = bytes(files['SCENARIO.DAT']); new = scen_build.rebuild(old, msg, sel)
    nmsg = 0
    for ei, blk, base in psi.entries(new):
        L, p, e = psi.disasm(blk); assert p == e, ei
        nmsg += sum(1 for r in L if r[0] in ('msg', 'sel'))
    extra = sum(len(v) - 1 for v in msg.values() if v and isinstance(v[0], list))
    assert nmsg == len(R) + extra, (nmsg, len(R), extra)
    rep.append('SCENARIO %d → %d B (%+d 섹터) · 메시지·선택지 %d 다시 풀림' % (len(old), len(new), (len(new) - len(old)) // 2048, nmsg))
    for n, d in (('SYSTEM.DAT', sd), ('PARAMETA.DAT', pd), ('1ST.BIN', fb), ('CHAR.DAT', files['CHAR.DAT']), ('EVENT.DAT', files['EVENT.DAT']),
                 ('MAP.DAT', files['MAP.DAT']), ('GRAPHIC.DAT', files['GRAPHIC.DAT']), ('MINIGAME.DAT', files['MINIGAME.DAT'])):
        assert len(d) == os.path.getsize(os.path.join(DISC, n)), n                # 그림은 제자리(크기 그대로)
        open(os.path.join(OUT, n), 'wb').write(bytes(d))
    open(os.path.join(OUT, 'SCENARIO.DAT'), 'wb').write(new)
    for k, v in warn.items(): rep.append('· %s %d (%s)' % (k, v, ' '.join((wex['쪽'] if '쪽' in k else wex['줄 폭'])[:10])))
    open(os.path.join(OUT, 'report.txt'), 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
    print('\n'.join(rep)); print('→', OUT)
    if '--disc' in sys.argv:
        import disc; disc.make(OUT)


if __name__ == '__main__':
    main()

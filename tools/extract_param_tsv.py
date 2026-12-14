# -*- coding: utf-8 -*-
r"""새턴 PARAMETA.DAT 글(아이템·악마·유닛 이름·효과문) 번역 TSV — 드캐 번역 미리 채움 (2026-12-14, 하스피 «ㄱ»)
  문자열 = u16 BE 글자 수 n + 글꼴 번호 n개(F000 = 줄바꿈) + 0x0020 채움(고정 칸) — 예 0x300A «0007 ショートソード 0020»
  찾기: n(1~160) 뒤 n워드가 전부 글자/줄바꿈이고 가나·한자 2자 이상 · 겹치지 않게 앞에서부터
  칸(예산) = n + 뒤 0x0020 채움 수(다음 문자열 길이 워드 앞까지)
  드캐 미리 채움: bmadv-kr-patch work/trans/PARAMETA_text.tsv·1ST_READ_text.tsv 원문(공백 뺀 것)과 «통째로 같을 때만» KO 에 넣음
     섞인 문장(«ＳＴＲ＋３⏎★…基本【ショートソード】»)은 KO 비우고 «드캐참고» 열에 든 조각 번역(ショートソード=숏소드)
  python tools/extract_param_tsv.py → my files/tsv/bm_param_NNN.tsv (18 KB) · 열: id 위치 칸 JP KO 드캐참고"""
import os, sys, re, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DC = r'C:/claude/project/bmadv-kr-patch/work/trans/'
OUT = os.path.join(ROOT, 'my files', 'tsv'); LIMIT = 18 * 1024
HEAD = 'id\t위치\t칸\tJP\tKO\t드캐참고'


def charmap():
    ch = {}
    for l in open(os.path.join(ROOT, 'data', 'charmap.tsv'), encoding='utf-8').read().splitlines()[1:]:
        n, h, c = l.split('\t'); ch[int(n)] = c
    return ch


def W(d, i): return d[i] << 8 | d[i + 1]


def cand(d, ch, i):
    """i 자리를 길이 워드로 볼 때 (끝, 글, 번역할 글인가) 또는 None"""
    if i + 4 > len(d): return None
    n = W(d, i)
    if not (1 <= n <= 160 and i + 2 + 2 * n <= len(d)): return None
    ws = [W(d, i + 2 + 2 * k) for k in range(n)]
    if not all(w < 1792 or w == 0xF000 for w in ws): return None
    s = ''.join('⏎' if w == 0xF000 else ('　' if w == 32 else ch.get(w, '?')) for w in ws)
    real = len(re.findall('[\u3040-\u30ff\u4e00-\u9fff]', s))
    # 칸 채움(공백 3개 이상) 뒤에 또 글이 오면 앞 숫자 칸을 길이로 잘못 읽은 것(«《異端審問官　　　器…»)
    if re.search('[^⏎　]　{3,}[^　⏎]', s): return None
    if '⁂' in s or '（（' in s or re.search('アイウエオ|タチツテト|あいうえお|ガギグゲゴ|がぎぐげご|予約[０-９]', s): return None   # 그림 잡음·0 채움까지 읽음·이름 입력 글자판(번역 금지)
    text = real >= 4 or (real >= 3 and real >= len(s.replace('　', '').replace('⏎', '')) * 0.5)   # 능력치 많은 설명문도(«ＳＴＲ＋２４ ＤＥＸ＋５⏎★急所を狙う。»)
    # «ＳＴＲ　＋　３»·«〈VIT1〉〈VIT2〉＋９» 같은 능력치 줄 — 번역은 안 하지만 채움까지 소비
    stat = n >= 3 and 0 not in ws and re.search('[Ａ-Ｚ０-９〉]', s)
    if not (text or stat): return None
    return i + 2 + 2 * n, s, bool(text)


def pad_after(d, j):
    """뒤 채움 워드 수 — 0x0020(이름·설명) 또는 0x0000(시스템 문구 0x80 바이트 칸, 0x14800~)"""
    if j + 1 >= len(d): return 0, j
    f = W(d, j)
    if f not in (0x20, 0): return 0, j
    n = 0
    while j + 1 < len(d) and W(d, j) == f: n += 1; j += 2
    return n, j


def name_field(d, ch, nm):
    """이름 칸 = u16 n(1~8) + 글자 n + 0x0020 채움으로 꼭 8워드 — 무기·갑옷·반지·유닛 공통"""
    n = W(d, nm)
    if not 1 <= n <= 8 or nm + 18 > len(d): return None
    ws = [W(d, nm + 2 + 2 * k) for k in range(8)]
    if ws[0] in (0, 0x20) or not all(0 < w < 1792 for w in ws[:n]) or any(w != 0x20 for w in ws[n:]): return None
    s = ''.join('　' if w == 0x20 else ch.get(w, '?') for w in ws[:n])
    if not re.search('[\u3040-\u30ff\u4e00-\u9fffＡ-Ｚ]', s) or re.search('[⁂（〔［｛〈《『』【】》］×／：々]|ＳＴＲ|ＩＮＴ|ＤＥＸ|ＶＩＴ', s): return None   # 능력치 줄 앞 숫자 칸을 이름 길이로 읽은 것 거름
    return s


def records(d, ch):
    """이름 칸 + (있으면) 설명 — [이름 1+8워드] [머리 6워드(0x80xx·0x4438·0x2590 …)] [설명 u16 n + 글]
    설명 길이 = 이름 +30 (무기 0x3008·갑옷 0x10790·반지 0x11B28 에서 확인) · 유닛 이름은 설명 없음"""
    out = []; taken = set()
    for nm in range(0x800, len(d) - 18, 2):
        if nm in taken: continue
        s = name_field(d, ch, nm)
        if not s: continue
        out.append((nm, W(d, nm), 8, s, True)); taken.update(range(nm, nm + 18))
        c = cand(d, ch, nm + 30)
        if c:
            e, t, text = c; pad, _ = pad_after(d, e); n = (e - nm - 32) // 2
            out.append((nm + 30, n, n + pad, t, text)); taken.update(range(nm + 30, e))
    return out


def scan(d, ch):
    """(시작, 글자 수, 칸, 글) — 시작 = 길이 워드 자리 · 레코드 구조로 먼저, 나머지 구역은 짐작 검색"""
    R = records(d, ch); cov = bytearray(len(d))
    for a, n, cap, s, text in R: cov[a:a + 2 + 2 * n] = b'\1' * (2 + 2 * n)
    out = [(a, n, cap, s) for a, n, cap, s, text in R if text]
    i = 0x800                                 # 0x800 앞 = CMP 머리(항목 표)
    while i + 4 <= len(d):
        if cov[i]: i += 2; continue
        c = cand(d, ch, i)
        if c and not any(cov[i:c[0]]):
            if not c[2]:                      # 능력치 줄인데 바로 다음 워드에서 더 긴 진짜 글이 시작하면 앞 숫자 칸(«0003 0029 ＳＴＲ…»)
                nx = cand(d, ch, i + 2)
                if nx and nx[2] and nx[0] > c[0]: i += 2; continue
            e, s, text = c; pad, j = pad_after(d, e)
            if text and not 0x13800 <= i < 0x14000:   # 0x13800~0x13FFF = 글 아닌 그림 자료(가나 섞인 잡음만 나옴)
                out.append((i, (e - i - 2) // 2, (e - i - 2) // 2 + pad, s))
            i = j; continue
        i += 2
    out.sort()
    return out


def dc_table():
    t = {}
    for f in ('PARAMETA_text.tsv', '1ST_READ_text.tsv'):
        for l in open(DC + f, encoding='utf-8').read().splitlines()[1:]:
            r = l.split('\t')
            ja = r[4].replace('　', ''); ko = (r[5] if len(r) > 5 else '').strip()
            if len(ja) >= 2 and ko: t.setdefault(ja, ko)
    return t


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ch = charmap(); d = open(os.path.join(ROOT, 'work', 'disc1', 'PARAMETA.DAT'), 'rb').read()
    dc = dc_table(); keys = sorted(dc, key=len, reverse=True)
    U = collections.OrderedDict()
    for off, n, cap, s in scan(d, ch):
        u = U.setdefault(s, [[], cap]); u[0].append(off); u[1] = min(u[1], cap)
    rows = []; st = collections.Counter()
    for k, (s, (offs, cap)) in enumerate(U.items(), 1):
        key = s.replace('　', '').replace('⏎', '')
        ko = dc.get(key, ''); ref = []
        if ko: st['드캐 통째'] += 1
        else:
            rest = key
            for j in keys:
                if len(j) >= 3 and j in rest:
                    ref.append('%s=%s' % (j, dc[j])); rest = rest.replace(j, '')
            st['참고만' if ref else '새 번역'] += 1
        pos = '%X' % offs[0] + (' 외%d' % (len(offs) - 1) if len(offs) > 1 else '')
        rows.append('\t'.join(['P%04d' % k, pos, str(cap), s, ko, ' / '.join(ref)]))
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.startswith('bm_param_'): os.remove(os.path.join(OUT, f))
    files = []; cur = [HEAD]; size = len(HEAD.encode()) + 1
    for ln in rows:
        b = len(ln.encode()) + 1
        if size + b > LIMIT and len(cur) > 1: files.append(cur); cur = [HEAD]; size = len(HEAD.encode()) + 1
        cur.append(ln); size += b
    if len(cur) > 1: files.append(cur)
    for n, c in enumerate(files, 1):
        open(os.path.join(OUT, 'bm_param_%03d.tsv' % n), 'w', encoding='utf-8', newline='\n').write('\n'.join(c) + '\n')
    print('고유 문자열', len(rows), dict(st), '· 파일', len(files))


if __name__ == '__main__':
    main()

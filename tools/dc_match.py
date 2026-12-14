# -*- coding: utf-8 -*-
r"""드림캐스트판(bmadv-kr-patch) 번역을 새턴 메시지에 붙이기 (2026-12-14)
  DC 번역 줄(SCENARIO_text.tsv) → DC 대본에서 0xA0FF(줄바꿈)로 이어진 줄을 «메시지»로 묶음 →
  부호·공백·줄바꿈 뺀 원문으로 새턴 메시지(work/scen/msgs.tsv)와 맞춤
  → work/scen/dc_map.tsv (새턴 id · 맞춤 종류 · DC 원문 · DC 번역(줄은 \n))"""
import os, sys, re, collections, difflib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
DC = r'C:/claude/project/bmadv-kr-patch'


def dc_messages():
    d = open(DC + '/work/disc1/SCENARIO.DAT', 'rb').read()
    W = lambda o: d[o] | d[o + 1] << 8
    at = {}
    for l in open(DC + '/work/trans/SCENARIO_text.tsv', encoding='utf-8').read().splitlines()[1:]:
        k, n, c, offs, ja, ko = l.split('\t')
        for o in offs.split(','): at[int(o, 16)] = (int(n), ja, ko)
    starts = set(at)
    for o, (n, ja, ko) in at.items():
        e = o + 2 * n
        if W(e) == 0xA0FF and e + 2 in at: starts.discard(e + 2)
    msgs = []
    for o in sorted(starts):
        J = []; K = []; p = o
        while True:
            n, ja, ko = at[p]; J.append(ja); K.append(ko); e = p + 2 * n
            if W(e) == 0xA0FF and e + 2 in at: p = e + 2
            else: break
        msgs.append((o, J, K))
    return msgs


def norm(s):
    s = s.replace('{sp}', '').replace('\\n', '')
    s = re.sub(r'\{[0-9A-F]{4}\}', '＊', s)
    s = re.sub(r'【[^】]*】', '', s)
    s = s.replace('・', '').replace('…', '').replace('‥', '')
    s = s.translate(str.maketrans('ァィゥェォッャュョアイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲンガギグゲゴザジズゼゾダヂヅデドバビブベボパピプペポ',
                                  'ぁぃぅぇぉっゃゅょあいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをんがぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ'))
    return re.sub(r'[『』「」（）\s　、。，．！？!?]', '', s)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    M = dc_messages()
    idx = collections.defaultdict(list)
    for i, (o, J, K) in enumerate(M): idx[norm(''.join(J))].append(i)
    NK = [norm(''.join(J)) for o, J, K in M]
    bi = collections.defaultdict(set)
    for i, k in enumerate(NK):
        for j in range(len(k) - 1): bi[k[j:j + 2]].add(i)
    cache = {}

    def fuzzy(k):
        if k in cache: return cache[k]
        cnt = collections.Counter()
        for j in range(len(k) - 1):
            g = bi.get(k[j:j + 2])
            if g and len(g) < 400:
                for i in g: cnt[i] += 1
        best = (None, 0.0)
        for i, _ in cnt.most_common(12):
            r = difflib.SequenceMatcher(None, k, NK[i], autojunk=False).ratio()
            if r > best[1]: best = (i, r)
        cache[k] = best; return best

    S0 = [l.split('\t') for l in open(os.path.join(ROOT, 'work', 'scen', 'psi_msgs.tsv'), encoding='utf-8').read().splitlines()[1:]]
    seen = set(); S = []
    for r in S0:
        if r[5] in seen: continue
        seen.add(r[5]); S.append(r)
    out = []; st = collections.Counter(); miss = []
    for r in S:
        sid, kind, op, par, n, ja = r
        if kind != 'msg': out.append((ja, '선택지', '', '')); st['선택지'] += 1; continue
        k = norm(ja)
        if k in idx:
            i = idx[k][0]; out.append((ja, '일치', '\\n'.join(M[i][1]), '\\n'.join(M[i][2]))); st['일치'] += 1; continue
        i, sc = fuzzy(k)
        if sc >= 0.6:
            tag = '유사%d' % int(sc * 10); out.append((ja, tag, '\\n'.join(M[i][1]), '\\n'.join(M[i][2]))); st[tag] += 1
        else:
            miss.append(r); out.append((ja, '없음', '', '')); st['없음'] += 1
    with open(os.path.join(ROOT, 'work', 'scen', 'dc_map.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('ja\t맞춤\tdc_ja\tdc_ko\n')
        for x in out: f.write('\t'.join(x) + '\n')
    print('DC 메시지', len(M), '·', dict(st))
    uniq = collections.OrderedDict()
    for r in miss: uniq.setdefault(r[5], r)
    print('없음 고유', len(uniq))
    for s in list(uniq)[:40]: print(' ', s[:70])


if __name__ == '__main__':
    main()

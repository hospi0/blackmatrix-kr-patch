# -*- coding: utf-8 -*-
r"""드캐 «비슷한 줄» 번역(work/dc_sim/ko_NNN.tsv) 검사·정리 (2026-12-14, 하스피 «1,306줄은 새턴 번역 주면 알아서»)
  드캐 원문(bmadv_sim JP) 기준: 『』「」（）·{B000}{B001} 수 · 줄 폭 18칸(넘으면 공백·부호 뒤에서 다시 접음 — 드캐 빌더가 3줄마다 쪽 나눔)
  · 줄임표 … 한 칸 · 부호 뒤 공백 삭제 · 이름·용어 규칙(data/trans/name_rules.tsv)
  python tools/dc_sim_check.py → work/dc_sim/merged.tsv(id·KO, 정리본) + 문제 목록"""
import os, sys, re, glob, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import merge_scen as M, name_fix
W = 18


def wrap18(line, w=W):
    M.WIDTH = w
    r = M.wrap(line); M.WIDTH = W
    return r


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    P = {p['id']: p for p in json.load(open(os.path.join(ROOT, 'work', 'dc_sim', 'pairs.json'), encoding='utf-8'))}
    rules = name_fix.load_rules(); out = {}; bad = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'work', 'dc_sim', 'ko_0*.tsv'))):
        for l in open(f, encoding='utf-8').read().splitlines()[1:]:
            if not l.strip(): continue
            i, ko = l.split('\t')[:2]; jp = P[i]['dc']
            ko = re.sub(r'(…{2,}|\.{2,}|‥+)', '…', ko)
            ko = M.squeeze(ko); ko = name_fix.apply(jp, ko, rules)
            lines = []
            for x in ko.split('⏎'):
                if M.cells(x) > W:
                    ind = '　' if x.startswith('　') else ''
                    ws = wrap18(x.lstrip('　'), W - len(ind))
                    lines += [ws[0] if not ind else ind + ws[0]] + [ind + y for y in ws[1:]]
                else: lines.append(x)
            ko = '⏎'.join(lines); out[i] = ko
            for a, b in ('『』', '「」', '（）'):
                if jp.count(a) != ko.count(a) or jp.count(b) != ko.count(b): bad.append((i, '괄호 %s%s' % (a, b), jp, ko))
            for t in ('{B000}', '{B001}'):
                if jp.count(t) != ko.count(t): bad.append((i, '이름변수', jp, ko))
            if any(M.cells(x) > W for x in ko.split('⏎')): bad.append((i, '18칸 넘침(못 접음)', jp, ko))
            if re.search(r'[぀-ヺー-ヿ一-鿿]', ko): bad.append((i, '남은 일본어', jp, ko))
    open(os.path.join(ROOT, 'work', 'dc_sim', 'merged.tsv'), 'w', encoding='utf-8', newline='\n').write('id\tKO\n' + '\n'.join('%s\t%s' % kv for kv in sorted(out.items())) + '\n')
    print('번역', len(out), '/', len(P), '· 문제', len(bad))
    for b in bad[:40]: print('  ', b[0], b[1], '|', b[2][:40], '|', b[3][:50])


if __name__ == '__main__':
    main()

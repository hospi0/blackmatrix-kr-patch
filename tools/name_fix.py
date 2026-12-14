# -*- coding: utf-8 -*-
r"""이름 표기 고치기 — 새턴·드캐 공용 (2026-12-14, 하스피 «요하네 필리포 파르타 소녀, 사도기사 이단심문관 붙여 써, 드캐도»)
  규칙표 data/trans/name_rules.tsv : 원문 · 틀린 표기들(/) · 바른 표기
  원문(JP)에 그 낱말이 있는 줄에서만 KO 의 틀린 표기 → 바른 표기, 뒤 조사·서술격(이라/이야/이다…)을 받침에 맞춤
  python tools/name_fix.py <tsv> [JP열 KO열 (0부터, 기본 4 5)] → 제자리 고침(.bak 백업) + 바꾼 줄 수"""
import os, sys, re, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
RULES = os.path.join(ROOT, 'data', 'trans', 'name_rules.tsv')


def batchim(ch):
    o = ord(ch) - 0xAC00
    return 0 <= o < 11172 and o % 28 != 0


def rieul(ch):
    o = ord(ch) - 0xAC00
    return 0 <= o < 11172 and o % 28 == 8


PAIRS = [('은', '는'), ('이', '가'), ('을', '를'), ('과', '와'), ('이랑', '랑'), ('아', '야')]


def fix_josa(text, word):
    b = batchim(word[-1]); r = rieul(word[-1])
    def rep(m):
        j = m.group(1)
        if j in ('으로', '로'): return word + ('로' if (not b or r) else '으로')
        for a, c in PAIRS:
            if j in (a, c): return word + (a if b else c)
        return m.group(0)
    text = re.sub(re.escape(word) + r'(으로|로|이랑|랑|은|는|이|가|을|를|과|와|아|야)(?![가-힣])', rep, text)
    # 서술격: 받침 없는 이름 + 이라/이야/이다/이고/이지/이었/이여/이에요 → 이 빼기 · 받침 있는 이름 + 라/야/다… → 이 넣기
    if not b:
        text = re.sub(re.escape(word) + r'이(에요)', word + '예요', text)
        text = re.sub(re.escape(word) + r'이(라|야|다|고|지|었|여|며|나|든|란|래)', word + r'\1', text)
    else:
        text = re.sub(re.escape(word) + r'예요', word + '이에요', text)
        text = re.sub(re.escape(word) + r'(라고|라는|라면|란|야!|야\?|야…|다\.|다!)', word + r'이\1', text)
    return text


def load_rules(path=RULES):
    rules = []
    for l in open(path, encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t')
        if len(c) >= 3 and c[0] and c[2]: rules.append((c[0], [x for x in c[1].split('/') if x], c[2]))
    return rules


def apply(jp, ko, rules):
    for j, bads, good in rules:
        if j not in jp: continue
        for bad in sorted(bads, key=len, reverse=True):
            if bad in ko and not (good.startswith(bad) and good in ko and bad not in ko.replace(good, '')):
                ko = fix_josa(ko.replace(bad, good), good)
    return ko


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    path = sys.argv[1]; jc, kc = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (4, 5)
    rules = load_rules(); lines = open(path, encoding='utf-8').read().split('\n'); n = 0; ex = []
    for k, l in enumerate(lines):
        c = l.split('\t')
        if len(c) <= max(jc, kc) or k == 0: continue
        new = apply(c[jc], c[kc], rules)
        if new != c[kc]: ex.append((c[kc], new)); c[kc] = new; lines[k] = '\t'.join(c); n += 1
    if n:
        shutil.copy(path, path + '.bak_namefix'); open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    print(os.path.basename(path), '바꾼 줄', n)
    for a, b in ex[:6]: print('   ', a[:50], '→', b[:50])
    return n


if __name__ == '__main__':
    main()

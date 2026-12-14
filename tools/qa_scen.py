# -*- coding: utf-8 -*-
r"""새턴 대본 번역 TSV 전수 검사 (2026-12-14, 하스피 «병합 규칙에 따라 병합 · 용어·인물·말투 중구난방일 것»)
  python tools/qa_scen.py [번역 폴더=my files/번역] → work/review/qa_*.tsv + 요약
  검사: 형식 · 토큰({F100}{F101}·『』「」【】·화자 줄) · 줄 폭(본문 17칸, 선택지 항목 10칸) · 줄 수(예산 N줄, 화자 줄 제외 — 새턴 빌더에 쪽 나누기 없음)
        · 남은 가나·한자 · 한자 병기 «한글（漢字）» · 부호 뒤 공백 · 줄임표 꼴 · 반각 영숫자·부호(빌더가 전각으로)
        · 화자 이름 표기(data/names_ko.tsv = 드캐 표기 기준) · 『』 용어 대응 갈림 · 화자별 말투(반말/해요/하십시오) 분포
  ⛔ 용어·이름 갈림은 표로만 — 다수결 자동 통일 금지(정해 준 대로 고침) · 말투는 보고만"""
import os, sys, re, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'work', 'review'); WIDTH = 17; SEL_W = 10
PUNCT = '．，。、！？!?,.…'


def load(d):
    rows = []
    for f in sorted(glob.glob(os.path.join(d, 'bm_scen_0*.tsv'))):
        for l in open(f, encoding='utf-8-sig').read().splitlines()[1:]:
            if l: rows.append(l.split('\t') + [os.path.basename(f)])
    return rows


def norm_ell(s):
    return re.sub(r'(\.{2,}|…+|・{2,}|‥+)', '…', s)


def cells(s):
    s = norm_ell(s)
    s = re.sub(r'\{F10[01]\}', 'XXXXXXXX', s)      # 이름 변수 = 최대 8칸으로 셈
    return len(s)


def split_speaker(t):
    ls = t.split('⏎')
    if ls and re.fullmatch(r'【.*】', ls[0]): return ls[0][1:-1], ls[1:]
    return None, ls


def ending(line):
    s = re.sub(r'[\s…!?！？．.，,~～♪」』)）]+$', '', line)
    if not s: return None
    if re.search(r'(습니다|습니까|십시오|ㅂ니다|입니다|입니까|합니다|됩니다|십니까)$', s) or re.search(r'[니]다$', s) and re.search(r'(습|입|합|됩|갑|옵|랍|십)니다$', s): return '하십시오'
    if re.search(r'(요|죠|세요|에요|예요|군요|네요|지요|가요|나요|래요)$', s): return '해요'
    if re.search(r'(다|냐|니|지|야|어|아|해|자|군|네|걸|게|래|라|까|나|구나|잖아|거든|는데|ㄴ데|데)$', s): return '반말'
    return None


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'my files', '번역')
    R = load(src); os.makedirs(OUT, exist_ok=True)
    names = {}
    for l in open(os.path.join(ROOT, 'data', 'names_ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t')
        if len(c) >= 2 and c[1]: names[c[0]] = c[1]
    iss = collections.defaultdict(list)
    spk_var = collections.defaultdict(collections.Counter)
    term_var = collections.defaultdict(collections.Counter)
    tone = collections.defaultdict(collections.Counter); tone_ex = collections.defaultdict(list)
    for r in R:
        i, kind, pos, bud, jp, ko, fn = r
        add = lambda k, msg: iss[k].append((i, fn, msg, jp, ko))
        # 토큰
        for tok in ('{F100}', '{F101}'):
            if jp.count(tok) != ko.count(tok): add('토큰_이름변수', '%s 원문 %d 번역 %d' % (tok, jp.count(tok), ko.count(tok)))
        for a, b in ('『』', '「」'):
            if jp.count(a) != ko.count(a) or jp.count(b) != ko.count(b): add('토큰_괄호', '%s%s 원문 %d 번역 %d' % (a, b, jp.count(a), ko.count(a)))
        js, jl = split_speaker(jp); ks, kl = split_speaker(ko)
        if (js is None) != (ks is None): add('토큰_화자줄', '원문 화자 %s / 번역 화자 %s' % (js, ks))
        if js is not None and ks is not None: spk_var[js][ks] += 1
        # 줄 폭·줄 수
        if kind == '선택지':
            ji = jp.split('／'); ki = ko.split('／')
            if len(ji) != len(ki): add('선택지_개수', '원문 %d 번역 %d' % (len(ji), len(ki)))
            for x in ki:
                if cells(x) > SEL_W: add('선택지_칸넘침', '%s = %d칸' % (x, cells(x)))
        else:
            m = re.match(r'(\d+)줄', bud); nmax = int(m.group(1)) if m else 3
            if len(kl) > nmax: add('줄수_넘침', '%d줄 > %d' % (len(kl), nmax))
            for x in kl:
                if cells(x) > WIDTH: add('줄폭_넘침', '%d칸: %s' % (cells(x), x))
        # 글자
        if re.search(r'[぀-ヺー-ヿ]', ko): add('남은_가나', re.findall(r'[぀-ヺー-ヿ]+', ko)[:5])   # ・(30FB)는 글꼴 부호라 뺌
        han = re.findall(r'[一-鿿]+', ko)
        if han: add('남은_한자' if not re.search(r'[（(][一-鿿]+[）)]', ko) else '한자_병기', han[:5])
        if re.search(r'[%s] ' % re.escape(PUNCT), ko): add('부호뒤_공백', re.findall(r'.[%s] .' % re.escape(PUNCT), ko)[:3])
        if re.search(r'\.\.|‥|・・|……', ko): add('줄임표_꼴', re.findall(r'(\.{2,}|‥+|・{2,}|…{2,})', ko)[:3])
        if re.search(r'[A-Za-z0-9!?]', re.sub(r'\{F10[01]\}', '', ko)): add('반각_영숫자부호(빌더 전각)', re.findall(r'[A-Za-z0-9!?]+', re.sub(r'\{F10[01]\}', '', ko))[:5])
        # 『』 용어 대응
        jt = re.findall(r'『(.*?)』', jp); kt = re.findall(r'『(.*?)』', ko)
        if len(jt) == len(kt):
            for a, b in zip(jt, kt): term_var[a][b] += 1
        # 말투
        if js and kind != '선택지':
            for x in kl:
                e = ending(x)
                if e: tone[js][e] += 1; tone_ex[(js, e)].append(x)
    # 이름 표기 (드캐 기준 names_ko 와 다른 화자 표기)
    spk_rows = []
    for j, c in sorted(spk_var.items(), key=lambda x: -sum(x[1].values())):
        std = names.get(j, '')
        flag = ('갈림' if len(c) > 1 else '') + (' 기준과다름' if std and any(k != std for k in c) else '') + (' 기준없음' if not std else '')
        spk_rows.append('\t'.join([j, std, ' / '.join('%s×%d' % kv for kv in c.most_common()), flag.strip()]))
    open(os.path.join(OUT, 'qa_speaker.tsv'), 'w', encoding='utf-8', newline='\n').write('원문화자\t드캐기준\t번역표기(횟수)\t판정\n' + '\n'.join(spk_rows) + '\n')
    # 본문 속 이름(names_ko 기준): 원문에 이름이 있는데 번역에 기준 표기가 없는 줄
    bare = collections.defaultdict(list)
    for r in R:
        js, jl = split_speaker(r[4]); ks, kl = split_speaker(r[5]); body_j = '⏎'.join(jl); body_k = '⏎'.join(kl)
        for j, k in names.items():
            if len(j) >= 2 and j in body_j and k not in body_k: bare[j].append((r[0], body_j[:40], body_k[:40]))
    open(os.path.join(OUT, 'qa_name_body.tsv'), 'w', encoding='utf-8', newline='\n').write(
        '원문이름\t드캐기준\t어긋난줄수\t예(id 원문 → 번역)\n' + '\n'.join('%s\t%s\t%d\t%s' % (j, names[j], len(v), ' ｜ '.join('%s %s → %s' % x for x in v[:4])) for j, v in sorted(bare.items(), key=lambda x: -len(x[1]))) + '\n')
    # 용어
    trows = ['%s\t%d\t%s' % (j, sum(c.values()), ' / '.join('%s×%d' % kv for kv in c.most_common())) for j, c in sorted(term_var.items(), key=lambda x: -sum(x[1].values())) if len(c) > 1]
    open(os.path.join(OUT, 'qa_terms.tsv'), 'w', encoding='utf-8', newline='\n').write('원문『』용어\t횟수\t번역 갈림\n' + '\n'.join(trows) + '\n')
    # 말투
    tr = []
    for s, c in sorted(tone.items(), key=lambda x: -sum(x[1].values())):
        n = sum(c.values()); main = c.most_common(1)[0]
        mix = n - main[1]
        if n >= 5: tr.append('%s\t%d\t%s\t%s\t%s' % (s, n, ' / '.join('%s %d' % kv for kv in c.most_common()), '섞임 %d%%' % (100 * mix // n) if mix else '', ' ｜ '.join(x for e, _ in c.most_common()[1:] for x in tone_ex[(s, e)][:2])))
    open(os.path.join(OUT, 'qa_tone.tsv'), 'w', encoding='utf-8', newline='\n').write('화자\t줄수\t어미 분포\t섞임\t소수 어미 예\n' + '\n'.join(tr) + '\n')
    # 문제 목록
    with open(os.path.join(OUT, 'qa_issues.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('종류\tid\t파일\t내용\tJP\tKO\n')
        for k, v in iss.items():
            for i, fn, msg, jp, ko in v: f.write('%s\t%s\t%s\t%s\t%s\t%s\n' % (k, i, fn, msg, jp, ko))
    print('줄', len(R))
    for k, v in sorted(iss.items(), key=lambda x: -len(x[1])): print('  %-24s %d' % (k, len(v)))
    print('  화자 표기 갈림/기준과 다름', sum(1 for x in spk_rows if x.split('\t')[3]), '/', len(spk_rows))
    print('  본문 이름 기준 어긋남(이름 수)', len(bare), '줄', sum(len(v) for v in bare.values()))
    print('  『』 용어 갈림', len(trows))
    print('  말투 섞인 화자(5줄 이상)', sum(1 for x in tr if '섞임' in x), '/', len(tr))


if __name__ == '__main__':
    main()

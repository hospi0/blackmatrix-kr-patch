# -*- coding: utf-8 -*-
r"""공통 대사(드림캐스트판과 원문 완전 일치) → 새턴 한글 (2026-12-14, 하스피 «공통대사 다 넣고 PoC»)
  DC 번역 줄을 이어 붙임 → 표기 정규화(전각 부호 → 반각 표기, 부호 뒤 공백 삭제) → Kiwi 로 뺐던 띄어쓰기 되살림(tools/kiwi_respace.py)
  → 새턴 창에 줄 나눔(한 줄 17칸: 글자 1 · 반 칸 공백 0.5 · 들여쓰기 {sp} 는 원문 첫 줄 수만큼 줄마다) · 본문 줄 ≤ max(3, 원문 본문 줄)
  이름 줄 【…】 = data/names_ko.tsv · {F100}/{F101} 그대로 · 본문에 가나·한자 없는 메시지(・・・ 등)는 이름만 바꿈
  → data/ko_common.tsv (ja · ko · 상태 · dc_ja · dc_ko)"""
import os, sys, re, json, subprocess, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
KIWI = r'C:/claude/utils/kiwi-venv/Scripts/python'
WIDTH = 17


def names():
    return {r.split('\t')[0]: r.split('\t')[1] for r in open(os.path.join(ROOT, 'data', 'names_ko.tsv'), encoding='utf-8').read().splitlines()[1:]}


def norm_ko(s):
    s = s.replace('\\n', ' ').replace('\u3000', ' ')
    s = re.sub(r'(・|．){2,}|\.{2,}', '…', s)
    s = s.translate(str.maketrans('，．！？～（）：', ',.!?~():'))
    s = re.sub(r'…+', '…', s)
    s = re.sub(r'([,.!?…~)」』])\s+', r'\1', s)
    return re.sub(r'\s+', ' ', s).strip()


def cell(c): return 0.5 if c == ' ' else 1


def wrap(text, indent, maxl):
    lim = WIDTH - 0.5 * indent; lines = []; cur = ''
    for w in text.split(' '):
        while sum(map(cell, w)) > lim:                     # 낱말 하나가 줄보다 길면 자름
            if cur: lines.append(cur); cur = ''
            k = int(lim); lines.append(w[:k]); w = w[k:]
        t = (cur + ' ' + w) if cur else w
        if sum(map(cell, t)) <= lim: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines if len(lines) <= maxl else None


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    NM = names()
    S = [l.split('\t') for l in open(os.path.join(ROOT, 'work', 'scen', 'psi_msgs.tsv'), encoding='utf-8').read().splitlines()[1:]]
    D = {r.split('\t')[0]: r.split('\t') for r in open(os.path.join(ROOT, 'work', 'scen', 'dc_map.tsv'), encoding='utf-8').read().splitlines()[1:]}
    seen = set(); jobs = []
    for r in S:
        if r[1] != 'msg' or r[5] in seen: continue
        seen.add(r[5]); ja = r[5]; ls = ja.split('\\n')
        name = re.fullmatch(r'【([^】]*)】', ls[0]); body = ls[1:] if name else ls
        nko = None
        if name:
            n = name.group(1)
            if n.startswith('{'): nko = '【%s】' % n
            elif n in NM: nko = '【%s】' % NM[n]
            else: jobs.append((ja, None, '이름 없음:' + n, '', '')); continue
        bj = '\\n'.join(body)
        if not re.search(r'[ぁ-んァ-ヶ一-龯]', re.sub(r'【[^】]*】', '', bj)):
            if name: jobs.append((ja, (nko, body), '이름만', '', ''))
            continue
        d = D.get(ja)
        if not d or d[1] != '일치': continue
        jobs.append((ja, (nko, body), 'DC일치', d[2], d[3]))
    # 띄어쓰기 되살리기
    src = [norm_ko(j[4]) for j in jobs if j[2] == 'DC일치']
    tmp_in = os.path.join(ROOT, 'work', 'scen', '_kiwi_in.json'); tmp_out = os.path.join(ROOT, 'work', 'scen', '_kiwi_out.json')
    json.dump(src, open(tmp_in, 'w', encoding='utf-8'), ensure_ascii=False)
    nlist = sorted({v.replace(' ', '') for v in NM.values() if len(v.replace(' ', '')) >= 2})
    print(subprocess.run([KIWI, os.path.join(HERE, 'kiwi_respace.py'), tmp_in, tmp_out] + nlist, capture_output=True, text=True, encoding='utf-8').stdout.strip())
    sp = iter(json.load(open(tmp_out, encoding='utf-8')))
    out = []; st = collections.Counter()
    for ja, nb, tag, dja, dko in jobs:
        if tag.startswith('이름 없음'): out.append((ja, '', tag, dja, dko)); st['이름 없음'] += 1; continue
        nko, body = nb
        if tag == '이름만':
            ko = '\\n'.join(([nko] if nko else []) + body); out.append((ja, ko, tag, '', '')); st[tag] += 1; continue
        text = next(sp)
        indent = len(re.match(r'(\{sp\})*', body[0]).group(0)) // 4
        L = wrap(text, indent, max(3, len(body)))
        if L is None: out.append((ja, text, '넘침', dja, dko)); st['넘침'] += 1; continue
        ko = '\\n'.join(([nko] if nko else []) + ['{sp}' * indent + x for x in L])
        out.append((ja, ko, tag, dja, dko)); st[tag] += 1
    with open(os.path.join(ROOT, 'data', 'ko_common.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('ja\tko\t상태\tdc_ja\tdc_ko\n')
        for x in out: f.write('\t'.join(x) + '\n')
    print(dict(st))


if __name__ == '__main__':
    main()

# -*- coding: utf-8 -*-
r"""드림캐스트판 번역의 «칸 모자라 뺀 띄어쓰기» 되살리기 (2026-12-14, asuka kiwi_scan2.joins 규칙)
  조사·어미(J*/E*) 바로 뒤 체언·용언·부사·관형사 / «지+않·못·말» 자리에만 공백을 넣음(space() 통째 적용 금지 — 오탐)
  C:/claude/utils/kiwi-venv/Scripts/python tools/kiwi_respace.py 입력.json 출력.json [고유명사…]"""
import json, re, sys
from kiwipiepy import Kiwi
K = Kiwi()
SEG = re.compile(r'[가-힣]+(?:[가-힣 ]*[가-힣])?')
CONTENT = ('NN', 'NP', 'NR', 'VV', 'VA', 'MA', 'MM', 'XR', 'SL', 'SN', 'IC')


def joins(text):
    out = []
    for m in SEG.finditer(text):
        seg = m.group(0)
        try: toks = K.tokenize(seg)
        except Exception: continue
        for a, b in zip(toks, toks[1:]):
            if a.start + a.len != b.start: continue
            if seg[b.start - 1:b.start] == ' ' or seg[b.start:b.start + 1] == ' ': continue
            ta, tb = a.tag, b.tag
            ok = (ta.startswith('J') or ta.startswith('E')) and (tb.startswith(CONTENT) or (a.form == '지' and tb.startswith('VX') and b.form in ('않', '못', '말')))
            if ta == 'ETN' or b.form in ('하', '되', '시'): ok = False
            if ok: out.append(m.start() + b.start)
    return out


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    for w in sys.argv[3:]:
        try: K.add_user_word(w, 'NNP', 0)
        except Exception: pass
    L = json.load(open(src, encoding='utf-8')); out = []
    for s in L:
        js = set(joins(s))
        out.append(''.join((' ' if i in js else '') + c for i, c in enumerate(s)))
    json.dump(out, open(dst, 'w', encoding='utf-8'), ensure_ascii=False)
    print('줄', len(L), '· 바뀐 줄', sum(1 for a, b in zip(L, out) if a != b))

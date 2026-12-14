# -*- coding: utf-8 -*-
r"""SCENARIO.DAT 글 추출 — 해석기 문법(tools/psi.py) 기준 (2026-12-14, extract_scen.py 대신)
  → work/scen/psi_msgs.tsv : 키(항목:글시작16진) · 종류(msg/sel개수) · 명령 · 인자 · 워드 수 · ja(줄바꿈 \n · {sp} 반 칸 · {F1xx})"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import psi, scen, fontmap

def rows(path=None):
    d = open(path or os.path.join(ROOT, 'work', 'disc1', 'SCENARIO.DAT'), 'rb').read(); T = fontmap.table()
    for ei, blk, base in psi.entries(d):
        L, _, _ = psi.disasm(blk)
        for r in L:
            if r[0] == 'msg':
                yield ('%d:%X' % (ei, r[3]['t']), 'msg', '%02X' % r[3]['op'], r[3]['param'], (r[2] - r[3]['t']) // 2, scen.decode(blk, r[3]['t'], r[2], T))
            elif r[0] == 'sel':
                yield ('%d:%X' % (ei, r[3]['t']), 'sel%d' % r[3]['cnt'], '20', r[3]['tot'], r[3]['tot'], scen.decode(blk, r[3]['t'], r[2], T))

if __name__ == '__main__':
    R = list(rows())
    with open(os.path.join(ROOT, 'work', 'scen', 'psi_msgs.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('키\t종류\t명령\t인자\t워드\tja\n')
        for r in R: f.write('%s\t%s\t%s\t%d\t%d\t%s\n' % (r[0], r[1], r[2], r[3], r[4], r[5].replace('\n', '\\n')))
    u = len({r[5] for r in R})
    print('행', len(R), '· 고유 문장', u)

# -*- coding: utf-8 -*-
r"""새턴 대본 번역 TSV (2026-12-14, 하스피 «새턴 tsv 처음부터 다시 뽑아봐») — 해석기 문법 기준(tools/extract_psi.py)
  고유 문장 단위 · id S00001~ (처음 나온 순) · 위치 = 첫 «항목:글시작» 외 N · 예산 = 본문 줄·칸(한 줄 17칸, 이름 줄 별도)
  JP 표기: 줄바꿈 ⏎ · 줄 첫머리 반 칸 들여쓰기 {sp} 는 뺌(빌더가 원문대로 다시 넣음) · 줄 가운데 {sp} 는 반각 공백 · 이름 변수 {F100}/{F101} 그대로
  선택지: 항목을 ／ 로 이음(뒤 채움 공백 뺌), 예산 = N개·항목 칸
  → my files/tsv/bm_scen_NNN.tsv (18 KB 단위, 하스피 기준)"""
import os, sys, re, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import extract_psi
OUT = os.path.join(ROOT, 'my files', 'tsv'); LIMIT = 18 * 1024; WIDTH = 17
HEAD = 'id\t종류\t위치\t예산\tJP\tKO'


def jp_text(ja):
    ls = []
    for ln in ja.split('\n'):
        ln = re.sub(r'^(\{sp\})+', '', ln)
        ls.append(ln.replace('{sp}', ' '))
    return '⏎'.join(ls)


def write_split(stem, lines):
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.startswith(stem + '_'): os.remove(os.path.join(OUT, f))
    files = []; cur = [HEAD]; size = len(HEAD.encode()) + 1
    for ln in lines:
        b = len(ln.encode()) + 1
        if size + b > LIMIT and len(cur) > 1: files.append(cur); cur = [HEAD]; size = len(HEAD.encode()) + 1
        cur.append(ln); size += b
    if len(cur) > 1: files.append(cur)
    for i, c in enumerate(files, 1):
        open(os.path.join(OUT, '%s_%03d.tsv' % (stem, i)), 'w', encoding='utf-8', newline='\n').write('\n'.join(c) + '\n')
    return len(files)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    R = list(extract_psi.rows())
    where = collections.OrderedDict()
    for key, kind, op, par, n, ja in R: where.setdefault((kind, ja), []).append(key)
    lines = []; k = 0; st = collections.Counter()
    for (kind, ja), keys in where.items():
        k += 1; pos = keys[0] + (' 외%d' % (len(keys) - 1) if len(keys) > 1 else '')
        if kind == 'msg':
            ls = ja.split('\n'); name = bool(re.fullmatch(r'【[^】]*】', ls[0]))
            body = ls[1:] if name else ls
            bud = '%d줄·%d칸' % (max(3, len(body)), WIDTH)
            lines.append('\t'.join(['S%05d' % k, '대사', pos, bud, jp_text(ja), ''])); st['대사'] += 1
        else:
            cnt = int(kind[3:]); words = ja.replace('{sp}', '　')
            per = len(words) // cnt if cnt else 0
            items = [words[i * per:(i + 1) * per].rstrip('　') for i in range(cnt)]
            lines.append('\t'.join(['S%05d' % k, '선택지', pos, '%d개·%d칸' % (cnt, per), '／'.join(items), ''])); st['선택지'] += 1
    n = write_split('bm_scen', lines)
    print('행', len(lines), dict(st), '· 파일', n, '→', OUT)


if __name__ == '__main__':
    main()

# -*- coding: utf-8 -*-
r"""괄호 뒤·바꾼 용어 뒤 조사 짝 전수 검사(새턴·드캐, 2026-12-15 하스피 «괄호다음 조사 전수조사해» · «노예를 펫로도»)
  괄호(』」）)】) 바로 뒤 조사 → 괄호 안 마지막 한글의 받침과 대조. 용어 규칙 바른 표기 뒤도 같은 검사.
  → work/review/조사검사_1215.tsv"""
import os, sys, re, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import term_audit as TA

PAIRS = [('으로', '로'), ('이랑', '랑'), ('이나', '나'), ('이라', '라'), ('이여', '여'), ('은', '는'), ('이', '가'), ('을', '를'), ('과', '와'), ('아', '야')]


def jong(ch):
    if not ('가' <= ch <= '힣'): return None
    return (ord(ch) - 0xAC00) % 28


def expect(last, j):
    """last 글자 뒤 조사 j 가 맞는지 — (맞음?, 바른 것)"""
    b = jong(last)
    if b is None: return True, j
    for a, n in PAIRS:
        if j.startswith(a) or j.startswith(n):
            k = a if j.startswith(a) else n; rest = j[len(k):]
            if a == '으로': want = n if b in (0, 8) else a          # ㄹ 받침(8)·받침 없음 → 로
            elif a == '이' and k == '이' and rest[:1] in ('다', '었', '에', '야', '라', '며', '고', '지', '니', '여', '든', '면'): return True, j   # 이다·이에요 등은 따로
            else: want = n if b == 0 else a
            return k == want, want + rest
    return True, j


def scan(ko):
    out = []
    t = ko.replace('　', ' ')
    for m in re.finditer(r'([가-힣])([』」）)】]+)([가-힣]{1,4})', t):
        last, br, j = m.groups(); ok, fix = expect(last, j)
        if not ok: out.append((m.group(0), last + br + fix))
    return out


TERMS = ['펫', '요하네', '필리포', '파르타', '소녀', '사도기사', '이단심문관', '레브로브스', '루피루피', '쥬르', '바리엘', '일곱 대죄', '전생', '탐욕',
         '욕정의 거리', '폭식의 거리', '배덕의 거리', '안겔루스', '베길드', '카난', '몰록', '크레이쥬', '샴셸', '메피스토 펠레스', '아마겟돈', '요리장']


def scan_terms(ko):
    out = []; t = ko.replace('　', ' ')
    for term in TERMS:
        for m in re.finditer(re.escape(term) + r'([가-힣]{1,4})', t):
            j = m.group(1); ok, fix = expect(term[-1], j)
            # 용어 뒤가 조사가 아닌 낱말 이어짐(예: 요리장이 → 맞음) 판정은 expect 가 조사 꼴일 때만
            if not ok: out.append((m.group(0), term + fix))
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rows = list(TA.rows_ss()) + list(TA.rows_dc()); res = []
    for v, f, key, ja, ko in rows:
        for a, b in scan(ko): res.append((v, '괄호 뒤', f, key, a, b, ja, ko))
        for a, b in scan_terms(ko): res.append((v, '용어 뒤', f, key, a, b, ja, ko))
    p = os.path.join(TA.SS, 'work', 'review', '조사검사_1215.tsv')
    with open(p, 'w', encoding='utf-8-sig', newline='') as fo:
        w = csv.writer(fo, delimiter='\t'); w.writerow(['판', '종류', '파일', '키', '지금', '바른 꼴', '원문', '번역']); w.writerows(res)
    import collections
    print(collections.Counter((r[0], r[1]) for r in res), '→', p)
    for r in res: print(r[0], r[1], r[3], '|', r[4], '→', r[5])


if __name__ == '__main__':
    main()

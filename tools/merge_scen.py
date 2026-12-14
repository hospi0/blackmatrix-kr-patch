# -*- coding: utf-8 -*-
r"""새턴 대본 번역 병합 (2026-12-14, 하스피 «병합 규칙에 따라 병합») — my files/번역/bm_scen_*.tsv → data/trans/scen_ko.tsv
  자동 고침(사유별 기록 work/review/changes_scen.tsv):
    ① 괄호 복원: 원문 『』 자리를 번역자가 '…'/‘…’ 로 쓴 것 → 『』 (원문 『 수 = 번역 『 수 + 따옴표 쌍 수일 때만, 순서대로)
    ② 줄임표: …… / .. 이상 / ‥ → … 한 칸 (한국식, 전프로젝트 규칙) — ・ 연속(일기 지운 글씨)은 그대로
    ③ 부호 뒤 공백 삭제(．，。、！？!?,.…』」 뒤 반각·전각 공백) — 전프로젝트 빌더 규칙
    ⑤ 줄 폭 17칸 넘는 줄은 끝 낱말을 다음 줄로 밀어 다시 접기(공백에서만, 글자 자르기 없음) — 줄 수가 예산을 넘으면 쪽 나누기 대상(빌더)
    ④ 손 고침 data/trans/scen_manual.tsv (id → KO 통째) 가 있으면 마지막에 덮음
  ⛔ 이름·용어·말투는 안 건드림(정해 준 표 data/trans/scen_terms.tsv 가 생기면 그때 치환 — 원문에 그 낱말이 있는 줄만, 조사 받침 교정)
  반각 영숫자·부호 → 전각은 적재기(빌더)에서."""
import os, sys, re, glob, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import name_fix
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'my files', '번역')
OUT = os.path.join(ROOT, 'data', 'trans', 'scen_ko.tsv'); LOG = os.path.join(ROOT, 'work', 'review', 'changes_scen.tsv')
MANUAL = os.path.join(ROOT, 'data', 'trans', 'scen_manual.tsv'); TERMS = os.path.join(ROOT, 'data', 'trans', 'scen_terms.tsv')
QUOTE = re.compile(r"[‘'](.+?)[’']")


WIDTH = 17


def cells(s):
    return len(re.sub(r'\{F10[01]\}', 'XXXXXXXX', s))      # 이름 변수 = 최대 8칸


PUNCT = ',.!?:;)]}\'"~、。，．！？：；）］｝」』】〉》”’…‥・·～〜♪♥'   # 전프로젝트 표준 부호 목록(feedback_no_space_after_punct)


def squeeze(t):
    """부호 바로 뒤 공백 1칸(반각·전각) 삭제 — 2칸 이상 이어진 채움 공백은 둠"""
    return re.sub('([' + re.escape(PUNCT) + '])[ 　](?![ 　])', r'\1', t)


def tokens(text):
    """끊을 수 있는 조각 — 공백 뒤·부호 뒤에서 나눔. (조각, 앞에 공백 있었나)"""
    out = []; cur = ''; sp = False
    for ch in text:
        if ch == ' ':
            if cur: out.append((cur, sp)); cur = ''
            sp = True; continue
        cur += ch
        if ch in PUNCT and ch not in '・':
            out.append((cur, sp)); cur = ''; sp = False
    if cur: out.append((cur, sp))
    # 닫는 부호만 남은 조각은 앞 조각에 붙임
    res = []
    for t, s in out:
        if res and not s and all(c in PUNCT for c in t): res[-1] = (res[-1][0] + t, res[-1][1])
        else: res.append((t, s))
    return res


def wrap(text):
    lines = []; cur = ''
    for t, s in tokens(text):
        piece = (' ' if s and cur else '') + t
        if cur and cells(cur + piece) > WIDTH: lines.append(cur); cur = t
        else: cur += piece
    if cur: lines.append(cur)
    return lines


def reflow(ko, nmax):
    """본문 줄이 17칸을 넘으면 ①넘친 줄 끝 조각을 다음 줄로 밀기 ②그래도 줄 수 > nmax 면 문단 통째로 꽉 채워 접기. (새 글, 못 접은 줄 수)"""
    ls = ko.split('⏎'); head = []
    if ls and re.fullmatch(r'【.*】', ls[0]): head, ls = ls[:1], ls[1:]
    if all(cells(x) <= WIDTH for x in ls): return ko, 0
    out = []; carry = ''
    for x in ls:
        x = (carry + (' ' if carry and not carry[-1] in PUNCT else '') + x) if carry else x; carry = ''
        if cells(x) > WIDTH:
            w = wrap(x); out.append(w[0]); carry = ' '.join(w[1:]) if len(w) > 1 else ''
        else: out.append(x)
    if carry: out += wrap(carry)
    if len(out) > nmax:
        joined = ''
        for x in ls: joined += ('' if not joined or joined[-1] in PUNCT else ' ') + x
        full = wrap(joined)
        if len(full) < len(out): out = full
    out = [squeeze(x) for x in out]
    return '⏎'.join(head + out), sum(1 for x in out if cells(x) > WIDTH)

def has_batchim(ch):
    o = ord(ch) - 0xAC00
    return 0 <= o < 11172 and o % 28 != 0


def fix_josa(text, word):
    """word 바로 뒤 조사를 받침에 맞춤"""
    b = has_batchim(word[-1]) if word else False
    pairs = [('은', '는'), ('이', '가'), ('을', '를'), ('과', '와'), ('으로', '로'), ('이랑', '랑'), ('아', '야')]
    def rep(m):
        j = m.group(1)
        for a, c in pairs:
            if j in (a, c): return word + (a if b else c)
        return m.group(0)
    return re.sub(re.escape(word) + r'(은|는|이|가|을|를|과|와|으로|로|이랑|랑)(?![가-힣])', rep, text)


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rows = []
    for f in sorted(glob.glob(os.path.join(SRC, 'bm_scen_0*.tsv'))):
        for l in open(f, encoding='utf-8-sig').read().splitlines()[1:]:
            if l: rows.append(l.split('\t'))
    manual = {}
    if os.path.exists(MANUAL):
        for l in open(MANUAL, encoding='utf-8').read().splitlines()[1:]:
            c = l.split('\t')
            if len(c) >= 2: manual[c[0]] = c[1]
    terms = []
    if os.path.exists(TERMS):
        for l in open(TERMS, encoding='utf-8').read().splitlines()[1:]:
            c = l.split('\t')
            if len(c) >= 3 and c[0] and c[2]: terms.append((c[0], [x for x in c[1].split('/') if x], c[2]))   # 원문 · 틀린 표기들 · 바른 표기
    rules = name_fix.load_rules()
    spk = {}
    for l in open(os.path.join(ROOT, 'data', 'names_ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t')
        if len(c) >= 2 and c[1]: spk[c[0]] = c[1]
    log = []; st = collections.Counter()
    for r in rows:
        i, jp, ko = r[0], r[4], r[5]; o = ko
        # ① 괄호 복원
        need = jp.count('『') - ko.count('『')
        if need > 0:
            qs = QUOTE.findall(ko)
            if len(qs) == need:
                ko = QUOTE.sub(lambda m: '『%s』' % m.group(1), ko); st['괄호 복원'] += 1; log.append((i, '괄호 복원', o, ko)); o = ko
        need = jp.count('「') - ko.count('「')
        if need > 0:
            dq = re.findall(r'[“"](.+?)[”"]', ko)
            if len(dq) == need:
                ko = re.sub(r'[“"](.+?)[”"]', lambda m: '「%s」' % m.group(1), ko); st['낫표 복원'] += 1; log.append((i, '낫표 복원', o, ko)); o = ko
        # ② 줄임표 (원문이 ・ 뿐인 줄은 그대로)
        if True:                              # ・ 연속은 일기 «지운 글씨»라 그대로(번역도 ・ 로 둠), … 여러 개·마침표 2개 이상·‥ 만 합침
            ko2 = re.sub(r'(…{2,}|\.{2,}|‥+)', '…', ko)
            if ko2 != ko: st['줄임표'] += 1; log.append((i, '줄임표', ko, ko2)); ko = ko2
        # ②-2 한글 사이 가운뎃점 = 원문처럼 붙여 «・» (폭식의 거리・카난)
        ko2 = re.sub(r'(?<=[가-힣]) ?[·・] ?(?=[가-힣])', '・', ko)
        if ko2 != ko: st['가운뎃점'] += 1; log.append((i, '가운뎃점', ko, ko2)); ko = ko2
        # ③ 부호 뒤 공백
        ko2 = squeeze(ko)
        if ko2 != ko: st['부호 뒤 공백'] += 1; log.append((i, '부호 뒤 공백', ko, ko2)); ko = ko2
        # 이름·용어 규칙(data/trans/name_rules.tsv, 하스피가 정한 것만 — 원문에 그 낱말 있는 줄, 조사·서술격 받침 교정)
        ko2 = name_fix.apply(jp, ko, rules)
        if ko2 != ko: st['이름·용어'] += 1; log.append((i, '이름·용어', ko, ko2)); ko = ko2
        # 화자 줄 = data/names_ko.tsv 기준 표기
        if jp.startswith('【') and ko.startswith('【'):
            js = jp[1:jp.index('】')]; ks = ko[1:ko.index('】')] if '】' in ko else ''
            if js in spk and spk[js] != ks:
                ko2 = '【%s】' % spk[js] + ko[ko.index('】') + 1:]; st['화자 표기'] += 1; log.append((i, '화자 표기', ko, ko2)); ko = ko2
        if r[1] != '선택지':                  # ⑤ 줄 폭 17 넘으면 다시 접기(공백에서만) — 내용은 그대로
            m = re.match(r'(\d+)줄', r[3]); ko2, bad = reflow(ko, int(m.group(1)) if m else 3)
            if ko2 != ko: st['다시 접기'] += 1; log.append((i, '다시 접기', ko, ko2)); ko = ko2
        if i in manual and manual[i] != ko: st['손 고침'] += 1; log.append((i, '손 고침', ko, manual[i])); ko = manual[i]
        r[5] = ko
    os.makedirs(os.path.dirname(OUT), exist_ok=True); os.makedirs(os.path.dirname(LOG), exist_ok=True)
    open(OUT, 'w', encoding='utf-8', newline='\n').write('id\t종류\t위치\t예산\tJP\tKO\n' + '\n'.join('\t'.join(r[:6]) for r in rows) + '\n')
    open(LOG, 'w', encoding='utf-8', newline='\n').write('id\t사유\t전\t후\n' + '\n'.join('\t'.join(x) for x in log) + '\n')
    print('병합', len(rows), '줄 →', OUT); print(dict(st))


if __name__ == '__main__':
    main()

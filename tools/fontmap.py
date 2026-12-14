# -*- coding: utf-8 -*-
r"""폰트 번호 → 문자 표 만들기 (2026-12-14)
  0~303  부호·영숫자·가나 = 시트 그림을 보고 손으로 박은 표(50음 순, 빈 칸 = 소용돌이 그림)
  304~1583 한자 = ocrmap 모양 대조 + SJIS 오름차순 DP(work/font/kanji_dp.txt) — 1553~1583 은 4배 그림 보고 손으로
  1584~1743 = 정렬 안 된 추가 한자(4배 그림 보고 손으로) · 1744~1753 작은 숫자 · 1754~1791 빈 칸(소용돌이)
  python tools/fontmap.py → data/charmap.tsv (번호 10진 · 16진 · 문자)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SW = '⁂'   # 빈 칸(소용돌이) 표시
SYM = ('（〔［｛〈《「『【' + SW * 7 + '、。，．？！）〕］｝〉》」』】…　・：々ー／～＋−×＝↑↓→←％'
       '０１２３４５６７８９ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ'
       'ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ’”')
HIRA = ('あいうえおかきくけこさしすせそ' + SW + 'たちつてとなにぬねのはひふへほ' + SW +
        'まみむめもやゆよらりるれろわをん' + 'がぎぐげござじずぜぞだぢづでど' + SW +
        'ばびぶべぼぱぴぷぺぽ')
# 186~191 특수 그림(★·STR·INT), 192~200 작은 히라가나, 201 빈, 202~206 특수(VIT·DEX·말 그림), 207 빈
SMALLH = 'ぁぃぅぇぉっゃゅょ'
KATA = ('アイウエオカキクケコサシスセソ' + SW + 'タチツテトナニヌネノハヒフヘホ' + SW +
        'マミムメモヤユヨラリルレロワヲン' + 'ガギグゲゴザジズゼゾダヂヅデド' + SW +
        'バビブベボパピプペポ' + SW)
# 283~286 특수(DATE·TIME), 287 빈
SMALLK = 'ァィゥェォッャュョヵヶ〇▼△■ヴ'
L2 = '傲冤夥彷徨悸慄懺戮拗掟毟烙痒痺瞼綺罠蠅裔詭謗謳賤贄贖鉈靱饉騙遙'          # 1553~1583
EXTRA = ('了虚六越英快祝衝漆蛇木杖銀絹祭衣爪熟睡麻凍凝弦酒粘豆粉喚削潜践虹尻草囲逢緊賭剤殊勲誠索征溢軟'
         '遂棺殖墜韻漢凶譲納棄称浄哀暇寂罵丁飯癒把諸錫儂慎筈蘇悶輝憑層捜緑矢響賢博孤盟議宜威尚肖沙汰'
         '否灰巡塵芥拮狼劫莫巣窟躯壮掘戒易奸燻均盤廃墟帯唸換鋭焼飽呆歴史匹騎乾燥砂漠駆跋扈誌貢献哺乳涜'
         '補催読撫朝鰹松茸昆布叔喪観蔑贈償範狭弾柱茎氷僧')                    # 1584~1743
SPECIAL = {186: '★', 187: '〈STR1〉', 188: '〈STR2〉', 189: '〈INT1〉', 190: '〈INT2〉',
           202: '〈VIT1〉', 203: '〈VIT2〉', 204: '〈DEX1〉', 205: '〈DEX2〉', 206: '〈馬〉',
           283: '〈DATE1〉', 284: '〈DATE2〉', 285: '〈TIME1〉', 286: '〈TIME2〉'}


# DC 원문 줄 맞춤 투표(work/vote_dc.py)로 고친 칸 — 그림 확인 후(喜483·産749·贄1577·焼1701 은 그림이 맞아 유지)
FIX = {331: '一', 349: '噂', 472: '関', 656: '悟', 726: '裁', 732: '作', 868: '順', 890: '招', 926: '深',
       1001: '選', 1053: '揃', 1064: '駄', 1080: '題', 1198: '等', 1203: '逃', 1233: '任', 1254: '倍',
       1313: '怖', 1472: '揺', 689: '購', 1474: '溶', 1536: '連', 1642: '衰'}


def table():
    T = {}
    for i, c in enumerate(SYM): T[i] = c
    assert len(SYM) == 112, len(SYM)
    for i, c in enumerate(HIRA): T[112 + i] = c
    assert 112 + len(HIRA) == 186, 112 + len(HIRA)
    for i, c in enumerate(SMALLH): T[192 + i] = c
    T[191] = T[201] = T[207] = SW
    for i, c in enumerate(KATA): T[208 + i] = c
    assert 208 + len(KATA) == 283, 208 + len(KATA)
    T[287] = SW
    for i, c in enumerate(SMALLK): T[288 + i] = c
    assert 288 + len(SMALLK) == 304
    dp = open(os.path.join(ROOT, 'work', 'font', 'kanji_dp.txt'), encoding='utf-8').read()
    for i in range(304, 1553): T[i] = dp[i - 304]
    assert len(L2) == 31 and len(EXTRA) == 160, (len(L2), len(EXTRA))
    for i, c in enumerate(L2): T[1553 + i] = c
    for i, c in enumerate(EXTRA): T[1584 + i] = c
    for i in range(10): T[1744 + i] = '〈%d〉' % (i + 1)
    for i in range(1754, 1792): T[i] = SW
    T.update(SPECIAL); T.update(FIX)
    return T


def main():
    T = table()
    with open(os.path.join(ROOT, 'data', 'charmap.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('번호\t16진\t문자\n')
        for i in sorted(T): f.write('%d\t%04X\t%s\n' % (i, i, T[i]))
    # 1수준 구간 SJIS 오름차순 검사
    prev = 0; bad = []
    for i in list(range(304, 1553)) + list(range(1553, 1584)):
        if i == 1642: continue
        s = int.from_bytes(T[i].encode('cp932'), 'big')
        if s <= prev and i != 1553: bad.append((i, T[i]))
        prev = s
    print('글자', len(T), '· 순서 어긋남', bad)


if __name__ == '__main__':
    main()

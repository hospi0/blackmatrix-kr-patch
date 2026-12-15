# -*- coding: utf-8 -*-
r"""«SEGA SATURN SCR» 화면 그림 한글화 (2026-12-14 밤) — 검은 화면 문구·장 끝 화면 등
  구조(tools/scr.py): 머리 0x20 부터 구역 표 [u32 위치 · u32 크기 · 8 B] — 0 맵(+0x10, 64×64 u16, 값 = 칸 번호×2) ·
       1 칸(+0x10 머리, 8×8 256색 64 B) · 2 팔레트(+0x10, 256색) · 3 = 칸 수×2 바이트(전부 0). 구역은 차례로 붙어 있음
       → 칸 수가 바뀌면 2·3 구역을 옮기고 표 위치·크기 고침. 슬롯(MAP.DAT 항목 크기) 안이어야 함
  그리기: 원문 글 줄(행 투영으로 나눔)마다 «지우고(바탕색) → 같은 왼쪽·세로 가운데에 한글 한 줄»
          글꼴 나눔명조 ExtraBold, 4배 초과 표본 → 덮인 비율을 원문 글자가 쓰던 회색 사다리(바탕~최대 밝기)의 가장 가까운 색 번호로
          크기 = 원문 줄 잉크 높이에 «가» 잉크 높이를 맞춤(화면당 한 크기) · 화면 폭 316 넘으면 줄임
  python tools/gfx_scr.py [항목 …] → 미리보기 work/check/그림미리보기_화면_<항목>.png (원문|한글, 2배) — 파일은 안 씀
  apply(files) 는 build.py 에서"""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import scr
from PIL import Image, ImageDraw, ImageFont
DISC = os.path.join(ROOT, 'work', 'disc1')
MYEONG = r'C:\claude\utils\font\nanum-myeongjo\NanumMyeongjoExtraBold.ttf'
GOTHIC = r'C:\claude\utils\font\nanum-gothic\NanumGothic.ttf'
GOTHIC_B = r'C:\claude\utils\font\nanum-gothic\NanumGothicExtraBold.ttf'
GO = {'font': GOTHIC, 'stroke': 0}                                     # 경고 화면: 가는 고딕(원문)
WARN_TAIL = 'L버튼이나 R버튼을 누른 채로 리셋⏎버튼을 누르면 세가새턴 본체의 저장⏎데이터 관리 화면으로 넘어갑니다.'
VIS = (320, 240)

# (파일, 항목, KO 줄 ⏎) — 원문 잉크 줄 수와 KO 줄 수가 같아야 함
JOBS = [
    ('MAP.DAT', 690, '다음 날'), ('MAP.DAT', 691, '사흘 뒤'), ('MAP.DAT', 692, '그로부터 사흘 뒤'), ('MAP.DAT', 693, '일주일 뒤'),
    ('MAP.DAT', 719, '제1장⏎완'), ('MAP.DAT', 720, '제2장⏎「골고다 감옥」⏎완'), ('MAP.DAT', 721, '제3장⏎「태양의 신전」⏎완'),
    ('MAP.DAT', 722, '제4장⏎「탐욕의 거리」⏎완'), ('MAP.DAT', 723, '제5장⏎「폭식의 거리 카난」⏎완'),
    ('MAP.DAT', 724, '제6장⏎「나르시스·테제타의⏎언덕을 넘어서…」⏎완'), ('MAP.DAT', 725, '제7장⏎「두 평등의 거리」⏎완'),
    ('MAP.DAT', 726, '제8장⏎「노예의 땅·노아」⏎완'), ('MAP.DAT', 727, '제9장⏎「부활의 혼」⏎완'), ('MAP.DAT', 728, '종장⏎「종말로의 인도…」⏎완'),
    ('SYSTEM.DAT', 0xAD800, '주인님을 골라 주세요'),
    ('SYSTEM.DAT', 0x800, '<경고>⏎본체RAM의 백업 준비가 아직 되어⏎있지 않습니다.⏎(초기화되어 있지 않습니다.)⏎' + WARN_TAIL, GO),
    ('SYSTEM.DAT', 0xA000, '<경고>⏎카트리지RAM의 백업 준비가 아직⏎되어 있지 않습니다.⏎(초기화되어 있지 않습니다.)⏎' + WARN_TAIL, GO),
    ('SYSTEM.DAT', 0x13800, '<경고>⏎이대로 게임을 시작하면 기록을⏎저장할 수 없습니다.⏎필요한 빈 용량은 60입니다.⏎' + WARN_TAIL
     + '⏎스타트 버튼을 누르면 게임을⏎시작합니다.', GO),
    ('MAP.DAT', 695, '', {'regions': [
        ((70, 15, 250, 37), '장작 패기 조작 설명', {'font': GOTHIC_B, 'stroke': 0, 'center': True}),
        ((195, 52, 282, 68), '도끼를 치켜든다', GO), ((165, 90, 252, 108), '도끼를 내리친다', GO), ((118, 130, 206, 148), '도끼를 치켜든다', GO),
        ((222, 134, 296, 148), '：게임 시작', GO),
        ((58, 158, 298, 188), 'A버튼과 C버튼을 번갈아 연타하면⏎도끼를 치켜드는 SPEED가 올라갑니다.', GO),
        ((58, 196, 298, 214), 'B버튼으로 주인공이 도끼를 내리칩니다.', GO)]}),
    ('MAP.DAT', 701, '', {'regions': [
        ((65, 22, 255, 45), '낚시 게임 조작 설명', {'font': GOTHIC_B, 'stroke': 0, 'center': True}),
        ((208, 57, 242, 82), '결정⏎연사', GO), ((170, 115, 202, 142), '결정⏎연사', GO), ((222, 125, 296, 140), '：게임 시작', GO),
        ((80, 150, 298, 168), '이 표시가 주인공 머리 위에 뜬 순간', GO), ((70, 169, 298, 186), '타이밍 좋게 A나 C버튼을 누르자!!', GO),
        ((50, 189, 298, 218), '제한 시간 안에 A나 C버튼을 마구⏎연사해서 게이지를 모으자!!', GO)]}),
    ('MAP.DAT', 707, '', {'regions': [
        ((25, 22, 295, 46), '쥐 숫자 맞히기 게임 조작 설명', {'font': GOTHIC_B, 'stroke': 0, 'center': True}),
        ((30, 67, 84, 98), '상하⏎숫자 선택', GO), ((245, 74, 274, 90), '결정', GO), ((180, 142, 209, 160), '결정', GO),
        ((222, 123, 308, 145), '：게임 시작', GO), ((40, 182, 282, 200), '화면 안을 뛰어다니는 쥐의 수를 맞히자!!', GO)]}),
    ('MAP.DAT', 713, '', {'regions': [
        ((60, 17, 262, 37), '두더지 잡기 조작 설명', {'font': GOTHIC_B, 'stroke': 0, 'center': True}),
        ((211, 51, 250, 66), '로 친다', dict(GO, size=11)), ((231, 66, 270, 82), '로 친다', dict(GO, size=11)), ((251, 81, 292, 97), '로 친다', dict(GO, size=11)),
        ((51, 99, 90, 114), '로 친다', dict(GO, size=11)), ((71, 114, 110, 130), '로 친다', dict(GO, size=11)), ((91, 130, 130, 146), '로 친다', dict(GO, size=11)),
        ((220, 141, 292, 155), '：게임 시작', GO),
        ((18, 158, 250, 186), '위 그림처럼 두더지가 나오는 위치에 따라⏎치는 버튼이 정해져 있습니다.', GO),
        ((18, 194, 306, 211), '제한 시간 안에 더 많은 두더지를 쳐 주세요.', GO)]}),
]
JOBS = [j if len(j) == 4 else j + ({},) for j in JOBS]


class Screen:
    def __init__(self, m, s, slot):
        self.m, self.s, self.slot = m, s, slot
        self.sec = scr.sections(m, s)
        self.mp = np.array(struct.unpack_from('>4096H', m, self.sec[0][0] + 0x10)).reshape(64, 64)
        c0 = self.sec[1][0] + 0x10; n = (self.sec[1][1] - 0x10) // 64
        self.cells = np.frombuffer(m[c0:c0 + 64 * n], np.uint8).reshape(n, 8, 8)
        self.pal = np.array(struct.unpack_from('>256H', m, self.sec[2][0] + 0x10))
        img = np.zeros((512, 512), np.uint8)
        for cy in range(64):
            for cx in range(64): img[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8] = self.cells[self.mp[cy, cx] >> 1]
        self.img = img

    def lum(self, i):
        e = int(self.pal[i]); return 0.3 * (e & 31) + 0.59 * (e >> 5 & 31) + 0.11 * (e >> 10 & 31)

    def encode(self, img):
        """새 512×512 색 번호 → 바뀐 항목 바이트(같은 슬롯 크기). 칸 0 은 원래 칸 0 그대로 먼저"""
        cells = [self.cells[0].tobytes()]; idx = {cells[0]: 0}; mp = np.zeros((64, 64), np.uint16)
        for cy in range(64):
            for cx in range(64):
                b = img[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8].tobytes()
                if b not in idx: idx[b] = len(cells); cells.append(b)
                mp[cy, cx] = idx[b] * 2
        n = len(cells); s = self.s; m = self.m
        head = bytearray(m[s:s + self.sec[0][0] - s])
        sec0 = m[self.sec[0][0]:self.sec[0][0] + 0x10] + struct.pack('>4096H', *mp.reshape(-1))
        sec1 = m[self.sec[1][0]:self.sec[1][0] + 0x10] + b''.join(cells)
        sec2 = bytearray(m[self.sec[2][0]:self.sec[2][0] + self.sec[2][1]])
        struct.pack_into('>256H', sec2, 0x10, *(int(v) for v in self.pal))       # 안 바꿨으면 원본 그대로(전투 카드만 글자 색을 다시 짬)
        sec2 = bytes(sec2)
        sec3 = bytes(2 * n)
        assert not any(m[self.sec[3][0]:self.sec[3][0] + self.sec[3][1]]) and self.sec[3][1] == 2 * len(self.cells)
        body = bytearray(head); pos = []
        for sc in (sec0, sec1, sec2, sec3): pos.append((len(body), len(sc))); body += sc
        for k, (o, l) in enumerate(pos): struct.pack_into('>II', body, 0x20 + 16 * k, o, l)
        if len(body) > self.slot: raise ValueError('칸 %d(원래 %d) — %d B > 슬롯 %d B' % (n, len(self.cells), len(body), self.slot))
        return bytes(body) + bytes(self.slot - len(body)), n


def ink_lines(a, bg):
    """보이는 영역의 글 줄(행 투영) → [(y0, y1, x0, x1)]"""
    ink = a != bg; rows = np.where(ink.any(1))[0]; out = []
    if not len(rows): return out
    start = prev = rows[0]
    for r in list(rows[1:]) + [10 ** 6]:
        if r > prev + 2:
            cols = np.where(ink[start:prev + 1].any(0))[0]; out.append((start, prev, cols[0], cols[-1])); start = r
        prev = r
    # 줄 간격이 좁아 두 줄이 붙은 덩어리(경고 화면) → 보통 줄 높이의 1.6배 넘으면 가운데 쪽 가장 빈 행에서 나눔
    while True:
        hs = sorted(y1 - y0 + 1 for y0, y1, _, _ in out); typ = hs[len(hs) // 2]
        big = [i for i, (y0, y1, _, _) in enumerate(out) if y1 - y0 + 1 > 1.6 * typ]
        if not big or typ < 6: return out
        i = big[0]; y0, y1, _, _ = out[i]; cnt = ink[y0:y1 + 1].sum(1); h = y1 - y0 + 1
        cut = y0 + h // 4 + int(cnt[h // 4:h - h // 4].argmin())
        parts = []
        for a, b in ((y0, cut - 1), (cut + 1, y1)):
            rr = np.where(ink[a:b + 1].any(1))[0]; a, b = a + rr[0], a + rr[-1]
            cols = np.where(ink[a:b + 1].any(0))[0]; parts.append((a, b, cols[0], cols[-1]))
        out[i:i + 1] = parts


def ramp(S, a, bg):
    used = np.unique(a[a != bg]); L = {int(i): S.lum(int(i)) for i in list(used) + [bg]}
    lo, hi = L[bg], max(L.values())
    return lo, hi, L


_cmap = {}


def check_glyphs(font, text):
    """글꼴에 없는 글자는 □ 로 찍힘(나눔명조에 ・ 없음) — 그리기 전에 막음"""
    from fontTools.ttLib import TTFont
    if font not in _cmap: _cmap[font] = set(TTFont(font).getBestCmap())
    miss = [c for c in text if c not in ' ⏎' and ord(c) not in _cmap[font]]
    if miss: raise ValueError('글꼴에 없는 글자 %r' % ''.join(miss))


def draw(S, ko, font=MYEONG, stroke=0.5, regions=None, size_max=None, **_):
    """regions = [((x0,y0,x1,y1), KO, {font, stroke, center}) …] — 상자 안 글만 바꿈(미니게임: 패드 그림·안내선 피함). 없으면 화면 전체 한 덩어리"""
    W, H = VIS; a = S.img[:H, :W].copy()
    bg = int(np.bincount(a.reshape(-1)).argmax())
    if not regions: regions = [((0, 0, W - 1, H - 1), ko, {})]
    args = lambda box, t, ro: (S, a, bg, box, t, ro.get('font', font), ro.get('stroke', stroke), ro.get('center'), box == (0, 0, W - 1, H - 1))
    fixed = None
    body = [r for r in regions if not r[2].get('center') and not r[2].get('size')]               # 본문 영역(제목 빼고) — 한 화면 한 크기(하스피 «타이밍 좋게… 왜 작아»)
    if len(regions) > 1 and body:
        hs = sorted(h for r in body for h in draw_region(*args(*r), mode='measure')); med = hs[-1]   # 가장 높은 줄 = 한자 높이(가나는 낮음)
        bf = body[0][2].get('font', font); fixed = fit_size(bf, med)
        if size_max: fixed = min(fixed, size_max)
        while fixed > 8 and not all(draw_region(*args(*r), mode='check', fixed=fixed) for r in body): fixed -= 1
    draw.fixed = fixed; last = 0
    for box, t, ro in regions:
        last = draw_region(*args(box, t, ro), fixed=ro.get('size') or (None if ro.get('center') else fixed))
    out = S.img.copy(); out[:H, :W] = a
    return out, last


def fit_size(font, target, SS=4):
    """«가» 잉크 높이 = 원문 줄 높이 가 되는 글꼴 크기"""
    z = 8
    while (lambda b: (b[3] - b[1]) / SS)(ImageFont.truetype(font, (z + 1) * SS).getbbox('가')) <= target: z += 1
    return z


def draw_region(S, a, bg, box, ko, font, stroke, center, full, mode='draw', fixed=None):
    check_glyphs(font, ko)
    W, H = VIS; bx0, by0, bx1, by1 = box
    sub = a[by0:by1 + 1, bx0:bx1 + 1]
    lines = [(y0 + by0, y1 + by0, x0 + bx0, x1 + bx0) for y0, y1, x0, x1 in ink_lines(sub, bg)]
    kl = [x.lstrip('　 ') for x in ko.split('⏎')]
    ink = sub != bg
    while len(lines) < len(kl):                                        # 상자 안 두 줄이 붙어 한 덩어리 → 가장 높은 덩어리를 가장 빈 행에서 나눔
        i = max(range(len(lines)), key=lambda j: lines[j][1] - lines[j][0])
        y0, y1, _, _ = lines[i]; h = y1 - y0 + 1
        if h < 10: break
        cnt = ink[y0 - by0:y1 - by0 + 1].sum(1); cut = y0 + h // 4 + int(cnt[h // 4:h - h // 4].argmin()); parts = []
        for p0, p1 in ((y0, cut - 1), (cut + 1, y1)):
            rr = np.where(ink[p0 - by0:p1 - by0 + 1].any(1))[0]
            if not len(rr): continue
            p0, p1 = p0 + rr[0], p0 + rr[-1]; cols = np.where(ink[p0 - by0:p1 - by0 + 1].any(0))[0]
            parts.append((p0, p1, cols[0] + bx0, cols[-1] + bx0))
        if len(parts) < 2: break
        lines[i:i + 1] = parts
    # 줄 나누기: 원문 한 줄이 글자 높이의 반쯤 되는 작은 덩어리(「」 끝·장식)로 갈리면 합쳐야 하지만 지금 화면들은 안 갈림 — 개수로 확인
    if len(lines) != len(kl): raise ValueError('원문 줄 %d ≠ KO 줄 %d %s' % (len(lines), len(kl), lines))
    if mode == 'measure': return [y1 - y0 + 1 for y0, y1, x0, x1 in lines]
    if mode == 'check':
        f = ImageFont.truetype(font, fixed * 4)
        return all(x0 + f.getbbox(t)[2] / 4 <= W - 4 for (y0, y1, x0, x1), t in zip(lines, kl))
    lo, hi, L = ramp(S, sub, bg)
    hs = sorted(y1 - y0 + 1 for y0, y1, x0, x1 in lines); med = hs[len(hs) // 2]; SS = 4

    def fit(target):                                                   # «가» 잉크 높이 = 원문 줄 높이
        z = 8
        while (lambda b: (b[3] - b[1]) / SS)(ImageFont.truetype(font, (z + 1) * SS).getbbox('가')) <= target: z += 1
        return z
    # 줄마다 크기: 보통 줄(가운데 값 ±20%)은 한 크기, 눈에 띄게 다른 줄(<경고> 제목)은 따로
    base = fit(med)
    sizes = [base if abs((y1 - y0 + 1) - med) <= 0.2 * med else fit(y1 - y0 + 1) for y0, y1, x0, x1 in lines]
    if fixed: sizes = [fixed] * len(lines)
    ya, yb = min(l[0] for l in lines), max(l[1] for l in lines)        # 첫 줄~끝 줄 사이 전부(나눈 경계 행에 남는 점 방지)
    r = a[ya:yb + 1, bx0:bx1 + 1]; r[r != bg] = bg
    while True:                                                        # 폭이 화면 넘으면 모든 줄을 한 단계씩 줄임
        ok = all(x0 + ImageFont.truetype(font, z * SS).getbbox(t)[2] / SS <= W - 4 for (y0, y1, x0, x1), t, z in zip(lines, kl, sizes))
        if ok or min(sizes) <= 8 or fixed: break
        sizes = [z - 1 for z in sizes]
    size = sizes[0]
    keys = sorted(L, key=lambda i: L[i])
    single = len(lines) == 1; cxb = (bx0 + bx1) / 2
    for (y0, y1, x0, x1), t, size in zip(lines, kl, sizes):
        f = ImageFont.truetype(font, size * SS); bb = f.getbbox(t); cy = (y0 + y1) / 2
        centered = center if center is not None else (full and abs((x0 + x1) / 2 - W / 2) < 8 and (single or x1 - x0 < 200))   # 원문이 가운데 맞춤이던 줄
        if centered:
            tmp = Image.new('L', (W * 2 * SS, 4 * size * SS)); ImageDraw.Draw(tmp).text((0, size * SS), t, font=f, fill=255, stroke_width=int(stroke * SS), stroke_fill=255)
            cs = np.where(np.array(tmp).any(0))[0]; inkw = (cs[-1] - cs[0] + 1) / SS
            x0 = int(round(((x0 + x1) / 2 if full else cxb) - inkw / 2))
        big = Image.new('L', ((W + 8) * SS, (H + 8) * SS), 0); d = ImageDraw.Draw(big)
        ref = f.getbbox('가'); gy = (ref[1] + ref[3]) / 2                 # 줄 세로 가운데 = «가» 잉크 가운데
        d.text((x0 * SS - bb[0], cy * SS - gy), t, font=f, fill=255, stroke_width=int(stroke * SS), stroke_fill=255)   # 원문 명조 굵기
        ink = np.where(np.array(big).any(0))[0]                      # getbbox 왼쪽은 잉크가 아님(곁 여백 포함) → 실제 잉크 왼쪽을 x0 에
        if len(ink):
            dx = x0 * SS - ink[0]; big = Image.fromarray(np.roll(np.array(big), dx, 1))
        cov = np.array(big.resize((W + 8, H + 8), Image.BOX), float)[:H, :W] / 255
        tgt = lo + cov * (hi - lo); m = cov > 0.04
        lut = np.array([L[k] for k in keys])
        pick = np.array(keys)[np.abs(tgt[m][:, None] - lut[None, :]).argmin(1)]
        a[m] = np.maximum(a[m], 0) * 0 + pick
    return sizes[-1]


def rgb(S, img, scale=2):
    e = S.pal[img[:240, :320].astype(int)]
    x = np.stack([(e & 31) << 3, (e >> 5 & 31) << 3, (e >> 10 & 31) << 3], -1).astype(np.uint8)
    return Image.fromarray(x).resize((320 * scale, 240 * scale), Image.NEAREST)


def draw_fit(S, ko, opt):
    """본문 크기를 한 단계씩 줄여 슬롯에 들어가는 가장 큰 크기로(미니게임: 한글 획이 칸을 더 씀)"""
    cap = None
    while True:
        img, size = draw(S, ko, size_max=cap, **opt)
        try: body, nc = S.encode(img); return img, size, body, nc, draw.fixed
        except ValueError:
            if not draw.fixed or draw.fixed <= 9: raise
            cap = draw.fixed - 1


def load_entry(files, fn, k):
    """MAP.DAT = 항목 번호 · 그 밖 = 파일 안 위치(슬롯 = 끝을 0x800 로 올림 — 다음 데이터가 0x800 경계에서 시작함을 확인)"""
    m = bytes(files[fn])
    if fn == 'MAP.DAT': s, l = scr.entries(m)[k]; return Screen(m, s, l)
    S = Screen(m, k, 1); end = max(a + b for a, b in S.sec); S.slot = ((end + 0x7FF) // 0x800) * 0x800 - k
    assert not any(m[end:k + S.slot]), hex(k)
    return S


def apply(files):
    n = 0
    for fn, k, ko, opt in JOBS:
        S = load_entry(files, fn, k); img, _, body, nc, _ = draw_fit(S, ko, opt)
        files[fn][S.s:S.s + S.slot] = body; n += 1
    return n


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    files = {f: open(os.path.join(DISC, f), 'rb').read() for f in ('MAP.DAT', 'SYSTEM.DAT', 'CHAR.DAT', 'GRAPHIC.DAT')}
    want = set(int(a, 0) for a in sys.argv[1:])
    for fn, k, ko, opt in JOBS:
        if want and k not in want: continue
        S = load_entry(files, fn, k)
        try:
            img, size, body, nc, bsz = draw_fit(S, ko, opt)
            msg = '칸 %d → %d · 글자 %dpx%s' % (len(S.cells), nc, size, ' · 본문 %dpx' % bsz if bsz else '')
        except ValueError as e: print('  ⛔', k, e); continue
        T = Screen(body, 0, S.slot)                                    # 새 바이트를 다시 풀어 그림(왕복 검산)
        assert (T.img == img).all()
        im = Image.new('RGB', (1300, 490), (40, 40, 40)); im.paste(rgb(S, S.img), (0, 0)); im.paste(rgb(T, T.img), (660, 0))
        for box, _, _ in opt.get('regions', []):                       # 원문 쪽에 상자 표시(안내선·그림 침범 확인용)
            ImageDraw.Draw(im).rectangle([box[0] * 2, box[1] * 2, box[2] * 2 + 1, box[3] * 2 + 1], outline=(255, 0, 255))
        ImageDraw.Draw(im).text((4, 482 - 8), '%s %X' % (fn, k), fill=(200, 200, 200))
        out = os.path.join(ROOT, 'work', 'check', '그림미리보기_화면_%s.png' % (k if fn == 'MAP.DAT' else '%s_%X' % (fn[:-4], k))); im.save(out); print(k, msg, '→', os.path.basename(out))


if __name__ == '__main__':
    main()

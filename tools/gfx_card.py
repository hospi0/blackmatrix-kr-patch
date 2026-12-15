# -*- coding: utf-8 -*-
r"""전투 소개 카드 한글화 (2026-12-14 밤, 하스피 «전부 다 해놔») — GRAPHIC.DAT 0x95C000~0xD92000 50장 + CHAR.DAT 0xFC000
  원문 글자 = 색 번호 192~255 (16개씩 4묶음, 파일 팔레트는 거의 검정 → 실행 중 묶음마다 밝아짐)
    묶음 0 = «第N章» + 전투 이름(작게) + 밑줄 · 1 = 「제목」 · 2 = 승리 조건 내용 · 3 = «勝利⏎条件»
    묶음 안 0~15 단계 = 글자 밑 배경 밝기(배경 무늬가 글자 속에 비침) — 거리·세로 위치와는 상관없음(분석)
  방법: ①글자 화소(192~)를 지우고 OpenCV inpaint 로 배경 메움 → 배경 팔레트(0~191) 가장 가까운 색
        ②한글을 원래 묶음 상자 자리에 그림(나눔명조 ExtraBold, 상자에 맞게 가로 눌러 맞춤 = 원문 장평 좁은 명조)
        ③새 글자 화소 = 192+16×묶음 + 그 자리 메운 배경 밝기의 단계(원문 글자 화소에서 배운 밝기→단계 대응)
        밑줄(묶음 0 의 긴 가로줄)은 그대로
  python tools/gfx_card.py [위치…] → 미리보기 work/check/그림미리보기_카드_<파일>_<위치>.png (원문 번호 보기|한글 번호 보기|한글 밝힌 보기)"""
import os, sys, re, struct
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import gfx_scr as G
from PIL import Image, ImageDraw, ImageFont
DISC = os.path.join(ROOT, 'work', 'disc1'); FONT = G.MYEONG; SS = 4


def card_list():
    """gfx_ko.tsv «카드» 줄 → [(파일, 위치, KO)] — 0xC32000·0xCF8000~0xD92000 9장은 같은 글"""
    out = []
    for l in open(os.path.join(ROOT, 'data', 'trans', 'gfx_ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t')
        if c[0] != '카드': continue
        ko = c[4]
        if c[1].startswith('CHAR.DAT'): out.append(('CHAR.DAT', 0xFC000, ko)); continue
        offs = [int(x, 16) for x in re.findall(r'0x([0-9A-F]+)', c[1])]
        if '~' in c[1]:
            a, b = offs[-2], offs[-1]; offs = offs[:-2] + list(range(a, b + 1, 0x16000))
        for o in offs: out.append(('GRAPHIC.DAT', o, ko))
    return out


def parse_ko(ko):
    """«제8장 전투 1「재살 부대」 승리 조건:적 전멸» → (머리 큰 글, 머리 작은 글, 제목, 조건)"""
    m = re.match(r'^(제\d+장|종장)\s*(.*?)\s*(「.*」)\s*승리 조건[:：]\s*(.*)$', ko)
    if not m: raise ValueError('카드 글 모양 %r' % ko)
    return m.group(1), m.group(2), m.group(3), m.group(4)


SMALL_FONT = r'C:\claude\utils\font\nanum-gothic\NanumGothicBold.ttf'   # ★12-15 하스피 «저해상도라 알아보기 힘들어»: 작은 글(전투 N·승리 조건)은 굵은 고딕


def glyph_mask(text, h, w=None, squash_min=0.55, cov=False, font=None, stroke=None):
    """글을 잉크 높이 h 로 그린 bool 배열 — 폭 w 넘으면 가로로 눌러 맞춤(최소 squash_min 배), 그래도 넘치면 높이를 줄임"""
    FNT = font or FONT
    size = G.fit_size(FNT, h)
    while True:
        f = ImageFont.truetype(FNT, size * SS)
        im = Image.new('L', (len(text) * size * SS * 2 + 40, size * SS * 3), 0)
        ImageDraw.Draw(im).text((10, size * SS), text, font=f, fill=255, stroke_width=SS // 4 if stroke is None else stroke, stroke_fill=255)   # 12-15 하스피 «조금 덜 두껍게»: SS//2 → SS//4
        a = np.array(im); ys, xs = np.where(a > 0); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        th, tw = a.shape[0] / SS, a.shape[1] / SS
        sx = 1.0 if (w is None or tw <= w) else w / tw
        if sx >= squash_min or size <= 8:
            ow = max(1, int(round(tw * sx))); oh = max(1, int(round(th)))
            r = np.array(Image.fromarray(a).resize((ow, oh), Image.BOX))
            return r / 255.0                     # ★12-15: 늘 덮임 비율(가장자리 섞음용) — 글자 = ≥0.5
        size -= 1


_PLATE = {}


def clean_plate(files):
    """★12-15 하스피 «원본판은 하나»: GRAPHIC 카드 41장은 글자 밖 배경 화소(색 번호)가 완전히 같음 → 장마다 안 가린 화소를 모아 깨끗한 판 하나.
    모든 장에서 글자인 화소(약 3천: 第·章·밑줄·勝利条件)는 원문 글자 초기 색(=그 자리 배경 색, 실행 중 흰색으로 밝아짐)의 장 평균에 가장 가까운 배경 색"""
    if 'p' in _PLATE: return _PLATE['p']
    cs = [Card(files, f, o) for f, o, _ in card_list() if f == 'GRAPHIC.DAT' and not (o == 0xC32000 or o >= 0xCF8000)]
    A = np.stack([c.a for c in cs]); t = A >= 192; ref = np.where(t, -1, A).max(0)
    assert ((A == ref) | t).all() and len({tuple(c.S.pal[:192]) for c in cs}) == 1, '배경이 다른 카드가 섞임'
    h = ref < 0; used = np.unique(ref[~h]); pal = cs[0].rgb[used].astype(float)
    mean = np.stack([c.rgb[c.a][h] for c in cs]).astype(float).mean(0)
    ref[h] = used[((mean[:, None] - pal[None]) ** 2).sum(2).argmin(1)]
    _PLATE['p'] = ref, tuple(cs[0].S.pal[:192]); return _PLATE['p']


def _quant(px, n):
    """5비트 색 px → 대표 색 ≤ n 개(정수) · (대표 색, 화소별 번호, 제곱 오차 합)"""
    u, inv, cnt = np.unique(px.astype(int), axis=0, return_inverse=True, return_counts=True); inv = inv.reshape(-1); u = u.astype(float)
    cen = [np.average(u, axis=0, weights=cnt)]
    while len(cen) < min(n, len(u)):
        d = ((u[:, None] - np.array(cen)[None]) ** 2).sum(2).min(1) * cnt; cen.append(u[d.argmax()])
    cen = np.array(cen)
    for _ in range(12):
        lab = ((u[:, None] - cen[None]) ** 2).sum(2).argmin(1)
        cen = np.array([np.average(u[lab == j], axis=0, weights=cnt[lab == j]) if (lab == j).any() else cen[j] for j in range(len(cen))])
    cen = np.round(cen); d = ((u[:, None] - cen[None]) ** 2).sum(2); lab = d.argmin(1)
    return cen, lab[inv], float((d.min(1) * cnt).sum())


class Card:
    def __init__(self, files, fn, off):
        self.fn, self.off, self.files = fn, off, files
        self.S = G.load_entry(files, fn, off)
        self.a = self.S.img[:240, :320].astype(int)
        S = self.S
        self.rgb = np.array([[(p & 31) << 3, (p >> 5 & 31) << 3, (p >> 10 & 31) << 3] for p in S.pal], np.uint8)

    WHITE = {0: 248, 1: 248, 2: 240, 3: 240}     # ★실행 중 글자 묶음 색(카드탈출_1215 스테이트 CRAM 뱅크1): 단계 0~15 모두 이 흰색

    def aa_put(self, out, py, px, cov, base, k_of, g):
        """그릴 글의 덮임 비율만 모아 둠(묶음 0 장 번호·1 제목·2 조건·3 빨개지는 글자 — 게임이 16칸씩 따로 밝힘) → fade_colors 가 한꺼번에 색을 짬"""
        h, w = cov.shape; py = max(0, min(py, 240 - h)); px = max(0, min(px, 320 - w))
        if not hasattr(self, 'cov'): self.cov = np.zeros((4, 240, 320))
        r = self.cov[g][py:py + h, px:px + w]; np.maximum(r, cov, out=r)

    def fade_colors(self, out0, banks):
        """★12-15 하스피 «가장자리도 같이 떠오르게»: 글자·가장자리·그림자를 모두 글자 색 칸(실행 중 밝아지는 칸)으로 — 초기 색 = 깨끗한 판의 그 자리 색.
        banks = {절반: (시작 칸, 끝 칸)}. 몸통 = bit15 켜진 칸(→흰색) · bit15 끈 칸은 번호 & 3 으로 0 = 1/4, 1 = 3/8, 3 = 1/2(가장자리), 2 = 그림자(→검정) — tools/card_fade.py 와 짝"""
        rgb5 = self.rgb[out0].astype(float) / 8; out = out0.copy(); pal = self.S.pal.copy()
        anyc = self.cov.max(0); T = anyc >= 0.12
        for hf, (lo, hi) in banks.items():
            c = self.cov[hf]; own = (c >= 0.12) & (c >= anyc) & (self.cov[:hf] < c[None]).all(0); t = own.copy(); sh = np.zeros_like(t)
            sh[1:, 1:] |= t[:-1, :-1]; sh[1:, :] |= t[:-1, :]; sh &= ~T & (out == out0)
            cls = {'b': own & (c >= 0.5), 0: own & (c < 0.31), 1: own & (c >= 0.31) & (c < 0.44), 3: own & (c >= 0.44) & (c < 0.5), 2: sh}
            cls = {k: m for k, m in cls.items() if m.any()}; n = {k: 1 for k in cls}; fit = {k: _quant(rgb5[m], 1) for k, m in cls.items()}
            cap = {k: (hi - lo if k == 'b' else (hi - lo) // 4) for k in cls}
            while sum(n.values()) < hi - lo:                                   # 칸을 오차가 가장 큰 쪽에 하나씩
                cand = [k for k in cls if n[k] < cap[k] and fit[k][2] > 0]
                if not cand: break
                k = max(cand, key=lambda k: fit[k][2]); n[k] += 1; fit[k] = _quant(rgb5[cls[k]], n[k])
            free = list(range(lo, hi)); slot = {}
            for k in cls:
                if k != 'b': slot[k] = [i for i in free if i & 3 == k][:n[k]]
            used = {i for v in slot.values() for i in v}; slot['b'] = [i for i in free if i not in used][:n.get('b', 0)]
            for k, m in cls.items():
                cen, lab, _ = fit[k]; assert len(slot[k]) >= len(cen)
                for i, q in zip(slot[k], cen): pal[i] = int(q[0]) | int(q[1]) << 5 | int(q[2]) << 10 | (0x8000 if k == 'b' else 0)
                out[m] = np.array(slot[k])[lab]
        self.S.pal = pal; self.rgb = np.array([[(p & 31) << 3, (p >> 5 & 31) << 3, (p >> 10 & 31) << 3] for p in pal], np.uint8)
        return out

    def clean(self, text):
        """글자 없는 배경 색 번호(240×320) — 공통 판이면 그것, 아니면(0xC32000 벌 9장·CHAR) 원문 글자 초기 색에 가장 가까운 배경 색"""
        if self.fn == 'GRAPHIC.DAT':
            p, pal = clean_plate(self.files)
            if tuple(self.S.pal[:192]) == pal and (p == self.a)[~text].all(): return p.copy()
        out = self.a.copy(); used = np.unique(out[~text]); pr = self.rgb[used].astype(float); c = self.rgb[out[text]].astype(float)
        out[text] = used[((c[:, None] - pr[None]) ** 2).sum(2).argmin(1)]; return out

    def groups(self):
        return [((self.a >= 192 + 16 * g) & (self.a < 208 + 16 * g)) for g in range(4)]

    def underline(self, m0):
        """묶음 0 의 밑줄 행(가로로 길게 이어진 행)"""
        def run(r):
            best = cur = 0
            for v in r: cur = cur + 1 if v else 0; best = max(best, cur)
            return best
        rows = [y for y in range(240) if run(m0[y]) > 150]                    # 끊김 없이 150 화소 넘게 이어진 행만(글자 아랫획 제외)
        return (min(rows), max(rows)) if rows else None

    def run_char(self, ko):
        """CHAR.DAT 0xFC000: 배경도 192~255 를 쓰고 글자는 묶음 3(240~255)만 — 줄 단위(머리 큰/작은 · 제목 · 승리 조건: · 내용)"""
        big, small, title, cond = parse_ko(ko)
        a = self.a; text = a >= 240
        out = self.clean(text); out0 = out.copy(); used = np.unique(out0)
        lines = G.ink_lines(np.where(text, 1, 0), 0)
        if len(lines) != 4: raise ValueError('CHAR 카드 줄 %d' % len(lines))
        (y0, y1, x0, x1) = lines[0]
        top = text[y0:y0 + int((y1 - y0) * 0.4) + 1, x0:x1 + 1]; bx = x0 + np.where(top.any(0))[0].max()
        sc = np.where(text[y0:y1 + 1, bx + 1:x1 + 1].any(0))[0]; sx0 = bx + 1 + sc[0]
        sys_ = np.where(text[y0:y1 + 1, sx0:x1 + 1].any(1))[0] + y0
        place = []
        mk = glyph_mask(big, (y1 - y0 + 1) * 0.92, bx - x0 + 6); place.append((y1 - mk.shape[0] + 1, x0, mk))
        mk = glyph_mask(small, (sys_.max() - sys_.min() + 1) * 0.9, None); place.append((sys_.max() - mk.shape[0] + 1, sx0, mk))
        for (ly0, ly1, lx0, lx1), t, hr in zip(lines[1:], (title, '승리 조건:', cond), (0.72, 0.8, 0.8)):
            mk = glyph_mask(t, (ly1 - ly0 + 1) * hr, lx1 - lx0 + 8); place.append((ly0 + (ly1 - ly0 + 1 - mk.shape[0]) // 2, lx0, mk))
        kof = None
        for py, px, mk in place:
            self.aa_put(out, py, px, mk, 240, kof, 3)
        out = self.fade_colors(out0, {3: (240, 256)})
        img = self.S.img.copy(); img[:240, :320] = out
        return img

    def run(self, ko):
        if self.fn == 'CHAR.DAT': return self.run_char(ko)
        big, small, title, cond = parse_ko(ko)
        a = self.a; gm = self.groups(); text = a >= 192
        ul = self.underline(gm[0])
        keep = np.zeros_like(text)
        if ul: keep[ul[0]:ul[1] + 1] = gm[0][ul[0]:ul[1] + 1]                     # 밑줄은 남김
        erase0 = text & ~keep
        out = self.clean(text); out0 = out.copy(); self.cov = np.zeros((4, 240, 320)); self.cov[0][keep] = 1.0          # 밑줄도 글자 칸으로 다시
        # «勝利» = 묶음 3, «条件» = 묶음 2(조건 내용과 같은 묶음) → 묶음 3 의 가로 범위로 꼬리표 자리를 가름
        gx = [gm[g] & erase0 for g in range(4)]
        ys3, xs3 = np.where(gx[3]); lx1 = xs3.max() + 2
        lab2 = gx[2].copy(); lab2[:, lx1 + 1:] = False; condm = gx[2].copy(); condm[:, :lx1 + 1] = False
        def bb(m):
            ys, xs = np.where(m); return (ys.min(), ys.max(), xs.min(), xs.max())
        boxes = [bb(gx[0]), bb(gx[1]), bb(condm), bb(gx[3]), bb(lab2)]
        # 묶음 0: 큰 글(第N章) / 작은 글(전투 이름) 나누기 — 위쪽 40% 줄에 잉크가 있는 가장 오른쪽 열까지가 큰 글
        draws = []
        y0, y1, x0, x1 = boxes[0]; m0 = gx[0]
        top = m0[y0:y0 + int((y1 - y0) * 0.4) + 1]; bx = np.where(top.any(0))[0].max()
        small_cols = np.where(m0[:, bx + 1:].any(0))[0]
        bys = np.where(m0[:, x0:bx + 1].any(1))[0]                               # 큰 글 자기 높이(밑줄 빼고)
        draws.append((0, big, (bys.min(), bys.max(), x0, bx), 'left'))
        if small and len(small_cols):
            sx0 = bx + 1 + small_cols[0]; sx1 = bx + 1 + small_cols[-1]
            sys_ = np.where(m0[:, sx0:sx1 + 1].any(1))[0]
            draws.append((0, small, (sys_.min(), sys_.max(), sx0, sx1), 'right'))
        y0, y1, x0, x1 = boxes[1]; draws.append((1, title, (y0, y1, x0, x1), 'title'))
        y0, y1, x0, x1 = boxes[2]; draws.append((2, cond, (y0, y1, x0, x1), 'cond'))
        # 꼬리표 «勝利⏎条件»: 두 묶음(3·2)이 카드마다 섞여 있음 → 합친 상자를 위·아래 반으로, 반마다 원문 화소가 많은 묶음
        lm = gx[3] | lab2; ly0, ly1, lx0, lx1_ = bb(lm); mid = (ly0 + ly1) // 2
        for t, (a0, a1) in (('승리', (ly0, mid)), ('조건', (mid + 1, ly1))):
            part = lm.copy(); part[:a0] = False; part[a1 + 1:] = False
            if not part.any(): continue
            gg = 3 if (gx[3] & part).sum() >= (lab2 & part).sum() else 2
            draws.append((gg, t, bb(part), 'lab'))
        for g, t, (y0, y1, x0, x1), how in draws:
            H, Wd = y1 - y0 + 1, x1 - x0 + 1
            if how == 'lab':
                mk = glyph_mask(t, H * 0.95, Wd, font=SMALL_FONT); place = [(y0 + (H - mk.shape[0]) // 2, x0 + (Wd - mk.shape[1]) // 2, mk)]
            elif how == 'title':
                # 제목 = 카드 공통 제목 자리(가로 15~max(원문 끝,200) · 세로 원문 가운데 ±) 에서 «가» 높이 22px 한 줄 우선
                # (가로 0.6배까지 눌러), 안 되면 두 줄(줄당 18px), 그래도 넘치면 크기를 줄임 — 카드마다 제목 크기가 비슷하게(하스피 «싸구려 이미지 크기 왜이래»)
                zx0, zx1 = min(x0, 18), max(x1, 200); zw = zx1 - zx0 + 1; cy = (y0 + y1) / 2
                place = None
                for hh in (28, 27, 26, 25, 24):
                    if glyph_mask(t, hh, None).shape[1] * 0.75 > zw: continue          # 0.6배로 눌러도 못 들어가면 다음(작은) 크기 → 끝내 두 줄
                    mk = glyph_mask(t, hh, zw, squash_min=0.75)
                    if mk.shape[1] <= zw:
                        place = [(int(round(cy - mk.shape[0] / 2)), zx0 + (zw - mk.shape[1]) // 2, mk)]; break
                if place is None and ' ' in t:
                    sp = [i for i, c in enumerate(t) if c == ' ']; cut = min(sp, key=lambda i: abs(i - len(t) / 2))
                    m1 = glyph_mask(t[:cut], 21, zw, squash_min=0.6); m2 = glyph_mask(t[cut + 1:], 21, zw, squash_min=0.6)
                    gap = 4; tot = m1.shape[0] + gap + m2.shape[0]; ty = int(round(cy - tot / 2))
                    place = [(ty, zx0, m1), (ty + m1.shape[0] + gap, zx1 - m2.shape[1] + 1, m2)]
                if place is None:
                    mk = glyph_mask(t, 16, zw, squash_min=0.5); place = [(int(round(cy - mk.shape[0] / 2)), zx0 + (zw - mk.shape[1]) // 2, mk)]
            elif how in ('title', 'cond'):
                hr = 0.88 if how == 'title' else 0.55
                one = glyph_mask(t, H * hr, None)
                lim = Wd + 8; sq = 0.55 if how == 'title' else 0.72                  # 원문 글 폭 안(깃털·봉랍 피함)
                if one.shape[1] * sq <= lim or ' ' not in t:                       # 가로로 눌러 한 줄
                    mk = glyph_mask(t, H * hr, lim, squash_min=sq)
                    place = [(y0 + (H - mk.shape[0]) // 2, x0 + max(0, (Wd - mk.shape[1]) // 2) if how == 'title' else x0, mk)]
                else:                          # 두 줄(가운데 가까운 띄어쓰기에서)
                    sp = [i for i, c in enumerate(t) if c == ' ']; cut = min(sp, key=lambda i: abs(i - len(t) / 2))
                    l1, l2 = t[:cut], t[cut + 1:]; lh = H * 0.42
                    m1 = glyph_mask(l1, lh, Wd); m2 = glyph_mask(l2, lh, Wd)
                    place = [(y0, x0, m1), (y1 - m2.shape[0] + 1, x0 + max(0, Wd - m2.shape[1]) if how == 'title' else x0, m2)]
            elif how == 'left':
                mk = glyph_mask(t, H * 0.92, Wd + 6); place = [(y0 + (H - mk.shape[0]), x0, mk)]
            else:
                mk = glyph_mask(t, H * 0.9, None, font=SMALL_FONT); place = [(y1 - mk.shape[0] + 1, x1 - mk.shape[1] + 1, mk)]
            kof = None
            if how == 'lab':                                                   # ★원문 = 勝·件 만 묶음 3(흰색 뒤 빨강), 利·条 은 묶음 2 → 승·건 / 리·조
                py, px, mk = place[0]; w = mk.shape[1]; ink = mk.sum(0); mid = w * 3 // 8 + int(ink[w * 3 // 8:w * 5 // 8 + 1].argmin())
                a_, b_ = mk.copy(), mk.copy(); a_[:, mid:] = 0; b_[:, :mid] = 0; first = t == '승리'
                self.aa_put(out, py, px, a_, 0, None, 3 if first else 2); self.aa_put(out, py, px, b_, 0, None, 2 if first else 3); continue
            for py, px, mk in place:
                self.aa_put(out, py, px, mk, 192 + 16 * g, kof, g)
        out = self.fade_colors(out0, {g: (192 + 16 * g, 208 + 16 * g) for g in range(4)})
        img = self.S.img.copy(); img[:240, :320] = out
        return img


def run_result(files):
    """전투 결과 화면(CHAR.DAT 0xE8800) — ★12-15 하스피 실기: 색 묶음 160 = 빨개지는 글자(원문 戦 → «전»), 176 = 나머지 큰 글·RANK, 192 EXP · 208 MONEY · 224 BLOOD~TOTAL · 240 턴 수·시간.
    한글은 카드와 같은 떠오르는 가장자리(fade_colors), 영어·콜론·줄은 원본 화소 그대로(색 번호만 새로)"""
    c = Card(files, 'CHAR.DAT', 0xE8800); a = c.a; text = a >= 160; out0 = c.clean(text); jp = np.zeros_like(text)
    for x0, y0, x1, y1 in ((16, 17, 82, 113), (157, 96, 222, 152), (138, 186, 229, 224)): jp[y0:y1 + 1, x0:x1 + 1] = True
    c.cov = np.zeros((6, 240, 320))
    for g in range(6): c.cov[g][(a >= 160 + 16 * g) & (a < 176 + 16 * g) & ~jp] = 1.0
    for i, t in enumerate(('전투', '승리', '결과')):
        mk = glyph_mask(t, 28, 63); py = (19, 51, 83)[i] + (29 - mk.shape[0]) // 2; px = 18 + (62 - mk.shape[1]) // 2
        if i: c.aa_put(None, py, px, mk, 0, None, 1); continue
        w = mk.shape[1]; ink = mk.sum(0); mid = w * 3 // 8 + int(ink[w * 3 // 8:w * 5 // 8 + 1].argmin()); l, r = mk.copy(), mk.copy(); l[:, mid:] = 0; r[:, :mid] = 0
        c.aa_put(None, py, px, l, 0, None, 0); c.aa_put(None, py, px, r, 0, None, 1)
    for t, x, y, g in (('획득', 160, 99, 4), ('보너스', 160, 118, 4), ('이월', 160, 137, 4), ('턴 수', 141, 189, 5), ('커맨드 시간', 141, 209, 5)):
        mk = glyph_mask(t, 14, 86, font=SMALL_FONT, stroke=0); c.aa_put(None, y + (14 - mk.shape[0]) // 2, x, mk, 0, None, g)
    out = c.fade_colors(out0, {g: (160 + 16 * g, 176 + 16 * g) for g in range(6)})
    img = c.S.img.copy(); img[:240, :320] = out; return c, img


# ── 전투 결과·순위 화면(CHAR.DAT) — 상자마다 «글자 화소 고르기 → 배경 메우기 → 다시 그리기»
GOB = r'C:\claude\utils\font\nanum-gothic\NanumGothicBold.ttf'
SCREENS = [
    ('CHAR.DAT', 0xE8800, [                                   # 전투 결과: 세로 큰 글(배경 색 번호) + 띠 묶음 글(16단계, 하나씩 밝아짐)
        dict(box=(12, 15, 80, 114), sel='group', lo=160, n=32, lines=['전투', '승리', '결과'], font=FONT, center=True),
        dict(box=(158, 99, 222, 113), sel='group', g=2, anyg=True, lines=['획득'], font='bdf:Galmuri11'),
        dict(box=(158, 115, 224, 129), sel='group', g=2, anyg=True, lines=['보너스'], font='bdf:Galmuri11'),
        dict(box=(158, 132, 224, 146), sel='group', g=2, anyg=True, lines=['이월'], font='bdf:Galmuri11'),
        dict(box=(138, 188, 231, 203), sel='group', g=3, anyg=True, lines=['턴 수'], font='bdf:Galmuri11'),
        dict(box=(138, 205, 231, 221), sel='group', g=3, anyg=True, lines=['커맨드 시간'], font='bdf:Galmuri11')]),
    ('CHAR.DAT', 0x153000, [                                  # 순위: 양피지 위 흰 글 + 어두운 번진 그림자
        dict(box=(24, 140, 160, 160), sel='bright', lines=['총 커맨드 시간'], font=GOB, shadow=True, pad=4),
        dict(box=(24, 161, 160, 180), sel='bright', lines=['소비 BP량'], font=GOB, shadow=True, pad=4),
        dict(box=(24, 186, 110, 222), sel='bright', frac=0.35, lines=['칭 호'], font=GOB, shadow=True, pad=4, hr=1.15)]),
]


def redraw(files, fn, off, regions):
    S = G.load_entry(files, fn, off); a = S.img[:240, :320].astype(int)
    rgb = np.array([[(p & 31) << 3, (p >> 5 & 31) << 3, (p >> 10 & 31) << 3] for p in S.pal], np.uint8)
    lumf = lambda x: 0.3 * x[..., 0] + 0.59 * x[..., 1] + 0.11 * x[..., 2]
    L = lumf(rgb.astype(float))
    out = a.copy(); grp = a >= 192

    def select(R):
        lo_ = n_ = None
        x0, y0, x1, y1 = R['box']; sub = out[y0:y1 + 1, x0:x1 + 1]; box = np.zeros((240, 320), bool); box[y0:y1 + 1, x0:x1 + 1] = True
        if R['sel'] == 'group':
            lo_ = R.get('lo', 192 + 16 * R.get('g', 0)); n_ = R.get('n', 16); text = box & (a >= lo_) & (a < lo_ + n_)
            if R.get('anyg'): text = box & (a >= 160)                         # 꼬리표 상자 안 192~ 전부(다른 묶음 찌꺼기까지)
        else:
            v = L[a] * box; vals = v[box]
            if R['sel'] == 'bright': thr = np.percentile(vals, 100 - 100 * R.get('frac', 0.18))
            else:
                hist = np.histogram(vals, 64)[0]; cs = np.cumsum(hist); best = (0, 0); edges = np.linspace(vals.min(), vals.max(), 65)
                for i in range(1, 64):
                    w0, w1 = cs[i - 1], cs[-1] - cs[i - 1]
                    if not w0 or not w1: continue
                    m0 = (hist[:i] * edges[:i]).sum() / w0; m1 = (hist[i:] * edges[i:64]).sum() / w1; sb = w0 * w1 * (m0 - m1) ** 2
                    if sb > best[0]: best = (sb, edges[i])
                thr = best[1]
            text = box & (v >= thr if R['sel'] == 'bright' else v > thr) & (~grp if R['sel'] == 'otsu' else True)
        if not text.any(): raise ValueError('글자 화소 없음 %s' % (R['box'],))
        pad = R.get('pad', 1)
        erase = cv2.dilate(text.astype(np.uint8), np.ones((2 * pad + 1, 2 * pad + 1), np.uint8)).astype(bool) & box
        return text, erase, box, lo_ if R['sel'] == 'group' else None, n_ if R['sel'] == 'group' else None
    pre = [select(R) for R in regions]
    U = np.zeros((240, 320), bool)
    for t_, e_, b_, _, _ in pre: U |= e_
    rgb_all = rgb[a.clip(0, 255)].copy(); rgb_all[U] = 0
    fill_all = cv2.inpaint(rgb_all, U.astype(np.uint8), 3, cv2.INPAINT_NS)     # 모든 상자 한꺼번에 메움(지우기 전 이웃 글자가 번지는 유령 방지)
    for R, (text, erase, box, lo_, n_) in zip(regions, pre):
        x0, y0, x1, y1 = R['box']
        dark = erase & ~text
        tcol = int(np.bincount(a[text]).argmax()) if R['sel'] != 'group' else None
        scol = int(a[dark][np.argsort(L[a[dark]])[:max(1, dark.sum() // 5)]].mean().round()) if R.get('shadow') and dark.any() else None
        if scol is not None: scol = int(np.bincount(a[dark][L[a[dark]] <= np.percentile(L[a[dark]], 20)]).argmax())
        fill = fill_all
        ok = np.unique(out[~erase & box]) if (~erase & box).any() else np.unique(out)
        if R['sel'] == 'group': ok = ok[((ok < lo_) | (ok >= lo_ + n_)) & (ok < 192)]          # 메울 색 = 글자 범위·띠 묶음 밖
        if not len(ok): ok = np.unique(out[out < 192])
        pr = rgb[ok].astype(int); d = ((fill[erase][:, None, :].astype(int) - pr[None]) ** 2).sum(2)
        ramp = None
        if R['sel'] == 'group':
            k = a[text] - lo_; Lf = lumf(fill[text].astype(float))
            med = np.array([np.median(Lf[k == j]) if (k == j).sum() > 2 else np.nan for j in range(n_)]); okm = ~np.isnan(med)
            ramp = np.interp(np.arange(n_), np.where(okm)[0], med[okm]) if okm.sum() >= 2 else np.linspace(Lf.min(), Lf.max(), n_)
        out[erase] = ok[d.argmin(1)]
        bgl = L[out]
        # 원문 줄(행 투영) → 줄마다 한 줄
        lines = G.ink_lines(np.where(text[y0:y1 + 1, x0:x1 + 1], 1, 0), 0)
        if len(lines) != len(R['lines']): raise ValueError('줄 %d ≠ %d %s' % (len(lines), len(R['lines']), R['box']))
        for (ly0, ly1, lx0, lx1), t in zip(lines, R['lines']):
            ly0 += y0; ly1 += y0; lx0 += x0; lx1 += x0; H = ly1 - ly0 + 1
            global FONT_SAVE
            aa = R['sel'] == 'bright'                                       # 순위 화면: 계단 없는 안티에일리어싱(하스피 «고해상도로 예쁘게»)
            mk = glyph_mask_f(R['font'], t, H * 0.95 * R.get('hr', 1), (x1 - lx0 + 1) if not R.get('center') else (lx1 - lx0 + 1) * 1.15, cov=aa)
            if aa:
                cv_ = mk; h, w = cv_.shape; py = ly0 + (H - h) // 2; px = lx0
                P = 3; Hh, Ww = h + 2 * P, w + 2 * P; A = np.zeros((Hh, Ww)); A[P:P + h, P:P + w] = cv_
                Sd = np.zeros((Hh, Ww)); Sd[P + 2:P + 2 + h, P + 2:P + 2 + w] = cv_[:Hh - P - 2, :Ww - P - 2]
                Sd = cv2.GaussianBlur(Sd, (5, 5), 1.0).clip(0, 1) * 0.85             # 번진 그림자(원문처럼 오른아래)
                yy0, xx0 = py - P, px - P; sub_ = out[yy0:yy0 + Hh, xx0:xx0 + Ww]
                bgc = rgb[sub_].astype(float); tc = rgb[tcol].astype(float); scc = rgb[scol].astype(float) if scol is not None else np.zeros(3)
                col = bgc * (1 - Sd[..., None]) + scc * Sd[..., None]
                col = col * (1 - A[..., None]) + tc * A[..., None]
                cand = np.unique(np.concatenate([np.unique(out), [tcol]])); cr = rgb[cand].astype(float)
                touch = (A > 0.02) | (Sd > 0.04)
                dd = ((col[touch][:, None, :] - cr[None]) ** 2).sum(2); sub_[touch] = cand[dd.argmin(1)]
                continue
            py = ly0 + (H - mk.shape[0]) // 2; px = lx0 if not R.get('center') else int(round((lx0 + lx1) / 2 - mk.shape[1] / 2))
            h, w = mk.shape; reg = out[py:py + h, px:px + w]
            if scol is not None:
                sh = np.zeros((h + 2, w + 2), bool); sh[2:, 2:] = mk; sh = cv2.dilate(sh.astype(np.uint8), np.ones((2, 2), np.uint8)).astype(bool)
                r2 = out[py:py + h + 2, px:px + w + 2]; r2[sh[:r2.shape[0], :r2.shape[1]]] = scol
            if ramp is not None:
                kk = np.abs(bgl[py:py + h, px:px + w][..., None] - ramp[None, None, :]).argmin(2); reg[mk] = (lo_ + kk)[mk]
            else: reg[mk] = tcol
    img = S.img.copy(); img[:240, :320] = out
    return S, img


def glyph_mask_f(font, text, h, w, cov=False):
    if font.startswith('bdf:'):                                       # 작은 글은 갈무리 BDF 화소 그대로(원문 도트 글씨)
        import gfx_sprite
        return gfx_sprite.text_mask(text, font[4:], True)
    global FONT
    old = FONT; FONT = font
    try:
        r = glyph_mask(text, h, w)
        return r if cov else r >= 0.5                                   # 결과·순위 화면은 예전처럼(cov 요청 때만 비율)
    finally: FONT = old


def show(S, img, mode):
    a = img[:240, :320].astype(int)
    if mode == 'idx': x = np.stack([a.clip(0, 255)] * 3, -1).astype(np.uint8)
    else:                                   # 밝힌 보기: 글자 묶음을 흰색 쪽으로(실행 중 모양 짐작)
        e = S.pal[a]; x = np.stack([(e & 31) << 3, (e >> 5 & 31) << 3, (e >> 10 & 31) << 3], -1).astype(np.uint8)
        t = a >= 192; k = (a - 192) % 16
        x[t] = np.stack([150 + k[t] * 6] * 3, -1).astype(np.uint8)
    return Image.fromarray(x).resize((640, 480), Image.NEAREST)


def apply(files):
    n = 0
    for fn, off, ko in card_list():
        C = Card(files, fn, off); img = C.run(ko); body, nc = C.S.encode(img)
        files[fn][off:off + C.S.slot] = body; n += 1
    for fn, off, regions in SCREENS:
        if off == 0xE8800: c_, img = run_result(files); S = c_.S
        else: S, img = redraw(files, fn, off, regions)
        body, nc = S.encode(img); files[fn][off:off + S.slot] = body; n += 1
    return n


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    files = {f: open(os.path.join(DISC, f), 'rb').read() for f in ('GRAPHIC.DAT', 'CHAR.DAT')}
    want = set(int(x, 0) for x in sys.argv[1:])
    for fn, off, regions in SCREENS:
        if want and off not in want: continue
        try: S, img = redraw(files, fn, off, regions); body, nc = S.encode(img)
        except Exception as e: print('  ⛔ %s %X %s' % (fn, off, e)); continue
        im = Image.new('RGB', (1300, 490), (40, 40, 40)); im.paste(G.rgb(S, S.img), (0, 0)); im.paste(G.rgb(S, img), (660, 0))
        im.save(os.path.join(ROOT, 'work', 'check', '그림미리보기_화면_%s_%X.png' % (fn[:-4], off))); print('%s %X 칸 %d→%d' % (fn, off, len(S.cells), nc))
    for fn, off, ko in card_list():
        if want and off not in want: continue
        try:
            C = Card(files, fn, off); img = C.run(ko); body, nc = C.S.encode(img)
        except Exception as e: print('  ⛔ %s %X %s' % (fn, off, e)); continue
        im = Image.new('RGB', (1940, 490), (40, 40, 40))
        im.paste(show(C.S, C.S.img, 'idx'), (0, 0)); im.paste(show(C.S, img, 'idx'), (650, 0)); im.paste(show(C.S, img, 'lit'), (1300, 0))
        out = os.path.join(ROOT, 'work', 'check', '그림미리보기_카드_%s_%X.png' % (fn[:-4], off)); im.save(out)
        print('%s %X 칸 %d→%d %s' % (fn, off, len(C.S.cells), nc, ko))


if __name__ == '__main__':
    main()

# -*- coding: utf-8 -*-
r"""SCL4 스프라이트 그림 글자 한글화 (2026-12-14 밤, 하스피 «그래픽 작업 해줘»)
  표 = data/trans/gfx_ko.tsv 의 «행동이름·전투·저장» 줄 → JOBS(아래)
  꼴: 원본과 같은 «밝은 단색 글자 + 어두운 1px 테두리(8방향)» · 굵기 = 갈무리 BDF 에 가로 1px 덧칠(원본 세로획 2px·가로획 1px)
      글자 사이는 테두리 1px 를 같이 씀(원본 料理 와 같음) · 띄어쓰기 = 4px
      ⛔TTF 래스터 금지(BDF 화소 그대로) · 색은 원본 그림이 쓰던 색 번호만(글자색 = 안쪽 최빈, 테두리 = 투명에 닿는 최빈)
  자리: 원본 글자 덩어리의 가운데에 맞춤(가로·세로) — 넘치면 작은 글꼴로(같은 묶음은 같은 크기 우선)
  출력: work/gfx/sprite/<파일>_<묶음>.bin(새 화소) + 미리보기 work/check/그림미리보기_스프라이트_*.png(원문|한글, 1:1 과 4배)
  python tools/gfx_sprite.py           → 미리보기만(디스크·빌드 안 건드림)
  apply(files) 는 build.py 에서 부름(묶음 사본 전부 같은 바이트로)"""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import bdf, scl4
from PIL import Image, ImageDraw
DISC = os.path.join(ROOT, 'work', 'disc1')
SIZES = ('Galmuri14', 'Galmuri11-Bold', 'Galmuri11', 'Galmuri9', 'Galmuri7')
ASC = {'Galmuri14': 14, 'Galmuri11-Bold': 11, 'Galmuri11': 11, 'Galmuri9': 9, 'Galmuri7': 7}

# (파일, 묶음, [그림 번호…], 글, {opt}) — opt: fonts=(…) 쓸 글꼴 차례, bold, keep=(x0,x1) 원본 화소를 남길 열(RAM 그림 글자),
#                                         erase=(x0,y0,x1,y1) 지우고 그릴 상자(테두리 틀 안), bg=지운 자리 색 번호
EV = 'EVENT.DAT', 0x54648
JOBS = [
    (EV, [0, 10, 20], '낚시', {}), (EV, [1, 11, 21], '수면', {}), (EV, [2, 12, 22], '밭일', {}), (EV, [3, 13, 23], '요리', {}),
    (EV, [4, 14, 24], '산책', {}), (EV, [5, 15, 25], '지도', {}), (EV, [6, 16, 26], '장작 패기', {}), (EV, [7, 17, 27], '청소', {}),
    (EV, [8, 18, 28], '독서', {}), (EV, [9, 19, 29], '마을가기', {}), (EV, [31, 32, 33], '일기', {}),
    (('CHAR.DAT', 0x1000), [56], '통상', {'fonts': ('Galmuri11',)}), (('CHAR.DAT', 0x1000), [57], '잠재', {'fonts': ('Galmuri11',)}),
    (('CHAR.DAT', 0x1000), [87, 88, 89], '대기형 변경 모드', {'fonts': ('Galmuri11', 'Galmuri9')}),
    (('CHAR.DAT', 0x1000), [90, 91, 92], '초기 위치 변경 모드', {'fonts': ('Galmuri11', 'Galmuri9')}),
    (('CHAR.DAT', 0x1000), [103, 104, 105], '사고중', {'fonts': ('Galmuri11',)}),
    (('CHAR.DAT', 0x2F000), list(range(14, 22)), '사고중', {'mode': 'blood', 'fonts': ('Galmuri11',)}),   # ★12-15 전투 화면 피 흐르는 思考中 8장면
    (('SYSTEM.DAT', 0x7F000), [0], '로드', {'mode': 'plate', 'fonts': ('Galmuri11',)}),
    (('SYSTEM.DAT', 0x7F000), [1], '저장', {'mode': 'plate', 'fonts': ('Galmuri11',)}),
    (('SYSTEM.DAT', 0x7F000), [2], '본체', {'mode': 'plate', 'fonts': ('Galmuri11',), 'keep': 51}),
    (('SYSTEM.DAT', 0x7F000), [3], '카트리지', {'mode': 'plate', 'fonts': ('Galmuri11',), 'keep': 68}),
    (('CHAR.DAT', 0x1000), [28], '방어', {'fonts': ('Galmuri7',), 'bold': False, 'top_outline': False}),
    (('CHAR.DAT', 0x1000), [29], '미스', {'fonts': ('Galmuri7',), 'bold': False, 'top_outline': False}),
    (('CHAR.DAT', 0x1000), [30], '석화', {'fonts': ('Galmuri7',), 'bold': False, 'top_outline': False}),
    (('CHAR.DAT', 0x1000), [31], '동결', {'fonts': ('Galmuri7',), 'bold': False, 'top_outline': False}),
    (('CHAR.DAT', 0x1000), [32], '마비', {'fonts': ('Galmuri7',), 'bold': False, 'top_outline': False}),
    (('CHAR.DAT', 0x1000), [33], '독', {'fonts': ('Galmuri7',), 'bold': False, 'top_outline': False}),
    (('CHAR.DAT', 0x1000), [34], '능력치', {'fonts': ('Galmuri7',), 'bold': False, 'top_outline': False}),
    (('CHAR.DAT', 0x1000), [37], '수면', {'fonts': ('Galmuri7',), 'bold': False, 'top_outline': False}),
]


def W4(d, o, w, h):
    a = np.frombuffer(d[o:o + w * h // 2], np.uint8)
    return np.stack([a >> 4, a & 15], -1).reshape(h, w).astype(np.uint8)


def pack4(px):
    f = px.reshape(-1); return bytes(((f[0::2] << 4) | f[1::2]).astype(np.uint8))


def glyph_mask(ch, font, bold):
    g = bdf.load(font).get(ord(ch))
    if g is None: raise SystemExit('⛔ %s 에 없는 글자 %r' % (font, ch))
    w, h, ox, oy, rows = g; asc = ASC[font]
    m = np.zeros((asc + 4, w + 1), bool)
    for i, r in enumerate(rows):
        v = int(r, 16); nb = len(r) * 4; y = i + (asc - h - oy)
        for x in range(w):
            if v >> (nb - 1 - x) & 1 and 0 <= y < m.shape[0]: m[y, x] = True
    if bold:                                     # 가로 1px 덧칠 — 단 1px 틈을 메우는 자리(오른쪽이 바로 잉크)는 건너뜀(대 ㄷ→ㅁ 막기)
        l = np.zeros_like(m); l[:, 1:] = m[:, :-1]; r = np.zeros_like(m); r[:, :-1] = m[:, 1:]
        m = m | (l & ~r)
    cols = np.where(m.any(0))[0]
    return m[:, cols[0]:cols[-1] + 1] if len(cols) else np.zeros((asc + 4, 3), bool)


def text_mask(s, font, bold, gap=1, space=4):
    parts = []
    for i, ch in enumerate(s):
        if ch == ' ': parts.append(np.zeros((ASC[font] + 4, space - gap), bool)); continue
        if parts and s[i - 1] != ' ': parts.append(np.zeros((ASC[font] + 4, gap), bool))
        parts.append(glyph_mask(ch, font, bold))
    m = np.concatenate(parts, 1)
    rows = np.where(m.any(1))[0]
    return m[rows[0]:rows[-1] + 1]


def outline(m, top=True):
    p = np.pad(m, 1); o = np.zeros_like(p)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): o |= np.roll(np.roll(p, dy, 0), dx, 1)
    o &= ~p
    if not top:                                  # 위 테두리 줄 빼기(높이 8px 작은 글자 — 원본도 윗줄이 거의 비어 있음)
        o[0, :] = False
    return p, o


def colors(px):
    """원본: 글자색 = 안쪽(투명에 안 닿는) 최빈, 테두리 = 투명(0)에 닿는 불투명 최빈"""
    nz = px != 0; p = np.pad(nz, 1)
    touch = ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    edge = px[nz & touch]; inner = px[nz & ~touch]
    oc = np.bincount(edge, minlength=16).argmax()
    ic = np.bincount(inner[inner != oc], minlength=16).argmax() if (inner != oc).any() else oc
    return int(ic), int(oc)


def render_plate(px, text, opt, font, INK=7, BG=0xE, AA=0xA):
    """틀 안 글자(저장 머리): 글자 화소(7·A)만 바탕색 E 로 지우고 같은 자리에 한 색 글자 — 틀은 그대로
       keep=x: x 부터 오른쪽 글자(RAM 그림 글자)는 원본 화소 그대로 옮겨 붙이고 «한글+RAM» 을 원래 글자 덩어리 가운데에"""
    h, w = px.shape; txt = (px == INK) | (px == AA)
    ys, xs = np.where(txt); cy = (ys.min() + ys.max()) / 2; cx = (xs.min() + xs.max()) / 2
    m = text_mask(text, font, opt.get('bold', True)); th, tw = m.shape
    keep = opt.get('keep'); ram = None
    if keep is not None:
        kc = np.where(txt[:, keep:].any(0))[0]; ram = px[:, keep + kc[0]:keep + kc[-1] + 1].copy(); ramt = txt[:, keep + kc[0]:keep + kc[-1] + 1]
        tw_all = tw + 3 + ram.shape[1]
    else: tw_all = tw
    out = px.copy(); out[txt] = BG
    tx = int(round(cx - (tw_all - 1) / 2)); ty = int(round(cy - (th - 1) / 2))
    if tx < 0 or tx + tw_all > w or ty < 0 or ty + th > h: return None
    reg = out[ty:ty + th, tx:tx + tw]
    if (reg[m] != BG).any(): return None                      # 틀에 닿으면 안 됨
    reg[m] = INK
    if ram is not None:
        x2 = tx + tw + 3; sub = out[:, x2:x2 + ram.shape[1]]
        if (sub[ramt] != BG).any(): return None
        sub[ramt] = ram[ramt]
    return out


def render_blood(px, text, opt, font, TOP=4, BOT=16, INK=8, OL=0xB):
    """피 흐르는 글자(장면마다 핏방울이 움직임): 4~16행 글자만 갈고, 17행 아래 핏방울·글자 속 핏자국 색(9·A)은 그 장면 원본 화소 그대로"""
    h, w = px.shape; ink, ol = outline(text_mask(text, font, opt.get('bold', True))); th, tw = ink.shape
    if th > BOT - TOP + 1 or tw > w: return None
    y, x = BOT - th + 1, (w - tw) // 2
    out = np.zeros_like(px); out[BOT + 1:] = px[BOT + 1:]
    reg = out[y:y + th, x:x + tw]; old = px[y:y + th, x:x + tw]
    reg[ol] = OL; reg[ink] = np.where((old == 9) | (old == 0xA), old, INK)[ink]
    return out


def render(px, text, opt, font):
    if opt.get('mode') == 'blood': return render_blood(px, text, opt, font)
    if opt.get('mode') == 'plate': return render_plate(px, text, opt, font)
    h, w = px.shape
    m = text_mask(text, font, opt.get('bold', True))
    ink, ol = outline(m, opt.get('top_outline', True))
    full = ink | ol; rows = np.where(full.any(1))[0]; cols = np.where(full.any(0))[0]
    ink = ink[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]; ol = ol[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    th, tw = ink.shape
    if th > h or tw > w: return None
    nz = np.argwhere(px != 0)
    (y0, x0), (y1, x1) = nz.min(0), nz.max(0)
    cy, cx = (y0 + y1) / 2, (x0 + x1) / 2
    ty = int(round(cy - (th - 1) / 2)); tx = int(round(cx - (tw - 1) / 2))
    ty = min(max(ty, 0), h - th); tx = min(max(tx, 0), w - tw)
    ic, oc = colors(px)
    out = np.zeros_like(px)
    out[ty:ty + th, tx:tx + tw][ol] = oc; out[ty:ty + th, tx:tx + tw][ink] = ic
    return out


def build_group(d, fc, idx, text, opt):
    """같은 모양을 묶음 안 그림마다(밝기 단계) 색만 바꿔 그림 → {번호: 새 화소}"""
    pal, ims = scl4.parse(d, fc)
    fonts = opt.get('fonts', SIZES)
    for font in fonts:
        res = {}
        for k in idx:
            o, w, h = ims[k]; px = W4(d, o, w, h); r = render(px, text, opt, font)
            if r is None: break
            res[k] = (o, r, px, font)
        else: return res, pal
    raise SystemExit('⛔ %s %s: 어느 글꼴도 %d×%d 에 안 들어감' % (text, fonts, ims[idx[0]][1], ims[idx[0]][2]))


def rgb(px, pal, S):
    e = np.array([pal[v] for v in px.reshape(-1)]).reshape(px.shape)
    a = np.stack([(e & 31) << 3, (e >> 5 & 31) << 3, (e >> 10 & 31) << 3], -1).astype(np.uint8)
    a[px == 0] = (40, 30, 50)
    return Image.fromarray(a).resize((px.shape[1] * S, px.shape[0] * S), Image.NEAREST)


def preview(results, name):
    S = 4; rows = []
    for text, res, pal in results:
        for k, (o, r, px, font) in res.items(): rows.append((text, k, font, px, r, pal))
    Wd = max(r[3].shape[1] for r in rows); Hd = sum(r[3].shape[0] * S + 8 for r in rows) + 8
    im = Image.new('RGB', (180 + 2 * (Wd * S + 20) + 2 * (Wd + 10), Hd), (24, 20, 32)); dr = ImageDraw.Draw(im); y = 4
    for text, k, font, px, r, pal in rows:
        dr.text((4, y), '#%d %s' % (k, font), fill=(170, 170, 170))
        x = 180
        for a in (px, r): im.paste(rgb(a, pal, S), (x, y)); x += Wd * S + 20
        for a in (px, r): im.paste(rgb(a, pal, 1), (x, y)); x += Wd + 10
        y += px.shape[0] * S + 8
    out = os.path.join(ROOT, 'work', 'check', '그림미리보기_스프라이트_%s.png' % name)
    im.save(out); print('→', out)


def run(files):
    """→ {(파일, 묶음): {번호: (위치, 새 화소)}}"""
    done = {}; prev = {}; run.fail = []
    for (fn, fc), idx, text, opt in JOBS:
        try: res, pal = build_group(bytes(files[fn]), fc, idx, text, opt)
        except SystemExit as e: run.fail.append(str(e)); continue
        done.setdefault((fn, fc), {}).update({k: (o, r) for k, (o, r, px, f) in res.items()})
        prev.setdefault(fn, []).append((text, res, pal))
    return done, prev


def apply(files):
    """files[파일] (bytearray) 에 씀 — EVENT 묶음은 같은 바이트 사본 6벌 모두. 돌려줌: 쓴 그림 수"""
    done, _ = run(files); n = 0
    if run.fail: raise SystemExit('\n'.join(run.fail))
    for (fn, fc), res in done.items():
        d = files[fn]; pal, ims = scl4.parse(bytes(d), fc)
        last = max(o + w * h // 2 for o, w, h in ims); grp = bytes(d[fc:last])
        copies = []; i = bytes(d).find(grp)
        while i >= 0: copies.append(i); i = bytes(d).find(grp, i + 1)
        for k, (o, r) in res.items():
            for c in copies: d[c + (o - fc):c + (o - fc) + r.size // 2] = pack4(r); n += 1
    return n


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    files = {f: bytearray(open(os.path.join(DISC, f), 'rb').read()) for f in ('EVENT.DAT', 'CHAR.DAT', 'SYSTEM.DAT')}
    _, prev = run(files)
    for fn, results in prev.items(): preview(results, fn.split('.')[0])
    for f in run.fail: print(' ', f)


if __name__ == '__main__':
    main()

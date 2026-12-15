# -*- coding: utf-8 -*-
r"""사운드 모드 곡명 (2026-12-14 밤) — 글꼴 칸 1792~2041(SYSTEM.DAT 0x2E000 + 번호×24, 12행 u16 1비트, 왼쪽 12열)
  곡마다 10칸(120×12) 연속 글자 그림. 일본어 17곡만 바꿈(data/trans/gfx_ko.tsv «곡명» 줄), 영어 곡명은 그대로
  글꼴 = 갈무리11 BDF(원문처럼 가는 1px 도트) · 세로 가운데 · 왼쪽 맞춤(원문 첫 열)
  BLACK/MATRIX真愛のテーマ(1872) = 영어 부분 원본 화소 남기고 뒤에 한글
  python tools/gfx_song.py → 미리보기 work/check/그림미리보기_곡명.png · apply(sd) 는 build.py 에서(SYSTEM.DAT 바이트에 씀)"""
import os, sys, re, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import gfx_sprite
from PIL import Image
DISC = os.path.join(ROOT, 'work', 'disc1'); FONT_OFF = 0x2E000; CELLS = 10


def songs():
    out = []
    for l in open(os.path.join(ROOT, 'data', 'trans', 'gfx_ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t')
        if c[0] != '곡명': continue
        k = int(re.search(r'(\d{4})', c[1]).group(1)); out.append((k, c[3], c[4]))
    return out


def read_strip(sd, k):
    a = np.zeros((12, 12 * CELLS), bool)
    for c in range(CELLS):
        for r in range(12):
            bits = struct.unpack_from('>H', sd, FONT_OFF + (k + c) * 24 + r * 2)[0]
            for x in range(12): a[r, c * 12 + x] = bits >> (15 - x) & 1
    return a


def write_strip(sd, k, a):
    for c in range(CELLS):
        for r in range(12):
            v = 0
            for x in range(12):
                if a[r, c * 12 + x]: v |= 1 << (15 - x)
            struct.pack_into('>H', sd, FONT_OFF + (k + c) * 24 + r * 2, v)


def make(sd, k, jp, ko):
    org = read_strip(sd, k); out = np.zeros_like(org); org_ko = ko
    x0 = 0
    if ko.startswith('BLACK/MATRIX'):                                   # 영어 부분 원본 화소 그대로 → 뒤 한글
        gaps = [x for x in range(50, 80) if not org[:, x].any()]; cut = min(gaps, key=lambda x: abs(x - 63)) if gaps else 63   # 真 시작 열 근처 빈 열
        out[:, :cut] = org[:, :cut]; x0 = cut + 1; ko = ko[len('BLACK/MATRIX'):].strip()
    # ★12-15 실기: 게임은 칸(12px)마다 따로 스프라이트로 13px 간격에 찍는다(스테이트 VDP1 명령 x=96,109,122…) →
    #   이어 그린 띠는 칸 경계마다 1px 틈이 끼어 글자가 갈라짐(멜·콜·얼·온). 글자 하나 = 칸 하나(대사 글꼴과 같은 방식)
    c0 = -(-x0 // 12) if ko != org_ko else 0
    n = (out.shape[1]) // 12
    chars = list(ko)
    if c0 + len(chars) > n: raise ValueError('곡명 %r %d칸 > %d' % (ko, c0 + len(chars), n))
    for i, ch in enumerate(chars):
        if ch == ' ': continue
        m = gfx_sprite.text_mask(ch, 'Galmuri11', False, gap=0, space=0)
        h, w = m.shape
        if w > 12: m = m[:, :12]; w = 12
        x = (c0 + i) * 12 + (12 - w) // 2; y = (12 - h) // 2
        out[y:y + h, x:x + w] |= m
    return org, out


def ncells(k, ko):
    return 10                                                          # ★1882~1891 = 영어 곡 «Navy Cosmetic» — 1872 도 10칸만


def apply(sd):
    global CELLS
    n = 0
    for k, jp, ko in songs():
        CELLS = ncells(k, ko)
        _, out = make(sd, k, jp, ko); write_strip(sd, k, out); n += 1
    CELLS = 10
    return n


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    sd = bytearray(open(os.path.join(DISC, 'SYSTEM.DAT'), 'rb').read()); S = 4; rows = []
    global CELLS
    for k, jp, ko in songs():
        CELLS = ncells(k, ko); org, out = make(sd, k, jp, ko); rows.append((org[:, :120], out[:, :120]) if CELLS == 10 else (org[:, :240], out[:, :240])); print(k, jp, '→', ko)
    CELLS = 10
    def spaced(a):                                                       # 게임처럼 칸마다 13px 간격(1px 틈)으로
        n = a.shape[1] // 12; b = np.zeros((12, n * 13), bool)
        for c in range(n): b[:, c * 13:c * 13 + 12] = a[:, c * 12:c * 12 + 12]
        return b
    W = 20 * 13
    im = Image.new('L', ((W * 2 + 20) * S, len(rows) * 16 * S), 30)
    for i, (o, n) in enumerate(rows):
        for j, a in enumerate((o, n)):
            b = spaced(a); im.paste(Image.fromarray((b * 255).astype(np.uint8)).resize((b.shape[1] * S, 12 * S), Image.NEAREST), (j * (W + 20) * S, i * 16 * S))
    out = os.path.join(ROOT, 'work', 'check', '그림미리보기_곡명.png'); im.save(out); print('→', out)


if __name__ == '__main__':
    main()

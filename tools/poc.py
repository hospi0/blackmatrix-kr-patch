# -*- coding: utf-8 -*-
r"""PoC (2026-12-14) — 받은 화면 «대사»(毎日使って…)·«이름대사»(【{F101}】それでも、)를 한글로
  한글 음절 = 한자 칸 304~ 에 차례로(가타카나·히라가나 칸은 이름 변수 때문에 그대로) · 갈무리11
  SYSTEM.DAT 폰트 제자리 + SCENARIO.DAT 다시 짜기(tools/scen_build.py, 크기 같아야 제자리 — 다르면 멈춤)
  python tools/poc.py          → work/out/poc/ 에 파일만 만들고 검사(디스크 안 씀)
  python tools/poc.py --disc   → 원본 트랙 1 사본 work/out/poc/…(Track 1).bin 에 제자리 쓰기 + EDC/ECC  ⛔하스피 허락 후"""
import os, sys, struct, shutil, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import psi, scen_build, kfont, fontmap, iso
from cdrom_ecc import recalc_sector
OUT = os.path.join(ROOT, 'work', 'out', 'poc')
FONT_OFF = 0x2E000; SLOT0 = 304
PUNCT = {',': 18, '.': 19, '?': 20, '!': 21, '『': 7, '』': 29, '【': 8, '】': 30, '…': 31, '~': 38, '(': 0, ')': 22}
KO = {
    '{sp}毎日使っているうちに、だんだん\n{sp}『良い物』に思えてくるという\n{sp}『アレ』ですか！！':
        '{sp}매일 쓰다 보니 점점\n{sp}『좋은 물건』으로 느껴진다는\n{sp}『그거』 말입니까!!',
    '【{F101}】\n{sp}それでも、': '【{F101}】\n{sp}그래도,',
}


class Codec:
    def __init__(self, texts):
        sy = sorted({c for t in texts for c in t if '가' <= c <= '힣'})
        self.slot = {c: SLOT0 + i for i, c in enumerate(sy)}

    def encode(self, s):
        out = []; i = 0
        while i < len(s):
            if s.startswith('{sp}', i): out.append(0x20); i += 4; continue
            if s[i] == '{':
                j = s.index('}', i); out.append(int(s[i + 1:j], 16)); i = j + 1; continue
            c = s[i]; i += 1
            if c == '\n': out.append(0xF000)
            elif c == ' ': out.append(0x20)
            elif c in self.slot: out.append(self.slot[c])
            elif c in PUNCT: out.append(PUNCT[c])
            else: raise SystemExit('⛔ 인코딩 없는 글자 %r' % c)
        return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    os.makedirs(OUT, exist_ok=True)
    D = iso.Disc(1)
    sysd = bytearray(D.read('SYSTEM.DAT')); scd = D.read('SCENARIO.DAT')
    cod = Codec(KO.values())
    for c, k in cod.slot.items(): sysd[FONT_OFF + k * 24:FONT_OFF + k * 24 + 24] = kfont.glyph_bytes(c)
    T = fontmap.table(); msg = {}
    import scen
    for ei, blk, base in psi.entries(scd):
        L, _, _ = psi.disasm(blk)
        for r in L:
            if r[0] == 'msg':
                ja = scen.decode(blk, r[3]['t'], r[2], T)
                if ja in KO: msg[(ei, r[3]['t'])] = cod.encode(KO[ja])
    print('바꾼 메시지', len(msg), '· 음절', len(cod.slot), dict(sorted((v, k) for k, v in cod.slot.items())[:3]))
    nsc = scen_build.rebuild(scd, msg)
    print('SCENARIO', len(scd), '→', len(nsc))
    if len(nsc) != len(scd): raise SystemExit('⛔ 크기 달라짐 — PoC 는 제자리만')
    open(os.path.join(OUT, 'SYSTEM.DAT'), 'wb').write(sysd); open(os.path.join(OUT, 'SCENARIO.DAT'), 'wb').write(nsc)
    # 되읽기 검산: 바꾼 메시지가 다시 풀리는지
    n = 0
    for ei, blk, base in psi.entries(nsc):
        L, p, e = psi.disasm(blk); assert p == e
        for r in L:
            if r[0] == 'msg' and (blk[r[3]['t']] << 8 | blk[r[3]['t'] + 1]) in (0x20, 8) and any(
                    (blk[i] << 8 | blk[i + 1]) >= SLOT0 and (blk[i] << 8 | blk[i + 1]) < SLOT0 + len(cod.slot) for i in range(r[3]['t'], r[2], 2)): n += 1
    print('되풀기 OK · 한글 든 메시지', n)
    if '--disc' in sys.argv:
        src = iso.ROMS[1]; dst = os.path.join(OUT, os.path.basename(src)); shutil.copyfile(src, dst)
        with open(dst, 'r+b') as f:
            for name, data in (('SYSTEM.DAT', bytes(sysd)), ('SCENARIO.DAT', nsc)):
                lba = next(l for p, l, s in D.files if p.lstrip('/').upper() == name)
                for k in range(0, len(data), 2048):
                    f.seek((lba + k // 2048) * 2352); raw = bytearray(f.read(2352))
                    raw[16:2064] = data[k:k + 2048].ljust(2048, b'\0'); f.seek((lba + k // 2048) * 2352); f.write(recalc_sector(bytes(raw)))
        h = hashlib.md5(open(dst, 'rb').read()).hexdigest(); print('트랙 1', dst, h)


if __name__ == '__main__':
    main()

# 블랙/매트릭스 (세가 새턴 일본판 Rerelease) 한글 패치

Black/Matrix (Japan) (Rerelease) 세가 새턴판 한글 패치 저장소입니다. 패치 파일은 릴리즈에 있습니다.

## 들어간 것
- 스토리 대사 전부 — 대본 해석기를 다시 짜서 문장 길이 제한 없이(`tools/scen_build.py`, `tools/psi.py`)
- 아이템·무기·마법·시스템 문구(`PARAMETA.DAT`), 메뉴·확인 문구(`1ST.BIN`·`SYSTEM.DAT`·`CHAR.DAT`, `tools/menu_text.py`)
- 이름 입력 한글 자판
- 그림 글자: 행동 이름·전투 글자·저장 머리(`tools/gfx_sprite.py`), 검은 화면 문구·장 끝·경고·미니게임 설명(`tools/gfx_scr.py`),
  전투 소개 카드 51장·전투 결과·순위(`tools/gfx_card.py`), 사운드 모드 곡명(`tools/gfx_song.py`)
- 동영상 음성 자막: 오프닝·프롤로그·엔딩 6편(TrueMotion 1 16비트 띠 다시 부호화 `tools/movsub.py`, 트랙 2 다시 깔기 `tools/track2.py`)

## 빌드
```
python tools/build.py --disc     # work/build → 트랙 1·2 (원본 트랙은 읽기만)
python tools/make_dist.py        # xdelta·readme·zip
```
원본 디스크 이미지와 빌드 결과물은 저장소에 없습니다.

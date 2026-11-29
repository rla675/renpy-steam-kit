# renpy-steam-kit

Ren'Py 비주얼 노벨을 스팀에 낼 때 필요한 것들을 모은 작은 툴킷입니다.
『여우 퇴마사는 존중받고 싶었다』(Steam App 5036480)를 출시하면서 실제로 부딪힌 문제를 해결한 코드를, 다른 게임에서도 쓸 수 있게 정리했습니다.

- **DLC 잠금/해제**: 별도 디포로 DLC를 붙이고, 스팀에 실제 보유 여부를 확인
- **스팀덱 / SteamOS 감지**: Steam API 없이 감지해서 `variant "steam_deck"` 스타일 적용
- **긴급 화면 가리기**: 키 하나로 화면을 가리고 소리를 멈춤
- **빌드 점검 스크립트**: 스팀에 올리기 전에 "실행 파일 없음", 리눅스 실행 권한, 번역 중복 같은 사고를 미리 잡음
- **SteamCMD 업로드 스크립트**: 본편 + DLC 디포를 빌드 하나로 올리고 beta 브랜치에 라이브
- **번역 스텁 채우기**: `renpy translate`로 만든 빈 번역 파일에 번역문을 순서대로 채움

Ren'Py 8.3에서 테스트했습니다. 코드만 들어 있고 그림·음악·폰트는 없습니다.

---

## 설치

`game/steam_kit/` 폴더를 내 프로젝트의 `game/` 안에 그대로 복사합니다.

```
my_game/
  game/
    steam_kit/
      steamkit_dlc.rpy
      steamkit_deck.rpy
      steamkit_panic.rpy   ← 필요 없으면 지워도 됨
```

모든 함수는 `steamkit` 네임스페이스 안에 있어서 기존 코드와 이름이 겹치지 않습니다.

---

## 1. DLC 잠금 / 해제

### 원리

1. DLC 파일은 **DLC 디포에만** 넣습니다. 구매하지 않은 사람은 파일 자체를 받지 않습니다.
   → 메인 메뉴 버튼은 파일이 있을 때만 보여 줍니다.
2. 파일이 있어도, 스팀으로 실행했다면 스팀에 보유 여부를 한 번 더 확인합니다.
   → 파일만 복사해 온 경우에는 "구매하면 열립니다" + 상점 버튼이 보이고 에피소드는 잠깁니다.
3. 스팀 없이 실행하면(개발·테스트) `steamkit.ALLOW_WITHOUT_STEAM` 값을 따릅니다. 기본값은 `True`.

### 본편 쪽

DLC 등록은 **본편**에서 합니다. (DLC가 없는 사람에게도 "없다"는 걸 판단해야 하므로)

```renpy
init python:
    steamkit.register_dlc("side", appid=1234560, marker="dlc_sidestory/side_menu.rpy")
```

- `appid` : Steamworks에서 만든 DLC 앱 ID
- `marker` : DLC 디포에만 들어 있는 파일 (`game/` 기준 경로)

메인 메뉴(`screens.rpy`의 `screen navigation()`)에 버튼을 넣습니다.

```renpy
if main_menu:
    textbutton _("Start") action Start()

    if steamkit.dlc_present("side") and renpy.has_screen("side_menu"):
        textbutton _("Side Story") action ShowMenu("side_menu")
```

> 버튼이 하나 늘면 메인 메뉴 버튼 묶음이 위로 올라갑니다. 제목 아래에 버전 글자 등을 두었다면 겹치지 않는지 꼭 확인하세요.

### DLC 쪽

`examples/dlc_sidestory/` 를 참고하세요. DLC 화면에서 쓰는 것들:

| 코드 | 설명 |
|---|---|
| `steamkit.dlc_owned("side")` | 플레이 가능 여부 (True/False) |
| `steamkit.StartIfOwned("side", "label")` | 보유했을 때만 라벨 시작, 아니면 버튼 비활성화 |
| `steamkit.OpenDLCStore("side")` | 스팀 오버레이로 DLC 상점 열기 (오버레이가 없으면 브라우저) |
| `steamkit.mark_seen("label")` / `steamkit.seen("label")` | 에피소드 "봤음" 기록 |

### DLC zip 구조

DLC zip의 맨 위는 `game/` 이어야 합니다. 그래야 본편 설치 폴더에 그대로 덮어씌워집니다.

```
MyGame_DLC.zip
  game/
    dlc_sidestory/...
    tl/english/dlc_sidestory/...
```

### 번역 주의

DLC의 `tl/` 파일에 **본편 번역에 이미 있는 문자열**(`old "..."`)을 다시 넣으면 Ren'Py가 시작할 때 에러가 납니다.
메뉴 버튼 이름처럼 본편에서 쓰는 문자열은 본편 쪽 번역에만 두세요. `tools/check_build.py --dlc` 가 이걸 잡아 줍니다.

---

## 2. 스팀덱 / SteamOS 감지

설치만 하면 자동으로 동작합니다. 스팀덱에서 실행되면 `config.variants` 맨 앞에 `"steam_deck"` 이 들어갑니다.

```renpy
style say_dialogue:
    variant "steam_deck"
    size 34
```

```renpy
if steamkit.is_steam_deck():
    ...
```

- 스팀이 넘겨주는 환경 변수(`SteamDeck=1`, 게임 모드의 `SteamOS=1` + `SteamGamepadUI=1`)로 판단하므로 Steam API DLL이 필요 없습니다.
- Bazzite 같은 SteamOS 계열 배포판의 게임 모드도 스팀덱으로 봅니다. 끄려면 `steamkit.TREAT_GAMEPAD_UI_AS_DECK = False`.

---

## 3. 긴급 화면 가리기

기본 키는 키보드 **Tab**, 게임패드 **X**. 누르면 화면이 검게 가려지고 음악·효과음·음성이 일시정지됩니다. 다시 누르면 돌아옵니다.

```renpy
init -800 python:
    steamkit.PANIC_KEYS = [ "K_F9" ]   # 키 바꾸기
    steamkit.PANIC_PAD = [ ]           # 패드 끄기
    # steamkit.PANIC_ENABLED = False   # 기능 끄기
```

Tab은 Ren'Py 기본값에서 "넘기기 토글"이라, 이 모듈이 Tab을 쓰면 그 기능은 빠집니다.

---

## 4. 빌드 점검 (`tools/check_build.py`)

```sh
python3 tools/check_build.py dist/MyGame-1.0-pc.zip --exe MyGame
python3 tools/check_build.py dist/MyGame-1.0-pc.zip --exe MyGame --dlc dist/MyGame_DLC.zip
```

잡아 주는 것:

- zip 안에 최상위 폴더가 한 겹 더 있음 → 스팀에서 **"Missing game executable"**
- `MyGame.exe` / `MyGame.sh` 가 맨 위에 없음
- 리눅스 실행 파일에 실행 권한이 없음 → 리눅스·스팀덱에서 실행 안 됨
- 테스트 세이브, `traceback.txt`, `log.txt` 가 들어 있음
- `.rpyc` 없이 `.rpy` 만 있음
- DLC zip 맨 위가 `game/` 이 아님
- 본편과 DLC의 번역 문자열 중복

오류가 있으면 종료 코드 1을 돌려주므로 빌드 스크립트에 넣어 쓸 수 있습니다.

---

## 5. SteamCMD 업로드 (`tools/steam_upload.sh`)

리눅스, WSL, SteamOS 데스크톱 모드에서 동작합니다.

```sh
cp tools/upload.conf.example tools/upload.conf   # 값 채우기
./tools/steam_upload.sh
```

```ini
APP_ID=1234560
BRANCH=beta
EXE=MyGame
DEPOT=1234561:../dist/MyGame-1.0.0-pc.zip
DEPOT=1234570:../dist/MyGame_DLC.zip
```

- 디포 여러 개를 빌드 하나로 올리고 `BRANCH` 에 라이브로 겁니다.
- **기본 브랜치(default)에는 걸지 않습니다.** 테스트 후 Steamworks 웹에서 직접 반영하세요.
- zip 안 최상위 폴더가 한 겹 더 있으면 자동으로 벗깁니다.
- `MyGame.sh` 실행 권한이 빠져 있으면 다시 붙입니다.
- 세이브와 로그 파일은 업로드에서 뺍니다.
- 비밀번호와 Steam Guard 코드는 SteamCMD가 직접 물어봅니다. 설정 파일에 비밀번호를 쓰지 마세요.

> 윈도우에서 압축하거나 올리면 리눅스 실행 권한이 빠질 수 있습니다. 윈도우 사용자도 **WSL에서 이 스크립트를 쓰는 걸** 권장합니다.

### Steamworks 실행 옵션

| OS | Executable |
|---|---|
| Windows | `MyGame.exe` |
| Linux + SteamOS | `MyGame.sh` |

실행 옵션을 바꾼 뒤에는 **Publish** 까지 해야 반영됩니다. 오타(예: `MyGame,sh`) 하나로 리눅스·스팀덱 유저 전원이 실행을 못 하게 되니, 게시 후 리눅스 기기에서 꼭 한 번 실행해 보세요.

---

## 6. 번역 스텁 채우기 (`tools/tl_fill.py`)

`renpy.sh <프로젝트> translate english` 로 만든 빈 번역 파일에 번역문을 채웁니다.
번역 ID(라벨_해시)를 Ren'Py가 만든 그대로 쓰기 때문에 직접 계산할 필요가 없습니다.

```sh
# 대사: 한 줄에 한 대사, 원문 순서대로
python3 tools/tl_fill.py dialogue game/tl/english/ep1.rpy ep1_en.txt

# 문자열: 원문<TAB>번역문
python3 tools/tl_fill.py strings game/tl/english/menu.rpy menu_en.tsv
```

대사 줄 수가 맞지 않으면 아무것도 쓰지 않고 멈춥니다.

---

## 라이선스

MIT. 자유롭게 쓰고 고치고 상업 게임에 넣어도 됩니다. 저작권 표시만 남겨 주세요.

---

## English

A small toolkit for shipping Ren'Py visual novels on Steam, extracted from a released game.

- `game/steam_kit/steamkit_dlc.rpy` — DLC gating: separate DLC depot + Steam ownership check (`steamkit.register_dlc`, `dlc_present`, `dlc_owned`, `StartIfOwned`, `OpenDLCStore`).
- `game/steam_kit/steamkit_deck.rpy` — Steam Deck / SteamOS game-mode detection without the Steam API; adds a `"steam_deck"` style variant.
- `game/steam_kit/steamkit_panic.rpy` — panic key (Tab / pad X) that blacks out the screen and pauses audio.
- `tools/check_build.py` — pre-upload checks: nested top folder ("Missing game executable"), missing exe/sh, Linux exec bits, leftover saves/logs, `.rpy` without `.rpyc`, duplicate translation strings between base game and DLC.
- `tools/steam_upload.sh` — SteamCMD upload of base + DLC depots in one build, set live on a beta branch only (never default). Linux/WSL.
- `tools/tl_fill.py` — fill `renpy translate` stubs in order from a text/TSV file, keeping Ren'Py's own translation IDs.

Tested with Ren'Py 8.3. Code only, no assets. MIT licensed.

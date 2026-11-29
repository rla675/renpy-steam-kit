#!/bin/sh
# =============================================================================
# renpy-steam-kit : SteamCMD 업로드 (Linux / WSL / SteamOS 데스크톱 모드)
#
#  여러 디포(본편 + DLC)를 빌드 하나로 올리고, 지정한 브랜치(기본 beta)에 라이브로 겁니다.
#  기본 브랜치(default)는 건드리지 않습니다. 기본 브랜치 반영은 Steamworks 웹에서 직접 하세요.
#
#  리눅스에서 올리면 .sh 와 lib/py3-linux-* 의 실행 권한이 그대로 유지됩니다.
#  (윈도우에서 압축·업로드하면 권한이 빠져서 리눅스·스팀덱에서 실행이 안 될 수 있습니다)
#
#  사용법
#    cp upload.conf.example upload.conf   # 값 채우기
#    ./steam_upload.sh                    # 또는 ./steam_upload.sh 다른설정.conf
#
#  로그인 비밀번호와 Steam Guard 코드는 SteamCMD가 직접 물어봅니다. 이 스크립트는 저장하지 않습니다.
# =============================================================================
set -eu

HERE="$(cd "$(dirname "$0")" && pwd)"
CONF="${1:-$HERE/upload.conf}"
[ -f "$CONF" ] || { echo "config not found: $CONF  (copy upload.conf.example)"; exit 1; }

APP_ID=""; BRANCH="beta"; DESC="renpy build"; EXE=""; STEAM_USER=""
DEPOTS=""
while IFS= read -r line || [ -n "$line" ]; do
  case "$line" in
    ''|'#'*) continue ;;
    DEPOT=*) DEPOTS="$DEPOTS
${line#DEPOT=}" ;;
    APP_ID=*) APP_ID="${line#APP_ID=}" ;;
    BRANCH=*) BRANCH="${line#BRANCH=}" ;;
    DESC=*) DESC="${line#DESC=}" ;;
    EXE=*) EXE="${line#EXE=}" ;;
    STEAM_USER=*) STEAM_USER="${line#STEAM_USER=}" ;;
  esac
done < "$CONF"

[ -n "$APP_ID" ] || { echo "APP_ID is empty"; exit 1; }
[ -n "$DEPOTS" ] || { echo "no DEPOT= lines"; exit 1; }
case "$BRANCH" in default|public) echo "BRANCH=$BRANCH is not allowed here. Set live on default from the Steamworks website."; exit 1 ;; esac

WORK="$HERE/_upload"
rm -rf "$WORK"; mkdir -p "$WORK/output"

FIRST=1
echo "$DEPOTS" | while IFS= read -r d; do [ -n "$d" ] && echo "$d"; done > "$WORK/depots.txt"

while IFS= read -r d; do
  id="${d%%:*}"; src="${d#*:}"
  case "$src" in /*) ;; *) src="$(cd "$(dirname "$CONF")" && pwd)/$src" ;; esac
  dst="$WORK/depot_$id"
  mkdir -p "$dst"

  if [ -d "$src" ]; then
    cp -a "$src/." "$dst/"
  elif [ -f "$src" ]; then
    unzip -q "$src" -d "$dst"
  else
    echo "depot $id: not found: $src"; exit 1
  fi

  # zip 안에 최상위 폴더가 한 겹 더 있으면 자동으로 벗김 (단, DLC처럼 game/ 이 맨 위인 경우는 그대로)
  n=$(ls -A "$dst" | wc -l)
  only=$(ls -A "$dst" | head -n1)
  if [ "$n" -eq 1 ] && [ -d "$dst/$only" ] && [ "$only" != "game" ]; then
    echo "depot $id: removing extra top folder '$only/'"
    mv "$dst/$only" "$WORK/_tmp_$id"; rmdir "$dst"; mv "$WORK/_tmp_$id" "$dst"
  fi

  if [ "$FIRST" -eq 1 ] && [ -n "$EXE" ]; then
    [ -f "$dst/$EXE.exe" ] || echo "WARNING: $EXE.exe not at depot root"
    if [ -f "$dst/$EXE.sh" ]; then
      [ -x "$dst/$EXE.sh" ] || { echo "fixing +x on $EXE.sh and linux libs"; chmod +x "$dst/$EXE.sh"; find "$dst/lib" -path '*py*-linux-*' -type f ! -name '*.so*' -exec chmod +x {} + 2>/dev/null || true; }
    else
      echo "WARNING: $EXE.sh not at depot root (Linux/SteamOS launch option will fail)"
    fi
  fi
  FIRST=0

  cat > "$WORK/depot_$id.vdf" <<V
"DepotBuild"
{
  "DepotID" "$id"
  "ContentRoot" "$dst/"
  "FileMapping" { "LocalPath" "*" "DepotPath" "." "recursive" "1" }
  "FileExclusion" "*.rpymc"
  "FileExclusion" "game/saves/*"
  "FileExclusion" "traceback.txt"
  "FileExclusion" "log.txt"
}
V
  echo "  \"$id\" \"$WORK/depot_$id.vdf\"" >> "$WORK/depot_lines.txt"
done < "$WORK/depots.txt"

{
  echo '"AppBuild"'
  echo '{'
  echo "  \"AppID\" \"$APP_ID\""
  echo "  \"Desc\" \"$DESC\""
  echo "  \"SetLive\" \"$BRANCH\""
  echo "  \"BuildOutput\" \"$WORK/output/\""
  echo '  "Depots"'
  echo '  {'
  cat "$WORK/depot_lines.txt"
  echo '  }'
  echo '}'
} > "$WORK/app_build.vdf"

echo "----- app_build.vdf -----"; cat "$WORK/app_build.vdf"; echo "-------------------------"

STEAMCMD="$HERE/steamcmd/steamcmd.sh"
if command -v steamcmd >/dev/null 2>&1; then
  STEAMCMD="$(command -v steamcmd)"
elif [ ! -x "$STEAMCMD" ]; then
  echo "downloading SteamCMD..."
  mkdir -p "$HERE/steamcmd"
  curl -sSL https://steamcdn-a.akamaihd.net/client/installer/steamcmd_linux.tar.gz | tar xz -C "$HERE/steamcmd"
fi

if [ -z "$STEAM_USER" ]; then printf "Steam login name: "; read -r STEAM_USER; fi
"$STEAMCMD" +login "$STEAM_USER" +run_app_build "$WORK/app_build.vdf" +quit

echo
echo "Look for \"Success\" above. Build is live on branch \"$BRANCH\" only."

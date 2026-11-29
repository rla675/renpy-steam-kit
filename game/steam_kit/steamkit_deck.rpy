## =============================================================================
## renpy-steam-kit : 스팀덱 / SteamOS 감지
##
##  - Steam API DLL 없이도 스팀덱을 감지합니다.
##    (스팀이 게임 실행 환경에 SteamDeck=1, 게임 모드에는 SteamGamepadUI=1 을 넘겨줍니다)
##  - 감지되면 config.variants 맨 앞에 "steam_deck" 을 넣어서,
##    스타일과 스크린에서  variant "steam_deck"  으로 따로 크기를 맞출 수 있습니다.
##  - 1280x800 화면에 맞게 "large" 대신 "medium" / "touch" 변형을 함께 켭니다.
##
##  예시
##      style say_dialogue:
##          variant "steam_deck"
##          size 34
## =============================================================================

## 변형(variant)은 스타일이 만들어지기 전에 정해져야 하므로 가능한 한 이른 시점에 실행합니다.
## (Ren'Py가 허용하는 게임 쪽 최소 우선순위가 -999 입니다)
init -999 python in steamkit:

    import os as _os

    ## 게임 모드(빅 픽처)로 실행된 리눅스 PC도 스팀덱처럼 다룰지 여부.
    ## Bazzite·ChimeraOS 같은 SteamOS 계열 배포판의 게임 모드도 여기에 해당합니다.
    TREAT_GAMEPAD_UI_AS_DECK = True

    def is_steam_deck():
        try:
            env = _os.environ
            if env.get("SteamDeck") == "1":
                return True
            if TREAT_GAMEPAD_UI_AS_DECK and env.get("SteamOS") == "1" and env.get("SteamGamepadUI") == "1":
                return True
        except Exception:
            pass
        return False

    def is_steamos():
        try:
            return _os.environ.get("SteamOS") == "1"
        except Exception:
            return False

    def _apply_deck_variants():
        import store
        variants = store.config.variants

        if "steam_deck" in variants:
            return

        variants.insert(0, "steam_deck")

        if "large" in variants:
            variants.remove("large")

        for v in ("medium", "touch"):
            if v not in variants:
                variants.append(v)

    if is_steam_deck():
        _apply_deck_variants()

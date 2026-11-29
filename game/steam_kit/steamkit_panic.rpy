## =============================================================================
## renpy-steam-kit : 긴급 화면 가리기 (매너 모드)
##
##  지정한 키를 누르면 화면을 검게 가리고 음악·효과음·음성을 일시정지합니다.
##  같은 키를 한 번 더 누르면 원래대로 돌아옵니다.
##  가리는 동안에는 클릭·메뉴 키가 게임으로 넘어가지 않습니다.
##
##  기본 키 : 키보드 Tab / 게임패드 X
##  끄려면  : steamkit.PANIC_ENABLED = False  (init 0 이전에)
##  키 바꾸기: steamkit.PANIC_KEYS, steamkit.PANIC_PAD 수정
##
##  주의: Tab은 Ren'Py 기본값에서 "넘기기 토글"입니다. 이 모듈을 켜면 Tab에서 그 기능을 뺍니다.
## =============================================================================

init -900 python in steamkit:

    PANIC_ENABLED = True
    PANIC_KEYS = [ "K_TAB" ]
    PANIC_PAD = [ "pad_x_press" ]
    PANIC_CHANNELS = ( "music", "sound", "voice" )

    def panic_toggle():
        on = renpy.get_screen("steamkit_panic") is None

        for ch in PANIC_CHANNELS:
            try:
                renpy.music.set_pause(on, channel=ch)
            except Exception:
                pass

        if on:
            renpy.show_screen("steamkit_panic")
        else:
            renpy.hide_screen("steamkit_panic")

        renpy.restart_interaction()


init 1 python:

    if steamkit.PANIC_ENABLED:

        config.keymap["steamkit_panic"] = list(steamkit.PANIC_KEYS)

        for _k in steamkit.PANIC_KEYS:
            if _k in config.keymap.get("toggle_skip", [ ]):
                config.keymap["toggle_skip"] = [ k for k in config.keymap["toggle_skip"] if k != _k ]

        for _p in steamkit.PANIC_PAD:
            config.pad_bindings[_p] = [ "steamkit_panic" ]

        try:
            renpy.clear_keymap_cache()
        except Exception:
            pass

        if "steamkit_panic_listener" not in config.overlay_screens:
            config.overlay_screens.append("steamkit_panic_listener")


screen steamkit_panic_listener():
    zorder 99997
    key "steamkit_panic" action Function(steamkit.panic_toggle)


screen steamkit_panic():
    zorder 99999
    modal True
    add Solid("#000")
    key "steamkit_panic" action Function(steamkit.panic_toggle)
    key "dismiss" action NullAction()
    key "game_menu" action NullAction()

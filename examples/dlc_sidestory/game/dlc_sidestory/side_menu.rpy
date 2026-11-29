## =============================================================================
## [DLC 디포에 넣는 파일] 외전 메뉴 예시
##  이 폴더(game/dlc_sidestory/)를 통째로 DLC 디포에 넣습니다.
##  본편에는 examples/snippets/base_game_register.rpy 의 등록 코드가 있어야 합니다.
## =============================================================================

init python:
    SIDE_EPISODES = [
        ("side_ep1", _("Episode 1"), _("The morning after the ending.")),
    ]

screen side_menu():

    tag menu

    use game_menu(_("Side Story")):

        vbox:
            spacing 18

            $ owned = steamkit.dlc_owned("side")

            if owned:
                text _("A side story you can enjoy separately from the main game.")
            else:
                hbox:
                    spacing 30
                    text _("Unlocks as soon as you own the DLC.") yalign 0.5
                    textbutton _("Open Store Page") action steamkit.OpenDLCStore("side") yalign 0.5

            null height 6

            for lab, title, blurb in SIDE_EPISODES:
                vbox:
                    spacing 2
                    hbox:
                        spacing 24
                        textbutton title action steamkit.StartIfOwned("side", lab)
                        if steamkit.seen(lab):
                            text _("Seen") yalign 0.5
                    text blurb xoffset 24

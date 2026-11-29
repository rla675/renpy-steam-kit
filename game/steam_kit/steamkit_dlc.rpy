## =============================================================================
## renpy-steam-kit : DLC 잠금 / 해제
##
##  스팀 DLC를 "별도 디포 + 보유 확인" 방식으로 붙이는 모듈입니다.
##
##  동작 방식
##   1) DLC 파일은 DLC 디포에만 들어 있으므로, 구매하지 않은 사람에게는 파일 자체가 없습니다.
##      → 메인 메뉴 버튼은 steamkit.dlc_present("키") 가 True일 때만 보여 주면 됩니다.
##   2) 파일이 있어도 스팀으로 실행했다면 스팀에 실제 보유 여부를 한 번 더 물어봅니다.
##      (파일만 복사해 온 경우를 막기 위함)
##   3) 스팀 없이 실행한 경우(개발·테스트, DRM-free 배포)는 ALLOW_WITHOUT_STEAM 값을 따릅니다.
##
##  사용법 (게임 쪽 아무 .rpy 파일)
##
##      init python:
##          steamkit.register_dlc("side", appid=1234560, marker="dlc_side/side_menu.rpy")
##
##      # 메인 메뉴(navigation 스크린)
##      if steamkit.dlc_present("side"):
##          textbutton _("외전") action ShowMenu("side_menu")
##
##      # DLC 화면 안
##      $ owned = steamkit.dlc_owned("side")
##      textbutton _("상점 페이지 열기") action steamkit.OpenDLCStore("side")
## =============================================================================

init -900 python in steamkit:

    import store

    ## 스팀 없이 실행했을 때 DLC를 보유한 것으로 볼지 여부.
    ## 스팀 전용 판매라면 True(개발·테스트가 편함), DRM-free 판매를 따로 한다면 그대로 True,
    ## 반대로 스팀 없이 실행하면 무조건 잠그고 싶다면 False.
    ALLOW_WITHOUT_STEAM = True

    STORE_URL = "https://store.steampowered.com/app/%d/"

    _DLC = { }

    def register_dlc(key, appid, marker=None):
        """
        DLC를 등록합니다.

        `key`    게임 안에서 쓸 이름 (예: "side")
        `appid`  스팀 DLC 앱 ID (정수)
        `marker` DLC 디포에만 들어 있는 파일의 game/ 기준 경로.
                 이 파일이 없으면 DLC가 설치되지 않은 것으로 봅니다.
        """
        _DLC[key] = dict(appid=int(appid), marker=marker)

    def _info(key):
        if key not in _DLC:
            raise Exception("steamkit: DLC %r is not registered. Call steamkit.register_dlc() first." % (key,))
        return _DLC[key]

    def _steam():
        """스팀 API가 초기화되어 있으면 Ren'Py의 스팀 모듈을, 아니면 None을 돌려줍니다."""
        try:
            return getattr(store.achievement, "steam", None)
        except Exception:
            return None

    def steam_running():
        return _steam() is not None

    def dlc_present(key):
        """DLC 파일이 설치되어 있는지 (메인 메뉴 버튼 표시용)."""
        marker = _info(key)["marker"]
        if marker is None:
            return True
        try:
            return renpy.loadable(marker)
        except Exception:
            return False

    def dlc_owned(key):
        """DLC를 실제로 플레이할 수 있는지 (에피소드 잠금 해제용)."""
        info = _info(key)

        if not dlc_present(key):
            return False

        st = _steam()
        if st is None:
            return ALLOW_WITHOUT_STEAM

        try:
            return bool(st.dlc_installed(info["appid"]))
        except Exception:
            ## 스팀 API 호출 자체가 실패하면 파일이 있다는 사실을 믿는다.
            return True

    def open_store(key):
        """스팀 오버레이로 DLC 상점 페이지를 엽니다. 오버레이를 못 쓰면 브라우저로 엽니다."""
        appid = _info(key)["appid"]

        st = _steam()
        if st is not None:
            try:
                st.activate_overlay_to_store(appid)
                return
            except Exception:
                pass

        try:
            renpy.run(store.OpenURL(STORE_URL % appid))
        except Exception:
            pass

    class OpenDLCStore(store.Action):
        """스크린 언어용 액션: textbutton "상점" action steamkit.OpenDLCStore("side")"""

        def __init__(self, key):
            self.key = key

        def __call__(self):
            open_store(self.key)

    class StartIfOwned(store.Action):
        """보유한 경우에만 라벨을 시작하고, 아니면 버튼을 비활성화합니다."""

        def __init__(self, key, label):
            self.key = key
            self.label = label

        def __call__(self):
            if dlc_owned(self.key):
                return store.Start(self.label)()

        def get_sensitive(self):
            return dlc_owned(self.key)


## 본 에피소드 기록 (DLC 화면에서 "봤음" 표시 등에 사용)
default persistent.steamkit_seen = None

init -900 python in steamkit:

    def mark_seen(name):
        if store.persistent.steamkit_seen is None:
            store.persistent.steamkit_seen = set()
        store.persistent.steamkit_seen.add(name)
        renpy.save_persistent()

    def seen(name):
        return name in (store.persistent.steamkit_seen or set())

## [DLC 디포에 넣는 파일] 에피소드 예시
## 마지막 return 앞에서 steamkit.mark_seen() 을 부르면 메뉴에 "Seen" 표시가 붙습니다.

label side_ep1:
    scene black with fade
    "This is a sample side-story episode."
    "Replace it with your own script."
    $ steamkit.mark_seen("side_ep1")
    return

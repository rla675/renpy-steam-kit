#!/usr/bin/env python3
"""
renpy-steam-kit : 번역 스텁 채우기

`renpy.sh <프로젝트> translate <언어>` 로 만든 빈 번역 파일(tl/<언어>/...rpy)에
번역문을 순서대로 채워 넣습니다. 번역 ID(라벨_해시)는 Ren'Py가 만든 그대로 두기 때문에
ID를 손으로 계산할 필요가 없습니다.

1) 대사 채우기
   번역문 파일: 한 줄에 한 대사, 원문 대사 순서 그대로 (빈 줄은 무시하지 않음 → 줄 수가 맞아야 함)

   python3 tl_fill.py dialogue game/tl/english/ep1.rpy ep1_en.txt

2) 문자열(메뉴·버튼 등) 채우기
   TSV 파일: 원문<TAB>번역문

   python3 tl_fill.py strings game/tl/english/menu.rpy menu_en.tsv

대사 줄 수가 맞지 않으면 아무것도 쓰지 않고 멈춥니다.
번역문에 큰따옴표(")가 있으면 자동으로 \\" 로 바꿉니다.
"""

import io
import re
import sys


def esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def read(path):
    with io.open(path, encoding="utf-8-sig") as f:
        return f.read()


def write(path, text):
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(text)


def fill_dialogue(tl_path, txt_path):
    lines = read(tl_path).split("\n")
    trans = read(txt_path).rstrip("\n").split("\n")

    targets = []
    for i in range(len(lines) - 1):
        cur, nxt = lines[i], lines[i + 1]
        ## Ren'Py 스텁 형식:
        ##     # e "원문"
        ##     e "원문"
        if (cur.startswith("    # ") and '"' in cur
                and nxt.startswith("    ") and not nxt.startswith(("    #", "    old ", "    new "))
                and '"' in nxt):
            targets.append(i + 1)

    if len(targets) != len(trans):
        sys.exit("line count mismatch: %s has %d dialogue lines, %s has %d lines. Nothing written."
                 % (tl_path, len(targets), txt_path, len(trans)))

    for idx, t in zip(targets, trans):
        ln = lines[idx]
        a = ln.index('"')
        b = ln.rindex('"')
        lines[idx] = ln[:a + 1] + esc(t) + ln[b:]

    write(tl_path, "\n".join(lines))
    print("filled %d dialogue lines -> %s" % (len(targets), tl_path))


def fill_strings(tl_path, tsv_path):
    table = {}
    for row in read(tsv_path).split("\n"):
        if not row.strip() or "\t" not in row:
            continue
        src, dst = row.split("\t", 1)
        table[src] = dst

    text = read(tl_path)
    count = [0]
    missing = []

    def rep(m):
        key = m.group(1).replace('\\"', '"').replace("\\\\", "\\")
        if key in table:
            count[0] += 1
            return 'old "%s"\n    new "%s"' % (m.group(1), esc(table[key]))
        missing.append(key)
        return m.group(0)

    text = re.sub(r'old "((?:[^"\\]|\\.)*)"\n    new "(?:[^"\\]|\\.)*"', rep, text)
    write(tl_path, text)

    print("filled %d strings -> %s" % (count[0], tl_path))
    for k in missing:
        print("  not in table: %s" % k)


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ("dialogue", "strings"):
        sys.exit(__doc__)

    if sys.argv[1] == "dialogue":
        fill_dialogue(sys.argv[2], sys.argv[3])
    else:
        fill_strings(sys.argv[2], sys.argv[3])


if __name__ == "__main__":
    main()

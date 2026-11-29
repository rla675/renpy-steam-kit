#!/usr/bin/env python3
"""
renpy-steam-kit : 스팀 업로드 전 빌드 점검

Ren'Py로 만든 배포용 zip(또는 폴더)을 스팀에 올리기 전에 자주 터지는 문제를 잡습니다.

  - zip 안에 최상위 폴더가 한 겹 더 있음  → 스팀에서 "실행 파일 없음" 에러
  - 리눅스 실행 파일(.sh, lib/py3-linux-*)에 실행 권한이 없음 → 리눅스·스팀덱에서 실행 안 됨
  - 테스트하다 남은 세이브, 로그, traceback.txt가 들어 있음
  - .rpy만 있고 .rpyc가 없음 (설치 폴더에 쓰기 권한이 없으면 실행 실패 가능)
  - 본편과 DLC의 번역 문자열(old "...")이 겹침 → Ren'Py가 시작할 때 에러

사용법
  python3 check_build.py MyGame-1.0-pc.zip --exe MyGame
  python3 check_build.py MyGame-1.0-pc.zip --exe MyGame --dlc MyGame_DLC.zip

종료 코드: 문제 없음 0, 경고만 있음 0, 오류 있음 1
"""

import argparse
import os
import re
import stat
import sys
import zipfile

OLD_RE = re.compile(r'^\s*old\s+"((?:[^"\\]|\\.)*)"\s*$', re.M)
LANG_RE = re.compile(r'^\s*translate\s+(\w+)\s+strings\s*:', re.M)

JUNK_NAMES = ("traceback.txt", "errors.txt", "log.txt", "lint.txt")


class Source(object):
    """zip 파일과 폴더를 같은 방식으로 읽기 위한 작은 래퍼."""

    def __init__(self, path):
        self.path = path
        self.is_zip = zipfile.is_zipfile(path)

        if self.is_zip:
            self.zf = zipfile.ZipFile(path)
            self.entries = {}
            for info in self.zf.infolist():
                if info.is_dir():
                    continue
                self.entries[info.filename] = info
        elif os.path.isdir(path):
            self.entries = {}
            for root, _dirs, files in os.walk(path):
                for fn in files:
                    full = os.path.join(root, fn)
                    rel = os.path.relpath(full, path).replace(os.sep, "/")
                    self.entries[rel] = full
        else:
            raise SystemExit("not a zip file or folder: %s" % path)

    def names(self):
        return list(self.entries.keys())

    def read_text(self, name):
        if self.is_zip:
            data = self.zf.read(self.entries[name])
        else:
            with open(self.entries[name], "rb") as f:
                data = f.read()
        return data.decode("utf-8-sig", "replace")

    def is_executable(self, name):
        if self.is_zip:
            info = self.entries[name]
            if info.create_system != 3:
                ## 윈도우에서 만든 zip은 권한 정보가 아예 없음
                return None
            mode = (info.external_attr >> 16) & 0o777
            return bool(mode & stat.S_IXUSR)
        return os.access(self.entries[name], os.X_OK)


class Report(object):

    def __init__(self):
        self.errors = []
        self.warnings = []

    def error(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)

    def show(self, title):
        print("== %s" % title)
        for e in self.errors:
            print("  [ERROR] " + e)
        for w in self.warnings:
            print("  [WARN ] " + w)
        if not self.errors and not self.warnings:
            print("  OK")


def top_folder(names):
    tops = set(n.split("/", 1)[0] for n in names)
    if len(tops) == 1:
        only = tops.pop()
        if all("/" in n for n in names):
            return only
    return None


def check_main(src, exe, rep):
    names = src.names()

    nested = top_folder(names)
    if nested:
        rep.error("zip 안에 최상위 폴더 '%s/' 가 한 겹 더 있습니다. 그 안의 파일들이 zip 맨 위에 오도록 다시 압축하세요. "
                  "(스팀이 실행 파일을 못 찾습니다)" % nested)
        names = [n[len(nested) + 1:] for n in names]
        prefix = nested + "/"
    else:
        prefix = ""

    if exe:
        win = exe + ".exe"
        lin = exe + ".sh"
        if win not in names:
            rep.warn("%s 가 맨 위에 없습니다. (윈도우 실행 옵션이 있다면 오류)" % win)
        if lin not in names:
            rep.warn("%s 가 맨 위에 없습니다. (리눅스·SteamOS 실행 옵션이 있다면 오류)" % lin)

    linux_bins = [n for n in names
                  if n.endswith(".sh") and "/" not in n
                  or re.match(r"lib/py\d-linux-[^/]+/[^/]+$", n) and not n.endswith((".so", ".txt"))]

    unknown = False
    for n in linux_bins:
        x = src.is_executable(prefix + n)
        if x is None:
            unknown = True
        elif not x:
            rep.error("실행 권한 없음: %s  (리눅스·스팀덱에서 실행 안 됨)" % n)

    if unknown:
        rep.warn("이 zip은 윈도우에서 만들어져 실행 권한 정보가 없습니다. 리눅스에서 압축하거나, "
                 "스팀 업로드를 리눅스/WSL에서 하세요.")

    for n in names:
        low = n.lower()
        base = low.rsplit("/", 1)[-1]
        if low.startswith("game/saves/") or "/saves/" in low and low.endswith(".save"):
            rep.error("세이브 파일이 들어 있습니다: %s" % n)
        elif base in JUNK_NAMES:
            rep.warn("테스트 찌꺼기 파일: %s" % n)

    check_rpyc(names, rep)
    return [prefix + n for n in names]


def check_rpyc(names, rep):
    s = set(names)
    missing = [n for n in names if n.endswith(".rpy") and n.startswith("game/") and (n + "c") not in s]
    if missing:
        rep.warn(".rpyc 없이 .rpy만 있는 파일 %d개 (예: %s). 설치 폴더에 쓰기 권한이 없으면 실행이 실패할 수 있습니다."
                 % (len(missing), missing[0]))


def collect_old_strings(src, names):
    """{(언어, old 문자열): [파일들]}"""
    found = {}
    for n in names:
        if not (n.endswith(".rpy") and "/tl/" in "/" + n):
            continue
        text = src.read_text(n)
        ## 파일 안에서 translate <lang> strings: 블록마다 언어를 따라감
        blocks = LANG_RE.split(text)
        ## split 결과: [앞부분, lang1, 본문1, lang2, 본문2, ...]
        for i in range(1, len(blocks) - 1, 2):
            lang = blocks[i]
            for m in OLD_RE.finditer(blocks[i + 1]):
                found.setdefault((lang, m.group(1)), []).append(n)
    return found


def check_dlc(main_src, main_names, dlc_src, rep):
    dlc_names = dlc_src.names()

    nested = top_folder(dlc_names)
    if nested and nested != "game":
        rep.error("DLC zip 안에 최상위 폴더 '%s/' 가 있습니다. zip 맨 위가 game/ 이어야 합니다." % nested)
    if not any(n.startswith("game/") for n in dlc_names):
        rep.error("DLC zip 맨 위에 game/ 폴더가 없습니다. 본편 위에 덮어씌워지지 않습니다.")

    main_set = set(n.split("/", 1)[1] if top_folder(main_names) else n for n in main_names)
    overlap = [n for n in dlc_names if n in main_set]
    if overlap:
        rep.warn("본편과 같은 경로의 파일 %d개를 DLC가 덮어씁니다 (예: %s). 의도한 게 아니라면 빼세요."
                 % (len(overlap), overlap[0]))

    check_rpyc(dlc_names, rep)

    a = collect_old_strings(main_src, main_names)
    b = collect_old_strings(dlc_src, dlc_names)
    dup = sorted(set(a) & set(b))
    for lang, s in dup[:20]:
        rep.error('번역 문자열 중복 (%s): old "%s"  → DLC 쪽 tl 파일에서 지우세요. (Ren\'Py 시작 시 에러)' % (lang, s))
    if len(dup) > 20:
        rep.error("... 외 %d개" % (len(dup) - 20))

    inner = collect_old_strings(dlc_src, dlc_names)
    for (lang, s), files in inner.items():
        if len(files) > 1:
            rep.error('DLC 안에서 번역 문자열 중복 (%s): old "%s"  %s' % (lang, s, ", ".join(files)))


def main():
    ap = argparse.ArgumentParser(description="Ren'Py 스팀 빌드 점검")
    ap.add_argument("main", help="본편 zip 또는 폴더")
    ap.add_argument("--exe", help="실행 파일 이름 (확장자 없이, 예: MyGame)")
    ap.add_argument("--dlc", action="append", default=[], help="DLC zip 또는 폴더 (여러 번 지정 가능)")
    args = ap.parse_args()

    failed = False

    main_src = Source(args.main)
    rep = Report()
    main_names = check_main(main_src, args.exe, rep)
    rep.show("main: " + args.main)
    failed |= bool(rep.errors)

    for d in args.dlc:
        rep = Report()
        check_dlc(main_src, main_names, Source(d), rep)
        rep.show("dlc: " + d)
        failed |= bool(rep.errors)

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

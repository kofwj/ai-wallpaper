#!/usr/bin/env python3
# Self-hosted font subsetting: collect all site text, emit woff2 into fonts/.
# Usage (rerun after each new batch to add new glyphs):
#   python3 tools/subset-fonts.py /tmp/fonts/NotoSansSC-VF.ttf /tmp/fonts/NotoSerifSC-VF.ttf
import glob
import os
import sys

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def collect_chars():
    chars = set(chr(c) for c in range(0x20, 0x7F))
    chars.update("，。、；：？！·—…「」『』（）《》〈〉【】“”‘’％×→←↑↓★☆")
    patterns = ["index.html", "wallpapers.json", "pages/*.html",
                "../ai-wallpaper-site-planning/*.json"]
    for pat in patterns:
        for path in glob.glob(os.path.join(SITE, pat)):
            try:
                chars.update(open(path, encoding="utf-8").read())
            except (OSError, UnicodeDecodeError):
                pass
    return "".join(sorted(chars))


def make(src, weight, out_name, text):
    font = TTFont(src)
    instantiateVariableFont(font, {"wght": weight}, inplace=True)
    opts = subset.Options(flavor="woff2", layout_features="*",
                          name_IDs="*", notdef_outline=True)
    ss = subset.Subsetter(options=opts)
    ss.populate(text=text)
    ss.subset(font)
    out = os.path.join(SITE, "fonts", out_name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    font.flavor = "woff2"
    font.save(out)
    print(out_name, os.path.getsize(out) // 1024, "KB")


def main():
    sans_src, serif_src = sys.argv[1], sys.argv[2]
    text = collect_chars()
    print("chars:", len(text))
    for w in (400, 500, 700):
        make(sans_src, w, "noto-sans-sc-%d.woff2" % w, text)
    for w in (600, 900):
        make(serif_src, w, "noto-serif-sc-%d.woff2" % w, text)


if __name__ == "__main__":
    main()

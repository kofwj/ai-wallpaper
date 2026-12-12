#!/usr/bin/env python3
"""打包前自检：分类按钮/页脚一致/内部词/计数/文件存在。任何一项不过退出码 1。"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
d = json.load(open("wallpapers.json"))
W, S = d["wallpapers"], d["series"]
index = open("index.html").read()
errs = []
# 1) 数据里的分类，首页必须有按钮
cats = sorted(set(w["category"] for w in W))
for c in cats:
    if f'data-f="{c}"' not in index: errs.append(f"分类「{c}」首页无筛选按钮")
# 2) 页脚全站一致（抽查代表页）
def foot(p):
    m = re.search(r"<footer>.*?</footer>", open(p).read(), re.S)
    return m.group(0).replace('href="pages/', 'href="').replace(' · <a href="/feed.xml">RSS 订阅</a>', '') if m else None
base = foot("index.html")
for p in ["pages/about.html", "pages/guide.html", "pages/terms.html", "pages/privacy.html",
          "pages/changelog.html", "404.html", f"pages/{W[-1]['id']}.html", f"pages/series-{S[-1]['id']}.html"]:
    if foot(p) != base: errs.append(f"页脚不一致: {p}")
# 2b) 共享样式：全站引 site.css 且不许再内联 footer 规则
import glob
for p in ["index.html", "404.html"] + glob.glob("pages/*.html"):
    h = open(p).read()
    if "/assets/site.css" not in h: errs.append(f"未引共享样式: {p}")
    for sel in ("footer{", "footer a{", ".topbar{", "a.brand{") + (() if p == "index.html" else (".eyebrow{",)):
        if sel in h: errs.append(f"仍内联共享样式 {sel}: {p}")
# 3) 访客文案内部词扫描
JARGON = ["提示词", "测试作", "试作", "pack", "seed", "种子", "cell", "Colab", "wpush", "入库"]
for s in S:
    for j in JARGON:
        if j in (s.get("desc") or ""): errs.append(f"系列 {s['id']} desc 含内部词「{j}」")
for w in W:
    for j in ["提示词", "测试作", "试作"]:
        if j in w["title"] or j in (w.get("caption") or ""): errs.append(f"{w['id']} 标题/说明含内部词「{j}」")
for e in d.get("extras", []):
    for j in ["测试", "试作", "产品图"]:
        if j in e["title"]: errs.append(f"{e['id']} 标题含内部词「{j}」")
# 4) 计数一致
sm = open("sitemap.xml").read().count("<loc>")
if sm != len(W) + len(S) + 6: errs.append(f"sitemap {sm} != 图{len(W)}+系列{len(S)}+6")
fd = open("feed.xml").read().count("<item>")
if fd != len(W): errs.append(f"feed {fd} != {len(W)}")
if sum(1 for w in W if "story" in w) != len(W): errs.append("有图缺故事")
# 5) 文件存在
for w in W:
    for k in ("file", "small_file"):
        if not os.path.exists(w[k]): errs.append(f"{w['id']} 缺文件 {w[k]}")
    if not os.path.exists(f"pages/{w['id']}.html"): errs.append(f"{w['id']} 缺详情页")
for f in ["googlef4aa49b902f6ff0d.html", "robots.txt", "favicon.svg", "fonts/fonts.css"]:
    if not os.path.exists(f): errs.append(f"缺 {f}")
# 6) 重复标题/id/文件、坏链、JSON-LD、alt
import collections, glob as _g
for k in ("id", "title", "file"):
    for v, n in collections.Counter(w[k] for w in W).items():
        if n > 1: errs.append(f"重复{k}: {v} x{n}")
for p in ["index.html", "404.html"] + _g.glob("pages/*.html"):
    h = open(p).read()
    for href in re.findall(r'href="([^"#]+)"', h):
        if href.startswith(("http", "mailto:", "?", "/feed")) or "${" in href: continue
        t = href[1:].split("?")[0] if href.startswith("/") else os.path.normpath(os.path.join(os.path.dirname(p), href.split("?")[0]))
        if t and not os.path.exists(t): errs.append(f"{p} 坏链 {href}")
    for m in re.finditer(r'application/ld\+json">(.*?)</script>', h, re.S):
        try: json.loads(m.group(1))
        except Exception: errs.append(f"{p} JSON-LD 不合法")
# 7) 字体子集字形覆盖：站内文字用到的字必须都在子集里，否则标题会混排系统字体
try:
    from fontTools.ttLib import TTFont
    _chars = set()
    for w in W:
        _chars.update(w["title"] + (w.get("caption") or "") + (w.get("story") or ""))
    for s in S:
        _chars.update((s.get("name") or "") + (s.get("desc") or ""))
    for _f in sorted(glob.glob("fonts/*.woff2")):
        _cmap = TTFont(_f).getBestCmap()
        _miss = sorted(c for c in _chars if ord(c) > 127 and ord(c) not in _cmap)
        if _miss:
            errs.append(f"字体子集缺字 {_f}: {len(_miss)} 个（{''.join(_miss[:20])}…），跑 tools/subset-fonts.py 补字")
except ImportError:
    errs.append("fontTools 未装，无法核字体子集字形覆盖")
if errs:
    print("自检未过 %d 项:" % len(errs)); [print(" -", e) for e in errs]; sys.exit(1)
print(f"自检通过：{len(W)} 张 / {len(S)} 系列 / 分类 {len(cats)} 个 / sitemap {sm} / feed {fd}")

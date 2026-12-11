#!/usr/bin/env python3
"""AI 壁纸站一键更新脚本（山水之间 · images.anemy.org）。

用法：
  # 1. 新图入库（第二批 19 张到了之后就用这一条）：
  #    incoming/ 里放 PNG 原图（文件名任意，按字母顺序对应 metadata.json 的顺序），
  #    再放一个 metadata.json，内容是数组，每项对应一张图：
  #      [{"title": "春雨江南烟柳", "category": "山水", "season": "春",
  #        "caption": "一句诗意文案"}, ...]
  #    其中 category 只能是 山水/花木/水景/夜色；season 是 春/夏/秋/冬 或 null。
  #    然后在站点根目录（~/workspace/ai-wallpaper-site/）运行：
  python3 tools/add-batch.py incoming/
  #    默认读 incoming/metadata.json；也可以用 --meta 另指一个文件。
  #
  # 2. 只看不写（先检查编号、标题、目标文件是否对得上）：
  python3 tools/add-batch.py incoming/ --dry-run
  #
  # 3. 只重建详情页和 sitemap（不动图片、不动 wallpapers.json，比如改了文案之后）：
  python3 tools/add-batch.py --rebuild

脚本做的事（按顺序）：
  1. 校验：原图存在、PIL 能读出尺寸、metadata 条数与图片数一致、分类/季节合法、
     目标编号不与已有文件冲突——任何一项不过就直接退出，什么都不写。
  2. 每张原图转 WebP（quality=80），按现有最大编号继续排号（wp-21 起），
     存入 images/phone/。
  3. 新记录追加进 wallpapers.json（batch = 现有最大 batch + 1）。
  4. 重建全部详情页 pages/wp-NN.html 和 sitemap.xml。

依赖：Python 标准库 + Pillow（PIL）。不要 push、不要部署，只改工作区文件。
"""

import argparse
import json
import os
import sys
from PIL import Image

SITE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON_PATH = os.path.join(SITE_ROOT, "wallpapers.json")
PHONE_DIR = os.path.join(SITE_ROOT, "images", "phone")
PAGES_DIR = os.path.join(SITE_ROOT, "pages")
SITEMAP_PATH = os.path.join(SITE_ROOT, "sitemap.xml")

CATEGORIES = ("山水", "花木", "水景", "夜色")
SEASONS = ("春", "夏", "秋", "冬", None)
WEBP_QUALITY = 80

# 详情页模板：跟首页同一套配色（宣纸底、墨色字、朱红印章色），纯静态。
DETAIL_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · 山水之间 · AI 壁纸</title>
<meta name="description" content="{caption}">
<meta property="og:title" content="{title} · 山水之间 · AI 壁纸">
<meta property="og:description" content="{caption}">
<meta property="og:type" content="article">
<meta property="og:url" content="{base_url}/pages/{id}.html">
<meta property="og:image" content="{base_url}/{file}">
<style>
:root{{--paper:#f4efe4;--card:#faf7ef;--ink:#23272b;--soft:#565d63;--line:#d9d0ba;--seal:#b3372c;--accent:#33526b}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--paper);color:var(--ink);font-family:"Noto Sans SC",system-ui,sans-serif}}
main{{max-width:720px;margin:0 auto;padding:40px 20px 60px}}
a.back{{color:var(--soft);text-decoration:none;font-size:14px}} a.back:hover{{color:var(--accent)}}
h1{{font-family:"Noto Serif SC",serif;font-size:34px;margin:16px 0 4px}}
p.cap{{color:var(--soft);font-size:17px;line-height:1.7;margin:8px 0 20px}}
figure{{margin:0}} figure img{{width:100%;border-radius:12px;border:1px solid var(--line);display:block}}
.meta{{display:flex;gap:8px;flex-wrap:wrap;margin:16px 0}} .meta span{{border:1px solid var(--line);background:var(--card);border-radius:999px;padding:5px 12px;font-size:13px;color:var(--soft)}}
a.dl{{display:inline-block;text-decoration:none;color:#fff;background:var(--accent);border-radius:8px;padding:10px 22px;font-size:15px}}
nav{{display:flex;justify-content:space-between;margin-top:28px}} nav a{{color:var(--accent);text-decoration:none}}
footer{{margin-top:48px;color:var(--soft);font-size:13px}}
@media(max-width:600px){{h1{{font-size:26px}}}}
</style>
</head>
<body>
<main>
<a class="back" href="../index.html">← 返回画廊</a>
<h1>{title}</h1>
<p class="cap">{caption}</p>
<figure><img src="../{file}" alt="{title}" width="{width}" height="{height}"></figure>
<div class="meta"><span>分类：{category}</span>{season}<span>尺寸：{width}×{height}</span><span>第 {batch} 批</span></div>
<p><a class="dl" href="../{file}" download="shanshui-{id}.webp">下载原图（{width}×{height}）</a></p>
<nav>{prev}{next}</nav>
<footer>图片由 AI 生成，仅供个人壁纸使用。山水之间 · AI 壁纸</footer>
</main>
</body>
</html>
"""


def load_data():
    """读 wallpapers.json，返回 dict。"""
    with open(JSON_PATH, encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    """写回 wallpapers.json（中文不转义，缩进 2 格，末尾换行）。"""
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def max_number(wallpapers):
    """现有壁纸的最大编号，如 wp-20 -> 20；没有记录时返回 0。"""
    nums = []
    for w in wallpapers:
        try:
            nums.append(int(w["id"].split("-")[1]))
        except (KeyError, IndexError, ValueError):
            continue
    return max(nums) if nums else 0


def render_detail(w, prev_id, next_id, base_url):
    """生成一张壁纸的详情页 HTML。prev_id/next_id 为相邻编号或 None。"""
    season = f"<span>季节：{w['season']}</span>" if w.get("season") else ""
    prev = (f'<a href="{prev_id}.html">← 上一张</a>' if prev_id
            else "<span></span>")
    next_ = (f'<a href="{next_id}.html">下一张 →</a>' if next_id else "")
    return DETAIL_TEMPLATE.format(
        title=w["title"], caption=w["caption"], base_url=base_url,
        id=w["id"], file=w["file"], width=w["width"], height=w["height"],
        category=w["category"], season=season, batch=w["batch"],
        prev=prev, next=next_,
    )


def build_sitemap(wallpapers, base_url):
    """生成 sitemap.xml：首页 + 每个详情页。"""
    urls = [base_url + "/"]
    urls += [f"{base_url}/pages/{w['id']}.html" for w in wallpapers]
    body = "\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + body + "\n</urlset>\n")


def rebuild_pages(data, dry_run=False):
    """按当前 wallpapers.json 重建全部详情页和 sitemap。

    返回 (page_paths, sitemap_path)；dry_run 时只打印计划，不写盘。
    """
    wallpapers = sorted(data["wallpapers"], key=lambda w: w["id"])
    base_url = data.get("site", {}).get("base_url", "https://images.anemy.org")
    os.makedirs(PAGES_DIR, exist_ok=True)
    pages = []
    for i, w in enumerate(wallpapers):
        prev_id = wallpapers[i - 1]["id"] if i > 0 else None
        next_id = wallpapers[i + 1]["id"] if i + 1 < len(wallpapers) else None
        html = render_detail(w, prev_id, next_id, base_url)
        path = os.path.join(PAGES_DIR, f"{w['id']}.html")
        pages.append(path)
        if dry_run:
            print(f"  [详情页] {path}")
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(html)
    sitemap = build_sitemap(wallpapers, base_url)
    if dry_run:
        print(f"  [sitemap] {SITEMAP_PATH}（{len(wallpapers) + 1} 个 URL）")
    else:
        with open(SITEMAP_PATH, "w", encoding="utf-8") as f:
            f.write(sitemap)
    return pages, SITEMAP_PATH


def validate_inputs(incoming, meta):
    """校验入库输入。返回 (图片文件绝对路径列表, metadata 列表)。

    校验失败时打印原因并退出（exit 1），调用方在写任何文件之前做这一步。
    """
    if not os.path.isdir(incoming):
        sys.exit(f"错误：incoming 目录不存在：{incoming}")
    exts = (".png", ".jpg", ".jpeg")
    files = sorted(f for f in os.listdir(incoming)
                   if f.lower().endswith(exts))
    if not files:
        sys.exit(f"错误：{incoming} 里没有 PNG/JPG 图片")
    with open(meta, encoding="utf-8") as f:
        try:
            entries = json.load(f)
        except json.JSONDecodeError as e:
            sys.exit(f"错误：metadata.json 不是合法 JSON：{e}")
    if not isinstance(entries, list):
        sys.exit("错误：metadata.json 顶层必须是数组")
    if len(entries) != len(files):
        sys.exit(f"错误：图片 {len(files)} 张，metadata {len(entries)} 条，数量对不上")
    for i, e in enumerate(entries):
        if not isinstance(e, dict) or not e.get("title"):
            sys.exit(f"错误：metadata 第 {i + 1} 条缺少 title")
        if e.get("category") not in CATEGORIES:
            sys.exit(f"错误：metadata 第 {i + 1} 条 category 非法：{e.get('category')!r}"
                     f"（只允许 {CATEGORIES}）")
        if e.get("season") not in SEASONS:
            sys.exit(f"错误：metadata 第 {i + 1} 条 season 非法：{e.get('season')!r}"
                     f"（只允许 春/夏/秋/冬 或 null）")
    # 逐张读尺寸：读不出来就是坏图，直接拒掉整批。
    sizes = []
    for fn in files:
        path = os.path.join(incoming, fn)
        try:
            with Image.open(path) as im:
                im.load()
                sizes.append(im.size)
        except Exception as ex:
            sys.exit(f"错误：图片读不出尺寸（可能是坏文件）：{path}：{ex}")
    return [os.path.join(incoming, f) for f in files], entries, sizes


def add_batch(incoming, meta, dry_run=False):
    """入库一批新图。返回新记录列表。"""
    data = load_data()
    wallpapers = data["wallpapers"]
    files, entries, sizes = validate_inputs(incoming, meta)
    start = max_number(wallpapers) + 1
    new_batch = max((w.get("batch") or 0) for w in wallpapers) + 1
    os.makedirs(PHONE_DIR, exist_ok=True)

    plan = []
    for k, (path, e, (w, h)) in enumerate(zip(files, entries, sizes)):
        n = start + k
        wid = f"wp-{n:02d}"
        target = os.path.join(PHONE_DIR, f"{wid}.webp")
        if os.path.exists(target):
            sys.exit(f"错误：目标文件已存在，不会覆盖：{target}")
        plan.append({
            "id": wid, "title": e["title"], "category": e["category"],
            "season": e.get("season"), "batch": new_batch,
            "file": f"images/phone/{wid}.webp", "width": w, "height": h,
            "caption": e.get("caption") or "", "src": path, "target": target,
        })

    print(f"计划入库 {len(plan)} 张，第 {new_batch} 批，编号 wp-{start:02d} 起：")
    for p in plan:
        print(f"  {p['id']} {p['title']}（{p['category']}/{p['season']}）"
              f" {p['width']}x{p['height']} <- {os.path.basename(p['src'])}")
    if dry_run:
        print("dry-run：以上只打印，不写盘。")
        print("还将重建详情页与 sitemap：")
        rebuild_pages(data, dry_run=True)
        return []

    for p in plan:
        with Image.open(p["src"]) as im:
            im.convert("RGB").save(p["target"], "WEBP", quality=WEBP_QUALITY)
        wallpapers.append({k: p[k] for k in
                           ("id", "title", "category", "season", "batch",
                            "file", "width", "height", "caption")})
    wallpapers.sort(key=lambda w: w["id"])
    save_data(data)
    rebuild_pages(data)
    print(f"完成：{len(plan)} 张已入库，wallpapers.json、详情页、sitemap 已更新。")
    return plan


def main():
    ap = argparse.ArgumentParser(
        description="AI 壁纸站一键更新：新图入库 + 重建详情页/sitemap。",
        epilog="示例：python3 tools/add-batch.py incoming/   "
               "（默认读 incoming/metadata.json）")
    ap.add_argument("incoming", nargs="?",
                    help="含 PNG 原图的目录")
    ap.add_argument("--meta", default=None,
                    help="metadata.json 路径（默认 <incoming>/metadata.json）")
    ap.add_argument("--dry-run", action="store_true",
                    help="只打印将要做的事，不写盘")
    ap.add_argument("--rebuild", action="store_true",
                    help="只按当前 wallpapers.json 重建详情页和 sitemap")
    args = ap.parse_args()

    if args.rebuild:
        data = load_data()
        pages, sm = rebuild_pages(data, dry_run=args.dry_run)
        print(f"详情页 {len(pages)} 个 + sitemap 已{'（dry-run，未写盘）' if args.dry_run else ''}生成。")
        return
    if not args.incoming:
        ap.error("需要 incoming 目录，或用 --rebuild 只重建页面")
    meta = args.meta or os.path.join(args.incoming, "metadata.json")
    if not os.path.exists(meta):
        sys.exit(f"错误：metadata.json 不存在：{meta}")
    add_batch(args.incoming, meta, dry_run=args.dry_run)


if __name__ == "__main__":
    main()

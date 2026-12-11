#!/usr/bin/env python3
"""AI 壁纸站一键更新脚本（AI 壁纸库 · images.anemy.org）。

用法：
  # 1. 新图入库（第二批 19 张到了之后就用这一条）：
  #    incoming/ 里放 PNG/JPG 原图，或已转好的 WebP（WebP 原样入库，不重复转码），
  #    文件名任意，按字母顺序对应 metadata.json 的顺序；
  #    再放一个 metadata.json，有两种写法：
  #    a) 数组（沿用上一批的系列，不新建系列）：
  #      [{"title": "春雨江南烟柳", "category": "山水", "season": "春",
  #        "caption": "一句诗意文案"}, ...]
  #    b) 对象（新建一个系列，该批图片都归到它下面；name 已存在时复用该系列）：
  #      {"series": {"name": "四季", "desc": "春夏秋冬四季水墨，一辑 19 张"},
  #       "items": [{"title": "春雨江南烟柳", "category": "山水", "season": "春",
  #                  "caption": "一句诗意文案"}, ...]}
  #    其中 category 只能是 山水/花木/水景/夜色；season 是 春/夏/秋/冬 或 null。
  #    然后在站点根目录（~/workspace/ai-wallpaper-site/）运行：
  python3 tools/add-batch.py incoming/
  #    默认读 incoming/metadata.json；也可以用 --meta 另指一个文件。
  #
  # 2. 只看不写（先检查编号、标题、系列、目标文件是否对得上）：
  python3 tools/add-batch.py incoming/ --dry-run
  #
  # 3. 只重建详情页和 sitemap（不动图片；老记录缺 date 时会补 2026-12-11
  #    并写回 wallpapers.json，比如改了文案之后）：
  python3 tools/add-batch.py --rebuild

脚本做的事（按顺序）：
  1. 校验：原图存在、PIL 能读出尺寸、metadata 条数与图片数一致、分类/季节合法、
     系列信息合法、目标编号不与已有文件冲突——任何一项不过就直接退出，什么都不写。
  2. 每张原图转 WebP（quality=80；已是 WebP 的原样入库，不重复转码），
     按现有最大编号继续排号（wp-21 起），存入 images/phone/。
  3. 新记录追加进 wallpapers.json（batch = 现有最大 batch + 1，series 指向
     新建或复用的系列；date 取当天日期，Asia/Shanghai 时区）；新建系列时 id
     按 sNN 顺延（如 s02），追加进 series 数组。
  4. 重建全部详情页 pages/wp-NN.html 和 sitemap.xml。

SEO 产出（2026-12-11 补）：
  - robots.txt 在站根目录，手动维护，不归脚本管（含 Sitemap 指向）。
  - 首页 index.html 的 <head> 含 canonical + OG + Twitter 卡片（手动维护）。
  - 详情页含 canonical + JSON-LD（ImageObject：标题/文案/图片 URL/尺寸/
    作者/发布日期），由 DETAIL_TEMPLATE 生成。
  - sitemap.xml 每个 URL 带 <lastmod>（首页取最新一条记录的 date），每个
    详情页带 <image:image> 图片条目（loc + title）。
  - wallpapers.json 每条记录有 "date"（YYYY-MM-DD）：老记录缺 date 时
    --rebuild 会补 2026-12-11 再写回 JSON。

依赖：Python 标准库 + Pillow（PIL）。不要 push、不要部署，只改工作区文件。
"""

import argparse
import json
import os
import shutil
import sys
from datetime import datetime
from xml.sax.saxutils import escape as xml_escape
from PIL import Image

try:
    from zoneinfo import ZoneInfo
    _TZ = ZoneInfo("Asia/Shanghai")
except Exception:
    _TZ = None

LEGACY_DATE = "2026-12-11"  # 两批图都是这天上线的，老记录缺 date 时补这个值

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
<title>{title} · {site_name}</title>
<meta name="description" content="{caption}">
<link rel="canonical" href="{base_url}/pages/{id}.html">
<meta property="og:title" content="{title} · {site_name}">
<meta property="og:description" content="{caption}">
<meta property="og:type" content="article">
<meta property="og:url" content="{base_url}/pages/{id}.html">
<meta property="og:image" content="{base_url}/{file}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title} · {site_name}">
<meta name="twitter:description" content="{caption}">
<meta name="twitter:image" content="{base_url}/{file}">
<script type="application/ld+json">{json_ld}</script>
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
<div class="meta"><span>系列：{series_name}</span><span>分类：{category}</span>{season}<span>尺寸：{width}×{height}</span><span>第 {batch} 批</span></div>
<p><a class="dl" href="../{file}" download="ai-wallpaper-{id}.webp">下载原图（{width}×{height}）</a></p>
<nav>{prev}{next}</nav>
<footer>图片由 AI 生成，仅供个人壁纸使用。{site_name}</footer>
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


def today_str():
    """当天日期 YYYY-MM-DD（Asia/Shanghai 时区；时区数据不可用时退回本地日期）。"""
    now = datetime.now(_TZ) if _TZ is not None else datetime.now()
    return now.date().isoformat()


def backfill_dates(data, default=LEGACY_DATE):
    """给缺 date 的老记录补 date。返回补了的条数。"""
    n = 0
    for w in data.get("wallpapers", []):
        if not w.get("date"):
            w["date"] = default
            n += 1
    return n


def max_number(wallpapers):
    """现有壁纸的最大编号，如 wp-20 -> 20；没有记录时返回 0。"""
    nums = []
    for w in wallpapers:
        try:
            nums.append(int(w["id"].split("-")[1]))
        except (KeyError, IndexError, ValueError):
            continue
    return max(nums) if nums else 0


def render_detail(w, prev_id, next_id, base_url, site_name, series_name):
    """生成一张壁纸的详情页 HTML。prev_id/next_id 为相邻编号或 None。

    site_name 取自 wallpapers.json 的 site.name；series_name 为该图所属
    系列的名字（查不到时显示为空，不写“未知”）。JSON-LD 用 json.dumps
    生成，避免文案里的引号/反斜杠破坏结构化数据。
    """
    season = f"<span>季节：{w['season']}</span>" if w.get("season") else ""
    prev = (f'<a href="{prev_id}.html">← 上一张</a>' if prev_id
            else "<span></span>")
    next_ = (f'<a href="{next_id}.html">下一张 →</a>' if next_id else "")
    ld = {
        "@context": "https://schema.org",
        "@type": "ImageObject",
        "name": w["title"],
        "description": w.get("caption") or "",
        "contentUrl": f"{base_url}/{w['file']}",
        "thumbnailUrl": f"{base_url}/{w['file']}",
        "width": w["width"],
        "height": w["height"],
        "author": {"@type": "Organization", "name": site_name},
    }
    if w.get("date"):
        ld["datePublished"] = w["date"]
    json_ld = json.dumps(ld, ensure_ascii=False)
    return DETAIL_TEMPLATE.format(
        title=w["title"], caption=w["caption"], base_url=base_url,
        id=w["id"], file=w["file"], width=w["width"], height=w["height"],
        category=w["category"], season=season, batch=w["batch"],
        prev=prev, next=next_, site_name=site_name,
        series_name=series_name or "", json_ld=json_ld,
    )


def build_sitemap(wallpapers, base_url):
    """生成 sitemap.xml：首页 + 每个详情页，带 lastmod 和图片条目。

    首页的 lastmod 取最新一条记录的 date；详情页的 lastmod 取该记录的
    date；每张详情页带一个 <image:image>（图片完整 URL + 标题）。
    """
    latest = max((w.get("date") or "" for w in wallpapers), default="")
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
        '        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
    ]
    home = f"  <url><loc>{base_url}/</loc>"
    if latest:
        home += f"<lastmod>{latest}</lastmod>"
    lines.append(home + "</url>")
    for w in wallpapers:
        entry = f"  <url><loc>{base_url}/pages/{w['id']}.html</loc>"
        if w.get("date"):
            entry += f"<lastmod>{w['date']}</lastmod>"
        entry += (f"<image:image><image:loc>{base_url}/{w['file']}</image:loc>"
                  f"<image:title>{xml_escape(w['title'])}</image:title>"
                  f"</image:image></url>")
        lines.append(entry)
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def rebuild_pages(data, dry_run=False):
    """按当前 wallpapers.json 重建全部详情页和 sitemap。

    返回 (page_paths, sitemap_path)；dry_run 时只打印计划，不写盘。
    """
    wallpapers = sorted(data["wallpapers"], key=lambda w: w["id"])
    base_url = data.get("site", {}).get("base_url", "https://images.anemy.org")
    site_name = data.get("site", {}).get("name", "AI 壁纸库")
    series_map = {s["id"]: s.get("name", "") for s in data.get("series", [])}
    os.makedirs(PAGES_DIR, exist_ok=True)
    pages = []
    for i, w in enumerate(wallpapers):
        prev_id = wallpapers[i - 1]["id"] if i > 0 else None
        next_id = wallpapers[i + 1]["id"] if i + 1 < len(wallpapers) else None
        html = render_detail(w, prev_id, next_id, base_url, site_name,
                             series_map.get(w.get("series"), ""))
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
    """校验入库输入。返回 (图片文件绝对路径列表, metadata 列表, 尺寸列表, 系列信息)。

    metadata.json 两种写法都接受：
      数组：[{"title": ..., "category": ..., ...}, ...] —— 沿用上一批的系列；
      对象：{"series": {"name": "四季", "desc": "..."}, "items": [...]} —— 新建系列。
    系列信息返回 None（数组写法）或 {"name": ..., "desc": ...}（对象写法）。

    校验失败时打印原因并退出（exit 1），调用方在写任何文件之前做这一步。
    """
    if not os.path.isdir(incoming):
        sys.exit(f"错误：incoming 目录不存在：{incoming}")
    exts = (".png", ".jpg", ".jpeg", ".webp")
    files = sorted(f for f in os.listdir(incoming)
                   if f.lower().endswith(exts))
    if not files:
        sys.exit(f"错误：{incoming} 里没有 PNG/JPG/WebP 图片")
    with open(meta, encoding="utf-8") as f:
        try:
            raw = json.load(f)
        except json.JSONDecodeError as e:
            sys.exit(f"错误：metadata.json 不是合法 JSON：{e}")
    series_info = None
    if isinstance(raw, list):
        entries = raw
    elif isinstance(raw, dict):
        entries = raw.get("items")
        if not isinstance(entries, list):
            sys.exit("错误：metadata.json 对象写法必须有 items 数组")
        if "series" in raw and raw["series"] is not None:
            s = raw["series"]
            if not isinstance(s, dict) or not str(s.get("name", "")).strip():
                sys.exit("错误：metadata.json 的 series 必须含非空 name")
            if "desc" in s and not isinstance(s["desc"], str):
                sys.exit("错误：metadata.json 的 series.desc 必须是字符串")
            series_info = {"name": str(s["name"]).strip(),
                           "desc": str(s.get("desc") or "")}
    else:
        sys.exit("错误：metadata.json 顶层必须是数组或对象")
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
    return [os.path.join(incoming, f) for f in files], entries, sizes, series_info


def next_series_id(series):
    """现有系列的最大 id 顺延，如 s01 -> s02；没有系列时返回 s01。"""
    nums = []
    for s in series:
        try:
            nums.append(int(str(s.get("id", ""))[1:]))
        except (IndexError, ValueError):
            continue
    return f"s{max(nums) + 1:02d}" if nums else "s01"


def resolve_series(data, series_info):
    """决定本批图片归属的系列 id，返回 (series_id, 新建的系列记录或 None)。

    有 series_info 时：name 已存在则复用该系列，否则新建一条（id 顺延）；
    无 series_info 时：沿用上一批（最大 batch）的系列；站里没图时返回 (None, None)。
    """
    series = data.setdefault("series", [])
    if series_info is not None:
        for s in series:
            if s.get("name") == series_info["name"]:
                return s["id"], None
        new_s = {"id": next_series_id(series),
                 "name": series_info["name"], "desc": series_info["desc"]}
        return new_s["id"], new_s
    wallpapers = data.get("wallpapers", [])
    if not wallpapers:
        return None, None
    top_batch = max(w.get("batch") or 0 for w in wallpapers)
    for w in wallpapers:
        if w.get("batch") == top_batch:
            return w.get("series"), None
    return None, None


def add_batch(incoming, meta, dry_run=False):
    """入库一批新图。返回新记录列表。"""
    data = load_data()
    wallpapers = data["wallpapers"]
    backfill_dates(data)  # 老记录缺 date 的先补上，随本次 save_data 一起写回
    files, entries, sizes, series_info = validate_inputs(incoming, meta)
    start = max_number(wallpapers) + 1
    new_batch = max((w.get("batch") or 0) for w in wallpapers) + 1
    series_id, new_series = resolve_series(data, series_info)
    os.makedirs(PHONE_DIR, exist_ok=True)
    today = today_str()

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
            "series": series_id, "date": today,
            "file": f"images/phone/{wid}.webp", "width": w, "height": h,
            "caption": e.get("caption") or "", "src": path, "target": target,
        })

    if new_series is not None:
        print(f"将新建系列：{new_series['id']}「{new_series['name']}」"
              f"（{new_series['desc']}）")
    elif series_id:
        sname = next((s.get("name", "") for s in data.get("series", [])
                      if s.get("id") == series_id), series_id)
        print(f"归属系列：{series_id}「{sname}」" +
              ("（name 已存在，复用）" if series_info is not None else "（沿用上一批）"))
    print(f"计划入库 {len(plan)} 张，第 {new_batch} 批，编号 wp-{start:02d} 起：")
    for p in plan:
        print(f"  {p['id']} {p['title']}（{p['category']}/{p['season']}）"
              f" {p['width']}x{p['height']} <- {os.path.basename(p['src'])}")
    if dry_run:
        print("dry-run：以上只打印，不写盘。")
        print("还将重建详情页与 sitemap：")
        rebuild_pages(data, dry_run=True)
        return []

    if new_series is not None:
        data.setdefault("series", []).append(new_series)
    for p in plan:
        if p["src"].lower().endswith(".webp"):
            # 已是 WebP：原样入库，避免重复转码损失画质。
            shutil.copyfile(p["src"], p["target"])
        else:
            with Image.open(p["src"]) as im:
                im.convert("RGB").save(p["target"], "WEBP", quality=WEBP_QUALITY)
        wallpapers.append({k: p[k] for k in
                           ("id", "title", "category", "season", "batch",
                            "series", "date", "file", "width", "height",
                            "caption")})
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
        filled = backfill_dates(data)
        if filled and not args.dry_run:
            save_data(data)
            print(f"已给 {filled} 条老记录补 date={LEGACY_DATE} 并写回 wallpapers.json。")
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

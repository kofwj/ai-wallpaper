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
  #    每条还可加可选 "tags"（3-5 个中文标签，如 ["花木","春日","樱花","小径","春"]），
  #    不填时脚本自动从标题/分类/季节派生（分类 + 标题双字切分 + 季节）。
  #    新记录的 tags 会写进 wallpapers.json；详情页据此生成标签 pill 与
  #    “同系列推荐”（同系列优先、同标签补足，取 6 张）。
  #    每条还可加可选 "model" / "gen" / "seed"（生成模型、生成参数、
  #    正整数种子；有则必须非空字符串/正整数，否则报错；不填不写进记录）。
  #    已入库记录的生成模型映射（已核实，--rebuild 按此回填缺失字段，
  #    已有值的不覆盖）：wp-01～wp-20 为“内置生图工具”/“内置工具直接生成”
  #    （sidecar JSON 里只有下发快照、没有模型名，不编具体模型名）；
  #    wp-21～wp-40 为 "Stable Diffusion XL + Real-ESRGAN" /
  #    "SDXL 768×1664（30步，guidance 7.0）→ Real-ESRGAN ×4 超分至
  #    1440×3120"；wp-22～wp-40 种子 1002～1020（批量循环
  #    manual_seed(1000 + 主题号)，主题号 02～20 对应 wp-22～wp-40）；
  #    wp-21 是试跑重跑换了随机种子出的图，种子没记下来，不写 seed。
  #    桌面壁纸（横版 4K）：series 和每条 item 都可加 "kind": "desktop"
  #    （只允许 "desktop" 或不填=手机，写别的值直接报错不写盘）。桌面图
  #    入库到 images/desktop/，省流量版宽 1920（16:9 即 1920×1080）放
  #    images/desktop/small/；详情页/系列页文案与卡片比例自动切桌面版。
  #    例：{"series": {"name": "江山长卷", "desc": "宽幅水墨长卷，桌面 4K",
  #                    "kind": "desktop"},
  #         "items": [{"title": "江山烟雨", "category": "山水",
  #                    "season": null, "caption": "江山如画，烟雨朦胧。",
  #                    "kind": "desktop"}]}
  #    每条还可加可选 "story"（一图一故事：非空字符串，不填就没有；
  #    有 story 的图详情页在图下方显示“一图一故事”区块，系列页在图
  #    网格上方显示“辑首故事”区；--rebuild 只保留已有 story，不给
  #    没 story 的记录补故事、不覆盖；故事不写进 JSON-LD、sitemap、
  #    feed，feed 的 description 仍用 caption）。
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
     按现有最大编号继续排号（wp-21 起），手机图存入 images/phone/，
     kind="desktop" 的桌面图存入 images/desktop/。
  3. 新记录追加进 wallpapers.json（batch = 现有最大 batch + 1，series 指向
     新建或复用的系列；date 取当天日期，Asia/Shanghai 时区）；新建系列时 id
     按 sNN 顺延（如 s02），追加进 series 数组。
  4. 重建全部详情页 pages/wp-NN.html、系列页 pages/series-<id>.html、
     关于页 pages/about.html、更新日志 pages/changelog.html、订阅源
     feed.xml 和 sitemap.xml（46 个 URL：首页 + 40 详情 + 2 系列
     + 教程页 + 关于页 + 更新日志；feed.xml 与 404.html 不进 sitemap）。
     每张图另有一张省流量版（方向 4）：手机图 1080 宽
     images/phone/small/wp-NN.webp，桌面图 1920 宽
     images/desktop/small/wp-NN.webp，
     详情页含信息表（尺寸/文件大小/上传日期/系列/授权/生成模型/生成参数）
     与复制链接按钮（方向 5），有 story 的图在图下方另有“一图一故事”
     区块，系列页在网格上方另有“辑首故事”区（只取该系列有 story 的图），
     详情页另有收藏按钮与面包屑 JSON-LD，系列页含 CollectionPage JSON-LD；
     首页含本周上新横幅、系列合集卡、随机一张/今日壁纸、关键词搜索与本地收藏
     （方向 6-8，在 index.html 里纯前端实现，localStorage 键 ai-wallpaper-favs）。
     教程页 pages/guide.html 是手写静态页，不归 rebuild 管，但进 sitemap。

SEO 产出（2026-12-11 补）：
  - robots.txt 在站根目录，手动维护，不归脚本管（含 Sitemap 指向）。
  - 首页 index.html 的 <head> 含 canonical + OG + Twitter 卡片（手动维护）。
  - 详情页含 canonical + JSON-LD（ImageObject：标题/文案/图片 URL/尺寸/
    作者/发布日期），由 DETAIL_TEMPLATE 生成。
  - sitemap.xml 每个 URL 带 <lastmod>（首页取最新一条记录的 date），每个
    详情页带 <image:image> 图片条目（loc + title）；系列页也带封面图条目。
  - feed.xml（RSS 2.0：全部 item，enclosure 为原图完整 URL + 实际字节数）
    与 pages/changelog.html（更新日志，按批次倒序）由 rebuild 生成；
    feed 不进 sitemap，更新日志进 sitemap。
  - manifest.webmanifest 与 icon-192.png / icon-512.png 在站根目录；
    各页 <head> 均含 theme-color 与 manifest 引用。
  - wallpapers.json 每条记录有 "date"（YYYY-MM-DD）：老记录缺 date 时
    --rebuild 会补 2026-12-11 再写回 JSON。
  - 生成模型字段：wallpapers.json 每条记录有 "model" / "gen"（wp-22～
    wp-40 还有 "seed"）；详情页信息表末尾两行据此生成，JSON-LD 不写
    模型字段（ImageObject 没有标准模型属性，不编造 schema）。
  - favicon.svg / apple-touch-icon.png 在站根目录；各页 <head> 均引用。
  - _headers 在站根目录（Cloudflare Pages 配置：图片长缓存、JSON 不缓存、
    安全头），手动维护。
  - 404.html 在站根目录（Cloudflare Pages 靠它关掉 SPA 回退、返回真 404），
    手动维护，不进 sitemap。

依赖：Python 标准库 + Pillow（PIL）。不要 push、不要部署，只改工作区文件。
"""

import argparse
import json
import os
import re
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
SMALL_DIR = os.path.join(PHONE_DIR, "small")
DESKTOP_DIR = os.path.join(SITE_ROOT, "images", "desktop")
DESKTOP_SMALL_DIR = os.path.join(DESKTOP_DIR, "small")
PAGES_DIR = os.path.join(SITE_ROOT, "pages")
SITEMAP_PATH = os.path.join(SITE_ROOT, "sitemap.xml")
FEED_PATH = os.path.join(SITE_ROOT, "feed.xml")

CATEGORIES = ("山水", "花木", "水景", "夜色", "生肖", "星座", "萌宠", "节气", "传统色", "敦煌")
SEASONS = ("春", "夏", "秋", "冬", None)
WEBP_QUALITY = 80
SMALL_WIDTH = 1080  # 方向 4：手机省流量版统一 1080 宽，按原图比例算高
DESKTOP_SMALL_WIDTH = 1920  # 桌面省流量版统一 1920 宽（16:9 即 1920×1080）
# kind 注册表：缺省/"phone"=手机。以后加平板/超宽屏/方形等新设备，
# 只需在这里加一行（标签 + 省流量版宽度），入库目录、详情文案、
# 系列页、首页筛选都会自动跟上，不用改别处。
KIND_LABELS = {"phone": "手机", "desktop": "桌面", "tablet": "平板",
               "ultrawide": "超宽屏", "square": "方形"}
KIND_SMALL_WIDTH = {"phone": 1080, "desktop": 1920, "tablet": 1440,
                    "ultrawide": 1920, "square": 1080}
KINDS = (None,) + tuple(KIND_LABELS)


def kind_of(rec):
    """记录的设备类型：缺省为手机。"""
    return rec.get("kind") or "phone"


def kind_label(rec):
    return KIND_LABELS.get(kind_of(rec), kind_of(rec)) + "壁纸"
SMALL_QUALITY = 78
LICENSE_TEXT = "AI 生成 · 个人免费使用"

# 详情页模板：跟首页同一套配色（宣纸底、墨色字、朱红印章色），纯静态。
DETAIL_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page_title}</title>
<meta name="description" content="{meta_desc}">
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
<link rel="icon" type="image/svg+xml" href="../favicon.svg">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<meta name="theme-color" content="#b3372c">
<link rel="manifest" href="../manifest.webmanifest">
<link rel="alternate" type="application/rss+xml" title="{site_name} RSS" href="../feed.xml">
<script type="application/ld+json">{json_ld}</script>
<script type="application/ld+json">{json_ld_breadcrumb}</script>
<link rel="preload" href="/fonts/noto-serif-sc-900.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/noto-sans-sc-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/fonts/fonts.css">
<style>
/* 与首页同一套设计语言：宣纸底 + 墨色字 + 朱红印章点缀。 */
:root{{--paper:#f5f1e6;--card:#fdfbf4;--ink:#1f2327;--ink-soft:#3d434a;--soft:#6f6a5c;--faint:#9a937e;--line:#ddd2b8;--line-soft:#e8e0cb;--seal:#b3372c;--accent:#2f4b5c;--serif:"Noto Serif SC","Songti SC","STSong","SimSun",serif;--sans:"Noto Sans SC",system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif}}
*{{box-sizing:border-box}} ::selection{{background:rgba(179,55,44,.16)}}
body{{margin:0;background:linear-gradient(180deg,#f7f3e8 0,#f5f1e6 340px);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.8;-webkit-font-smoothing:antialiased}}
a{{color:inherit;text-decoration:none}}a:hover{{color:var(--seal)}} a:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}
.topbar{{max-width:760px;margin:0 auto;padding:28px 20px 0;display:flex;justify-content:space-between;align-items:baseline}}
a.back{{color:var(--soft);text-decoration:none;font-size:13px;letter-spacing:.08em}} a.back:hover{{color:var(--ink)}}
a.brand{{font-family:var(--serif);font-weight:600;font-size:15px;letter-spacing:.14em;text-decoration:none;color:var(--ink)}}
main{{max-width:760px;margin:0 auto;padding:36px 20px 16px}}
.eyebrow{{margin:0;font-size:12px;font-weight:500;letter-spacing:.3em;color:var(--seal)}}
h1{{font-family:var(--serif);font-weight:900;font-size:40px;line-height:1.25;letter-spacing:.06em;margin:14px 0 6px}}
p.cap{{color:var(--ink-soft);font-size:16.5px;line-height:1.9;margin:8px 0 0}}
.story{{margin:26px 0 0;background:var(--card);border:1px solid var(--line-soft);border-left:3px solid var(--seal);border-radius:12px;padding:20px 22px}} .story .story-eyebrow{{margin:0;font-size:11px;font-weight:500;letter-spacing:.34em;color:var(--seal)}} .story p.story-text{{font-family:var(--serif);font-size:16px;line-height:2.1;color:var(--ink-soft);margin:14px 0 0}}
figure{{margin:28px 0 0}} figure img{{width:100%;height:auto;border-radius:16px;border:1px solid var(--line-soft);box-shadow:0 20px 40px -20px rgba(31,35,39,.28);display:block}}
.meta{{display:flex;gap:8px;flex-wrap:wrap;margin:22px 0}} .meta span{{border:1px solid var(--line);background:var(--card);border-radius:999px;padding:7px 14px;font-size:12.5px;letter-spacing:.05em;color:var(--soft)}}
.meta span:first-child{{color:var(--seal);border-color:rgba(179,55,44,.4);background:rgba(179,55,44,.06)}}
.dl-wrap{{margin:6px 0 0}} a.dl{{display:inline-block;text-decoration:none;color:#f5f1e6;background:var(--ink);border-radius:999px;padding:13px 28px;font-size:14px;letter-spacing:.12em;transition:background .2s}} a.dl:hover{{background:var(--accent)}}
.dl-alt{{margin:14px 0 0;font-size:13.5px;color:var(--soft)}} .dl-alt a{{color:var(--accent);text-decoration:none;border-bottom:1px solid rgba(47,75,92,.4)}} .dl-alt a:hover{{color:var(--ink)}}
.info{{margin:30px 0 0;background:var(--card);border:1px solid var(--line-soft);border-radius:14px;overflow:hidden}} .info h2{{font-family:var(--serif);font-weight:600;font-size:17px;letter-spacing:.1em;margin:0;padding:16px 18px 0}} .info table{{width:100%;border-collapse:collapse;font-size:14px}} .info th,.info td{{padding:11px 18px;text-align:left;border-top:1px solid var(--line-soft)}} .info tr:first-child th,.info tr:first-child td{{border-top:none}} .info th{{width:96px;color:var(--faint);font-weight:500;letter-spacing:.12em;font-size:12.5px}} .info td{{color:var(--ink-soft)}}
.copy-wrap{{margin:18px 0 0}} button.copy{{padding:10px 20px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink-soft);font-size:13.5px;letter-spacing:.08em;cursor:pointer;transition:border-color .2s,color .2s}} button.copy:hover{{border-color:var(--seal);color:var(--seal)}}
.fav-wrap{{margin:18px 0 0}} button.fav{{padding:10px 20px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--ink-soft);font-size:13.5px;letter-spacing:.08em;cursor:pointer;transition:border-color .2s,color .2s}} button.fav:hover{{border-color:var(--seal);color:var(--seal)}} button.fav.on{{background:var(--seal);border-color:var(--seal);color:#fff}}
.tags{{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:26px 0 0}} .tags-label{{font-size:12px;font-weight:500;letter-spacing:.26em;color:var(--faint)}}
a.tag{{border:1px solid var(--line);background:var(--card);border-radius:999px;padding:6px 14px;font-size:13px;letter-spacing:.05em;color:var(--ink-soft);text-decoration:none;transition:border-color .2s,color .2s}} a.tag:hover{{border-color:var(--seal);color:var(--seal)}}
.related{{margin:44px 0 0}} .related h2{{font-family:var(--serif);font-weight:600;font-size:22px;letter-spacing:.08em;margin:0 0 2px}} .rel-sub{{margin:0 0 16px;font-size:13px;letter-spacing:.06em;color:var(--soft)}}
.rel-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;align-items:start}} a.rel-card{{display:block;background:var(--card);border:1px solid var(--line-soft);border-radius:14px;overflow:hidden;text-decoration:none;transition:transform .3s,box-shadow .3s}} a.rel-card:hover{{transform:translateY(-3px);box-shadow:var(--shadow)}} .rel-card img{{width:100%;aspect-ratio:9/16;object-fit:cover;display:block;background:#ece5cf}} .rel-card span{{display:block;padding:10px 12px;font-size:13.5px;letter-spacing:.02em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
nav{{display:flex;justify-content:space-between;gap:12px;margin-top:44px;padding-top:24px;border-top:1px solid var(--line)}} nav a{{color:var(--accent);text-decoration:none;font-size:14px;letter-spacing:.06em;border:1px solid var(--line);border-radius:999px;padding:9px 18px;transition:border-color .2s,color .2s}} nav a:hover{{border-color:var(--ink);color:var(--ink)}}
footer{{max-width:1120px;margin:44px auto 0;padding:26px 20px 56px;border-top:1px solid var(--line);text-align:center;color:var(--soft);font-size:12.5px;line-height:2.1;letter-spacing:.08em}}footer a{{color:var(--ink-soft);text-decoration:none}}footer a:hover{{color:var(--seal)}} footer a{{color:var(--ink-soft);text-decoration:none}} footer a:hover{{color:var(--ink);text-decoration:underline}}
@media(max-width:600px){{h1{{font-size:30px}} .topbar{{padding-top:20px}} main{{padding-top:28px}} .rel-grid{{grid-template-columns:repeat(2,1fr)}}}}
</style>{extra_style}
</head>
<body>
<div class="topbar"><a class="back" href="../index.html">← 返回画廊</a><a class="brand" href="../index.html">{site_name}</a></div>
<main>
<p class="eyebrow">系列 · {series_name}</p>
<h1>{title}</h1>
<p class="cap">{caption}</p>
<figure><img src="../{file}" alt="{alt_text}" style="aspect-ratio:{width} / {height}"></figure>
{story_html}
<div class="meta"><span>系列：{series_name}</span><span>分类：{category}</span>{season}<span>尺寸：{width}×{height}</span><span>第 {batch} 批</span></div>
<p class="dl-wrap"><a class="dl" href="../{file}" download="ai-wallpaper-{id}.webp">下载原图（{width}×{height}{dl_kind}）</a></p>
{dl_alt_html}
<p class="fav-wrap"><button class="fav" type="button" id="fav-btn">☆ 收藏这张</button> <span style="font-size:13px;color:var(--soft)">只保存在这台设备上</span></p>
<script>(function(){{var KEY='ai-wallpaper-favs',id='{id}';var btn=document.getElementById('fav-btn');function load(){{try{{return JSON.parse(localStorage.getItem(KEY)||'[]');}}catch(e){{return [];}}}}function save(v){{try{{localStorage.setItem(KEY,JSON.stringify(v));}}catch(e){{}}}}function paint(){{var f=load();var on=f.indexOf(id)>=0;btn.textContent=on?'★ 已收藏':'☆ 收藏这张';btn.className=on?'fav on':'fav';}}btn.onclick=function(){{var f=load();var i=f.indexOf(id);if(i>=0){{f.splice(i,1);}}else{{f.push(id);}}save(f);paint();}};paint();}})();</script>
<div class="info"><h2>图片信息</h2><table>{info_html}</table></div>
<p class="copy-wrap"><button class="copy" type="button" data-url="{base_url}/pages/{id}.html" onclick="copyLink(this)">复制本页链接</button> <span id="copy-tip" style="font-size:13px;color:var(--soft)"></span></p>
<script>function copyLink(btn){{var u=btn.getAttribute('data-url')||location.href.split('#')[0];var tip=document.getElementById('copy-tip');function done(){{tip.textContent='已复制，去分享吧';btn.textContent='已复制 ✓';}}function fallback(){{var t=document.createElement('textarea');t.value=u;document.body.appendChild(t);t.select();try{{document.execCommand('copy');done();}}catch(e){{window.prompt('复制这条链接：',u);}}document.body.removeChild(t);}}if(navigator.clipboard&&navigator.clipboard.writeText){{navigator.clipboard.writeText(u).then(done,fallback);}}else{{fallback();}}}}</script>
<div class="tags"><span class="tags-label">标签</span>{tags_html}</div>
<section class="related"><h2>同系列推荐</h2><p class="rel-sub">同系列优先，同标签补足。</p><div class="rel-grid">{related_html}</div></section>
<nav>{prev}{next}</nav>
</main>
<footer><b>{site_name}</b> · 持续更新，每周上新<br>图片由 AI 生成，仅供个人壁纸使用。<br><a href="guide.html">设为壁纸教程</a> · <a href="about.html">关于我们</a> · <a href="terms.html">使用条款</a> · <a href="privacy.html">隐私政策</a> · <a href="https://github.com/kofwj/ai-wallpaper/issues">联系我们</a> · <a href="changelog.html">更新日志</a><br>© 2026 {site_name}</footer>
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


def fmt_size(kb):
    """KB 数转成可读字串：235 KB / 1.2 MB。"""
    if kb is None:
        return ""
    kb = int(kb)
    return f"{kb / 1024:.1f} MB" if kb >= 1024 else f"{kb} KB"


def make_small(src_path, wid, kind=None):
    """方向 4：给一张原图生成省流量版（手机 1080 宽，桌面 1920 宽）。

    返回 (small_file, small_width, small_height, small_kb)。
    small_file 为站内相对路径 images/phone/small/wp-NN.webp（桌面为
    images/desktop/small/wp-NN.webp）。
    原图宽 <= 目标宽时小图即原图（原样复制，不放大）。
    KB 口径与现有 JSON 一致：round(字节数 / 1024)。
    """
    kind = kind or "phone"
    small_dir = os.path.join(SITE_ROOT, "images", kind, "small")
    small_width = KIND_SMALL_WIDTH.get(kind, SMALL_WIDTH)
    rel = f"images/{kind}/small/{wid}.webp"
    os.makedirs(small_dir, exist_ok=True)
    target = os.path.join(small_dir, f"{wid}.webp")
    with Image.open(src_path) as im:
        w, h = im.size
        if w <= small_width:
            shutil.copyfile(src_path, target)
            return (rel, w, h, round(os.path.getsize(target) / 1024))
        nh = round(small_width * h / w)
        im.convert("RGB").resize((small_width, nh), Image.LANCZOS).save(
            target, "WEBP", quality=SMALL_QUALITY)
    return (rel, small_width, nh, round(os.path.getsize(target) / 1024))


def backfill_small_and_sizes(data):
    """方向 4/5 补齐：老记录缺小图/文件大小时生成并写回。返回补了的条数。"""
    n = 0
    for w in data.get("wallpapers", []):
        src = os.path.join(SITE_ROOT, w["file"])
        if not w.get("file_size_kb") and os.path.exists(src):
            w["file_size_kb"] = round(os.path.getsize(src) / 1024)
            n += 1
        if not w.get("small_file"):
            small_file, sw, sh, skb = make_small(src, w["id"], w.get("kind"))
            w["small_file"], w["small_width"] = small_file, sw
            w["small_height"], w["small_file_size_kb"] = sh, skb
            n += 1
        elif not w.get("small_file_size_kb"):
            sp = os.path.join(SITE_ROOT, w["small_file"])
            if os.path.exists(sp):
                w["small_file_size_kb"] = round(os.path.getsize(sp) / 1024)
                n += 1
    return n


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


def derive_tags(title, category, season=None):
    """从标题/分类/季节派生标签：分类 + 标题双字切分 + 季节。

    标题按 2 字切分，末尾剩单字时并入前一块（如“春山桃花源” ->
    春山/桃花源）；去重，3-5 个。标签只取标题、分类、季节里的真实词。
    """
    title = (title or "").strip()
    chunks = [title[i:i + 2] for i in range(0, len(title), 2)]
    if chunks and len(chunks[-1]) == 1 and len(chunks) > 1:
        chunks[-2] += chunks[-1]
        chunks.pop()
    tags = []
    for t in [category] + chunks + ([season] if season else []):
        if t and t not in tags:
            tags.append(t)
    return tags[:5]


def backfill_tags(data):
    """给缺 tags 的老记录按 derive_tags 补标签。返回补了的条数。"""
    n = 0
    for w in data.get("wallpapers", []):
        if not w.get("tags"):
            w["tags"] = derive_tags(w.get("title"), w.get("category"),
                                    w.get("season"))
            n += 1
    return n


# 生成模型记录（已核实，不许编造）：
#   wp-01～wp-20：内置生图工具直接生成，sidecar JSON 里只有下发快照、
#     没有模型名，只写“内置生图工具”，不编具体模型名；
#   wp-21～wp-40：Colab SDXL + Real-ESRGAN 链路（见 colab-batch-pack2.ipynb）；
#   wp-21 是试跑 cell 5 重跑换了随机种子出的图，种子没记下来，不写 seed；
#   wp-22～wp-40 在批量循环里，种子为 manual_seed(1000 + 主题号)，
#     主题号 02～20 对应 wp-22～wp-40，即 seed = 1000 + (编号 - 20)。
MODEL_BUILTIN = "内置生图工具"
GEN_BUILTIN = "内置工具直接生成"
MODEL_SDXL = "Stable Diffusion XL + Real-ESRGAN"
GEN_SDXL = ("SDXL 768×1664（30步，guidance 7.0）→ "
            "Real-ESRGAN ×4 超分至 1440×3120")


def model_gen_for(wpid):
    """按编号返回已核实的 (model, gen, seed|None)；未知编号返回全 None。"""
    try:
        n = int(str(wpid).split("-")[1])
    except (IndexError, ValueError):
        return None, None, None
    if 1 <= n <= 20:
        return MODEL_BUILTIN, GEN_BUILTIN, None
    if n == 21:
        return MODEL_SDXL, GEN_SDXL, None
    if 22 <= n <= 40:
        return MODEL_SDXL, GEN_SDXL, 1000 + (n - 20)
    return None, None, None


def backfill_model_gen(data):
    """给缺 model/gen/seed 的老记录按已核实映射回填；已有值的不覆盖。

    返回补了的字段数。wp-21 不补 seed；编号超出 wp-01～wp-40 的不补。
    """
    n = 0
    for w in data.get("wallpapers", []):
        model, gen, seed = model_gen_for(w.get("id"))
        if model is None:
            continue
        if not w.get("model"):
            w["model"] = model
            n += 1
        if not w.get("gen"):
            w["gen"] = gen
            n += 1
        if seed is not None and w.get("seed") is None:
            w["seed"] = seed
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


def render_story_block(story):
    """详情页“一图一故事”区块：无 story 时返回空串，不留空位。

    story 按 "\n\n" 分段，每段一个 <p>；文案用 xml_escape 转义。
    故事是写景抒情小散文，不含生成参数/尺寸/下载等硬信息，也不写进
    JSON-LD、sitemap、feed。
    """
    if not story or not str(story).strip():
        return ""
    paras = "".join(
        f'<p class="story-text">{xml_escape(p.strip())}</p>'
        for p in str(story).split("\n\n") if p.strip())
    if not paras:
        return ""
    return ('<section class="story"><p class="story-eyebrow">一图一故事</p>'
            f"{paras}</section>")


def render_detail(w, prev_id, next_id, base_url, site_name, series_name,
                  wallpapers, series_id=None):
    """生成一张壁纸的详情页 HTML。prev_id/next_id 为相邻编号或 None。

    site_name 取自 wallpapers.json 的 site.name；series_name 为该图所属
    系列的名字（查不到时显示为空，不写“未知”）。JSON-LD 用 json.dumps
    生成，避免文案里的引号/反斜杠破坏结构化数据。
    wallpapers 为全部壁纸记录（按 id 排好序），用于算“同系列推荐”：
    同系列优先、同标签补足，排除自己，取 6 张；推荐里不含 extras。
    title/description/alt 用该图的真实尺寸关键词化；JSON-LD、
    canonical、OG 不动。
    """
    from urllib.parse import quote
    season = f"<span>季节：{w['season']}</span>" if w.get("season") else ""
    prev = (f'<a href="{prev_id}.html">← 上一张</a>' if prev_id
            else "<span></span>")
    next_ = (f'<a href="{next_id}.html">下一张 →</a>' if next_id else "")
    tags = w.get("tags") or derive_tags(w.get("title"), w.get("category"),
                                        w.get("season"))
    tags_html = "".join(
        f'<a class="tag" href="../index.html?tag={quote(t)}">{t}</a>'
        for t in tags)
    my_tags = set(tags)
    scored = []
    for o in wallpapers:
        if o["id"] == w["id"]:
            continue
        shared = len(my_tags & set(o.get("tags") or []))
        scored.append((0 if o.get("series") == w.get("series") else 1,
                       -shared, o["id"], o))
    scored.sort(key=lambda t: (t[0], t[1], t[2]))
    related = [o for _, _, _, o in scored[:6]]
    related_html = "".join(
        f'<a class="rel-card" href="{o["id"]}.html">'
        f'<img style="aspect-ratio:{o["width"]}/{o["height"]}" '
        f'src="../{o["file"]}" alt="{o["title"]}" loading="lazy">'
        f'<span>{o["title"]}</span></a>'
        for o in related)
    # kind 决定文案（手机/桌面/平板…），标签来自 KIND_LABELS 注册表。
    kind = kind_of(w)
    desktop = kind != "phone"
    kind_label = KIND_LABELS.get(kind, kind) + "壁纸"
    extra_style = ""
    page_title = (f"{w['title']} | {w['width']}×{w['height']} {kind_label} | "
                  f"{site_name}")
    meta_desc = (f"{w.get('caption') or ''} {w['title']}，{w['category']}{kind_label}，"
                 f"{w['width']}×{w['height']}，AI 生成，免费下载。{site_name}。")
    alt_text = f"{w['title']} {w['width']}×{w['height']} {kind_label}"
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
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "acquireLicensePage": f"{base_url}/pages/about.html",
        "creditText": site_name,
    }
    if w.get("date"):
        ld["datePublished"] = w["date"]
    json_ld = json.dumps(ld, ensure_ascii=False)
    # JSON-LD 深化：面包屑（首页 > 系列名 > 标题），第二块结构化数据。
    bc_items = [{"@type": "ListItem", "position": 1, "name": site_name,
                 "item": f"{base_url}/"}]
    if series_id:
        bc_items.append(
            {"@type": "ListItem", "position": 2, "name": series_name,
             "item": f"{base_url}/pages/series-{series_id}.html"})
    bc_items.append(
        {"@type": "ListItem", "position": len(bc_items) + 1,
         "name": w["title"], "item": f"{base_url}/pages/{w['id']}.html"})
    json_ld_breadcrumb = json.dumps(
        {"@context": "https://schema.org", "@type": "BreadcrumbList",
         "itemListElement": bc_items}, ensure_ascii=False)
    # 方向 4：省流量版链接（有小图记录时才显示；老页面重建时由
    # backfill_small_and_sizes 先补齐）。
    if w.get("small_file"):
        dl_alt_html = (
            f'<p class="dl-alt">省流量版 '
            f'<a href="../{w["small_file"]}" '
            f'download="ai-wallpaper-{w["id"]}-small.webp">'
            f'{w.get("small_width", KIND_SMALL_WIDTH.get(kind, SMALL_WIDTH))}×'
            f'{w.get("small_height", "")} · '
            f'{fmt_size(w.get("small_file_size_kb"))}</a>'
            f'（适合流量下载）</p>')
    else:
        dl_alt_html = ""
    # 方向 5：信息表——尺寸、文件大小、上传日期、系列、授权，末尾两行
    # 生成模型 / 生成参数（取 model/gen 字段；有 seed 时追加到生成参数后）。
    # 不写浏览/下载量（静态站没有真实计数，不造假数字）。
    rows = [
        ("尺寸", f"{w['width']}×{w['height']}"
                 + (f"（{kind_label}）" if desktop else "")),
        ("原图大小", fmt_size(w.get("file_size_kb"))),
        ("上传日期", w.get("date") or ""),
        ("系列", series_name or ""),
        ("分类", w.get("category") or ""),
        ("授权", LICENSE_TEXT),
    ]
    if w.get("small_file"):
        rows.insert(2, ("省流量版",
                        f"{w.get('small_width', KIND_SMALL_WIDTH.get(kind, SMALL_WIDTH))}×"
                        f"{w.get('small_height', '')} · "
                        f"{fmt_size(w.get('small_file_size_kb'))}"))
    if w.get("model"):
        rows.append(("生成模型", w["model"]))
    if w.get("gen"):
        gen_text = w["gen"]
        if (isinstance(w.get("seed"), int)
                and not isinstance(w.get("seed"), bool)):
            gen_text += f"，种子 {w['seed']}"
        rows.append(("生成参数", gen_text))
    info_html = "".join(
        f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows if v)
    story_html = render_story_block(w.get("story"))
    return DETAIL_TEMPLATE.format(
        title=w["title"], caption=w["caption"], base_url=base_url,
        id=w["id"], file=w["file"], width=w["width"], height=w["height"],
        category=w["category"], season=season, batch=w["batch"],
        prev=prev, next=next_, site_name=site_name,
        series_name=series_name or "", json_ld=json_ld,
        json_ld_breadcrumb=json_ld_breadcrumb,
        page_title=page_title, meta_desc=meta_desc, alt_text=alt_text,
        tags_html=tags_html, related_html=related_html,
        dl_alt_html=dl_alt_html, info_html=info_html,
        story_html=story_html, extra_style=extra_style,
        dl_kind=f" {kind_label}" if desktop else "",
    )


# 方向 7：系列合集页模板（纯静态，复用画廊卡片样式）。
SERIES_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{series_name} · {count} 张{kind_label} | {site_name}</title>
<meta name="description" content="{series_desc} {site_name}「{series_name}」系列，共 {count} 张 AI {kind_label}，免费下载。">
<link rel="canonical" href="{base_url}/pages/series-{series_id}.html">
<meta property="og:title" content="{series_name} · {site_name}">
<meta property="og:description" content="{series_desc}">
<meta property="og:type" content="website">
<meta property="og:url" content="{base_url}/pages/series-{series_id}.html">
<meta property="og:image" content="{base_url}/{cover_file}">
<link rel="icon" type="image/svg+xml" href="../favicon.svg">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<meta name="theme-color" content="#b3372c">
<link rel="manifest" href="../manifest.webmanifest">
<link rel="alternate" type="application/rss+xml" title="{site_name} RSS" href="../feed.xml">
<script type="application/ld+json">{json_ld}</script>
<link rel="preload" href="/fonts/noto-serif-sc-900.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/noto-sans-sc-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/fonts/fonts.css">
<style>
:root{{--paper:#f5f1e6;--card:#fdfbf4;--ink:#1f2327;--ink-soft:#3d434a;--soft:#6f6a5c;--faint:#9a937e;--line:#ddd2b8;--line-soft:#e8e0cb;--seal:#b3372c;--accent:#2f4b5c;--serif:"Noto Serif SC","Songti SC","STSong","SimSun",serif;--sans:"Noto Sans SC",system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif}}
*{{box-sizing:border-box}} ::selection{{background:rgba(179,55,44,.16)}}
body{{margin:0;background:linear-gradient(180deg,#f7f3e8 0,#f5f1e6 340px);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.8;-webkit-font-smoothing:antialiased}}
a{{color:inherit;text-decoration:none}}a:hover{{color:var(--seal)}}
.topbar{{max-width:1120px;margin:0 auto;padding:28px 20px 0;display:flex;justify-content:space-between;align-items:baseline}}
a.back{{color:var(--soft);text-decoration:none;font-size:13px;letter-spacing:.08em}} a.back:hover{{color:var(--ink)}}
a.brand{{font-family:var(--serif);font-weight:600;font-size:15px;letter-spacing:.14em;text-decoration:none;color:var(--ink)}}
main{{max-width:1120px;margin:0 auto;padding:36px 20px 16px}}
.eyebrow{{margin:0;font-size:12px;font-weight:500;letter-spacing:.3em;color:var(--seal)}}
h1{{font-family:var(--serif);font-weight:900;font-size:44px;line-height:1.25;letter-spacing:.1em;margin:14px 0 6px}}
p.desc{{color:var(--ink-soft);font-size:16.5px;margin:8px 0 0}}
p.count{{margin:10px 0 0;font-size:13.5px;letter-spacing:.1em;color:var(--soft)}}
.cover{{margin:28px 0 0;display:flex;gap:20px;align-items:flex-end;flex-wrap:wrap}} .cover img{{width:180px;border-radius:14px;border:1px solid var(--line-soft);box-shadow:0 20px 40px -20px rgba(31,35,39,.28);display:block}} .cover p{{margin:0;font-size:13.5px;color:var(--soft);letter-spacing:.06em}}
.series-story{{display:flex;gap:24px;background:var(--card);border:1px solid var(--line-soft);border-radius:16px;padding:22px;margin:28px 0 0;align-items:flex-start}} .series-story img{{width:150px;border-radius:12px;border:1px solid var(--line-soft);display:block;flex:none}} .series-story .story-eyebrow{{margin:0;font-size:11px;font-weight:500;letter-spacing:.34em;color:var(--seal)}} .series-story h2{{font-family:var(--serif);font-weight:600;font-size:22px;letter-spacing:.06em;margin:10px 0 0}} .series-story p.story-text{{font-family:var(--serif);font-size:15.5px;line-height:2.0;color:var(--ink-soft);margin:12px 0 0}} .series-story a.more{{display:inline-block;margin-top:16px;color:var(--seal);text-decoration:none;font-size:14px;letter-spacing:.08em}} .series-story a.more:hover{{text-decoration:underline}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:20px;margin:28px 0 8px;align-items:start}}
.card{{background:var(--card);border:1px solid var(--line-soft);border-radius:16px;overflow:hidden;transition:transform .35s,box-shadow .35s}} .card:hover{{transform:translateY(-5px);box-shadow:0 16px 32px -16px rgba(31,35,39,.22)}} .card img{{width:100%;aspect-ratio:9/16;object-fit:cover;display:block;background:#ece5cf}} .card .meta{{padding:14px;display:flex;justify-content:space-between;align-items:baseline;gap:8px}} .card .meta b{{font-size:15px;font-weight:500;flex:1;min-width:0}} .card .meta b a{{text-decoration:none;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}} .card .meta b a:hover{{color:var(--accent);text-decoration:underline}} .card .meta span{{font-size:12px;color:var(--faint);white-space:nowrap}}
footer{{max-width:1120px;margin:44px auto 0;padding:26px 20px 56px;border-top:1px solid var(--line);text-align:center;color:var(--soft);font-size:12.5px;line-height:2.1;letter-spacing:.08em}}footer a{{color:var(--ink-soft);text-decoration:none}}footer a:hover{{color:var(--seal)}} footer a{{color:var(--ink-soft);text-decoration:none}} footer a:hover{{color:var(--ink);text-decoration:underline}}
@media(max-width:640px){{h1{{font-size:32px}} .grid{{grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:14px}} .cover img{{width:140px}}}}
</style>{extra_style}
</head>
<body>
<div class="topbar"><a class="back" href="../index.html">← 返回画廊</a><a class="brand" href="../index.html">{site_name}</a></div>
<main>
<p class="eyebrow">SERIES</p>
<h1>{series_name}</h1>
<p class="desc">{series_desc}</p>
<p class="count">{count} 张 · 最近更新 {latest_date}</p>
<div class="cover"><img src="../{cover_file}" alt="{cover_title}"><p>封面：{cover_title}</p></div>
{series_story_html}
<div class="grid{grid_class}">{cards_html}</div>
</main>
<footer><b>{site_name}</b> · 持续更新，每周上新<br>图片由 AI 生成，仅供个人壁纸使用。<br><a href="guide.html">设为壁纸教程</a> · <a href="about.html">关于我们</a> · <a href="terms.html">使用条款</a> · <a href="privacy.html">隐私政策</a> · <a href="https://github.com/kofwj/ai-wallpaper/issues">联系我们</a> · <a href="changelog.html">更新日志</a><br>© 2026 {site_name}</footer>
</body>
</html>
"""


def build_series_pages(data, dry_run=False):
    """方向 7：为每个系列生成一个合集着陆页 pages/series-<id>.html。

    封面取系列内最新一张（date 最大、编号最大）；页内列出该系列全部图。
    返回生成的页面路径列表。
    """
    wallpapers = sorted(data["wallpapers"], key=lambda w: int(w["id"].split("-")[1]))
    base_url = data.get("site", {}).get("base_url", "https://images.anemy.org")
    site_name = data.get("site", {}).get("name", "AI 壁纸库")
    pages = []
    for s in data.get("series", []):
        items = [w for w in wallpapers if w.get("series") == s["id"]]
        if not items:
            continue
        cover = max(items, key=lambda w: (w.get("date") or "", w["id"]))
        latest = max(w.get("date") or "" for w in items)
        desktop = kind_of(s) != "phone"
        cards = "".join(
            f'<div class="card"><a href="{w["id"]}.html">'
            f'<img style="aspect-ratio:{w["width"]}/{w["height"]}" '
            f'src="../{w["file"]}" alt="{w["title"]}" loading="lazy">'
            f'</a><div class="meta"><b><a href="{w["id"]}.html">'
            f'{w["title"]}</a></b><span>{w["width"]}×{w["height"]}</span>'
            f'</div></div>' for w in items)
        # 非手机系列：列宽放宽、封面/辑首图放大；卡片比例按真实尺寸内联。
        if desktop:
            extra_style = (
                "\n<style>.grid.desktop{grid-template-columns:"
                "repeat(auto-fill,minmax(320px,1fr))}"
                ".cover img{width:420px;max-width:100%}"
                ".series-story img{width:300px;max-width:100%}"
                "@media(max-width:640px){.grid.desktop{grid-template-columns:"
                "repeat(auto-fill,minmax(240px,1fr))}.cover img{width:100%}"
                ".series-story{flex-direction:column}"
                ".series-story img{width:100%}}</style>")
            grid_class = " desktop"
        else:
            extra_style = ""
            grid_class = ""
        # JSON-LD 深化：系列页是 CollectionPage，附 ItemList（图名 + 链接）。
        series_ld = {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": f"{s.get('name', '')} · {site_name}",
            "description": s.get("desc", ""),
            "url": f"{base_url}/pages/series-{s['id']}.html",
            "mainEntity": {
                "@type": "ItemList",
                "numberOfItems": len(items),
                "itemListElement": [
                    {"@type": "ListItem", "position": i + 1,
                     "name": w["title"],
                     "url": f"{base_url}/pages/{w['id']}.html"}
                    for i, w in enumerate(items)],
            },
        }
        json_ld = json.dumps(series_ld, ensure_ascii=False)
        # “辑首故事”区：取该系列有 story 的第一张图（按编号顺序）；
        # 没有 story 的系列不显示该区。
        story_w = next((w for w in items if w.get("story")), None)
        if story_w is not None:
            story_paras = "".join(
                f'<p class="story-text">{xml_escape(p.strip())}</p>'
                for p in str(story_w["story"]).split("\n\n") if p.strip())
            series_story_html = (
                '<section class="series-story">'
                f'<a href="{story_w["id"]}.html">'
                f'<img src="../{story_w["file"]}" alt="{story_w["title"]}">'
                "</a><div>"
                f'<p class="story-eyebrow">辑首故事 · {s.get("name", "")}</p>'
                f"<h2>{story_w['title']}</h2>"
                f"{story_paras}"
                f'<a class="more" href="{story_w["id"]}.html">查看这张壁纸 →</a>'
                "</div></section>")
        else:
            series_story_html = ""
        html = SERIES_TEMPLATE.format(
            series_id=s["id"], series_name=s.get("name", ""),
            series_desc=s.get("desc", ""), count=len(items),
            latest_date=latest, cover_file=cover["file"],
            cover_title=cover["title"], cards_html=cards,
            series_story_html=series_story_html,
            base_url=base_url, site_name=site_name, json_ld=json_ld,
            kind_label=kind_label(s),
            extra_style=extra_style, grid_class=grid_class)
        path = os.path.join(PAGES_DIR, f"series-{s['id']}.html")
        pages.append(path)
        if dry_run:
            print(f"  [系列页] {path}")
        else:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(html)
    return pages


# 关于页模板：由 rebuild 自动生成（数字从 wallpapers.json 现算，不手写）。
ABOUT_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>关于本站 | {site_name}</title>
<meta name="description" content="{site_name}是一个持续更新的 AI 壁纸小站：极简东方水墨手机壁纸，AI 生成，免费下载，仅供个人使用。目前共 {total} 张壁纸，{series_count} 个系列。">
<link rel="canonical" href="{base_url}/pages/about.html">
<meta property="og:title" content="关于本站 · {site_name}">
<meta property="og:description" content="持续更新的 AI 壁纸小站：极简东方水墨手机壁纸，AI 生成，免费下载，仅供个人使用。">
<meta property="og:type" content="website">
<meta property="og:url" content="{base_url}/pages/about.html">
<meta property="og:image" content="{base_url}/{cover_file}">
<link rel="icon" type="image/svg+xml" href="../favicon.svg">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<meta name="theme-color" content="#b3372c">
<link rel="manifest" href="../manifest.webmanifest">
<script type="application/ld+json">{json_ld}</script>
<link rel="preload" href="/fonts/noto-serif-sc-900.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/noto-sans-sc-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/fonts/fonts.css">
<style>
:root{{--paper:#f5f1e6;--card:#fdfbf4;--ink:#1f2327;--ink-soft:#3d434a;--soft:#6f6a5c;--faint:#9a937e;--line:#ddd2b8;--line-soft:#e8e0cb;--seal:#b3372c;--accent:#2f4b5c;--serif:"Noto Serif SC","Songti SC","STSong","SimSun",serif;--sans:"Noto Sans SC",system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif}}
*{{box-sizing:border-box}} ::selection{{background:rgba(179,55,44,.16)}}
body{{margin:0;background:linear-gradient(180deg,#f7f3e8 0,#f5f1e6 340px);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.8;-webkit-font-smoothing:antialiased}}
a{{color:inherit;text-decoration:none}}a:hover{{color:var(--seal)}} a:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}
.topbar{{max-width:760px;margin:0 auto;padding:28px 20px 0;display:flex;justify-content:space-between;align-items:baseline}}
a.back{{color:var(--soft);text-decoration:none;font-size:13px;letter-spacing:.08em}} a.back:hover{{color:var(--ink)}}
a.brand{{font-family:var(--serif);font-weight:600;font-size:15px;letter-spacing:.14em;text-decoration:none;color:var(--ink)}}
main{{max-width:760px;margin:0 auto;padding:36px 20px 16px}}
.eyebrow{{margin:0;font-size:12px;font-weight:500;letter-spacing:.3em;color:var(--seal)}}
h1{{font-family:var(--serif);font-weight:900;font-size:40px;line-height:1.25;letter-spacing:.06em;margin:14px 0 6px}}
p.cap{{color:var(--ink-soft);font-size:16.5px;line-height:1.9;margin:8px 0 0}}
.stats{{display:flex;gap:12px;flex-wrap:wrap;margin:26px 0 0}} .stats div{{flex:1;min-width:140px;background:var(--card);border:1px solid var(--line-soft);border-radius:14px;padding:16px 18px;text-align:center}} .stats b{{display:block;font-family:var(--serif);font-weight:900;font-size:30px;color:var(--seal)}} .stats span{{font-size:12.5px;letter-spacing:.12em;color:var(--soft)}}
h2{{font-family:var(--serif);font-weight:600;font-size:22px;letter-spacing:.08em;margin:40px 0 4px}}
table.series{{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line-soft);border-radius:14px;overflow:hidden;margin-top:16px}} table.series th,table.series td{{padding:12px 18px;text-align:left;border-top:1px solid var(--line-soft);font-size:14.5px}} table.series tr:first-child th,table.series tr:first-child td{{border-top:none}} table.series th{{width:130px;white-space:nowrap}} table.series td.count{{width:76px;white-space:nowrap;color:var(--faint)}} table.series th a{{color:var(--seal);text-decoration:none}} table.series th a:hover{{text-decoration:underline}} table.series td{{color:var(--ink-soft)}}
.links{{display:flex;gap:10px;flex-wrap:wrap;margin:36px 0 0}} .links a{{display:inline-block;text-decoration:none;padding:11px 24px;border-radius:999px;font-size:14px;letter-spacing:.08em;border:1px solid var(--line);color:var(--ink-soft);background:var(--card)}} .links a.primary{{background:var(--ink);border-color:var(--ink);color:#f5f1e6}} .links a:hover{{border-color:var(--ink);color:var(--ink)}} .links a.primary:hover{{background:var(--accent);border-color:var(--accent);color:#f5f1e6}}
footer{{max-width:1120px;margin:44px auto 0;padding:26px 20px 56px;border-top:1px solid var(--line);text-align:center;color:var(--soft);font-size:12.5px;line-height:2.1;letter-spacing:.08em}}footer a{{color:var(--ink-soft);text-decoration:none}}footer a:hover{{color:var(--seal)}} footer a{{color:var(--ink-soft);text-decoration:none}} footer a:hover{{color:var(--ink);text-decoration:underline}}
@media(max-width:600px){{h1{{font-size:30px}} .topbar{{padding-top:20px}} main{{padding-top:28px}}}}
</style>
</head>
<body>
<div class="topbar"><a class="back" href="../index.html">← 返回画廊</a><a class="brand" href="../index.html">{site_name}</a></div>
<main>
<p class="eyebrow">ABOUT · 关于本站</p>
<h1>关于本站</h1>
<p class="cap">东方美学的 AI 壁纸小站：水墨、青花、敦煌、传统色，手机、桌面与头像都有，免费下载。</p>
<div class="stats">
<div><b>{total}</b><span>张壁纸</span></div>
<div><b>{series_count}</b><span>个系列</span></div>
<div><b>{latest_date}</b><span>最近更新</span></div>
</div>
<h2>系列</h2>
<table class="series">{series_rows}</table>
<p class="cap" style="margin-top:22px">每周上新：新图入库后，首页的“本周上新”横幅会自动变成最新一辑。壁纸怎么设到手机上，见<a href="guide.html">设为壁纸教程</a>。</p>
<div class="links">
<a class="primary" href="../index.html">去挑一张壁纸</a>
<a href="guide.html">设为壁纸教程</a>
</div>
</main>
<footer><b>{site_name}</b> · 持续更新，每周上新<br>图片由 AI 生成，仅供个人壁纸使用。<br><a href="guide.html">设为壁纸教程</a> · <a href="about.html">关于我们</a> · <a href="terms.html">使用条款</a> · <a href="privacy.html">隐私政策</a> · <a href="https://github.com/kofwj/ai-wallpaper/issues">联系我们</a> · <a href="changelog.html">更新日志</a><br>© 2026 {site_name}</footer>
</body>
</html>
"""


def build_about_page(data, dry_run=False):
    """关于页 pages/about.html：数字与系列列表全部从 JSON 现算生成。

    返回 [路径]；dry_run 时只打印计划，不写盘。
    """
    wallpapers = sorted(data["wallpapers"], key=lambda w: int(w["id"].split("-")[1]))
    base_url = data.get("site", {}).get("base_url", "https://images.anemy.org")
    site_name = data.get("site", {}).get("name", "AI 壁纸库")
    total = len(wallpapers)
    latest = max((w.get("date") or "" for w in wallpapers), default="")
    cover_file = wallpapers[-1]["file"] if wallpapers else "images/phone/wp-01.webp"
    rows = ""
    for s in data.get("series", []):
        n = sum(1 for w in wallpapers if w.get("series") == s["id"])
        rows += (f'<tr><th><a href="series-{s["id"]}.html">'
                 f'{s.get("name", "")}</a></th><td class="count">{n} 张</td>'
                 f'<td>{s.get("desc", "")}</td></tr>')
    ld = {"@context": "https://schema.org", "@type": "AboutPage",
          "name": f"关于本站 | {site_name}",
          "url": f"{base_url}/pages/about.html",
          "mainEntity": {"@type": "WebSite", "name": site_name,
                         "url": f"{base_url}/"}}
    html = ABOUT_TEMPLATE.format(
        site_name=site_name, base_url=base_url, total=total,
        series_count=len(data.get("series", [])), latest_date=latest,
        cover_file=cover_file, series_rows=rows,
        json_ld=json.dumps(ld, ensure_ascii=False))
    path = os.path.join(PAGES_DIR, "about.html")
    if dry_run:
        print(f"  [关于页] {path}")
    else:
        os.makedirs(PAGES_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
    return [path]


def rfc822_date(date_str):
    """YYYY-MM-DD -> RFC 822 日期（当天 12:00 +0800），如
    Fri, 11 Dec 2026 12:00:00 +0800。星期几由 calendar 算，不手写。"""
    from datetime import timezone, timedelta
    from email.utils import format_datetime
    dt = datetime.strptime(date_str, "%Y-%m-%d").replace(
        hour=12, tzinfo=timezone(timedelta(hours=8)))
    return format_datetime(dt)


def build_feed(wallpapers, base_url, site_name, dry_run=False):
    """生成 feed.xml（RSS 2.0）：全部 item 按 date 倒序、id 倒序。

    每项含 title/link/guid/description/category/pubDate/enclosure
    （原图完整 URL + 实际字节数 + image/webp）。标题与文案用
    xml_escape 转义。feed 不进 sitemap。
    返回 [路径]；dry_run 时只打印计划，不写盘。
    """
    items = sorted(wallpapers,
                   key=lambda w: (w.get("date") or "", w["id"]),
                   reverse=True)
    latest = max((w.get("date") or "" for w in wallpapers), default="")
    desc = "持续更新的 AI 壁纸库：极简东方水墨手机壁纸，免费下载。"
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0">',
        "<channel>",
        f"<title>{xml_escape(site_name)}</title>",
        f"<link>{base_url}/</link>",
        f"<description>{xml_escape(desc)}</description>",
        "<language>zh-CN</language>",
    ]
    if latest:
        lines.append(f"<lastBuildDate>{rfc822_date(latest)}</lastBuildDate>")
    for w in items:
        link = f"{base_url}/pages/{w['id']}.html"
        lines.append("<item>")
        lines.append(f"<title>{xml_escape(w['title'])}</title>")
        lines.append(f"<link>{link}</link>")
        lines.append(f'<guid isPermaLink="true">{link}</guid>')
        lines.append(
            f"<description>{xml_escape(w.get('caption') or '')}</description>")
        lines.append(
            f"<category>{xml_escape(w.get('category') or '')}</category>")
        if w.get("date"):
            lines.append(f"<pubDate>{rfc822_date(w['date'])}</pubDate>")
        src = os.path.join(SITE_ROOT, w["file"])
        if os.path.exists(src):
            lines.append(
                f'<enclosure url="{base_url}/{w["file"]}" '
                f'length="{os.path.getsize(src)}" type="image/webp" />')
        lines.append("</item>")
    lines += ["</channel>", "</rss>"]
    if dry_run:
        print(f"  [feed] {FEED_PATH}（{len(items)} 个 item）")
    else:
        with open(FEED_PATH, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    return [FEED_PATH]


# 更新日志页模板：由 rebuild 自动生成（批次/日期/系列/标题全部从 JSON 现算）。
CHANGELOG_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>更新日志 | {site_name}</title>
<meta name="description" content="{site_name}更新日志：每一批新图的上线日期、所属系列与全部标题。">
<link rel="canonical" href="{base_url}/pages/changelog.html">
<meta property="og:title" content="更新日志 · {site_name}">
<meta property="og:description" content="每一批新图的上线记录：日期、所属系列与全部标题。">
<meta property="og:type" content="website">
<meta property="og:url" content="{base_url}/pages/changelog.html">
<meta property="og:image" content="{base_url}/{cover_file}">
<link rel="icon" type="image/svg+xml" href="../favicon.svg">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<meta name="theme-color" content="#b3372c">
<link rel="manifest" href="../manifest.webmanifest">
<script type="application/ld+json">{json_ld}</script>
<link rel="preload" href="/fonts/noto-serif-sc-900.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/noto-sans-sc-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/fonts/fonts.css">
<style>
:root{{--paper:#f5f1e6;--card:#fdfbf4;--ink:#1f2327;--ink-soft:#3d434a;--soft:#6f6a5c;--faint:#9a937e;--line:#ddd2b8;--line-soft:#e8e0cb;--seal:#b3372c;--accent:#2f4b5c;--serif:"Noto Serif SC","Songti SC","STSong","SimSun",serif;--sans:"Noto Sans SC",system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif}}
*{{box-sizing:border-box}} ::selection{{background:rgba(179,55,44,.16)}}
body{{margin:0;background:linear-gradient(180deg,#f7f3e8 0,#f5f1e6 340px);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.8;-webkit-font-smoothing:antialiased}}
a{{color:inherit;text-decoration:none}}a:hover{{color:var(--seal)}} a:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}
.topbar{{max-width:760px;margin:0 auto;padding:28px 20px 0;display:flex;justify-content:space-between;align-items:baseline}}
a.back{{color:var(--soft);text-decoration:none;font-size:13px;letter-spacing:.08em}} a.back:hover{{color:var(--ink)}}
a.brand{{font-family:var(--serif);font-weight:600;font-size:15px;letter-spacing:.14em;text-decoration:none;color:var(--ink)}}
main{{max-width:760px;margin:0 auto;padding:36px 20px 16px}}
.eyebrow{{margin:0;font-size:12px;font-weight:500;letter-spacing:.3em;color:var(--seal)}}
h1{{font-family:var(--serif);font-weight:900;font-size:40px;line-height:1.25;letter-spacing:.06em;margin:14px 0 6px}}
p.cap{{color:var(--ink-soft);font-size:16.5px;line-height:1.9;margin:8px 0 0}}
.batch{{margin:34px 0 0;background:var(--card);border:1px solid var(--line-soft);border-radius:14px;padding:20px 22px}} .batch h2{{font-family:var(--serif);font-weight:600;font-size:22px;letter-spacing:.08em;margin:0}} .batch .meta{{margin:4px 0 0;font-size:13.5px;color:var(--soft);letter-spacing:.06em}} .batch .meta a{{color:var(--seal);text-decoration:none}} .batch .meta a:hover{{text-decoration:underline}} .batch ul{{margin:14px 0 0;padding-left:0;list-style:none;columns:2;column-gap:28px}} .batch li{{font-size:14px;line-height:2.1}} .batch li a{{text-decoration:none}} .batch li a:hover{{color:var(--accent);text-decoration:underline}}
footer{{max-width:1120px;margin:44px auto 0;padding:26px 20px 56px;border-top:1px solid var(--line);text-align:center;color:var(--soft);font-size:12.5px;line-height:2.1;letter-spacing:.08em}}footer a{{color:var(--ink-soft);text-decoration:none}}footer a:hover{{color:var(--seal)}} footer a{{color:var(--ink-soft);text-decoration:none}} footer a:hover{{color:var(--ink);text-decoration:underline}}
@media(max-width:600px){{h1{{font-size:30px}} .topbar{{padding-top:20px}} main{{padding-top:28px}} .batch ul{{columns:1}}}}
</style>
</head>
<body>
<div class="topbar"><a class="back" href="../index.html">← 返回画廊</a><a class="brand" href="../index.html">{site_name}</a></div>
<main>
<p class="eyebrow">CHANGELOG · 更新日志</p>
<h1>更新日志</h1>
<p class="cap">新图上线记录，最新在最上面。</p>
{batches_html}
</main>
<footer><b>{site_name}</b> · 持续更新，每周上新<br>图片由 AI 生成，仅供个人壁纸使用。<br><a href="guide.html">设为壁纸教程</a> · <a href="about.html">关于我们</a> · <a href="terms.html">使用条款</a> · <a href="privacy.html">隐私政策</a> · <a href="https://github.com/kofwj/ai-wallpaper/issues">联系我们</a> · <a href="changelog.html">更新日志</a><br>© 2026 {site_name}</footer>
</body>
</html>
"""


def build_changelog(data, dry_run=False):
    """更新日志页 pages/changelog.html：按 batch 分组倒序展示。

    每批一卡：批次号、日期（该批记录的最大 date）、所属系列名（链到
    系列页）、张数、该批标题列表（全列，链到各自详情页）。JSON-LD 用
    CollectionPage（ItemList 列出各批）。返回 [路径]；dry_run 只打印。
    """
    wallpapers = sorted(data["wallpapers"], key=lambda w: int(w["id"].split("-")[1]))
    base_url = data.get("site", {}).get("base_url", "https://images.anemy.org")
    site_name = data.get("site", {}).get("name", "AI 壁纸库")
    series_map = {s["id"]: s for s in data.get("series", [])}
    batches = {}
    for w in wallpapers:
        batches.setdefault(w.get("batch") or 0, []).append(w)
    cover_file = wallpapers[-1]["file"] if wallpapers else "images/phone/wp-01.webp"
    parts = []
    ld_items = []
    for n in sorted(batches, reverse=True):
        items = batches[n]
        date = max(w.get("date") or "" for w in items)
        sid = items[0].get("series")
        sname = series_map.get(sid, {}).get("name", "")
        lis = "".join(
            f'<li><a href="{w["id"]}.html">{w["title"]}</a></li>'
            for w in items)
        parts.append(
            f'<section class="batch"><h2>第 {n} 批 · {sname}</h2>'
            f'<p class="meta">{date} 上线 · {len(items)} 张 · 系列：'
            f'<a href="series-{sid}.html">{sname}</a></p>'
            f"<ul>{lis}</ul></section>")
        ld_items.append(
            {"@type": "ListItem", "position": len(ld_items) + 1,
             "name": f"第 {n} 批 · {sname}",
             "url": f"{base_url}/pages/changelog.html"})
    ld = {"@context": "https://schema.org", "@type": "CollectionPage",
          "name": f"更新日志 | {site_name}",
          "url": f"{base_url}/pages/changelog.html",
          "mainEntity": {"@type": "ItemList",
                         "itemListElement": ld_items}}
    html = CHANGELOG_TEMPLATE.format(
        site_name=site_name, base_url=base_url, cover_file=cover_file,
        batches_html="".join(parts), json_ld=json.dumps(ld, ensure_ascii=False))
    path = os.path.join(PAGES_DIR, "changelog.html")
    if dry_run:
        print(f"  [更新日志] {path}（{len(batches)} 批）")
    else:
        os.makedirs(PAGES_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
    return [path]


def build_sitemap(wallpapers, base_url, series=None):
    """生成 sitemap.xml：首页 + 系列页 + 教程页 + 关于页 + 更新日志
    + 每个详情页，带 lastmod 和图片条目。

    首页的 lastmod 取最新一条记录的 date；详情页的 lastmod 取该记录的
    date；每张详情页带一个 <image:image>（图片完整 URL + 标题）；
    系列页带一个封面图条目（loc 为封面图完整 URL、title 为系列名）。
    feed.xml 与 404.html 不进 sitemap。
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
    for s in series:
        s_items = [w for w in wallpapers if w.get("series") == s["id"]]
        if not s_items:
            continue
        s_latest = max(w.get("date") or "" for w in s_items)
        cover = max(s_items, key=lambda w: (w.get("date") or "", w["id"]))
        entry = f"  <url><loc>{base_url}/pages/series-{s['id']}.html</loc>"
        if s_latest:
            entry += f"<lastmod>{s_latest}</lastmod>"
        entry += (f"<image:image><image:loc>{base_url}/{cover['file']}</image:loc>"
                  f"<image:title>{xml_escape(s.get('name', ''))}</image:title>"
                  f"</image:image>")
        lines.append(entry + "</url>")
    # 教程页与关于页（静态内容页，lastmod 取最新一条记录的 date；404 不进 sitemap）。
    for page in ("guide", "about", "terms", "privacy"):
        entry = f"  <url><loc>{base_url}/pages/{page}.html</loc>"
        if latest:
            entry += f"<lastmod>{latest}</lastmod>"
        lines.append(entry + "</url>")
    entry = f"  <url><loc>{base_url}/pages/changelog.html</loc>"
    if latest:
        entry += f"<lastmod>{latest}</lastmod>"
    lines.append(entry + "</url>")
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


def inject_home_data(data):
    """把精简版首页数据内联进 index.html（治 CLS：免 fetch 等待，解析期即渲染）。

    只带首页用得上的字段（不带 story/caption/model/gen），体积约全量 1/3。
    index.html 里没有占位标记时跳过，不报错。
    """
    index_path = os.path.join(SITE_ROOT, "index.html")
    if not os.path.exists(index_path):
        return
    html = open(index_path, encoding="utf-8").read()
    start, end = "/*HOME_DATA_START*/", "/*HOME_DATA_END*/"
    if start not in html or end not in html:
        return
    keep = ("id", "title", "category", "series", "kind", "width", "height",
            "file", "small_file", "small_width", "small_height",
            "small_file_size_kb", "tags", "date")
    slim = {
        "site": data.get("site") or {},
        "series": data.get("series") or [],
        "extras": data.get("extras") or [],
        "wallpapers": [{k: w[k] for k in keep if k in w}
                       for w in data.get("wallpapers", [])],
    }
    payload = json.dumps(slim, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("</", "<\\/")
    head, rest = html.split(start, 1)
    _, tail = rest.split(end, 1)
    html = head + start + payload + end + tail
    # LCP：预加载最新辑封面小图（与首页 buildBanner 同口径选封面）
    ps, pe = "<!--BANNER_PRELOAD_START-->", "<!--BANNER_PRELOAD_END-->"
    if ps in html and pe in html:
        wallpapers = data.get("wallpapers", [])
        latest_series, latest_date = None, ""
        for srec in data.get("series", []):
            items = [w for w in wallpapers if w.get("series") == srec["id"]]
            if not items:
                continue
            d = max(w.get("date") or "" for w in items)
            if d > latest_date or (d == latest_date and latest_series
                                   and srec["id"] > latest_series["id"]):
                latest_series, latest_date = srec, d
        link = ""
        if latest_series:
            items = [w for w in wallpapers
                     if w.get("series") == latest_series["id"]]
            cover = max(items, key=lambda w: (w.get("date") or "", w["id"]))
            href = cover.get("small_file") or cover["file"]
            link = (f'<link rel="preload" as="image" href="{href}" '
                    f'fetchpriority="high">')
        head, rest = html.split(ps, 1)
        _, tail = rest.split(pe, 1)
        html = head + ps + link + pe + tail
    open(index_path, "w", encoding="utf-8").write(html)


def rebuild_pages(data, dry_run=False):
    """按当前 wallpapers.json 重建全部详情页和 sitemap。

    返回 (page_paths, sitemap_path)；dry_run 时只打印计划，不写盘。
    """
    wallpapers = sorted(data["wallpapers"], key=lambda w: int(w["id"].split("-")[1]))
    base_url = data.get("site", {}).get("base_url", "https://images.anemy.org")
    site_name = data.get("site", {}).get("name", "AI 壁纸库")
    series_map = {s["id"]: s.get("name", "") for s in data.get("series", [])}
    os.makedirs(PAGES_DIR, exist_ok=True)
    pages = []
    for i, w in enumerate(wallpapers):
        prev_id = wallpapers[i - 1]["id"] if i > 0 else None
        next_id = wallpapers[i + 1]["id"] if i + 1 < len(wallpapers) else None
        html = render_detail(w, prev_id, next_id, base_url, site_name,
                             series_map.get(w.get("series"), ""), wallpapers,
                             series_id=w.get("series"))
        path = os.path.join(PAGES_DIR, f"{w['id']}.html")
        pages.append(path)
        if dry_run:
            print(f"  [详情页] {path}")
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(html)
    series_pages = build_series_pages(data, dry_run=dry_run)
    about_pages = build_about_page(data, dry_run=dry_run)
    changelog_pages = build_changelog(data, dry_run=dry_run)
    build_feed(wallpapers, base_url, site_name, dry_run=dry_run)
    sitemap = build_sitemap(wallpapers, base_url, data.get("series", []))
    if dry_run:
        # 总数 = 详情页 + 首页 1 + 系列页 + 关于页 1 + 教程页 1 + 更新日志 1
        total_urls = len(wallpapers) + 1 + len(series_pages) + 1 + 1 + 1
        print(f"  [sitemap] {SITEMAP_PATH}（{total_urls} 个 URL）")
    else:
        with open(SITEMAP_PATH, "w", encoding="utf-8") as f:
            f.write(sitemap)
        inject_home_data(data)
    return pages + series_pages + about_pages + changelog_pages, SITEMAP_PATH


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
            if s.get("kind") not in KINDS:
                sys.exit(f"错误：metadata.json 的 series.kind 非法："
                         f"{s.get('kind')!r}（只允许 {tuple(KIND_LABELS)} 或不填=手机）")
            series_info = {"name": str(s["name"]).strip(),
                           "desc": str(s.get("desc") or "")}
            if s.get("kind") and s.get("kind") != "phone":
                series_info["kind"] = s["kind"]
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
        if "tags" in e and e["tags"] is not None:
            t = e["tags"]
            if (not isinstance(t, list) or not 3 <= len(t) <= 5
                    or not all(isinstance(x, str) and x.strip() for x in t)
                    or len(set(t)) != len(t)):
                sys.exit(f"错误：metadata 第 {i + 1} 条 tags 必须是 3-5 个不重复的"
                         f"中文标签：{t!r}（不填则自动从标题/分类/季节派生）")
        for key in ("model", "gen"):
            if key in e and e[key] is not None:
                if not isinstance(e[key], str) or not e[key].strip():
                    sys.exit(f"错误：metadata 第 {i + 1} 条 {key} 必须是非空字符串")
        if "seed" in e and e["seed"] is not None:
            if (not isinstance(e["seed"], int)
                    or isinstance(e["seed"], bool) or e["seed"] <= 0):
                sys.exit(f"错误：metadata 第 {i + 1} 条 seed 必须是正整数")
        if e.get("kind") not in KINDS:
            sys.exit(f"错误：metadata 第 {i + 1} 条 kind 非法："
                     f"{e.get('kind')!r}（只允许 {tuple(KIND_LABELS)} 或不填=手机）")
        if "story" in e and e["story"] is not None:
            if not isinstance(e["story"], str) or not e["story"].strip():
                sys.exit(f"错误：metadata 第 {i + 1} 条 story 必须是非空字符串")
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
        if series_info.get("kind"):
            new_s["kind"] = series_info["kind"]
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
    # 先校验（含 kind 合法性）：校验不过直接退出，什么都不写。
    files, entries, sizes, series_info = validate_inputs(incoming, meta)
    backfill_dates(data)  # 老记录缺 date 的先补上，随本次 save_data 一起写回
    backfill_small_and_sizes(data)  # 老记录缺小图/文件大小的先补上
    backfill_model_gen(data)  # 老记录缺 model/gen/seed 的按已核实映射补上
    start = max_number(wallpapers) + 1
    new_batch = max((w.get("batch") or 0) for w in wallpapers) + 1
    series_id, new_series = resolve_series(data, series_info)
    today = today_str()

    plan = []
    for k, (path, e, (w, h)) in enumerate(zip(files, entries, sizes)):
        n = start + k
        wid = f"wp-{n:02d}"
        kind = e.get("kind") or "phone"
        # 文件名带关键词（图片搜索看文件名）：metadata 给 slug 就用 slug，否则编号
        slug = e.get("slug")
        if slug and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
            sys.exit(f"错误：slug 只能小写字母/数字/连字符：{slug}")
        base = slug or wid
        target_dir = os.path.join(SITE_ROOT, "images", kind)
        target = os.path.join(target_dir, f"{base}.webp")
        if os.path.exists(target):
            sys.exit(f"错误：目标文件已存在，不会覆盖：{target}")
        plan.append({
            "id": wid, "title": e["title"], "category": e["category"],
            "season": e.get("season"), "batch": new_batch,
            "series": series_id, "date": today,
            "kind": kind if kind != "phone" else None,
            "file": f"images/{kind}/{base}.webp", "base": base,
            "width": w, "height": h,
            "caption": e.get("caption") or "", "src": path, "target": target,
            "tags": (e.get("tags") or
                     derive_tags(e["title"], e["category"], e.get("season"))),
            "model": (e.get("model") or None),
            "gen": (e.get("gen") or None),
            "seed": e.get("seed"),
            "story": (e.get("story") or None),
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
        print("还将重建详情页、系列页、关于页、更新日志、feed 与 sitemap：")
        rebuild_pages(data, dry_run=True)
        return []

    if new_series is not None:
        data.setdefault("series", []).append(new_series)
    for p in plan:
        os.makedirs(os.path.dirname(p["target"]), exist_ok=True)
        if p["src"].lower().endswith(".webp"):
            # 已是 WebP：原样入库，避免重复转码损失画质。
            shutil.copyfile(p["src"], p["target"])
        else:
            with Image.open(p["src"]) as im:
                im.convert("RGB").save(p["target"], "WEBP", quality=WEBP_QUALITY)
        small_file, sw, sh, skb = make_small(p["target"], p["base"], p.get("kind"))
        rec = {k: p[k] for k in
               ("id", "title", "category", "season", "batch",
                "series", "date", "file", "width", "height",
                "caption", "tags")}
        for k in ("kind", "model", "gen", "seed", "story"):
            if p.get(k) is not None:
                rec[k] = p[k]
        rec["file_size_kb"] = round(os.path.getsize(p["target"]) / 1024)
        rec["small_file"], rec["small_width"] = small_file, sw
        rec["small_height"], rec["small_file_size_kb"] = sh, skb
        wallpapers.append(rec)
    wallpapers.sort(key=lambda w: int(w["id"].split("-")[1]))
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
        filled_tags = backfill_tags(data)
        if filled_tags and not args.dry_run:
            save_data(data)
            print(f"已给 {filled_tags} 条老记录补 tags 并写回 wallpapers.json。")
        filled_small = backfill_small_and_sizes(data)
        if filled_small and not args.dry_run:
            save_data(data)
            print(f"已给 {filled_small} 条老记录补小图/文件大小并写回 wallpapers.json。")
        filled_model = backfill_model_gen(data)
        if filled_model and not args.dry_run:
            save_data(data)
            print(f"已给老记录补 {filled_model} 个生成模型字段并写回 wallpapers.json。")
        pages, sm = rebuild_pages(data, dry_run=args.dry_run)
        print(f"页面 {len(pages)} 个（含系列页、关于页与更新日志页）+ feed.xml + sitemap 已{'（dry-run，未写盘）' if args.dry_run else ''}生成。")
        return
    if not args.incoming:
        ap.error("需要 incoming 目录，或用 --rebuild 只重建页面")
    meta = args.meta or os.path.join(args.incoming, "metadata.json")
    if not os.path.exists(meta):
        sys.exit(f"错误：metadata.json 不存在：{meta}")
    add_batch(args.incoming, meta, dry_run=args.dry_run)


if __name__ == "__main__":
    main()

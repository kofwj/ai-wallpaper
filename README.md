# AI 壁纸库

持续更新的 AI 壁纸库（每周上新），第一辑是极简东方水墨山水，纯静态站。

定位：站点叫“AI 壁纸库”，“山水之间”只是第一辑的名字，不再是站名。
以后每批新图都可以是一个新系列（四季、星空、城市……），首页按系列筛选。

## 文件
- index.html — 画廊首页（设备筛选 手机/桌面 + 分类筛选 + 系列筛选 / 本周上新横幅 / 系列合集卡 / 搜索 + 随机一张 + 今日壁纸 / 大图预览 / 下载），数据来自 wallpapers.json；`?kind=desktop` 可直达桌面壁纸
- wallpapers.json — 全部数据：site（站名、域名）、series（系列列表）、wallpapers、extras
- images/phone/wp-01.webp … — 手机壁纸；images/desktop/wp-NN.webp — 桌面壁纸（横版 4K，kind="desktop" 的图入库到这里）
- images/phone/extra-*.webp — 4 张测试图
- pages/wp-NN.html — 每张壁纸的独立介绍页（由脚本生成，别手改；含省流量版下载、信息表（含生成模型/生成参数）、复制链接、收藏按钮、面包屑 JSON-LD；有 story 的图在图下方另有“一图一故事”区块）
- pages/series-s01.html、pages/series-s02.html — 系列合集页（由脚本生成，别手改；封面取系列最新一张，列出该系列全部图；含 CollectionPage JSON-LD；有 story 的图在网格上方有“辑首故事”区）
- pages/guide.html — “怎么把壁纸设到手机和电脑上”教程页（手写静态页，iPhone/安卓/电脑桌面三路步骤；进 sitemap）
- pages/about.html — 关于本站（由脚本生成，别手改；张数/系列数/最近更新日期与系列列表全部从 JSON 现算）
- pages/changelog.html — 更新日志（由脚本生成，别手改；按批次倒序，每批一行：日期、系列、张数与全部标题链接；进 sitemap）
- feed.xml — RSS 2.0 订阅源（由脚本生成，别手改；全部壁纸 item，enclosure 为原图；不进 sitemap；首页有 autodiscovery 链接）
- manifest.webmanifest / icon-192.png / icon-512.png — PWA 清单与图标（icon 由 apple-touch-icon.png 经 PIL Lanczos 缩放生成；各页 <head> 均含 theme-color 与 manifest 引用；无 service worker）
- favicon.svg — 站标：朱红圆角底 + 白色山形线条；apple-touch-icon.png — 同款 180×180（PIL 纯图形绘制）；各页 <head> 均引用
- 404.html — 自定义 404 页（站根目录；Cloudflare Pages 有它才会返回真 404，否则打错地址会回首页 200；不进 sitemap）
- _headers — Cloudflare Pages 头配置：图片长缓存、wallpapers.json 不缓存、安全头（手动维护）
- images/phone/small/wp-NN.webp — 手机图 1080 宽省流量版；images/desktop/small/wp-NN.webp — 桌面图 1920 宽省流量版（16:9 即 1920×1080）（均由脚本生成，别手改；原图宽 ≤ 目标宽时小图即原图，不放大）
- sitemap.xml — 首页 + 系列页 + 全部详情页 + 教程页 + 关于页 + 更新日志（由脚本生成；404 不进 sitemap）
- tools/add-batch.py — 一键更新脚本（见下）

## 系列结构
- wallpapers.json 顶层 `series` 数组，每条 `{"id": "s01", "name": "山水之间", "desc": "..."}`。
- 每张壁纸带 `series` 字段（如 `"series": "s01"`），指向所属系列。
- 首页的系列筛选按钮从 `series` 数组读，不写死。
- 设备类型用可选 `kind` 字段：不填 = 手机壁纸，`"kind": "desktop"` = 桌面壁纸
  （横版 4K）。series 记录和每张壁纸记录都可以带；现有手机记录不带此字段。
  首页“设备”筛选（全部/手机/桌面）按壁纸的 kind 过滤，卡片比例手机 9/16、
  桌面 16/9；最新系列是桌面系列时“本周上新”横幅自动变宽幅。

## 更新流程（新图到了之后）
1. 新图 PNG 原图放进一个目录（如 `incoming/`），再放一个 `metadata.json`，两种写法：
   - 沿用上一批的系列（数组）：
     ```json
     [{"title": "春雨江南烟柳", "category": "山水", "season": "春", "caption": "一句诗意文案"}]
     ```
   - 新建一个系列（对象；name 已存在时复用该系列，不重复建）：
     ```json
     {"series": {"name": "四季", "desc": "春夏秋冬四季水墨，一辑 19 张"},
      "items": [{"title": "春雨江南烟柳", "category": "山水", "season": "春", "caption": "一句诗意文案"}]}
     ```
   category 只能是 山水/花木/水景/夜色；season 是 春/夏/秋/冬 或 null；
   items 顺序按文件名字母序。
   桌面壁纸（横版 4K，如第五辑「江山长卷」）：series 和每个 item 都加
   `"kind": "desktop"`（只允许 "desktop" 或不填=手机，写别的值脚本报错
   不写盘）：
     {"series": {"name": "江山长卷", "desc": "宽幅水墨长卷，桌面 4K，一辑 20 张",
                 "kind": "desktop"},
      "items": [{"title": "江山烟雨", "category": "山水", "season": null,
                 "caption": "江山如画，烟雨朦胧。", "kind": "desktop"}]}
   桌面图入库到 images/desktop/，省流量版 1920 宽放 images/desktop/small/；
   详情页标题/文案自动切“桌面壁纸”，系列页网格卡自动 16/9。
   每条还可加可选 `"model"` / `"gen"` / `"seed"`（生成模型、生成参数、
   正整数种子；有则必须非空字符串/正整数，否则报错；不填不写进记录）。
   每条还可加可选 "story"（一图一故事：非空字符串，不填就没有；
   有 story 的图详情页在图下方显示“一图一故事”区块，系列页在网格
   上方显示“辑首故事”区；--rebuild 只保留已有 story，不补不覆盖；
   故事不写进 JSON-LD、sitemap、feed）。目前只有 wp-01（晨雾青山
   孤松）与 wp-21（春日樱花小径）有 story，其余 38 张不加，不要给
   别的图编故事。
   已入库的生成模型映射（已核实）：wp-01～20 为“内置生图工具”/
   “内置工具直接生成”（sidecar 里无模型名，不编）；wp-21～40 为
   "Stable Diffusion XL + Real-ESRGAN" / "SDXL 768×1664（30步，
   guidance 7.0）→ Real-ESRGAN ×4 超分至 1440×3120"；wp-22～40
   种子 1002～1020，wp-21 试跑未记种子。`--rebuild` 会按此映射补全
   缺失字段，已有值的不覆盖。
2. 先 dry-run 检查：`python3 tools/add-batch.py incoming/ --dry-run`
   （会显示将建/复用的系列、编号、标题）
3. 没问题就正式入库：`python3 tools/add-batch.py incoming/`
   脚本会自动：转 WebP（quality=80）→ 每张另出省流量版（手机 1080 宽
   images/phone/small/、桌面 1920 宽 images/desktop/small/，quality=78；
   原图宽 ≤ 目标宽时小图即原图，不放大）
   → 按现有最大编号继续排号 → 追加
   wallpapers.json（含原图/小图文件大小，KB = round(字节数/1024)）
   → 重建全部详情页、系列页和 sitemap。
4. 只改了文案、想重建页面时：`python3 tools/add-batch.py --rebuild`
   （会补齐缺失的小图/文件大小/tags/date/model/gen/seed 字段，再重建全部页面和 sitemap）
5. git push，Cloudflare Pages 自动部署。

## 首页功能（方向 6–8，全部由 wallpapers.json 驱动，不写死）

- 设备筛选：工具栏“设备”一组 pill（全部/手机/桌面），与分类/系列/标签/
  搜索/收藏叠加；状态同步 URL（`?kind=desktop` 可分享直达）。
- 本周上新横幅：取 date 最大的系列（如 s02「四季」），展示“本周上新 ·
  系列名 + 张数 + 更新日期”+ 系列简介 + 该系列最新一张作封面 +
  “查看××系列”按钮（跳 `?series=xx`）。新批次入库后横幅自动变成最新一批。
- 今日壁纸：横幅内一行“今日壁纸：标题”，点开进详情页；按当天日期
  `YYYYMMDD % 总数` 轮换，每天固定一张，不用随机数。
- 系列合集区：首页筛选区下方，每个系列一张封面卡（封面取系列最新一张 +
  系列名 + 张数 + 最近更新日期），点进 `pages/series-xx.html` 合集页；
  合集页本身也进 sitemap（lastmod = 该系列最新 date）。
- 搜索框：对标题 + 标签 + 分类做前端过滤，与分类/系列/标签筛选叠加；
  搜索词不同步 URL（只同步 tag/category/series），无结果时给热门词
  山水 / 红枫 / 夜色。
- 随机一张：筛选行右侧朱红描边按钮，从当前过滤后的列表随机挑一张开灯箱；
  过滤后为空时从全部里随机。404 页的“随机一张”链 `/?random=1`，进来就随机开一张。
- 本地收藏：卡片右上角星标与详情页“收藏这张”按钮，点按切换，存在浏览器
  localStorage（键 `ai-wallpaper-favs`，只存 id 数组）；工具栏“我的收藏”
  pill 带数量，可与分类/系列/标签/搜索叠加筛选；空收藏时提示点星标试试。
  旁边注明“只保存在这台设备上”，不做跨设备同步的承诺。
- 下载分层：详情页“下载原图（宽×高）”主按钮 + 下方“省流量版 宽×高 ·
  KB”链接（`ai-wallpaper-wp-NN-small.webp`）；灯箱里同样两个链接。

## 站名想改成别的？
只改 `wallpapers.json` 里 `site.name` 一处，再跑一次
`python3 tools/add-batch.py --rebuild`（详情页的标题和页脚跟着变），
首页标题和副标题由 JS 从 JSON 读，也会跟着变。首页 HTML 里的静态
标题文案（`AI 壁纸库`）只是无 JS 时的兜底，顺手改掉即可。

## 部署到 Cloudflare Pages（推荐，跟 freeapi 一样）
方式 A — Git 连仓库（推荐，后续更新推代码就自动部署）：
1. GitHub 新建公开仓库，如 kofwj/ai-wallpaper，把本文件夹全部文件推上去
2. Cloudflare 面板 → Workers & Pages → Create → Pages → Connect to Git
3. 选这个仓库，Framework preset 选 None / Static，Build command 留空，Output directory 留空（根目录就是 index.html）
4. 部署后绑自定义域名，如 images.anemy.org（已绑）

方式 B — 直接上传（最快，不用建仓库）：
1. Cloudflare 面板 → Workers & Pages → Create → Pages → Upload assets
2. 把本文件夹（或下面的 zip）拖进去，起个项目名就部署
3. 之后更新要重新上传整个文件夹

## 本地预览
python3 -m http.server --directory .
（新首页用 fetch 读 wallpapers.json，直接双击 file:// 打不开。）
- 打包前必跑自检: python3 tools/check-site.py（分类按钮/页脚一致/内部词/计数/文件存在，不过不打包）

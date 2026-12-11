# AI 壁纸库

持续更新的 AI 壁纸库（每周上新），第一辑是极简东方水墨山水，纯静态站。

定位：站点叫“AI 壁纸库”，“山水之间”只是第一辑的名字，不再是站名。
以后每批新图都可以是一个新系列（四季、星空、城市……），首页按系列筛选。

## 文件
- index.html — 画廊首页（分类筛选 + 系列筛选 / 大图预览 / 下载），数据来自 wallpapers.json
- wallpapers.json — 全部数据：site（站名、域名）、series（系列列表）、wallpapers、extras
- images/phone/wp-01.webp … — 手机壁纸（以后桌面版放 images/desktop/）
- images/phone/extra-*.webp — 4 张测试图
- pages/wp-NN.html — 每张壁纸的独立介绍页（由脚本生成，别手改）
- sitemap.xml — 首页 + 全部详情页（由脚本生成）
- tools/add-batch.py — 一键更新脚本（见下）

## 系列结构
- wallpapers.json 顶层 `series` 数组，每条 `{"id": "s01", "name": "山水之间", "desc": "..."}`。
- 每张壁纸带 `series` 字段（如 `"series": "s01"`），指向所属系列。
- 首页的系列筛选按钮从 `series` 数组读，不写死。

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
2. 先 dry-run 检查：`python3 tools/add-batch.py incoming/ --dry-run`
   （会显示将建/复用的系列、编号、标题）
3. 没问题就正式入库：`python3 tools/add-batch.py incoming/`
   脚本会自动：转 WebP（quality=80）→ 按现有最大编号继续排号 → 追加 wallpapers.json
   （batch +1，series 指向新系列或上一批的系列）→ 重建全部详情页和 sitemap。
4. 只改了文案、想重建页面时：`python3 tools/add-batch.py --rebuild`
5. git push，Cloudflare Pages 自动部署。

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

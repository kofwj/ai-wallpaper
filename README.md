# 山水之间 · AI 壁纸

极简东方水墨山水手机壁纸（AI 生成）+ 4 张测试图，纯静态站。

## 文件
- index.html — 画廊首页（筛选 / 大图预览 / 下载），数据来自 wallpapers.json
- wallpapers.json — 全部壁纸数据（标题、分类、季节、文案、尺寸、文件路径）
- images/phone/wp-01.webp … — 手机壁纸（以后桌面版放 images/desktop/）
- images/phone/extra-*.webp — 4 张测试图
- pages/wp-NN.html — 每张壁纸的独立介绍页（由脚本生成，别手改）
- sitemap.xml — 首页 + 全部详情页（由脚本生成）
- tools/add-batch.py — 一键更新脚本（见下）

## 更新流程（新图到了之后）
1. 新图 PNG 原图放进一个目录（如 `incoming/`），再放一个 `metadata.json`，
   内容是数组，每项对应一张图（顺序按文件名字母序）：
   ```json
   [{"title": "春雨江南烟柳", "category": "山水", "season": "春", "caption": "一句诗意文案"}]
   ```
   category 只能是 山水/花木/水景/夜色；season 是 春/夏/秋/冬 或 null。
2. 先 dry-run 检查：`python3 tools/add-batch.py incoming/ --dry-run`
3. 没问题就正式入库：`python3 tools/add-batch.py incoming/`
   脚本会自动：转 WebP（quality=80）→ 按现有最大编号继续排号 → 追加 wallpapers.json
   → 重建全部详情页和 sitemap。
4. 只改了文案、想重建页面时：`python3 tools/add-batch.py --rebuild`
5. git push，Cloudflare Pages 自动部署。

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

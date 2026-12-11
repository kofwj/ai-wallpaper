# 山水之间 · AI 壁纸

20 张极简东方水墨山水手机壁纸（AI 生成）+ 4 张测试图，纯静态站。

## 文件
- index.html — 画廊首页（筛选 / 大图预览 / 下载）
- images/wp-01.webp … wp-20.webp — 20 张壁纸
- images/extra-*.webp — 4 张测试图

## 部署到 Cloudflare Pages（推荐，跟 freeapi 一样）
方式 A — Git 连仓库（推荐，后续更新推代码就自动部署）：
1. GitHub 新建公开仓库，如 kofwj/ai-wallpaper，把本文件夹全部文件推上去
2. Cloudflare 面板 → Workers & Pages → Create → Pages → Connect to Git
3. 选这个仓库，Framework preset 选 None / Static，Build command 留空，Output directory 留空（根目录就是 index.html）
4. 部署后绑自定义域名，如 bizhi.anemy.org

方式 B — 直接上传（最快，不用建仓库）：
1. Cloudflare 面板 → Workers & Pages → Create → Pages → Upload assets
2. 把本文件夹（或下面的 zip）拖进去，起个项目名就部署
3. 之后更新要重新上传整个文件夹

## 本地预览
python3 -m http.server --directory .

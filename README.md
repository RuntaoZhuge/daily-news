# Daily Briefing · 每日简报

每天 07:30（澳大利亚墨尔本时间）自动生成的中文新闻简报，覆盖：

1. 世界主要事件
2. 中国政治（含「政策信号解读」）
3. 澳洲新闻
4. 墨尔本新闻
5. 科技与 AI
6. 世界经济

**在线地址：<https://news.maxzhuge.com/>**

（备用：<https://runtaozhuge.github.io/daily-news/>，会 301 跳转到自定义域名）

## 结构

```
.
├── CNAME                     # 自定义域名 news.maxzhuge.com
├── index.html                # 首页（自动生成，展示最新一期）
├── archive.html              # 归档（自动生成）
├── feed.json                 # 结构化数据（自动生成）
├── build.py                  # 构建脚本，重建上面三个文件并注入样式
├── assets/site.css           # 首页与归档页样式
├── assets/issue.css          # 每期简报的统一样式（自动注入）
├── assets/issue-template.html# 新增一期时使用的模板
├── DAILY.md                  # 每日自动任务的编辑手册
├── YYYY-MM-DD.html           # 每期简报，自包含单文件
└── .nojekyll                 # 关闭 GitHub Pages 的 Jekyll 处理
```

每期简报是**自包含 HTML**（CSS 内联、无外部依赖），可以单独下载、离线打开或打印。首页、归档页与 `feed.json` 由 `build.py` 扫描日期文件自动生成。

`build.py` 还会把 `assets/issue.css` 注入每一期的 `<style>` 块，所以**改一次样式，全站所有期号一起更新**。

## 每日自动更新

已配置每天 **07:30（Australia/Melbourne）** 的定时任务：

1. 按 `DAILY.md` 检索过去 24 小时的真实新闻；
2. 用 `assets/issue-template.html` 生成当天一期；
3. 运行 `python3 build.py` 重建首页、归档与订阅源；
4. `git commit` 并 `git push`，GitHub Pages 自动上线。

失败时不会提交或推送，原因记录在 `logs/YYYY-MM-DD.md`。

## 新增一期

```bash
# 1. 复制模板，命名为 YYYY-MM-DD.html
cp assets/issue-template.html 2026-11-25.html

# 2. 替换所有 {{...}} 占位符，并在 <head> 中填好：
#    <meta name="dn:date"    content="2026-11-25">
#    <meta name="dn:issue"   content="15">
#    <meta name="dn:summary" content="一句话导读">

# 3. 重建首页 / 归档 / feed，并同步样式
python3 build.py

# 4. 发布
git add 2026-11-25.html index.html archive.html feed.json
git commit -m "daily: 2026-11-25"
git push
```

`build.py` 会读取每期页面的 `<h1>`、`class="focus"` 列表和 `dn:*` 元数据，因此新增一期不需要改任何模板。

## 本地预览

```bash
python3 -m http.server 8000
# 打开 http://localhost:8000
```

## 设计说明

视觉采用现代杂志风：暖纸色背景、宋体大标题、深色焦点卡片、细分隔线与胶囊标签；支持深色模式（跟随系统）与打印样式。经济板块以美股为主，内置指数、七巨头 + IBM 与市值增量图表，由 `build.py` 从 `data-*` 属性自动生成。所有样式集中在 `assets/site.css` 与 `assets/issue.css` 两个文件里。

## 说明

内容基于公开报道整理，每条附原始来源链接；标注「传闻 / 未官宣」「待确认」的信息未经官方确认。中国政治板块的「政策信号解读」为分析判断，不代表官方立场。仅供信息参考，不构成投资建议。

# 每日简报 · 自动化编辑手册

本文件是每天 07:30（Australia/Melbourne）自动任务的执行说明。人工补一期时也按同样流程。

工作目录：`/Users/maxzhuge/Documents/general/daily-news`

## 目标

每天产出一期**真实、可核查、有信息增量**的中文简报，并发布到 <https://news.maxzhuge.com/>。

固定六个板块：

1. 世界主要事件
2. 中国政治（含「政策信号解读」）
3. 澳洲新闻
4. 墨尔本新闻
5. 科技与 AI
6. 世界经济

## 硬性规则

- **不得编造**新闻、数字、引述、机构表态或链接。每条都必须能追溯到检索到的公开报道。
- 优先使用通讯社（Reuters、AP、AFP、新华社、ABC、BBC 等）与官方发布；中文媒体转述需能对应到原始来源。
- 每条至少 1 个、重要条目 2—3 个来源链接。链接必须是实际检索到的 URL，不得拼凑。
- 单一来源、尚未官宣的消息标 `待确认`；只有传闻/社交媒体说法标 `传闻`；官方或主流通讯社确认的标 `已确认`。
- 事实与分析分开写：先写事实，再写一句分析判断，不把评论写成事实。
- 不重复昨天已作为「焦点」的新闻；延续性事件只写**今日新增**。
- 简体中文，中性、克制，不使用「震惊」「炸裂」等标题党词汇。
- 不构成投资建议；涉及市场内容只描述数据与共识判断。
- 不要修改 `build.py`、`assets/site.css`、`assets/issue.css`，除非任务明确要求改版。

## 时间与期号

```bash
cd /Users/maxzhuge/Documents/general/daily-news
TZ=Australia/Melbourne date +%F          # 今天日期
python3 -c "import json;print(json.load(open('feed.json'))[0]['issue'])"  # 最新期号
```

- 新期号 = 最新期号 + 1。
- 文件名必须是 `YYYY-MM-DD.html`（墨尔本日期）。
- 覆盖时间：前一天 07:30 至当天 07:30（墨尔本时间）；周一刊可覆盖周末。
- 若目标文件已存在，**停止**，不要覆盖，写一条说明到 `logs/YYYY-MM-DD.md`。

## 检索清单

每期至少完成以下检索（可合并查询，但要覆盖六个板块）：

- 世界：`world news today`、Reuters/AP/ABC world、联合国/主要冲突进展
- 中国：`中国 外交部 今日`、新华社/人民网/央视、国务院与部委发布
- 澳洲：ABC News Australia、联邦政治、RBA、ASX
- 墨尔本：The Age、ABC Melbourne、维州政府/警方/天气（BOM）
- 科技：Nvidia/OpenAI/Anthropic/芯片出口管制/AI 监管
- 经济：美股、ASX 200、黄金、原油、比特币、美债收益率、澳元

> 若当天某板块确实没有足够重要的新进展，可只写 2 条；不要用旧闻凑数。

## 写作规格

- 焦点：3 条，每条 60—110 字，必须包含「发生了什么 + 为什么重要」。
- 每板块：3—4 条（墨尔本可 3 条）；每条标题 15—30 字，正文 80—180 字。
- 标题用一句话说清事实，句末用中文句号；正文第一句补充关键细节。
- 澳洲/墨尔本板块尽量带本地影响（利率、房价、交通、天气、州选、治安）。
- 经济板块必须有一张市场表（ASX 200、美股、黄金、原油、比特币、澳元、国债中选 3—8 行）。
- 「今日关注」列 4 条未来 1—7 天的可验证事件（数据发布、听证、投票、谈判）。

## 图表（经济板块）

经济板块**以美股为主**，ASX 只作参照。建议放 3 个图表，至少 1 个：

1. **美股主要指数**（`bars`）：标普 500、纳斯达克、道琼斯、费城半导体。
2. **七巨头 + IBM 单日涨跌**（`bars`）：英伟达、特斯拉、Meta、Alphabet、亚马逊、苹果、微软，再加上 IBM，按涨跌幅从高到低排序。
3. **标普 500 单日市值增量构成**（`stack`），或用上涨/下跌家数做市场宽度。

直接写 `div`，`build.py` 会渲染成图表：

```html
<div class="chart" data-chart="bars" data-title="美股主要指数"
     data-sub="11 月 23 日美股交易日"
     data-values="费城半导体|14.0|纳斯达克|6.5|标普 500|4.7|道琼斯|3.0"
     data-note="数据：ABC News 市场直播。"></div>

<div class="chart" data-chart="bars" data-title="七巨头 + IBM 单日涨跌"
     data-sub="11 月 23 日美股交易日 · 按涨跌幅排序"
     data-values="英伟达|31.48|特斯拉|11.46|Meta|6.55|Alphabet|6.13|IBM|3.81|亚马逊|3.47|苹果|1.90|微软|1.65"
     data-decimals="2" data-highlight="IBM"
     data-note="数据：CNBC（七巨头）、MarketWatch（IBM）。"></div>

<div class="chart" data-chart="stack" data-title="标普 500 单日市值增量构成"
     data-sub="约 3 万亿美元" data-unit=" 万亿美元"
     data-values="英伟达|1.0|其余成分股|2.0"
     data-note="数据：ABC News。其余为两者之差，属推算。"></div>
```

规则：

- `data-values` 用 `|` 分隔，必须是 `名称|数字` 成对出现；不要写 `%` 号。
- 两个 `bars` 图表放进 `<div class="chart-grid">` 内并排；`stack` 图表放在网格外，占满整行。
- `data-chart="stack"` 时，标签含「涨/上升」自动绿色、含「跌/下降」自动红色，其余灰色。
- **IBM 是固定项**（用户长期持有）：按当天真实涨跌幅参与排序，并用 `data-highlight="IBM"` 高亮；标题必须写「七巨头 + IBM」，不要把 IBM 说成七巨头成员。
- 图表数字必须与正文、市场表完全一致，不能为了好看单独编造数据。
- **市场表也把美股指数放在最前**（标普、纳指、道指、费半、英伟达），ASX 200 放在其后。
- 当天没有可靠数据时，可以删掉图表，但市场表仍需保留。

## 生成文件

1. 复制 `assets/issue-template.html` 为 `YYYY-MM-DD.html`。
2. 替换所有 `{{...}}` 占位符；删除不再使用的示例 `<li>`。
3. `<style>` 保持原样（`build.py` 会把 `assets/issue.css` 注入）。
4. 填好三行元数据：

```html
<meta name="dn:date" content="YYYY-MM-DD">
<meta name="dn:issue" content="N">
<meta name="dn:summary" content="一句话导读，60—90 字">
```

5. 正文结构不要改：`header.top` → `.focus` → 六个 `section.card.s1…s6` → `.watch` → `footer`。

## 构建与自检

```bash
python3 build.py
```

自检清单：

- [ ] `index.html` 最新一期日期、期号、三条焦点正确
- [ ] `archive.html` 出现新日期，月份分组正确
- [ ] `feed.json` 第一条是新日期，`issue` 连续
- [ ] 页面没有出现 `{{` 残留
- [ ] 所有 `<a href>` 都是 `http(s)://` 或相对路径，无空链接
- [ ] 六个板块齐全，经济表格数字与正文一致
- [ ] 经济板块至少有 1 张图表，且图表数字与表格一致
- [ ] 没有把昨天焦点原样搬过来

可用下面的命令做快速检查：

```bash
grep -n '{{' YYYY-MM-DD.html || echo "no placeholders"
python3 - <<'EOF'
import json
f=json.load(open('feed.json'))
print(f[0]['date'], f[0]['issue'], f[0]['url'])
print('issues:', len(f))
EOF
```

## 发布

```bash
git add YYYY-MM-DD.html index.html archive.html feed.json
git commit -m "daily: YYYY-MM-DD"
git push origin HEAD
```

- 只提交这四个文件；不要顺手提交无关改动。
- 若 `git push` 因远端更新失败：`git pull --rebase` 后重试一次。
- 发布后用 `git log --oneline -1` 确认提交存在。

## 失败处理

出现以下情况时，**不要提交、不要推送**：

- 网络检索失败，或无法找到足够可信的来源
- 某板块只能靠猜测/旧闻填充
- `python3 build.py` 报错
- 页面仍有 `{{` 占位符
- 目标日期文件已存在

改为写 `logs/YYYY-MM-DD.md`，记录：失败原因、已完成的检索、需要人工处理的事项。

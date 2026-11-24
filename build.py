#!/usr/bin/env python3
"""Rebuild index.html, archive.html and feed.json from the daily issue files.

Usage:  python3 build.py
Each issue is a self-contained HTML file named YYYY-MM-DD.html in this folder.
The shared issue stylesheet lives in assets/issue.css and is inlined into every
issue, so one edit restyles the whole archive. No third-party dependencies.
"""

import html
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
ISSUE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})\.html$")
STYLE_RE = re.compile(r"<style>.*?</style>", re.S)
BODY_RE = re.compile(r"<body>(.*?)</body>", re.S)
CHART_RE = re.compile(r'(<div class="chart"[^>]*>)(.*?)(</div>)', re.S)

WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

FAVICON = (
    "data:image/svg+xml,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
    "%3Crect width='64' height='64' rx='14' fill='%2317140f'/%3E"
    "%3Ctext x='32' y='44' font-family='Georgia,serif' font-size='34' "
    "fill='%23faf7f1' text-anchor='middle'%3ED%3C/text%3E%3C/svg%3E"
)


def strip_tags(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def read_issue(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    d = date.fromisoformat(path.stem)

    def meta(name: str) -> str:
        m = re.search(
            r'<meta\s+name="dn:%s"\s+content="([^"]*)"' % name, text, re.I
        )
        return html.unescape(m.group(1)).strip() if m else ""

    title_m = re.search(r"<h1>(.*?)</h1>", text, re.S)
    title = strip_tags(title_m.group(1)) if title_m else "每日简报"

    focus: list[str] = []
    block = re.search(r'class="focus".*?<ol>(.*?)</ol>', text, re.S)
    if block:
        focus = [strip_tags(x) for x in re.findall(r"<li>(.*?)</li>", block.group(1), re.S)]

    body = BODY_RE.search(text)
    body_text = strip_tags(body.group(1)) if body else strip_tags(text)
    minutes = max(1, round(len(body_text) / 450))

    return {
        "date": d.isoformat(),
        "issue": meta("issue"),
        "summary": meta("summary"),
        "title": title,
        "focus": focus,
        "file": path.name,
        "minutes": minutes,
        "weekday": WEEKDAYS[d.weekday()],
    }


def load_issues() -> list[dict]:
    issues = []
    for p in ROOT.iterdir():
        if p.is_file() and ISSUE_RE.match(p.name):
            issues.append(read_issue(p))
    issues.sort(key=lambda i: i["date"], reverse=True)
    return issues


def _chart_pairs(raw: str) -> list[tuple[str, float]]:
    """Parse chart data: 'Label|1.8|Label|-0.7'."""
    parts = [x.strip() for x in html.unescape(raw).split("|")]
    pairs: list[tuple[str, float]] = []
    for i in range(0, len(parts) - 1, 2):
        label = parts[i]
        try:
            value = float(parts[i + 1])
        except ValueError:
            continue
        if label:
            pairs.append((label, value))
    return pairs


def _fmt_value(value: float, unit: str, decimals: int = 1, signed: bool = True) -> str:
    sign = "+" if signed and value > 0 else ""
    text = f"{sign}{value:.{decimals}f}"
    return text + unit


def _stack_class(label: str, index: int = 0) -> str:
    if any(k in label for k in ("涨", "上升", "增加", "流入")):
        return "up"
    if any(k in label for k in ("跌", "下降", "减少", "流出")):
        return "down"
    if any(k in label for k in ("平", "不变", "持平")):
        return "flat"
    # 非涨跌语义的构成图：按顺序分配强调色，避免全部灰色
    return ("accent", "green", "blue", "violet")[index % 4]


def render_chart(attrs: dict[str, str]) -> str:
    """Render a compact HTML/CSS chart from data-* attributes.

    Supported kinds:
      bars  — diverging horizontal bars for percentage changes
      stack — one stacked proportion bar with a legend
    """
    kind = attrs.get("chart", "")
    title = html.escape(attrs.get("title", "").strip())
    sub = html.escape(attrs.get("sub", "").strip())
    note = html.escape(attrs.get("note", "").strip())
    highlight = attrs.get("highlight", "").strip()
    pairs = _chart_pairs(attrs.get("values", ""))
    if not title or not pairs:
        return ""

    sub_html = f'<span class="chart-sub">{sub}</span>' if sub else ""
    note_html = f'<p class="chart-note">{note}</p>' if note else ""

    if kind == "bars":
        unit = html.escape(attrs.get("unit", "%"))
        try:
            decimals = max(0, min(2, int(attrs.get("decimals", "1"))))
        except ValueError:
            decimals = 1
        values = [v for _, v in pairs]
        max_pos = max([v for v in values if v > 0], default=0.0)
        max_neg = abs(min([v for v in values if v < 0], default=0.0))

        if max_pos and max_neg:
            # 给负值留出空间，但不要把正值挤到右半边
            zero = max(10.0, min(45.0, max_neg / (max_pos + max_neg) * 100.0 + 5.0))
        elif max_neg:
            zero = 100.0
        else:
            zero = 0.0

        scale = float("inf")
        if max_pos:
            scale = min(scale, (100.0 - zero - 2.0) / max_pos)
        if max_neg:
            scale = min(scale, (zero - 2.0) / max_neg)
        if scale == float("inf"):
            scale = 0.0

        rows = []
        for label, value in pairs:
            width = abs(value) * scale
            if value < 0:
                left = zero - width
                cls = "neg"
            else:
                left = zero
                cls = "pos"
            hl = " highlight" if highlight and label == highlight else ""
            rows.append(
                f'          <li class="bar-row{hl}">'
                f'<span class="bar-label{hl}">{html.escape(label)}</span>'
                f'<span class="bar-track" style="--zero:{zero:.1f}%">'
                f'<span class="bar-fill {cls}{hl}" style="left:{left:.2f}%;width:{width:.2f}%"></span>'
                f"</span>"
                f'<span class="bar-value {cls}{hl}">{_fmt_value(value, unit, decimals)}</span>'
                f"</li>"
            )
        body = (
            f'        <ul class="bars">\n' + "\n".join(rows) + "\n        </ul>"
        )
    elif kind == "stack":
        unit = html.escape(attrs.get("unit", ""))
        total = sum(abs(v) for _, v in pairs) or 1.0
        segs = []
        legend = []
        for index, (label, value) in enumerate(pairs):
            pct = abs(value) / total * 100
            cls = _stack_class(label, index)
            segs.append(
                f'<span class="stack-seg {cls}" style="width:{pct:.2f}%" '
                f'title="{html.escape(label)} {_fmt_value(value, unit, 0, signed=False)}"></span>'
            )
            legend.append(
                f'<span class="stack-key"><i class="dot {cls}"></i>{html.escape(label)} '
                f"<b>{_fmt_value(value, unit, 0, signed=False)}</b>"
                f'<span class="stack-pct">{pct:.0f}%</span></span>'
            )
        body = (
            '        <span class="stack-track">'
            + "".join(segs)
            + "</span>\n"
            + '        <p class="stack-legend">'
            + "".join(legend)
            + "</p>"
        )
    else:
        return ""

    aria = title + (f"，{sub}" if sub else "")
    return (
        f'<figure class="chart-figure" role="img" aria-label="{aria}">\n'
        f'  <figcaption><span class="chart-title">{title}</span>{sub_html}</figcaption>\n'
        f"{body}\n"
        f"{'  ' + note_html + chr(10) if note_html else ''}"
        f"</figure>"
    )


def inject_charts(text: str) -> tuple[str, int]:
    """Replace the inside of every <div class="chart" data-...> with rendered HTML."""
    count = 0

    def repl(m: re.Match) -> str:
        nonlocal count
        attrs = dict(re.findall(r'data-([\w-]+)="([^"]*)"', m.group(1)))
        block = render_chart(attrs)
        if not block:
            return m.group(0)
        count += 1
        return m.group(1) + "\n" + block + "\n" + m.group(3)

    return CHART_RE.sub(repl, text), count


def sync_issues() -> tuple[int, int]:
    """Inline assets/issue.css and rendered charts into every issue file."""
    css = (ROOT / "assets" / "issue.css").read_text(encoding="utf-8").strip()
    changed = 0
    charts = 0
    for p in sorted(ROOT.iterdir()):
        if not (p.is_file() and ISSUE_RE.match(p.name)):
            continue
        text = p.read_text(encoding="utf-8")
        new = text
        if STYLE_RE.search(new):
            new = STYLE_RE.sub(lambda _: "<style>\n%s\n</style>" % css, new, count=1)
        new, n = inject_charts(new)
        charts += n
        if new != text:
            p.write_text(new, encoding="utf-8")
            changed += 1
    return changed, charts


def human_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.year} 年 {d.month} 月 {d.day} 日 · {WEEKDAYS[d.weekday()]}"


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def truncate(s: str, n: int) -> str:
    return esc(s[:n]) + ("…" if len(s) > n else "")


HEAD = """<!DOCTYPE html>
<html lang="zh-Hans">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="{theme}">
<link rel="icon" href="{favicon}">
<link rel="stylesheet" href="assets/site.css">
</head>
<body>
<div class="wrap">
"""


def render_index(issues: list[dict]) -> str:
    latest = issues[0]
    cards = []
    for it in issues[1:7]:
        first = it["focus"][0] if it["focus"] else it["summary"]
        cards.append(
            f"""      <a class="card" href="./{esc(it['file'])}">
        <span class="card-no">No.{esc(it['issue'])}</span>
        <div class="card-date">{it['date']}<span class="wd">{it['weekday']}</span></div>
        <div class="card-lead">{truncate(first, 66)}</div>
        <div class="card-meta"><span>约 {it['minutes']} 分钟</span><span class="arrow">→</span></div>
      </a>"""
        )

    focus_html = "\n".join(f"        <li>{esc(x)}</li>" for x in latest["focus"][:3])

    if cards:
        recent_block = (
            '  <h2 class="sec-h"><span>往期</span>'
            f'<a class="sec-more" href="./archive.html">全部 {len(issues)} 期 →</a></h2>\n'
            '  <div class="grid">\n'
            + "\n".join(cards)
            + '\n  </div>\n'
        )
    else:
        recent_block = ""

    body = f"""  <section class="masthead">
    <div class="kicker">Daily Briefing · Melbourne</div>
    <h1>世界、中国、澳洲与墨尔本<br><em>每日简报</em></h1>
    <p class="sub"><span>世界主要事件</span> · <span>中国政治</span> · <span>澳洲新闻</span> · <span>墨尔本新闻</span> · <span>科技与 AI</span> · <span>世界经济</span></p>
    <div class="statline">
      <div class="stat"><b>{len(issues)}</b><span>期已发布</span></div>
      <div class="stat"><b>07:30</b><span>每日更新 · 墨尔本时间</span></div>
      <div class="stat"><a href="./archive.html">全部归档 →</a></div>
    </div>
  </section>

  <a class="latest" href="./{esc(latest['file'])}">
    <div class="latest-head">
      <span class="latest-tag">最新一期</span>
      <span class="latest-issue">第 {esc(latest['issue'])} 期 · 约 {latest['minutes']} 分钟</span>
    </div>
    <div class="latest-date">{human_date(latest['date'])}</div>
    <ol class="latest-focus">
{focus_html}
    </ol>
    <div class="latest-foot"><span>阅读全文</span><span class="arrow">→</span></div>
  </a>

{recent_block}"""
    return HEAD.format(
        title="每日简报 · 世界、中国、澳洲与墨尔本",
        desc="每天 07:30 更新的中文新闻简报：世界主要事件、中国政治、澳洲与墨尔本本地新闻、科技与 AI、世界经济。",
        theme="#faf7f1",
        favicon=FAVICON,
    ) + body + FOOT


def render_archive(issues: list[dict]) -> str:
    groups: dict[str, list[dict]] = {}
    for it in issues:
        groups.setdefault(it["date"][:7], []).append(it)

    out = []
    for ym in sorted(groups, reverse=True):
        y, m = ym.split("-")
        out.append(
            f'  <section class="month">\n'
            f'  <h2 class="month-h">{y} 年 {int(m)} 月'
            f'<span>{len(groups[ym])} 期</span></h2>\n'
            f'  <ul class="list">'
        )
        for it in groups[ym]:
            first = it["focus"][0] if it["focus"] else it["summary"]
            out.append(
                f'    <li><a href="./{esc(it["file"])}">'
                f'<span class="d"><b>{it["date"][8:]}</b><span>{it["weekday"]}</span></span>'
                f'<span class="t">{truncate(first, 88)}</span>'
                f'<span class="arrow">→</span></a></li>'
            )
        out.append("  </ul>\n  </section>")

    body = f"""  <section class="masthead compact">
    <div class="kicker">Archive</div>
    <h1>简报归档</h1>
    <p class="sub">共 <b>{len(issues)}</b> 期 · 每天 07:30（墨尔本时间）更新，按日期倒序排列。</p>
    <div class="statline">
      <div class="stat"><a href="./index.html">← 返回首页</a></div>
    </div>
  </section>
{chr(10).join(out)}
"""
    return HEAD.format(
        title="简报归档 · 每日简报",
        desc="全部往期简报归档。",
        theme="#faf7f1",
        favicon=FAVICON,
    ) + body + FOOT


FOOT = """  <footer>
    <p>每天 07:30（澳大利亚墨尔本时间）自动生成，内容基于公开报道整理，链接指向原始来源。</p>
    <p>仅供信息参考，不构成投资建议。 · <a href="https://github.com/RuntaoZhuge/daily-news">源文件与构建脚本</a></p>
  </footer>
</div>
</body>
</html>
"""


def main() -> None:
    restyled, charts = sync_issues()
    issues = load_issues()
    if not issues:
        raise SystemExit("no issues found: expected YYYY-MM-DD.html files")

    (ROOT / "index.html").write_text(render_index(issues), encoding="utf-8")
    (ROOT / "archive.html").write_text(render_archive(issues), encoding="utf-8")
    (ROOT / "feed.json").write_text(
        json.dumps(
            [
                {
                    "date": i["date"],
                    "issue": i["issue"],
                    "title": i["title"],
                    "summary": i["summary"],
                    "focus": i["focus"],
                    "minutes": i["minutes"],
                    "url": i["file"],
                }
                for i in issues
            ],
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(
        f"built index.html, archive.html, feed.json from {len(issues)} issue(s); "
        f"restyled {restyled} issue file(s); rendered {charts} chart(s)"
    )


if __name__ == "__main__":
    main()

"""Render a QualityReport as Markdown or as a standalone RTL HTML page."""

from __future__ import annotations

import html

SEVERITY_AR = {"high": "خطر", "medium": "متوسط", "low": "بسيط"}


def to_markdown(report) -> str:
    lines = []
    lines.append("# تقرير جودة البيانات · Data Quality Report")
    lines.append("")
    lines.append(f"**الملف / File:** `{report.source}`  ")
    lines.append(f"**الصفوف / Rows:** {report.rows} · **الأعمدة / Columns:** {report.columns}  ")
    if report.window_start and report.window_end:
        lines.append(
            f"**فترة العمل الميداني / Fieldwork window:** {report.window_start} → {report.window_end}  "
        )
    lines.append(f"**تاريخ التقرير / Generated:** {report.generated_at:%Y-%m-%d %H:%M}  ")
    lines.append(f"**النتيجة / Score:** {report.score}/100 · {report.verdict_ar}")
    lines.append("")
    lines.append("## الخلاصة / Summary")
    lines.append("")
    lines.append("| # | الفحص / Check | العدد / Count | الخطورة / Severity |")
    lines.append("|---|---|---|---|")
    for i, f in enumerate(report.findings, 1):
        lines.append(f"| {i} | {f.title_ar} / {f.title_en} | {f.count} | {SEVERITY_AR.get(f.severity, f.severity)} |")
    lines.append("")
    for i, f in enumerate(report.findings, 1):
        lines.append(f"## {i}. {f.title_ar} · {f.title_en}")
        lines.append("")
        lines.append(f.summary_ar)
        lines.append("")
        lines.append(f"*{f.summary_en}*")
        lines.append("")
        if f.table_rows:
            lines.append("| " + " | ".join(f.table_headers) + " |")
            lines.append("|" + "---|" * len(f.table_headers))
            for row in f.table_rows:
                lines.append("| " + " | ".join(str(c) for c in row) + " |")
            lines.append("")
        if f.note_ar:
            lines.append(f"> {f.note_ar}")
            lines.append("")
        if f.advice_ar:
            lines.append(f"**الإصلاح / Fix:** {f.advice_ar}")
            lines.append("")
            lines.append(f"*{f.advice_en}*")
            lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("تقرير آلي من `arabic-survey-cleaner` · Automated report from `arabic-survey-cleaner`.")
    lines.append("")
    return "\n".join(lines)


CSS = """
:root { --ink:#12161c; --muted:#5d6874; --line:#e3e7ec; --bg:#f4f6f8;
        --high:#c0392b; --medium:#b7791f; --low:#2f6f4f; --accent:#1f4e79; }
* { box-sizing: border-box; }
body { margin:0; padding:36px 28px 44px; background:var(--bg); color:var(--ink);
       font-family:"Noto Sans Arabic","Noto Sans Arabic UI","Segoe UI",Tahoma,sans-serif;
       direction:rtl; line-height:1.65; }
.page { max-width:1000px; margin:0 auto; background:#fff; border:1px solid var(--line);
        border-radius:16px; padding:34px 38px 30px; box-shadow:0 10px 30px rgba(16,24,40,.06); }
.top { display:flex; justify-content:space-between; align-items:flex-start; gap:24px;
       border-bottom:2px solid var(--ink); padding-bottom:16px; }
h1 { font-size:26px; margin:0 0 2px; letter-spacing:-.2px; }
.sub { color:var(--muted); font-size:13px; font-weight:600; letter-spacing:.4px; }
.score { text-align:center; min-width:132px; }
.score b { display:block; font-size:40px; line-height:1; color:var(--accent); }
.score span { font-size:11px; color:var(--muted); letter-spacing:.6px; text-transform:uppercase; }
.verdict { margin-top:6px; font-size:12px; color:var(--muted); }
.meta { display:flex; flex-wrap:wrap; gap:8px; margin:18px 0 4px; }
.chip { background:#f2f5f8; border:1px solid var(--line); border-radius:999px;
        padding:5px 12px; font-size:12px; color:#33404d; }
.chip b { color:var(--ink); }
h2 { font-size:15px; margin:26px 0 8px; padding-top:14px; border-top:1px solid var(--line); }
h2 em { color:var(--muted); font-style:normal; font-weight:600; font-size:12px; }
p.lead { margin:0 0 10px; font-size:13.5px; }
.en { color:var(--muted); font-size:11.5px; direction:ltr; text-align:right; margin:0 0 10px; }
table { width:100%; border-collapse:collapse; font-size:12.5px; margin-bottom:6px; }
th { text-align:right; font-weight:700; color:#33404d; background:#f7f9fb;
     border-bottom:1px solid var(--line); padding:7px 10px; font-size:11.5px; }
td { padding:6px 10px; border-bottom:1px solid #eef1f4; vertical-align:top; }
tr:last-child td { border-bottom:none; }
.dot { display:inline-block; width:8px; height:8px; border-radius:50%; margin-inline-end:6px; }
.high .dot { background:var(--high); } .medium .dot { background:var(--medium); }
.low .dot { background:var(--low); }
.fix { font-size:12.5px; background:#f8fafc; border-right:3px solid var(--accent);
       padding:8px 12px; border-radius:6px; margin:8px 0 4px; }
.note { font-size:12px; color:#33404d; background:#fffaf0; border:1px solid #f0e2c8;
        border-radius:6px; padding:7px 11px; margin:6px 0; }
footer { margin-top:26px; padding-top:12px; border-top:1px solid var(--line);
         color:var(--muted); font-size:11px; display:flex; justify-content:space-between; }
"""


def to_html(report) -> str:
    e = html.escape
    rows_html = []
    for i, f in enumerate(report.findings, 1):
        rows_html.append(
            f'<tr class="{f.severity}"><td>{i}</td>'
            f"<td>{e(f.title_ar)}</td>"
            f'<td class="{f.severity}"><span class="dot"></span>{f.count}</td>'
            f"<td>{e(SEVERITY_AR.get(f.severity, f.severity))}</td></tr>"
        )
    sections = []
    for i, f in enumerate(report.findings, 1):
        table = ""
        if f.table_rows:
            head = "".join(f"<th>{e(str(h))}</th>" for h in f.table_headers)
            body = "".join(
                "<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in row) + "</tr>"
                for row in f.table_rows
            )
            table = f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"
        note = f'<div class="note">{e(f.note_ar)}</div>' if f.note_ar else ""
        fix = f'<div class="fix">{e(f.advice_ar)}</div>' if f.advice_ar else ""
        sections.append(
            f"<h2>{i}. {e(f.title_ar)} <em>· {e(f.title_en)}</em></h2>"
            f'<p class="lead">{e(f.summary_ar)}</p>'
            f'<p class="en">{e(f.summary_en)}</p>'
            f"{table}{note}{fix}"
        )
    window = (
        f"{report.window_start} → {report.window_end}"
        if report.window_start and report.window_end
        else "—"
    )
    return f"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<title>تقرير جودة البيانات · {e(report.source)}</title>
<style>{CSS}</style></head>
<body><div class="page">
<div class="top">
  <div>
    <h1>تقرير جودة البيانات</h1>
    <div class="sub">DATA QUALITY REPORT · ARABIC SURVEY CLEANER</div>
  </div>
  <div class="score">
    <b>{report.score}</b><span>من 100 / score</span>
    <div class="verdict">{e(report.verdict_ar)}</div>
  </div>
</div>
<div class="meta">
  <div class="chip">الملف <b>{e(report.source)}</b></div>
  <div class="chip">الصفوف <b>{report.rows}</b></div>
  <div class="chip">الأعمدة <b>{report.columns}</b></div>
  <div class="chip">العمل الميداني <b dir="ltr">{e(window)}</b></div>
  <div class="chip">إجمالي الملاحظات <b>{report.total_issues}</b></div>
</div>
<h2>الخلاصة <em>· Summary</em></h2>
<table><thead><tr><th>#</th><th>الفحص</th><th>العدد</th><th>الخطورة</th></tr></thead>
<tbody>{''.join(rows_html)}</tbody></table>
{''.join(sections)}
<footer><span>تقرير آلي من arabic-survey-cleaner</span><span dir="ltr">{report.generated_at:%Y-%m-%d %H:%M}</span></footer>
</div></body></html>
"""

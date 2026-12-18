#!/usr/bin/env python3
"""Command line entry point: survey file in, data-quality report out.

    python clean_survey.py data/demo_survey_messy.csv \\
        --start 2026-01-10 --end 2026-02-10 \\
        --out reports/demo_report.md --html reports/demo_report.html \\
        --cleaned data/demo_survey_cleaned.csv
"""

from __future__ import annotations

import argparse
import sys
from datetime import date

from survey_cleaner.core import SurveyCleaner, clean_dataframe, load_table
from survey_cleaner.report import to_html, to_markdown


def parse_date(value: str | None):
    if not value:
        return None
    return date.fromisoformat(value)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Data-quality report for Arabic survey exports.")
    ap.add_argument("input", help="CSV or XLSX survey export")
    ap.add_argument("--start", help="first day of fieldwork, YYYY-MM-DD")
    ap.add_argument("--end", help="last day of fieldwork, YYYY-MM-DD")
    ap.add_argument("--out", help="write the Markdown report here")
    ap.add_argument("--html", help="write a standalone HTML report here")
    ap.add_argument("--cleaned", help="write a cleaned copy of the data here")
    ap.add_argument("--id-col", help="respondent ID column")
    ap.add_argument("--phone-col", action="append", default=[], help="phone column (repeatable)")
    ap.add_argument("--date-col", action="append", default=[], help="date column (repeatable)")
    ap.add_argument("--cat-col", action="append", default=[], help="categorical column (repeatable)")
    ap.add_argument("--country", default="EG", help="phone country code for validation (default EG)")
    ap.add_argument("--near-empty", type=float, default=0.9, help="blank share that counts as near-empty (0.9)")
    args = ap.parse_args(argv)

    df = load_table(args.input)
    if df.empty:
        print("The file has no rows.", file=sys.stderr)
        return 2

    cleaner = SurveyCleaner(
        df,
        source=args.input,
        start=parse_date(args.start),
        end=parse_date(args.end),
        country=args.country,
        phone_cols=args.phone_col or None,
        date_cols=args.date_col or None,
        id_col=args.id_col,
        cat_cols=args.cat_col or None,
        near_empty_ratio=args.near_empty,
    )
    report = cleaner.run()

    print(f"\n  {args.input}  ·  {report.rows} rows  ·  {report.columns} columns")
    print(f"  score {report.score}/100 — {report.verdict_en}\n")
    for f in report.findings:
        flag = "!" if f.severity == "high" else ("-" if f.severity == "medium" else ".")
        print(f"  [{flag}] {f.title_en:<38} {f.count:>4}   {f.summary_en}")
    print()

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(to_markdown(report))
        print(f"  markdown -> {args.out}")
    if args.html:
        with open(args.html, "w", encoding="utf-8") as fh:
            fh.write(to_html(report))
        print(f"  html     -> {args.html}")
    if args.cleaned:
        clean_dataframe(df, cleaner).to_csv(args.cleaned, index=False, encoding="utf-8-sig")
        print(f"  cleaned  -> {args.cleaned}")
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

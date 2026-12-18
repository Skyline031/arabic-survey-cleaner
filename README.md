# Arabic Survey Cleaner

A one-command data-quality check for Arabic survey exports (CSV or XLSX).

Arabic survey files arrive with the same problems every time: the same city written four ways, phone numbers one digit short, duplicate submissions, dates from last month, and a column nobody filled at all. This tool reads the export, finds those problems, and writes a report that a field manager or a client can act on before anyone runs an analysis.

Open `reports/demo_report.html` in a browser to see the report as a standalone RTL page, or read `reports/demo_report.md` here on GitHub.

## What it checks

| Check | What it catches |
|---|---|
| Empty columns | Columns with no data at all, and columns over 90% blank |
| Duplicates | Rows repeated exactly, plus repeated respondent IDs (double submissions) |
| Phone numbers | Wrong length, letters, unknown prefixes, and numbers written as `+20 100 123 4567` or with Arabic-Indic digits |
| Category spellings | `القاهرة` / `القاهره` / `Cairo`, `أنثى` / `انثى` / `انثي`, `٤` / `4`, grouped and mapped to one canonical value |
| Dates | Unreadable dates (`2026/13/45`, `32/01/2026`) and dates outside the fieldwork window |
| Hidden characters | Padding spaces, double spaces, tatweel (`ذكـر`), zero-width characters |

Every finding comes with the affected rows, a severity, and the fix. The report ends with a readiness score from 0 to 100 so a non-technical reader knows at a glance whether the file is usable.

## Install

```bash
pip install -r requirements.txt
```

Python 3.10 or newer.

## Run it on the demo file

```bash
python make_demo_data.py            # writes data/demo_survey_messy.csv (synthetic)
python clean_survey.py data/demo_survey_messy.csv \
    --start 2026-01-10 --end 2026-02-10 \
    --out reports/demo_report.md \
    --html reports/demo_report.html \
    --cleaned data/demo_survey_cleaned.csv
```

Console output:

```
  data/demo_survey_messy.csv  ·  129 rows  ·  10 columns
  score 58/100 · Needs the field team to review before analysis

  [!] Empty and near-empty columns              1   1 completely empty column(s)
  [!] Duplicate records                        14   6 fully duplicated row(s), 8 repeated respondent ID(s)
  [!] Malformed phone numbers                   7   7 number(s) need fixing out of 129
  [-] Inconsistent spellings and value formats  24   24 answer(s) spelled differently, across 7 group(s)
  [!] Unreadable or out-of-window dates         7   3 unreadable date(s), 4 outside the window
  [.] Stray spaces and hidden characters       15   15 cell(s) with padding, double spaces or tatweel
```

The Markdown report is what you send to a client. The HTML report is the same content as a standalone RTL page, ready to print or screenshot.

## Use it on your own file

```bash
python clean_survey.py my_survey.xlsx --start 2026-03-01 --end 2026-03-31 --out report.md
```

The tool guesses which columns are phones, dates, IDs and categories from their names (`phone`, `mobile`, `هاتف`, `موبايل`, `submitted_at`, `تاريخ`, and so on). When your headers are unusual, name the columns yourself:

```bash
python clean_survey.py my_survey.csv \
    --id-col "كود الاستمارة" \
    --phone-col "رقم الموبايل" --phone-col "رقم بديل" \
    --date-col "وقت التسجيل" \
    --cat-col "المحافظة" --cat-col "النوع" \
    --start 2026-03-01 --end 2026-03-31
```

Other flags: `--country` for phone rules (default `EG`), `--near-empty` to change the 90% blank threshold, `--html` and `--cleaned` for the extra outputs.

## The cleaned file

`--cleaned` writes a copy with the safe fixes already applied: text trimmed, exact duplicate rows dropped, valid phone numbers normalised to `01xxxxxxxxx`, and category variants replaced with their canonical spelling. Nothing is deleted silently. Anything that needs a human decision, such as an out-of-window date or a short phone number, stays in the data and is listed in the report.

## How the Arabic checks work

* Unicode is normalised with NFKC, then Arabic-Indic (٠-٩) and Persian (۰-۹) digits are converted to 0-9.
* Diacritics, tatweel and zero-width characters are removed before comparing values.
* For clustering only, `أ إ آ` fold to `ا`, `ى` folds to `ي`, and `ة` folds to `ه`, so `انثى`, `أنثى` and `انثي` land in the same group. The canonical value written back is always one of the spellings that appears in the file, never an invented one.
* Phone validation follows the Egyptian mobile format: 11 digits starting `010`, `011`, `012` or `015`, after converting `+20` and `0020` forms.
* Dates are parsed with day-first formats (`15/01/2026`), ISO (`2026-01-15`) and slash variants. Anything else is reported as unreadable rather than guessed.

## Tests

```bash
python -m unittest discover -s tests
```

## Project layout

```
clean_survey.py            command line entry point
survey_cleaner/core.py     the checks, the report model, the safe fixes
survey_cleaner/report.py   Markdown and RTL HTML rendering
make_demo_data.py          synthetic demo export generator
data/                      demo files (invented data only)
reports/                   generated demo reports
docs/report.png            screenshot of the HTML report
tests/                     unit tests
```

## Data

Every file in `data/` is invented by `make_demo_data.py` from a fixed random seed. No real respondent, client or fieldwork data is included in this repository, and the demo phone numbers are not real numbers.

## Limitations

* The phone rules are Egyptian. Other countries need a rule set added in `survey_cleaner/core.py`.
* Category clustering works on short answers. Long free-text answers are skipped on purpose.
* The score is a heuristic that helps prioritise fixes. It is not a statistical measure.
* Excel files are read with pandas and openpyxl, so very large files are limited by memory.

"""Data-quality checks for Arabic survey exports (CSV / XLSX).

The checks answer one question a field manager actually asks before analysis:
"can I trust this file, and what do I have to fix first?"
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime

import pandas as pd

ARABIC_INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
PERSIAN_INDIC = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u200e\u200f\ufeff"), None)
PHONE_JUNK = re.compile(r"[\s\-\.\(\)\+\u00a0/]")

PHONE_HINTS = ("phone", "mobile", "tel", "whatsapp", "هاتف", "موبايل", "تليفون", "جوال")
DATE_HINTS = ("date", "time", "submitted", "created", "timestamp", "تاريخ", "وقت")
ID_HINTS = ("id", "code", "كود", "رقم الاستمارة")
NAME_HINTS = ("name", "اسم")


# --------------------------------------------------------------------------- #
# text helpers
# --------------------------------------------------------------------------- #
def to_western_digits(text) -> str:
    """Turn Arabic-Indic and Persian digits into 0-9."""
    return str(text).translate(ARABIC_INDIC).translate(PERSIAN_INDIC)


def clean_text(value) -> str:
    """Normalise unicode and strip padding without losing the original wording."""
    if value is None:
        return ""
    if isinstance(value, float) and pd.isna(value):
        return ""
    s = str(value)
    s = unicodedata.normalize("NFKC", s)
    s = s.translate(ZERO_WIDTH)
    s = s.replace("\u00a0", " ")
    return s.strip()


def normalize_arabic(value) -> str:
    """Fold spelling variants (hamza forms, ta marbuta, diacritics) for clustering."""
    s = clean_text(value)
    if not s:
        return ""
    s = to_western_digits(s)
    s = DIACRITICS.sub("", s)
    s = s.replace("\u0640", "")
    s = re.sub("[إأآٱ]", "ا", s)
    s = s.replace("ى", "ي").replace("ة", "ه")
    s = re.sub(r"[^\w\s]", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


def normalize_phone(value, country: str = "EG") -> str:
    """Return a canonical local phone string, or '' when there is nothing usable."""
    raw = clean_text(value)
    if not raw:
        return ""
    s = to_western_digits(raw)
    s = PHONE_JUNK.sub("", s)
    if s.startswith("00"):
        s = s[2:]
    if country == "EG":
        if len(s) == 12 and s.startswith("20"):
            s = "0" + s[2:]
        if len(s) == 10 and s.startswith("1"):
            s = "0" + s
    return s


def is_valid_phone(value, country: str = "EG") -> bool:
    s = normalize_phone(value, country)
    if not s:
        return False
    if country == "EG":
        return bool(re.fullmatch(r"01[0125]\d{8}", s))
    return bool(re.fullmatch(r"\d{7,15}", s))


def _looks_like(hints, column: str) -> bool:
    c = str(column).lower()
    return any(h in c for h in hints)


# --------------------------------------------------------------------------- #
# result objects
# --------------------------------------------------------------------------- #
@dataclass
class Finding:
    key: str
    title_ar: str
    title_en: str
    severity: str  # high | medium | low
    count: int
    summary_ar: str
    summary_en: str
    advice_ar: str = ""
    advice_en: str = ""
    table_headers: list = field(default_factory=list)
    table_rows: list = field(default_factory=list)
    note_ar: str = ""


@dataclass
class QualityReport:
    source: str
    rows: int
    columns: int
    window_start: date | None
    window_end: date | None
    generated_at: datetime
    findings: list

    @property
    def total_issues(self) -> int:
        return sum(f.count for f in self.findings)

    @property
    def score(self) -> int:
        """0-100 readiness score: severity weight scaled by how common the issue is."""
        weights = {"high": 15, "medium": 8, "low": 3}
        penalty = 0.0
        for f in self.findings:
            if not f.count:
                continue
            rate = f.count / max(self.rows, 1)
            penalty += weights.get(f.severity, 6) * min(1.0, max(rate * 8, 0.35))
        return max(0, int(round(100 - penalty)))

    @property
    def verdict_ar(self) -> str:
        s = self.score
        if s >= 85:
            return "الملف جاهز للتحليل بعد إصلاحات بسيطة"
        if s >= 60:
            return "الملف ينفع بس محتاج تنظيف قبل التحليل"
        return "الملف محتاج مراجعة من الفريق قبل أي تحليل"

    @property
    def verdict_en(self) -> str:
        s = self.score
        if s >= 85:
            return "Ready for analysis after minor fixes"
        if s >= 60:
            return "Usable, but clean it before analysing"
        return "Needs the field team to review before analysis"


# --------------------------------------------------------------------------- #
# the cleaner
# --------------------------------------------------------------------------- #
class SurveyCleaner:
    def __init__(
        self,
        df: pd.DataFrame,
        source: str = "survey",
        start: date | None = None,
        end: date | None = None,
        country: str = "EG",
        phone_cols: list | None = None,
        date_cols: list | None = None,
        id_col: str | None = None,
        cat_cols: list | None = None,
        near_empty_ratio: float = 0.9,
    ):
        self.df = df
        self.source = source
        self.start = start
        self.end = end
        self.country = country
        self.near_empty_ratio = near_empty_ratio
        self.id_col = id_col or self._guess(ID_HINTS, exclude=PHONE_HINTS + DATE_HINTS)
        self.phone_cols = phone_cols or [
            c for c in df.columns if _looks_like(PHONE_HINTS, c)
        ]
        self.date_cols = date_cols or [
            c for c in df.columns if _looks_like(DATE_HINTS, c)
        ]
        self.cat_cols = cat_cols or self._guess_categorical()
        self._cat_maps: dict = {}

    # -- helpers ---------------------------------------------------------- #
    def _guess(self, hints, exclude=()):
        for c in self.df.columns:
            if _looks_like(hints, c) and not any(_looks_like([e], c) for e in exclude):
                return c
        return None

    def _guess_categorical(self):
        cols = []
        for c in self.df.columns:
            if _looks_like(PHONE_HINTS + DATE_HINTS + ID_HINTS + NAME_HINTS, c):
                continue
            series = self.df[c].map(clean_text)
            if len(series) and (series == "").mean() > 0.5:
                continue  # mostly empty: handled by the empty-column check
            nunique = series[series != ""].nunique()
            if 1 < nunique <= 40:
                cols.append(c)
        return cols

    def _row_number(self, index) -> int:
        """Spreadsheet row number (header is row 1)."""
        return int(index) + 2

    # -- checks ----------------------------------------------------------- #
    def check_empty_columns(self) -> Finding:
        empty, near = [], []
        n = len(self.df)
        for c in self.df.columns:
            blanks = int((self.df[c].map(clean_text) == "").sum())
            if blanks == n:
                empty.append((c, blanks))
            elif n and blanks / n >= self.near_empty_ratio:
                near.append((c, blanks))
        rows = [
            [c, f"{b}", "فارغ بالكامل" if b == n else f"{b / max(n,1):.0%}"]
            for c, b in empty + near
        ]
        count = len(rows)
        return Finding(
            key="empty_columns",
            title_ar="أعمدة فارغة أو شبه فارغة",
            title_en="Empty and near-empty columns",
            severity="high" if empty else ("medium" if near else "low"),
            count=count,
            summary_ar=(
                (
                    f"{len(empty)} عمود فارغ بالكامل"
                    + (f" و{len(near)} عمود أكثر من {self.near_empty_ratio:.0%} منه فاضي" if near else "")
                )
                if count
                else "كل الأعمدة فيها بيانات"
            ),
            summary_en=(
                f"{len(empty)} completely empty column(s), {len(near)} over "
                f"{self.near_empty_ratio:.0%} blank"
                if count
                else "Every column holds data"
            ),
            advice_ar="احذف الأعمدة الفارغة من ملف التحليل، أو راجعها مع الفريق لو المفروض كانت تتسجل.",
            advice_en="Drop empty columns from the analysis file, or check with the field team if they should have been filled.",
            table_headers=["العمود / Column", "خلايا فاضية / Blank", "النسبة / Share"],
            table_rows=rows[:12],
        )

    def check_duplicates(self) -> Finding:
        cleaned = self.df.apply(lambda s: s.map(clean_text))
        keys = list(map(tuple, cleaned.itertuples(index=False, name=None)))
        first_seen, rows = {}, []
        for pos, key in enumerate(keys):
            idx = cleaned.index[pos]
            if key in first_seen:
                rows.append([self._row_number(idx), f"نسخة من الصف {self._row_number(first_seen[key])}"])
            else:
                first_seen[key] = idx
        exact_count = len(rows)
        rows = rows[:12]
        dup_ids = []
        if self.id_col and self.id_col in self.df.columns:
            ids = self.df[self.id_col].map(clean_text)
            ids = ids[ids != ""]
            repeated = ids[ids.duplicated(keep=False)]
            for value in list(dict.fromkeys(repeated))[:8]:
                idx = list(ids[ids == value].index)
                dup_ids.append([value, ", ".join(str(self._row_number(i)) for i in idx)])
        count = exact_count + len(dup_ids)
        return Finding(
            key="duplicates",
            title_ar="سجلات مكررة",
            title_en="Duplicate records",
            severity="high" if count else "low",
            count=count,
            summary_ar=(
                f"{exact_count} صف مكرر بالكامل"
                + (f" و{len(dup_ids)} رقم استمارة متكرر" if dup_ids else "")
                if count
                else "مفيش صفوف مكررة"
            ),
            summary_en=(
                f"{exact_count} fully duplicated row(s)"
                + (f", {len(dup_ids)} repeated respondent ID(s)" if dup_ids else "")
                if count
                else "No duplicated rows"
            ),
            advice_ar="احتفظ بأول نسخة من كل صف مكرر، وراجع رقم الاستمارة المتكرر لأنه غالبًا تسجيل مزدوج لنفس الشخص.",
            advice_en="Keep the first copy of each duplicated row; investigate repeated respondent IDs, usually a double submission.",
            table_headers=["الصف / Row", "ملاحظة / Note"],
            table_rows=rows + [[r[0], f"رقم استمارة مكرر في الصفوف {r[1]}"] for r in dup_ids],
        )

    def check_phones(self) -> Finding:
        problems, fixes = [], []
        total = 0
        for col in self.phone_cols:
            for idx, value in self.df[col].items():
                raw = clean_text(value)
                if raw == "":
                    continue
                if is_valid_phone(raw, self.country):
                    canon = normalize_phone(raw, self.country)
                    if canon != re.sub(r"[\s\-\.\(\)]", "", raw):
                        fixes.append([col, raw, canon])
                    continue
                total += 1
                reason = self._phone_reason(raw)
                problems.append([col, self._row_number(idx), raw, reason])
        count = total
        return Finding(
            key="phones",
            title_ar="أرقام هواتف غير صحيحة",
            title_en="Malformed phone numbers",
            severity="high" if count else "low",
            count=count,
            summary_ar=(
                f"{count} رقم محتاج تصحيح من إجمالي "
                f"{sum(int(self.df[c].map(clean_text).ne('').sum()) for c in self.phone_cols)} رقم"
                if count
                else "كل الأرقام سليمة"
            ),
            summary_en=(
                f"{count} number(s) need fixing out of "
                f"{sum(int(self.df[c].map(clean_text).ne('').sum()) for c in self.phone_cols)}"
                if count
                else "All phone numbers look valid"
            ),
            advice_ar="الرقم المصري الصحيح 11 رقم ويبدأ بـ 010 أو 011 أو 012 أو 015. الأرقام الناقصة اتصالتها هتضيع في المتابعة.",
            advice_en="A valid Egyptian mobile is 11 digits starting 010/011/012/015. Short numbers are unreachable for follow-up calls.",
            table_headers=["العمود / Column", "الصف / Row", "الرقم / Value", "المشكلة / Problem"],
            table_rows=problems[:10],
            note_ar=(
                f"و{len(fixes)} رقم سليم بس مكتوب بصيغة مختلفة (مسافات أو +20) واتظبط تلقائيًا."
                if fixes
                else ""
            ),
        )

    @staticmethod
    def _phone_reason(raw: str) -> str:
        s = normalize_phone(raw)
        if re.search(r"[^\d]", to_western_digits(raw).replace("+", "").replace("-", "").replace(" ", "").replace("(", "").replace(")", "")):
            return "فيه حروف أو رموز"
        if len(s) < 11:
            return f"ناقص أرقام ({len(s)})"
        if len(s) > 11:
            return f"زيادة أرقام ({len(s)})"
        return "بادئة غير معروفة"

    def check_categories(self) -> Finding:
        groups_out, total = [], 0
        for col in self.cat_cols:
            series = self.df[col].map(clean_text)
            series = series[series != ""]
            if series.empty:
                continue
            buckets: dict = {}
            for raw in series:
                buckets.setdefault(normalize_arabic(raw), {}).setdefault(raw, 0)
                buckets[normalize_arabic(raw)][raw] += 1
            mapping = {}
            for key, variants in buckets.items():
                if len(variants) < 2:
                    continue
                canonical = max(variants.items(), key=lambda kv: (kv[1], kv[0]))[0]
                total += sum(variants.values()) - variants[canonical]
                for v in variants:
                    mapping[v] = canonical
                detail = " · ".join(f"{v} ({n})" for v, n in sorted(variants.items(), key=lambda kv: -kv[1]))
                groups_out.append([col, detail, canonical])
            if mapping:
                self._cat_maps[col] = mapping
        count = total
        return Finding(
            key="categories",
            title_ar="تهجئة أو صيغة قيم غير متسقة",
            title_en="Inconsistent spellings and value formats",
            severity="medium" if count else "low",
            count=count,
            summary_ar=(
                f"{count} إجابة مكتوبة بشكل مختلف عن باقي الفئة في {len(groups_out)} مجموعة"
                if count
                else "الفئات مكتوبة بشكل متسق"
            ),
            summary_en=(
                f"{count} answer(s) spelled differently from the rest, across {len(groups_out)} group(s)"
                if count
                else "Category spellings are consistent"
            ),
            advice_ar="وحّد كل مجموعة على الشكل الأكثر تكرارًا قبل أي تحليل، وإلا نفس الإجابة هتتقسم على خانتين.",
            advice_en="Pick the most frequent spelling per group before analysis, otherwise the same answer splits into two categories.",
            table_headers=["العمود / Column", "الصيغ الموجودة / Variants (count)", "المقترح / Canonical"],
            table_rows=groups_out[:10],
        )

    def check_dates(self) -> Finding:
        bad, outside = [], []
        parsed = {}
        for col in self.date_cols:
            series = self.df[col].map(clean_text)
            for idx, raw in series.items():
                if raw == "":
                    continue
                value = self._parse_date(raw)
                if value is None:
                    bad.append([col, self._row_number(idx), raw])
                    continue
                parsed[idx] = value
                if self.start and value < self.start:
                    outside.append([col, self._row_number(idx), raw, "قبل بداية العمل الميداني"])
                elif self.end and value > self.end:
                    outside.append([col, self._row_number(idx), raw, "بعد نهاية العمل الميداني"])
        count = len(bad) + len(outside)
        window = ""
        if self.start and self.end:
            window = f"{self.start.isoformat()} → {self.end.isoformat()}"
        return Finding(
            key="dates",
            title_ar="تواريخ غير مقروءة أو خارج فترة العمل الميداني",
            title_en="Unreadable or out-of-window dates",
            severity="high" if bad else ("medium" if outside else "low"),
            count=count,
            summary_ar=(
                f"{len(bad)} تاريخ مش مقروء و{len(outside)} تاريخ خارج الفترة ({window})"
                if count
                else f"كل التواريخ داخل الفترة ({window})" if window else "كل التواريخ مقروءة"
            ),
            summary_en=(
                f"{len(bad)} unreadable date(s), {len(outside)} outside the window ({window})"
                if count
                else f"All dates fall inside the window ({window})" if window else "All dates parse"
            ),
            advice_ar="التواريخ خارج الفترة غالبًا خطأ إدخال (يوم/شهر معكوس). راجعها مع الفريق قبل ما تشيلها.",
            advice_en="Out-of-window dates are usually day/month swaps. Confirm with the field team before dropping them.",
            table_headers=["العمود / Column", "الصف / Row", "القيمة / Value", "المشكلة / Problem"],
            table_rows=(bad + outside)[:10],
        )

    @staticmethod
    def _parse_date(raw: str):
        s = to_western_digits(raw)
        s = s.replace("،", " ").strip()
        s = re.split(r"[ T]", s)[0]
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%m/%d/%Y"):
            try:
                return datetime.strptime(s, fmt).date()
            except ValueError:
                continue
        return None

    def check_whitespace(self) -> Finding:
        hits = []
        for col in self.df.columns:
            series = self.df[col].map(clean_text)
            dirty = 0
            for raw in self.df[col]:
                text = "" if raw is None else str(raw)
                if text != text.strip() or "  " in text or "\u0640" in text:
                    dirty += 1
            if dirty:
                hits.append([col, dirty])
        count = sum(h[1] for h in hits)
        return Finding(
            key="whitespace",
            title_ar="مسافات زايدة وحروف مخفية",
            title_en="Stray spaces and hidden characters",
            severity="low" if count else "low",
            count=count,
            summary_ar=f"{count} خلية فيها مسافات أو تطويل" if count else "النصوص نظيفة",
            summary_en=f"{count} cell(s) with padding, double spaces or tatweel" if count else "Text is clean",
            advice_ar="التنظيف التلقائي بيشيلها، بس سيبها في حسبانك لو بتقارن نصوص.",
            advice_en="The cleaner strips these automatically; keep them in mind when matching text.",
            table_headers=["العمود / Column", "خلايا / Cells"],
            table_rows=hits[:10],
        )

    # -- run -------------------------------------------------------------- #
    def run(self) -> QualityReport:
        findings = [
            self.check_empty_columns(),
            self.check_duplicates(),
            self.check_phones(),
            self.check_categories(),
            self.check_dates(),
            self.check_whitespace(),
        ]
        return QualityReport(
            source=self.source,
            rows=len(self.df),
            columns=len(self.df.columns),
            window_start=self.start,
            window_end=self.end,
            generated_at=datetime.now(),
            findings=findings,
        )

    @property
    def category_maps(self) -> dict:
        return self._cat_maps


# --------------------------------------------------------------------------- #
# io + safe fixes
# --------------------------------------------------------------------------- #
def load_table(path: str) -> pd.DataFrame:
    lower = str(path).lower()
    if lower.endswith((".xlsx", ".xlsm", ".xls")):
        return pd.read_excel(path, dtype=str)
    for encoding in ("utf-8-sig", "utf-8", "cp1256"):
        try:
            return pd.read_csv(path, dtype=str, encoding=encoding)
        except UnicodeDecodeError:
            continue
    return pd.read_csv(path, dtype=str, encoding="utf-8", errors="replace")


def clean_dataframe(df: pd.DataFrame, cleaner: SurveyCleaner) -> pd.DataFrame:
    """Apply only the safe, reversible fixes: trim, de-duplicate, normalise phones, unify labels."""
    out = df.copy()
    for col in out.columns:
        out[col] = out[col].map(clean_text)
    out = out.drop_duplicates(keep="first").reset_index(drop=True)
    for col in cleaner.phone_cols:
        if col in out.columns:
            out[col] = out[col].map(lambda v: normalize_phone(v, cleaner.country) if is_valid_phone(v, cleaner.country) else v)
    for col, mapping in cleaner.category_maps.items():
        if col in out.columns:
            out[col] = out[col].map(lambda v: mapping.get(v, v))
    return out

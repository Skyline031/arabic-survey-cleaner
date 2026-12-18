"""Minimal checks for the survey cleaner (python -m unittest discover -s tests)."""

import sys
import unittest
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from survey_cleaner.core import (  # noqa: E402
    SurveyCleaner,
    clean_dataframe,
    is_valid_phone,
    normalize_arabic,
    normalize_phone,
)


def demo_frame():
    return pd.DataFrame(
        {
            "respondent_id": ["RS-1", "RS-2", "RS-2", "RS-4", "RS-5"],
            "submitted_at": ["2026-01-12", "2026-01-14", "2025-12-01", "2026-13-45", "2026-02-01"],
            "full_name": [" أحمد ", "منى", "منى", "سارة", "كريم"],
            "phone": ["01012345678", "0101234567", "+20 100 123 4567", "abc", "01234567890"],
            "gender": ["ذكر", "أنثى", "انثى", "ذكر ", "أنثي"],
            "empty_col": ["", "", "", "", ""],
        }
    )


class HelperTests(unittest.TestCase):
    def test_normalize_phone_forms(self):
        self.assertEqual(normalize_phone("+20 100 123 4567"), "01001234567")
        self.assertEqual(normalize_phone("٠١٠١٢٣٤٥٦٧٨"), "01012345678")
        self.assertEqual(normalize_phone("201001234567"), "01001234567")

    def test_valid_phone(self):
        self.assertTrue(is_valid_phone("01012345678"))
        self.assertFalse(is_valid_phone("0101234567"))
        self.assertFalse(is_valid_phone("01312345678"))

    def test_normalize_arabic_folds_variants(self):
        self.assertEqual(normalize_arabic("أنثى"), normalize_arabic("انثي"))
        self.assertEqual(normalize_arabic("ذكـر"), normalize_arabic("ذكر"))


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.df = demo_frame()
        self.cleaner = SurveyCleaner(
            self.df,
            source="demo",
            start=date(2026, 1, 10),
            end=date(2026, 1, 31),
        )
        self.report = self.cleaner.run()

    def finding(self, key):
        return next(f for f in self.report.findings if f.key == key)

    def test_empty_column_found(self):
        self.assertEqual(self.finding("empty_columns").count, 1)

    def test_duplicate_rows_and_ids(self):
        found = self.finding("duplicates")
        self.assertGreaterEqual(found.count, 1)

    def test_bad_phones(self):
        self.assertEqual(self.finding("phones").count, 2)  # 10 digits and letters

    def test_category_variants(self):
        self.assertGreaterEqual(self.finding("categories").count, 2)

    def test_dates(self):
        found = self.finding("dates")
        self.assertGreaterEqual(found.count, 2)  # out of window + impossible date

    def test_cleaned_output(self):
        df = pd.concat([self.df, self.df.iloc[[0]]], ignore_index=True)  # add an exact duplicate
        cleaner = SurveyCleaner(df, source="demo", start=date(2026, 1, 10), end=date(2026, 1, 31))
        cleaner.run()
        cleaned = clean_dataframe(df, cleaner)
        self.assertEqual(len(cleaned), len(self.df))  # duplicate dropped
        self.assertEqual(cleaned["full_name"].iloc[0], "أحمد")  # padding stripped
        self.assertEqual(cleaned["phone"].iloc[2], "01001234567")  # +20 normalised


if __name__ == "__main__":
    unittest.main()

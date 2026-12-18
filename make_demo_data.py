#!/usr/bin/env python3
"""Generate a synthetic, deliberately messy Arabic survey export.

Everything here is invented: names, phone numbers and answers. No real
respondent, client or fieldwork data is used anywhere in this repository.
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta

SEED = 20260118
ROWS = 120
START = date(2026, 1, 10)
END = date(2026, 2, 10)

NAMES = [
    "أحمد سامي", "منى عبد الله", "كريم مصطفى", "سارة حسن", "محمود فتحي",
    "نورهان علي", "يوسف إبراهيم", "دينا رأفت", "عمرو شريف", "هبة كمال",
    "طارق سعيد", "ريم أشرف", "حسام الدين", "مي وليد", "شريف عادل",
    "أسماء جمال", "بلال ناصر", "فاطمة رضا", "زياد مراد", "لمياء فؤاد",
    "إسلام حمدي", "ياسمين طارق", "مصطفى نبيل", "سلمى عاطف", "رامي جابر",
    "هند صبري", "وليد رمضان", "شيماء أنور", "أيمن رفعت", "نادية سليم",
]

GENDER_BASE = ["ذكر", "أنثى"]
CITY_BASE = ["القاهرة", "الجيزة", "الإسكندرية", "المنصورة"]
COMMENTS = ["", "", "", "", "", "", "ممتاز", "جيد جدا", "محتاج تحسين", "لا تعليق"]


def main() -> None:
    rng = random.Random(SEED)
    rows = []
    for i in range(ROWS):
        day = START + timedelta(days=rng.randint(0, (END - START).days))
        rows.append(
            {
                "respondent_id": f"RS-{1001 + i}",
                "submitted_at": day.isoformat(),
                "full_name": rng.choice(NAMES),
                "phone": f"01{rng.choice(['0', '1', '2', '5'])}{rng.randint(10000000, 99999999)}",
                "gender": rng.choice(GENDER_BASE),
                "city": rng.choice(CITY_BASE),
                "age": str(rng.randint(22, 58)),
                "q1_overall": str(rng.randint(1, 5)),
                "q2_comment": rng.choice(COMMENTS),
                "q9_extra": "",
            }
        )

    # --- spelling drift in categorical answers -----------------------------
    gender_variants = {"ذكر": ["ذكـر", "ذكر "], "أنثى": ["انثى", "انثي", "أنثي"]}
    city_variants = {
        "القاهرة": ["القاهره", "Cairo"],
        "الجيزة": ["الجيزه", "جيزة"],
        "الإسكندرية": ["الاسكندرية", "اسكندرية"],
        "المنصورة": ["المنصوره"],
    }
    for idx in rng.sample(range(ROWS), 14):
        g = rows[idx]["gender"]
        rows[idx]["gender"] = rng.choice(gender_variants[g])
    for idx in rng.sample(range(ROWS), 16):
        c = rows[idx]["city"]
        rows[idx]["city"] = rng.choice(city_variants[c])

    # --- malformed phone numbers -------------------------------------------
    bad_phones = {
        3: "0101234567",          # one digit short
        8: "0101-234-567",        # short, punctuation
        12: "abc01012345678",     # letters inside
        20: "2010012345678",      # 13 digits, bad country form
        25: "01312345678",        # 013 is not an Egyptian mobile prefix
        30: "0112345678",         # one digit short
        35: "+20 100 123 4567",   # valid, written with +20 (auto-fixed)
        40: "٠١٠١٢٣٤٥٦٧٨",        # valid, Arabic-Indic digits (auto-fixed)
        45: "0155555555",         # one digit short
        51: "0123-456-7890 ",     # valid after cleanup
    }
    for idx, value in bad_phones.items():
        rows[idx]["phone"] = value

    # --- dates: unreadable and outside the fieldwork window -----------------
    rows[2]["submitted_at"] = "2025-12-28"     # before fieldwork
    rows[7]["submitted_at"] = "2026-03-02"     # after fieldwork
    rows[11]["submitted_at"] = "2026/13/45"    # impossible date
    rows[18]["submitted_at"] = "٢٠/٠١/٢٠٢٦"     # Arabic-Indic, day first
    rows[22]["submitted_at"] = "15/01/2026"    # day first
    rows[33]["submitted_at"] = "32/01/2026"    # day 32
    rows[44]["submitted_at"] = "2026-02-15"    # after fieldwork
    rows[57]["submitted_at"] = "2026-01-05"    # before fieldwork

    # --- whitespace and digit drift ----------------------------------------
    rows[5]["full_name"] = "  أحمد سامي  "
    rows[9]["city"] = "القاهرة  "
    rows[14]["age"] = "٣٤"
    rows[19]["q1_overall"] = " 5 "
    rows[24]["q1_overall"] = "٤"

    # --- duplicate records --------------------------------------------------
    for src in (5, 17, 33, 48, 60, 72):
        rows.append(dict(rows[src]))
    # repeated respondent IDs with different answers (double submission)
    for src, new_id in ((90, "RS-1004"), (91, "RS-1010"), (92, "RS-1021")):
        rows.append({**rows[src], "respondent_id": new_id, "q1_overall": str(rng.randint(1, 5))})

    with open("data/demo_survey_messy.csv", "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote data/demo_survey_messy.csv ({len(rows)} rows, synthetic)")


if __name__ == "__main__":
    main()

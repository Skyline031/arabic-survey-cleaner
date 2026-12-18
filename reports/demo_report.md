# تقرير جودة البيانات · Data Quality Report

**الملف / File:** `data/demo_survey_messy.csv`  
**الصفوف / Rows:** 129 · **الأعمدة / Columns:** 10  
**فترة العمل الميداني / Fieldwork window:** 2026-01-10 → 2026-02-10  
**تاريخ التقرير / Generated:** 2026-12-18 03:43  
**النتيجة / Score:** 58/100 · الملف محتاج مراجعة من الفريق قبل أي تحليل

## الخلاصة / Summary

| # | الفحص / Check | العدد / Count | الخطورة / Severity |
|---|---|---|---|
| 1 | أعمدة فارغة أو شبه فارغة / Empty and near-empty columns | 1 | خطر |
| 2 | سجلات مكررة / Duplicate records | 14 | خطر |
| 3 | أرقام هواتف غير صحيحة / Malformed phone numbers | 7 | خطر |
| 4 | تهجئة أو صيغة قيم غير متسقة / Inconsistent spellings and value formats | 24 | متوسط |
| 5 | تواريخ غير مقروءة أو خارج فترة العمل الميداني / Unreadable or out-of-window dates | 7 | خطر |
| 6 | مسافات زايدة وحروف مخفية / Stray spaces and hidden characters | 15 | بسيط |

## 1. أعمدة فارغة أو شبه فارغة · Empty and near-empty columns

1 عمود فارغ بالكامل

*1 completely empty column(s), 0 over 90% blank*

| العمود / Column | خلايا فاضية / Blank | النسبة / Share |
|---|---|---|
| q9_extra | 129 | فارغ بالكامل |

**الإصلاح / Fix:** احذف الأعمدة الفارغة من ملف التحليل، أو راجعها مع الفريق لو المفروض كانت تتسجل.

*Drop empty columns from the analysis file, or check with the field team if they should have been filled.*

## 2. سجلات مكررة · Duplicate records

6 صف مكرر بالكامل و8 رقم استمارة متكرر

*6 fully duplicated row(s), 8 repeated respondent ID(s)*

| الصف / Row | ملاحظة / Note |
|---|---|
| 122 | نسخة من الصف 7 |
| 123 | نسخة من الصف 19 |
| 124 | نسخة من الصف 35 |
| 125 | نسخة من الصف 50 |
| 126 | نسخة من الصف 62 |
| 127 | نسخة من الصف 74 |
| RS-1004 | رقم استمارة مكرر في الصفوف 5, 128 |
| RS-1006 | رقم استمارة مكرر في الصفوف 7, 122 |
| RS-1010 | رقم استمارة مكرر في الصفوف 11, 129 |
| RS-1018 | رقم استمارة مكرر في الصفوف 19, 123 |
| RS-1021 | رقم استمارة مكرر في الصفوف 22, 130 |
| RS-1034 | رقم استمارة مكرر في الصفوف 35, 124 |
| RS-1049 | رقم استمارة مكرر في الصفوف 50, 125 |
| RS-1061 | رقم استمارة مكرر في الصفوف 62, 126 |

**الإصلاح / Fix:** احتفظ بأول نسخة من كل صف مكرر، وراجع رقم الاستمارة المتكرر لأنه غالبًا تسجيل مزدوج لنفس الشخص.

*Keep the first copy of each duplicated row; investigate repeated respondent IDs, usually a double submission.*

## 3. أرقام هواتف غير صحيحة · Malformed phone numbers

7 رقم محتاج تصحيح من إجمالي 129 رقم

*7 number(s) need fixing out of 129*

| العمود / Column | الصف / Row | الرقم / Value | المشكلة / Problem |
|---|---|---|---|
| phone | 5 | 0101234567 | ناقص أرقام (10) |
| phone | 10 | 0101-234-567 | ناقص أرقام (10) |
| phone | 14 | abc01012345678 | فيه حروف أو رموز |
| phone | 22 | 2010012345678 | زيادة أرقام (13) |
| phone | 27 | 01312345678 | بادئة غير معروفة |
| phone | 32 | 0112345678 | ناقص أرقام (10) |
| phone | 47 | 0155555555 | ناقص أرقام (10) |

> و2 رقم سليم بس مكتوب بصيغة مختلفة (مسافات أو +20) واتظبط تلقائيًا.

**الإصلاح / Fix:** الرقم المصري الصحيح 11 رقم ويبدأ بـ 010 أو 011 أو 012 أو 015. الأرقام الناقصة اتصالتها هتضيع في المتابعة.

*A valid Egyptian mobile is 11 digits starting 010/011/012/015. Short numbers are unreachable for follow-up calls.*

## 4. تهجئة أو صيغة قيم غير متسقة · Inconsistent spellings and value formats

24 إجابة مكتوبة بشكل مختلف عن باقي الفئة في 7 مجموعة

*24 answer(s) spelled differently from the rest, across 7 group(s)*

| العمود / Column | الصيغ الموجودة / Variants (count) | المقترح / Canonical |
|---|---|---|
| gender | ذكر (65) · ذكـر (4) | ذكر |
| gender | أنثى (54) · أنثي (5) · انثي (1) | أنثى |
| city | الجيزة (32) · الجيزه (2) | الجيزة |
| city | القاهرة (22) · القاهره (3) | القاهرة |
| city | المنصورة (28) · المنصوره (7) | المنصورة |
| age | 34 (3) · ٣٤ (1) | 34 |
| q1_overall | 4 (17) · ٤ (1) | 4 |

**الإصلاح / Fix:** وحّد كل مجموعة على الشكل الأكثر تكرارًا قبل أي تحليل، وإلا نفس الإجابة هتتقسم على خانتين.

*Pick the most frequent spelling per group before analysis, otherwise the same answer splits into two categories.*

## 5. تواريخ غير مقروءة أو خارج فترة العمل الميداني · Unreadable or out-of-window dates

3 تاريخ مش مقروء و4 تاريخ خارج الفترة (2026-01-10 → 2026-02-10)

*3 unreadable date(s), 4 outside the window (2026-01-10 → 2026-02-10)*

| العمود / Column | الصف / Row | القيمة / Value | المشكلة / Problem |
|---|---|---|---|
| submitted_at | 13 | 2026/13/45 |
| submitted_at | 35 | 32/01/2026 |
| submitted_at | 124 | 32/01/2026 |
| submitted_at | 4 | 2025-12-28 | قبل بداية العمل الميداني |
| submitted_at | 9 | 2026-03-02 | بعد نهاية العمل الميداني |
| submitted_at | 46 | 2026-02-15 | بعد نهاية العمل الميداني |
| submitted_at | 59 | 2026-01-05 | قبل بداية العمل الميداني |

**الإصلاح / Fix:** التواريخ خارج الفترة غالبًا خطأ إدخال (يوم/شهر معكوس). راجعها مع الفريق قبل ما تشيلها.

*Out-of-window dates are usually day/month swaps. Confirm with the field team before dropping them.*

## 6. مسافات زايدة وحروف مخفية · Stray spaces and hidden characters

15 خلية فيها مسافات أو تطويل

*15 cell(s) with padding, double spaces or tatweel*

| العمود / Column | خلايا / Cells |
|---|---|
| full_name | 2 |
| phone | 1 |
| gender | 10 |
| city | 1 |
| q1_overall | 1 |

**الإصلاح / Fix:** التنظيف التلقائي بيشيلها، بس سيبها في حسبانك لو بتقارن نصوص.

*The cleaner strips these automatically; keep them in mind when matching text.*

---

تقرير آلي من `arabic-survey-cleaner` · Automated report from `arabic-survey-cleaner`.

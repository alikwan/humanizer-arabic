"""Tests for scripts/scan_ar.py. Run with: python3 -m unittest discover tests"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import scan_ar  # noqa: E402

SKILL = (ROOT / "SKILL.md").read_text(encoding="utf-8")
LISTS = scan_ar.watch_lists(SKILL)
COMPILED = scan_ar.compile_lists(LISTS)
FORM_PATTERNS = {8, 10, 19, 20, 21}


def pattern_sections() -> dict[int, str]:
    return {
        int(number): body
        for number, body in re.findall(r"(?ms)^### ([0-9]+)\. [^\n]*\n(.*?)(?=^### |^## |\Z)", SKILL)
    }


def example(section: str, label: str) -> str | None:
    """Return the first block quote after a label such as **قبل:** in a pattern."""
    found = re.search(rf"(?m)^\*\*{re.escape(label)}\*\*\n((?:>.*\n?)+)", section)
    if not found:
        return None
    return "\n".join(line[1:].strip() for line in found.group(1).splitlines())


class WatchListTests(unittest.TestCase):
    def test_every_scanned_pattern_has_a_list_or_a_form_check(self):
        for number in pattern_sections():
            if number in scan_ar.STRUCTURAL:
                continue
            with self.subTest(pattern=number):
                self.assertTrue(COMPILED.get(number) or number in FORM_PATTERNS)

    def test_meaning_after_bima3na_is_not_a_tell(self):
        self.assertIn("عبر", LISTS[28])
        self.assertNotIn("خلال", LISTS[28])
        self.assertNotIn("يجب ألا", LISTS[28])

    def test_before_example_fires_and_after_example_stays_silent(self):
        for number, section in pattern_sections().items():
            if number in scan_ar.STRUCTURAL:
                continue
            before, after = example(section, "قبل:"), example(section, "بعد:")
            with self.subTest(pattern=number):
                self.assertIsNotNone(before)
                self.assertIn(number, scan_ar.scan(before, COMPILED), before)
                self.assertNotIn(number, scan_ar.scan(after, COMPILED), after)

    def test_genuine_contrast_kept_in_pattern_1_stays_silent(self):
        kept = example(pattern_sections()[1], "يبقى (تقابل صادق):")
        self.assertNotIn(1, scan_ar.scan(kept, COMPILED))

    def test_heldout_list_is_not_in_the_skill_watch_lists(self):
        watched = scan_ar.normalize(" ".join(" ".join(items) for items in LISTS.values()))
        for item in scan_ar.HELDOUT:
            with self.subTest(item=item):
                self.assertIsNone(re.search(scan_ar.phrase_regex(item), watched))


class FalseAlarmTests(unittest.TestCase):
    """Three habits of human Arabic writing that a scanner must not flag."""

    def test_partial_diacritics(self):
        self.assertEqual(scan_ar.scan("كَتبَ الطالبُ رسالته إلى أستاذه، وانتظر الردّ أسبوعًا.", COMPILED), {})

    def test_long_chain_joined_with_wa(self):
        text = ("خرج الوفد من المطار ووصل إلى الفندق واستراح قليلًا ثم زار المتحف "
                "وتناول العشاء مع مضيفيه وعاد إلى غرفته في ساعة متأخرة.")
        self.assertEqual(scan_ar.scan(text, COMPILED), {})

    def test_kashida_in_hijri_year(self):
        self.assertEqual(scan_ar.scan("وُلد الشاعر سنة 1310 هـ في دمشق، وتوفي سنة 1385 هـ.", COMPILED), {})
        self.assertEqual(scan_ar.normalize("سنة 1445 هـ"), "سنة 1445 هـ")
        self.assertEqual(scan_ar.normalize("جـمـيل"), "جميل")


class FormTests(unittest.TestCase):
    def test_dash_between_numbers_is_a_range(self):
        self.assertEqual(scan_ar.form_hits("الأنماط §1–§5 والصفحات 10–12.")[8], 0)
        self.assertEqual(scan_ar.form_hits("تأخر المشروع — لكنه افتُتح.")[8], 1)

    def test_dashes_inside_code_are_ignored(self):
        self.assertEqual(scan_ar.form_hits("شغّل `rasd --version — check` أولًا.")[8], 0)


class FactTests(unittest.TestCase):
    def test_both_digit_systems_and_decimal_marks(self):
        result = scan_ar.facts("بلغ التضخم ٣٫٥٪ في 2024، وزار المعرض 1,850 شخصًا.",
                               "بلغ التضخم 3.5% في 2025، وزار المعرض ١٨٥٠ شخصًا.")
        self.assertEqual(result, {"dropped": ["2024"], "added": ["2025"]})


class KeptShareTests(unittest.TestCase):
    def test_kept_share(self):
        text = "افتُتح الجسر الجديد صباح الأحد. وحضر الافتتاح وزير النقل."
        self.assertEqual(scan_ar.kept_share(text, text), 1.0)
        self.assertEqual(scan_ar.kept_share(text, "افتتح الجسر الجديد صباح الأحد. وغاب عنه الوزير."), 0.5)
        self.assertEqual(scan_ar.kept_share(text, "نص آخر لا صلة له بالأول."), 0.0)


class LengthRatioTests(unittest.TestCase):
    def test_length_ratio_counts_prose_words(self):
        source = "افتتح النادي ملعبًا جديدًا لكرة السلة، والتسجيل مجاني للجميع."
        self.assertEqual(scan_ar.length_ratio(source, source), 1.0)
        self.assertAlmostEqual(scan_ar.length_ratio(source, "افتتح النادي ملعبًا جديدًا."), 4 / 9)
        self.assertAlmostEqual(scan_ar.length_ratio(source, "افتتح `make court` النادي ملعبًا جديدًا."), 4 / 9)


if __name__ == "__main__":
    unittest.main()

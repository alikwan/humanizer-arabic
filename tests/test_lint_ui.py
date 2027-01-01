"""اختبارات scripts/lint_ui.py. التشغيل: python3 -m unittest discover tests"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import lint_ui  # noqa: E402

DATA = ROOT / "tests" / "ui"
GLOSSARY = ROOT / "references" / "ui-glossary.csv"


def lint(ar, en=None, suffix=".json", *options):
    """يكتب النصين في ملفين مؤقتين، ويعيد نتائج الفاحص."""
    with tempfile.TemporaryDirectory() as folder:
        dump = lambda value: value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        path = Path(folder, "ar" + suffix)
        path.parent.mkdir(exist_ok=True)
        path.write_text(dump(ar), encoding="utf-8")
        command = [sys.executable, str(ROOT / "scripts" / "lint_ui.py"), str(path), "--json", *options]
        if en is not None:
            source = Path(folder, "en" + suffix)
            source.write_text(dump(en), encoding="utf-8")
            command += ["--en", str(source)]
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
        if result.returncode not in (0, 1) or result.stderr:
            raise AssertionError(result.stderr)
        return json.loads(result.stdout)[0]["findings"]


def rules(*args):
    return {(f["rule"], f["key"]) for f in lint(*args)}


class CleanFiles(unittest.TestCase):
    def test_approved_samples_have_no_findings(self):
        for name, source in (("case_ar.json", "case_en.json"), ("maintenance-module.json", None), ("turkish-10.csv", None)):
            with self.subTest(name):
                en = (DATA / source).read_text(encoding="utf-8") if source else None
                self.assertEqual(lint((DATA / name).read_text(encoding="utf-8"), en, Path(name).suffix), [])

    def test_recommended_texts_pass_their_own_linter(self):
        """ما تنصح به المراجع في عمود «اكتب» يجب أن يجتاز الفاحص."""
        for name in ("ui.md", "ui-patterns.md"):
            column, found = None, 0
            for line in (ROOT / "references" / name).read_text(encoding="utf-8").splitlines():
                cells = [c.strip() for c in line.strip("|").split("|")] if line.startswith("|") else None
                if not cells:
                    column = None
                elif column is None:
                    column = cells.index("اكتب") if "اكتب" in cells else -1
                elif column >= 0 and not set(cells[0]) <= {"-", " "}:
                    found += 1
                    with self.subTest(text=cells[column]):
                        self.assertEqual(lint({"text": cells[column]}), [])
            self.assertGreater(found, 5, name)


class Plurals(unittest.TestCase):
    FORMS = ["لا فواتير", "فاتورة واحدة", "فاتورتان", "{{count}} فواتير", "{{count}} فاتورة", "{{count}} فاتورة"]
    EN = {"inv_one": "{{count}} invoice", "inv_other": "{{count}} invoices"}

    def test_i18next_suffixes(self):
        ar = {f"inv_{c}": f for c, f in zip(lint_ui.CATS, self.FORMS)}
        self.assertEqual(rules(ar, self.EN), set())
        del ar["inv_two"]
        self.assertEqual(rules(ar, self.EN), {("E06", "inv")})

    def test_plural_form_must_keep_the_number(self):
        ar = {f"inv_{c}": f for c, f in zip(lint_ui.CATS, self.FORMS)}
        ar["inv_few"] = "فواتير"
        self.assertEqual(rules(ar, self.EN), {("E09", "inv_few")})

    def test_po(self):
        head = 'msgid "%d invoice"\nmsgid_plural "%d invoices"\n'
        body = [f'msgstr[{i}] "{f.replace("{{count}}", "%d")}"' for i, f in enumerate(self.FORMS)]
        self.assertEqual(rules(head + "\n".join(body), None, ".po"), set())
        self.assertEqual(rules(head + "\n".join(body[:2]), None, ".po"), {("E06", "%d invoice")})
        self.assertEqual(rules(head + 'msgstr[0] ""\nmsgstr[1] ""', None, ".po"), {("W32", "%d invoice")})

    def test_laravel_pipe(self):
        forms = "|".join(f.replace("{{count}}", ":count") for f in self.FORMS)
        en = {"n": "{0} No invoices|{1} One invoice|[2,*] :count invoices"}
        self.assertEqual(rules({"n": forms}, en), set())
        self.assertEqual(rules({"n": "فاتورة|:count فواتير"}, en), {("E06", "n")})

    def test_icu(self):
        en = {"n": "{count, plural, one {# invoice} other {# invoices}} for {name}"}
        ar = "{count, plural, zero {لا فواتير} one {فاتورة} two {فاتورتان} few {# فواتير} many {# فاتورة} other {# فاتورة}}"
        self.assertEqual(rules({"n": ar + " للعميل {name}"}, en), set())
        self.assertEqual(rules({"n": ar}, en), {("E09", "n")})
        self.assertEqual(rules({"n": "{count, plural, one {فاتورة} other {# فواتير}} للعميل {name}"}, en), {("E06", "n")})

    def test_one_form_for_every_number(self):
        self.assertEqual(rules({"n": "لديك :count فاتورة"}), {("E07", "n")})


class SourceComparison(unittest.TestCase):
    def test_missing_extra_and_untranslated_keys(self):
        en = {"save": "Save", "print": "Print", "docs": "Read the guide", "url": "https://example.com"}
        ar = {"save": "حفظ", "docs": "Read the guide", "url": "https://example.com", "prnt": "طباعة"}
        self.assertEqual(rules(ar, en), {("E15", "print"), ("W31", "prnt"), ("W32", "docs")})

    def test_placeholders_and_tags(self):
        en = {"a": "Hello :name", "b": "Read the <a href='#'>terms</a>", "c": "Starts at 10:30"}
        ar = {"a": "مرحبًا :name", "b": "اقرأ <a href='#'>الشروط</a>", "c": "يبدأ في 10:30"}
        self.assertEqual(rules(ar, en), set())
        self.assertEqual(rules({**ar, "a": "مرحبًا :اسم", "b": "اقرأ الشروط"}, en), {("E09", "a"), ("E16", "b")})

    def test_android_strings(self):
        en = '<resources><string name="hi">Hi <b>%1$s</b></string></resources>'
        ar = '<resources><string name="hi">مرحبًا %1$s</string></resources>'
        self.assertEqual(rules(ar, en, ".xml"), {("E16", "hi")})


class Language(unittest.TestCase):
    def test_passive_verbs(self):
        passive = "حُفظت حُذف رُحِّلت أُنشئ أُرسل أُسند اعتُمد استُلمت يُحدَّث يُحذف ستُحذف يُستخدم تُسجَّل يُعرض نُقل عُدِّلت وتُحذف يُسمح يُضاف عُلّق بُدّل أُنهيت نُفّذت يُفحص تُؤخذ"
        active = "مُرحَّلة المُنشئ يُمكنك مُسنَد أُخرى عُدّ تعذّر تغيّر المورِّد يحدّث دُفعة نُسخة انتقل محفوظة يُحدِّث"
        self.assertEqual([w for w in passive.split() if not lint_ui.passive_words(w)[0]], [])
        self.assertEqual([w for w in active.split() if lint_ui.passive_words(w)[0]], [])

    def test_generated_arabic(self):
        cases = {
            "W01": "قم بتحديد المستودع",
            "W03": "تم حفظ الفاتورة بنجاح",
            "W05": "أدخل كلمة المرور الخاصة بك",
            "W08": "هل أنت متأكد من حذف العميل؟",
            "W33": "تمت إضافة العميل 🎉",
            "W34": "عذرًا، انقطع الاتصال",
            "W35": "تم التعديل بواسطة {user}",
            "W36": "تحديد التذكرة كمحلولة",
            "W37": "+ عميل جديد",
            "W38": "مسودة — لن تظهر على الموقع",
            "W39": "النظام اللي يرتّب اتصالاتك",
        }
        for rule, text in cases.items():
            with self.subTest(rule):
                self.assertIn((rule, "t"), rules({"t": text}))
        self.assertIn(("E10", "t"), rules({"t": "بسبب تاريخ"}, {"t": "Due Date"}))


    def test_correct_text_passes(self):
        # إنذارات كاذبة ظهرت في لوحة إدارة حقيقية.
        for text in ("REDIS_HOST و REDIS_PORT مطلوبان", "وبقي %d كما هو", "كل إجراء، ومن قام به ومتى",
                     "تحديد كمية الطلب", "واو العطف", "لم يتم الاتصال بعد", "تم تغيير الحالة إلى «تم الوفاء»", "تم النسخ ✓", "مالك المعرض", "تحديد كل العناصر", "INV-2026-0042 — مدفوعة"):
            with self.subTest(text):
                self.assertEqual(rules({"t": text}), set())

    def test_source_code(self):
        code = """<?php
// تعليق حُذف منه شيء
$a = 'حُفظت الفاتورة';
/* حُذف
   السطر */
$b = "بقي {$days} يوم"; $c = $row['status'] ?? 'مدفوعة';
$seo = ['keywords' => 'برنامج مخازن, نظام مبيعات'];
?><p>{{-- نُقل --}}</p><p>اختر {{ $name }} من القائمة</p>
"""
        found = {(f["rule"], f["key"].rsplit(":", 1)[1]) for f in lint(code, None, "/Actions.php")}
        self.assertEqual(found, {("P01", "3"), ("E07", "6")})

    def test_comparisons_are_not_text(self):
        code = "if (a > 0) { const x = null; label('المبلغ') } else if (b < 3) {}"
        found = [text for _, _, text in self.read(code, ".js")]
        self.assertEqual(found, ["المبلغ"])

    def read(self, code, suffix):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "a" + suffix)
            path.write_text(code, encoding="utf-8")
            return lint_ui.load(str(path))

    def test_arrows_are_not_tags(self):
        findings = lint("<script>const f = () => g(a, 0)\nok('تم حفظ الملف.', { title: 'تم الحفظ' })</script>", None, ".vue")
        self.assertEqual(findings, [])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "a.blade.php")
            path.write_text("<td class=\"x\">@if($d) {{ money($d->total) }} @else غير متوفر @endif</td>", encoding="utf-8")
            self.assertEqual([e[2] for e in lint_ui.read_code(str(path))], ["{{ money($d->total) }} غير متوفر"])

    def test_forms_chosen_by_code(self):
        pair = "const a = n < 11\n ? `${n} رسائل جديدة`\n : `${n} رسالة جديدة`"
        self.assertEqual(lint(pair, None, ".js"), [])
        other = "const a = `${n} رسائل جديدة`\nconst b = `${n} محاولة جديدة`"
        self.assertEqual([f["rule"] for f in lint(other, None, ".js")], ["E07", "E07"])

    def test_system_as_actor_everywhere(self):
        many = {f"k{i}": f"يرسل النظام الإشعار {i}" for i in range(6)}
        self.assertIn("W40", [f["rule"] for f in lint(many)])
        past = {f"k{i}": f"ألغاه النظام في {i}" for i in range(6)}
        self.assertIn("W40", [f["rule"] for f in lint(past)])
        few = {**{f"k{i}": "تنبيه تشغيل النظام" for i in range(6)}, "a": "يرسل النظام الإشعار"}
        self.assertNotIn("W40", [f["rule"] for f in lint(few)])

    def test_whole_lines(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "a.vue")
            path.write_text("<!-- تعليق -->\n<p class=\"x\">بقي <b>{{ n }}</b> من الحد</p>\n", encoding="utf-8")
            result = subprocess.run([sys.executable, str(ROOT / "scripts" / "lint_ui.py"), folder, "--lines"],
                                    capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.stdout.strip(), f"{path}:2: <p>بقي <b>{{{{ n }}}}</b> من الحد</p>")

    def test_excluded_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("orders", "orders-old"):
                Path(folder, name).mkdir()
                Path(folder, name, "a.php").write_text("<?php $a = 'الطلب';", encoding="utf-8")
            command = [sys.executable, str(ROOT / "scripts" / "lint_ui.py"), folder, "--dump", "--exclude", str(Path(folder, "orders"))]
            output = subprocess.run(command, capture_output=True, text=True, encoding="utf-8").stdout
        self.assertEqual(output.count("الطلب"), 1)
        self.assertIn("orders-old", output)

    def test_chosen_words(self):
        texts = ["وكيل جديد", "للوكلاء", "التوكيل", "الموظف", "مُوظف آخر"]
        counts = lint_ui.count_words([("", "", text) for text in texts], "وكيل,وكلاء|موظف")
        self.assertEqual(counts, [("وكيل", 2), ("موظف", 2)])

    def test_rival_terms(self):
        texts = ["عميل جديد", "صفحة العميل", "نسخة الزبون", "للزبون", "فاتورة متأخرة", "طلب متأخر"]
        rows = [{"en": "Customer", "ar": "عميل", "iraq": "زبون"}, {"en": "Overdue", "ar": "متأخرة", "accept": "متأخر"}]
        self.assertEqual(lint_ui.rivals([("", "", text) for text in texts], rows), [("Customer", [("عميل", 2), ("زبون", 2)])])


class Glossary(unittest.TestCase):
    ROWS = list(csv.DictReader(GLOSSARY.open(encoding="utf-8")))

    def test_terms_are_unique_and_consistent(self):
        names = [row["en"].lower() for row in self.ROWS]
        self.assertEqual(len(names), len(set(names)))
        for row in self.ROWS:
            good = {row["ar"], *row["accept"].split("|"), *row["iraq"].split("|")} - {""}
            bad = {*row["reject"].split("|"), *row["avoid"].split("|")}
            self.assertFalse(good & bad, row["en"])

    def test_approved_terms_pass(self):
        for finding in lint({row["en"]: row["ar"] for row in self.ROWS}):
            self.fail(f"{finding['key']}: {finding['text']} ({finding['rule']})")


if __name__ == "__main__":
    unittest.main()

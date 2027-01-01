"""اختبارات أداة الاستبدال: لا تكتب شيئًا إذا خالف عدد ما كان متوقعًا."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class Replace(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        (self.root / "views").mkdir()
        (self.root / "tests").mkdir()
        self.view = self.root / "views" / "a.blade.php"
        self.view.write_bytes("<p>الوكيل</p>\r\n<p>اسم الوكيل</p>\r\n<b>فشل الحفظ</b>".encode())
        (self.root / "tests" / "ATest.php").write_text(
            "$r->assertSee('فشل الحفظ');\n$r->assertDontSee('الوكيل');\n", encoding="utf-8")

    def run_tool(self, changes, *options):
        (self.root / "changes.txt").write_text(changes, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "replace_ui.py"), "changes.txt", *options],
            cwd=self.root, capture_output=True, text=True, encoding="utf-8")

    GOOD = "# مصطلحات\n@views\nالوكيل => الموظف x2\nفشل الحفظ => تعذّر الحفظ\n"

    def test_dry_run_writes_nothing(self):
        before = self.view.read_bytes()
        result = self.run_tool(self.GOOD)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.view.read_bytes(), before)

    def test_write_keeps_line_endings(self):
        self.assertEqual(self.run_tool(self.GOOD, "--write").returncode, 0)
        self.assertEqual(self.view.read_bytes().decode(), "<p>الموظف</p>\r\n<p>اسم الموظف</p>\r\n<b>تعذّر الحفظ</b>")

    def test_one_wrong_count_stops_everything(self):
        before = self.view.read_bytes()
        result = self.run_tool("@views\nفشل الحفظ => تعذّر الحفظ\nالوكيل => الموظف\n", "--write")
        self.assertEqual(result.returncode, 1)
        self.assertIn("في 2، والمتوقع 1", result.stdout)
        self.assertEqual(self.view.read_bytes(), before)

    def test_tests_that_need_attention(self):
        output = self.run_tool(self.GOOD, "--tests", "tests").stdout
        self.assertIn("[نص قديم]", output)
        self.assertIn("[تأكيد غياب، ينجح بلا فحص]", output)

    def test_wrong_count_shows_each_place(self):
        (self.root / "views" / "b.vue").write_text("<!-- بطاقة الوكيل -->\n<p>الوكيل</p>", encoding="utf-8")
        output = self.run_tool("@views/b.vue\nالوكيل => الموظف\n").stdout
        self.assertIn("b.vue:1 [تعليق]:", output)
        self.assertIn("b.vue:2: ", output)

    def test_write_tests(self):
        path = self.root / "tests" / "ATest.php"
        path.write_text("$r->assertSee('فشل الحفظ');\n$r->assertDontSee('الوكيل');\n$r->assertSee('الوكيلان');\n", encoding="utf-8")
        before = path.read_bytes()
        self.assertEqual(self.run_tool("@views\nالوكيل => الموظف\n", "--write", "--write-tests", "tests").returncode, 1)
        self.assertEqual(path.read_bytes(), before)
        self.assertNotEqual(self.run_tool(self.GOOD, "--write-tests", "tests").returncode, 0)
        output = self.run_tool(self.GOOD, "--write", "--write-tests", "tests").stdout
        self.assertEqual(path.read_text(encoding="utf-8"),
                         "$r->assertSee('تعذّر الحفظ');\n$r->assertDontSee('الوكيل');\n$r->assertSee('الوكيلان');\n")
        self.assertIn("[تم تحديثه]", output)
        self.assertIn("[تأكيد غياب، ينجح بلا فحص]", output)
        self.assertIn("[يحتاج إلى تحديث بيدك]", output)

    def test_write_tests_when_the_old_text_starts_with_punctuation(self):
        (self.root / "views" / "b.vue").write_text("<p>{{ why }}. وأُغلق الطلب</p>", encoding="utf-8")
        path = self.root / "tests" / "b.test.mjs"
        path.write_text("check(line, 'دفع المدين. وأُغلق الطلب')", encoding="utf-8")
        self.run_tool("@views/b.vue\n. وأُغلق الطلب => . وانتهى الطلب\n", "--write", "--write-tests", "tests")
        self.assertEqual(path.read_text(encoding="utf-8"), "check(line, 'دفع المدين. وانتهى الطلب')")

    def test_bad_input_is_refused(self):
        for changes in ("الوكيل => الموظف", "@missing\nأ => ب", "@views\nالوكيل الموظف"):
            with self.subTest(changes):
                self.assertNotEqual(self.run_tool(changes, "--write").returncode, 0)


if __name__ == "__main__":
    unittest.main()

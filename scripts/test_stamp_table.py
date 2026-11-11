"""Offline tests for the document-table version stamping."""

import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import stamp_table  # noqa: E402
from stamp_table import (beijing_date, normalize_version, stamp,  # noqa: E402
                         stamp_page, version_from_cover)

ROW = ("| Arm user guide | Unpacking and mounting | V1.1 · 2026-11-04 | "
       "📎 [LITEARM-SE-user-guide.pdf](files/LITEARM-SE-user-guide.pdf) |")


class VersionFromCoverTest(unittest.TestCase):
    def test_chinese_cover(self):
        self.assertEqual(version_from_cover("版本：V1.1\n日期：2026 年 11 月 4 日"),
                         "V1.1")

    def test_english_cover(self):
        self.assertEqual(version_from_cover("Version 1.1\n4 November 2026"),
                         "V1.1")

    def test_english_cover_with_colon_and_v(self):
        self.assertEqual(version_from_cover("Version: V1.0.3\nDate: November 5, 2026"),
                         "V1.0.3")

    def test_a_drawing_has_no_version(self):
        self.assertIsNone(version_from_cover("3.4 / 6.6 mm slot dimensions"))

    def test_a_missing_V_is_added(self):
        self.assertEqual(normalize_version("2.0"), "V2.0")
        self.assertEqual(normalize_version("V2.0"), "V2.0")


class BeijingDateTest(unittest.TestCase):
    def test_a_morning_utc_commit_stays_on_the_same_day(self):
        self.assertEqual(beijing_date("2026-11-10T05:46:51Z"), "2026-11-10")

    def test_an_evening_utc_commit_is_the_next_day_in_beijing(self):
        self.assertEqual(beijing_date("2026-11-10T18:30:00Z"), "2026-11-11")

    def test_an_offset_stamp_is_converted_too(self):
        self.assertEqual(beijing_date("2026-11-10T20:00:00+08:00"), "2026-11-10")


class StampPageTest(unittest.TestCase):
    def test_the_version_cell_is_rewritten(self):
        text, count = stamp_page(ROW, "LITEARM-SE-user-guide.pdf", "V1.1",
                                 "2026-11-11")
        self.assertEqual(count, 1)
        self.assertIn("V1.1 · 2026-11-11", text)
        self.assertNotIn("2026-11-04", text)

    def test_a_cover_without_a_version_keeps_the_cell_version(self):
        text, count = stamp_page(ROW, "LITEARM-SE-user-guide.pdf", None,
                                 "2026-11-11")
        self.assertEqual(count, 1)
        self.assertIn("V1.1 · 2026-11-11", text)

    def test_a_newer_version_on_the_cover_wins(self):
        text, _ = stamp_page(ROW, "LITEARM-SE-user-guide.pdf", "V1.2",
                             "2026-11-11")
        self.assertIn("V1.2 · 2026-11-11", text)

    def test_a_row_without_a_version_cell_is_left_alone(self):
        line = "| a | [x.pdf](files/x.pdf) |"
        text, count = stamp_page(line, "x.pdf", "V1.1", "2026-11-11")
        self.assertEqual((text, count), (line, 0))

    def test_other_rows_are_untouched(self):
        other = "| Product manual | Hardware | V1.0.4 · 2026-10-16 | " \
                "📎 [a.pdf](files/a.pdf) |"
        text, count = stamp_page(other + "\n" + ROW,
                                 "LITEARM-SE-user-guide.pdf", "V1.1", "2026-11-11")
        self.assertEqual(count, 1)
        self.assertIn(other, text)

    def test_a_link_in_prose_is_not_a_table_row(self):
        text, count = stamp_page("[the guide](files/LITEARM-SE-user-guide.pdf)",
                                 "LITEARM-SE-user-guide.pdf", "V1.1", "2026-11-11")
        self.assertEqual(count, 0)


class StampTest(unittest.TestCase):
    """`stamp()` rewrites the page files and reports what it touched."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        os.makedirs(os.path.join(self.root, "pages"))
        os.makedirs(os.path.join(self.root, "files"))
        with open(os.path.join(self.root, "files", "LITEARM-SE-user-guide.pdf"),
                  "wb") as handle:
            handle.write(b"%PDF-1.4 not really")
        with open(os.path.join(self.root, "pages", "page.md"), "w",
                  encoding="utf-8") as handle:
            handle.write(ROW + "\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_changed_page_is_written(self):
        spec = {"repo": "o/r", "path": "a.pdf"}
        with mock.patch.object(stamp_table, "last_change",
                               return_value="2026-11-11"):
            changed = stamp(self.root, "LITEARM-SE-user-guide.pdf", spec)
        self.assertEqual(changed,
                         [os.path.join(self.root, "pages", "page.md")])
        with open(changed[0], encoding="utf-8") as handle:
            self.assertIn("V1.1 · 2026-11-11", handle.read())

    def test_a_dry_run_writes_nothing(self):
        spec = {"repo": "o/r", "path": "a.pdf"}
        with mock.patch.object(stamp_table, "last_change",
                               return_value="2026-11-11"):
            stamp(self.root, "LITEARM-SE-user-guide.pdf", spec, dry_run=True)
        with open(os.path.join(self.root, "pages", "page.md"),
                  encoding="utf-8") as handle:
            self.assertIn("2026-11-04", handle.read())

    def test_a_release_entry_is_skipped(self):
        spec = {"repo": "o/r", "release": "latest", "asset": "a.exe"}
        self.assertEqual(stamp(self.root, "a.pdf", spec), [])

    def test_an_unlinkable_file_changes_nothing(self):
        spec = {"repo": "o/r", "path": "a.pdf"}
        self.assertEqual(stamp(self.root, "missing.pdf", spec), [])


if __name__ == "__main__":
    unittest.main()

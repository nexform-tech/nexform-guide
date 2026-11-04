"""Offline tests for the file manifest validation."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sync_files import validate  # noqa: E402


class ValidateTest(unittest.TestCase):
    def test_path_source(self):
        entries = validate({"a.pdf": {"repo": "o/r", "path": "docs/a.pdf"}})
        self.assertIn("a.pdf", entries)

    def test_release_source(self):
        entries = validate({"a.exe": {"repo": "o/r", "release": "v1",
                                      "asset": "a.exe"}})
        self.assertIn("a.exe", entries)

    def test_local_name_must_be_plain(self):
        with self.assertRaises(ValueError):
            validate({"../a.pdf": {"repo": "o/r", "path": "a.pdf"}})
        with self.assertRaises(ValueError):
            validate({"dir/a.pdf": {"repo": "o/r", "path": "a.pdf"}})

    def test_repo_must_be_owner_name(self):
        with self.assertRaises(ValueError):
            validate({"a.pdf": {"repo": "a.pdf", "path": "a.pdf"}})

    def test_exactly_one_source_kind(self):
        with self.assertRaises(ValueError):
            validate({"a.pdf": {"repo": "o/r", "path": "a.pdf", "release": "v1"}})
        with self.assertRaises(ValueError):
            validate({"a.pdf": {"repo": "o/r"}})

    def test_release_needs_an_asset(self):
        with self.assertRaises(ValueError):
            validate({"a.exe": {"repo": "o/r", "release": "v1"}})

    def test_empty_manifest_is_refused(self):
        with self.assertRaises(ValueError):
            validate({})


if __name__ == "__main__":
    unittest.main()

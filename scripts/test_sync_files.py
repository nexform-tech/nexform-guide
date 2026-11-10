"""Offline tests for the file manifest validation."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sync_files import pick_asset, source_url, validate  # noqa: E402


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


def asset(name, url="u"):
    return {"name": name, "url": url}


class SourceUrlTest(unittest.TestCase):
    """A path entry is fetched from raw, which returns the blob unchanged.

    The contents API re-encodes a blob that is not valid UTF-8 as UTF-8 of its
    Latin-1 reading — a STEP export whose header carries a GBK part name came
    back 228 bytes longer than the file in the repository, and the sync
    committed it.
    """

    def test_a_path_entry_uses_raw(self):
        url = source_url({"repo": "o/r", "path": "drawings/a b.pdf"})
        self.assertEqual(
            "https://raw.githubusercontent.com/o/r/main/drawings/a%20b.pdf", url)

    def test_a_chinese_path_is_percent_encoded(self):
        url = source_url({"repo": "o/r", "path": "立式立柱模型文件.STEP"})
        self.assertTrue(url.endswith("/o/r/main/" +
                                     "%E7%AB%8B%E5%BC%8F%E7%AB%8B%E6%9F%B1"
                                     "%E6%A8%A1%E5%9E%8B%E6%96%87%E4%BB%B6.STEP"))


class PickAssetTest(unittest.TestCase):
    def test_exact_name_wins(self):
        spec = {"release": "v1", "asset": "app.exe"}
        self.assertEqual(
            pick_asset("app.exe", spec,
                       [asset("app.exe"), asset("app-1.exe")])["name"], "app.exe")

    def test_a_pattern_selects_the_only_match(self):
        spec = {"release": "latest", "asset": "app_*_amd64.deb"}
        chosen = pick_asset("app.deb", spec, [asset("app_0.24.4_amd64.deb"),
                                              asset("app_0.24.4_amd64.deb.sha256")])
        self.assertEqual(chosen["name"], "app_0.24.4_amd64.deb")

    def test_no_match_is_an_error(self):
        spec = {"release": "v1", "asset": "app-*-arm64.deb"}
        with self.assertRaises(ValueError) as caught:
            pick_asset("app.deb", spec, [asset("app-1_amd64.deb")])
        self.assertIn("has no asset", str(caught.exception))

    def test_an_ambiguous_pattern_is_an_error(self):
        spec = {"release": "latest", "asset": "app-*.deb"}
        with self.assertRaises(ValueError) as caught:
            pick_asset("app.deb", spec, [asset("app-1_amd64.deb"),
                                         asset("app-2_amd64.deb")])
        self.assertIn("matches 2 assets", str(caught.exception))


if __name__ == "__main__":
    unittest.main()

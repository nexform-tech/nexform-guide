"""Offline tests for the file manifest validation."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sync_files import pick_asset, validate  # noqa: E402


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

"""Offline tests for the export helpers."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from export import front_matter, heading_shift, image_extension  # noqa: E402


class ImageExtensionTest(unittest.TestCase):
    def test_png(self):
        self.assertEqual(image_extension(b"\x89PNG\r\n\x1a\n" + b"rest"), "png")

    def test_jpeg(self):
        self.assertEqual(image_extension(b"\xff\xd8\xff\xe0" + b"rest"), "jpg")

    def test_webp(self):
        self.assertEqual(image_extension(b"RIFF\x00\x00\x00\x00WEBPVP8 "), "webp")

    def test_unknown_falls_back_to_bin(self):
        self.assertEqual(image_extension(b"%PDF-1.7"), "bin")


class FrontMatterTest(unittest.TestCase):
    def test_doc_id_and_wiki_node(self):
        page = {"title": "LiteGrip 文档中心", "doc_id": "OKQBdKSXIoWrIlxYmrzcWNVVnDf",
                "wiki_node": "WvSiwg83vioGP5k5KfncDmWhnUf"}
        self.assertEqual(
            front_matter(page),
            "---\ntitle: LiteGrip 文档中心\ndoc_id: OKQBdKSXIoWrIlxYmrzcWNVVnDf\n"
            "wiki_node: WvSiwg83vioGP5k5KfncDmWhnUf\nheading_shift: 0\n---",
        )

    def test_wiki_node_is_optional(self):
        page = {"title": "x", "doc_id": "y"}
        self.assertEqual(
            front_matter(page, -1), "---\ntitle: x\ndoc_id: y\nheading_shift: -1\n---"
        )


class HeadingShiftTest(unittest.TestCase):
    def test_page_starting_at_heading1_needs_no_shift(self):
        blocks = [{"block_type": 3}, {"block_type": 4}]
        self.assertEqual(heading_shift(blocks), 0)

    def test_page_starting_at_heading2_shifts_up(self):
        blocks = [{"block_type": 4}, {"block_type": 4}]
        self.assertEqual(heading_shift(blocks), -1)

    def test_page_without_headings(self):
        self.assertEqual(heading_shift([{"block_type": 2}]), 0)


if __name__ == "__main__":
    unittest.main()

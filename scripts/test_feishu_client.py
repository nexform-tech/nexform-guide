"""Offline tests for the Feishu client's media upload."""

import io
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import feishu_client  # noqa: E402
from feishu_client import FeishuClient  # noqa: E402


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class UploadTest(unittest.TestCase):
    def client(self):
        client = FeishuClient(app_id="id", app_secret="secret")
        client.token = lambda: "token"
        return client

    def test_small_file_uses_upload_all(self):
        client = self.client()
        calls = []

        def fake_urlopen(req, timeout=None):
            calls.append(req.full_url)
            return Response(b'{"code": 0, "data": {"file_token": "tok"}}')

        with mock.patch.object(feishu_client.urllib.request, "urlopen",
                               fake_urlopen):
            token = client.upload_media("a.pdf", b"x", "docx_file", "node")
        self.assertEqual(token, "tok")
        self.assertEqual(calls, [feishu_client.BASE
                                 + "/drive/v1/medias/upload_all"])

    def test_large_file_uploads_in_four_megabyte_parts(self):
        client = self.client()
        prepared = {"upload_id": "up",
                    "block_size": feishu_client.UPLOAD_BLOCK}
        with mock.patch.object(
                client, "request",
                side_effect=[{"code": 0, "data": prepared},
                             {"code": 0, "data": {"file_token": "tok"}}],
        ) as request:
            posted = []

            def fake_post_form(path, fields, file_name, data, timeout=120):
                posted.append((path, dict(fields), len(data)))
                return {"code": 0, "data": {}}

            with mock.patch.object(client, "_post_form", fake_post_form):
                token = client.upload_media(
                    "big.exe", b"x" * (feishu_client.UPLOAD_ALL_LIMIT + 1),
                    "docx_file", "node")

        self.assertEqual(token, "tok")
        self.assertEqual([part[0] for part in posted],
                         ["/drive/v1/medias/upload_part"] * 6)
        self.assertEqual([part[1]["seq"] for part in posted],
                         ["0", "1", "2", "3", "4", "5"])
        self.assertEqual(sum(part[2] for part in posted),
                         feishu_client.UPLOAD_ALL_LIMIT + 1)
        prepare = request.call_args_list[0].kwargs["body"]
        self.assertEqual(prepare["size"], feishu_client.UPLOAD_ALL_LIMIT + 1)
        finish = request.call_args_list[1].kwargs["body"]
        self.assertEqual((finish["upload_id"], finish["block_num"]),
                         ("up", 6))


if __name__ == "__main__":
    unittest.main()

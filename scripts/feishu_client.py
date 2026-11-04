"""Minimal Feishu docx client used by the export and publish scripts.

Credentials come from the environment, never from a file in the repository:

    FEISHU_APP_ID, FEISHU_APP_SECRET

Both the export and the publish workflow use a tenant access token. The tenant
application has to be added to each document in the Feishu UI first; it can write
documents it can reach but cannot create or move wiki nodes.
"""

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://open.feishu.cn/open-apis"


class FeishuError(RuntimeError):
    """An API call returned a non-zero code or an HTTP error."""


class FeishuClient:
    def __init__(self, app_id=None, app_secret=None):
        self.app_id = app_id or os.environ.get("FEISHU_APP_ID", "")
        self.app_secret = app_secret or os.environ.get("FEISHU_APP_SECRET", "")
        if not self.app_id or not self.app_secret:
            raise SystemExit(
                "FEISHU_APP_ID and FEISHU_APP_SECRET must be set in the environment"
            )
        self._token = None
        self._token_time = 0.0

    def token(self):
        """Tenant token, refreshed before its two-hour lifetime runs out."""
        if self._token and time.time() - self._token_time < 6000:
            return self._token
        body = json.dumps(
            {"app_id": self.app_id, "app_secret": self.app_secret}
        ).encode("utf-8")
        req = urllib.request.Request(
            BASE + "/auth/v3/tenant_access_token/internal",
            data=body,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
        if data.get("code") != 0:
            raise FeishuError("token request failed: %s" % data)
        self._token = data["tenant_access_token"]
        self._token_time = time.time()
        return self._token

    def request(self, method, path, params=None, body=None, raw=False):
        url = BASE + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = {"Authorization": "Bearer " + self.token()}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json; charset=utf-8"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                payload = resp.read()
        except urllib.error.HTTPError as exc:
            payload = exc.read()
            if not raw:
                try:
                    return json.loads(payload)
                except ValueError:
                    pass
            raise FeishuError("HTTP %s: %s" % (exc.code, payload[:500]))
        if raw:
            return payload
        return json.loads(payload)

    def get(self, path, **params):
        return self.request("GET", path, params=params)

    def list_blocks(self, document_id):
        """Every block of a document, in document order."""
        items = []
        page_token = None
        while True:
            params = {"page_size": 500, "document_revision_id": -1}
            if page_token:
                params["page_token"] = page_token
            data = self.get("/docx/v1/documents/%s/blocks" % document_id, **params)
            payload = data.get("data", {})
            items.extend(payload.get("items", []))
            page_token = payload.get("page_token")
            if not payload.get("has_more"):
                return items

    def download_media(self, file_token):
        return self.request(
            "GET", "/drive/v1/medias/%s/download" % file_token, raw=True
        )

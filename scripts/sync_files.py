#!/usr/bin/env python3
"""Copy the PDFs and installers in `files/` from the repositories that own them.

`files.yaml` maps each local file to a source repository and path, or to a
release asset. The release can be a tag (`v1.2.3`) or `latest`, and the asset
can be a shell-style pattern (`app-*-amd64.deb`), which lets a local name
without a version track every release. The script downloads the bytes, writes
only what changed, and leaves everything else alone, so a scheduled run
produces no commit until a source file changes.

Usage:
    python3 scripts/sync_files.py [--dry-run] [--only NAME]

Set GITHUB_TOKEN to raise the API rate limit; the sources are public.
"""

import argparse
import fnmatch
import hashlib
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import stamp_table

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"
MANIFEST = os.path.join(ROOT, "files.yaml")


def load_manifest(path=MANIFEST):
    import yaml

    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)["files"]


def validate(entries):
    """Reject a manifest that cannot be synced unambiguously."""
    if not isinstance(entries, dict) or not entries:
        raise ValueError("files.yaml must map local names to sources")
    for name, spec in entries.items():
        if "/" in name or "\\" in name or name in (".", ".."):
            raise ValueError("%r: local name must be a plain file name" % name)
        if not isinstance(spec, dict):
            raise ValueError("%r: source must be a mapping" % name)
        repo = spec.get("repo") or ""
        if repo.count("/") != 1:
            raise ValueError("%r: repo must be owner/name" % name)
        has_path = bool(spec.get("path"))
        has_release = bool(spec.get("release"))
        if has_path == has_release:
            raise ValueError("%r: set exactly one of path or release" % name)
        if has_release and not spec.get("asset"):
            raise ValueError("%r: a release source needs an asset" % name)
    return entries


def _fetch(url, accept, token, attempts=3):
    """Download one URL; large files over this link sometimes stop short."""
    headers = {"Accept": accept, "User-Agent": "nexform-guide-sync"}
    if token:
        headers["Authorization"] = "Bearer " + token
    last = None
    for attempt in range(attempts):
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                return response.read()
        except (http.client.HTTPException, urllib.error.URLError) as error:
            last = error
            time.sleep(2 * (attempt + 1))
    raise last


def pick_asset(name, spec, assets):
    """The one asset a manifest entry names, by exact name or pattern."""
    wanted = spec["asset"]
    exact = [item for item in assets if item.get("name") == wanted]
    if exact:
        return exact[0]
    matches = [item for item in assets if fnmatch.fnmatchcase(item.get("name", ""), wanted)]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise ValueError("%s: release %s has no asset %s"
                         % (name, spec["release"], wanted))
    raise ValueError("%s: release %s asset pattern %s matches %d assets: %s"
                     % (name, spec["release"], wanted, len(matches),
                        ", ".join(item["name"] for item in matches)))


def source_url(spec):
    """The URL that serves the bytes a `path` entry names, at `main`.

    This is raw.githubusercontent.com, not the contents API. The contents API
    hands a blob back as text when the path looks like text, and re-encodes
    anything that is not valid UTF-8: every high byte becomes the two-byte
    UTF-8 spelling of the same Latin-1 code point. A SolidWorks STEP export
    carries the part name in its header in the system code page — 总装配体 as
    GBK, which is not UTF-8 — so the API returned it mangled and 228 bytes
    longer than the file in the repository, without an error. Raw serves the
    blob and nothing else.
    """
    return "%s/%s/main/%s" % (RAW, spec["repo"], urllib.parse.quote(spec["path"]))


def fetch(name, spec, token):
    """Return the bytes a manifest entry points at."""
    repo = spec["repo"]
    if spec.get("path"):
        return _fetch(source_url(spec), "application/octet-stream", token)
    if spec["release"] == "latest":
        url = "%s/repos/%s/releases/latest" % (API, repo)
    else:
        url = "%s/repos/%s/releases/tags/%s" % (
            API, repo, urllib.parse.quote(spec["release"]))
    metadata = _fetch(url, "application/vnd.github+json", token)
    asset = pick_asset(name, spec, json.loads(metadata).get("assets", []))
    return _fetch(asset["url"], "application/octet-stream", token)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def sync(entries, token="", dry_run=False, only=None, stamp_tables=True):
    """Download every entry and write the ones whose bytes changed."""
    updated = unchanged = 0
    for name, spec in entries.items():
        if only and name != only:
            continue
        data = fetch(name, spec, token)
        path = os.path.join(ROOT, "files", name)
        if os.path.isfile(path):
            with open(path, "rb") as handle:
                if _sha(handle.read()) == _sha(data):
                    unchanged += 1
                    print("%s: up to date" % name)
                    continue
        updated += 1
        print("%s: %s (%d bytes)" % (name, "would update" if dry_run else "updated",
                                     len(data)))
        if not dry_run:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as handle:
                handle.write(data)
            # The copy changed, so the version · date cell of every table row
            # that links it is stale. Rewrite it from the new cover and the
            # source's last commit; the workflow commits `files` and `pages`
            # together.
            if stamp_tables:
                stamp_table.stamp(ROOT, name, spec, token)
    return updated, unchanged


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="print what would change, write nothing")
    parser.add_argument("--only", help="sync one entry by its local file name")
    args = parser.parse_args(argv)

    try:
        entries = validate(load_manifest())
    except ValueError as error:
        raise SystemExit("files.yaml: %s" % error)

    try:
        updated, unchanged = sync(entries, os.environ.get("GITHUB_TOKEN", ""),
                                  args.dry_run, args.only)
    except (urllib.error.URLError, ValueError) as error:
        raise SystemExit("sync failed: %s" % error)
    print("%d updated, %d up to date" % (updated, unchanged))
    return 0


if __name__ == "__main__":
    sys.exit(main())

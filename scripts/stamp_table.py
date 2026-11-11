#!/usr/bin/env python3
"""Keep the `版本 · 日期` column of the document tables in step with the files.

A document table row links a file under `files/`. Its version is the one the
document prints on its own cover (`版本：V1.1`, `Version 1.1`); its date is the
day the owning repository last changed that path, in Beijing time. Reading both
from the source keeps the row and the PDF it links agreeing, and means nobody
has to edit the cell by hand.

`scripts/sync_files.py` calls this for every file whose bytes it rewrote. Run it
on its own (`python3 scripts/stamp_table.py`) to restamp every row, for example
once after this was first added.

Usage:
    python3 scripts/stamp_table.py [--dry-run] [--only NAME]

The cover is read with `pdftotext` (poppler-utils). A file it cannot read — a
drawing with no version, a STEP model — keeps the version already in the cell
and only has its date updated. Set GITHUB_TOKEN to raise the API rate limit.
"""

import argparse
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.github.com"
BEIJING = datetime.timezone(datetime.timedelta(hours=8))

# A version cell: `V1.1 · 2026-11-04`. Rows without one are left alone — the
# stamping never invents a version for a document that declares none.
VERSION_CELL = re.compile(r"^V?[0-9]+(?:\.[0-9]+)* · [0-9]{4}-[0-9]{2}-[0-9]{2}$")

# The cover prints `版本：V1.1` or `Version 1.1` / `Version: V1.0.3`.
COVER_VERSION = re.compile(
    r"(?:版本|Version)\s*[：:]?\s*(V?[0-9]+(?:\.[0-9]+)*)")


def normalize_version(value):
    """`1.1` from the English cover becomes `V1.1`, as the tables write it."""
    value = value.strip()
    return value if value.startswith("V") else "V" + value


def version_from_cover(text):
    """The first version the cover text declares, or None."""
    for line in text.splitlines():
        match = COVER_VERSION.search(line)
        if match:
            return normalize_version(match.group(1))
    return None


def beijing_date(stamp):
    """`2026-11-10T05:46:51Z` -> `2026-11-10`, read in Beijing time.

    The date is the one a reader in China sees on the calendar. A commit made
    at 01:00 Beijing time has the previous day's UTC date; taking UTC would make
    the table lag the build by a day.
    """
    parsed = datetime.datetime.fromisoformat(stamp.strip().replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.timezone.utc)
    return parsed.astimezone(BEIJING).date().isoformat()


def cover_text(path):
    """The text of a PDF's first page, empty when it cannot be read."""
    if not path.lower().endswith(".pdf"):
        return ""
    exe = shutil.which("pdftotext")
    if not exe:
        return ""
    try:
        result = subprocess.run([exe, "-f", "1", "-l", "1", path, "-"],
                                capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout if result.returncode == 0 else ""


def _get(url, token):
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "nexform-guide-stamp"}
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def last_change(repo, path, token=""):
    """The Beijing date of the last commit that touched `path` on main."""
    query = urllib.parse.urlencode({"path": path, "per_page": 1})
    url = "%s/repos/%s/commits?%s" % (API, repo, query)
    commits = json.loads(_get(url, token))
    if not commits:
        return None
    return beijing_date(commits[0]["commit"]["committer"]["date"])


def stamp_page(text, name, version, date):
    """Rewrite the version cells of every row that links `files/<name>`.

    Returns `(new_text, count)`. A row keeps its current version when the cover
    has none; a row with no version cell at all is untouched.
    """
    link = "files/" + name
    count = 0
    lines = []
    for line in text.split("\n"):
        if link not in line:
            lines.append(line)
            continue
        cells = line.split("|")
        changed = False
        for index, cell in enumerate(cells):
            value = cell.strip()
            if not VERSION_CELL.match(value):
                continue
            current = value.split("·")[0].strip()
            cells[index] = " %s · %s " % (version or current, date)
            changed = True
        lines.append("|".join(cells) if changed else line)
        count += changed
    return "\n".join(lines), count


def stamp(root, name, spec, token="", dry_run=False):
    """Update every page that links `files/<name>`; return the changed files."""
    path = os.path.join(root, "files", name)
    if not os.path.isfile(path):
        return []
    if not spec.get("path"):
        # A release asset has no path in the owning repository to date; its row
        # carries no version cell either, so there is nothing to stamp.
        return []
    version = version_from_cover(cover_text(path))
    date = last_change(spec["repo"], spec["path"], token)
    if date is None:
        return []
    changed = []
    for page in sorted(glob.glob(os.path.join(root, "pages", "*.md"))):
        with open(page, encoding="utf-8") as handle:
            text = handle.read()
        updated, count = stamp_page(text, name, version, date)
        if not count:
            continue
        changed.append(page)
        print("%s: %s · %s" % (os.path.relpath(page, root), version or "(keep)", date))
        if not dry_run:
            with open(page, "w", encoding="utf-8") as handle:
                handle.write(updated)
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="print what would change, write nothing")
    parser.add_argument("--only", help="stamp one entry by its local file name")
    parser.add_argument("--root", default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    from sync_files import load_manifest, validate
    try:
        entries = validate(load_manifest(os.path.join(args.root, "files.yaml")))
    except ValueError as error:
        raise SystemExit("files.yaml: %s" % error)

    token = os.environ.get("GITHUB_TOKEN", "")
    changed = 0
    for name, spec in entries.items():
        if args.only and name != args.only:
            continue
        try:
            changed += len(stamp(args.root, name, spec, token, args.dry_run))
        except (urllib.error.URLError, ValueError) as error:
            raise SystemExit("stamp failed for %s: %s" % (name, error))
    print("%d page(s) %s" % (changed, "would change" if args.dry_run else "changed"))
    return 0


if __name__ == "__main__":
    sys.exit(main())

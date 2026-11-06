# Local setup

What you need to work on nexform-guide locally, and the commands that must pass
before a commit.

## 1. Prerequisites

- Git and the GitHub CLI (`gh`), authenticated with `gh auth login`.
- Node.js 22 or newer for `markdownlint-cli2`.
- Python 3.10 or newer for the export and publish scripts.

## 2. Lint Markdown

Run this before every commit:

```bash
npx --yes markdownlint-cli2@0.23.3 "**/*.md"
```

The rules live in `.markdownlint.json`. Line length is 130 characters and is not
applied to tables or code blocks.

## 3. Run script tests

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
```

The tests are offline: the renderer takes the block list as a fixture, so no
Feishu credentials are needed.

## 4. Sync the files

`files.yaml` maps every local copy to its source. The sync writes only changed
bytes, so it is safe to run repeatedly:

```bash
GITHUB_TOKEN=$(gh auth token) python3 scripts/sync_files.py
python3 scripts/sync_files.py --dry-run
python3 scripts/sync_files.py --only "LiteGrip产品手册.pdf"
```

A missing local copy makes the publish of that page fail by design. The nightly
workflow runs the same script, commits the copies, and dispatches `Publish` when
it committed something; do not edit anything under `files/` by hand.

## 5. Cross-repository notifications

The repositories that own a file tell this one when it changes:

- litearm-docs, litegrip-docs, litearm-setup and w1-docs dispatch on a push to
  `main` that touches a PDF; litearm-docs and w1-docs also watch `*.STEP` and
  `*.step`, since the models are published the same way;
- litearm-studio dispatches when a release is published, so a new installer is
  copied as soon as its tag exists.

Each runs `.github/workflows/notify-docs.yml`, which mints a short-lived token
from the documentation GitHub App and posts a `docs-updated`
`repository_dispatch` to `nexform-tech/nexform-guide`. The repository's own
`GITHUB_TOKEN` cannot dispatch to another repository, which is why the App
exists. Install it on `nexform-guide` only, with `Contents: Read and write`, and
give every source repository `NEXFORM_APP_ID` and `NEXFORM_APP_PRIVATE_KEY`
(either as repository secrets or as organization secrets limited to those
repositories). Without them the sender fails and the nightly sync remains the
only path, so add them before relying on the minutes-level latency.

`w1-docs` is the one sender that guards the credentials: it checks for both
secrets first and prints a notice instead of failing when they are missing, so a
documentation push there is never a red build. It holds `NEXFORM_APP_ID` but not
the private key — the organization secret is not yet shared with that repository,
so w1-docs currently relies on the nightly sync. Adding the repository to the
secret's access list is the whole fix; no workflow change is needed.

## 6. Export the pages

```bash
set -a; . ~/.config/feishu.env; set +a    # FEISHU_APP_ID, FEISHU_APP_SECRET
python3 scripts/export.py                 # every page
python3 scripts/export.py --page litegrip # one page
```

The export writes `pages/<key>.md`, `.feishu/blocks/<key>.json`, and the images
under `assets/images/<key>/`. It never writes to Feishu. Review the diff and
commit it; an unchanged page produces no diff.

## 7. Publish

Publishing uses the same credentials as the export. Preview first; the dry run
only reads and prints the actions it would take:

```bash
set -a; . ~/.config/feishu.env; set +a
python3 scripts/publish.py --dry-run
python3 scripts/publish.py --page litearm-se
```

A publish patches only the differences and then reads the document back; it exits
non-zero if anything is still pending. A page that points at a missing file under
`files/` fails instead of uploading nothing, so sync the PDF first.

The `Publish` workflow runs the same script on every push to `main` that touches
`pages/`, `assets/`, `files/`, or `feishu_docs.yaml`; a manual run from the Actions
tab can tick `dry_run` to only report. It reads the credentials from the
`FEISHU_APP_ID` and `FEISHU_APP_SECRET` repository secrets.

## 8. Add a page

1. Create the document in Feishu and give the application edit access.
2. Add its `doc_id` to `feishu_docs.yaml`.
3. Export the current content to `pages/<key>.md`.
4. Run the export to write `.feishu/blocks/<key>.json`.
5. Publish once and confirm every block matched.

With the application an editor of the space, `POST /wiki/v2/spaces/{id}/nodes`
creates the node under `parent_node_token`; record the node and document tokens
it returns.

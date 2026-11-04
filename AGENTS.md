# AGENTS.md

Operating rules for agents working in `nexform-guide`. The NexForm team standards
injected by the `nexform` plugin apply in full. This file adds the rules specific
to this repository; it does not repeat the team standards.

## 1. What this repository is

`nexform-guide` is the single source of truth for the NEXFORM documentation center.
The Feishu pages are published from `pages/*.md`, the images in `assets/images/`,
and the PDFs in `files/`. Publishing is one way, from this repository to Feishu.

## 2. Editing rules

- Change page content in `pages/*.md` only. Do not edit the same page in Feishu:
  the next publish overwrites it, and the edit is lost without a diff.
- Keep the `feishu_doc` front matter and the entry in `feishu_docs.yaml` stable.
  They bind a file to an existing Feishu document. Changing either links the page
  to nothing and the publish fails.
- Do not rename page files or reorder the page map without updating
  `feishu_docs.yaml` in the same commit.
- Images belong in `assets/images/` and are referenced by relative path. Do not
  paste binary data into Markdown and do not link to a local absolute path.
- `files/` holds copies of PDFs owned by other repositories. Never edit a PDF
  here. Change it in the owning repository:

  | PDF | Owning repository |
  | --- | --- |
  | LITEARM SE tutorial | `litearm-setup` |
  | LITEARM SE manuals, drawings, and dimension sheets | `litearm-docs` |
  | LiteGrip manuals, drawings, and dimension sheets | `litegrip-docs` |

  The source sync workflow copies changed PDFs here and commits the copy.
- Do not hand-edit `.feishu/blocks/*.json`. It records the block IDs that in-place
  updates target; a wrong ID writes text into the wrong block.
- Do not add a second copy of a PDF that already has an owning repository. Point
  the page at the existing file so both Feishu pages update from one source.

## 3. Publishing and secrets

- Publishing runs only in GitHub Actions, triggered by changes on `main`. Do not
  run the publish script against the production Feishu documents from a local
  checkout.
- Feishu credentials live in repository secrets as `FEISHU_APP_ID` and
  `FEISHU_APP_SECRET`. Never commit a token, print it in a log, or put it in a
  test fixture.
- Document IDs and wiki node tokens in `feishu_docs.yaml` are not secrets, but
  treat them as stable identifiers: do not rewrite them to make a test pass.
- The publisher must verify what it wrote: re-read text blocks, and download
  images and files to compare bytes. A `code: 0` response is not proof that a
  media block was replaced.

## 4. Testing

- Run Markdown lint before every commit:

  ```bash
  npx --yes markdownlint-cli2@0.23.3 "**/*.md"
  ```

- Once `scripts/` contains code, run its tests before every commit:

  ```bash
  python3 -m unittest discover -s scripts -p 'test_*.py'
  ```

- Add a test for every new behavior and every bug fix. Never delete, skip, or
  weaken a test to make the suite pass.
- Do not claim the documentation is published without reading the workflow run
  and confirming that every file block matched.

## 5. Git, pull requests, and releases

- Follow the branch, commit, PR, and merge rules in the NexForm team standards.
  Never commit on `main` except the repository's first commit.
- Use `docs:` for page content and documentation-only changes; it does not
  release. Use `feat:` or `fix:` only when the sync scripts change behavior.
- Releases are automated by semantic-release. Never tag, publish, or edit a
  version by hand.

## 6. Reporting

- State the branch, commit hashes, and PR URL, and quote the test commands and
  their output verbatim.
- Report a failed or skipped publish as a failure. Do not describe a page as
  updated when the workflow did not finish green.

# AGENTS.md

Operating rules for agents working in this repository. They are mandatory, not advisory.

The `nexform` plugin injects the NexForm team standards at session start; this file
states them in full for this repository and adds the facts that only apply here. If
a rule below conflicts with the injected standard, the standard wins on process and
this file wins on what this repository is and how it is built.

Everything you write — commit messages, PRs, issues, documentation — is in English,
following industry conventions, unless told otherwise.

## 1. Git workflow

**Never modify code directly on the default branch.** Always create a new branch first.

- The default branch is `main`; `<default-branch>` below means whichever it is.
- Sync before branching: `git switch <default-branch> && git pull --ff-only`.
- Create a branch: `git switch -c <type>/<short-description>`.
  - Examples: `docs/expand-agents-rules`, `feat/export-feishu-pages`.
  - `<type>` is one of the commit types listed below.
- Keep branches small and single-purpose. One branch solves one problem.
- Keep the branch current by rebasing on `<default-branch>`; do not merge
  `<default-branch>` into it.
- Never rewrite history that has already been pushed to a shared branch.

### Commits

Every commit message follows Conventional Commits:

```text
<type>: <subject>

<body>

<footer>
```

- `<type>` is required and must be one of: `feat`, `fix`, `docs`, `style`,
  `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.
- `<subject>`: imperative mood, lowercase, no trailing period, 72 characters or
  fewer. Example: `feat: export the Feishu pages into the repository`.
- `<body>`: optional. Explain what changed and why, not how. Wrap at 72 characters.
- `<footer>`: optional. Link issues (`Closes #123`) and mark breaking changes with
  `BREAKING CHANGE: <description>`.
- One logical change per commit. Commit changes to different concerns separately.
  Do not mix refactoring with behavior changes.
- **Commit when a change is complete, not at the end of the session.** When a
  logical change is complete and tested, commit it before starting the next task.
- A request to fix or implement something authorizes the commit of the completed
  change. If the scope is unclear or the work was exploratory, ask before starting
  the next task.
- Never commit generated artifacts, secrets, credentials, or local config.
- **Never sign your work.** No `Co-Authored-By:` trailers, no `Generated with
  <tool>` line, and no badges or emoji in commits or pull requests.
  `Signed-off-by:` is a legal certification; only a human may add it.

### Issues

- Search before creating: `gh issue list --search "<keywords>"`. Never open a duplicate.
- Read the full issue and all its comments before starting; check for a linked PR to
  avoid repeating work.
- Create issues with `gh issue create`. Title: short, imperative, no trailing period.
  - Bug body: **Context**, **Expected**, **Actual**, **Reproduce**.
  - Feature body: **Problem**, **Proposal**, **Alternatives**.
- One issue per problem. Do not bundle unrelated work; link related issues instead.
- Reference the issue in commits and in the PR body. Use a closing keyword
  (`Closes #123`, `Fixes #123`, `Resolves #123`) only when the PR fully resolves it;
  otherwise use `Refs #123`.
- Let the merge close the issue. Do not close it by hand first; verify it is closed
  after merge.
- Never edit, close, reopen, or reassign an issue without explicit user approval.
  Never rewrite someone else's issue text; comment instead.

### Pull requests

- Push the branch and open a PR with `gh pr create`.
- **The commit message is what lands, and therefore what the release reads.** Make
  the PR title identical to the commit subject: a single-commit PR is squashed with
  its commit message, a multi-commit PR with its title.
- Put `BREAKING CHANGE:` in the commit footer, never only in the PR description.
- PR body must contain:
  - **Summary** — what this changes and why.
  - **Changes** — bullet list of the concrete edits.
  - **Testing** — the exact commands run and their result.
  - **Issues** — `Closes #123` when applicable.
- Do not open a draft PR unless asked. Do not open a PR before the test suite passes.
- Address review feedback with new commits; do not force-push a PR under review
  unless asked.

### Merging

- Merge with **squash and merge** only (`gh pr merge --squash`), producing exactly
  one commit on `<default-branch>`.
- Never use a merge commit or rebase merge. Never push directly to `<default-branch>`.
- Before merging, the commit messages and the PR title must both be valid
  Conventional Commit messages, and CI must be green.
- Delete the source branch after merging.

## 2. Testing

- Run the suite before **every** commit and **every** push:

  ```bash
  npx --yes markdownlint-cli2@0.23.3 "**/*.md"
  python3 -m unittest discover -s scripts -p 'test_*.py'
  ```

  `pages/` is generated and is excluded from lint by `.markdownlint-cli2.jsonc`;
  do not add it to the ignore list of a hand-written file to silence a warning.

- All tests must pass. A failing suite blocks the commit, the push, and the PR.
- Never delete, skip, weaken, or comment out tests to make a suite pass. Fix the cause.
- Add a test for every new behavior and every bug fix.
- If a test failure is pre-existing and unrelated, report it explicitly instead of
  ignoring it.
- Do not claim a page is published without reading the workflow run and confirming
  that every block matched.

## 3. Versioning and releases

- Releases are fully automated: `semantic-release` in the `Release` workflow runs on
  every push to `main` and owns the tag, the GitHub release, and the version.
- `feat` releases a minor, `fix`/`perf` a patch; every other type releases nothing.
  Use `docs:` for page content, images, and documentation-only changes; use `feat:`
  or `fix:` only when the scripts change behavior.
- **A major release requires explicit user approval.** Never write `BREAKING CHANGE:`
  or `feat!:` on your own initiative.
- **Never tag, publish, or edit releases by hand** — no `git tag`, `gh release
  create`, no edits to a version number or `CHANGELOG.md`. The git tag is the only
  source of truth.

## 4. Documentation

- Every document opens with one sentence: what it is, who it is for, and what problem
  it solves.
- Sentence-case headings, no deeper than three levels; short paragraphs; "you",
  active voice, imperative for instructions.
- Concrete, copy-pasteable examples with a language tag on every code block.
- Avoid emoji, marketing adjectives, and filler.
- Warn against the mistakes the reader will make: a **do not** line with the reason.
- Verify what you write; mark anything untested as unverified.
- A change that alters behavior updates the documentation in the same pull request.

## 5. Required tooling

- `git` is always required. If it is missing, stop and tell the user to install it.
- `gh` is required; use it for every GitHub operation (repositories, issues, PRs,
  reviews, releases, CI status). Do not call the GitHub API with `curl` or `wget`
  when `gh` can do the job.
- Confirm authentication with `gh auth status` before GitHub operations.

## 6. Reporting

- State the branch, the commit hashes, and the PR URL when reporting completed work.
- Report test commands and their results verbatim.
- Never claim a task is complete when tests fail, CI is red, or a step was skipped.

## 7. This repository

### What it is

`nexform-guide` is the single source of truth for the NEXFORM documentation center.
The Feishu pages are published from `pages/*.md`, the images in `assets/images/`, and
the PDFs in `files/`. Publishing is one way, from this repository to Feishu.

### Editing pages

- Change page content in `pages/*.md` only. Do not edit the same page in Feishu: the
  next publish overwrites it, and the edit is lost without a diff.
- Keep the `doc_id`, `wiki_node`, and `heading_shift` front matter and the entry in
  `feishu_docs.yaml` stable. They bind a file to an existing Feishu document;
  changing them links the page to nothing and the publish fails.
- `pages/*.md` is generated by `scripts/export.py`. Run the export only to pull a
  page back for the initial migration or to compare a manual edit; after that, edit
  the Markdown and let the publish push it.
- Do not rename page files or reorder the page map without updating
  `feishu_docs.yaml` in the same commit.
- Images belong in `assets/images/` and are referenced by relative path. Do not paste
  binary data into Markdown and do not link to a local absolute path.
- Do not hand-edit `.feishu/blocks/*.json`. It records the block IDs that in-place
  updates target; a wrong ID writes text into the wrong block.

### Chinese and English pages

Every page is published in both languages: `pages/<key>.md` is Chinese and
`pages/en-<key>.md` is its English twin. The pair is one document with two
renderings, so the two files change together.

- A change to a Chinese page — new content, a deleted section, or reworded text —
  updates the English page in the same commit. Leaving the twin behind publishes a
  documentation center that says two different things.
- Mirror the structure, not just the meaning: the same sections, rows, links and
  `table_layout` / `image_layout` values, so the tables and images render the same
  size in both languages.
- Translate, do not transliterate: the English wording must carry the same facts,
  and a change that renames an entry renames it in both files.
- The reverse also holds: an English edit that has no Chinese counterpart to change
  is a sign the pair drifted — check the Chinese page before committing.
- The Chinese category pages (arm, gripper, wheeled robot) are not published from
  this repository and have no Markdown file here. When one of them changes, update
  its `pages/en-*.md` twin by hand in a pull request.

### PDFs

`files/` holds copies of PDFs and installers owned elsewhere. Never edit a file
here. Change it at the source and let the sync copy it again:

| File | Owning repository |
| --- | --- |
| LITEARM SE tutorial | `litearm-setup` |
| LITEARM SE manuals, drawings, and dimension sheets | `litearm-docs` |
| LiteGrip manuals, drawings, and dimension sheets | `litegrip-docs` |
| LiteARM Studio installers | `litearm-studio` release assets |
| NEXFORM W1 product manuals (both languages) | `w1-docs` |

`files.yaml` is the source of that mapping; `scripts/sync_files.py` copies the
changed bytes and the nightly workflow commits them. A file a page references
must have an entry there, and the same local name must be used by every page
that shares it. Do not add a second copy of a PDF that already has an owning
repository; point the page at the existing file so both Feishu pages update from
one source. The owning repositories no longer write to Feishu themselves: a PDF
change reaches Feishu through the nightly sync and the `Publish` run it
triggers.

Every row of a document table carries a `版本 · 日期` cell, and the sync writes
it — never a human. `scripts/stamp_table.py` reads the version from the file's
own cover (`版本：V1.1`, `Version 1.1`) and the date from the last commit that
touched the file in its owning repository, in Beijing time. A file with no
version on its cover — a drawing, a STEP model — keeps the version already in
the cell and only has its date updated. `scripts/sync_files.py` stamps the rows
of every file whose bytes it rewrote; run `python3 scripts/stamp_table.py` to
restamp every row, for example after a large migration. Hand-editing the cell is
useless: the next sync overwrites it. The owning repository's build stamps the
cover date it prints (the LITEARM SE guides fill in `@COVERDATE_ZH@` /
`@COVERDATE_EN@` at build time), so the cover and the table agree.

### Publishing and secrets

- Publish with `--dry-run` first and check the planned actions. Run a real publish
  only when the task asks for it; the script patches in place and reads the
  document back, and it exits non-zero when changes are still pending.
- The `Publish` workflow runs on every push to `main` that touches `pages/`,
  `assets/`, `files/`, or `feishu_docs.yaml`. Do not bypass it by publishing
  unrelated local edits, and do not claim a page is published until its run is
  green.
- Feishu credentials live in repository secrets as `FEISHU_APP_ID` and
  `FEISHU_APP_SECRET`. Never commit a token, print it in a log, or put it in a test
  fixture.
- Document IDs and wiki node tokens in `feishu_docs.yaml` are not secrets, but treat
  them as stable identifiers: do not rewrite them to make a test pass.
- The publisher verifies what it wrote: it re-reads the document and re-plans, and
  it compares image and file SHAs before uploading. A `code: 0` response is not
  proof that a media block was replaced.
- A page that references a missing file under `files/` fails the publish. Sync the
  PDF from its owning repository instead of weakening the check.

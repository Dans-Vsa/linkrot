# linkrot

[![CI](https://github.com/Dans-Vsa/linkrot/actions/workflows/ci.yml/badge.svg)](https://github.com/Dans-Vsa/linkrot/actions/workflows/ci.yml)

A small command-line tool that finds broken links in Markdown files, so a renamed file or heading does not silently break your docs. It uses only the Python standard library.

## Features

- [x] Relative and root-relative (`/docs/x.md`) file links, images, reference definitions, HTML `href`/`src`
- [x] Heading anchors, following GitHub's slug rules (duplicates included)
- [x] Case-sensitive path check, so links that only work on Windows are caught
- [x] Ignores code blocks, inline code and HTML comments
- [x] Exit code `1` when something is broken (ready for scripts and CI)
- [x] External `http(s)` URL checking with `--external`: parallel, each URL requested once, retries on timeouts and server errors
- [x] Ignore patterns with `--ignore`
- [x] `text`, `json` and GitHub Actions annotation output with `--format`
- [x] CI on Linux and Windows (Python 3.10 and 3.13), v1.0.0 release

## Tech stack

Python 3.10+, standard library only (`argparse`, `re`, `pathlib`, `urllib`, `concurrent.futures`, `unittest`).

## Setup and usage

```bash
git clone https://github.com/Dans-Vsa/linkrot
cd linkrot
python -m linkrot path/to/docs
```

Optional install, which adds a `linkrot` command:

```bash
pip install .
linkrot README.md docs/
```

Example output:

```text
docs/guide.md:12: file not found: ../setup.md
README.md:30: anchor not found: #instalation
8 file(s) checked, 2 broken link(s)
```

| Option | Meaning |
|---|---|
| `paths` | Files or folders to scan (default: current folder) |
| `--root DIR` | Base folder for links starting with `/` (default: current folder) |
| `--external` | Also check `http(s)` URLs (off by default, because it uses the network) |
| `--timeout SECONDS` | Time limit per request (default: 10) |
| `--ignore PATTERN` | Skip link targets matching a glob, repeatable |
| `--format FORMAT` | `text` (default), `json` or `github` |
| `--version` | Print the version |

Folders named `.git`, `node_modules`, `.venv`, `venv` and `__pycache__` are skipped.

### Ignoring links

`--ignore` is matched against the link exactly as written in the file, anchor included. It is case-sensitive, `*` matches any characters (also `/`), and `[...]` is a character class.

```bash
python -m linkrot docs --ignore "drafts/*" --ignore "https://localhost*" --external
```

### Output formats

`--format json` prints one object, with the same exit code as the text output:

```json
{
  "files_checked": 1,
  "broken": [
    {"file": "README.md", "line": 3, "target": "setup.md", "reason": "file not found"}
  ]
}
```

`--format github` prints `::error` lines, which GitHub Actions turns into annotations on the file and line. Run it from the repository root so the paths match:

```text
::error file=README.md,line=3::file not found: setup.md
```

### How external URLs are judged

- A `HEAD` request is tried first, then `GET` if it fails, because many servers answer `HEAD` wrongly.
- Timeouts, connection errors, `429` and `5xx` are retried twice before giving up.
- `429 Too Many Requests` is not reported: the page is rate limited, not gone.
- Anchors on external pages (`https://...#section`) are not verified.
- `--external` sends requests to every URL in the scanned files, so think twice before running it on files you do not trust.

## Use in GitHub Actions

Add these steps to a workflow to annotate broken links on pull requests:

```yaml
- uses: actions/checkout@v7
- uses: actions/setup-python@v7
  with:
    python-version: "3.13"
- run: pip install git+https://github.com/Dans-Vsa/linkrot@v1.0.0
- run: linkrot . --format github
```

## Run the tests

```bash
python -m unittest
```

## Project structure

```text
linkrot/
  parser.py     links and anchors from Markdown text
  checker.py    resolve links against the file system
  web.py        check external URLs
  report.py     text, JSON and GitHub output
  __main__.py   command-line interface
tests/          unit tests
.github/        CI workflow
CHANGELOG.md    release notes
```

## License

MIT

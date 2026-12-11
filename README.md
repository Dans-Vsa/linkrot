# linkrot

A small command-line tool that finds broken links in Markdown files, so a renamed file or heading does not silently break your docs. It uses only the Python standard library.

## Features

- [x] Relative and root-relative (`/docs/x.md`) file links, images, reference definitions, HTML `href`/`src`
- [x] Heading anchors, following GitHub's slug rules (duplicates included)
- [x] Case-sensitive path check, so links that only work on Windows are caught
- [x] Ignores code blocks, inline code and HTML comments
- [x] Exit code `1` when something is broken (ready for scripts and CI)
- [x] External `http(s)` URL checking with `--external`: parallel, each URL requested once, retries on timeouts and server errors
- [ ] Ignore patterns and machine-readable output
- [ ] CI and v1.0.0 release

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
| `--version` | Print the version |

Folders named `.git`, `node_modules`, `.venv`, `venv` and `__pycache__` are skipped.

### How external URLs are judged

- A `HEAD` request is tried first, then `GET` if it fails, because many servers answer `HEAD` wrongly.
- Timeouts, connection errors, `429` and `5xx` are retried twice before giving up.
- `429 Too Many Requests` is not reported: the page is rate limited, not gone.
- Anchors on external pages (`https://...#section`) are not verified.
- `--external` sends requests to every URL in the scanned files, so think twice before running it on files you do not trust.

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
  __main__.py   command-line interface
tests/          unit tests
```

## License

MIT

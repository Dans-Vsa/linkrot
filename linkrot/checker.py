"""Check local links (files and heading anchors) in Markdown files."""
import os
import re
from pathlib import Path
from typing import Iterable, Iterator, NamedTuple
from urllib.parse import unquote

from .parser import anchors, links

MARKDOWN = {".md", ".markdown"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__"}
# two or more characters before ":" so a Windows drive letter is not read as a URL scheme
SCHEME = re.compile(r"^(?:[a-z][a-z0-9+.\-]+:|//)", re.I)


class Problem(NamedTuple):
    file: Path
    line: int
    target: str
    reason: str


def markdown_files(path: Path) -> Iterator[Path]:
    if path.is_file():
        yield path
        return
    for folder, dirs, files in os.walk(path):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            if Path(name).suffix.lower() in MARKDOWN:
                yield Path(folder, name)


def exists_exact_case(path: str) -> bool:
    """Like os.path.exists, but case-sensitive on every OS (GitHub and Linux are)."""
    if not os.path.exists(path):
        return False
    while True:
        parent, name = os.path.split(path)
        if not name:
            return True
        if name not in os.listdir(parent or "."):
            return False
        path = parent


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def check_file(file: Path, root: Path, cache: dict[str, set[str]]) -> Iterator[Problem]:
    for line, target in links(_read(file)):
        if SCHEME.match(target):
            continue
        raw_path, _, fragment = target.partition("#")
        raw_path = unquote(raw_path.split("?")[0])
        if not raw_path:
            dest = os.path.abspath(file)
        else:
            base = root if raw_path.startswith("/") else file.parent
            dest = os.path.abspath(os.path.join(base, raw_path.lstrip("/")))
            if not exists_exact_case(dest):
                yield Problem(file, line, target, "file not found")
                continue
        # "#L10" style fragments on source files are not ours to judge
        if not fragment or Path(dest).suffix.lower() not in MARKDOWN:
            continue
        if dest not in cache:
            cache[dest] = anchors(_read(Path(dest)))
        wanted = unquote(fragment)
        if wanted.lower() != "top" and wanted not in cache[dest]:
            yield Problem(file, line, target, "anchor not found")


def check(files: Iterable[Path], root: Path) -> list[Problem]:
    cache: dict[str, set[str]] = {}
    return [problem for file in files for problem in check_file(file, root, cache)]

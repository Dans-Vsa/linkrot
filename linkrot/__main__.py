import argparse
import sys
from pathlib import Path

from . import __version__
from .checker import check, markdown_files
from .report import FORMATS


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="linkrot", description="Find broken links in Markdown files.")
    parser.add_argument("paths", nargs="*", default=["."], type=Path, help="files or folders (default: .)")
    parser.add_argument("--root", type=Path, default=Path("."), help="base for links starting with / (default: .)")
    parser.add_argument("--external", action="store_true", help="also check http(s) URLs (uses the network)")
    parser.add_argument("--timeout", type=float, default=10.0, help="seconds per request (default: 10)")
    parser.add_argument(
        "--ignore", action="append", default=[], metavar="PATTERN",
        help="skip link targets matching this glob (repeatable)",
    )
    parser.add_argument("--format", choices=FORMATS, default="text", help="output format (default: text)")
    parser.add_argument("--version", action="version", version=f"linkrot {__version__}")
    args = parser.parse_args(argv)

    if not args.timeout > 0:
        parser.error("--timeout must be greater than 0")
    missing = [p for p in args.paths if not p.exists()]
    if missing:
        parser.error(f"path does not exist: {missing[0]}")

    files = [f for path in args.paths for f in markdown_files(path)]
    problems = check(files, args.root, args.external, args.timeout, args.ignore)
    # a piped Windows console is not UTF-8; never crash on a non-ASCII link
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    print(FORMATS[args.format](problems, len(files)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

"""Turn the problems found into the chosen output format."""
import json

from .checker import Problem


def _summary(problems: list[Problem], count: int) -> str:
    return f"{count} file(s) checked, {len(problems)} broken link(s)"


def as_text(problems: list[Problem], count: int) -> str:
    lines = [f"{p.file.as_posix()}:{p.line}: {p.reason}: {p.target}" for p in problems]
    return "\n".join([*lines, _summary(problems, count)])


def as_json(problems: list[Problem], count: int) -> str:
    broken = [{**p._asdict(), "file": p.file.as_posix()} for p in problems]
    return json.dumps({"files_checked": count, "broken": broken}, indent=2)


def _escape(value: str, is_property: bool = False) -> str:
    """GitHub workflow command escaping, so a link cannot forge a second command."""
    value = value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    if is_property:
        value = value.replace(":", "%3A").replace(",", "%2C")
    return value


def as_github(problems: list[Problem], count: int) -> str:
    """Error annotations that GitHub Actions shows on the changed lines of a pull request."""
    lines = [
        f"::error file={_escape(p.file.as_posix(), True)},line={p.line}::{_escape(f'{p.reason}: {p.target}')}"
        for p in problems
    ]
    return "\n".join([*lines, _summary(problems, count)])


FORMATS = {"text": as_text, "json": as_json, "github": as_github}

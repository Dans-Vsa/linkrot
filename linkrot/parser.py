"""Pull links and anchors out of Markdown text."""
import re
from typing import Iterator, NamedTuple

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")
COMMENT = re.compile(r"<!--.*?-->", re.S)
# [text](target "title") and ![alt](target); one level of parentheses allowed in the target
INLINE = re.compile(r"\]\(\s*(<[^>]*>|(?:[^()\s]|\([^()\s]*\))+)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")
REFERENCE = re.compile(r"^ {0,3}\[[^\]^][^\]]*\]:\s*(<[^>]*>|\S+)")
HTML_ATTR = re.compile(r"<(?:a|img)\b[^>]*?\b(?:href|src)=[\"']([^\"']+)[\"']", re.I)
HTML_ID = re.compile(r"<[a-z][^>]*?\b(?:id|name)=[\"']([^\"']+)[\"']", re.I)
# a code span (text kept) or an HTML tag (dropped), whichever starts first
CODE_OR_TAG = re.compile(r"(`+)(.+?)\1|<[^>]+>")
HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.*?)(?:\s+#+)?\s*$")


class Link(NamedTuple):
    line: int
    target: str


def _prose_lines(text: str) -> Iterator[tuple[int, str]]:
    """Yield (line number, line) outside fenced code blocks and HTML comments."""
    # keep the newlines of removed comments so line numbers stay right
    text = COMMENT.sub(lambda m: "\n" * m.group().count("\n"), text)
    fence = ""
    for number, line in enumerate(text.split("\n"), 1):
        match = FENCE.match(line)
        if fence:
            if match and match.group(1).startswith(fence) and not line[match.end():].strip():
                fence = ""
        elif match:
            fence = match.group(1)
        else:
            yield number, line


def links(text: str) -> list[Link]:
    found = []
    for number, line in _prose_lines(text):
        line = CODE_SPAN.sub("", line)
        for pattern in (INLINE, REFERENCE, HTML_ATTR):
            found += [Link(number, m.group(1).strip("<>")) for m in pattern.finditer(line)]
    return found


def slug(heading: str) -> str:
    """GitHub's heading-to-anchor rule."""
    heading = re.sub(r"!?\[([^\]]*)\](?:\([^)]*\)|\[[^\]]*\])", r"\1", heading)
    heading = CODE_OR_TAG.sub(lambda m: m.group(2) or "", heading)
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def anchors(text: str) -> set[str]:
    found: set[str] = set()
    seen: dict[str, int] = {}
    previous = ""
    for _, line in _prose_lines(text):
        found.update(HTML_ID.findall(line))
        match = HEADING.match(line)
        title = match.group(1) if match else None
        # setext heading: a text line underlined with === or ---
        if title is None and re.match(r"^ {0,3}(=+|-+)\s*$", line) and re.match(r"^ {0,3}[^\s#>|\-*+]", previous):
            title = previous
        previous = line
        if title is None:
            continue
        base = slug(title)
        count = seen.get(base, 0)
        seen[base] = count + 1
        found.add(f"{base}-{count}" if count else base)
    return found

"""Check external http(s) URLs."""
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException, InvalidURL
from typing import Iterable
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from . import __version__

RETRIES = 2
BACKOFF = 1.0  # seconds, multiplied by the attempt number
WORKERS = 16
# characters that already have a meaning in a URL; everything else gets percent-encoded
SAFE = ":/?#[]@!$&'()*+,;=%-._~"


def _probe(url: str, timeout: float) -> tuple[str | None, bool]:
    """Return (reason it is broken or None, whether trying again could help)."""
    # many servers answer HEAD wrongly, so only a failed GET counts
    for method in ("HEAD", "GET"):
        try:
            headers = {"User-Agent": f"linkrot/{__version__}", "Accept": "*/*"}
            with urlopen(Request(quote(url, safe=SAFE), headers=headers, method=method), timeout=timeout):
                return None, False
        except HTTPError as error:
            error.close()
            code = error.code
        except (InvalidURL, ValueError):
            return "invalid URL", False
        except (OSError, HTTPException) as error:
            return f"unreachable ({getattr(error, 'reason', error)})", True
    # shortcut: Python 3.10 cannot follow 308, so it counts as alive; follow it once 3.10 is dropped
    if code == 308:
        return None, False
    return f"HTTP {code}", code == 429 or code >= 500


def check_url(url: str, timeout: float) -> str | None:
    for attempt in range(1, RETRIES + 2):
        reason, transient = _probe(url, timeout)
        if not transient or attempt > RETRIES:
            break
        time.sleep(BACKOFF * attempt)
    # rate limited is not the same as dead
    return None if reason == "HTTP 429" else reason


def check_urls(urls: Iterable[str], timeout: float) -> dict[str, str | None]:
    """Check each distinct URL once, in parallel."""
    unique = list(dict.fromkeys(urls))
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return dict(zip(unique, pool.map(lambda url: check_url(url, timeout), unique)))

"""Read-only Confluence Cloud page search for document context."""

from __future__ import annotations

import json
import re
import ssl
import threading
import time
from html.parser import HTMLParser

import httpx

_SITE = re.compile(r"https://[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.atlassian\.net(?:/wiki)?", re.I)
_GATEWAY = re.compile(
    r"https://api\.atlassian\.com/ex/confluence/[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}(?:/wiki)?",
    re.I,
)
_MAX_PAGES = 5
_MAX_RESPONSE_BYTES = 2_000_000
MAX_CONTEXT_CHARS = 20_000


class ConfluenceError(Exception):
    pass


def validate_connection(endpoint: str, email: str, space: str) -> tuple[str, str, str]:
    endpoint = endpoint.strip().rstrip("/").lower()
    email, space = email.strip(), space.strip()
    if not (_SITE.fullmatch(endpoint) or _GATEWAY.fullmatch(endpoint)):
        raise ValueError("Enter an HTTPS Atlassian site URL or the Atlassian API URL with your Cloud ID.")
    if not re.fullmatch(r"[!-~]+@[!-~]+", email) or ":" in email or len(email) > 254:
        raise ValueError("Enter your Atlassian account email.")
    if not re.fullmatch(r"[A-Za-z0-9_~-]{1,128}", space):
        raise ValueError("Enter the Confluence space key.")
    return endpoint.removesuffix("/wiki"), email, space


def search_terms(topic: str) -> list[str]:
    terms = list(dict.fromkeys(re.findall(r"[^\W_]{2,40}", topic[:200].lower())))
    if not terms:
        raise ValueError("Enter a Confluence search topic with at least one word of two or more characters.")
    return terms[:6]


class _PageText(HTMLParser):
    _ignored = {"script", "style", "template", "ac:parameter"}
    _breaks = {"p", "div", "li", "tr", "td", "th", "br", "pre", "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self._ignored:
            self._skip.append(tag)
        elif not self._skip and tag in self._breaks:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if self._skip and self._skip[-1] == tag:
            self._skip.pop()
        elif not self._skip and tag in self._breaks:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)

    def unknown_decl(self, data):
        if data.startswith("CDATA["):
            self.handle_data(data.removeprefix("CDATA["))


def _search_pages(
    endpoint: str, email: str, token: str, params: dict[str, str | int],
    cancel: threading.Event, *, verify: ssl.SSLContext | bool,
    transport: httpx.BaseTransport | None = None,
) -> list:
    if not re.fullmatch(r"[!-~]{1,4096}", token):
        raise ValueError("Enter a valid Confluence API token.")
    if verify is False:
        raise ValueError("Confluence requires verified TLS.")
    if cancel.is_set():
        return []
    deadline = time.monotonic() + 20
    payload = bytearray()
    try:
        with httpx.Client(
            auth=httpx.BasicAuth(email, token), verify=verify, trust_env=False, follow_redirects=False,
            timeout=5.0, headers={"Accept": "application/json", "Accept-Encoding": "identity"},
            transport=transport,
        ) as client:
            with client.stream("GET", f"{endpoint}/wiki/rest/api/content/search", params=params) as response:
                if response.status_code in (401, 403):
                    raise ConfluenceError("Confluence access denied. Check the account, token scopes and space permissions.")
                if response.status_code != 200:
                    raise ConfluenceError(f"Confluence search failed (HTTP {response.status_code}).")
                if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                    raise ConfluenceError("Confluence returned an unsupported response encoding.")
                for chunk in response.iter_bytes(chunk_size=8192):
                    if cancel.is_set():
                        return []
                    if time.monotonic() > deadline:
                        raise ConfluenceError("Confluence search timed out.")
                    if len(payload) + len(chunk) > _MAX_RESPONSE_BYTES:
                        raise ConfluenceError("Confluence search response exceeded the size limit.")
                    payload.extend(chunk)
        results = json.loads(payload)["results"]
        if not isinstance(results, list):
            raise ValueError
    except httpx.HTTPError:
        raise ConfluenceError("Could not read Confluence. Check connectivity and TLS settings.") from None
    except (ValueError, KeyError, TypeError, RecursionError):
        raise ConfluenceError("Confluence returned an unexpected search response.") from None
    return results


def check_connection(
    endpoint: str, email: str, space: str, token: str, cancel: threading.Event,
    *, verify: ssl.SSLContext | bool = True, transport: httpx.BaseTransport | None = None,
) -> None:
    """Probe the configured space search without expanding page bodies."""
    endpoint, email, space = validate_connection(endpoint, email, space)
    params = {"cql": f'space = "{space}" AND type = page', "limit": 1}
    _search_pages(endpoint, email, token, params, cancel, verify=verify, transport=transport)


def fetch_context(
    endpoint: str, email: str, space: str, token: str, topic: str, budget: int,
    cancel: threading.Event, *, verify: ssl.SSLContext | bool = True,
    transport: httpx.BaseTransport | None = None,
) -> str:
    endpoint, email, space = validate_connection(endpoint, email, space)
    terms = search_terms(topic)
    if cancel.is_set() or budget <= 0:
        return ""

    # The validated space and tokenized topic cannot add CQL operators.
    keywords = " ".join(terms)
    query = f'space = "{space}" AND type = page AND text ~ "{keywords}"'
    params = {"cql": query, "expand": "body.storage,space", "limit": _MAX_PAGES}
    results = _search_pages(endpoint, email, token, params, cancel, verify=verify, transport=transport)

    blocks = []
    remaining = min(budget, MAX_CONTEXT_CHARS)
    for page in results[:_MAX_PAGES]:
        if cancel.is_set():
            return ""
        try:
            if (page["type"] != "page" or page["status"] != "current"
                    or page["space"]["key"].casefold() != space.casefold()):
                continue
            title = " ".join(page["title"].split())[:200]
            html = page["body"]["storage"]["value"]
            if not isinstance(html, str):
                raise TypeError
        except (KeyError, TypeError, AttributeError):
            raise ConfluenceError("Confluence returned an unexpected page format.") from None
        parser = _PageText()
        parser.feed(html)
        parser.close()
        body = "\n".join(line for raw in "".join(parser.parts).splitlines() if (line := raw.strip()))
        heading = f"Confluence page: {title}\n"
        if body and remaining > len(heading):
            block = heading + body[:min(4_000, remaining - len(heading))]
            blocks.append(block)
            remaining -= len(block) + 2
    return "\n\n".join(blocks)

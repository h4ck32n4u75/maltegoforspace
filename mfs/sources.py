"""The sources of a new incident: a link, a PDF or pasted text. They stay on this computer until the user approves that a model reads them.

The text of a source is data. The program finds each passage in it that a result names."""
from __future__ import annotations

import hashlib
import io
import ipaddress
import json
import re
import socket
import textwrap
import unicodedata
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from . import chain as ch, proposals, service
from .texts import T

ONE, ALL, BYTES = 60_000, 160_000, 25_000_000        # characters of one source, characters of all, size of a file
AGENT = "Mozilla/5.0 (compatible; source-reader/1.0)"


class SourceError(ValueError):
    """A reason that the user can understand."""


def _file(chain: str):
    return service.STATE / "sources" / f"{ch._slug(chain)}.json"


def of(chain: str) -> list[dict]:
    try:
        return json.loads(_file(chain).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _keep(chain: str, rows: list[dict]) -> None:
    _file(chain).parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    proposals._save(_file(chain), rows)


def seal(chain: str) -> str:
    """One value for the present list. The approval of the user is for this list."""
    return hashlib.sha256("".join(s["sha256"] for s in of(chain)).encode()).hexdigest()[:16]


def _title(t: str) -> str:
    """The first line that is not only a TLP mark. A long line ends at a word."""
    rows = [l.strip() for l in t.split("\n") if l.strip()]
    row = next((l for l in rows if not re.fullmatch(r"TLP:[A-Z+]+", l, re.I)), rows[0] if rows else "")
    return textwrap.shorten(row, 160, placeholder=" ...")


def add(chain: str, text: str, title: str = "", url: str = "", kind: str = "text", tlp: str = "") -> dict:
    from .tools import tlp_of
    text = "\n".join(l for l in (" ".join(x.split()) for x in text.replace("\r", "\n").split("\n")) if l)
    rows = of(chain)
    if len(text) < 200:
        raise SourceError(T("source_empty"))
    cut, text = len(text) > ONE, text[:ONE]
    if sum(len(s["text"]) for s in rows) + len(text) > ALL:
        raise SourceError(T("source_too_much"))
    h = hashlib.sha256(text.encode()).hexdigest()
    if any(s["sha256"] == h for s in rows):
        raise SourceError(T("source_twice"))
    n = max((int(s["id"][1:]) for s in rows), default=0) + 1
    s = {"id": f"S{n}", "title": _title(title or text), "url": url, "kind": kind, "date": proposals.now(), "sha256": h, "cut": cut, "tlp": tlp or tlp_of(text), "text": text}
    _keep(chain, rows + [s])
    return s


def drop(chain: str, i: str) -> None:
    _keep(chain, [s for s in of(chain) if s["id"] != i])


def add_misp(chain: str, uuid: str, kind: str) -> dict:
    """An event or a galaxy record in the MISP of the user. The number of the event is in the title."""
    from . import misp
    from .tools import tlp_of
    r = misp.as_source(uuid, kind)
    return add(chain, r["text"], r["title"], "", "misp", tlp_of(f"TLP:{r['tlp']}", r["text"]))


def publisher(url: str) -> str:
    """The site that publishes a page, for example example.org or example.co.uk."""
    h = (urlsplit(url).hostname or "").lower().split(".")
    return ".".join(h[-3:] if len(h) > 2 and len(h[-1]) == 2 and h[-2] in ("co", "com", "gov", "ac", "org", "net", "edu", "mil") else h[-2:])


def independent(rows: list[dict]) -> int:
    """The number of publishers. Two pages of one site are one source. A text or a PDF without an address counts as its own."""
    return len({publisher(s["url"]) for s in rows if s["url"]}) + sum(not s["url"] for s in rows)


# --- a link ------------------------------------------------------------------

def _public(url: str) -> str:
    p = urlsplit(url)
    if p.scheme != "https" or not p.hostname or p.username:
        raise SourceError(T("source_link"))
    try:
        got = {x[4][0] for x in socket.getaddrinfo(p.hostname, 443, proto=socket.IPPROTO_TCP)}
    except OSError:
        raise SourceError(T("source_no_connection", host=p.hostname)) from None
    if not all(ipaddress.ip_address(a.split("%")[0]).is_global for a in got):
        raise SourceError(T("source_link"))
    return url


def add_link(chain: str, url: str) -> dict:
    """Reads a public page or PDF. Nothing about the user or the incident goes to the site."""
    import httpx
    url = url.strip()
    try:
        with httpx.Client(headers={"User-Agent": AGENT, "Accept": "text/html,application/pdf"}, timeout=25) as c:
            for _ in range(6):
                with c.stream("GET", _public(url)) as r:
                    if r.is_redirect:
                        url = urljoin(url, r.headers["location"])
                        continue
                    if r.status_code >= 400:
                        raise SourceError(T("source_refused", host=urlsplit(url).hostname, code=r.status_code))
                    raw = bytearray()
                    for part in r.iter_bytes():
                        raw += part
                        if len(raw) > BYTES:
                            raise SourceError(T("source_too_much"))
                    kind, code = r.headers.get("content-type", "").lower(), r.charset_encoding or "utf-8"
                break
            else:
                raise SourceError(T("source_refused", host=urlsplit(url).hostname, code="redirect"))
    except httpx.HTTPError:
        raise SourceError(T("source_no_connection", host=urlsplit(url).hostname)) from None
    if "pdf" in kind or raw[:5] == b"%PDF-":
        return add_pdf(chain, bytes(raw), url=url)
    try:
        text, title = page(raw.decode(code, "replace"))
    except LookupError:
        text, title = page(raw.decode("utf-8", "replace"))
    return add(chain, text, title, url, "link")


class _Page(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "header", "footer", "form", "button", "template", "iframe", "aside"}
    BLOCK = {"p", "div", "br", "li", "ul", "ol", "tr", "table", "section", "article", "main", "h1", "h2", "h3", "h4", "h5", "h6", "td", "th", "blockquote", "pre", "figcaption"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.all, self.main, self.title, self.skip, self.depth, self.in_title = [], [], "", 0, 0, False

    def handle_starttag(self, tag, attrs):
        self.skip += tag in self.SKIP
        self.depth += tag in ("main", "article")
        self.in_title = tag == "title" and not self.title
        if tag in self.BLOCK:
            self._add("\n")

    def handle_endtag(self, tag):
        self.skip = max(0, self.skip - (tag in self.SKIP))
        if tag in self.BLOCK:
            self._add("\n")
        self.depth = max(0, self.depth - (tag in ("main", "article")))
        self.in_title = False

    def handle_data(self, d):
        if self.in_title:
            self.title += d
        elif not self.skip:
            self._add(d)

    def _add(self, t):
        self.all.append(t)
        if self.depth:
            self.main.append(t)


def page(html: str) -> tuple[str, str]:
    """The text of a page, without menus. The part 'main' or 'article' if the page has one with enough text."""
    p = _Page()
    p.feed(html)
    p.close()
    main, every = "".join(p.main), "".join(p.all)
    return (main if len(" ".join(main.split())) > 1000 else every), " ".join(p.title.split())


def add_pdf(chain: str, raw: bytes, name: str = "", url: str = "") -> dict:
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError
    if len(raw) > BYTES or not raw.startswith(b"%PDF-"):
        raise SourceError(T("source_pdf"))
    try:
        r = PdfReader(io.BytesIO(raw))
        text = "\n".join(p.extract_text() or "" for p in r.pages[:200])
        title = str((r.metadata or {}).get("/Title") or "")
    except (PyPdfError, ValueError, KeyError, TypeError, RecursionError):
        raise SourceError(T("source_pdf")) from None
    if len(text.split()) < 40:
        raise SourceError(T("source_pdf"))
    return add(chain, text, title or name, url, "pdf")


# --- passages ------------------------------------------------------------------

def _flat(t: str) -> str:
    t = unicodedata.normalize("NFKC", t).lower().replace("\u00ad", "")
    t = re.sub("[\u2018\u2019\u201a\u2032`]", "'", re.sub("[\u201c\u201d\u201e\u2033]", '"', re.sub("[\u2010-\u2015\u2212]", "-", t)))
    return " ".join(t.split())


def holds(rows: list[dict], i: str, words: str) -> bool:
    s = next((s for s in rows if s["id"] == i), None)
    return bool(s and (w := _flat(words)) and w in _flat(s["text"]))


def full(rows: list[dict], i: str, words: str) -> str:
    """The complete sentences around these words. A part of a sentence can hide a word such as "no"."""
    text = next((s["text"] for s in rows if s["id"] == i), "")
    got = _around(text.split("\n"), words)
    if not re.search(r"[.!?][\"')\u201d\u2019]*$", got):              # some pages break a sentence into lines
        more = _around([" ".join(text.split())], words)
        got = more if len(more) < 500 else got
    return got or " ".join(words.split())


def _around(lines: list[str], words: str) -> str:
    w = _flat(words)
    for line in lines:
        parts = re.split(r"(?<=[.!?])[\"\u201d\u2019)]*\s+(?=[A-Z0-9\"\u201c(])", line)
        for size in range(1, len(parts) + 1):
            for at in range(len(parts) - size + 1):
                if w in _flat(t := " ".join(parts[at:at + size])):
                    return t
    return ""


def cited(rows: list[dict], r: dict) -> list[dict]:
    """The passages of a result, in the form that an element of a chain keeps."""
    by = {s["id"]: s for s in rows}
    return [{"title": f"{p['source']}: {by[p['source']]['title']}", "url": by[p["source"]]["url"], "source": p["source"], "passage": full(rows, p["source"], p["words"]), "standing": r["standing"]}
            for p in r["passages"] if p["source"] in by] or [{"title": "No source states this", "url": "", "source": "", "passage": "", "standing": "Unknown"}]


def text_for_model(chain: str) -> str:
    safe = lambda t: re.sub(r"<(/?)(source|graph_data|function)", r"<\\\1\2", t)
    return "".join(f'<source id="{s["id"]}" title="{safe(s["title"]).replace(chr(34), chr(39))}" link="{s["url"]}"{" cut=\"yes\"" if s["cut"] else ""}>\n{safe(s["text"])}\n</source>\n\n' for s in of(chain))

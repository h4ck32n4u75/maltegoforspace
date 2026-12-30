"""The token meter of an incident: the tokens of each function, of each agent and of the web search, their total, and the limit of the user.
The numbers are the ones that the service of the model returned. If a service returns none, the program counts on the high side (providers.guess)."""
from __future__ import annotations

import threading
import time
from typing import Callable

from . import agents, harness
from .providers import ModelError
from .texts import T

SEARCH = 40_000                       # a web search used 20,000 to 40,000 tokens in the tests with a real service
WAIT = 900                            # seconds that a question waits for the answer of the user
PARTS = ("search", "0", "1", "2", "3", "4", *agents.ROLES, "questions")


def _state(name: str) -> dict:
    s = harness.state(name) or {}
    return s if s.get("kind") == "new" else {}


def count(name: str, what: str, tokens: int) -> None:
    if not tokens or what not in PARTS:
        return
    with harness._lock:
        if s := _state(name):
            t = s.get("tokens") or {}
            harness._keep(name, tokens=t | {what: t.get(what, 0) + tokens})


def total(name: str) -> int:
    return sum((_state(name).get("tokens") or {}).values())


def limit(name: str) -> int:
    """0: the user set no limit."""
    return _state(name).get("limit") or 0


def set_limit(name: str, value) -> None:
    if not _state(name):
        raise ModelError(T("offer_gone"))
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 1_000_000_000:
        raise ModelError(T("limit_number"))
    harness._keep(name, limit=value)


def view(name: str) -> dict | None:
    if not (s := _state(name)):
        return None
    t = s.get("tokens") or {}
    rows = [{"part": k, "number": f"0{int(k) + 1}" if k.isdigit() else "", "title": harness.TITLES[int(k)] if k.isdigit() else "", "tokens": t[k]} for k in PARTS if k in t]
    return {"rows": rows, "total": sum(t.values()), "limit": s.get("limit") or 0, "partial": not s.get("metered", False)}


def ask_first(name: str, need: int, emit: Callable[[dict], None], stop: threading.Event | None = None) -> None:
    """The next request can use up to this number of tokens. If that can go over the limit, the user decides first. Nothing is sent before."""
    end, asked = time.monotonic() + WAIT, 0
    while (top := limit(name)) and (used := total(name)) + need > top:
        if stop and stop.is_set():
            raise ModelError(T("stopped"))
        if time.monotonic() > end:
            raise ModelError(T("incident_limit", limit=f"{top:,}", tokens=f"{used:,}"))
        if asked != top:
            asked = top
            emit({"t": "limit", "used": used, "limit": top, "need": need})
        time.sleep(.2)
    if asked:
        emit({"t": "limit", "over": True})


def may_search(name: str) -> None:
    if (top := limit(name)) and total(name) + SEARCH > top:
        raise ModelError(T("search_limit", limit=f"{top:,}", tokens=f"{total(name):,}", need=f"{SEARCH:,}"))

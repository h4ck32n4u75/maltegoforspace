"""The graphs that Maltego shows now. The machine Connect sends each graph every few seconds, and takes the elements that the user accepted.

Everything here stays on this computer. copilot.py decides what a model gets, after the approval of the user.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field

from . import chain as ch, entities, tools

EVERY = 3             # seconds between two runs of the machine
MOST = 24             # this Maltego plan gives an action at most so many entities. A graph that gives all of them can be larger
FRESH = 12            # after this time without a run, the graph is not connected
PRIVATE = ("observer_lat", "observer_lng", "observer_alt")     # the position of the user is never given
HIDDEN = ("conversation", "check_colour", "function_colour")


class Data:
    """Entities of a graph, as a model would get them, with their TLP mark."""

    def __init__(self, graph):
        from .misp_actions import value_of
        from .transforms import props
        library = ch.library()
        found: dict[str, list[ch.Node]] = {}
        self.others: list[dict] = []
        self.names: dict[str, tuple[str, str]] = {}       # identity in Maltego: (chain, full name) or ("", value)
        self.checked: dict[str, str] = {}                 # full name: result of the last check on the graph
        self.part = len(list(graph.entities)) >= MOST     # perhaps not the whole graph: no check can then say what is missing
        for e in list(graph.entities):
            p = props(e)
            n, _ = ch.from_properties(e.TYPE_NAME, p)
            if n:
                found.setdefault(n.chain, []).append(n)
                self.names[e.maltego_entity_id] = (n.chain, n.key)
                if p.get("check_result"):
                    self.checked[n.key] = p["check_result"]
                continue
            spec = entities.specs().get(e.TYPE_NAME)
            row = {"type": spec.title if spec else e.TYPE_NAME.removeprefix("maltego."), "value": value_of(e)[:500]}
            row |= {f.name: p[f.name][:4000] for f in (spec.fields if spec else ()) if p.get(f.name) and f.name not in PRIVATE + HIDDEN}
            self.others.append(row)
            self.names[e.maltego_entity_id] = ("", row["value"])
        self.chains = [ch.Chain(k, v, library[k].tlp if k in library else "") for k, v in found.items()]
        self.links = [(l.source_id, l.target_id) for l in graph.links]
        self.count = sum(len(c.nodes) for c in self.chains) + len(self.others)
        rest = [library[c.name] for c in self.chains if self.part and c.name in library]      # the text of an element that did not come can have a mark too
        marks = {tools.chain_mark(c) for c in [*self.chains, *rest]} | {tools.others_mark(self.others)}
        self.mark = "RED" if "RED" in marks else "AMBER" if "AMBER" in marks else ""

    def tell(self, say) -> None:
        for c in self.chains:
            say(f"Chain '{c.name or 'without a name'}'{f' ({c.tlp})' if c.tlp else ' (no TLP mark)'}: " + ", ".join(n.short_name for n in c.nodes) + ".")
        if self.others:
            say("Other entities: " + ", ".join(f"{o['type']} '{o['value'][:60]}'" for o in self.others) + ".")

    def rows(self, short: int = 4000) -> dict[str, str]:
        """One line for each entity: the form that a model reads."""
        cut = lambda t: " ".join(t.split())[:short]
        out = {}
        for c in self.chains:
            for n in c.nodes:
                refs = f" | {'targets' if n.eten.layer == 'AN' else 'parents'}: {', '.join(n.refs) or 'none'}"
                out[f"{c.name}|{n.key}"] = f"{n.key} | {n.short_name} | {cut(n.description) or '(no description)'}" + (refs if n.eten.layer != "PCE" or n.refs else "")
        for o in self.others:
            out[f"|{o['type']}|{o['value']}"] = " | ".join(f"{k}: {cut(str(v))}" for k, v in o.items())
        return out

    def title(self) -> str:
        return ", ".join(c.name or "chain without a name" for c in self.chains) or "graph without a chain"


@dataclass
class Live:
    id: str
    data: Data
    seen: float
    since: float = 0.0                                              # when the user connected it
    queue: list[tuple[str, dict]] = field(default_factory=list)     # (number of the offer, offer)
    done: dict[str, str] = field(default_factory=dict)              # number of the offer: the result

    @property
    def connected(self) -> bool:
        return time.monotonic() - self.seen < FRESH


GRAPHS: dict[str, Live] = {}
_lock = threading.Lock()
asked: dict = {"graph": "", "names": [], "ids": [], "n": 0}        # the last selection of the action Ask


def update(graph_id: str, graph) -> Live:
    d = Data(graph)
    with _lock:
        g = GRAPHS.get(graph_id)
        if g:
            if not g.connected:
                g.since = time.monotonic()
            g.data, g.seen = d, time.monotonic()
        else:
            g = GRAPHS[graph_id] = Live(graph_id, d, time.monotonic(), time.monotonic())
    return g


def take(g: Live) -> list[tuple[str, dict]]:
    with _lock:
        out, g.queue = g.queue, []
    return out


def put(g: Live, number: str, offer: dict) -> None:
    with _lock:
        if number not in g.done and number not in [n for n, _ in g.queue]:
            g.queue.append((number, offer))


def by_ids(ids: set[str]) -> Live | None:
    """The connected graph that holds these entities."""
    best = max((g for g in GRAPHS.values() if g.connected), key=lambda g: (len(ids & set(g.data.names)), g.seen), default=None)
    return best if best and ids & set(best.data.names) else None


def connected() -> list[Live]:
    return sorted((g for g in GRAPHS.values() if g.connected), key=lambda g: -g.seen)

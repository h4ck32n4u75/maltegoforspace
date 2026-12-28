"""One incident chain: its elements, the rules that a chain must obey, and the library of known chains.

One root is one chain. An element never has a link to another chain.
"""
from __future__ import annotations

import json
import os
import re
import zipfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from xml.etree import ElementTree

import yaml

from . import taxonomy as tx

MAX_SHORT_NAME = 32
BUILT_IN = tx.ROOT / "scenarios"


@dataclass
class Node:
    eten: tx.Eten
    short_name: str = ""
    description: str = ""
    parents: list[str] = field(default_factory=list)
    targets: list[str] = field(default_factory=list)
    target_type: str = ""
    source: str = ""
    phase: str = ""
    subsystem: str = ""
    chain: str = ""
    rule: dict = field(default_factory=dict)         # detection signature: name, format, severity, text
    playbook: dict = field(default_factory=dict)     # detection signature: name, steps, owner
    sources: list[dict] = field(default_factory=list)
    x: float = 0.0
    y: float = 0.0

    @property
    def key(self) -> str:
        return str(self.eten)

    @property
    def refs(self) -> list[str]:
        return self.targets if self.eten.layer == "AN" else self.parents


@dataclass
class Chain:
    name: str
    nodes: list[Node]
    tlp: str = ""
    sources: list[dict] = field(default_factory=list)
    title: str = ""
    notes: list[str] = field(default_factory=list)     # the text of the record for each of the five functions

    def get(self, key: str) -> Node | None:
        return next((n for n in self.nodes if n.key == key), None)


@dataclass(frozen=True)
class Finding:
    key: str       # the element, or "" for the chain
    fault: bool    # True is a fault, False is advice
    text: str


def short_name(d: dict, eten: tx.Eten) -> str:
    """The given short name, or the words before the first colon of the description, or the taxonomy label."""
    name = (d.get("short_name") or "").strip()
    if not name:
        head, colon, _ = (d.get("description") or "").partition(":")
        name = head.strip() if colon and len(head.strip()) <= MAX_SHORT_NAME and "\n" not in head.strip() else ""
    return name or label_of(eten)


def label_of(eten: tx.Eten) -> str:
    return eten.label if eten.ordinal == "00" else f"{eten.label} {eten.ordinal}"


def _sources(items) -> list[dict]:
    return [{"title": s, "url": s} if isinstance(s, str) else dict(s) for s in items or []]


# --- read ------------------------------------------------------------------

def parse(d: dict) -> Chain:
    """Reads one chain of a chain file. It does not check it. A name that cannot be read stops with a message."""
    chain = str(d.get("name") or "chain").strip()
    nodes: list[Node] = []

    def add(e: dict, parent: str | None) -> Node:
        eten = tx.Eten.parse(e["eten"])
        n = Node(eten, short_name(e, eten), (e.get("description") or "").strip(), chain=chain, subsystem=str(e.get("subsystem") or ""),
                 parents=([parent] if parent else []) + [str(p).strip() for p in e.get("additional_parents") or []],
                 sources=_sources(e.get("sources")))
        nodes.append(n)
        return n

    def walk(e: dict, parent: str | None, below: tuple[str, ...]) -> None:
        n = add(e, parent)
        for c in (e.get(below[0]) or []) if below else []:
            walk(c, n.key, below[1:])

    for pce in d.get("pces") or ([d["pce"]] if d.get("pce") else []):
        walk(pce, None, ("segments", "services", "assets"))
    for an in d.get("analytics") or []:
        n = add(an, None)
        n.targets = [str(t).strip() for t in an.get("target_refs") or []]
        n.target_type = an.get("target_type") or tx.TARGET_TYPE.get(n.eten.tag, "")
        n.source, n.phase = an.get("source") or "", an.get("phase") or ""
        n.rule, n.playbook = dict(an.get("rule") or {}), dict(an.get("playbook") or {})
    return Chain(chain, nodes, str(d.get("tlp") or ""), _sources(d.get("sources")), str(d.get("title") or ""))


def read_file(path: Path) -> list[Chain]:
    return [parse(d) for d in yaml.safe_load(path.read_text(encoding="utf-8"))["scenarios"]]


_MTG = "{http://maltego.paterva.com/xml/mtgx}"
MAX_GRAPH = 50_000_000


def read_graph(path: Path) -> tuple[list[Chain], list[str]]:
    """Reads a saved graph (.mtgx). Returns its chains, and a message for each thing that is not an element."""
    with zipfile.ZipFile(path) as z:
        info = next((i for i in z.infolist() if re.fullmatch(r"Graphs/[^/]+\.graphml", i.filename)), None)
        if info is None:
            raise ValueError(f"{path.name} is not a Maltego graph")
        if info.file_size > MAX_GRAPH:
            raise ValueError(f"{path.name} is too large")
        raw = z.read(info)
    if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise ValueError(f"{path.name} holds a document type, which is not allowed")
    rows, notes = [], []
    for e in ElementTree.fromstring(raw).iter(_MTG + "MaltegoEntity"):
        rows.append((e.get("type", ""), {p.get("name"): (p.findtext(_MTG + "Value") or "") for p in e.iter(_MTG + "Property")}))
    chains: dict[str, Chain] = {}
    for type_id, props in rows:
        n, why = from_properties(type_id, props)
        if n is None:
            notes.append(why)
            continue
        c = n.chain or path.stem
        n.chain = c
        chains.setdefault(c, Chain(c, [])).nodes.append(n)
    return list(chains.values()), notes


def from_properties(type_id: str, props: dict) -> tuple[Node | None, str]:
    """An element from the fields of an entity. Old graphs have no short name and no chain name."""
    get = lambda k: str(props.get(k) or "").strip()
    e = next((e for e in tx.elements().values() if e.type_id == type_id), None)
    if e is None:
        return None, f"{type_id} is not an element of the taxonomy"
    try:
        eten = tx.Eten.parse(get(e.main_property))
    except ValueError as err:
        return None, str(err)
    if eten.element != e:
        return None, f"{eten}: the full name and the icon do not agree. The icon is {e.layer}-{e.tag}"
    split = lambda k: [r.strip() for r in get(k).split(",") if r.strip()]
    an = eten.layer == "AN"
    return Node(eten, get("short_name") or short_name({"description": get("description")}, eten), get("description"),
                parents=[] if an else split("parent"), targets=split("target_refs") if an else [], target_type=get("target_type"),
                source=get("source"), phase=get("phase"), subsystem=get("subsystem"), chain=get("chain")), ""


# --- check -----------------------------------------------------------------

def check(nodes: list[Node], coverage: bool = True, whole: bool = True) -> list[Finding]:
    """The rules of the method for one chain. whole=False: the list can be a part of the chain, so a name that is
    not in it is not a fault."""
    out: list[Finding] = []
    fault = lambda k, t: out.append(Finding(k, True, t))
    advice = lambda k, t: out.append(Finding(k, False, t))
    by: dict[str, Node] = {}
    for n in nodes:
        if n.key in by:
            fault(n.key, "This full name is in the chain two times. Give one of them the next ordinal.")
        by.setdefault(n.key, n)
    for n in nodes:
        e, layer = n.eten.element, n.eten.layer
        if n.eten.label != e.eten_label:
            fault(n.key, f"The label must be '{e.eten_label}', as in the taxonomy.")
        if not re.fullmatch(r"\d\d", n.eten.ordinal):
            fault(n.key, "The ordinal must have two digits, for example 00.")
        if len(n.short_name) > MAX_SHORT_NAME:
            fault(n.key, f"The short name has {len(n.short_name)} characters. The limit is {MAX_SHORT_NAME}.")
        if not n.description:
            advice(n.key, "The description is empty.")
        if layer in tx.PARENT_LAYER and not n.parents:
            fault(n.key, f"It has no parent. A {layer} element needs a parent in the layer {tx.PARENT_LAYER[layer]}.")
        if layer == "PCE" and n.parents:
            fault(n.key, "An environment is the start of a chain. It cannot have a parent.")
        if layer == "AN":
            if not n.targets:
                fault(n.key, "It has no target.")
            want = tx.TARGET_TYPE[n.eten.tag]
            if n.target_type != want:
                fault(n.key, f"The target type must be {want} ({tx.TARGET_NAME[want]}).")
        if len(set(n.refs)) != len(n.refs):
            fault(n.key, "It names the same element two times.")
        for r in n.refs:
            word = "target" if layer == "AN" else "parent"
            try:
                t = tx.Eten.parse(r)
            except ValueError as err:
                fault(n.key, f"The {word} cannot be read: {err}.")
                continue
            if r not in by and not whole:
                advice(n.key, f"This check does not see the {word} {r}. Select all elements and run Check This Graph.")
            elif r not in by:
                fault(n.key, f"The {word} {r} is not in the chain.")
            if layer == "AN" and t.layer == "AN":
                fault(n.key, f"The target {r} is not in the layers 1 to 4.")
            elif layer != "AN" and t.layer != tx.PARENT_LAYER.get(layer) and layer != "PCE":
                fault(n.key, f"The parent {r} is in the wrong layer. It must be {tx.PARENT_LAYER.get(layer)}.")
    if coverage:
        used = {r for n in nodes for r in n.refs}
        for n in nodes:
            if n.eten.layer in ("PCE", "SEG") and n.key not in used:
                advice(n.key, "No element uses it.")
        have = {n.eten.tag for n in nodes if n.eten.layer == "AN"}
        if not nodes:
            fault("", "The chain is empty.")
        for tag, text in (("THR", "a threat"), ("ATT", "an attack path"), ("DET", "a detection signature"), ("RES", "a resilience measure")):
            if tag not in have:
                advice("", f"The chain has no {text.split(' ', 1)[1]}. A full chain has {text}.")
        hit = lambda tag: {t for n in nodes if n.eten.layer == "AN" and n.eten.tag == tag for t in n.targets}
        for n in nodes:
            if n.eten.layer == "AN" and n.eten.tag in ("THR", "ATT") and "DET" in have and not set(n.targets) & hit("DET"):
                advice(n.key, "No detection signature has the same target.")
    return out


def must_be_good(c: Chain) -> Chain:
    """Stops with one clear message if the chain has a fault."""
    bad = [f for f in check(c.nodes, coverage=False) if f.fault]
    if bad:
        raise ValueError(f"{c.name}: " + " ".join(f"{f.key}: {f.text}" for f in bad))
    return c


# --- the library -----------------------------------------------------------

def _state() -> Path:
    from . import service
    return service.STATE / "chains"


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:80] or "chain"


def _dump(c: Chain) -> dict:
    d = asdict(c)
    for n in d["nodes"]:
        n["eten"] = ":".join(n["eten"][k] for k in ("layer", "tag", "label", "ordinal"))
    return d


def _load(d: dict) -> Chain:
    return Chain(**{**d, "nodes": [Node(**{**n, "eten": tx.Eten.parse(n["eten"])}) for n in d["nodes"]]})


def remember(c: Chain) -> None:
    """Keeps a chain on this computer, so that the transforms know all its elements."""
    folder = _state()
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    f = folder / f"{_slug(c.name)}.json"
    tmp = f.with_suffix(".tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as h:
        json.dump(_dump(c), h, ensure_ascii=False)
    tmp.replace(f)


def forget(name: str) -> None:
    """Removes the copy on this computer. Only for a new incident whose root is done again."""
    (_state() / f"{_slug(name)}.json").unlink(missing_ok=True)


def library() -> dict[str, Chain]:
    """Every chain that this computer knows. A chain that the user built replaces a supplied one with the same name."""
    out: dict[str, Chain] = {}
    for f in sorted(BUILT_IN.glob("*/scenarios.yaml")):
        for c in read_file(f):
            out[c.name] = c
    for f in sorted(_state().glob("*.json")) if _state().is_dir() else []:
        try:
            c = _load(json.loads(f.read_text(encoding="utf-8")))
            out[c.name] = c
        except (ValueError, KeyError, TypeError):
            continue    # a damaged file must not stop the other chains
    return out


def find(name: str) -> Chain | None:
    return library().get(name) if name else None

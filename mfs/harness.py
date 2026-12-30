"""The five functions of METEORSTORM, one after the other, for one chain.

An incident of the record is shown as it is. A new incident is done by a model or a person, one function at a time. The program
checks each result with the rules of the function. A result that fails goes back with the rule. The user accepts it.
The present function is read from the graph, so the bar in the window and the graph always agree.
"""
from __future__ import annotations

import json
import re
import threading
from dataclasses import replace
from pathlib import Path

import yaml

from . import chain as ch, misp, proposals, ruletest, scor, skills, sources, success, taxonomy as tx
from .success import Fault
from .texts import T as text_of

TITLES = ("Concept of Operations", "Contextualized Threat Modeling", "Converged Detection Engineering", "Incident Response Preparation", "Adversary Management")
TAGS = (None, "THR", "ATT", "DET", "RES")
KEPT = {"IOC": 2, "IOA": 2}             # indicators belong to detection engineering
BEGINS = {"SVC": ("The service that ",), "HW": ("The physical ",), "FW": ("The embedded ",), "DA": ("The stored ", "The transmitted "), "SI": ("The transmitted ",)}
STAGES = ("assess", "contain", "recover", "report")
LEVEL = {"reversible": "solo", "disruptive": "collaborative", "irreversible": "escalated"}
ROLE = {"cyber": "Security Operations", "space": "Satellite Operations"}
OWNER = "Rule of the owner for public incidents, 2026-12-27"        # HARNESS.md, MAIN PURPOSE
STATES = ("Available", "Partial", "Gap", "unassessed")
KINDS = {"PCE": "zone", "SEG": "enclave", "SVC": "responsibility", "AST": "concrete element"}        # the words of the layer gates
SOURCE_KINDS = ("threat-intelligence report", "government attribution", "peer-shared profile", "OSINT", "internal hunt")
GOALS = ("Anticipate", "Withstand", "Recover", "Adapt")
TOLD = ("notes", "names", "conflicts", "exclusions", "other_threats", "thin_coverage", "counts")      # what the elements do not hold
_lock = threading.RLock()


def title(i: int) -> str:
    return f"Function {i + 1:02}, {TITLES[i]}"


def part(n: ch.Node) -> int:
    """The function that makes this element."""
    return 0 if n.eten.layer != "AN" else TAGS.index(n.eten.tag) if n.eten.tag in TAGS else KEPT[n.eten.tag]


# --- state: which chains go through the functions ---------------------------

def _file() -> Path:
    from . import service
    return service.STATE / "functions.json"


def _all() -> dict:
    try:
        return json.loads(_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def state(name: str) -> dict | None:
    return _all().get(name)


def _keep(name: str, **new) -> dict:
    with _lock:
        d = _all()
        d[name] = d.get(name, {}) | new
        _file().parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        proposals._save(_file(), d)
        return d[name]


# --- open -------------------------------------------------------------------

def find(words: str) -> list[ch.Chain | misp.Record]:
    """Incidents with these words in the name: on this computer, or in the MISP of the user."""
    w = re.sub(r"^\s*open\s+(the\s+)?(incident\s+)?", "", words.strip(), flags=re.I).lower().split()
    if not w or len(w) > 8 or "?" in words:
        return []
    fits = lambda name: all(re.search(rf"(?<!\w){re.escape(x)}", name.lower()) for x in w)
    here = [c for c in ch.library().values() if fits(c.name)]
    here += [ch.Chain(k, []) for k in _all() if own(k) and not ch.find(k) and fits(k)]      # work of the user that has no element yet
    if here and all(c.notes for c in here):
        return here
    try:
        got = [r for r in misp.search(re.sub(r"^\d\d ", "", " ".join(w)), "incident") if fits(r.title)]
    except Exception:                  # no MISP, or it does not answer: use what is on this computer
        got = []
    names = {r.title for r in got}
    return got + [c for c in here if c.title not in names and c.name not in names]


def own(name: str) -> bool:
    """An incident that the user models. It is no record: it opens with all its elements and goes on at its present function."""
    return (state(name) or {}).get("kind") == "new"


def open_record(x: ch.Chain | misp.Record) -> ch.Chain:
    if isinstance(x, ch.Chain) and own(x.name):
        return ch.find(x.name) or x
    c = x if isinstance(x, ch.Chain) else misp.incident_chain(x.uuid)
    if own(c.name):
        raise ValueError(f"The name '{c.name}' is in use for your own incident.")
    ch.remember(ch.must_be_good(c))
    _keep(c.name, kind="record", at=0)
    return c


def start(name: str) -> str:
    name = " ".join(name.split())[:80]
    if not name:
        raise ValueError("Give the incident a name.")
    if ch.find(name) or state(name):
        raise ValueError(f"The name '{name}' is in use. Choose another name.")
    for s in sources.of(name):            # left from a name that was never modelled
        sources.drop(name, s["id"])
    _keep(name, kind="new", root=False, chain=False, sources="", nothing="", found={}, scope={}, scoped=False, tokens={}, metered=True)
    return name


def look_in_misp(name: str) -> None:
    """Before function 01: is this incident already in the MISP of the user, or on this computer? The user then opens it, uses it as a source, or goes on."""
    try:
        rows = [{"title": r.title, "id": r.uuid, "kind": r.kind, "number": r.number, "date": r.date, "tag": (r.tags or [""])[0] if r.kind == "incident" else ""}
                for r in misp.same_incident(name, [s["url"] for s in sources.of(name) if s["url"]])]
        why = ""
    except Exception as e:             # no MISP, or it does not answer: the work can go on, and the user sees that nobody looked
        rows, why = [], str(e) if isinstance(e, ValueError) else type(e).__name__
    here = {r["title"] for r in rows}
    words = [w.lower() for w in misp.special(name)]
    rows += [{"title": c.name, "id": "", "kind": "here", "number": "", "date": "", "tag": ""} for c in ch.library().values() if c.name not in here and c.name != name and any(w in c.name.lower() for w in words)]
    _keep(name, known=rows, not_searched=why)


def signature(name: str, nodes: list[ch.Node]) -> str:
    """Did both agents pass exactly these elements? For the person who sends or shares the chain."""
    s = state(name) or {}
    if s.get("kind") != "new":
        return "This chain has no review by the two agents."
    r = _reviews(s, joined(name, nodes))
    lead, rev = r.get("lead"), r.get("reviewer")
    told = "The Chain Reviewer did not read it." if not rev else "The Chain Reviewer read an older version, or not all of these elements." if not rev["valid"] else f"The Chain Reviewer: {rev['verdict']}, {sum(x['severity'] != 'NOTE' for x in rev.get('findings', []))} correction(s) asked."
    if lead and lead["valid"] and lead["verdict"] == "PASS":
        return f"SIGNED by the Lead Analyst, a language model, for exactly these elements. {told}"
    why = "did not read it" if not lead else "read an older version, or not all of these elements" if not lead["valid"] else f"gave the verdict {lead['verdict']}"
    return f"NOT SIGNED: the Lead Analyst {why}. {told}"


def about(name: str, nodes: list[ch.Node] | None = None) -> str:
    """The record of the work for a draft in MISP: what the elements do not hold. nodes: the elements of the draft."""
    s = state(name) or {}
    if s.get("kind") != "new":
        return ""
    keep = lambda r: {k: r[k] for k in ("verdict", "model", "date", "sha256") if k in r}
    return yaml.safe_dump({"chain": name, "model used": s.get("model", ""), "sources": [{k: x[k] for k in ("id", "title", "url", "sha256") if x[k]} for x in sources.of(name)],
                           "functions": {title(int(k)): {a: b for a, b in v.items() if a in TOLD} for k, v in sorted((s.get("found") or {}).items())}, "scope": s.get("scope") or {},
                           "skill files": {f["file"]: f"{f['version']}, sha256 {f['sha256']}" for v in (s.get("skills") or {}).values() for f in v},
                           "reviews": {k: keep(r) for k, r in (s.get("reviews") or {}).items()}, "signature": signature(name, known(name) if nodes is None else nodes), "confirmed by the user": bool(s.get("chain"))}, sort_keys=False, allow_unicode=True, width=10 ** 6)


def sourcing(name: str) -> bool:
    """A new incident starts with its sources. Function 01 waits until the user confirmed them."""
    s = state(name) or {}
    return s.get("kind") == "new" and (not s.get("sources") or s["sources"] != sources.seal(name))


def may_change_sources(name: str) -> None:
    if (state(name) or {}).get("kind") != "new" or ch.find(name) or _waits(name):
        raise ValueError(text_of("source_fixed"))


def scoping(name: str) -> bool:
    """Function 01, step 1 comes first: no element before the user confirmed the scope. A chain from before this rule has a root and no scope."""
    s = state(name) or {}
    return s.get("kind") == "new" and not s.get("scoped") and not ch.find(name)


def scope_again(name: str) -> None:
    """The user does not confirm the scope. Step 1 starts again."""
    s = state(name) or {}
    if not scoping(name) or not s.get("scope"):
        raise ValueError(text_of("offer_gone"))
    _keep(name, scope={})


def nothing(name: str, reason: str) -> None:
    """The model found no platform to enumerate in the sources."""
    if sourcing(name) or ch.find(name):
        raise ValueError("Only function 01 can end in this way.")
    _keep(name, nothing=" ".join(reason.split())[:1000])


def upto(c: ch.Chain, i: int) -> list[ch.Node]:
    return [n for n in c.nodes if part(n) <= i]


def known(name: str) -> list[ch.Node]:
    """The elements that an open incident has on the graph, from the library. For a graph that is too large for one action of Maltego."""
    s, c = state(name), ch.find(name)
    return [] if not s or not c else upto(c, s.get("at", 0)) if s["kind"] == "record" else c.nodes


def shown(name: str, i: int) -> None:
    _keep(name, at=i)


def keep_review(name: str, role: str, review: dict) -> None:
    """The result of an agent that read the finished chain. A new review by the reviewer comes before a new one by the lead."""
    with _lock:
        old = (state(name) or {}).get("reviews") or {}
        _keep(name, reviews=({} if role == "reviewer" else old) | {role: review})


def again(name: str, i: int) -> list[ch.Node]:
    """The user returns function i to the analyst. Its result and the later results leave the chain. The corrections go to the analyst."""
    with _lock:
        s, c = state(name) or {}, ch.find(name)
        if s.get("kind") != "new" or not c or not 0 <= i <= 4 or not any(part(n) == i for n in c.nodes):
            raise ValueError(text_of("offer_gone"))
        rev = s.get("reviews") or {}
        def said(f: int) -> list[str]:                   # a note is given too, but it is not required
            out = [("Note, not required: " if x["severity"] == "NOTE" else "") + x["finding"] + " " + x["correction"]
                   for x in sorted((rev.get("reviewer") or {}).get("findings", []), key=lambda x: x["severity"] == "NOTE") if x["function"] == f + 1]
            return out + [f"Step {x['step']}: {x['correction']}" for x in (rev.get("lead") or {}).get("returns", []) if x["function"] == f + 1]
        left = [n for n in c.nodes if part(n) < i]
        steps = [x["step"] for x in (rev.get("lead") or {}).get("returns", []) if x["function"] == 1]
        if i == 0 and (1 in steps or not steps):         # the scope stays only if the Lead Analyst returned other steps of function 01
            _keep(name, scope={}, scoped=False)
        ch.remember(replace(c, nodes=left)) if left else ch.forget(name)
        _keep(name, chain=False, root=bool(i) and s.get("root", False), reviews={}, found={k: v for k, v in (s.get("found") or {}).items() if int(k) < i},
              returned={str(f): t for f in range(i, 5) if (t := said(f))}, skills={k: v for k, v in (s.get("skills") or {}).items() if int(k) < i})
        return left


# --- where the chain is now -------------------------------------------------

def present(name: str, nodes: list[ch.Node]) -> int:
    s, have = state(name) or {}, {part(n) for n in nodes}
    if s.get("kind") == "record":
        return max(have, default=0)
    if not s.get("root"):
        return 0
    return next((i for i in range(1, 5) if i not in have), 4)


def joined(name: str, nodes: list[ch.Node]) -> list[ch.Node]:
    """An open graph does not hold the rule, the playbook and the sources. The library does."""
    c = ch.find(name)
    return [replace(n, rule=k.rule, playbook=k.playbook, sources=k.sources) if c and (k := c.get(n.key)) else n for n in nodes]


def anchor(nodes: list[ch.Node]) -> tuple[str, str] | None:
    """The one element and the one ordinal that the chain keeps from AN-THR to AN-RES."""
    t = [n for n in nodes if n.eten.tag == "THR" and n.eten.layer == "AN"]
    return (t[0].targets[0], t[0].eten.ordinal) if len(t) == 1 and len(t[0].targets) == 1 else None


def view(name: str, nodes: list[ch.Node]) -> dict | None:
    """What the window shows. Functions after the present one are not in it."""
    s = state(name)
    if not s:
        return None
    nodes = joined(name, nodes)
    i, c = present(name, nodes), ch.find(name)
    record = s["kind"] == "record"
    have = {part(n) for n in nodes}
    a = anchor(nodes)
    note, _, more = (c.notes[i] if record and c and len(c.notes) == 5 else "").partition("\n")
    wait, rows, scope = sourcing(name), [] if record else sources.of(name), s.get("scope") or {}
    first = not wait and not have and scoping(name)
    ask = ("sources" if rows else "") if wait else ("scope" if scope else "") if first else "" if record or i not in have else "root" if not s.get("root") else "chain" if i == 4 and not s.get("chain") else ""
    return {"chain": name, "record": record, "present": i, "functions": [{"number": f"{k + 1:02}", "title": TITLES[k]} for k in range(i + 1)], "note": note, "more": more.strip(),
            "definitions": [{"name": f"{e.name} ({e.layer}-{e.tag})", "text": e.definition} for e in (tx.elements()["AN", TAGS[i]],)] if i else [],
            "elements": [{"name": n.key, "short_name": n.short_name, "description": n.description, "sources": [] if record else n.sources, "rule": n.rule.get("text", ""), "playbook": n.playbook.get("steps", "")}
                         for n in nodes if part(n) == i],
            "anchor": {"element": a[0], "ordinal": a[1]} if a else None, "next": record and i < 4 and bool(c and any(part(n) > i for n in c.nodes)), "back": record and i > 0,
            "confirm": ask, "scoping": first, "scope": {} if record else scope, "success": successes(name, nodes, i), "empty": i not in have, "done": bool(s.get("chain")) if not record else i == 4,
            "reviews": {} if record else _reviews(s, nodes), "agents": not record and i == 4 and i in have and not _waits(name),
            "sourcing": wait, "waits": not record and _waits(name), "sources": [{k: x[k] for k in ("id", "title", "url", "cut")} | {"count": len(x["text"])} for x in rows], "one_source": len(rows) > 0 and sources.independent(rows) < 2, "nothing": s.get("nothing", ""), "in_misp": s.get("known") or [], "not_searched": s.get("not_searched", ""),
            "found": {} if record else {k: v for k in ("notes", "names", "conflicts", "exclusions") if (v := [y for j in range(i + 1) for y in (s.get("found") or {}).get(str(j), {}).get(k, [])])}}


def _reviews(s: dict, nodes: list[ch.Node]) -> dict:
    from . import agents
    now = agents.seal(nodes) if s.get("reviews") else ""
    return {k: r | {"valid": r["sha256"] == now} for k, r in (s.get("reviews") or {}).items()}


def confirm(name: str, nodes: list[ch.Node]) -> None:
    """Only the user calls this: the root before function 02, and the chain at the end."""
    v = view(name, nodes)
    if not v or not v["confirm"]:
        raise ValueError("Nothing waits for a confirmation.")
    if v["confirm"] == "sources":
        _keep(name, sources=sources.seal(name), nothing="", scope={}, scoped=False)
        return
    if v["confirm"] == "scope":
        _keep(name, scoped=True)
        return
    nodes, c = joined(name, nodes), ch.find(name)
    if c and {n.key for n in nodes} != {n.key for n in c.nodes}:       # the user sees the graph and confirms it
        ch.remember(replace(c, nodes=nodes))
    if bad := [f for f in faults(name, nodes, v["present"]) if f.seen]:
        raise ValueError(" ".join(bad))
    _keep(name, **{v["confirm"]: True})


# --- the rules --------------------------------------------------------------

def _f(i: int, step: int, text: str, row: str = "") -> Fault:
    """Each rule names its clause: the function and its published step. NR is the number in the conflict register of the method.
    row is the condition of mfs/success.py that it breaks."""
    return Fault(f"{title(i)}, step {step}: {text}", row)


def _row(f: ch.Finding) -> tuple[int, str]:
    """The step and the condition of function 01 for a finding of the check."""
    layer = f.key.split(":")[0].lower()
    if "two times. Give" in f.text:
        return 5, "one"
    if "ordinal" in f.text:
        return 5, "ordinal"
    if "label" in f.text:
        return 4, "label"
    if re.search("parent|start of a chain|same element|not in the chain", f.text):
        return 6, "root" if layer == "pce" else layer
    return 8, "fields"


def check_root(nodes: list[ch.Node]) -> list[Fault]:
    root, out = [n for n in nodes if n.eten.layer != "AN"], []
    if not root:
        out.append(_f(0, 2, "the root has no element.", "gate"))
    for f in ch.check(root, coverage=False):
        if f.fault and "short name" in f.text:
            out.append(Fault(f"Limit of the program: {f.key}: {f.text}"))
        elif f.fault:
            step, row = _row(f)
            out.append(_f(0, step, f"{f.key}: {f.text}", row))
    by = {n.key: n for n in root}
    for n in root:
        t = n.description
        if not t:
            out.append(_f(0, 8, f"{n.key} has no description.", "fields"))
        want = BEGINS.get(n.eten.tag if n.eten.layer == "AST" else n.eten.layer)
        if t and want and not t.startswith(want):
            out.append(_f(0, 8, f"the description of {n.key} begins with {' or '.join(repr(w.strip()) for w in want)}.", "service" if n.eten.layer == "SVC" else "begins"))
        if not _ends(n.key, by):
            out.append(_f(0, 6, f"no way up from {n.key} ends at a PCE.", "walk"))
    return out


def _ends(k: str, by: dict[str, ch.Node], on: tuple[str, ...] = ()) -> bool:
    """Each way up from this element ends at a PCE. A way that comes back to itself does not."""
    n = by.get(k)
    return bool(n) and k not in on and (n.eten.layer == "PCE" or bool(n.parents) and all(_ends(p, by, (*on, k)) for p in n.parents))


def _target(i: int, n: ch.Node, root: dict[str, ch.Node]) -> list[Fault]:
    word = tx.TARGET_TYPE[n.eten.tag]
    if len(n.targets) != 1:
        return [_f(i, 5, f"the {word} of {n.key} is exactly one element, not {len(n.targets)}.", "single" if i == 1 else "target")]
    t = n.targets[0]
    if t.startswith("AN:"):
        return [_f(i, 5, f"the {word} of {n.key} is an element of the layers PCE to AST. {t} is analytic.", "target")]
    if t not in root:
        return [_f(i, 5, f"the {word} of {n.key} is an enumerated element of the root. {t} is not in the root.", "target")]
    return []


LAST = {1: "description", 2: "citation", 3: "references", 4: "counters"}      # the condition for the description of an analytic element


def check_chain(nodes: list[ch.Node], upto_function: int = 4) -> list[Fault]:
    """The rules of the functions that the elements show, up to this function. An empty list is a chain without a finding."""
    out, root = check_root(nodes), {n.key: n for n in nodes if n.eten.layer != "AN"}
    by = {t: [n for n in nodes if n.eten.layer == "AN" and n.eten.tag == t] for t in TAGS[1:]}
    threat = {n.eten.ordinal: n for n in by["THR"]}
    for i in range(1, upto_function + 1):
        tag = TAGS[i]
        if not by[tag]:
            out.append(Fault(f"{title(i)}: the chain has no AN-{tag}."))
        for n in by[tag]:
            out += _target(i, n, root)
            t = threat.get(n.eten.ordinal)
            if not re.fullmatch(r"\d\d", n.eten.ordinal) or sum(x.key == n.key for x in by[tag]) > 1:
                out.append(_f(i, 4, f"the ordinal of {n.key} has two digits and is issued once.", "one" if i == 4 and re.fullmatch(r"\d\d", n.eten.ordinal) else "ordinal"))
            if i > 1 and not t:
                out.append(_f(i, 4, f"{n.key} keeps the ordinal of its threat. No threat has the ordinal {n.eten.ordinal}.", "ordinal"))
            elif i > 1 and n.targets != t.targets:
                out.append(_f(i, 5, f"{n.key} inherits the target of {t.key}, {', '.join(t.targets)}. It names {', '.join(n.targets) or 'none'}.", "target"))
            if n.source not in ("observable", "synthetic"):
                out.append(_f(i, 2, f"the SOURCE of {n.key} is observable or synthetic, not '{n.source}'.", "source"))
            if not n.description:
                out.append(_f(i, 6, f"{n.key} has no description.", LAST[i]))
            if tag == "DET":
                out += check_rule(n, root) + check_playbook(n, root)
        if i == 4:
            out += [_f(4, 6, f"{p.key} has no measure with its ordinal.", "every") for p in by["ATT"] if p.eten.ordinal not in {n.eten.ordinal for n in by["RES"]}]
    return out


def check_rule(n: ch.Node, root: dict[str, ch.Node]) -> list[Fault]:
    if not n.rule.get("text"):
        return [_f(3, 2, f"{n.key} has no RootA rule.", "rule")]
    out, r, m = [], {}, {}
    try:
        r = yaml.safe_load(n.rule["text"])
        q, m = r["detection"], r["meteorstorm"]
        good = bool(r["name"]) and q["language"] == "elastic-esql-query" and re.match(r"\s*FROM\s+\S+.*\|", q["body"], re.S | re.I) and list(r)[-1] == "meteorstorm"
        same = m["an"]["eten"] == n.key and [k for k in m["an"] if k in ("toe", "tdm", "tre")] == ["tdm"]
        if m["an"].get("tdm") != (n.targets or [""])[0]:
            out.append(_f(3, 5, f"the METEORSTORM block of {n.key} names the inherited target.", "target"))
        if m.get("playbook") != f"PB-{n.eten.ordinal}":
            out.append(_f(3, 7, f"the rule of {n.key} names its playbook PB-{n.eten.ordinal}.", "both"))
        if wrong := [k for k in ("status", "falsepositives", "title") if k in r]:
            out.append(_f(3, 2, f"the rule of {n.key} has no field {', '.join(wrong)}. Known benign causes go in details.", "fields"))
        if left := [k for k in (f"AN:THR:Threat:{n.eten.ordinal}", f"AN:ATT:Attack Path:{n.eten.ordinal}") if k not in (r.get("references") or [])]:
            out.append(_f(3, 6, f"the references of {n.key} name {', '.join(left)}.", "references"))
    except (yaml.YAMLError, KeyError, TypeError, AttributeError):
        good, same = False, True
    if not good:
        out.append(_f(3, 2, f"the rule of {n.key} is a complete RootA rule with the METEORSTORM block last. The rule of this project is the language Elastic ES|QL (FROM index | ...).", "rule"))
    if not same:
        out.append(_f(3, 2, f"the METEORSTORM block names {n.key} and exactly one target, the TDM.", "block"))
    if good and n.targets and n.targets[0] in root and not _carries(m, n.targets[0], root):
        out.append(_f(3, 2, f"the METEORSTORM block of {n.key} carries the parent chain of {n.targets[0]}, down to its layer.", "block"))
    return out


def _carries(m: dict, k: str, root: dict[str, ch.Node]) -> bool:
    """The block holds one true way up from the target to a PCE, and nothing below the target."""
    layers = ("ast", "svc", "seg", "pce")
    layers = layers[layers.index(root[k].eten.layer.lower()):]
    way = [m.get(l) for l in layers]
    return {l for l in ("pce", "seg", "svc", "ast") if m.get(l)} == set(layers) and way[0] == k and all(b in root and b in root[a].parents for a, b in zip(way, way[1:]))


def _expected(element: str, root: dict[str, ch.Node]) -> str:
    """space for an element of the space or link segment, or of an orbital environment. Else cyber. "cyber or space" for an element with both parents."""
    n = root.get(element)
    near = [n] if n and n.eten.layer in ("PCE", "SEG") else _segments(element, root)
    return " or ".join(sorted({"space" if x.eten.tag in ("SP", "LI", "OR") else "cyber" for x in near})) or "cyber"


def _segments(element: str, root: dict[str, ch.Node]) -> list[ch.Node]:
    """Each segment above an element, in the order of its parents."""
    n = root.get(element)
    if not n or n.eten.layer in ("PCE", "SEG"):
        return [n] if n and n.eten.layer == "SEG" else []
    return list({s.key: s for p in n.parents for s in _segments(p, root)}.values())


def check_playbook(n: ch.Node, root: dict[str, ch.Node]) -> list[Fault]:
    """The minimum of the playbook, all nine points, and the binding of the rule and its playbook."""
    out: list[Fault] = []
    no = lambda row, text: out.append(_f(3, 7, text, row))
    try:
        p = yaml.safe_load(n.playbook.get("text", "") or "{}") or {}
        acts = p.get("actions") or []
        if not acts:
            return [_f(3, 7, f"{n.key} has no playbook.", "both")]
        if p.get("playbook") != f"PB-{n.eten.ordinal}" or p.get("covers") != n.key:
            no("both", f"the playbook PB-{n.eten.ordinal} names its signature {n.key}.")
        if not all(x in str(p.get("trigger")) for x in (n.key, *n.targets)) or not re.search(r"\b(low|medium|high)\b.*\w+ \w+", str(p.get("trigger")), re.I | re.S):
            no("trigger", "the trigger names the signature, the element it watches, the confidence, and why that threshold.")
        for s in STAGES:
            if s not in {a["stage"] for a in acts}:
                no("m1", f"the playbook has no action in the stage {s}.")
        if [a["id"] for a in acts] != [f"ACT:{k:02}" for k in range(len(acts))] or [STAGES.index(a["stage"]) for a in acts] != sorted(STAGES.index(a["stage"]) for a in acts):
            no("m2", "the actions are numbered from ACT:00, in the order of the stages.")
        for a in acts:
            r = a["raci"]
            if left := [k for k in ("stage", "domain", "action", "element", "reversibility", "level") if not a.get(k)]:
                no("m2", f"{a['id']}: {', '.join(left)} is missing.")
            if a["element"] not in root:
                no("m2", f"{a['id']}: {a['element']} is not an enumerated element of the root.")
            if a["domain"] not in _expected(a["element"], root).split(" or ") and not a.get("why"):
                no("m2", f"{a['id']}: the domain departs from the element, so one line says why (NR-22).")
            if r["a"] != "Mission Lead":
                no("m3", f"{a['id']}: Mission Lead is accountable.")
            if not isinstance(r["r"], str) or not r["r"] or r["r"] == "Mission Lead":
                no("m4", f"{a['id']}: exactly one role is responsible, and never Mission Lead.")
            if r["r"] != ROLE.get(a["domain"]):
                no("m5", f"{a['id']}: the responsible role follows the domain.")
            if LEVEL.get(a["reversibility"]) != a["level"]:
                no("m6", f"{a['id']}: the level follows the reversibility.")
            if a["level"] == "collaborative" and not r["c"]:
                no("m7", f"{a['id']}: a collaborative action names its co-signer.")
        if not any(a["element"] in n.targets for a in acts):
            no("m8", "at least one action names the TDM.")
        if not any(a["stage"] == "report" and re.search(r"\b(hour|minute|day|month|immediately)", a["action"]) and re.search(r"(Security|Satellite) Operations", a["action"]) for a in acts):
            no("m9", "a report action names a clock and who starts it (NR-22).")
    except (yaml.YAMLError, KeyError, TypeError, AttributeError, ValueError):
        no("m2", "the playbook cannot be read.")
    return out


# --- the conditions that the elements do not show ---------------------------

def _no_field(i: int, row: str) -> Fault:
    return Fault(f"{title(i)}: the record has no field for this ({row}).", row, False)


def _told(i: int, text: str) -> list[Fault]:
    """A record, or an element that the user added by hand: the conditions are looked for in its text."""
    out = []

    def want(row: str, step: int, pattern: str, missing: str, seen: bool = True) -> None:
        if not re.search(pattern, text, re.S | re.I):
            out.append(Fault(f"{title(i)}, step {step}: {missing}", row, seen))
    if i == 0:
        want("scope", 1, r"Objective: \S.*Requirement", "the scope names the resilience objective and the requirements.")
        want("outside", 1, r"Out of scope: \S.*?\b(because|but)\b", "the scope says what is out of scope and why.")
        out += [_no_field(0, "zone")]
    elif i == 1:
        want("confidence", 6, r"Confidence: \w+[^\n]*\w+ \w+", "the description carries a confidence level with its reason (NR-13).")
        want("excluded", 6, r"Excluded: [^\n]*(Gate: \S|because)", "each excluded candidate has its gate reason.")
        want("coverage", 6, r"(Segments|Coverage): \S", "the coverage of the segments in scope is stated.")
        want("description", 6, r"(What each source says|Source: )", "the description has the source citation.")
        out += [_no_field(1, r) for r in ("kind", "lowest")]
    elif i == 2:
        want("confidence", 2, r"Confidence: \w+[^\n]*\w+ \w+", "the confidence is given with its reason.")
        want("waypoints", 6, r"Waypoints: [^\n,]+, then [^\n,]+, then ", "the path has three waypoints, four at most.")
        want("rds", 7, r"RDS:00 \||RDS: empty list|(Data sources|RDS)[^\n]*\n\s*none", "RDS is answered.")
        want("rss", 8, r"RSS:00 \||RSS: empty list|(Signal sources|RSS)[^\n]*\n\s*none", "RSS is answered.")
        out += [_no_field(2, "observable")]
        if re.search(r"\| unassessed", text) and "owner:" not in text.lower():
            out.append(Fault(f"{title(2)}: the text does not name the owner of each source that is unassessed.", "unassessed", False))
    elif i == 4:
        want("count", 6, r"Recurrence[^\n]*\d", "the recurrence is counted first.")
        want("goal", 2, r"Goal: (Anticipate|Withstand|Recover|Adapt)", "the measure has exactly one goal.")
        want("why", 2, r"Goal: [^\n]*(rejected|because)", "the goal follows from what the measure changes.")
        want("lifecycle", 5, r"Lifecycle[^\n]*(reachable|through|fixed)", "the lifecycle test is recorded.")
        want("cadence", 6, r"Cadence: (in-force|phased|next-build)", "the cadence is in-force, phased or next-build.")
        want("owners", 6, r"Satellite Operations: \S.*Satellite Design and Engineering: \S", "the measure has the part of each department (NR-16).")
        if not re.search(r"Cadence: in-force", text, re.I):
            want("control", 6, r"Compensating control: (?!none)\S|Residual risk: \S", "a measure that is not in force names a compensating control or a residual risk with its owner.")
            want("risk", 6, r"Residual risk: \S[^\n]*Owner: [^\n]*Closed", "a residual risk names its owner and what closes it.")
    return out


def _more(i: int, r: dict, nodes: list[ch.Node]) -> list[Fault]:
    """The conditions of a new incident that its form shows: the scope, the exclusions, the states of the sources, the goal, the cadence."""
    out, root = [], {n.key: n for n in nodes if n.eten.layer != "AN"}
    no = lambda step, row, text: out.append(_f(i, step, text, row))
    n = next((n for n in nodes if n.eten.layer == "AN" and n.eten.tag == TAGS[i]), None) if i else None
    known = lambda k: k in root
    if i == 0:
        what = r.get("kinds") or {}
        for k in root:
            if k in what and what[k] != KINDS[root[k].eten.layer]:
                no(2, "gate", f"{k} is a {root[k].eten.layer}, but the analyst says that it is a {what[k]}. Reclassify it.")
            if root[k].eten.layer == "PCE" and "jurisdiction" not in root[k].description.lower():
                no(8, "zone", f"the description of {k} names the zone, its location, role and jurisdiction, or says that the sources do not state the jurisdiction.")
        have = {l: sum(x.eten.layer == l for x in root.values()) for l in KINDS}
        if r.get("counts") and r["counts"] != have:
            no(8, "counts", f"the counts do not agree. Given: {_counts(r['counts'])}. In the inventory: {_counts(have)}.")
        return out
    if not n:
        return out
    cited = {s["source"] for s in n.sources if s.get("passage")}
    if left := sorted(set(re.findall(r"\bS\d+\b", " ".join(str(r.get(k) or "") for k in ("said", "details", "cannot_see", "actor", "capability", "confidence")))) - cited):
        no(6, LAST[i], f"{n.key} uses {', '.join(left)} and does not cite it. Add a passage of {', '.join(left)}, or remove the statement.")
    if i in (1, 2) and not re.match(r"(High|Medium)\b.{12}" if i == 2 else r"(High|Medium|Low)\b.{12}", r.get("confidence") or "", re.S):
        no(2, "confidence", "the confidence is High or Medium, with the reason.") if i == 2 else no(6, "confidence", "the description carries a confidence level with its reason (NR-13).")
    if i == 1:
        if r.get("source_kind") not in SOURCE_KINDS:
            no(2, "kind", f"the source is one of: {', '.join(SOURCE_KINDS)}.")
        for k in ("actor", "capability"):
            if not r.get(k):
                no(6, "description", f"the description names the {'threat actor or class' if k == 'actor' else 'assessed capability'}.")
        if not cited:
            no(6, "description", "the description has the source citation.")
        if not r.get("lowest_layer"):
            no(5, "lowest", f"say why {', '.join(n.targets)} is the lowest layer that the source resolves.")
        if r.get("exclusions") is None:
            no(6, "excluded", "the list of excluded candidates is missing. An empty list is an answer.")
        for x in r.get("exclusions") or []:
            if not x.get("gate_reason"):
                no(6, "excluded", f"the excluded candidate '{x.get('candidate')}' has no gate reason.")
        for x in r.get("other_threats") or []:
            if not known(x["element"]):
                no(6, "excluded", f"'{x['threat']}' names no enumerated element, so it is an excluded candidate with its gate reason and not another threat.")
        thin = {x["segment"]: x["why"] for x in r.get("thin_coverage") or []}
        for k in (k for k in root if root[k].eten.layer == "SEG" and k not in _covered(n, root)):
            if not thin.get(k):
                no(6, "coverage", f"this threat does not cover {k}. Name it in thin_coverage and say why.")
    if i == 2:
        w = [x["element"] for x in r.get("waypoints") or []]
        if not 3 <= len(w) <= 4:
            no(6, "waypoints", f"the path has three waypoints, four at most, not {len(w)}.")
        if len(w) == 4 and not r.get("fourth_waypoint"):
            no(6, "fourth", "a fourth waypoint names the trust boundary that its pivot crosses, in fourth_waypoint.")
        for x in r.get("waypoints") or []:
            if not known(x["element"]):
                no(6, "waypoints", f"{x['element']} is not an enumerated element of the root.")
            if not x.get("observable"):
                no(6, "observable", f"say what a detection can observe at {x['element']}.")
        for f, step in (("rds", 7), ("rss", 8)):
            if r.get(f) is None:
                no(step, f, f"the field {f.upper()} is missing. An empty list is an answer.")
            for x in r.get(f) or []:
                if not known(x["element"]):
                    no(step, f, f"{x['element']} is not an enumerated element of the root.")
                if x["state"] not in STATES:
                    no(step, f, f"the state of '{x['name']}' is one of: {', '.join(STATES)}.")
                need = {"Available": ("the source identifier in record",) * bool(not x.get("record")), "Partial": ("what is short in record",) * bool(not x.get("record")),
                        "Gap": ("what would close it in record",) * bool(not x.get("record")) + ("its owner",) * bool(not x.get("owner")), "unassessed": ("the owner who must give the state",) * bool(not x.get("owner"))}.get(x["state"], ())
                if need:
                    no(step, x["state"].lower(), f"the source '{x['name']}' has the state {x['state']}, so name {' and '.join(need)}.")
        if r.get("rds") == [] and r.get("rss") == [] and "cannot be detected" not in n.description:
            no(8, "empty", "both source fields are empty. Record the finding that the path as written cannot be detected.")
    if i == 3:
        x = _source_of(r, r.get("path") or {})
        if not x:
            no(6, "available", f"'{r.get('log_source')}' is not a source of the path. Use the exact name of one of them: {', '.join(repr(y['name']) for k in ('rds', 'rss') for y in (r.get('path') or {}).get(k) or []) or 'none'}.")
        elif x["state"] == "Available" and x.get("record", "") not in n.rule.get("text", ""):
            no(6, "available", f"logsource has the identifier of '{x['name']}'.")
        elif x["state"] == "Partial" and not r.get("cannot_see"):
            no(6, "partial", f"the source '{x['name']}' is Partial, so details says what the rule cannot see.")
        elif x["state"] == "Gap" and (not r.get("gap_owner") or "gap-blocked" not in n.playbook.get("text", "")):
            no(7, "gap", f"the source '{x['name']}' has the state Gap, so the playbook is gap-blocked and names the owner in gap_owner.")
        if not cited and "no source states this" not in n.description:
            no(6, "references", "the description has the source citation.")
        for x in ("details", "cannot_see"):
            if not r.get(x):
                no(2, "rule", f"details has the {'benign causes' if x == 'details' else 'known limits: what the rule cannot see'}.")
    if i == 4:
        cad, control, risk = r.get("cadence"), r.get("compensating_controls") or [], r.get("residual_risks") or []
        if "Recurrence: " not in n.description:
            no(6, "count", "the recurrence is counted first.")
        if r.get("goal") not in GOALS:
            no(2, "goal", f"the measure has exactly one goal: {', '.join(GOALS)}.")
        if not r.get("goal_reason"):
            no(2, "why", "say what the measure changes about the attack, and which other goal you rejected.")
        if r.get("lifecycle") not in ("reachable", "through", "fixed"):
            no(5, "lifecycle", "the lifecycle is reachable, through or fixed.")
        if cad not in ("in-force", "phased", "next-build"):
            no(6, "cadence", "the cadence is in-force, phased or next-build.")
        if r.get("lifecycle") == "fixed" and cad == "in-force":
            no(5, "lifecycle", "a fixed element cannot be changed in service. The cadence is next-build or phased.")
        if cad != "in-force" and not control and not risk:
            no(6, "control", "a measure that is not in force names a compensating control or a residual risk with its owner.")
        if cad == "in-force" and (control or risk):
            no(6, "inforce", "the measure is in force, so compensating_controls and residual_risks are empty.")
        for x in control:
            if not known(x["element"]) or not x.get("control"):
                no(6, "applied", f"a compensating control names the element it is applied to. '{x['element']}' is not in the root.")
        for x in risk:
            if not (x.get("owner") and x.get("closed_by")):
                no(6, "risk", f"the residual risk '{x.get('risk', '')[:60]}' names its owner and what closes it.")
        for k in ("satellite_operations", "satellite_design_and_engineering"):
            if not r.get(k):
                no(6, "owners", f"the part of {k.replace('_', ' ')} is missing (NR-16).")
        if not all(f"AN:{x}:{n.eten.ordinal}" in n.description for x in ("THR:Threat", "ATT:Attack Path")):
            no(6, "counters", "the description names the AN-THR and the AN-ATT that the measure counters.")
    return out


def _line(t: str) -> str:
    """A text of the analyst inside a sentence of the program: no full stop at its end."""
    return t.strip().rstrip(".")


def _covered(n: ch.Node, root: dict[str, ch.Node]) -> set[str]:
    return {s.key for t in n.targets for s in _segments(t, root)} | set(n.targets)


def _counts(d: dict) -> str:
    return ", ".join(f"{d.get(l, 0)} {l}" for l in KINDS)


def _source_of(r: dict, path: dict) -> dict | None:
    """The required source of function 03 that the rule reads."""
    return next((x for k in ("rds", "rss") for x in path.get(k) or [] if x["name"] == r.get("log_source")), None)


def faults(name: str, nodes: list[ch.Node], upto_function: int) -> list[Fault]:
    """Every condition of the functions that this chain does not meet: from its elements, its scope and the kept results."""
    s, c, nodes = state(name) or {}, ch.find(name), joined(name, nodes)
    out, found, text = check_chain(nodes, upto_function), s.get("found") or {}, lambda i: "\n".join(n.description for n in nodes if n.eten.layer == "AN" and n.eten.tag == TAGS[i])
    for i in range(upto_function + 1):
        if s.get("kind") == "new":
            if i == 0:
                out += _scope_faults(s.get("scope") or {}, bool(s.get("scoped")))
            if i == 3 and "3" in found:
                found = found | {"3": found["3"] | {"path": found.get("2") or {}}}
            out += _more(i, {k: v for k, v in found[str(i)].items() if k != "counts"}, nodes) if str(i) in found else [] if i == 0 else _told(i, text(i))
        else:
            out += _told(i, f"{c.notes[i] if c and len(c.notes) == 5 else ''}\n{text(i) if i else ''}")
        if i == 0 and c:              # the inventory of this computer against the graph
            a, b = ({l: sum(n.eten.layer == l for n in x) for l in KINDS} for x in (nodes, c.nodes))
            if a != b:
                out.append(_f(0, 8, f"the counts do not agree. On the graph: {_counts(a)}. In the inventory: {_counts(b)}. If you confirm, the graph becomes the inventory.", "counts"))
    return list(dict.fromkeys(out))


def _scope_faults(r: dict, confirmed: bool = True) -> list[Fault]:
    out = []
    if not (r.get("objective") and r.get("requirement")):
        out.append(_f(0, 1, "the scope names the resilience objective and the requirements that drive the decomposition.", "scope"))
    elif not confirmed:
        out.append(_f(0, 1, "the user did not confirm the scope.", "scope"))
    if not r.get("out_of_scope") or not all(x.get("what") and x.get("why") for x in r["out_of_scope"]):
        out.append(_f(0, 1, "the scope says what is out of scope and why.", "outside"))
    return out


def successes(name: str, nodes: list[ch.Node], upto_function: int) -> list[list[dict]]:
    """The success conditions of each function that has a result, each with pass or fail and its clause."""
    s, every, out = state(name) or {}, faults(name, nodes, upto_function), []
    root = [x for x in nodes if x.eten.layer != "AN"]
    for i in range(upto_function + 1):
        n = next((x for x in nodes if x.eten.layer == "AN" and x.eten.tag == TAGS[i]), None) if i else None
        if not (n if i else root):
            out.append([])
            continue
        proof = {"ordinal": n.eten.ordinal, "target": ", ".join(n.targets), "source": n.source} if n else {
            "counts": _counts({l: sum(x.eten.layer == l for x in root) for l in KINDS}), "scope": (s.get("scope") or {}).get("objective", ""),
            "svc": "; ".join(f"{x.key}: DISTRIBUTED {'Y' if len(x.parents) > 1 else 'N'}" for x in root if x.eten.layer == "SVC")}
        out.append(success.rows(i, [f for f in every if f.startswith(title(i))], proof))
    return out


# --- a new incident: the task for one function, and its result --------------

_T = {"type": "string"}


def _form(must: dict, may: dict | None = None) -> dict:
    return {"type": "object", "properties": must | (may or {}), "required": list(must), "additionalProperties": False}


def _pick(*v: str) -> dict:
    return {"type": "string", "enum": list(v)}


def _rows(**f) -> dict:
    return {"type": "array", "items": _form(f)}


_N = {"type": "integer"}
_BASED = {"passages": _rows(source=_T | {"description": "The id, for example S1."}, words=_T | {"description": "A sentence or a part of it, copied exactly from this source."}) | {"description": "The passages that support it. Empty if no source states it."},
          "standing": _pick("Confirmed", "Assessed", "Alleged", "Unknown") | {"description": "As the sources state it. Unknown if there is no passage."}}
_AN = {"short_name": _T | {"description": "At most 32 characters."}, "description": _T, "target": _T | {"description": "One full name from the root, for example AST:SW:Software:00."},
       "origin": _pick("observable", "synthetic") | {"description": "SOURCE of the entry."}, **_BASED}
_SOURCES = _rows(name=_T, element=_T, state=_pick(*STATES), record=_T | {"description": "Available: the source identifier. Partial: what is short. Gap: what would close it. Empty if unassessed."},
                 owner=_T | {"description": "The department or team that holds the source, or must give its state. Mark your own proposal as proposed. Empty if the state is Available or Partial."}, **_BASED)
_CONFLICTS = _rows(question=_T, positions=_rows(source=_T, words=_T)) | {"description": "What the sources state in different ways. Give each position. Do not decide."}
_LOGS = _rows(row=_T | {"description": "One log row as a JSON object in a text. {n} becomes the number of the copy. If the query uses @timestamp, give the time of the first copy, for example 2026-01-01T00:00:00Z."}, count=_N | {"description": "How many copies, 1 or more."}, step_seconds=_N | {"description": "Seconds between the copies."})
SCOPE = _form({"objective": _T | {"description": "The resilience objective."}, "requirement": _T | {"description": "The requirements that drive the decomposition."}, "in_scope": _T,
               "out_of_scope": _rows(what=_T, why=_T) | {"description": "What you do not enumerate, and why. One row or more."}})
FORMS = (
    _form({"elements": _rows(kind=_pick(*KINDS.values()) | {"description": "What this thing is. Decide it before the layer."}, name=_T | {"description": "LAYER:TAG:LABEL:ORDINAL"}, short_name=_T | {"description": "At most 32 characters."},
                             description=_T | {"description": "One sentence. A PCE also names its jurisdiction, or says that the sources do not state the jurisdiction."},
                             parents={"type": "array", "items": _T} | {"description": "Every parent. A service names every segment that it runs in. An asset names every service that it carries."}, **_BASED),
           "counts": _form({l: _N for l in KINDS}) | {"description": "How many elements each layer has in this form. The program compares."},
           "names": _rows(source=_T, name=_T | {"description": "The name exactly as this source writes it."}, element=_T) | {"description": "The table of names: each name that a source uses for an element, if it is not the short name."}, "conflicts": _CONFLICTS}),
    _form({"source_kind": _pick(*SOURCE_KINDS)} | _AN | {"lowest_layer": _T | {"description": "Why this is the lowest layer that the source resolves."}, "actor": _T | {"description": "The threat actor or class."},
                 "capability": _T | {"description": "The assessed capability, with each means that the sources name."}, "confidence": _T | {"description": "High, Medium or Low, and the reason."},
                 "exclusions": _rows(candidate=_T, gate_reason=_T) | {"description": "Candidates with no enumerable target. An empty list if there is none."},
                 "other_threats": _rows(threat=_T, element=_T) | {"description": "Other threats of the sources with an enumerable target. Each needs its own ordinal and chain, so it stays an open point. An empty list if there is none."},
                 "thin_coverage": _rows(segment=_T, why=_T) | {"description": "One row for each SEG of the root that this threat does not cover."}}, {"conflicts": _CONFLICTS}),
    _form(_AN | {"confidence": _T, "waypoints": _rows(element=_T, observable=_T | {"description": "What the adversary must do here that a detection can observe."}, **_BASED) | {"description": "3 full names, 4 at most, from entry to objective."}, "rds": _SOURCES, "rss": _SOURCES},
          {"fourth_waypoint": _T | {"description": "Only with four waypoints: the trust boundary that the second pivot crosses."}, "conflicts": _CONFLICTS}),
    _form(_AN | {"details": _T | {"description": "Known benign causes."}, "cannot_see": _T | {"description": "Exactly what the rule cannot see. In ES|QL a comparison with an empty field is not true (use IS NULL), and a fixed time block can split a burst."}, "severity": _pick("low", "medium", "high", "critical"),
                 "log_product": _T, "log_service": _T, "log_source": _T | {"description": "The exact name of one required source of function 03."}, "query": _T | {"description": "Elastic ES|QL: FROM index | WHERE ... | STATS ..."},
                 "trigger": _T | {"description": "What fires."}, "trigger_confidence": _pick("low", "medium", "high"), "trigger_reason": _T | {"description": "Why the playbook runs at this confidence and not at a higher one."},
                 "log_fields": _rows(name=_T, type=_pick(*ruletest.KINDS)), "logs_alert": _LOGS | {"description": "Synthetic log rows that must give an alert."}, "logs_normal": _LOGS | {"description": "Synthetic normal log rows that must not give an alert, with the benign causes."},
                 "actions": _rows(stage=_pick(*STAGES), domain=_pick("cyber", "space"), action=_T | {"description": "An imperative that a person can do at 02:00, also for an element that is offline. If no source states what to do when the element is offline, write that and name the open point. Do not invent a fallback. A report action names its clock and who starts it, Security Operations or Satellite Operations (NR-22)."}, element=_T, reversibility=_pick(*LEVEL), why=_T | {"description": "One line if the domain departs from expected_domain of the element. Else an empty text."})},
          {"segment": _T | {"description": "The full name of the one SEG that holds the watched element. Only if the target has more than one SEG above it."}, "gap_owner": _T | {"description": "Only if the source of the rule has the state Gap: who must close the gap."}}),
    _form(_AN | {"goal": _pick(*GOALS), "goal_reason": _T | {"description": "What the measure changes about the attack, and which other goal you rejected and why."}, "lifecycle": _pick("reachable", "through", "fixed"), "cadence": _pick("in-force", "phased", "next-build"),
                 "satellite_operations": _T, "satellite_design_and_engineering": _T,
                 "compensating_controls": _rows(element=_T | {"description": "The full name of the element it is applied to."}, control=_T) | {"description": "An empty list if the cadence is in-force."},
                 "residual_risks": _rows(risk=_T, owner=_T, closed_by=_T) | {"description": "An empty list if the cadence is in-force."}}),
)

for _one in (SCOPE, *FORMS):
    _one["properties"]["notes"] = _T | {"description": "What you decided at the steps, why, and what you rejected. At most 120 words."}


def form(name: str, i: int) -> dict:
    """The form of the present result. Function 01 has two: the scope, and after its confirmation the elements."""
    return SCOPE if i == 0 and scoping(name) and not (state(name) or {}).get("scoped") else FORMS[i]


def _waits(name: str) -> bool:
    return any(p["chain"] == name for p in proposals.waiting())


def task(name: str, nodes: list[ch.Node]) -> dict:
    """The present function of a new incident: its steps, its form and what is inherited."""
    v = view(name, nodes)
    if not v or v["record"]:
        raise ValueError("This chain is not a new incident.")
    i = v["present"]
    if v["sourcing"]:
        return {"chain": name, "status": text_of("source_unconfirmed")}
    if v["nothing"]:
        return {"chain": name, "status": f"There is nothing to model: {v['nothing']}"}
    if v["done"]:
        return {"chain": name, "status": "The user confirmed the chain. All five functions are complete."}
    if v["confirm"]:
        return {"chain": name, "status": f"{title(i)} is on the graph. Now the user confirms the {v['confirm']}. You cannot do this."}
    if _waits(name):
        return {"chain": name, "status": f"The result of {title(i)} is proposed. Now the user accepts or refuses it. You cannot do this."}
    first = form(name, i) is SCOPE
    d = {"chain": name, "function": title(i), "now": "Step 1 only: set the SCOPE. No element is enumerated before the user confirms it." if first else "Steps 2 to 8 for each element. The user confirmed the scope." if i == 0 else "All steps.",
         "steps": skills.read(skills.FUNCTIONS[i]), "form": form(name, i)}
    if not first and state(name).get("scope"):
        d["scope"] = state(name)["scope"]
    if said := (state(name).get("returned") or {}).get(str(i)):
        d["returned"] = said
    if not first and (old := (state(name).get("forms") or {}).get(str(i))):      # done again: without its own text the model writes all of it new, with new faults
        d["your_result_before"] = {"rule": "Correct only what the findings in returned or the user name. Keep each other field word for word. Change a name only if an earlier function changed that element. The notes describe the final result and its steps, not the history of the corrections.", "form": old}
    if i:
        e, a = tx.elements()["AN", TAGS[i]], anchor(nodes)
        d |= {"definition": e.definition, "root": [n.key + " | " + n.short_name for n in nodes if n.eten.layer != "AN"], "inherited": {"element": a[0], "ordinal": a[1]} if a else "None yet. This function sets the target."}
    if i == 4:
        d["recurrence"] = _count(name, nodes)
    if i == 3:
        d["sources_of_the_path"] = [{k2: x.get(k2, "") for k2 in ("name", "element", "state", "record", "owner")} for k in ("rds", "rss") for x in ((state(name).get("found") or {}).get("2") or {}).get(k, [])]
        d["expected_domain"] = {k: _expected(k, {n.key: n for n in nodes}) for k in (n.key for n in nodes if n.eten.layer != "AN")} | {"rule": "An action with a different domain on this element needs a line in why (NR-22). If the element permits cyber or space, say in why what the action changes: information-system state is cyber, mission operational state is space."}
    return d


def _count(name: str, nodes: list[ch.Node]) -> dict[str, int]:
    """Function 05 counts first: how often the threat, the path and the detection use each element of the root."""
    path = ((state(name) or {}).get("found") or {}).get("2", {})
    used = [t for n in nodes if n.eten.layer == "AN" for t in n.targets] + [x["element"] for k in ("waypoints", "rds", "rss") for x in path.get(k, [])]
    return dict(sorted(((k, used.count(k)) for k in set(used)), key=lambda x: (-x[1], x[0])))


def _rootA(name: str, n: ch.Node, r: dict, nodes: list[ch.Node]) -> str:
    """The rule with the METEORSTORM block last. The block carries the parents of the target."""
    by, up, k = {x.key: x for x in nodes}, {}, n.targets[0]
    while k in by:                      # more than one parent: the block goes through the segment that the form names
        up[by[k].eten.layer.lower()] = k
        every = by[k].parents
        k = next((p for p in every if r.get("segment") in {s.key for s in _segments(p, by)}), every[0]) if every else ""
    o = n.eten.ordinal
    return yaml.safe_dump({"name": n.short_name, "details": r["details"], "author": "Proposed, not reviewed", "severity": r["severity"], "type": "alert", "class": "behavioral", "date": proposals.now()[:10],
                           "detection": {"language": "elastic-esql-query", "body": r["query"]}, "logsource": {"product": r["log_product"], "service": r["log_service"], "audit": {"source": r["log_source"]} | ({"identifier": r["identifier"]} if r.get("identifier") else {})},
                           "references": [f"AN:THR:Threat:{o}", f"AN:ATT:Attack Path:{o}", *dict.fromkeys(s["url"] or s["title"] for s in n.sources if s["passage"])], "tags": "meteorstorm", "version": "1.0",
                           "meteorstorm": {l: up[l] for l in ("pce", "seg", "svc", "ast") if l in up} | {"playbook": f"PB-{o}", "an": {"eten": n.key, "tdm": n.targets[0]}}}, sort_keys=False, allow_unicode=True, width=10 ** 6)


def _playbook(n: ch.Node, r: dict, gap: bool = False) -> str:
    order, acts = {s: k for k, s in enumerate(STAGES)}, []
    for i, a in enumerate(sorted(r["actions"], key=lambda a: order[a["stage"]])):
        level, who = LEVEL[a["reversibility"]], ROLE[a["domain"]]
        other = ROLE["space" if a["domain"] == "cyber" else "cyber"]
        acts.append({"id": f"ACT:{i:02}", **{k: a[k] for k in ("stage", "domain", "action", "element", "why", "reversibility") if a.get(k)}, "level": level,
                     "raci": {"r": who, "a": "Mission Lead", "c": [other] if level == "collaborative" else [], "i": [] if level == "collaborative" else ["Mission Lead", other] if level == "solo" else [other]}})
    return yaml.safe_dump({"playbook": f"PB-{n.eten.ordinal}", "name": n.short_name, **({"status": "gap-blocked", "owner_of_the_gap": r["gap_owner"]} if gap else {}), "covers": n.key, "tdm": n.targets[0], "trigger": f"{n.key} on {n.targets[0]}. {r['trigger'].strip()} Confidence: {r['trigger_confidence']}. {r['trigger_reason'].strip()}",
                           "roles": {"accountable": "Mission Lead", **ROLE}, "actions": acts}, sort_keys=False, allow_unicode=True, width=10 ** 6)


def _shape(form: dict, v, where: str = "") -> list[str]:
    """What is missing or wrong in the form. A small part of JSON Schema is enough for these forms."""
    at = where or "the result"
    if form["type"] == "object":
        if not isinstance(v, dict):
            return [f"{at} is an object."]
        out = [f"{where}{k} is missing." for k in form["required"] if k != "why" and (v.get(k) is None or v[k] == "" and "Empty if" not in form["properties"][k].get("description", ""))]
        return out + [x for k, f in form["properties"].items() if v.get(k) not in (None, "") for x in _shape(f, v[k], f"{where}{k} ")]
    if form["type"] == "array":
        return [x for i, y in enumerate(v) for x in _shape(form["items"], y, f"{where}{i + 1} ")] if isinstance(v, list) else [f"{at}is a list."]
    if form["type"] == "integer":
        return [] if isinstance(v, int) and 0 <= v <= 100_000 else [f"{at}is a whole number."]
    if not isinstance(v, str):
        return [f"{at}is a text."]
    return [f"{at}is one of: {', '.join(form['enum'])}."] if form.get("enum") and v not in form["enum"] else []


def _based(what: str, r: dict, rows: list[dict], must: bool = False) -> list[str]:
    """Each statement names the words of a source that support it. The program looks for these words in the source."""
    out = []
    for p in r["passages"]:
        if p["source"] not in {s["id"] for s in rows}:
            out.append(f"{what} names the source {p['source']}, and the user did not confirm such a source.")
        elif len(p["words"].split()) < 4:
            out.append(f"the passage of {what} has less than four words.")
        elif not sources.holds(rows, p["source"], p["words"]):
            out.append(f"the passage of {what} is not in {p['source']}: '{p['words'][:120]}'. Copy the exact words of the source, without a gap.")
    if must and not r["passages"]:
        out.append(f"no source supports {what}. Do not enumerate it.")
    elif (r["standing"] == "Unknown") != (not r["passages"]):
        out.append(f"{what}: without a passage the standing is Unknown, and with a passage it is Confirmed, Assessed or Alleged.")
    return [f"{OWNER}: {x}" for x in out]


def _disputed(r: dict, rows: list[dict]) -> list[str]:
    out = []
    for c in r.get("conflicts") or []:
        if len(c["positions"]) < 2:
            out.append(f"{OWNER}: the conflict '{c['question'][:60]}' has two positions or more.")
        for p in c["positions"]:
            if not sources.holds(rows, p["source"], p["words"]):
                out.append(f"{OWNER}: the words of the conflict '{c['question'][:60]}' are not in {p['source']}: '{p['words'][:120]}'.")
    return out


def _short(name: str) -> str:
    """The limit is ours, not of the method, so it is no reason to refuse: the name ends at the last word that fits. The user sees it before Accept."""
    name = " ".join(name.split())
    return name if len(name) <= ch.MAX_SHORT_NAME else name[:ch.MAX_SHORT_NAME + 1].rpartition(" ")[0].rstrip(" ,;:") or name[:ch.MAX_SHORT_NAME]


def result(name: str, nodes: list[ch.Node], r: dict) -> tuple[list[ch.Node], list[str]]:
    """The elements of a submitted function, and the rules that it fails."""
    i, nodes = present(name, nodes), joined(name, nodes)
    if bad := _shape(form(name, i), r):
        return [], [f"{title(i)}: {b}" for b in bad]
    said = sources.of(name)
    if form(name, i) is SCOPE:
        return [], _scope_faults(r)
    if i == 0:
        try:
            new = [proposals.node(e | {"short_name": _short(e["short_name"]), "sources": sources.cited(said, e)}, name) for e in r["elements"]]
        except ValueError as e:
            return [], [_f(0, 3, str(e))]
        bad = [_f(0, 2, f"{n.key} is analytic. Function 01 enumerates the layers PCE to AST only.", "gate") for n in new if n.eten.layer == "AN"]
        r["kinds"] = {e["name"]: e["kind"] for e in r["elements"]}
        bad += check_root(new) + _more(0, r, new) + [x for n, e in zip(new, r["elements"]) for x in _based(n.key, e, said)] + _disputed(r, said)
        for x in r["names"]:
            if x["element"] not in {n.key for n in new}:
                bad.append(f"{OWNER}: the table of names has {x['element']}, and this element is not in the root.")
            if not sources.holds(said, x["source"], x["name"]):
                bad.append(f"{OWNER}: {x['source']} does not use the name '{x['name']}'.")
        return new, bad
    tag, a = TAGS[i], anchor(nodes)
    o = a[1] if a else f"{max((int(n.eten.ordinal) for n in nodes if n.eten.layer == 'AN'), default=-1) + 1:02}"
    n = ch.Node(tx.Eten("AN", tag, tx.elements()["AN", tag].eten_label, o), _short(r["short_name"]), r["description"].strip(), targets=[r["target"].strip()], target_type=tx.TARGET_TYPE[tag],
                source=r["origin"], chain=name, sources=sources.cited(said, r))
    add, bad, root = [], _based(n.key, r, said, must=i == 1) + _disputed(r, said), {x.key for x in nodes if x.eten.layer != "AN"}
    if r["origin"] == "observable" and not r["passages"]:
        bad.append(f"{OWNER}: {n.key} has no passage, so its SOURCE is synthetic.")
    used_ids = {x["source"] for x in r["passages"]}
    if r["origin"] == "observable" and used_ids and all("SYNTHETIC" in x["title"] + x["text"][:400] for x in said if x["id"] in used_ids):
        bad.append(_f(i, 2, f"SOURCE is observable or synthetic. Each source that {n.key} cites says SYNTHETIC, so its SOURCE is synthetic."))
    r["said"], path = n.description, ((state(name) or {}).get("found") or {}).get("2", {})
    if i == 1:
        add += [f"Actor: {r['actor']}", f"Capability: {r['capability']}", f"Lowest layer that the source resolves: {r['lowest_layer']}"]
    if r.get("confidence"):
        add.append(f"Confidence: {r['confidence']}")
    if i == 1:
        add += [f"Excluded: {_line(x['candidate'])}. Gate: {x['gate_reason']}" for x in r["exclusions"]] + [f"Other threat, not in this chain: {_line(x['threat'])}, on {x['element']}. It needs its own ordinal." for x in r["other_threats"]]
        thin = {x["segment"] for x in r["thin_coverage"]}       # the analyst knows more than the parents show: a thin segment is not also covered
        add.append("Coverage: " + "; ".join([f"{k}: covered" for k in sorted(_covered(n, {x.key: x for x in nodes})) if k.startswith("SEG:") and k not in thin] + [f"{x['segment']}: thin, {_line(x['why'])}" for x in r["thin_coverage"]]))
    if i == 2:
        for x in r["waypoints"]:
            bad += _based(f"the waypoint {x['element']}", x, said)
        for x in r["rds"] + r["rss"]:
            bad += _based(f"the source '{x['name']}'", x, said)
        more = [s | {"about": x["element"]} for x in r["waypoints"] + r["rds"] + r["rss"] for s in sources.cited(said, x) if s["passage"]]
        n.sources += [x for k, x in enumerate(more) if x not in more[:k]]
        add.append("Waypoints: " + ", then ".join(x["element"] for x in r["waypoints"]))
        add.append("Observable:\n" + "\n".join(f"{x['element']}: {x['observable']}" for x in r["waypoints"]))
        if r.get("fourth_waypoint"):
            add.append(f"Fourth waypoint: {r['fourth_waypoint']}")
        if not r["rds"] and not r["rss"]:
            add.append("Finding: both source fields are empty, so the path as written cannot be detected.")
        # Function 03, steps 7 and 8: an empty field is written as an empty list, "which is an answer" (NR-08)
        add.append("Records and signals:\n" + "\n".join(f"{k}: empty list" if not r[f] else "\n".join(f"{k}:{j:02} | {s['name']} | element: {s['element']} | {s['state']}" + (f" | owner: {s['owner']}" if s["owner"] else "") + (f" | {s['record']}" if s["record"] else "")
                                                       for j, s in enumerate(r[f])) for k, f in (("RDS", "rds"), ("RSS", "rss"))))
    if i == 3 and n.targets[0] in root:
        logs, used = (r["query"], r["log_fields"], r["logs_alert"], r["logs_normal"]), _source_of(r, path)
        wrong = ruletest.faults(*logs)
        test = {"good": False, "text": ""} if wrong or bad else ruletest.run(*logs)
        if test["good"] is False and test["text"]:
            wrong.append(test["text"])
        bad += [Fault(f"{OWNER}, test of the rule on synthetic logs: {x}") for x in wrong]
        told = f"State of the source '{used['name']}' in Function 03: {used['state']}." + (f" Owner: {used['owner']}." if used["owner"] else "") + (f" {used['record']}" if used["record"] else "") if used else ""
        full = " ".join(x.strip() for x in (r["details"], f"Known limits: {r['cannot_see'].strip()}", told, test["text"]) if x)
        r["identifier"] = used["record"] if used and used["state"] == "Available" else ""
        n.rule = {"name": n.short_name, "format": "RootA with Elastic ES|QL", "severity": r["severity"], "text": _rootA(name, n, r | {"details": full}, nodes),
                  "test": test | {"synthetic": True, "fields": r["log_fields"], "alert": r["logs_alert"], "normal": r["logs_normal"]}}
        above = [s.key for s in _segments(n.targets[0], {x.key: x for x in nodes})]
        if len(above) > 1 and r.get("segment") not in above:
            bad.append(_f(3, 2, f"the METEORSTORM block names one segment of the target. Give segment: one of {', '.join(above)}.", "block"))
        n.playbook = scor._playbook(_playbook(n, r, bool(used and used["state"] == "Gap" and r.get("gap_owner"))))
        add.append(f"Details: {full}")
    if i == 4:
        add += [f"Counters: AN:THR:Threat:{o}, AN:ATT:Attack Path:{o}", "Recurrence: " + ", ".join(f"{k} {v}" for k, v in _count(name, nodes).items()) + ". Counted in this chain only: the targets of the threat, the path and the detection, the waypoints, and the elements of the RDS and RSS.", f"Goal: {r['goal']}. {r['goal_reason']}"]
        add += [f"{k.replace('_', ' ').capitalize()}: {r[k]}" for k in ("lifecycle", "cadence")] + [f"Satellite Operations: {r['satellite_operations']}", f"Satellite Design and Engineering: {r['satellite_design_and_engineering']}"]
        add += [f"Compensating control: on {x['element']}: {x['control']}" for x in r["compensating_controls"]] + [f"Residual risk: {x['risk']} Owner: {x['owner']}. Closed when: {x['closed_by']}" for x in r["residual_risks"]]
    cite = "; ".join(dict.fromkeys(f"{s['title']}{', ' + s['url'] if s['url'] else ''}" for s in n.sources if s["passage"] and not s.get("about"))) or "no source states this. It is the proposal of the analysis."
    n.description += "\n\n" + "\n\n".join([*add, f"Standing in the sources: {r['standing']}", f"Source: {cite}"])
    every = check_chain(nodes + [n], i) + _more(i, r | {"path": path}, nodes + [n])
    return [n], bad + [x for x in every if x.startswith(title(i))]


def submit(name: str, nodes: list[ch.Node], r: dict, by: str) -> dict:
    """Checks a result. A good one is proposed. A bad one raises with the rules that it fails."""
    t = task(name, nodes)
    if "status" in t:
        raise ValueError(t["status"])
    given, r = r, json.loads(json.dumps(r))      # the program adds fields for its checks
    new, bad = result(name, nodes, r)
    if bad:
        raise ValueError("Refused. " + " ".join(dict.fromkeys(bad)))
    if t["form"] is SCOPE:
        _keep(name, model=by, scope={k: r[k] for k in SCOPE["properties"] if r.get(k)})
        return {"id": "", "chain": name, "elements": [], "reason": title(0), "scope": state(name)["scope"]}
    with _lock:
        now = present(name, nodes)
        _keep(name, forms=(state(name).get("forms") or {}) | {str(now): given})
        for c in r.get("conflicts") or []:
            c["positions"] = [p | {"words": sources.full(sources.of(name), p["source"], p["words"])} for p in c["positions"]]
        if isinstance(r.get("notes"), str):
            r = r | {"notes": [f"{title(now)}: {r['notes'].strip()}"]}
        _keep(name, model=by, returned={k: v for k, v in (state(name).get("returned") or {}).items() if int(k) > now}, skills=(state(name).get("skills") or {}) | {str(now): [skills.mark(skills.FUNCTIONS[now]), skills.mark(skills.AGENTS["analyst"])]},
              found=(state(name).get("found") or {}) | {str(now): {k: v for k, v in r.items() if k not in ("elements", "description", "short_name", "passages", "standing", "query", "log_fields", "logs_alert", "logs_normal", "actions", "path") and v is not None}})
    i = proposals.add(name, new, t["function"], by)
    return next(p for p in proposals.waiting() if p["id"] == i)

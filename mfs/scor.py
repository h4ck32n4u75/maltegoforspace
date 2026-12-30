"""Makes a chain from SCOR galaxy records. The records come from MISP or from galaxy files.

An incident record holds the layers 1 to 4 in meta.platform. The threat, attack path, detection signature
and resilience measure records carry the number of the same chain.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from . import taxonomy as tx
from .chain import MAX_SHORT_NAME, Chain, Node, label_of

KINDS = {"scor-threats": "THR", "scor-attack-paths": "ATT", "scor-detection-signatures": "DET", "scor-resilience-measures": "RES"}
INCIDENTS = "scor-incidents"
_CUT = re.compile(r",|;|\.(?:\s|$)|:\s|\s(?:that|which|where|who|when|of|from|to|between|at|on|for|via|by|with|under|above|around|near|in|into|through|after|before|while|inside)\s")


def _one(v) -> str:
    """MISP gives each meta value as a list. A galaxy file gives a text."""
    return str(v[0] if isinstance(v, list) and v else "" if isinstance(v, list) else v or "").strip()


def _many(v) -> list[str]:
    return [str(x) for x in (v if isinstance(v, list) else [v] if v else [])]


def brief(text: str) -> str:
    """A label of at most 32 characters from the first words of a sentence. "The service that sends commands
    to the modems" gives "Sends commands"."""
    t = re.sub(r"^(The|A|An)\s+", "", " ".join(text.split()))
    t = re.sub(r"^service (?:that|which)\s+", "", t)
    t = re.sub(r"^physical\s+", "", t)
    ends = [m.start() for m in _CUT.finditer(t)] + [len(t)]
    good = [e for e in ends if len(t[:e].split()) >= 2 and e <= MAX_SHORT_NAME]
    out = t[: good[0]] if good else t
    if len(out) > MAX_SHORT_NAME:
        out = out[: MAX_SHORT_NAME + 1].rsplit(" ", 1)[0]
    out = re.sub(r"\s+(and|or|the|a|an|of|to|its|their|2\+)$", "", out.strip(" ,;."))
    return out[:1].upper() + out[1:]


def _sources(meta: dict) -> list[dict]:
    return [{"title": re.sub(r"^https?://(www\.)?", "", r).split("/")[0], "url": r} if r.startswith("http") else {"title": r, "url": ""}
            for r in _many(meta.get("refs"))]


def _playbook(text: str) -> dict:
    if not text:
        return {}
    d = yaml.safe_load(text)
    steps = [f"{a.get('id') or i}. {a.get('stage', '')}, {a.get('raci', {}).get('r', '')}: {a.get('action', '')}" for i, a in enumerate(d.get("actions") or [], 1)]
    return {"name": d.get("name") or d.get("playbook") or "", "steps": "\n".join(steps), "owner": (d.get("roles") or {}).get("accountable", ""),
            "text": text}


def severity_of(rule: str) -> str:
    try:
        return str((yaml.safe_load(rule) or {}).get("severity") or "")
    except (yaml.YAMLError, AttributeError):
        return ""


def _rule(meta: dict, name: str) -> dict:
    text = _one(meta.get("roota"))
    if not text:
        return {}
    return {"name": name, "format": "RootA with Elastic ES|QL" if "elastic-esql-query" in text else "RootA", "severity": severity_of(text), "text": text}


def chain_from(incident: dict, others: list[tuple[str, dict]], name: str = "") -> Chain:
    """incident and others are records with value, description and meta. others holds (galaxy type, record)."""
    m = incident.get("meta") or {}
    number = _one(m.get("chain"))
    title = str(incident.get("value") or "")
    name = name or (f"{number} {title}" if number else title)
    nodes: list[Node] = []
    for row in _many(m.get("platform")):
        head, *rest = [p.strip() for p in row.split("|")]
        parts = head.split(":", 4)
        eten = tx.Eten.parse(":".join(parts[:4]))
        text = parts[4].strip() if len(parts) == 5 else ""
        extra = dict(p.split(":", 1) for p in rest if ":" in p)
        parents = [p.strip() for p in extra.get("PARENT", "").split(",") if p.strip() and p.strip().lower() != "none"]
        nodes.append(Node(eten, brief(text) or label_of(eten), text, parents=parents, chain=name))
    order = list(KINDS.values())
    for kind, r in sorted(others, key=lambda o: order.index(KINDS[o[0]])):
        rm, tag = r.get("meta") or {}, KINDS[kind]
        e = tx.elements()["AN", tag]
        want = tx.TARGET_TYPE[tag]
        eten = tx.Eten("AN", tag, e.eten_label, _one(rm.get("ordinal")) or number or "00")
        n = Node(eten, brief(str(r.get("value") or "")), f"{r.get('value', '')}\n\n{r.get('description', '')}".strip(), target_type=want,
                 targets=[t for t in _many(rm.get(want.lower())) if t], source=_one(rm.get("source")), phase="Exercise", chain=name,
                 sources=_sources(rm))
        if tag == "ATT" and (rows := _many(rm.get("rds")) + _many(rm.get("rss"))):
            n.description += "\n\nRecords and signals:\n" + "\n".join(rows)
        if tag == "DET":
            n.rule, n.playbook = _rule(rm, str(r.get("value") or "")), _playbook(_one(rm.get("playbook")))
        nodes.append(n)
    seen: dict[str, int] = {}
    for n in nodes:                       # two elements with the same label are not readable
        seen[n.short_name] = seen.get(n.short_name, 0) + 1
        if seen[n.short_name] > 1:
            n.short_name = f"{n.short_name[: MAX_SHORT_NAME - 3].rstrip()} {seen[n.short_name]}"
    # The text of an incident record holds one part for each function: "Function 01, Concept of Operations. ..."
    notes = [p.split(". ", 1)[-1].strip() for p in re.split(r"\n\n(?=Function 0\d, )", str(incident.get("description") or ""))[1:]]
    return Chain(name, nodes, _one(m.get("tlp")), _sources(m), title, notes if len(notes) == 5 else [])


def read_clusters(folder: Path) -> dict[str, Chain]:
    """All chains in a folder with SCOR galaxy cluster files, by number."""
    rows = {k: [v for v in json.loads((folder / f"{k}.json").read_text(encoding="utf-8"))["values"] if not v.get("revoked")]
            for k in (INCIDENTS, *KINDS)}
    number = lambda v: _one(v["meta"].get("chain")) or _one(v["meta"].get("ordinal"))
    return {number(i): chain_from(i, [(k, v) for k in KINDS for v in rows[k] if number(v) == number(i)]) for i in rows[INCIDENTS] if number(i)}

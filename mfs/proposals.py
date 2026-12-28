"""Elements that a model proposes, and the graph that the user shares. Nothing here changes a graph:
the user accepts a proposal in Maltego with Accept Proposed Elements."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import secrets
from pathlib import Path

from . import chain as ch, service, taxonomy as tx


def _folder() -> Path:
    p = service.STATE / "proposals"
    p.mkdir(parents=True, exist_ok=True, mode=0o700)
    return p


def _save(path: Path, data: dict) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as h:
        json.dump(data, h, ensure_ascii=False, indent=1)


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def node(d: dict, chain: str) -> ch.Node:
    """An element from the fields that a model gives. The target type follows from the taxonomy."""
    e = tx.Eten.parse(d.get("name", ""))
    an = e.layer == "AN"
    text = lambda k: " ".join(str(d.get(k) or "").split())
    refs = lambda k: [str(r).strip() for r in d.get(k) or [] if str(r).strip()]
    return ch.Node(e, text("short_name") or ch.label_of(e), str(d.get("description") or "").strip()[:12000], parents=[] if an else refs("parents"),
                   targets=refs("targets") if an else [], target_type=tx.TARGET_TYPE[e.tag] if an else "", source=text("source"), chain=chain,
                   rule=dict(d.get("rule") or {}), playbook=dict(d.get("playbook") or {}), sources=list(d.get("sources") or []))


def plain(n: ch.Node) -> dict:
    d = {"name": n.key, "type": n.eten.element.name, "short_name": n.short_name, "description": n.description}
    return d | ({"targets": n.targets} if n.eten.layer == "AN" else {"parents": n.parents}) | ({"source": n.source} if n.source else {})


def together(known: list[ch.Node], new: list[ch.Node]) -> list[str]:
    """The faults of the chain if the user accepts the new elements."""
    have = {n.key for n in known}
    out = [f"{n.key}: this name is already in the chain. Use the next ordinal." for n in new if n.key in have]
    mine = {n.key for n in new}
    return out + [f"{f.key}: {f.text}" for f in ch.check([n for n in known if n.key not in mine] + new, coverage=False) if f.fault and f.key in mine]


def add(chain: str, new: list[ch.Node], reason: str, by: str) -> str:
    i = f"{dt.datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(2)}"
    _save(_folder() / f"{i}.json", {"id": i, "chain": chain, "reason": reason.strip()[:2000], "by": by, "date": now(), "elements": [plain(n) | {k: v for k in ("rule", "playbook", "sources") if (v := getattr(n, k))} for n in new]})
    return i


def waiting() -> list[dict]:
    out = []
    for f in sorted(_folder().glob("*.json")):
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except ValueError:
            continue
    return out


def close(i: str, left: list[dict]) -> None:
    """Removes the accepted elements. The proposal ends when no element is left."""
    if not re.fullmatch(r"[\w-]+", i):
        return
    f = _folder() / f"{i}.json"
    if left:
        _save(f, json.loads(f.read_text(encoding="utf-8")) | {"elements": left})
    else:
        f.unlink(missing_ok=True)


# --- the graph that the user shares ----------------------------------------

def share(chains: list[ch.Chain], others: list[dict], amber: bool) -> None:
    """amber: the user approved the data with the mark TLP:AMBER in a second window."""
    service.STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    _save(service.STATE / "shared-graph.json", {"date": now(), "amber": amber, "chains": [{"name": c.name, "tlp": c.tlp, "elements": [plain(n) for n in c.nodes]} for c in chains],
                                                "others": others})


def shared() -> dict | None:
    try:
        return json.loads((service.STATE / "shared-graph.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None

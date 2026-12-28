"""The coach: leads the user through a guide and looks at the real graph after each step. It needs no model."""
from __future__ import annotations

import json
import os
from pathlib import Path

from . import desktop, live, service
from .texts import table

SMALL = 20            # the example has 22 entities. The own graph of a trainee has fewer


def _file() -> Path:
    return service.STATE / "coach.json"


def state() -> dict | None:
    try:
        s = json.loads(_file().read_text(encoding="utf-8"))
        g = table()["guides"][s["guide"]]
        i = s["step"]
        if i >= len(g["steps"]):
            return {"guide": s["guide"], "title": g["title"], "finished": True, "step": i, "steps": len(g["steps"])}
        return {"guide": s["guide"], "title": g["title"], "step": i, "steps": len(g["steps"]), "do": g["steps"][i]["do"], "help": g["steps"][i].get("help", ""),
                "sees": g["steps"][i]["check"][0] != "confirm", "finished": False}
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return None


def go(guide: int, step: int) -> None:
    service.STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not 0 <= guide < len(table()["guides"]):
        raise ValueError("no such guide")
    _file().write_text(json.dumps({"guide": guide, "step": max(0, step)}))


def end() -> None:
    _file().unlink(missing_ok=True)


def titles() -> list[str]:
    return [g["title"] for g in table()["guides"]]


def check() -> tuple[bool, str]:
    """Looks at the graph. Goes to the next step if the present one is done."""
    s = state()
    if not s or s["finished"]:
        return True, ""
    step = table()["guides"][s["guide"]]["steps"][s["step"]]
    good = _look(*step["check"])
    if good:
        go(s["guide"], s["step"] + 1)
        return True, table()["page"]["coach_good"]
    return False, step.get("no", "")


def _look(kind: str, *a) -> bool:
    if kind == "confirm":
        return True
    if kind == "file":
        return (Path(os.environ.get("MFS_GRAPHS", "~/Maltego for Space")).expanduser() / a[0]).is_file()
    graphs = [g.data for g in live.connected()]
    if kind == "count":
        return any(d.count >= a[0] for d in graphs)
    if kind in ("selected", "selected_count"):
        got = desktop.selection()
        g = live.by_ids(set(got["ids"])) if got and got["ids"] else None
        if kind == "selected_count":
            return bool(g) and len(got["ids"]) >= a[0]
        names = {n.key: n.short_name for x in g.data.chains for n in x.nodes} if g else {}
        return bool(g) and [names.get(g.data.names[i][1]) for i in got["ids"] if i in g.data.names] == [a[0]]
    mine = [d for d in graphs if d.count <= SMALL]
    for d in mine:
        node = next((n for x in d.chains for n in x.nodes if n.key == a[0]), None) if isinstance(a[0], str) else None
        ids = {name[1]: i for i, name in d.names.items()}
        if kind == "all_checked":
            keys = [n.key for x in d.chains for n in x.nodes]
            if len(keys) >= a[0] and all(d.checked.get(k) in ("Good", "Advice") for k in keys):
                return True
        elif not node:
            continue
        elif kind == "has" or kind == "parent" and a[1] in node.refs or kind == "described" and node.description:
            return True
        elif kind == "linked" and (ids.get(a[0]), ids.get(a[1])) in d.links:
            return True
        elif kind == "checked" and d.checked.get(a[0]) == a[1]:
            return True
        elif kind == "not_checked" and d.checked.get(a[0]) not in (None, a[1]):
            return True
    return False

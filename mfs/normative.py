"""The published text behind the info buttons of the window. Each text is cut from its file by code: no word is written here.

Names and definitions: the MISP taxonomy, taxonomy/machinetag.json. Steps and clauses: the published part of the five function files
of the product. A file that the user changed is not used. The conflict register (NR-nn) is not public, so only its number is given."""
from __future__ import annotations

import json
import re
from functools import lru_cache

from . import skills, success, taxonomy as tx


def _file(i: int) -> tuple[str, str]:
    t = (skills.FOLDER / f"{skills.FUNCTIONS[i]}.md").read_text(encoding="utf-8")
    return re.match(r"<!-- version (\S+)", t).group(1), t.partition("\n")[2].partition(skills.PROGRAM)[0]


def blocks(text: str) -> list[tuple[int, str]]:
    """The text in its own parts: (number of the step or 0, the part). A part starts at a heading, a bold line, or a step of the first task."""
    out: list[tuple[int, list[str]]] = []
    task, tasks, table = False, 0, False
    for line in text.split("\n"):
        n = 0
        if line.startswith("#"):
            task = line.startswith("## Task")
            tasks, table, new = tasks + task, False, True
        elif m := re.match(r"(\d)\. ", line):
            new = task and tasks == 1 and not table
            n = int(m.group(1)) if new else 0
        elif new := line.startswith("**"):
            table = line.endswith(":**")              # a bold line of its own: the list below belongs to it
        if new or not out:
            out.append((n, []))
        out[-1][1].append(line)
    return [(n, t) for n, x in out if (t := "\n".join(x).strip("\n"))]


def flat(t: str) -> str:
    return " ".join(re.sub(r"[*`\"]", "", t).split()).lower()


def clause(i: int, where: int | str, words: str) -> str:
    """The part of the function that holds this clause. Empty: it is a ruling of the conflict register."""
    rows = blocks(_file(i)[1])
    if isinstance(where, int):
        return next(t for n, t in rows if n == where)
    return "" if where.startswith("NR-") else next(t for _, t in rows if flat(words) in flat(t))


@lru_cache(maxsize=1)
def table() -> dict:
    """All texts for the window. The files belong to the release, so they do not change while it runs."""
    d = json.loads(tx.FILE.read_text(encoding="utf-8"))
    source = f"MISP taxonomy {d['namespace']}, version {d['version']}, machinetag.json"
    layers = {p["value"]: p for p in d["predicates"]}
    elements = {e["value"].replace("-", ":", 1): {"source": source, "rows": [[f"{x['value']}: {x['expanded']}", x["description"]] for x in (e, layers[v["predicate"]])]} for v in d["values"] for e in v["entry"]}
    functions = []
    for i, name in enumerate(skills.FUNCTIONS):
        version, text = _file(i)
        functions.append({"source": f"{text.strip().partition(chr(10))[0].lstrip('# ')}, version {version}", "text": text.strip(),
                          "steps": {str(n): t for n, t in blocks(text) if n}, "clauses": {success.clause(i, w): clause(i, w, words) for _, w, words in success.CONDITIONS[i]}})
    return {"elements": elements, "functions": functions}

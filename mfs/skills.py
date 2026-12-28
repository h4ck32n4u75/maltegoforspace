"""The skill files: what each agent does, and the published steps of each function. Plain Markdown in the folder skills/ of the product.

The user can read them, and can change one: a file with the same name in the folder skills/ of the user is used in its place.
Each result keeps the version and the checksum of the files that made it."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "skills"
PROGRAM = "\n## What the program does\n"
FUNCTIONS = ("01-concept-of-operations", "02-contextualized-threat-modeling", "03-converged-detection-engineering", "04-incident-response-preparation", "05-adversary-management")
AGENTS = {"analyst": "incident-analyst", "reviewer": "chain-reviewer", "lead": "lead-analyst"}
ALL = (*FUNCTIONS, *AGENTS.values())


def path(name: str) -> Path:
    from . import service
    if name not in ALL:
        raise ValueError(f"There is no skill file {name}.")
    own = service.STATE / "skills" / f"{name}.md"
    return own if own.is_file() else FOLDER / f"{name}.md"


def _raw(name: str) -> str:
    return path(name).read_text(encoding="utf-8")


def read(name: str) -> str:
    """The text for a model, without the line of the version."""
    return re.sub(r"\A<!--.*?-->\n", "", _raw(name))


def published(name: str) -> str:
    """Only the published steps of a function, without the part about the program."""
    return read(name).partition(PROGRAM)[0]


def mark(name: str) -> dict:
    t = _raw(name)
    v = re.match(r"<!-- version (\S+)", t)
    return {"file": name, "version": v.group(1) if v else "none", "sha256": hashlib.sha256(t.encode()).hexdigest(), "changed_by_user": path(name).parent != FOLDER}


def steps(i: int) -> list[int]:
    """The numbers of the published steps of a function: the first task of its file."""
    words = published(FUNCTIONS[i])
    first = re.split(r"^(?:### Exclusions|### One record|## Task B)", words[words.index("## Task"):], flags=re.M)[0]
    return [int(n) for n in re.findall(r"^(\d)\. ", first, re.M)]

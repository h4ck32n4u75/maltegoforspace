"""The METEORSTORM vocabulary. Names and definitions come only from taxonomy/machinetag.json."""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "taxonomy" / "machinetag.json"
LAYERS = ("PCE", "SEG", "SVC", "AST", "AN")
PARENT_LAYER = {"SEG": "PCE", "SVC": "SEG", "AST": "SVC"}
TARGET_TYPE = {"ATT": "TOE", "IOC": "TOE", "IOA": "TOE", "THR": "TOE", "DET": "TDM", "RES": "TRE"}
TARGET_NAME = {"TOE": "Target of Exploitation", "TDM": "Target of Detection Method",
               "TRE": "Target of Resilience Enhancement"}
#: The ETEN label drops the category word: "Terrestrial Environment" gives PCE:TE:Terrestrial:00.
_SUFFIXES = (" Environment", " Asset", " Service")


def version() -> int:
    return json.loads(FILE.read_text(encoding="utf-8"))["version"]


@dataclass(frozen=True)
class Element:
    layer: str
    tag: str
    name: str         # published name, for example "Hardware Asset"
    definition: str   # published definition

    @property
    def type_id(self) -> str:
        return f"meteorstorm.{self.layer}.{self.tag}"

    @property
    def main_property(self) -> str:
        return f"properties.meteorstorm.{self.layer.lower()}.{self.tag.lower()}"

    @property
    def eten_label(self) -> str:
        for s in _SUFFIXES:
            if self.name.endswith(s):
                return self.name[: -len(s)]
        return self.name

    @property
    def machine_tag(self) -> str:
        return f'meteorstorm:{self.layer}="{self.layer}-{self.tag}"'


@dataclass(frozen=True)
class Eten:
    """LAYER:TAG:LABEL:ORDINAL, the full name of one element."""
    layer: str
    tag: str
    label: str
    ordinal: str

    def __str__(self) -> str:
        return f"{self.layer}:{self.tag}:{self.label}:{self.ordinal}"

    @classmethod
    def parse(cls, text: str) -> "Eten":
        parts = [p.strip() for p in str(text).split(":")]
        if len(parts) != 4 or not all(parts):
            raise ValueError(f"'{text}' is not LAYER:TAG:LABEL:ORDINAL")
        if (parts[0], parts[1]) not in elements():
            raise ValueError(f"'{text}': the taxonomy has no type {parts[0]}-{parts[1]}")
        return cls(*parts)

    @property
    def element(self) -> Element:
        return elements()[self.layer, self.tag]


@lru_cache(maxsize=1)
def _load() -> tuple[dict[str, str], dict[tuple[str, str], Element]]:
    d = json.loads(FILE.read_text(encoding="utf-8"))
    if d["version"] != 3:
        raise RuntimeError(f"{FILE}: version {d['version']}, but this build needs version 3")
    layers = {p["value"]: p["expanded"] for p in d["predicates"]}
    out = {}
    for v in d["values"]:
        for e in v["entry"]:
            layer, tag = e["value"].split("-", 1)
            out[layer, tag] = Element(layer, tag, e["expanded"], e["description"])
    return layers, out


def layer_names() -> dict[str, str]:
    return _load()[0]


def elements() -> dict[tuple[str, str], Element]:
    return _load()[1]


def parse_refs(raw: str) -> tuple[list[Eten], list[str]]:
    """Reads a comma-separated reference field. Returns the good references and one message for each bad one."""
    good, bad = [], []
    for ref in (raw or "").split(","):
        if not ref.strip():
            continue
        try:
            good.append(Eten.parse(ref))
        except ValueError as e:
            bad.append(str(e))
    return good, bad

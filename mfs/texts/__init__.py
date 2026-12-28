"""The name of the copilot, and all its texts for the user. To add a language, copy en.json, translate the values, and set "language" in settings.json."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

COPILOT_NAME = "Rubani"         # the only place with the name


@lru_cache(maxsize=4)
def _table(language: str) -> dict:
    folder = Path(__file__).parent
    out = json.loads((folder / "en.json").read_text(encoding="utf-8"))
    f = folder / f"{language}.json"
    if language != "en" and language.isalpha() and f.is_file():
        out |= json.loads(f.read_text(encoding="utf-8"))
    return {k: _name(v) for k, v in out.items()}


def _name(v):
    if isinstance(v, str):
        return v.replace("{name}", COPILOT_NAME)
    if isinstance(v, list):
        return [_name(x) for x in v]
    return {k: _name(x) for k, x in v.items()} if isinstance(v, dict) else v


def table() -> dict:
    from .. import settings
    return _table(str(settings.read().get("language") or "en"))


def T(key: str, /, **values) -> str:
    text = table()[key]
    for k, v in values.items():
        text = text.replace("{" + k + "}", str(v))
    return text

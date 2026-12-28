"""Settings that are not secret. Keys are in the key store, never here."""
from __future__ import annotations

import json
import os

from . import service


def _file():
    return service.STATE / "settings.json"


def read() -> dict:
    try:
        return json.loads(_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write(part: str, **values) -> None:
    d = read()
    d.setdefault(part, {}).update(values)
    service.STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    t = _file().with_suffix(".new")
    t.write_text(json.dumps(d, indent=1), encoding="utf-8")
    os.chmod(t, 0o600)
    t.replace(_file())

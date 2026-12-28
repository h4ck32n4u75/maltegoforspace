"""One free request that shows if a key works. Gives an empty text, or the reason."""
from __future__ import annotations

from . import keystore, providers, settings


def check(name: str, value: str) -> str:
    keystore.Redact.know(value)
    if not value:
        return "The field is empty. The paste did not arrive."
    if len(value) < 12 or not value.isprintable() or not value.isascii():
        return f"This text has {len(value)} characters and is not a key."
    try:
        return {"model-anthropic": _anthropic, "model-compatible": _compatible, "n2yo": _n2yo}.get(name, (lambda v: _service(name, v)) if name.startswith("model-") else _misp)(value) or ""
    except Exception as e:                      # the text of an unknown fault can hold the key
        return f"The check did not work ({type(e).__name__})."


def _get(url: str, headers: dict, who: str, **k) -> tuple[str, object]:
    import httpx
    try:
        r = httpx.get(url, headers=headers, timeout=20, **k)
    except httpx.HTTPError as e:
        return f"No connection to {who} ({type(e).__name__}).", None
    if r.status_code in (401, 403):
        return f"{who} refused this key. It is wrong, incomplete or deleted.", None
    return ("" if r.status_code < 400 else f"{who} answered with the code {r.status_code}."), r


def _anthropic(v: str) -> str:
    if not v.startswith("sk-ant-"):
        return f"This text has {len(v)} characters, but a key of Anthropic starts with sk-ant-."
    return _get("https://api.anthropic.com/v1/models?limit=1", {"x-api-key": v, "anthropic-version": "2023-06-01"}, "Anthropic")[0]


def _compatible(v: str) -> str:
    address = ((settings.read().get("model") or {}).get("compatible") or {}).get("address")
    if not address:
        return ""                               # the address comes later, in the copilot window
    providers._clean_address(address)
    return _get(address + "/models", {"Authorization": f"Bearer {v}"}, "The service")[0]


def _service(name: str, v: str) -> str:
    p = next(p for p in providers.ALL.values() if p.key == name)
    p = p("", ((settings.read().get("model") or {}).get(p.id) or {}).get("address", ""))
    fault, r = _get(p.address + "/models", {"Authorization": f"Bearer {v}"}, p.title)
    if r is not None and r.status_code == 400:
        return f"{p.title} refused this key. It is wrong, incomplete or deleted."
    return "" if r is not None and r.status_code == 404 else fault      # no list there: the first question tests the key


def _n2yo(v: str) -> str:
    fault, r = _get("https://api.n2yo.com/rest/v1/satellite/tle/25544", {}, "n2yo.com", params={"apiKey": v})
    return fault or ("n2yo.com refused this key." if "error" in r.json() else "")


def _misp(v: str) -> str:
    import ssl
    s = settings.read().get("misp") or {}
    if len(v) != 40 or not v.isalnum():
        return f"This text has {len(v)} characters. A key of MISP has 40 letters and digits."
    if not s.get("url"):
        return ""                               # Connect to MISP checks it
    from . import misp
    if s.get("fingerprint"):
        import requests
        w = requests.Session()
        w.mount("https://", misp._pinned(s["fingerprint"]))
        r = w.get(s["url"] + "/users/view/me", headers={"Authorization": v, "Accept": "application/json"}, verify=False, timeout=20)
        return "" if r.ok else "MISP refused this key. It is wrong, incomplete or deleted." if r.status_code in (401, 403) else f"MISP answered with the code {r.status_code}."
    return _get(s["url"] + "/users/view/me", {"Authorization": v, "Accept": "application/json"}, "MISP", verify=ssl.create_default_context())[0]

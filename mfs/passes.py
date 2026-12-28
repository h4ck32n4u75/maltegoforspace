"""Radio passes of a satellite, from n2yo.com. The key comes from the system key store."""
from __future__ import annotations

import datetime as dt

from . import keystore

URL = "https://api.n2yo.com/rest/v1/satellite/radiopasses"


class PassError(ValueError):
    """The reason, for the user."""


def _number(text, name: str, low: float, high: float, default=None, whole=False):
    t = str(text if text is not None else "").strip() or default
    if t is None:
        raise PassError(f"Fill in the field {name} of the satellite first.")
    try:
        v = float(t)
    except ValueError:
        raise PassError(f"The field {name} must be a number. It is '{t}'.") from None
    if not low <= v <= high or (whole and v != int(v)):
        raise PassError(f"The field {name} must be {'a whole number ' if whole else ''}from {low} to {high}. It is {t}.")
    return int(v) if whole else v


def position(lat, lng) -> tuple:
    """Maltego shows an empty number field as 0.0, and it does not send a typed 0. So if one of the two fields has a
    value, the empty one is the 0.0 that the user sees. Two empty fields: the user did not fill them in."""
    a, b = (str(x if x is not None else "").strip() for x in (lat, lng))
    return (a or "0", b or "0") if a or b else (a, b)


async def lookup(norad, lat, lng, alt="0", days="2", min_elevation="40") -> dict:
    import httpx
    q = (_number(norad, "NORAD number", 1, 999999, whole=True), _number(lat, "Observer latitude", -90, 90), _number(lng, "Observer longitude", -180, 180),
         _number(alt, "Observer altitude", -500, 9000, "0"), _number(days, "Days", 1, 10, "2", True), _number(min_elevation, "Minimum elevation", 0, 90, "40", True))
    try:
        key = keystore.get("n2yo")
    except keystore.KeyStoreError as e:
        raise PassError(str(e)) from None
    if not key:
        raise PassError("No n2yo.com key is stored. Type this in a terminal: ~/.local/bin/mfs key set n2yo")
    try:
        async with httpx.AsyncClient(timeout=20) as c:
            r = await c.get(f"{URL}/{'/'.join(map(str, q))}", params={"apiKey": key})
        r.raise_for_status()
        d = r.json()
    except httpx.HTTPStatusError as e:
        raise PassError(f"n2yo.com refused the request (code {e.response.status_code}).") from None
    except (httpx.HTTPError, ValueError):
        raise PassError("n2yo.com did not answer. Check the internet connection.") from None
    if d.get("error"):
        raise PassError(f"n2yo.com: {str(d['error']).replace(key, '[removed]')[:200]}")
    t = lambda s: dt.datetime.fromtimestamp(int(s), dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    rows = [{"start": t(p["startUTC"]), "end": t(p["endUTC"]), "from": p.get("startAzCompass", ""), "to": p.get("endAzCompass", ""),
             "top": p.get("maxEl", "")} for p in d.get("passes") or []]
    return {"satellite": (d.get("info") or {}).get("satname") or str(q[0]), "norad": q[0], "lat": q[1], "lng": q[2], "passes": rows}


def line(p: dict) -> str:
    return f"{p['start']} to {p['end']} UTC, from {p['from']} to {p['to']}, highest {p['top']} degrees"

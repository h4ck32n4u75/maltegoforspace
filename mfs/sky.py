"""Passes at a reported time, close approaches of the next days, and space weather. Public data, no key."""
from __future__ import annotations

import csv
import datetime as dt
import gzip
import io
import math

from . import passes, rpo, service

UTC = dt.timezone.utc
APPROACHES = "https://celestrak.org/SOCRATES/sort-minRange.csv"
KP = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
SCALES = "https://services.swpc.noaa.gov/products/noaa-scales.json"
SHOW = 10
# The words of NOAA for spacecraft operations, from the page of the space weather scales.
STORM = {1: "Minor impact on satellite operations possible.",
         2: "Corrective actions to orientation may be required by ground control; possible changes in drag affect orbit predictions.",
         3: "Surface charging may occur on satellite components, drag may increase on low-Earth-orbit satellites, and corrections may be needed for orientation problems.",
         4: "May experience surface charging and tracking problems, corrections may be needed for orientation problems.",
         5: "May experience extensive surface charging, problems with orientation, uplink/downlink and tracking satellites."}


class SkyError(ValueError):
    """The reason, for the user."""


def when(text, now: dt.datetime | None = None) -> dt.datetime:
    t = str(text or "").strip().upper().replace("UTC", "").replace("Z", "").strip()
    if not t:
        return now or dt.datetime.now(UTC)
    for f in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"):
        try:
            return dt.datetime.strptime(t, f).replace(tzinfo=UTC)
        except ValueError:
            pass
    raise SkyError(f"The report time must look like 2026-12-27 14:10, in UTC. It is '{str(text)[:40]}'.")


async def _get(url: str, site: str, limit: int = 60):
    import httpx
    try:
        async with httpx.AsyncClient(timeout=limit) as c:
            r = await c.get(url)
        r.raise_for_status()
        return r
    except httpx.HTTPStatusError as e:
        raise SkyError(f"{site} refused the request (code {e.response.status_code}). Try again later.") from None
    except httpx.HTTPError:
        raise SkyError(f"{site} did not answer. Check the internet connection.") from None


# --- passes at the time of a report ----------------------------------------

def _elevation(sat, name: str, at: dt.datetime, lat: float, lng: float, alt: float) -> tuple[float, float]:
    """Elevation and azimuth in degrees. The place is on the WGS84 ellipsoid, the satellite in the frame of SGP4."""
    jd, fr = rpo._jd(at)
    e, r, _ = sat.sgp4(jd, fr)
    if e:
        raise SkyError(f"The orbit of {name} cannot be calculated for this time (SGP4 code {e}).")
    d = jd - 2451545.0 + fr
    c = d / 36525
    g = math.radians((280.46061837 + 360.98564736629 * d + .000387933 * c * c) % 360)
    x, y, z = r[0] * math.cos(g) + r[1] * math.sin(g), -r[0] * math.sin(g) + r[1] * math.cos(g), r[2]
    p, l = math.radians(lat), math.radians(lng)
    f = 1 / 298.257223563
    e2 = f * (2 - f)
    n = 6378.137 / math.sqrt(1 - e2 * math.sin(p) ** 2)
    h = alt / 1000
    x, y, z = x - (n + h) * math.cos(p) * math.cos(l), y - (n + h) * math.cos(p) * math.sin(l), z - (n * (1 - e2) + h) * math.sin(p)
    east, north = -math.sin(l) * x + math.cos(l) * y, -math.sin(p) * math.cos(l) * x - math.sin(p) * math.sin(l) * y + math.cos(p) * z
    up = math.cos(p) * math.cos(l) * x + math.cos(p) * math.sin(l) * y + math.sin(p) * z
    return math.degrees(math.asin(up / math.sqrt(x * x + y * y + z * z))), math.degrees(math.atan2(east, north)) % 360


def compass(azimuth: float) -> str:
    return ("N", "NE", "E", "SE", "S", "SW", "W", "NW")[round(azimuth / 45) % 8]


async def past_passes(name: str, number, own: str, lat, lng, alt, low, report) -> dict:
    """The passes from 12 hours before to 12 hours after the reported time."""
    t0 = when(report)
    a, b, c, low = (passes._number(lat, "Observer latitude", -90, 90), passes._number(lng, "Observer longitude", -180, 180),
                    passes._number(alt, "Observer altitude", -500, 9000, "0"), passes._number(low, "Minimum elevation", 0, 90, "10"))
    own = (own or "").strip()
    sat = rpo._satellite(name, own or await rpo.elements(rpo.norad(number, name)))
    if abs(sum(rpo._jd(t0)) - sat.jdsatepoch - sat.jdsatepochF) > 14:
        raise SkyError("The orbit data is more than 14 days away from the report time. The result would have no value.")
    see = lambda t: _elevation(sat, name, t, a, b, c)
    step, rows, on = dt.timedelta(seconds=20), [], None
    t = t0 - dt.timedelta(hours=12)
    text = lambda x: x.strftime("%Y-%m-%d %H:%M:%S")
    while t <= t0 + dt.timedelta(hours=12):
        el, az = see(t)
        if el >= low:
            on = on or {"first": t, "from": compass(az), "top": el}
            on |= {"last": t, "to": compass(az), "top": max(on["top"], el)}
        elif on:
            rows.append(on); on = None
        t += step
    rows += [on] if on else []
    el, az = see(t0)
    return {"satellite": name, "report": text(t0), "visible": el >= low, "elevation": round(el), "azimuth": compass(az), "low": low, "epoch": rpo._epoch(sat),
            "origin": "typed by the user" if own else "celestrak.org",
            "passes": [{"start": text(x["first"]), "end": text(x["last"]), "from": x["from"], "to": x["to"], "top": round(x["top"])} for x in rows]}


def answer(r: dict) -> str:
    where = f"{r['elevation']} degrees above the horizon, direction {r['azimuth']}" if r["elevation"] >= 0 else "below the horizon"
    return (f"At the report time {r['report']} UTC, {r['satellite']} was {where}. " +
            ("A transmitter at this place could reach it. This shows the opportunity. It does not show that somebody transmitted." if r["visible"]
             else f"It was not above the minimum elevation of {r['low']:g} degrees, so the report does not fit this satellite and this place."))


# --- close approaches ------------------------------------------------------

async def _table() -> str:
    """The full list of CelesTrak has more than 100,000 rows. It is kept for eight hours."""
    f = service.STATE / "close-approaches.csv.gz"
    if f.is_file() and 0 <= dt.datetime.now().timestamp() - f.stat().st_mtime < 8 * 3600:
        return gzip.decompress(f.read_bytes()).decode()
    t = (await _get(APPROACHES, "celestrak.org", 180)).text
    if "TCA_RANGE" not in t[:2000]:
        raise SkyError("celestrak.org gave an answer that is not the list of close approaches. Try again later.")
    service.STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    new = f.with_suffix(".new")
    new.write_bytes(gzip.compress(t.encode(), 5))
    new.replace(f)
    return t


async def approaches(name: str, number, now: dt.datetime | None = None) -> dict:
    """The nearest approach to each other object, from now. A docked spacecraft has hundreds of rows, so it must not fill the list."""
    start = when("", now).strftime("%Y-%m-%d %H:%M:%S")
    n, rows = str(rpo.norad(number, name)), []
    for x in csv.DictReader(io.StringIO(await _table())):
        one, two = (x[f"NORAD_CAT_ID_{i}"].strip().lstrip("0") for i in (1, 2))
        if n in (one, two) and x["TCA"].strip()[:19] >= start:
            i = 2 if n == one else 1
            rows.append({"name": x[f"OBJECT_NAME_{i}"].split("[")[0].strip() or "Unknown object", "norad": (one, two)[i - 1], "time": x["TCA"].strip()[:19], "km": float(x["TCA_RANGE"]),
                         "speed": rpo.speed(float(x["TCA_RELATIVE_SPEED"])), "probability": x["MAX_PROB"].strip()})
    best: dict[str, dict] = {}
    for r in sorted(rows, key=lambda r: (r["km"], r["time"])):
        r["together"] = r["km"] == 0 and r["speed"] == rpo.speed(0)
        if r["together"]:
            r["probability"] = "not valid: the two objects have the same public orbit, so docked or together"
        best.setdefault(r["norad"], r)
    near = sorted(best.values(), key=lambda r: (r["together"], r["km"]))
    return {"satellite": name, "count": len(near), "rows": near[:SHOW], "together": [r["name"] for r in near if r["together"]]}


# --- space weather ---------------------------------------------------------

def level(kp: float) -> int:
    """NOAA: Kp 5 is G1, and G4 has 8 and 9-. Only 9 is G5."""
    return 5 if kp >= 8.9 else max(0, min(4, math.floor(kp + .5) - 4))


async def weather(report) -> dict:
    t0 = when(report)
    start = t0 - dt.timedelta(hours=24)
    try:
        rows = [(dt.datetime.fromisoformat(x["time_tag"]).replace(tzinfo=UTC), float(x["Kp"])) for x in (await _get(KP, "NOAA")).json()]
        first, last = rows[0][0], rows[-1][0] + dt.timedelta(hours=3)
        s = (await _get(SCALES, "NOAA")).json()
        others = {d["DateStamp"]: {k: d[k]["Scale"] for k in "RS"} for k0, d in s.items() if k0 in ("-1", "0")}
    except (ValueError, LookupError, TypeError):
        raise SkyError("NOAA gave an answer in an unknown form.") from None
    if t0 > dt.datetime.now(UTC) + dt.timedelta(minutes=5):
        raise SkyError("The report time is in the future. This action shows measured values only.")
    if start < first:
        raise SkyError(f"The list of NOAA begins at {first:%Y-%m-%d %H:%M} UTC. The report time must be at least one day later. In the training exercise, empty the field Report time first.")
    if t0 > last + dt.timedelta(hours=6):
        raise SkyError(f"The list of NOAA ends at {last:%Y-%m-%d %H:%M} UTC, before the report time. Try again later.")
    kp, at = max((k, t) for t, k in rows if t + dt.timedelta(hours=3) > start and t <= t0)
    g = level(kp)
    day = others.get(f"{t0:%Y-%m-%d}") or {}
    return {"report": f"{t0:%Y-%m-%d %H:%M}", "period": f"{start:%Y-%m-%d %H:%M} to {t0:%Y-%m-%d %H:%M}", "kp": kp, "at": f"{at:%Y-%m-%d %H:%M}", "level": f"G{g}" if g else "below G1",
            "radio": f"R{day['R']}" if day.get("R") else "not given for this day", "radiation": f"S{day['S']}" if day.get("S") else "not given for this day",
            "noaa": STORM.get(g, "NOAA names no effect on satellites below G1."),
            "meaning": (f"A geomagnetic storm of level G{g} occurred. It can explain only the effects that NOAA names. The same time does not prove the cause." if g else
                        "No geomagnetic storm occurred in the 24 hours before the report. So a storm does not explain the problem. This does not prove another cause.")}

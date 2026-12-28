"""Do two satellites cross once, or does one stay near the other?

A crossing (conjunction) is fast and short. In a rendezvous or proximity operation (RPO) the two objects stay near each
other at a low relative speed. The positions come from public element sets (CelesTrak) and the public SGP4 model.
The result never says why an object is near. That is a question for the analyst and the operator.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import math

from . import service

URL = "https://celestrak.org/NORAD/elements/gp.php"
KEEP = 2 * 3600          # CelesTrak has new data each 2 hours, and refuses a second download before that
NEAR = 50.0              # km
SLOW, FAST = 0.1, 0.5    # km/s
DAYS = 3                 # before and after now, or the report time. The error of public element sets grows fast after this
STEP = 30                # s
STAYS, CROSSES, UNCLEAR, FAR = "Stays near", "Crosses", "Not clear", "Not near"
MEANING = {
    STAYS: "The two objects stay near each other at a low speed. This is the pattern of a proximity operation (RPO). It is also the pattern of docked satellites, of a formation, and of neighbours in the geostationary orbit. Find out who operates both objects.",
    CROSSES: "The two objects cross at a high speed and separate at once. This is an ordinary conjunction and not a proximity operation.",
    UNCLEAR: "The objects come near, but the pattern is neither a fast crossing nor a long stay. Do the comparison again with newer element sets.",
    FAR: f"The objects do not come nearer than {NEAR:g} km in this period."}
LIMITS = ("Public element sets have an error of about 1 km after one day, and of several kilometres after three days. The distance is an estimate. "
          "The result does not give a probability of collision, and it does not show intent.")


class RpoError(ValueError):
    """The reason, for the user."""


def _cache() -> dict:
    try:
        return json.loads((service.STATE / "element-sets.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


async def elements(norad: int) -> dict:
    """The newest public element set of one object. At most one download in two hours."""
    import httpx
    now, kept = dt.datetime.now(dt.timezone.utc).timestamp(), _cache()
    old = kept.get(str(norad))
    if old and 0 <= now - old["at"] < KEEP:
        return old["set"]
    try:
        async with httpx.AsyncClient(timeout=20) as c:
            r = await c.get(URL, params={"CATNR": norad, "FORMAT": "CSV"})
        if r.status_code == 403 and old:
            return old["set"]
        r.raise_for_status()
    except httpx.HTTPStatusError as e:
        raise RpoError(f"celestrak.org refused the request (code {e.response.status_code}). Wait two hours, then try again.") from None
    except httpx.HTTPError:
        raise RpoError("celestrak.org did not answer. Check the internet connection.") from None
    try:
        d = next(csv.DictReader(io.StringIO(r.text)))
        d["EPOCH"], d["MEAN_MOTION"]
    except (ValueError, LookupError, TypeError, StopIteration, csv.Error):
        raise RpoError(f"celestrak.org has no element set for the number {norad}.") from None
    kept = {k: v for k, v in kept.items() if now - v["at"] < 7 * 86400} | {str(norad): {"at": now, "set": d}}
    service.STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    new = service.STATE / "element-sets.new"
    new.write_text(json.dumps(kept), encoding="utf-8")
    new.replace(service.STATE / "element-sets.json")
    return d


def _satellite(name: str, given: dict | str):
    """An SGP4 object from an element set of CelesTrak, or from two lines that the user typed."""
    from sgp4 import omm
    from sgp4.api import Satrec
    try:
        if isinstance(given, str):
            a, b = [x.strip() for x in given.replace("\\n", "\n").splitlines() if x.strip()[:2] in ("1 ", "2 ")]
            for x in (a, b):
                if len(x) != 69 or not x[-1].isdigit() or sum(int(c) if c.isdigit() else c == "-" for c in x[:68]) % 10 != int(x[-1]):
                    raise ValueError("checksum")
            if a[2:7] != b[2:7]:
                raise ValueError("two objects")
            return Satrec.twoline2rv(a, b)
        s = Satrec()
        d = {"OBJECT_ID": "", "CLASSIFICATION_TYPE": "U", "EPHEMERIS_TYPE": 0, "ELEMENT_SET_NO": 0, "REV_AT_EPOCH": 0, "MEAN_MOTION_DDOT": 0} | given
        if "." not in d["EPOCH"]:
            d["EPOCH"] += ".0"
        omm.initialize(s, d)
        return s
    except (ValueError, LookupError, TypeError):
        raise RpoError(f"The element set of {name} is not correct. It must have the two lines, each with 69 characters.") from None


def _jd(t: dt.datetime) -> tuple[float, float]:
    from sgp4.api import jday
    return jday(t.year, t.month, t.day, t.hour, t.minute, t.second + t.microsecond / 1e6)


def compare(one: tuple[str, dict | str], two: tuple[str, dict | str], now: dt.datetime | None = None, days: float = DAYS) -> dict:
    now = now or dt.datetime.now(dt.timezone.utc)
    a, b = _satellite(*one), _satellite(*two)
    if a.satnum == b.satnum:
        raise RpoError("The two satellites have the same NORAD number. Select two different ones.")
    start = now - dt.timedelta(days=days)
    jd, fr = _jd(start)
    ages = [abs(jd + fr - s.jdsatepoch - s.jdsatepochF) for s in (a, b)]
    if max(abs(sum(_jd(now)) - s.jdsatepoch - s.jdsatepochF) for s in (a, b)) > 14:
        raise RpoError("An element set is more than 14 days away from the period. The result would have no value.")

    def at(sec: float) -> tuple[float, float]:
        out = []
        for s, (name, _) in ((a, one), (b, two)):
            e, r, v = s.sgp4(jd, fr + sec / 86400)
            if e:
                raise RpoError(f"The orbit of {name} cannot be calculated for this period (SGP4 code {e}). Perhaps it is no longer in orbit.")
            out.append((r, v))
        (r1, v1), (r2, v2) = out
        return math.dist(r1, r2), math.dist(v1, v2)

    n = int(2 * days * 86400 / STEP)
    d = [at(i * STEP) for i in range(n + 1)]
    best = None
    for i in range(n + 1):       # each low point of the coarse steps, refined: a fast crossing takes less than one step
        if d[i][0] <= min(d[max(i - 1, 0)][0], d[min(i + 1, n)][0]) and d[i][0] < d[i][1] * STEP + (best[1] if best else math.inf):
            lo, hi = max(i - 1, 0) * STEP, min(i + 1, n) * STEP
            while hi - lo > .01:
                m1, m2 = lo + (hi - lo) / 3, hi - (hi - lo) / 3
                lo, hi = (lo, m2) if at(m1)[0] < at(m2)[0] else (m1, hi)
            x = at((lo + hi) / 2)
            if best is None or x[0] < best[1]:
                best = ((lo + hi) / 2, *x)
    longest, run, begin, stay = 0, 0, 0, None
    for i, (km, _) in enumerate(d + [(math.inf, 0)]):
        if km <= NEAR:
            begin, run = (begin, run + 1) if run else (i, 1)
        else:
            if run > longest:
                longest, stay = run, (begin, i - 1)
            run = 0
    period = 2 * math.pi / min(a.no_kozai, b.no_kozai) * 60
    top = max(v for _, v in d[stay[0]:stay[1] + 1]) if stay else None
    hours = (stay[1] - stay[0]) * STEP / 3600 if stay else 0
    if best[1] > NEAR:
        result = FAR
    elif hours * 3600 >= max(3 * 3600, min(2 * period, 86400)) and top < SLOW:
        result = STAYS
    elif best[2] > FAST and hours < 1:
        result = CROSSES
    else:
        result = UNCLEAR
    t = lambda sec: (start + dt.timedelta(seconds=sec)).strftime("%Y-%m-%d %H:%M:%S")
    return {"result": result, "names": (one[0], two[0]), "norads": (a.satnum, b.satnum), "minimum_km": round(best[1], 1), "closest": t(best[0]),
            "speed": speed(best[2]), "hours_near": round(hours, 1), "stay": f"{t(stay[0] * STEP)} to {t(stay[1] * STEP)}" if hours else "",
            "period": f"{t(0)} to {t(n * STEP)}", "epochs": tuple(_epoch(s) for s in (a, b)), "meaning": MEANING[result], "limits": LIMITS, "ages": ages}


def _epoch(s) -> str:
    return (dt.datetime(2000, 1, 1, 12) + dt.timedelta(days=s.jdsatepoch + s.jdsatepochF - 2451545.0)).strftime("%Y-%m-%d %H:%M")


def speed(km_s: float) -> str:
    return f"{km_s:.1f} km/s" if km_s >= 1 else f"{km_s * 1000:.0f} m/s"


def norad(text, name: str) -> int:
    from .passes import PassError, _number
    try:
        return _number(text, "NORAD number", 1, 999999999, whole=True)
    except PassError as e:
        raise RpoError(f"{name}: {e}") from None


async def look(one: dict, two: dict) -> dict:
    """one, two: name, id, and perhaps elements (two typed lines, for a training orbit)."""
    rows = []
    for s in (one, two):
        own = (s.get("elements") or "").strip()
        rows.append((s["name"], own or await elements(norad(s.get("id"), s["name"]))))
    from .sky import when
    r = compare(*rows, now=when(one.get("report") or two.get("report")))
    r["origin"] = tuple("typed by the user" if isinstance(x[1], str) else "celestrak.org" for x in rows)
    return r


def lines(r: dict) -> list[str]:
    a, b = r["names"]
    return [f"{r['result']}: {a} and {b}. {r['meaning']}",
            f"Closest: about {r['minimum_km']} km at {r['closest']} UTC, relative speed {r['speed']}. Longest time nearer than {NEAR:g} km: {r['hours_near']} hours.",
            f"Period: {r['period']} UTC. Element sets: {a} {r['epochs'][0]} ({r['origin'][0]}), {b} {r['epochs'][1]} ({r['origin'][1]}).", r["limits"]]

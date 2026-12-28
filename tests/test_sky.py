"""Passes at a report time, close approaches and space weather, with synthetic data only."""
import asyncio
import datetime as dt
import math

import httpx
import pytest

from mfs import rpo, sky
from test_rpo import lines

DAY = lines(90001)
AT = dt.datetime(2026, 12, 20, tzinfo=dt.timezone.utc)


def past(report="2026-12-20 00:00", lat="59.4", lng="24.7", low="10", own=DAY):
    return asyncio.run(sky.past_passes("KESTREL TRAINING", 90001, own, lat, lng, "0", low, report))


def below(own=DAY, t=AT):
    """The place exactly below the satellite, found by search."""
    s = rpo._satellite("s", own)
    best = max(((sky._elevation(s, "s", t, a, b, 0)[0], a, b) for a in range(-88, 89, 4) for b in range(-180, 180, 4)))
    for d in (1, .2, .05):
        _, a, b = best
        best = max((sky._elevation(s, "s", t, max(-90, min(90, a + i * d)), b + j * d, 0)[0], max(-90, min(90, a + i * d)), b + j * d) for i in range(-5, 6) for j in range(-5, 6))
    return best


def test_in_view_and_not_in_view():
    top, a, b = below()
    assert top > 89
    r = past(lat=a, lng=(b + 180) % 360 - 180)
    assert r["visible"] and r["elevation"] >= 89 and "could reach it" in sky.answer(r) and "does not show that somebody transmitted" in sky.answer(r)
    assert any(p["start"] <= r["report"] <= p["end"] and p["top"] >= 89 for p in r["passes"])
    r = past(lat=-a, lng=b % 360 - 180)            # the other side of the earth
    assert not r["visible"] and "below the horizon" in sky.answer(r) and "does not fit" in sky.answer(r)


def test_a_geostationary_satellite_stands_still():
    g = lambda n: "\n".join(x + str(sum(int(c) if c.isdigit() else c == "-" for c in x) % 10) for x in
                            (f"1 {n:05d}U 26001A   26354.00000000  .00000000  00000-0  00000-0 0  999", f"2 {n:05d}   0.0100   0.0000 0001000   0.0000 100.0000  1.00273791    1"))
    s = rpo._satellite("g", g(90020))
    lng = max(range(-180, 180), key=lambda x: sky._elevation(s, "g", AT, 0, x, 0)[0])
    e = [sky._elevation(s, "g", AT + dt.timedelta(hours=h), 0, lng + 30, 0) for h in range(0, 24, 3)]
    # Geometry of the textbook: 30 degrees away on the equator gives 55.0 degrees of elevation.
    k = math.radians(30); q = 42164.2 / 6378.137
    want = math.degrees(math.atan2(q * math.cos(k) - 1, q * math.sin(k)))
    assert all(abs(x - want) < .8 and sky.compass(az) == "W" for x, az in e)


@pytest.mark.parametrize("change, words", [({"report": "yesterday"}, "must look like"), ({"report": "2026-10-01 10:00"}, "more than 14 days"), ({"lat": ""}, "Observer latitude"), ({"own": "x"}, "element set")])
def test_a_wrong_field_gives_a_reason(change, words):
    with pytest.raises(ValueError, match=words):
        past(**change)


@pytest.fixture
def web(monkeypatch, tmp_path):
    pages, seen = {}, []
    monkeypatch.setattr(sky.service, "STATE", tmp_path)

    class Fake(httpx.AsyncClient):
        def __init__(self, **k):
            def answer(q):
                seen.append(str(q.url))
                return pages[str(q.url)]
            super().__init__(transport=httpx.MockTransport(answer), **k)
    monkeypatch.setattr(httpx, "AsyncClient", Fake)
    return pages, seen


HEAD = "NORAD_CAT_ID_1,OBJECT_NAME_1,DSE_1,NORAD_CAT_ID_2,OBJECT_NAME_2,DSE_2,TCA,TCA_RANGE,TCA_RELATIVE_SPEED,MAX_PROB,DILUTION\n"


def test_close_approaches(web):
    pages, seen = web
    pages[sky.APPROACHES] = httpx.Response(200, text=HEAD + "90001,TARGET [+],1.0,90005,OLD STAGE [-],2.0,2026-12-21 10:00:00.123,1.500,14.2,1.0E-05,0.4\n"
                                           "90006,OTHER [+],1.0,90001,TARGET [+],2.0,2026-12-22 11:00:00.000,0.300,0.012,2.0E-04,0.1\n900011,NOT IT [+],1,90007,X [+],1,2026-12-22 11:00:00,0.1,1,1E-3,1\n")
    r = asyncio.run(sky.approaches("TARGET", "90001", AT))
    assert [(x["name"], x["norad"], x["km"], x["speed"]) for x in r["rows"]] == [("OTHER", "90006", .3, "12 m/s"), ("OLD STAGE", "90005", 1.5, "14.2 km/s")]
    assert asyncio.run(sky.approaches("NONE", "4", AT))["count"] == 0 and len(seen) == 1       # one download only


def test_a_docked_spacecraft_does_not_fill_the_list(web):
    """Real data of the ISS, 2026-12-28: 604 rows, and the first ten were the same docked spacecraft."""
    docked = "".join(f"90001,TARGET [+],1,90008,DOCKED [+],1,2026-12-2{d} 0{h}:00:00.000,0.000,0.000,1.000E+00,0\n" for d in (1, 2) for h in range(10))
    other = "".join(f"90001,TARGET [+],1,90009,OTHER [+],1,2026-12-{t},{km},14.2,1.0E-05,0.4\n" for t, km in (("19 10:00:00.000", "0.200"), ("21 10:00:00.000", "3.000"), ("22 10:00:00.000", "2.000")))
    web[0][sky.APPROACHES] = httpx.Response(200, text=HEAD + docked + other)
    r = asyncio.run(sky.approaches("TARGET", "90001", AT))
    assert [(x["name"], x["km"]) for x in r["rows"]] == [("OTHER", 2.0), ("DOCKED", 0.0)] and r["together"] == ["DOCKED"] and "not valid" in r["rows"][1]["probability"] and r["count"] == 2      # not the one of 19 December, it is over


def test_an_answer_that_is_not_the_list(web):
    web[0][sky.APPROACHES] = httpx.Response(200, text="<html>busy</html>")
    with pytest.raises(sky.SkyError, match="not the list"):
        asyncio.run(sky.approaches("TARGET", "90001"))


@pytest.mark.parametrize("kp, g", [(4.33, 0), (4.67, 1), (5.33, 1), (5.67, 2), (7.0, 3), (8.0, 4), (8.67, 4), (9.0, 5)])
def test_storm_levels(kp, g):
    assert sky.level(kp) == g


def test_space_weather(web):
    now = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
    rows = [{"time_tag": f"{now - dt.timedelta(hours=3 * i):%Y-%m-%dT%H:%M:%S}", "Kp": 6.0 if i == 30 else 1.0, "a_running": 4, "station_count": 8} for i in range(60, 0, -1)]
    web[0][sky.KP] = httpx.Response(200, json=rows)
    web[0][sky.SCALES] = httpx.Response(200, json={"0": {"DateStamp": f"{now:%Y-%m-%d}", "R": {"Scale": "1"}, "S": {"Scale": "0"}}, "1": {"DateStamp": "x", "R": {}, "S": {}}})
    r = asyncio.run(sky.weather(""))
    assert (r["level"], r["radio"], r["radiation"]) == ("below G1", "R1", "S0") and "does not prove another cause" in r["meaning"]
    r = asyncio.run(sky.weather(f"{now - dt.timedelta(hours=85):%Y-%m-%d %H:%M}"))
    assert r["level"] == "G2" and r["noaa"] == sky.STORM[2] and "does not prove the cause" in r["meaning"] and r["radio"] == "not given for this day"
    for t, words in ((now - dt.timedelta(days=20), "begins at"), (now + dt.timedelta(days=1), "in the future")):
        with pytest.raises(sky.SkyError, match=words):
            asyncio.run(sky.weather(f"{t:%Y-%m-%d %H:%M}"))


def test_past_passes_in_maltego(maltego):
    top, a, b = below()
    sat = ("meteorstorm.Satellite", {"properties.satellite": "KESTREL TRAINING", "id": 90001, "elements": DAY, "observer_lat": round(a, 3), "observer_lng": round((b + 180) % 360 - 180, 3),
                                     "min_elevation": 10, "report_time": "2026-12-20 00:00"})
    r = maltego.run("past_passes", [sat])
    e, = r["entities"]
    assert "in view" in e["props"]["properties.satellitepasses"] and "could reach it" in r["text"] and len(r["links"]) == 1
    assert "own orbit" in maltego.run("close_approaches", [sat])["text"]

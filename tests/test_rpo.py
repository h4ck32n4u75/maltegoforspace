"""The comparison of two orbits, with synthetic orbits only. No test asks celestrak.org."""
import asyncio
import datetime as dt
import math

import httpx
import pytest

from mfs import rpo

NOW = dt.datetime(2026, 12, 20, tzinfo=dt.timezone.utc)
EPOCH = "2026-12-20T00:00:00.000000"


def orbit(number, inclination=97.5, node=100.0, anomaly=0.0, motion=15.1, eccentricity=.001, epoch=EPOCH, name="X"):
    return {"OBJECT_NAME": name, "NORAD_CAT_ID": number, "EPOCH": epoch, "MEAN_MOTION": motion, "ECCENTRICITY": eccentricity, "INCLINATION": inclination,
            "RA_OF_ASC_NODE": node, "ARG_OF_PERICENTER": 90, "MEAN_ANOMALY": anomaly, "BSTAR": 2e-5, "MEAN_MOTION_DOT": 0}


def lines(number, epoch="26354.00000000", anomaly="  0.0000", motion="15.10000000", node="100.0000"):
    a = f"1 {number:05d}U 26001A   {epoch}  .00000000  00000-0  20000-4 0  999"
    b = f"2 {number:05d}  97.5000 {node} 0010000  90.0000 {anomaly} {motion}    1"
    return "\n".join(x + str(sum(int(c) if c.isdigit() else c == "-" for c in x) % 10) for x in (a, b))


A = ("TARGET", orbit(90001))


def crossing():
    """An orbit in the opposite direction, with the phase that brings it to the target."""
    a = rpo._satellite("a", A[1]); jd, fr = rpo._jd(NOW)
    def low(m, step):
        b = rpo._satellite("b", orbit(90004, node=190, anomaly=m))
        return min(math.dist(a.sgp4(jd, fr + t / 86400)[1], b.sgp4(jd, fr + t / 86400)[1]) for t in range(0, 6000, step))
    m = min(range(0, 360, 2), key=lambda x: low(x, 10))
    return ("CROSSER", orbit(90004, node=190, anomaly=min((m - 2 + i / 20 for i in range(81)), key=lambda x: low(x, 3))))


def test_a_satellite_that_stays_near():
    r = rpo.compare(A, ("VISITOR", orbit(90002, node=100.02, anomaly=-.25 % 360, motion=15.1005, eccentricity=.0012)), NOW)
    assert r["result"] == rpo.STAYS and r["hours_near"] > 48 and r["minimum_km"] < 10 and r["speed"].endswith(" m/s")
    t = " ".join(rpo.lines(r | {"origin": ("celestrak.org",) * 2}))
    assert "docked satellites" in t and "does not show intent" in t and "estimate" in t


def test_a_satellite_that_crosses():
    r = rpo.compare(A, crossing(), NOW, days=.2)
    assert r["result"] == rpo.CROSSES and r["minimum_km"] < rpo.NEAR and r["speed"].endswith(" km/s") and r["hours_near"] < .1


def test_the_same_orbit_far_away():
    assert rpo.compare(A, ("FAR", orbit(90003, anomaly=120)), NOW)["result"] == rpo.FAR


def test_two_neighbours_in_the_geostationary_orbit():
    g = lambda n, m: orbit(n, .05, 100, m, 1.00273791, .0002)
    r = rpo.compare(("G1", g(90010, 0)), ("G2", g(90011, .04)), NOW)
    assert r["result"] == rpo.STAYS and "neighbours in the geostationary orbit" in r["meaning"]     # normal, and the text says so


def test_typed_lines_are_the_same_orbit():
    r = rpo.compare(("T", lines(90001)), ("J", orbit(90002)), NOW)
    assert r["minimum_km"] < 1 and r["epochs"][0] == "2026-12-20 00:00"


@pytest.mark.parametrize("bad", ["", "hello", lines(90001)[:-1] + "x", lines(90001).replace("97.5000", "98.5000"), "\n".join((lines(90001).split("\n")[0], lines(90002).split("\n")[1]))])
def test_wrong_lines_give_a_reason(bad):
    with pytest.raises(rpo.RpoError, match="element set of T"):
        rpo.compare(("T", bad), A, NOW)


def test_limits_give_a_reason():
    with pytest.raises(rpo.RpoError, match="same NORAD number"):
        rpo.compare(A, ("B", orbit(90001)), NOW)
    with pytest.raises(rpo.RpoError, match="more than 14 days"):
        rpo.compare(A, ("B", orbit(90002, epoch="2026-11-20T00:00:00")), NOW)


def table(d):
    return httpx.Response(200, text=",".join(d) + "\r\n" + ",".join(map(str, d.values())) + "\r\n")


@pytest.fixture
def web(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(rpo.service, "STATE", tmp_path)

    class Fake(httpx.AsyncClient):
        reply = staticmethod(lambda n: table(orbit(n, anomaly=.1 * (n % 2), epoch=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f"))))

        def __init__(self, **k):
            def answer(q):
                seen.append(str(q.url))
                return Fake.reply(int(q.url.params["CATNR"]))
            super().__init__(transport=httpx.MockTransport(answer), **k)
    monkeypatch.setattr(httpx, "AsyncClient", Fake)
    return Fake, seen


def look(a=90001, b=90002, **k):
    return asyncio.run(rpo.look({"name": "A", "id": a}, {"name": "B", "id": b, **k}))


def test_one_download_in_two_hours(web):
    fake, seen = web
    assert look()["result"] == rpo.STAYS and look()["origin"] == ("celestrak.org",) * 2
    assert seen == [f"{rpo.URL}?CATNR={n}&FORMAT=CSV" for n in (90001, 90002)]


@pytest.mark.parametrize("reply, words", [(httpx.Response(200, text="No GP data found"), "no element set for the number"), (httpx.Response(200, text=""), "no element set"), (httpx.Response(403), "Wait two hours")])
def test_a_refusal_gives_a_reason(web, reply, words):
    web[0].reply = staticmethod(lambda n: reply)
    with pytest.raises(rpo.RpoError, match=words):
        look()


def test_an_own_orbit_does_not_leave_the_computer(web):
    now = dt.datetime.now(dt.timezone.utc); day = f"{now:%y}{now.timetuple().tm_yday + now.hour / 24:012.8f}"
    r = look(elements=lines(90002, epoch=day))
    assert len(web[1]) == 1 and r["origin"] == ("celestrak.org", "typed by the user")


def test_in_maltego(maltego):
    now = dt.datetime.now(dt.timezone.utc); day = f"{now:%y}{now.timetuple().tm_yday + now.hour / 24:012.8f}"
    sat = lambda name, n, **k: ("meteorstorm.Satellite", {"properties.satellite": name, "id": n, "elements": lines(n, day, **k)})
    r = maltego.run("compare_satellites", [sat("KESTREL TRAINING", 90001), sat("VISITOR", 90002, anomaly="  0.1000")])
    e, = [x for x in r["entities"] if x["type"] == "meteorstorm.ProximityCheck"]
    assert e["props"]["result"] == rpo.STAYS and "typed by the user" in e["props"]["sets"] and e["props"]["limits"] == rpo.LIMITS and len(r["links"]) == 2
    assert "Select two satellites" in maltego.run("compare_satellites", [sat("ONE", 90001)])["text"]

"""The maritime exercise: the captures, the reports and the calculated movement say the same."""
import importlib.util
import json
import math
import re
import struct
from pathlib import Path

import pytest

HERE = Path(__file__).parents[1] / "scenarios/harrowmere-shipping"
spec = importlib.util.spec_from_file_location("harrowmere", HERE / "make_captures.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
REPORT = (HERE / "sources/2-incident.md").read_text()
NAV, LINK = m.NAMES


def frames(path):
    b, at, out = path.read_bytes(), 24, []
    while at < len(b):
        s, u, n, _ = struct.unpack("<IIII", b[at:at + 16])
        out.append((s + u / 1e6 - m.ZERO.timestamp(), b[at + 16:at + 16 + n]))
        at += 16 + n
    return out


addr = lambda b: ".".join(map(str, b))


@pytest.fixture(scope="module")
def nav():
    return [(t, addr(f[26:30]), f[42:].decode("ascii")) for t, f in frames(HERE / "captures" / NAV) if f[23] == 17]


@pytest.mark.parametrize("name", m.NAMES)
def test_the_program_makes_the_shipped_file(tmp_path, name):
    m.NAMES[name](tmp_path / "x")
    assert (tmp_path / "x").read_bytes() == (HERE / "captures" / name).read_bytes()


@pytest.mark.parametrize("name", m.NAMES)
def test_only_reserved_addresses_and_right_checksums(name):
    ok = ("192.0.2.", "198.51.100.", "203.0.113.", "239.192.0.", "224.0.0.1")
    for _, f in frames(HERE / "captures" / name):
        n = (f[14] & 15) * 4
        assert addr(f[26:30]).startswith(ok) and addr(f[30:34]).startswith(ok) and m.total(f[14:14 + n]) == 0
        if f[23] in (6, 17):
            assert m.total(f[26:34] + struct.pack(">BBH", 0, f[23], len(f) - 14 - n) + f[14 + n:]) == 0


def test_each_sentence_has_a_right_checksum(nav):
    for _, _, x in nav:
        assert x.startswith("UdPbC\0")
        parts = re.findall(r"\\(s:\w+,n:\d+)\*(\w\w)\\\$([^*]+)\*(\w\w)\r\n", x)
        assert parts and all(m.sentence(a, "")[-2:] == b and m.sentence(c)[-2:] == d for a, b, c, d in parts)


def position(x):
    f = x.split("GGA,")[1].split(",")
    return ((int(f[1][:2]) + float(f[1][2:]) / 60 - m.LAT) * 111200, (-(int(f[3][:3]) + float(f[3][3:]) / 60) - m.LON) * 111320 * math.cos(math.radians(m.LAT)))


def test_two_senders_with_one_name_and_one_count(nav):
    one = [(t, a, re.search(r"n:(\d+)", x)[1], position(x)) for t, a, x in nav if "s:GP0001" in x and "GGA" in x]
    assert {a for t, a, *_ in one if t < 0} == {m.GNSS1} and {a for t, a, *_ in one if t >= 0} == {m.GNSS1, m.PLAN}
    false = [r for r in one if r[1] == m.PLAN]
    true = {round(r[0]): r for r in one if r[1] == m.GNSS1}
    two = {round(t): position(x) for t, a, x in nav if a == m.GNSS2 and "GGA" in x}
    assert 0 <= false[0][0] < .2
    for t, _, n, p in false:
        r = true[round(t)]
        assert r[2] == n and .02 < t - r[0] < .05 and abs(p[0]) < 6                       # on the planned track, 35 ms after the true one
        assert abs(math.dist(p, two[round(t)]) - m.side(round(t))) < 8 and math.dist(r[3], two[round(t)]) < 8


def test_heading_log_and_depth_agree_with_the_true_position(nav):
    """Dead reckoning with the gyrocompass and the log only. It uses no satellite."""
    head = {round(t): float(x.split("HDT,")[1].split(",")[0]) for t, a, x in nav if "HDT" in x}
    south = sum(m.SPEED * math.sin(math.radians(head[t] - 90)) for t in range(0, m.alert()))
    assert abs(south - m.LIMIT) < 25
    depth = [float(x.split("DPT,")[1].split(",")[0]) for t, a, x in nav if "DPT" in x]
    assert abs(depth[0] - 142) < 1.5 and abs(depth[-1] - 113) < 2


def test_the_strength_of_the_satellites_does_not_change(nav):
    def mean(rows):
        v = [int(q[3]) for x in rows for s in re.findall(r"GPGSV,\d,\d,09,([^*]+),1\*", x) for q in [s.split(",")[i:i + 4] for i in range(0, len(s.split(",")), 4)]]
        return sum(v) / len(v)
    g = [(t, x) for t, a, x in nav if "GSV" in x]
    assert abs(mean([x for t, x in g if t < 0]) - mean([x for t, x in g if t >= 0])) < .5 and not [1 for t, a, x in nav if "GSV" in x and a == m.PLAN]


def test_the_report_has_the_times_of_the_captures(nav):
    hms = lambda t: (m.ZERO + m.timedelta(seconds=t)).strftime("%H:%M:%S")
    assert f"{hms(m.alert())}. The electronic chart system gave an alert" in REPORT
    join = next(t for t, f in frames(HERE / "captures" / NAV) if f[23] == 2 and addr(f[26:30]) == m.PLAN)
    assert f"{hms(join)}. The voyage planning computer joined" in REPORT


def test_the_report_has_the_depth_and_the_heading_of_the_captures(nav):
    last = [float(x.split("DPT,")[1].split(",")[0]) for t, a, x in nav if "DPT" in x][-1]
    assert f"The echo sounder showed {last:.0f} metres" in REPORT
    head = [float(x.split("HDT,")[1].split(",")[0]) for t, a, x in nav if "HDT" in x and t > m.RAMP]
    assert f"the gyrocompass said {sum(head) / len(head):.1f} degrees" in REPORT


def test_the_link(nav):
    f = frames(HERE / "captures" / LINK)
    down = {}
    for t, x in f:
        if addr(x[26:30]) == m.SHORE:
            down[struct.unpack(">H", x[36:38])[0]] = down.get(struct.unpack(">H", x[36:38])[0], 0) + len(x)
    assert sorted(down.values())[-1] > 43000 and sorted(down.values())[-2] < 2000
    big = max(down, key=down.get)
    first = next(t for t, x in f if struct.unpack(">H", x[34:36])[0] == big)
    assert -300 <= first < -240                                                           # 03:55
    syn = {struct.unpack(">H", x[34:36])[0]: t for t, x in f if x[47] == 2}
    trips = [t - syn[struct.unpack(">H", x[36:38])[0]] for t, x in f if x[47] == 18]
    assert len(trips) > 20 and all(.58 < d < .66 for d in trips)


def test_the_graphs_have_the_addresses_of_the_captures():
    import zipfile
    read = lambda n: zipfile.ZipFile(HERE / "graphs" / n).read("Graphs/Graph1.graphml").decode()
    start, end = read("harrowmere shipping (training).mtgx"), read("harrowmere shipping, result of the packets.mtgx")
    for a in (m.GNSS1, m.GNSS2, m.GYRO, m.ECHO, m.ECDIS, m.PLAN, m.TRUE_NAME):
        assert a in start and a in end
    assert m.FALSE_NAME in end and m.FALSE_NAME not in start and end.count("<edge ") == start.count("<edge ") + 2


# The signed chain of the five functions. The record is only in the private repository.
RECORD = Path(__file__).parents[3] / "records/harness-test/harrowmere/chain.json"


@pytest.fixture(scope="module")
def signed():
    if not RECORD.is_file():
        pytest.skip("the record of the real run is not here")
    return json.loads(RECORD.read_text())


def test_the_signed_chain_meets_each_condition(signed):
    from mfs import chain as ch, harness, sources
    name, nodes = signed["case"]["name"], ch._load(signed["chain"]).nodes
    sources._keep(name, signed["texts"])
    harness._keep(name, **signed["state"])
    rows = harness.successes(name, nodes, 4)
    assert harness.check_chain(nodes) == [] and [r for f in rows for r in f if not r["ok"]] == [] and len(rows) == 5
    # Functions 02 to 05: one target, the element that the threat names
    assert len(nodes) == 48 and {t for n in nodes if n.eten.layer == "AN" for t in n.targets} == {"AST:HY:Hybrid:03"}
    form = lambda r: signed["reviews"][r].get("form") or signed["reviews"][r]
    assert form("reviewer")["verdict"] == form("lead")["verdict"] == "PASS" and {s["compliant"] for s in form("lead")["steps"]} == {"yes"}


def test_the_chain_was_made_from_the_shipped_reports(signed):
    # the program joins the words of a line again, so the comparison is word by word
    for s, f in zip(signed["texts"], ("1-platform.md", "2-incident.md"), strict=True):
        assert s["text"].split() == (HERE / "sources" / f).read_text().split()
    for n in signed["chain"]["nodes"]:
        for p in n["sources"]:
            if p.get("passage"):
                assert " ".join(p["passage"].split()) in " ".join(next(s["text"] for s in signed["texts"] if s["id"] == p["source"]).split()), p["passage"]


def test_the_rule_finds_the_server_of_the_capture(signed):
    """The rule of the chain, on the names that are in the capture of the satellite link."""
    det = next(n for n in signed["chain"]["nodes"] if n["eten"].startswith("AN:DET"))
    text = str(det["rule"])
    names = set(re.findall(rb"[a-z-]+\.(?:harrowmere\.)?example", (HERE / "captures" / LINK).read_bytes()))
    assert names == {b"updates.harrowmere.example", b"chart-notices.example"}
    assert "198.51.100.50" in text and "updates.harrowmere.example" in text and "203.0.113.77" in text

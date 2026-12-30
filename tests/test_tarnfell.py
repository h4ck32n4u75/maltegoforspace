"""The drone exercise: the captures, the reports and the graphs say the same."""
import importlib.util
import json
import struct
import zipfile
from pathlib import Path

import pytest

HERE = Path(__file__).parents[1] / "scenarios/tarnfell-aerial"
spec = importlib.util.spec_from_file_location("tarnfell", HERE / "make_captures.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
REPORT, PLATFORM = (HERE / "sources/2-incident.md").read_text(), (HERE / "sources/1-platform.md").read_text()
FIELD, WIFI = m.NAMES
KINDS = {k[0]: k for k in (m.HEARTBEAT, m.REQUEST, m.VALUE, m.PARAM_SET, m.GPS, m.POSITION, m.CHANNELS, m.OVERRIDE, m.RADIO, m.TEXT)}
hms = lambda t: (m.ZERO.timestamp() + t) % 86400
clock = lambda t: "%02d:%02d:%02d" % (hms(t) // 3600, hms(t) // 60 % 60, hms(t) % 60)


def frames(name):
    b, at, out = (HERE / "captures" / name).read_bytes(), 24, []
    while at < len(b):
        s, u, n, _ = struct.unpack("<IIII", b[at:at + 16])
        out.append((s + u / 1e6 - m.ZERO.timestamp(), b[at + 16:at + 16 + n]))
        at += 16 + n
    return out


@pytest.fixture(scope="module")
def net():
    """time, from, to, system, sequence, message, fields"""
    out = []
    for t, f in frames(FIELD):
        if f[12:14] == b"\x08\x00":
            x = f[42:]
            number = int.from_bytes(x[7:10], "little")
            _, extra, form = KINDS[number]
            assert x[0] == 0xFD and len(x) == 12 + x[1] and struct.unpack("<H", x[-2:])[0] == m.crc(x[1:-2] + bytes([extra]))
            out.append((t, ".".join(map(str, f[26:30])), ".".join(map(str, f[30:34])), x[5], x[4], number, struct.unpack(form, x[10:-2].ljust(struct.calcsize(form), b"\0"))))
    return out


@pytest.mark.parametrize("name", m.NAMES)
def test_the_program_makes_the_shipped_file(tmp_path, name):
    m.NAMES[name](tmp_path / "x")
    assert (tmp_path / "x").read_bytes() == (HERE / "captures" / name).read_bytes()


def test_only_reserved_addresses_and_right_checksums():
    for _, f in frames(FIELD):
        if f[12:14] == b"\x08\x00":
            assert f[26:29] == f[30:33] == b"\xc0\0\2" and m.total(f[14:34]) == 0 and m.total(f[26:34] + struct.pack(">BBH", 0, 17, len(f) - 34) + f[34:]) == 0
        assert f[6] & 2                                                            # a locally administered hardware address
    assert all(f[15 + 10] & 2 for _, f in frames(WIFI))


def test_the_messages_are_mavlink_for_the_official_library(net):
    mav = pytest.importorskip("pymavlink.dialects.v20.ardupilotmega")
    reader = mav.MAVLink(None)
    for _, f in frames(FIELD):
        if f[12:14] == b"\x08\x00":
            assert reader.decode(bytearray(f[42:])).get_type() != "BAD_DATA"


def test_one_message_changes_the_parameter(net):
    sets = [x for x in net if x[5] == 23]
    assert len(sets) == 1
    t, a, _, system, _, _, (value, *_, name, kind) = sets[0]
    assert (a, system, value, name.rstrip(b"\0"), kind) == (m.UNKNOWN, 255, 99.0, b"MAV_GCS_SYSID", 4)
    assert f"{clock(t)}. The unknown device sent one message, with the system ID 255, that set MAV_GCS_SYSID to 99" in REPORT
    asked = next(x for x in net if x[5] == 20)
    assert asked[1] == m.UNKNOWN and f"{clock(asked[0])}. The unknown device (192.0.2.77) asked" in REPORT
    assert [x[6][0] for x in net if x[5] == 22 and x[2] == m.LAPTOP] == [255.0, 99.0]
    assert {x[1] for x in net if x[3] == 255} == {m.LAPTOP, m.UNKNOWN}


def test_the_drone_loses_the_station_after_five_seconds(net):
    text = [(x[0], x[6][1].rstrip(b"\0")) for x in net if x[5] == 253 and x[2] == m.LAPTOP]
    assert [s for _, s in text] == [b"GCS Failsafe", b"Disarming motors"]
    last = max(x[0] for x in net if x[1] == m.LAPTOP and x[0] < m.SET)              # the last message that the autopilot still accepts
    assert 5 <= text[0][0] - last < 5.35                                            # the autopilot looks about three times each second
    assert f"{clock(text[0][0])}. The autopilot reported" in REPORT and f"{clock(text[1][0])}. The drone landed" in REPORT
    beats = [(x[0], x[6][0]) for x in net if x[5] == 0 and x[1] == m.GATEWAY and x[2] == m.LAPTOP]
    assert all((mode == 6) == (t > text[0][0]) for t, mode in beats)                # 5 is Loiter, 6 is return to launch


def test_the_stick_works_before_and_not_after(net):
    sent = [(x[0], x[6][2]) for x in net if x[5] == 70]
    seen = [(x[0], x[6][3]) for x in net if x[5] == 65 and x[2] == m.LAPTOP]
    up = lambda rows, a, b: {v for t, v in rows if a < t < b}
    assert up(sent, -9.5, -6.5) == up(seen, -9.5, -6.5) == {1700}
    assert up(sent, 2.5, 10) == {1700} and up(seen, .5, 60) == {1500}
    height = [(x[0], x[6][4] / 1000) for x in net if x[5] == 33 and x[2] == m.LAPTOP]
    assert round(next(h for t, h in height if t > -11)) == 30 and round(next(h for t, h in height if t > 0)) == 32
    assert max(h for _, h in height) == pytest.approx(60, abs=.1) and height[-1][1] == 0


def test_it_is_not_jamming(net):
    radio = [(x[0], x[6]) for x in net if x[5] == 109 and x[2] == m.LAPTOP]
    for i, end in ((2, 18), (3, 18), (5, 999), (6, 999)):                           # the signal at both ends while the drone is beside the mast, the noise at both ends always
        a, b = ([v[i] for t, v in radio if (t < 0) == side and t < end] for side in (True, False))
        assert abs(sum(a) / len(a) - sum(b) / len(b)) < 1
    assert all(v[2] > 140 and v[3] > 135 for t, v in radio if t > 60)               # near the launch point the signal is stronger
    assert len({v[0] for _, v in radio}) == 1                                       # no new receive error
    for a, system in ((m.GATEWAY, 1), (m.GATEWAY, 51), (m.LAPTOP, 255)):            # no message is missing
        n = [x[4] for x in net if x[1] == a and x[3] == system and x[2] != m.UNKNOWN]
        assert all((q - p) % 256 == 1 for p, q in zip(n, n[1:]))
    beats = [x[0] for x in net if x[5] == 0 and x[1] == m.LAPTOP]
    assert len(beats) == m.END - m.START and max(b - a for a, b in zip(beats, beats[1:])) < 1.01
    assert {x[6][8:] for x in net if x[5] == 24} == {(3, 14)} and "14 satellites" in REPORT


def test_the_wifi():
    rows = [(t, f[14], f[15:]) for t, f in frames(WIFI)]
    level = lambda b: b - 256
    cut = [(t, level(s), f) for t, s, f in rows if f[0] == 0xC0]
    own = [level(s) for t, s, f in rows if f[0] == 0x80]
    assert len(cut) == 64 and "64 deauthentication frames" in REPORT and all(f[10:16] == m.raw(m.AP) for *_, f in cut)
    assert clock(cut[0][0]) in REPORT and cut[-1][0] - cut[0][0] < 2.1
    assert min(own) - max(s for _, s, _ in cut) > 25
    keys = [(t, f) for t, _, f in rows if f[0] == 0x88]
    assert len(keys) == 8 and {f[4:10] for _, f in keys[4:]} == {m.raw(m.AP), m.raw(m.MAC[m.UNKNOWN])}
    assert f"{clock(keys[4][0])}. An unknown device with the hardware address {m.MAC[m.UNKNOWN]}" in REPORT
    left = [t for t, _, f in rows if f[0] == 0xA0]
    assert len(left) == 1 and f"{clock(left[0])}. The unknown device left" in REPORT


def test_the_hardware_address_joins_the_two_captures():
    a = {f[6:12] for _, f in frames(FIELD) if f[26:30] == m.ip4(m.UNKNOWN)}
    assert a == {m.raw(m.MAC[m.UNKNOWN])}


def test_the_graphs_have_the_addresses_of_the_captures():
    read = lambda n: zipfile.ZipFile(HERE / "graphs" / n).read("Graphs/Graph1.graphml").decode()
    start, end = read("tarnfell aerial (training).mtgx"), read("tarnfell aerial, result of the packets.mtgx")
    for a in (m.LAPTOP, m.GATEWAY, "192.0.2.1,"[:-1], "192.0.2.30"):
        assert a in start and a in end and f"({a})" in PLATFORM
    assert m.UNKNOWN in end and m.UNKNOWN not in start and end.count("<edge ") == start.count("<edge ") + 2


# The signed chain of the five functions. The record is only in the private repository.
RECORD = Path(__file__).parents[3] / "records/harness-test/tarnfell/chain.json"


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
    assert len(nodes) == 49 and {t for n in nodes if n.eten.layer == "AN" for t in n.targets} == {"AST:DA:Data:00"}
    form = lambda r: signed["reviews"][r].get("form") or signed["reviews"][r]
    assert form("reviewer")["verdict"] == form("lead")["verdict"] == "PASS" and {s["compliant"] for s in form("lead")["steps"]} == {"yes"}


def test_the_chain_was_made_from_the_shipped_reports(signed):
    for s, f in zip(signed["texts"], ("1-platform.md", "2-incident.md"), strict=True):
        assert s["text"].split() == (HERE / "sources" / f).read_text().split()
    for n in signed["chain"]["nodes"]:
        for p in n["sources"]:
            if p.get("passage"):
                assert " ".join(p["passage"].split()) in " ".join(next(s["text"] for s in signed["texts"] if s["id"] == p["source"]).split()), p["passage"]


def test_the_rule_finds_the_message_of_the_capture(signed, net):
    """The query of the chain says the same as the one message in the capture: this parameter, not 255, not from the laptop."""
    det = next(n for n in signed["chain"]["nodes"] if n["eten"].startswith("AN:DET"))
    text, one = det["rule"]["text"], next(x for x in net if x[5] == 23)
    assert 'mavlink.param_name == "MAV_GCS_SYSID"' in text and "mavlink.param_value != 255" in text and f'source.ip != "{m.LAPTOP}"' in text
    assert one[6][0] != 255 and one[1] != m.LAPTOP

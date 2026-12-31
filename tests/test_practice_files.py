"""The files of the exercises about the site and about the attack path: they have the numbers of the exercises, and they agree with each other."""
import json
import re
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

from mfs import chain as ch

ALL = Path(__file__).resolve().parents[1] / "scenarios"
SITE, INCIDENT = ALL / "kestrel-site", ALL / "kestrel-incident"
TRAFFIC, PATH = SITE / "captures/kestrel orbital platform, site traffic.pcap", INCIDENT / "captures/kestrel orbital, attack path.pcap"
SHEET = (SITE / "practice/kestrel orbital platform, address sheet.txt").read_text()


def packets(path):
    """(time, from, to, protocol, port from, port to, data) of each packet."""
    b, at, out = path.read_bytes(), 24, []
    dot = lambda x: ".".join(map(str, x))
    while at < len(b):
        s, us, n, _ = struct.unpack("<IIII", b[at:at + 16])
        f = b[at + 16:at + 16 + n]
        at += 16 + n
        body = f[34:]
        out.append((s + us / 1e6, dot(f[26:30]), dot(f[30:34]), f[23], *struct.unpack(">HH", body[:4]), body[(body[12] >> 4) * 4:] if f[23] == 6 else body[8:]))
    return out


def test_only_addresses_for_examples():
    texts = [p.read_text() for d in (SITE, INCIDENT) for p in d.glob("practice/*")]
    found = {x for t in texts for x in re.findall(r"\b\d+\.\d+\.\d+\.\d+\b", t)} | {x for f in (TRAFFIC, PATH) for p in packets(f) for x in p[1:3]}
    assert found and all(x.startswith(("192.0.2.", "198.51.100.", "203.0.113.")) for x in found)


def test_the_sheet_agrees_with_the_traffic_and_the_platform():
    listed = set(re.findall(r"^(\d+\.\d+\.\d+\.\d+) ", SHEET, re.M))
    assert {x for p in packets(TRAFFIC) for x in p[1:3]} <= listed
    words = {n.short_name: n.description for n in ch.read_file(ALL / "kestrel-platform/scenarios.yaml")[0].nodes}
    rows = dict(l.split(": ", 1) for l in SHEET[SHEET.index("DESCRIPTIONS OF"):].splitlines() if ": " in l)
    names = {n.short_name: n.key for n in ch.read_file(ALL / "kestrel-platform/scenarios.yaml")[0].nodes}
    full = dict(re.findall(r"^([A-Z][\w ]*?)  +([A-Z]{3}:\S.*:\d\d)$", SHEET, re.M))
    assert len(full) == 12 and set(full) | {"Station antenna"} == set(rows) and all(names[k] == v for k, v in full.items())
    assert "Station antenna   AST:FW:Firmware:00 (wrong on purpose)" in SHEET and names["Station antenna"] == "AST:HW:Hardware:02"
    assert len(rows) == 13 and all(words[k] == v for k, v in rows.items())


def test_the_site_traffic_has_the_numbers_of_the_exercise():
    p = packets(TRAFFIC)
    assert len(p) == 681 and len({frozenset(x[1:3]) for x in p}) == 5
    assert b"images.kestrel-orbital.example" in p[237][6] and b"mstshash=satops-03" in p[14][6]
    modbus = [x for x in p if 502 in x[4:6] and x[6]]
    assert len(modbus) == 94 and p[121][6][6:] == bytes([1, 6, 0, 1, 0, 200]) and p[125][6][6] == 2
    space = [x[6] for x in p if x[3] == 17]
    assert [bool(x[0] & 0x10) for x in space].count(True) == 2 and len(space) == 63
    for n, text in ((184, b"CAMERA HEATER ON"), (183, b"ACCEPTED: 0020"), (189, b"ACCEPTED: 0021"), (222, b"CAMERA ON"), (223, b"ACCEPTED: 0022")):
        assert text in p[n - 1][6]


def test_the_practice_rules_fit_two_moments_of_the_attack():
    """Suricata is not needed here: the same conditions, written in Python. The rules are practice, and no part of a chain."""
    rules = (INCIDENT / "practice/kestrel practice.rules").read_text()
    assert "PRACTICE" in rules and "not a part of the METEORSTORM chain" in rules
    assert re.findall(r"sid:(\d+)", rules) == ["1000001", "1000002"] and "192.0.2.30 any -> 192.0.2.40 3389" in rules and "192.0.2.40 any -> 192.0.2.50 514" in rules
    p = packets(PATH)
    first = [n for n, x in enumerate(p, 1) if (x[1], x[2], x[5]) == ("192.0.2.30", "192.0.2.40", 3389)][0]
    late = [n for n, x in enumerate(p, 1) if (x[1], x[2], x[5]) == ("192.0.2.40", "192.0.2.50", 514) and b"setting=transmitter_power" in x[6] and b"new=200;" not in x[6]]
    assert (first, late) == (19, [34]) and b"account=maint-02" in p[33][6]


def test_the_practice_records_can_be_sent():
    for name in ("practice logs", "practice change now"):
        lines = (INCIDENT / f"practice/kestrel orbital, {name}.txt").read_text().splitlines()
        assert lines[0].startswith("# PRACTICE") and "not a part of the METEORSTORM chain" in lines[1]
        for l in lines:
            assert not l or l[0] == "#" or l.startswith(("PUT /", "POST /")) or isinstance(json.loads(l), dict)
    logs = (INCIDENT / "practice/kestrel orbital, practice logs.txt").read_text()
    assert logs.count('{"create":{}}') == 11 and len(re.findall("^PUT ", logs, re.M)) == 2


@pytest.mark.skipif(not shutil.which("tshark"), reason="no tshark")
def test_wireshark_reads_the_attack_path(tmp_path):
    import os
    def numbers(f):
        r = subprocess.run(["tshark", "-r", str(PATH), "-Y", f, "-T", "fields", "-e", "frame.number"], capture_output=True, text=True, timeout=60, env=os.environ | {"WIRESHARK_DATA_DIR": str(tmp_path)})
        return [int(x) for x in r.stdout.split()]
    assert numbers("openvpn") == [4, 5, 6, 7, 11, 12, 13, 14, 18, 31] and numbers("rdp.rt_cookie") == [22]
    assert numbers("tcp.port == 3389 && tls.app_data") == [28, 29, 32, 33] and numbers("syslog") == [30, 34, 41]

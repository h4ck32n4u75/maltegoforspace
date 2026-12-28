"""The simulated company: the full path of the exercise, without a request to the internet."""
import io
import re
import zipfile
from pathlib import Path

from PIL import Image

from mfs import rpo, training

GRAPH = Path(__file__).parent.parent / "scenarios/kestrel-orbital/graphs/kestrel orbital (training).mtgx"
VALUE = {"maltego.Domain": "fqdn", "maltego.DNSName": "fqdn", "maltego.IPv4Address": "ipv4-address"}


def ask(maltego, kind, value):
    r = maltego.run("training_target", [(kind, {VALUE[kind]: value})])
    return r, {(e["type"], v) for e in r["entities"] for v in map(str, e["props"].values())}


def test_only_reserved_names_and_addresses():
    assert training.DOMAIN.endswith(".example") and all(a.startswith("203.0.113.") for a in [*training.HOSTS.values(), *training.OPEN])


def test_from_the_domain_to_the_exposed_vpn(maltego):
    r, found = ask(maltego, "maltego.Domain", training.DOMAIN)
    assert ("maltego.DNSName", "vpn.kestrel-orbital.example") in found and len(r["links"]) == 3 and "SIMULATED" in r["text"]
    _, found = ask(maltego, "maltego.DNSName", "vpn.kestrel-orbital.example")
    assert ("maltego.IPv4Address", "203.0.113.30") in found
    _, found = ask(maltego, "maltego.IPv4Address", "203.0.113.30")
    assert ("maltego.Phrase", "Port 1194 open: OpenVPN (simulated)") in found


def test_a_real_domain_gets_no_answer(maltego):
    r, found = ask(maltego, "maltego.Domain", "example.org")
    assert not found and "only the simulated company" in r["text"]


def test_the_satellites_of_the_exercise(maltego):
    both = [("meteorstorm.Satellite", {"properties.satellite": n, "id": i, "elements": o, "observer_lat": training.PLACE[0], "observer_lng": training.PLACE[1], "observer_alt": training.PLACE[2],
                                       "min_elevation": 10, "report_time": training.REPORT}) for n, i, o in training.SATELLITES]
    r = maltego.run("past_passes", [both[0]])
    assert "could reach it" in r["text"] and "49 degrees" in r["text"]
    e, = [x for x in r["entities"] if x["type"] == "meteorstorm.SatellitePasses"]
    assert str(e["props"]["norad"]) == "90001"
    r = maltego.run("compare_satellites", both)
    e, = [x for x in r["entities"] if x["type"] == "meteorstorm.ProximityCheck"]
    assert e["props"]["result"] == rpo.STAYS and "2026-12-17" in e["props"]["period"]      # around the report, not around today


def test_the_graph_file(tmp_path):
    p = tmp_path / "x.mtgx"
    training.write_graph(p)
    with zipfile.ZipFile(p) as z, zipfile.ZipFile(GRAPH) as old:
        assert z.namelist() == old.namelist()
        for n in z.namelist():          # a PNG file is packed in a different way on a different computer, so its pixels are compared
            a, b = (Image.open(io.BytesIO(x.read(n))) if n.endswith(".png") else x.read(n) for x in (z, old))
            assert (a.size, a.mode, a.tobytes()) == (b.size, b.mode, b.tobytes()) if n.endswith(".png") else a == b, n
        t = z.read("Graphs/Graph1.graphml").decode()
    assert re.findall(r'type="((?:maltego|meteorstorm)\.[A-Za-z]+)"', t) == ["maltego.Domain"] + ["meteorstorm.Satellite"] * 3 and "39084" in t



def test_the_capture_agrees_with_the_incident_report(tmp_path):
    """Three telecommands leave during the pass, the counter of the satellite does not move, and each address is reserved for examples."""
    import struct
    from datetime import datetime, timezone
    from pathlib import Path
    new = tmp_path / "x.pcap"
    training.write_capture(new)
    b = new.read_bytes()
    shipped = Path(__file__).parents[1] / "scenarios/kestrel-orbital/captures/kestrel orbital, telecommands.pcap"
    assert shipped.read_bytes() == b, "the shipped file is the one that the program makes"
    at, rows = 24, []
    while at < len(b):
        s, _, n, _ = struct.unpack("<IIII", b[at:at + 16])
        f = b[at + 16:at + 16 + n]
        at += 16 + n
        head, _, length = struct.unpack(">HHH", f[42:48])
        assert length + 1 == len(f[48:])
        assert {f[26:30], f[30:34]} == {bytes((192, 0, 2, 10)), bytes((192, 0, 2, 20))}
        rows.append((datetime.fromtimestamp(s, timezone.utc).strftime("%H:%M"), head >> 12 & 1, f[48:].decode()))
    assert (rows[0][0], rows[-1][0]) == ("14:06", "14:15"), "the pass of the report"
    sent = [r for r in rows if r[1]]
    assert len(sent) == 3 and sent[0][0] == "14:08"
    assert len({r[2] for r in rows if not r[1]}) == 1, "the same counter in each telemetry packet"
    assert all(r[2].startswith("SIMULATED") for r in rows)

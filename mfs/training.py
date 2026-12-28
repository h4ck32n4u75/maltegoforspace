"""The simulated company for training: Kestrel Orbital. Nothing here is real, and nothing is asked on the internet.

The names end in .example (RFC 2606) and the addresses are 203.0.113.x (RFC 5737). Both are reserved for examples,
so they can never belong to a real company. The two orbits are invented and are not in the public catalogue.
"""
from __future__ import annotations

from pathlib import Path

DOMAIN = "kestrel-orbital.example"
HOSTS = {f"www.{DOMAIN}": "203.0.113.10", f"mail.{DOMAIN}": "203.0.113.20", f"vpn.{DOMAIN}": "203.0.113.30"}
OPEN = {"203.0.113.10": [(443, "nginx")], "203.0.113.20": [(25, "Postfix"), (443, "nginx")], "203.0.113.30": [(1194, "OpenVPN"), (8443, "VPN administration page")]}
NOTE = "SIMULATED training data, so that a public demo shows no real company, device or address. No request left this computer."
REPORT, PLACE = "2026-12-20 14:10", ("38.5", "-116.5", "1700")
OTHER = f"This action has only the simulated company {DOMAIN}. For a real domain of your own, use the standard transforms of Maltego."


def _line(t: str) -> str:
    return t + str(sum(int(c) if c.isdigit() else c == "-" for c in t) % 10)


def orbit(number: int, node: float, eccentricity: str, anomaly: float, motion: float) -> str:
    return "\n".join((_line(f"1 {number:05d}U 26001A   26354.00000000  .00000000  00000-0  20000-4 0  999"),
                      _line(f"2 {number:05d}  97.5000 {node:8.4f} {eccentricity}  90.0000 {anomaly:8.4f} {motion:11.8f}    1")))


SATELLITES = [("KESTREL-1 (training)", 90001, orbit(90001, 0, "0010000", 81, 15.1)), ("UNKNOWN OBJECT (training)", 90002, orbit(90002, .02, "0012000", 80.75, 15.1005))]
REAL = ("LANDSAT 8 (real satellite, stand-in)", 39084)      # n2yo and NOAA do not know the two invented objects. No report time: the present date is used


def look_up(value: str) -> list[tuple[str, str]]:
    """The next step: from the domain to its hosts, to the addresses, to the open ports with the software."""
    v = value.strip().lower().rstrip(".")
    if v == DOMAIN:
        return [("host", h) for h in HOSTS]
    if v in HOSTS:
        return [("address", HOSTS[v])]
    return [("open", f"Port {port} open: {software} (simulated)") for port, software in OPEN.get(v, [])]


def write_graph(path: Path) -> None:
    """The start of the exercise: the domain, the two satellites, and one real satellite as a stand-in."""
    from . import entities, graphfile as g
    s = entities.specs()["meteorstorm.Satellite"]
    node = lambda i, kind, props, x, y: (f'<node id="n{i}"><data key="d0"><mtg:MaltegoEntity id="{g._id(f"training|{i}")}" type="{kind}"><mtg:Properties>{props}</mtg:Properties></mtg:MaltegoEntity></data>'
                                         f'<data key="d1"><mtg:EntityRenderer><mtg:Position x="{x:.1f}" y="{y:.1f}"/></mtg:EntityRenderer></data></node>')
    rows = [node(0, "maltego.Domain", g._prop("fqdn", "Domain Name", DOMAIN) + g._prop("whois-info", "WHOIS Info", "Hypothetical company for training."), 100, 100)]
    for i, (name, number, own) in enumerate([*SATELLITES, (*REAL, "")], 1):
        v = {s.value.name: name, "id": str(number), "observer_lat": PLACE[0], "observer_lng": PLACE[1], "observer_alt": PLACE[2], "days": "2", "min_elevation": "10",
             "report_time": REPORT if own else "", "elements": own}
        rows.append(node(i, s.type_id, "".join(g._prop(f.name, f.title, v.get(f.name, ""), entities._XML_KIND[f.kind]) for f in s.all_fields), 100 + 220 * i, 100))
    head, _, tail = g.graphml([]).partition('<graph edgedefault="directed" id="G">\n')
    g._write_zip(path, {"version.properties": g._VERSION, "Graphs/Graph1.graphml": head + '<graph edgedefault="directed" id="G">\n' + "\n".join(rows) + "\n</graph>\n</graphml>\n",
                        "Graphs/Graph1.properties": g._GRAPH, **g._definitions({s.type_id})})


PASS = ("2026-12-20 14:06:00", 540)                     # the pass began at 14:06 and ended at 14:15 UTC (incident report)
COMMANDS = (125, 155, 185)                             # seconds after the start: the command of 14:08 and its two repeats
CONTROL, STATION, PORT = "192.0.2.10", "192.0.2.20", 10025      # RFC 5737: reserved for examples


def space_packet(command: bool, number: int, text: str) -> bytes:
    """A CCSDS space packet (CCSDS 133.0-B): version 0, type 1 is telecommand and 0 is telemetry, no secondary header, not segmented."""
    import struct
    body = text.encode("ascii")
    return struct.pack(">HHH", command << 12 | (100 if command else 1), 3 << 14 | number & 0x3FFF, len(body) - 1) + body


def write_capture(path: Path) -> None:
    """The network between mission control and the station control server during the pass. The commands left, and the counter of the satellite did not move."""
    import struct
    from datetime import datetime, timezone
    start = int(datetime.strptime(PASS[0], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp())
    rows = [(s, STATION, CONTROL, space_packet(False, i, "SIMULATED TELEMETRY. COMMANDS ACCEPTED: 0025. REJECTED: 0000. CARRIER LOCK: NO.")) for i, s in enumerate(range(0, PASS[1] + 1, 10))]
    rows += [(s, CONTROL, STATION, space_packet(True, 26 + i, "SIMULATED TELECOMMAND" + (f", REPEAT {i}." if i else "."))) for i, s in enumerate(COMMANDS)]
    address = lambda a: bytes(int(x) for x in a.split("."))

    def total(b: bytes) -> int:
        n = sum(struct.unpack(f">{(len(b) + 1) // 2}H", b + b"\0" * (len(b) % 2)))
        while n >> 16:
            n = (n & 0xFFFF) + (n >> 16)
        return ~n & 0xFFFF or 0xFFFF

    mac = {CONTROL: bytes.fromhex("020000000010"), STATION: bytes.fromhex("020000000020")}      # locally administered: no real maker
    out = [struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)]
    for i, (s, a, b, data) in enumerate(sorted(rows)):
        udp = struct.pack(">HHHH", PORT, PORT, 8 + len(data), 0) + data
        udp = udp[:6] + struct.pack(">H", total(address(a) + address(b) + struct.pack(">BBH", 0, 17, len(udp)) + udp)) + data
        ip = struct.pack(">BBHHHBBH", 0x45, 0, 20 + len(udp), i + 1, 0, 64, 17, 0) + address(a) + address(b)
        frame = mac[b] + mac[a] + b"\x08\x00" + ip[:10] + struct.pack(">H", total(ip)) + ip[12:] + udp
        out.append(struct.pack("<IIII", start + s, 0, len(frame), len(frame)) + frame)
    path.write_bytes(b"".join(out))


if __name__ == "__main__":
    import sys
    to = Path(sys.argv[1])
    (write_capture if to.suffix == ".pcap" else write_graph)(to)

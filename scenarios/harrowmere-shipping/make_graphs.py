"""The start graph of the maritime exercise, and the same graph with the results of the packets. Nothing here is real."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import graphfile as g      # noqa: E402

VALUE = {"maltego.Device": ("device", "Device"), "maltego.Phrase": ("text", "Text"), "maltego.DNSName": ("fqdn", "DNS Name")}
R1, R2, GYRO, ECHO, NET, CHART, PILOT, PLAN, UPDATE, FALSE, NAME = "r1", "r2", "gyro", "echo", "net", "chart", "pilot", "plan", "update", "false", "name"
NODES = {                                   # key: type, value, x, y. All from report 1
    R1: ("maltego.Device", "GNSS receiver 1, 192.0.2.11", 100, 100), R2: ("maltego.Device", "GNSS receiver 2, 192.0.2.12", 360, 100),
    GYRO: ("maltego.Device", "Gyrocompass, 192.0.2.21", 620, 100), ECHO: ("maltego.Device", "Echo sounder, 192.0.2.23", 880, 100),
    NAME: ("maltego.Phrase", "Position, GP0001", 100, 300), CHART: ("maltego.Device", "Chart system, 192.0.2.31", 360, 480),
    PILOT: ("maltego.Device", "Autopilot", 360, 660), PLAN: ("maltego.Device", "Planning computer, 192.0.2.50", 700, 480),
    UPDATE: ("maltego.DNSName", "updates.harrowmere.example", 700, 660)}
LINKS = [(R1, NAME, "sends"), (NAME, CHART, "position"), (R2, CHART, "comparison"), (CHART, PILOT, "track"), (PLAN, CHART, "route"), (UPDATE, PLAN, "chart updates")]
FOUND = {FALSE: ("maltego.DNSName", "chart-notices.example", 960, 660)}                                      # the packets add these. Only their links are red
FOUND_LINKS = [(PLAN, NAME, "also sends, from 04:00:00"), (FALSE, PLAN, "every 5 minutes, by satellite")]


def write(path: Path, nodes: dict, links: list) -> None:
    ids = {k: f"n{i}" for i, k in enumerate(nodes)}
    rows = []
    for k, (kind, value, x, y) in nodes.items():
        name, title = VALUE[kind]
        rows.append(f'<node id="{ids[k]}"><data key="d0"><mtg:MaltegoEntity id="{g._id(f"harrowmere|{k}")}" type="{kind}"><mtg:Properties>{g._prop(name, title, value)}</mtg:Properties></mtg:MaltegoEntity></data>'
                    f'<data key="d1"><mtg:EntityRenderer><mtg:Position x="{x:.1f}" y="{y:.1f}"/></mtg:EntityRenderer></data></node>')
    rows += [g._link_xml(f"e{i}", ids[a], ids[b], label, (a, b, label) in FOUND_LINKS, g.link_id(a, b, label)) for i, (a, b, label) in enumerate(links)]
    head, _, _ = g.graphml([]).partition('<graph edgedefault="directed" id="G">\n')
    g._write_zip(path, {"version.properties": g._VERSION, "Graphs/Graph1.graphml": head + '<graph edgedefault="directed" id="G">\n' + "\n".join(rows) + "\n</graph>\n</graphml>\n", "Graphs/Graph1.properties": g._GRAPH})


if __name__ == "__main__":
    write(HERE / "graphs/harrowmere shipping (training).mtgx", NODES, LINKS)
    write(HERE / "graphs/harrowmere shipping, result of the packets.mtgx", NODES | FOUND, LINKS + FOUND_LINKS)

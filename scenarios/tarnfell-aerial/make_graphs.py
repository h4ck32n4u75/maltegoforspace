"""The start graph of the drone exercise, and the same graph with the results of the packets. Nothing here is real."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import graphfile as g      # noqa: E402

VALUE = {"maltego.Device": ("device", "Device"), "maltego.Phrase": ("text", "Text")}
SKY, LAPTOP, NAME, GATE, RADIO, DRONE, WIFI, SENSOR, UNKNOWN = "sky", "laptop", "name", "gateway", "radio", "drone", "wifi", "sensor", "unknown"
NODES = {                                   # key: type, value, x, y. All from report 1
    LAPTOP: ("maltego.Device", "Control laptop, 192.0.2.10", 100, 100), NAME: ("maltego.Phrase", "System ID 255", 400, 100),
    DRONE: ("maltego.Device", "Drone, system ID 1", 700, 100), SKY: ("maltego.Phrase", "Navigation satellites", 1000, 100),
    WIFI: ("maltego.Device", "Access point, 192.0.2.1", 100, 340), GATE: ("maltego.Device", "Radio gateway, 192.0.2.20", 400, 580),
    RADIO: ("maltego.Phrase", "Telemetry radio, 868 MHz", 700, 580), SENSOR: ("maltego.Device", "Wireless sensor, 192.0.2.30", 100, 580)}
LINKS = [(LAPTOP, NAME, "uses"), (NAME, DRONE, "obeyed by"), (LAPTOP, WIFI, "Wi-Fi"), (WIFI, GATE, "cable"), (GATE, RADIO, "sends"), (RADIO, DRONE, "messages"), (SKY, DRONE, "position"), (SENSOR, WIFI, "cable")]
FOUND = {UNKNOWN: ("maltego.Device", "Unknown device, 192.0.2.77", 400, 340)}                    # the packets add this, in the empty place. Only its links are red
FOUND_LINKS = [(UNKNOWN, WIFI, "joined, 09:31:40"), (UNKNOWN, NAME, "MAV_GCS_SYSID = 99, as system ID 255" + "\u00a0" * 8)]      # the hard spaces keep the text off its own line


def write(path: Path, nodes: dict, links: list) -> None:
    ids = {k: f"n{i}" for i, k in enumerate(nodes)}
    rows = []
    for k, (kind, value, x, y) in nodes.items():
        name, title = VALUE[kind]
        rows.append(f'<node id="{ids[k]}"><data key="d0"><mtg:MaltegoEntity id="{g._id(f"tarnfell|{k}")}" type="{kind}"><mtg:Properties>{g._prop(name, title, value)}</mtg:Properties></mtg:MaltegoEntity></data>'
                    f'<data key="d1"><mtg:EntityRenderer><mtg:Position x="{x:.1f}" y="{y:.1f}"/></mtg:EntityRenderer></data></node>')
    rows += [g._link_xml(f"e{i}", ids[a], ids[b], label, (a, b, label) in FOUND_LINKS, g.link_id(a, b, label)) for i, (a, b, label) in enumerate(links)]
    head, _, _ = g.graphml([]).partition('<graph edgedefault="directed" id="G">\n')
    g._write_zip(path, {"version.properties": g._VERSION, "Graphs/Graph1.graphml": head + '<graph edgedefault="directed" id="G">\n' + "\n".join(rows) + "\n</graph>\n</graphml>\n", "Graphs/Graph1.properties": g._GRAPH})


if __name__ == "__main__":
    write(HERE / "graphs/tarnfell aerial (training).mtgx", NODES, LINKS)
    write(HERE / "graphs/tarnfell aerial, result of the packets.mtgx", NODES | FOUND, LINKS + FOUND_LINKS)

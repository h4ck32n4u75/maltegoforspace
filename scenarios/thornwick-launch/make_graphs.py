"""The three graphs of Thornwick Launch, a hypothetical company for training. Nothing here is real.

    make_graphs.py [OUTPUT-FOLDER]

The start graph and the graph with the result of the packets have standard icons of Maltego. The finished chain comes from scenarios.yaml.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, graphfile as g      # noqa: E402

STEM = "thornwick launch"
VALUE = {"maltego.Device": ("device", "Device"), "maltego.Phrase": ("text", "Text")}
# key: type, value, x, y, more fields
START = {
    'rocket': ('maltego.Device', 'Rocket THORNWICK LARK', 100, 100, {}),
    'receiver': ('maltego.Device', 'Telemetry receiver, 192.0.2.10', 450, 100, {}),
    'display': ('maltego.Device', 'Range display server, 192.0.2.20', 850, 100, {}),
    'recorder': ('maltego.Device', 'Packet recorder, 192.0.2.30', 100, 340, {}),
    'clock': ('maltego.Device', 'GPS clock A', 450, 340, {}),
    'wall': ('maltego.Device', 'Countdown clock', 450, 580, {}),
    'time': ('maltego.Device', 'Time server, 192.0.2.5', 850, 580, {}),
    'gateway': ('maltego.Device', 'Maintenance gateway, 198.51.100.60', 1200, 580, {}),
}
FOUND = {
    'setting': ('maltego.Phrase', 'Time source: manual, +2.5 s', 1200, 340, {}),
}
# from, to, label. RED: what the packets show
LINKS = [
    ('rocket', 'receiver', 'radio'),
    ('receiver', 'display', 'telemetry'),
    ('clock', 'receiver', 'time, by cable'),
    ('clock', 'recorder', 'time, by cable'),
    ('clock', 'wall', 'time, by cable'),
    ('time', 'display', 'time'),
    ('gateway', 'time', 'maintenance'),
]
RED = [
    ('gateway', 'setting', 'changed, 09:41:20'),
    ('setting', 'display', 'false time, 09:56:33'),
]


def icon(nid: str, key: str, row: tuple) -> str:
    kind, value, x, y, more = row
    name, title = VALUE[kind]
    fields = g._prop(name, title, value) + "".join(g._prop(t.lower().replace(" ", "_").replace("-", "_"), t, v) for t, v in more.items())
    return (f'<node id="{nid}"><data key="d0"><mtg:MaltegoEntity id="{g._id(f"{STEM}|{key}")}" type="{kind}"><mtg:Properties>{fields}</mtg:Properties></mtg:MaltegoEntity></data>'
            f'<data key="d1"><mtg:EntityRenderer><mtg:Position x="{x:.1f}" y="{y:.1f}"/></mtg:EntityRenderer></data></node>')


def picture(path: Path, nodes: dict, links: list, red: list) -> None:
    ids = {k: f"n{n}" for n, k in enumerate(nodes)}
    rows = [icon(ids[k], k, r) for k, r in nodes.items()]
    rows += [g._link_xml(f"e{n}", ids[a], ids[b], label, (a, b, label) in red, g.link_id(f"{STEM}|{a}", f"{STEM}|{b}", label)) for n, (a, b, label) in enumerate(links + red)]
    graph = '<graph edgedefault="directed" id="G">\n'
    g._write_zip(path, {"version.properties": g._VERSION, "Graphs/Graph1.graphml": g.graphml([]).partition(graph)[0] + graph + "\n".join(rows) + "\n</graph>\n</graphml>\n", "Graphs/Graph1.properties": g._GRAPH})


def graphs(out: Path) -> None:
    picture(out / f"{STEM} (training).mtgx", START, LINKS, [])
    picture(out / f"{STEM}, result of the packets.mtgx", START | FOUND, LINKS, RED)
    c = ch.must_be_good(ch.read_file(HERE / "scenarios.yaml")[0])
    g.arrange(c.nodes)
    g.write_graph(out / f"{STEM}, finished chain.mtgx", c.nodes)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "graphs"
    out.mkdir(parents=True, exist_ok=True)
    graphs(out)

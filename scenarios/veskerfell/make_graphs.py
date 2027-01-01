"""The three graphs of Veskerfell Deep Space, a hypothetical company for training. Nothing here is real.

    make_graphs.py [OUTPUT-FOLDER]

The start graph and the graph with the result of the packets have standard icons of Maltego. The finished chain comes from scenarios.yaml.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, graphfile as g      # noqa: E402

STEM = "veskerfell"
VALUE = {"maltego.Device": ("device", "Device"), "maltego.Phrase": ("text", "Text")}
# key: type, value, x, y, more fields
START = {
    'file': ('maltego.Phrase', 'File 4417', 100, 340, {}),
    'probe': ('maltego.Device', 'Probe, node 30', 100, 100, {'Distance': '868 million km'}),
    'radio': ('maltego.Phrase', 'Radio link', 400, 100, {'One-way light time': '48 min 14 s'}),
    'station': ('maltego.Device', 'Ground station', 700, 100, {}),
    'node': ('maltego.Device', 'Station node, node 20, 192.0.2.20', 700, 340, {}),
    'control': ('maltego.Device', 'Mission control, node 10, 192.0.2.10', 1050, 340, {}),
    'partner': ('maltego.Phrase', 'Partner test network, 198.51.100.0/24', 700, 580, {}),
}
FOUND = {
    'unknown': ('maltego.Device', 'Unknown computer, 198.51.100.77', 1000, 580, {}),
}
# from, to, label. RED: what the packets show
LINKS = [
    ('file', 'probe', 'held on'),
    ('probe', 'radio', 'X-band'),
    ('radio', 'station', 'X-band'),
    ('station', 'node', 'contains'),
    ('node', 'control', 'bundles'),
    ('partner', 'node', 'connected'),
]
RED = [
    ('unknown', 'partner', 'address in this network'),
    ('partner', 'node', 'as node 10, 08:04:52'),
    ('node', 'probe', 'Finished, 08:05:10'),
    ('probe', 'file', 'closed and deleted'),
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

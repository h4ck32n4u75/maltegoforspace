"""The three graphs of Ostlemere Orbital, a hypothetical company for training. Nothing here is real.

    make_graphs.py [OUTPUT-FOLDER]

The start graph and the graph with the result of the packets have standard icons of Maltego. The finished chain comes from scenarios.yaml.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, graphfile as g      # noqa: E402

STEM = "ostlemere orbital"
VALUE = {"maltego.Device": ("device", "Device"), "maltego.Phrase": ("text", "Text")}
# key: type, value, x, y, more fields
START = {
    'build': ('maltego.Device', 'Build server, 192.0.2.21', 100, 100, {}),
    'transfer': ('maltego.Device', 'Transfer server, 192.0.2.30', 450, 100, {}),
    'front': ('maltego.Device', 'Command front end, 192.0.2.40', 800, 100, {}),
    'station': ('maltego.Device', 'Ground station', 800, 340, {}),
    'satellite': ('maltego.Device', 'Satellite OSTLEMERE WREN', 800, 580, {}),
    'b': ('maltego.Phrase', 'Storage B, 4.2.0', 450, 580, {}),
    'a': ('maltego.Phrase', 'Storage A, 4.1.3, runs', 1150, 580, {}),
    'record': ('maltego.Phrase', 'Release record, 32b5...395b', 100, 340, {}),
}
FOUND = {
    'file': ('maltego.Phrase', 'Second file 4.2.0, 476e...c9ff', 450, 340, {}),
    'computer': ('maltego.Device', 'Computer, 192.0.2.88', 100, 580, {}),
}
# from, to, label. RED: what the packets show
LINKS = [
    ('build', 'transfer', 'stores the update'),
    ('transfer', 'front', 'sends'),
    ('front', 'station', 'encrypted'),
    ('station', 'satellite', 'radio'),
    ('satellite', 'a', 'has'),
    ('satellite', 'b', 'has'),
    ('build', 'record', 'SHA-256, signed'),
]
RED = [
    ('computer', 'file', 'stored, 02:14:31'),
    ('file', 'transfer', 'replaced the first'),
    ('file', 'b', 'sent, 2026-12-16'),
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

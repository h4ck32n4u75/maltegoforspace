"""The three graphs of Hexwarrin Imaging, a hypothetical company for training. Nothing here is real.

    make_graphs.py [OUTPUT-FOLDER]

The start graph and the graph with the result of the packets have standard icons of Maltego. The finished chain comes from scenarios.yaml.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, entities, graphfile as g      # noqa: E402

STEM = "hexwarrin"
SAT = "meteorstorm.Satellite"
ORBIT = {'HEXWARRIN-2': ('90011', 0), 'OBJECT 90012': ('90012', 2)}      # number, first line of the pair in report 2
VALUE = {"maltego.Device": ("device", "Device"), "maltego.Phrase": ("text", "Text")}
# key: type, value, x, y, more fields
START = {
    'supplier': ('maltego.Phrase', 'Supplier, Marrenfold Conjunction Data, 203.0.113.25', 100, 100, {}),
    'web': ('maltego.Device', 'Web server, 192.0.2.41', 400, 100, {}),
    'intake': ('maltego.Device', 'Warning intake, 192.0.2.40', 700, 100, {}),
    'plan': ('maltego.Device', 'Planning software, 192.0.2.30', 1000, 100, {}),
    'station': ('maltego.Device', 'Ground station, 192.0.2.20', 1000, 340, {}),
    'sat': ('meteorstorm.Satellite', 'HEXWARRIN-2', 1300, 340, {'report_time': '2026-12-29 02:44'}),
    'object': ('meteorstorm.Satellite', 'OBJECT 90012', 1300, 580, {'report_time': '2026-12-29 02:44'}),
    'landsat': ('meteorstorm.Satellite', 'LANDSAT 8', 100, 580, {'id': '39084'}),
}
FOUND = {
    'unknown': ('maltego.Device', 'Unknown sender, 198.51.100.140', 100, 340, {}),
    'thruster': ('maltego.Phrase', 'Thruster of HEXWARRIN-2', 1600, 340, {}),
    'storm': ('maltego.Phrase', 'Geomagnetic storm, G2', 1600, 580, {}),
}
# from, to, label. RED: what the packets show
LINKS = [
    ('supplier', 'web', 'warnings'),
    ('web', 'intake', 'passes on'),
    ('intake', 'plan', 'correct key'),
    ('plan', 'station', 'commands'),
    ('station', 'sat', 'radio link'),
    ('object', 'sat', 'named in the warning'),
]
MORE = [
    ('sat', 'thruster', 'has'),
]
RED = [
    ('unknown', 'web', 'one warning, 22:40:07'),
    ('web', 'intake', 'false warning'),
    ('intake', 'plan', 'key correct'),
    ('plan', 'thruster', 'burn, 23:50:00'),
]


def orbit(name: str) -> str:
    """The two lines of this satellite, from report 2."""
    lines = [x for x in (HERE / "sources/2-incident.md").read_text(encoding="utf-8").splitlines() if re.match(r"[12] 9001\d", x)]
    k = ORBIT[name][1]
    return "\\n".join(lines[k:k + 2])           # one line in the field, as the program reads it


def icon(nid: str, key: str, row: tuple) -> str:
    kind, value, x, y, more = row
    if kind == SAT:
        s = entities.specs()[kind]
        v = {s.value.name: value} | {f.name: "0" if f.kind is int else "0.0" for f in s.all_fields if f.kind in (int, float)} | {"days": "2", "min_elevation": "10"} | more
        if value in ORBIT:
            v |= {"id": ORBIT[value][0], "elements": orbit(value)}
        fields = "".join(g._prop(f.name, f.title, v.get(f.name, ""), entities._XML_KIND[f.kind]) for f in s.all_fields)
    else:
        name, title = VALUE[kind]
        fields = g._prop(name, title, value) + "".join(g._prop(t.lower().replace(" ", "_").replace("-", "_"), t, v) for t, v in more.items())
    return (f'<node id="{nid}"><data key="d0"><mtg:MaltegoEntity id="{g._id(f"{STEM}|{key}")}" type="{kind}"><mtg:Properties>{fields}</mtg:Properties></mtg:MaltegoEntity></data>'
            f'<data key="d1"><mtg:EntityRenderer><mtg:Position x="{x:.1f}" y="{y:.1f}"/></mtg:EntityRenderer></data></node>')


def picture(path: Path, nodes: dict, links: list, red: list) -> None:
    ids = {k: f"n{n}" for n, k in enumerate(nodes)}
    rows = [icon(ids[k], k, r) for k, r in nodes.items()]
    rows += [g._link_xml(f"e{n}", ids[a], ids[b], label, (a, b, label) in red, g.link_id(f"{STEM}|{a}", f"{STEM}|{b}", label)) for n, (a, b, label) in enumerate(links + red)]
    graph = '<graph edgedefault="directed" id="G">\n'
    g._write_zip(path, {"version.properties": g._VERSION, "Graphs/Graph1.graphml": g.graphml([]).partition(graph)[0] + graph + "\n".join(rows) + "\n</graph>\n</graphml>\n", "Graphs/Graph1.properties": g._GRAPH,
                        **g._definitions({SAT})})


def graphs(out: Path) -> None:
    picture(out / f"{STEM} (training).mtgx", START, LINKS, [])
    picture(out / f"{STEM}, result of the packets.mtgx", START | FOUND, LINKS + MORE, RED)
    c = ch.must_be_good(ch.read_file(HERE / "scenarios.yaml")[0])
    g.arrange(c.nodes)
    g.write_graph(out / f"{STEM}, finished chain.mtgx", c.nodes)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "graphs"
    out.mkdir(parents=True, exist_ok=True)
    graphs(out)

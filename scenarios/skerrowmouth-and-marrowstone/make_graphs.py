"""The start graph and the two chains of two hypothetical companies for training. Nothing here is real.

    make_graphs.py [OUTPUT-FOLDER]

A start graph has standard icons of Maltego. Each company has its own chain, from scenarios.yaml. No line goes from one chain to another.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, graphfile as g      # noqa: E402

VALUE = {"Device": ("device", "Device"), "Phrase": ("text", "Text")}
CHAINS = {'Skerrowmouth Harbor incident (training)': 'skerrowmouth harbor', 'Marrowstone Teleport incident (training)': 'marrowstone teleport'}
# file: icons (key, type, value, x, y, more fields), links (from, to, label)
STARTS = {
    'skerrowmouth and marrowstone, start.mtgx': ([
        ('office', 'Device', 'Harbor office', 100, 100, {}),
        ('tide', 'Phrase', 'Tide data', 350, 100, {}),
        ('net', 'Device', 'Maintenance network', 100, 300, {}),
        ('page', 'Phrase', 'Settings page', 350, 300, {}),
        ('echo', 'Device', 'Echo sounder', 350, 500, {}),
        ('display', 'Device', 'Display on the bridge', 100, 500, {}),
        ('traffic', 'Phrase', 'Internet traffic for the port', 1100, 100, {}),
        ('pack', 'Device', 'Packing machine', 1100, 300, {}),
        ('table', 'Phrase', 'Address table', 1350, 300, {}),
        ('satellite', 'Device', 'Satellite', 1100, 500, {}),
        ('terminal', 'Device', 'Terminal of the port office', 1350, 500, {}),
    ], [
        ('office', 'tide', 'sends each hour'),
        ('net', 'page', 'only at the berth'),
        ('page', 'echo', 'stores the offset'),
        ('echo', 'display', 'depth and offset, each second'),
        ('traffic', 'pack', 'comes in'),
        ('pack', 'table', 'asks: which terminal?'),
        ('pack', 'satellite', 'transport stream'),
        ('satellite', 'terminal', 'down to the port'),
        ('table', 'terminal', 'PID 0x0100'),
    ]),
}


def start(path: Path, icons: list, links: list) -> None:
    ids, rows = {r[0]: f"o{n}" for n, r in enumerate(icons)}, []
    for k, kind, value, x, y, more in icons:
        fields = g._prop(*VALUE[kind], value) + "".join(g._prop(a.lower().replace(" ", "_").replace(":", ""), a, b) for a, b in more.items())
        rows.append(f'<node id="{ids[k]}"><data key="d0"><mtg:MaltegoEntity id="{g._id(f"{path.stem}|{k}")}" type="maltego.{kind}"><mtg:Properties>{fields}</mtg:Properties></mtg:MaltegoEntity></data>'
                    f'<data key="d1"><mtg:EntityRenderer><mtg:Position x="{x:.1f}" y="{y:.1f}"/></mtg:EntityRenderer></data></node>')
    rows += [g._link_xml(f"e{n}", ids[a], ids[b], label, True, g.link_id(f"{path.stem}|{a}", f"{path.stem}|{b}", label)).replace(g.ANALYTIC_LINK, g.STRUCTURE_LINK) for n, (a, b, label) in enumerate(links)]
    g._write_zip(path, {"version.properties": g._VERSION, "Graphs/Graph1.graphml": g.graphml([]).replace("\n</graph>", "\n".join(rows) + "\n</graph>", 1), "Graphs/Graph1.properties": g._GRAPH})


def graphs(out: Path) -> None:
    for name, (icons, links) in STARTS.items():
        start(out / name, icons, links)
    for c in ch.read_file(HERE / "scenarios.yaml"):
        ch.must_be_good(c)
        g.arrange(c.nodes)
        g.write_graph(out / f"{CHAINS[c.name]}, chain.mtgx", c.nodes)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "graphs"
    out.mkdir(parents=True, exist_ok=True)
    graphs(out)

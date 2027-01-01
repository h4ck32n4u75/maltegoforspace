"""The start graphs and the five chains of five hypothetical companies for training. Nothing here is real.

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
CHAINS = {'Hollinsclough Relay incident (training)': 'hollinsclough', 'Tolverne Subsea incident (training)': 'tolverne', 'Larkmoss Weather Flight incident (training)': 'larkmoss', 'Vantrell Orbit incident (training)': 'vantrell', 'Perrimund Deep Space incident (training)': 'perrimund'}
# file: icons (key, type, value, x, y, more fields), links (from, to, label)
STARTS = {
    'hollinsclough, start.mtgx': ([
        ('a', 'Device', 'Antenna', 100, 100, {}),
        ('c', 'Device', 'Antenna controller', 400, 100, {}),
        ('o', 'Phrase', 'Stored offset', 700, 100, {}),
        ('s', 'Device', 'Satellite', 100, 350, {}),
        ('w', 'Device', 'Station computer', 400, 350, {}),
    ], [
        ('c', 'a', 'turns'),
        ('o', 'c', 'corrects the direction'),
        ('a', 's', 'follows in the pass'),
        ('w', 'c', 'writes the settings each day'),
    ]),
    'tolverne, start.mtgx': ([
        ('s', 'Device', 'Sensor 4', 100, 100, {}),
        ('c', 'Device', 'Cable', 350, 100, {}),
        ('g', 'Device', 'Gateway', 600, 100, {}),
        ('m', 'Device', 'Message server', 850, 100, {}),
        ('h', 'Phrase', 'Harbor', 1100, 100, {}),
    ], [
        ('s', 'c', 'height of the waves'),
        ('c', 'g', 'to land'),
        ('g', 'm', 'messages'),
        ('m', 'h', 'display and warning'),
    ]),
    'larkmoss, start.mtgx': ([
        ('a', 'Device', 'Aircraft', 100, 100, {}),
        ('p', 'Device', 'Autopilot', 100, 350, {}),
        ('l', 'Phrase', 'Control link', 400, 100, {}),
        ('c', 'Device', 'Control station', 700, 100, {}),
    ], [
        ('a', 'p', 'is flown by'),
        ('c', 'l', 'one heartbeat each second'),
        ('l', 'a', 'radio, one channel'),
    ]),
    'vantrell, start.mtgx': ([
        ('s', 'Device', 'Satellite', 100, 100, {}),
        ('b', 'Device', 'Battery', 400, 100, {}),
        ('h', 'Device', 'Heater', 700, 100, {}),
        ('t', 'Phrase', 'Stored heater threshold', 700, 350, {}),
        ('c', 'Device', 'Control center', 100, 350, {}),
    ], [
        ('s', 'b', 'has'),
        ('h', 'b', 'warms'),
        ('t', 'h', 'switches on below this value'),
        ('c', 's', 'commands'),
    ]),
    'perrimund, start.mtgx': ([
        ('p', 'Device', 'Probe', 100, 100, {}),
        ('a', 'Device', 'Large antenna', 400, 100, {}),
        ('c', 'Phrase', 'Command', 700, 100, {}),
        ('g', 'Phrase', 'Planning program', 700, 350, {}),
    ], [
        ('a', 'p', '399 million kilometres'),
        ('c', 'a', 'is sent'),
        ('g', 'a', 'when to listen'),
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

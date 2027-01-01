"""The start graph and the four chains of four hypothetical companies for training. Nothing here is real.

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
CHAINS = {'Fallowbeck Lines incident (training)': 'fallowbeck', 'Orrismere Air Survey incident (training)': 'orrismere', 'Selkmoor Ground Services incident (training)': 'selkmoor', 'Penhallam Orbital incident (training)': 'penhallam'}
# file: icons (key, type, value, x, y, more fields), links (from, to, label)
STARTS = {
    'false time, start.mtgx': ([
        ('s1', 'Device', 'Receiver of the ship', 100, 100, {'Position after 11:20:05': "48°08.0000' N 029°40.0000' W"}),
        ('s2', 'Device', 'Chart display', 400, 100, {}),
        ('s3', 'Device', 'Voyage recorder, own quartz clock', 700, 100, {}),
        ('a1', 'Device', 'Receiver of the aircraft', 100, 400, {'Position after 11:20:05': "48°08.0000' N 029°40.0000' W"}),
        ('a2', 'Device', 'Master clock', 400, 400, {}),
        ('a3', 'Device', 'Camera', 700, 300, {}),
        ('a4', 'Device', 'Laser', 700, 400, {}),
        ('a5', 'Device', 'Navigation computer', 700, 500, {}),
        ('g1', 'Device', 'Receiver of the ground station', 100, 700, {'Position after 11:20:05': "48°08.0000' N 029°40.0000' W"}),
        ('g2', 'Device', 'Time server', 400, 700, {}),
        ('g3', 'Device', 'Computers of the station', 700, 700, {}),
        ('m1', 'Device', 'Receiver of mission control', 100, 1000, {'Position after 11:20:05': "48°08.0000' N 029°40.0000' W"}),
        ('m2', 'Device', 'Recorder of the telemetry', 400, 1000, {}),
        ('m3', 'Device', 'Satellite', 700, 900, {}),
        ('m4', 'Device', 'Clock on board', 700, 1100, {'Last correction': '2026-12-08'}),
    ], [
        ('s1', 's2', 'time and position'),
        ('s1', 's3', 'is recorded'),
        ('a1', 'a2', 'sets'),
        ('a2', 'a3', 'time'),
        ('a2', 'a4', 'time'),
        ('a2', 'a5', 'time and position'),
        ('g1', 'g2', 'sets'),
        ('g2', 'g3', 'time'),
        ('m1', 'm2', 'sets'),
        ('m3', 'm2', 'telemetry'),
        ('m4', 'm3', 'time on board'),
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

"""The start graph and the finished model of Ellerwick Air Navigation, a hypothetical company for training, from scenarios.yaml. Nothing here is real.

    make_graphs.py [OUTPUT-FOLDER]

The start graph has only 3 elements. Each one keeps its fields, also the names of parents that are not in the picture. It also has one Satellite entity.
REPORT is the date of the story. The list of NOAA has about the last week only.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, entities, graphfile as g      # noqa: E402

PLACE = {"ADS-B station": (200, 100), "Radar": (600, 100), "Controller display": (400, 400)}
REPORT, STAND_IN = "2026-12-29 21:14", "NAVIGATION SATELLITE, STAND-IN"


def satellite(x: float, y: float) -> str:
    """The name and the report time only: it does not stand for a certain satellite, so the number and the observer are 0. An empty number field gives an error in the kit."""
    s = entities.specs()["meteorstorm.Satellite"]
    v = {s.value.name: STAND_IN, "report_time": REPORT} | {f.name: "0" if f.kind is int else "0.0" for f in s.all_fields if f.kind in (int, float)}
    fields = "".join(g._prop(f.name, f.title, v.get(f.name, ""), entities._XML_KIND[f.kind]) for f in s.all_fields)
    return (f'<node id="o0"><data key="d0"><mtg:MaltegoEntity id="{g._id("ellerwick|" + STAND_IN)}" type="{s.type_id}"><mtg:Properties>{fields}</mtg:Properties></mtg:MaltegoEntity></data>'
            f'<data key="d1"><mtg:EntityRenderer><mtg:Position x="{x:.1f}" y="{y:.1f}"/></mtg:EntityRenderer></data></node>')


def graphs(out: Path) -> None:
    c = ch.must_be_good(ch.read_file(HERE / "scenarios.yaml")[0])
    g.arrange(c.nodes)
    g.write_graph(out / "ellerwick air, result.mtgx", c.nodes)
    have = {n.short_name: n for n in c.nodes}
    for k, (x, y) in PLACE.items():
        have[k].x, have[k].y = x, y
    part = [have[k] for k in PLACE]
    picture = g.graphml(part, part=True).replace("\n</graph>", "\n" + satellite(1000, 100) + "\n</graph>")
    g._write_zip(out / "ellerwick air, start.mtgx", {"version.properties": g._VERSION, "Graphs/Graph1.graphml": picture, "Graphs/Graph1.properties": g._GRAPH,
                        **g._definitions({n.eten.element.type_id for n in part} | {"meteorstorm.Satellite"})})


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "graphs"
    out.mkdir(parents=True, exist_ok=True)
    graphs(out)

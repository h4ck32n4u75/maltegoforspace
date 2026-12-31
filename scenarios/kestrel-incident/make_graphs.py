"""The start graph of the exercise about the incident of Kestrel Orbital, made from scenarios.yaml. Nothing here is real."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, graphfile as g      # noqa: E402

PLACE = {"PCE:TE:Terrestrial:00": (700, 100), "SEG:GR:Ground:00": (700, 340), "SVC:CP:Control Plane:00": (400, 580), "SVC:CP:Control Plane:01": (1000, 580),
         "AST:HW:Hardware:00": (400, 820), "AST:HW:Hardware:01": (850, 820), "AST:DA:Data:00": (1150, 820)}


def graphs(out: Path) -> None:
    have = {n.key: n for n in ch.read_file(HERE / "scenarios.yaml")[0].nodes}
    for k, (x, y) in PLACE.items():
        have[k].x, have[k].y = x, y
    part = [have[k] for k in PLACE]
    g._write_zip(out / "kestrel orbital incident, start.mtgx", {"version.properties": g._VERSION, "Graphs/Graph1.graphml": g.graphml(part, part=True), "Graphs/Graph1.properties": g._GRAPH,
                        **g._definitions({n.eten.element.type_id for n in part})})


if __name__ == "__main__":
    (HERE / "graphs").mkdir(exist_ok=True)
    graphs(HERE / "graphs")

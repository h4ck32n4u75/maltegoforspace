"""The start graph and the finished model of Brackenholm Shipping, a hypothetical company for training, from scenarios.yaml. Nothing here is real.

    make_graphs.py [OUTPUT-FOLDER]

The start graph has only 8 elements. Each one keeps its fields, also the names of parents that are not in the picture.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, graphfile as g      # noqa: E402

PLACE = {"Positioning": (400, 100), "Steering control": (800, 100), "Lookout by instruments": (1200, 100), "Receiver 1": (200, 380),
         "Receiver 2": (400, 380), "Electronic chart system": (700, 380), "Echo sounder": (1100, 380), "Radar": (1300, 380)}


def graphs(out: Path) -> None:
    c = ch.must_be_good(ch.read_file(HERE / "scenarios.yaml")[0])
    g.arrange(c.nodes)
    g.write_graph(out / "brackenholm shipping, result.mtgx", c.nodes)
    have = {n.short_name: n for n in c.nodes}
    for k, (x, y) in PLACE.items():
        have[k].x, have[k].y = x, y
    part = [have[k] for k in PLACE]
    g._write_zip(out / "brackenholm shipping, start.mtgx", {"version.properties": g._VERSION, "Graphs/Graph1.graphml": g.graphml(part, part=True), "Graphs/Graph1.properties": g._GRAPH,
                        **g._definitions({n.eten.element.type_id for n in part})})


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "graphs"
    out.mkdir(parents=True, exist_ok=True)
    graphs(out)

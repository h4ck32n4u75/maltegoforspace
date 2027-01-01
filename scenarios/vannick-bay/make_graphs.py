"""The start graph and the finished model of Vannick Bay Vessel Traffic, a hypothetical company for training, from scenarios.yaml. Nothing here is real.

    make_graphs.py [OUTPUT-FOLDER]

The start graph has only 4 elements. Each one keeps its fields, also the names of parents that are not in the picture.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, graphfile as g      # noqa: E402

PLACE = {"Receiver VB1": (100, 100), "Receiver VB2": (100, 300), "Feed gateway": (100, 500), "Traffic display": (600, 300)}


def graphs(out: Path) -> None:
    c = ch.must_be_good(ch.read_file(HERE / "scenarios.yaml")[0])
    g.arrange(c.nodes)
    g.write_graph(out / "vannick bay, result.mtgx", c.nodes)
    have = {n.short_name: n for n in c.nodes}
    for k, (x, y) in PLACE.items():
        have[k].x, have[k].y = x, y
    part = [have[k] for k in PLACE]
    g._write_zip(out / "vannick bay, start.mtgx", {"version.properties": g._VERSION, "Graphs/Graph1.graphml": g.graphml(part, part=True), "Graphs/Graph1.properties": g._GRAPH,
                        **g._definitions({n.eten.element.type_id for n in part})})


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "graphs"
    out.mkdir(parents=True, exist_ok=True)
    graphs(out)

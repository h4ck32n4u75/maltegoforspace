"""The start graph and the finished model of Corrievale Drone Inspection, a hypothetical company for training, from scenarios.yaml. Nothing here is real.

    make_graphs.py [OUTPUT-FOLDER]

The finished model has a threat and no attack path.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, graphfile as g      # noqa: E402

def rows(nodes) -> None:
    """One line of icons for each layer."""
    for layer, y in {"PCE": 100, "SEG": 340, "SVC": 580, "AST": 820}.items():
        line = [n for n in nodes if n.eten.layer == layer]
        for k, n in enumerate(line):
            n.x, n.y = 850 + 260 * (k - (len(line) - 1) / 2), y


def write(path: Path, nodes, extra: str = "", types=frozenset()) -> None:
    """extra: icons that are no METEORSTORM element."""
    picture = g.graphml(nodes, part=True)
    if extra:
        picture = picture.replace("\n</graph>", "\n" + extra + "\n</graph>")
    g._write_zip(path, {"version.properties": g._VERSION, "Graphs/Graph1.graphml": picture, "Graphs/Graph1.properties": g._GRAPH,
                        **g._definitions({n.eten.element.type_id for n in nodes} | set(types))})


def graphs(out: Path) -> None:
    c = ch.must_be_good(ch.read_file(HERE / "scenarios.yaml")[0])
    first = [n for n in c.nodes if n.eten.layer != "AN"]
    rows(first)
    write(out / "corrievale drone inspection, start.mtgx", first)
    g.arrange(c.nodes)
    g.write_graph(out / "corrievale drone inspection, result.mtgx", c.nodes)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "graphs"
    out.mkdir(parents=True, exist_ok=True)
    graphs(out)

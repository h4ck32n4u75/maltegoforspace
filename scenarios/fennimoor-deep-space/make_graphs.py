"""The start graph and the finished model of Fennimoor Deep Space, a hypothetical company for training, from scenarios.yaml. Nothing here is real.

    make_graphs.py [OUTPUT-FOLDER]

The start graph has a chain of its own, the state before the incident.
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
    before, after = (ch.must_be_good(c) for c in ch.read_file(HERE / "scenarios.yaml"))
    rows(before.nodes)
    write(out / "fennimoor deep space, start.mtgx", before.nodes)
    g.arrange(after.nodes)
    g.write_graph(out / "fennimoor deep space, result.mtgx", after.nodes)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "graphs"
    out.mkdir(parents=True, exist_ok=True)
    graphs(out)

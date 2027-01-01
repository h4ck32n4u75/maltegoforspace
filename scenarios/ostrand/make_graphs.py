"""The start graph and the finished model of Ostrand Space, a hypothetical company for training, from scenarios.yaml. Nothing here is real.

    make_graphs.py [OUTPUT-FOLDER]

Beside the start graph stands one Satellite entity, with the time of the first restart. It is no METEORSTORM element.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, entities, graphfile as g      # noqa: E402

SAT = {"OSTRAND SATELLITE, HYPOTHETICAL": {"report_time": "2026-11-02 09:17"}}


def satellite(k: int, name: str, x: float, y: float) -> str:
    """The number and the observer are 0: it does not stand for a certain satellite, and an empty number field gives an error in the kit."""
    s = entities.specs()["meteorstorm.Satellite"]
    v = {f.name: "0" if f.kind is int else "0.0" for f in s.all_fields if f.kind in (int, float)} | {s.value.name: name} | SAT[name]
    fields = "".join(g._prop(f.name, f.title, v.get(f.name, ""), entities._XML_KIND[f.kind]) for f in s.all_fields)
    return (f'<node id="o{k}"><data key="d0"><mtg:MaltegoEntity id="{g._id("ostrand|" + name)}" type="{s.type_id}"><mtg:Properties>{fields}</mtg:Properties></mtg:MaltegoEntity></data>'
            f'<data key="d1"><mtg:EntityRenderer><mtg:Position x="{x:.1f}" y="{y:.1f}"/></mtg:EntityRenderer></data></node>')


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
    write(out / "ostrand space, start.mtgx", first, satellite(0, *SAT, 1300, 100), {"meteorstorm.Satellite"})
    g.arrange(c.nodes)
    g.write_graph(out / "ostrand space, result.mtgx", c.nodes)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "graphs"
    out.mkdir(parents=True, exist_ok=True)
    graphs(out)

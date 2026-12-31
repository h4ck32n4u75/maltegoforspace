"""The start graph and the finished model of Aldermoor Earth, a hypothetical company for training, from scenarios.yaml. Nothing here is real.

    make_graphs.py [OUTPUT-FOLDER]

There is no threat. In the finished model, the candidate is a note at the Command receiver. Two Satellite entities stand beside the chain. They are no METEORSTORM elements.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, entities, graphfile as g      # noqa: E402

SAT = {"ALDER-1": {"id": "90011", "observer_lat": "46.0", "observer_lng": "-64.0", "observer_alt": "60.0", "min_elevation": "10", "report_time": "2026-12-08 00:44:00",
                   "elements": "1 90011U 26001A   26342.50000000  .00000000  00000-0  00000-0 0    05\n2 90011  97.8000  20.0000 0001000   0.0000  40.0000 14.90000000    08"},
       "ALDER-2": {"id": "90012", "min_elevation": "10",
                   "elements": "1 90012U 26001B   26342.50000000  .00000000  00000-0  00000-0 0    06\n2 90012  97.8000  80.0000 0001000   0.0000 200.0000 14.90000000    03"}}
CANDIDATE = ("Command receiver", "CANDIDATE, NOT A CONFIRMED THREAT.\nLOCK WITH NO PLANNED CONTACT.\nALDER-1, 2026-12-08, 05:10 TO 05:14 UTC,\nPACKETS 841 TO 852.\nALDER-2, 2026-12-04, 20:58 TO 21:02 UTC,\nPACKETS 672 TO 682.\n"
             "NO COMMAND ACCEPTED.\nOPEN QUESTION: WAS IT ANOTHER OPERATOR?\nOWNER: SECURITY OPERATIONS.")


def satellite(k: int, name: str, x: float, y: float) -> str:
    """An empty number field gives an error in the kit, so the observer of ALDER-2 is 0."""
    s = entities.specs()["meteorstorm.Satellite"]
    v = {f.name: "0" if f.kind is int else "0.0" for f in s.all_fields if f.kind in (int, float)} | {s.value.name: name} | SAT[name]
    fields = "".join(g._prop(f.name, f.title, v.get(f.name, ""), entities._XML_KIND[f.kind]) for f in s.all_fields)
    return (f'<node id="o{k}"><data key="d0"><mtg:MaltegoEntity id="{g._id("aldermoor|" + name)}" type="{s.type_id}"><mtg:Properties>{fields}</mtg:Properties></mtg:MaltegoEntity></data>'
            f'<data key="d1"><mtg:EntityRenderer><mtg:Position x="{x:.1f}" y="{y:.1f}"/></mtg:EntityRenderer></data></node>')


def rows(nodes) -> None:
    """One line of icons for each layer."""
    for layer, y in {"PCE": 100, "SEG": 340, "SVC": 580, "AST": 820}.items():
        line = [n for n in nodes if n.eten.layer == layer]
        for k, n in enumerate(line):
            n.x, n.y = 850 + 260 * (k - (len(line) - 1) / 2), y


def write(path: Path, nodes, extra: str = "", types=frozenset(), note=None) -> None:
    """extra: icons that are no METEORSTORM element. note: (name on the icon, text)."""
    picture = g.graphml(nodes, part=True)
    if note:
        words = "<![CDATA[" + note[1].replace("\n", "&#10;") + "]]>"      # the form that Maltego 4.15.0 writes; plain text gives an empty note
        n = next(n for n in nodes if n.short_name == note[0])
        head, tail = picture.split(f'<mtg:MaltegoEntity id="{g._id(f"{n.chain}|{n.key}")}"')
        picture = head + f'<mtg:MaltegoEntity id="{g._id(f"{n.chain}|{n.key}")}"' + tail.replace("</mtg:Properties>", f'</mtg:Properties><mtg:Notes show="true">{words}</mtg:Notes>', 1)
    if extra:
        picture = picture.replace("\n</graph>", "\n" + extra + "\n</graph>")
    g._write_zip(path, {"version.properties": g._VERSION, "Graphs/Graph1.graphml": picture, "Graphs/Graph1.properties": g._GRAPH,
                        **g._definitions({n.eten.element.type_id for n in nodes} | set(types))})


def graphs(out: Path) -> None:
    c = ch.must_be_good(ch.read_file(HERE / "scenarios.yaml")[0])
    both = satellite(0, "ALDER-1", 1400, 100) + "\n" + satellite(1, "ALDER-2", 1660, 100)
    rows(c.nodes)
    write(out / "aldermoor earth, start.mtgx", c.nodes, both, {"meteorstorm.Satellite"})
    write(out / "aldermoor earth, result.mtgx", c.nodes, both, {"meteorstorm.Satellite"}, CANDIDATE)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "graphs"
    out.mkdir(parents=True, exist_ok=True)
    graphs(out)

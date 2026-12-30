"""The start graph and the orbit file of the exercise about passes. KESTREL-1 and the unknown object are invented. LANDSAT 8 is real.

    make_graphs.py [OUTPUT-FOLDER]

The observer longitude of KESTREL-1 is 118.0, east. This is the mistake that the exercise finds: the station is at -118.0.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, entities, graphfile as g, training as t      # noqa: E402

DOWNLINK = "AST:SI:Signal:01"
WRONG, STATION, REPORT = ("40.0", "118.0", "1200"), ("40.0", "-118.0", "1200"), "2026-12-24 23:08"


def satellite(i: int, name: str, number: int, place: tuple[str, str, str], report: str, elements: str) -> str:
    s = entities.specs()["meteorstorm.Satellite"]
    v = {s.value.name: name, "id": str(number), "observer_lat": place[0], "observer_lng": place[1], "observer_alt": place[2], "days": "2", "min_elevation": "10", "report_time": report, "elements": elements}
    fields = "".join(g._prop(f.name, f.title, v.get(f.name, ""), entities._XML_KIND[f.kind]) for f in s.all_fields)
    return (f'<node id="o{i}"><data key="d0"><mtg:MaltegoEntity id="{g._id(f"passes|{name}")}" type="{s.type_id}"><mtg:Properties>{fields}</mtg:Properties></mtg:MaltegoEntity></data>'
            f'<data key="d1"><mtg:EntityRenderer><mtg:Position x="{100 + 260 * i:.1f}" y="100.0"/></mtg:EntityRenderer></data></node>')


def graphs(out: Path) -> None:
    (own, number, orbit), (other, other_number, other_orbit) = t.SATELLITES
    rows = [satellite(0, own, number, WRONG, REPORT, orbit), satellite(1, other, other_number, STATION, REPORT, other_orbit), satellite(2, *t.REAL, STATION, "", "")]
    signal = next(n for n in ch.read_file(HERE.parent / "kestrel-platform/scenarios.yaml")[0].nodes if n.key == DOWNLINK)
    signal.x, signal.y = 880, 100
    picture = g.graphml([signal], part=True).replace("\n</graph>", "\n" + "\n".join(rows) + "\n</graph>")
    g._write_zip(out / "kestrel orbital passes, start.mtgx", {"version.properties": g._VERSION, "Graphs/Graph1.graphml": picture, "Graphs/Graph1.properties": g._GRAPH,
                        **g._definitions({signal.eten.element.type_id, "meteorstorm.Satellite"})})


def orbit_file(path: Path) -> None:
    """For Gpredict: a name, then the two lines."""
    path.write_text("KESTREL-1\n" + t.SATELLITES[0][2].strip() + "\n", encoding="ascii")


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    for d in ("graphs", "orbit data"):
        (out / d).mkdir(exist_ok=True)
    graphs(out / "graphs")
    orbit_file(out / "orbit data/kestrel-1.tle")

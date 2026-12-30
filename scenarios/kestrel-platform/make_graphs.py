"""The platform of Kestrel Orbital before the incident, and the two graphs of the first exercise. Nothing here is real.

    make_graphs.py CHAIN.json    makes scenarios.yaml from the signed chain, word for word, only the elements of report 1
    make_graphs.py               makes the two graphs from scenarios.yaml
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, graphfile as g, training as t      # noqa: E402

NAME = "Kestrel Orbital platform (training)"
GATEWAY = "AST:HW:Hardware:00"
PATH = [GATEWAY, "SVC:CP:Control Plane:00", "SEG:GR:Ground:00", "PCE:TE:Terrestrial:00", "SVC:CP:Control Plane:01", "AST:HW:Hardware:01"]
HOST, ADDRESS = f"vpn.{t.DOMAIN}", t.HOSTS[f"vpn.{t.DOMAIN}"]
JOIN = "the same device"


def platform(record: Path) -> dict:
    """The structural elements whose source is report 1. The chain file nests each one under its first parent."""
    nodes = [n for n in json.loads(record.read_text(encoding="utf-8"))["chain"]["nodes"] if n["eten"][:2] != "AN" and any(s["source"] == "S1" for s in n["sources"])]
    kids: dict[str, list] = {}
    for n in nodes:
        kids.setdefault(n["parents"][0] if n["parents"] else "", []).append(n)

    def tree(n: dict, below: tuple[str, ...]) -> dict:
        d = {"eten": n["eten"], "short_name": n["short_name"], "description": n["description"], "sources": [{"title": s["title"], "passage": s["passage"]} for s in n["sources"] if s["source"] == "S1"]}
        if n["parents"][1:]:
            d["additional_parents"] = n["parents"][1:]
        if below and n["eten"] in kids:
            d[below[0]] = [tree(k, below[1:]) for k in kids[n["eten"]]]
        return d
    return {"scenarios": [{"name": NAME, "pces": [tree(n, ("segments", "services", "assets")) for n in kids[""]]}]}


def node(i: int, kind: str, prop: tuple[str, str], value: str, x: float, y: float) -> str:
    return (f'<node id="o{i}"><data key="d0"><mtg:MaltegoEntity id="{g._id(f"platform|{value}")}" type="{kind}"><mtg:Properties>{g._prop(*prop, value)}</mtg:Properties></mtg:MaltegoEntity></data>'
            f'<data key="d1"><mtg:EntityRenderer><mtg:Position x="{x:.1f}" y="{y:.1f}"/></mtg:EntityRenderer></data></node>')


def write(path: Path, seen: list, seen_links: list, elements: list[ch.Node]) -> None:
    ids = {v: f"o{i}" for i, (_, _, v, _, _) in enumerate(seen)} | {n.key: f"n{i}" for i, n in enumerate(elements)}
    body = "\n".join([node(i, *x) for i, x in enumerate(seen)] + [g._link_xml(f"s{i}", ids[a], ids[b], label, label == JOIN, g.link_id(a, b, label)) for i, (a, b, label) in enumerate(seen_links)])
    picture = g.graphml(elements, part=True).replace("\n</graph>", f"\n{body}\n</graph>")
    g._write_zip(path, {"version.properties": g._VERSION, "Graphs/Graph1.graphml": picture, "Graphs/Graph1.properties": g._GRAPH,
                        **g._definitions({n.eten.element.type_id for n in elements})})


def graphs(out: Path) -> None:
    all_ = {n.key: n for n in ch.read_file(HERE / "scenarios.yaml")[0].nodes}
    place = dict(zip(PATH, [(1000, 340), (1000, 580), (1300, 580), (1600, 580), (1300, 820), (1000, 820)]))
    for k, (x, y) in place.items():
        all_[k].x, all_[k].y = x, y
    domain, host, address = (("maltego.Domain", ("fqdn", "Domain Name"), t.DOMAIN), ("maltego.DNSName", ("fqdn", "DNS Name"), HOST), ("maltego.IPv4Address", ("ipv4-address", "IP Address"), ADDRESS))
    ports = [f"Port {p} open: {s} (simulated)" for p, s in t.OPEN[ADDRESS]]
    seen = [(*domain, 100, 100), (*host, 100, 340), (*address, 400, 340)] + [("maltego.Phrase", ("text", "Text"), v, 400 + 300 * i, 580 - 480 * i) for i, v in enumerate(ports)]
    links = [(t.DOMAIN, HOST, "simulated"), (HOST, ADDRESS, "simulated")] + [(ADDRESS, v, "simulated") for v in ports] + [(ADDRESS, GATEWAY, JOIN)]
    write(out / "kestrel orbital platform, result.mtgx", seen, links, [all_[k] for k in PATH])
    all_[GATEWAY].x, all_[GATEWAY].y = 700, 100
    write(out / "kestrel orbital platform, start.mtgx", [(*domain, 100, 100)], [], [all_[GATEWAY]])


if __name__ == "__main__":
    if len(sys.argv) > 1:
        import yaml
        head = "# The platform of Kestrel Orbital, a hypothetical company for training. SYNTHETIC: nothing here is real.\n# Made by make_graphs.py from the signed chain, word for word: the elements of report 1, before the incident.\n\n"
        (HERE / "scenarios.yaml").write_text(head + yaml.safe_dump(platform(Path(sys.argv[1])), sort_keys=False, allow_unicode=True, width=1000), encoding="utf-8")
    graphs(HERE / "graphs")

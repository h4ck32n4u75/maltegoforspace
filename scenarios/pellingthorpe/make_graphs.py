"""The start graph and the two graphs of the chain of Pellingthorpe Marine, a hypothetical company for training, from scenarios.yaml. Nothing here is real.

    make_graphs.py [OUTPUT-FOLDER]

The start graph is the first graph that a person draws by hand: it has no METEORSTORM element.
There is no threat. In the last graph, the candidate is a note on the element Email to the ship.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, graphfile as g      # noqa: E402

# the start graph. Icon: key, type, field, value, x, y, note. Link: from, to, label
FIRST = ([('crew', 'maltego.Document', ('title', 'Title'), 'crew list', 100, 100, ''),
          ('cargo', 'maltego.Document', ('title', 'Title'), 'cargo list', 400, 100, ''),
          ('port', 'maltego.Document', ('title', 'Title'), 'port plan', 700, 100, 'HOLE IN THE MIDDLE'),
          ('site', 'maltego.Website', ('fqdn', 'Website'), 'papers.example', 400, 340, '')],
         [('crew', 'site', 'published'), ('cargo', 'site', 'published'), ('port', 'site', 'published')])
CANDIDATE = ("Email to the ship", "Excluded: an unknown adversary received\nthe open downlink and read\nthe email to the ship.\nGate: not confirmed. The hole fits\nthe downlink, no recording shows a receiver,\n"
             "and a person at the provider is not excluded.\nOpen again when: a source confirms\nwho received the signal.")


def shown(text: str) -> str:
    """The form that Maltego 4.15.0 writes. Plain text gives an empty note."""
    return '<mtg:Notes show="true"><![CDATA[' + text.replace("\n", "&#10;") + ']]></mtg:Notes>' if text else ""


def first_graph(path: Path) -> None:
    """Maltego's own icons, a note in the form of the program, and manual links with their label."""
    rows, links = FIRST
    ids = {r[0]: f"o{k}" for k, r in enumerate(rows)}
    nodes = "\n".join(f'<node id="{ids[key]}"><data key="d0"><mtg:MaltegoEntity id="{g._id(f"pellingthorpe|{key}")}" type="{t}"><mtg:Properties>{g._prop(*field, value)}</mtg:Properties>{shown(note)}</mtg:MaltegoEntity></data>'
                      f'<data key="d1"><mtg:EntityRenderer><mtg:Position x="{x:.1f}" y="{y:.1f}"/></mtg:EntityRenderer></data></node>' for key, t, field, value, x, y, note in rows)
    edges = "\n".join(g._link_xml(f"e{k}", ids[a], ids[b], label, True, g.link_id(f"pellingthorpe|{a}", f"pellingthorpe|{b}", label)) for k, (a, b, label) in enumerate(links))
    empty = g.graphml([])
    picture = empty.replace("\n</graph>", nodes + "\n" + edges + "\n</graph>", 1)
    assert picture != empty
    g._write_zip(path, {"version.properties": g._VERSION, "Graphs/Graph1.graphml": picture, "Graphs/Graph1.properties": g._GRAPH})


def write(path: Path, nodes, extra: str = "", types=frozenset(), note=None) -> None:
    """extra: icons that are no METEORSTORM element. note: (name on the icon, text)."""
    picture = g.graphml(nodes, part=True)
    if note:
        n = next(n for n in nodes if n.short_name == note[0])
        head, tail = picture.split(f'<mtg:MaltegoEntity id="{g._id(f"{n.chain}|{n.key}")}"')
        picture = head + f'<mtg:MaltegoEntity id="{g._id(f"{n.chain}|{n.key}")}"' + tail.replace("</mtg:Properties>", f'</mtg:Properties>{shown(note[1])}', 1)
    if extra:
        picture = picture.replace("\n</graph>", "\n" + extra + "\n</graph>")
    g._write_zip(path, {"version.properties": g._VERSION, "Graphs/Graph1.graphml": picture, "Graphs/Graph1.properties": g._GRAPH,
                        **g._definitions({n.eten.element.type_id for n in nodes} | set(types))})


def graphs(out: Path) -> None:
    first_graph(out / "pellingthorpe, start.mtgx")
    c = ch.must_be_good(ch.read_file(HERE / "scenarios.yaml")[0])
    g.arrange(c.nodes)
    g.write_graph(out / "pellingthorpe, ship email, chain.mtgx", c.nodes)
    write(out / "pellingthorpe, ship email, chain with the note.mtgx", c.nodes, note=CANDIDATE)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "graphs"
    out.mkdir(parents=True, exist_ok=True)
    graphs(out)

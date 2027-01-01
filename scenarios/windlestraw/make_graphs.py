"""The start graph and the graph of the chain of Windlestraw Satellite Internet, a hypothetical company for training, from scenarios.yaml. Nothing here is real.

    make_graphs.py [OUTPUT-FOLDER]

The start graph is the first graph that a person draws by hand: it has no METEORSTORM element.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import chain as ch, graphfile as g      # noqa: E402

# the start graph. Icon: key, type, field, value, x, y, note. Link: from, to, label
FIRST = ([('name', 'maltego.Domain', ('fqdn', 'Domain Name'), 'news-mirror.example', 200, 100, ''),
          ('address', 'maltego.IPv4Address', ('ipv4-address', 'IP Address'), '203.0.113.77', 500, 100, 'INSTITUTE SAYS: COMMAND SERVER.\nSUBSCRIBER: CLINIC.')],
         [('name', 'address', 'DNS answer')])


def shown(text: str) -> str:
    """The form that Maltego 4.15.0 writes. Plain text gives an empty note."""
    return '<mtg:Notes show="true"><![CDATA[' + text.replace("\n", "&#10;") + ']]></mtg:Notes>' if text else ""


def first_graph(path: Path) -> None:
    """Maltego's own icons, a note in the form of the program, and manual links with their label."""
    rows, links = FIRST
    ids = {r[0]: f"o{k}" for k, r in enumerate(rows)}
    nodes = "\n".join(f'<node id="{ids[key]}"><data key="d0"><mtg:MaltegoEntity id="{g._id(f"windlestraw|{key}")}" type="{t}"><mtg:Properties>{g._prop(*field, value)}</mtg:Properties>{shown(note)}</mtg:MaltegoEntity></data>'
                      f'<data key="d1"><mtg:EntityRenderer><mtg:Position x="{x:.1f}" y="{y:.1f}"/></mtg:EntityRenderer></data></node>' for key, t, field, value, x, y, note in rows)
    edges = "\n".join(g._link_xml(f"e{k}", ids[a], ids[b], label, True, g.link_id(f"windlestraw|{a}", f"windlestraw|{b}", label)) for k, (a, b, label) in enumerate(links))
    empty = g.graphml([])
    picture = empty.replace("\n</graph>", nodes + "\n" + edges + "\n</graph>", 1)
    assert picture != empty
    g._write_zip(path, {"version.properties": g._VERSION, "Graphs/Graph1.graphml": picture, "Graphs/Graph1.properties": g._GRAPH})


def graphs(out: Path) -> None:
    first_graph(out / "windlestraw, start.mtgx")
    c = ch.must_be_good(ch.read_file(HERE / "scenarios.yaml")[0])
    g.arrange(c.nodes)
    g.write_graph(out / "windlestraw, downlink, chain.mtgx", c.nodes)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "graphs"
    out.mkdir(parents=True, exist_ok=True)
    graphs(out)

"""What the tests of the training companies share: the chain, the graphs, and what may not be in a folder."""
import asyncio
import importlib.util
import re
import struct
import zipfile
from pathlib import Path

from maltego.server import MaltegoGraph

from mfs import chain as ch, harness, transforms as tf

ALL = Path(__file__).resolve().parents[1] / "scenarios"
EXAMPLES = ("192.0.2.", "198.51.100.", "203.0.113.")
dot = lambda x: ".".join(map(str, x))


class Context:
    def __init__(self):
        self.said = []
        self.log = type("Log", (), {"inform": lambda _, x: self.said.append(x)})()


def run(action, node):
    """An action on one element, as it stands in the graph."""
    graph, context = MaltegoGraph(), Context()
    graph.add_entity(tf.entity_of(node))
    asyncio.run(getattr(action, "__wrapped__", action)(graph, context))
    return " ".join(context.said)


def chain(folder, name, count, upto, graphs, detection=None):
    """0 faults, all elements, and the functions 01 to upto + 1. graphs: file, number of elements of this chain. The last one is the finished graph."""
    whole = {n.key: n for n in ch.find(name).nodes}
    assert len(whole) == count and not [f.text for f in ch.check(list(whole.values())) if f.fault] and not harness.check_chain(list(whole.values()), upto)
    assert all(s.get("passage") for n in whole.values() for s in n.sources) and all(n.sources for n in whole.values())
    for file, number in graphs.items():
        chains, _ = ch.read_graph(ALL / folder / "graphs" / file)
        assert [(c.name, len(c.nodes)) for c in chains] == [(name, number)], file
        for n in chains[0].nodes:
            w = whole[n.key]
            assert (n.short_name, n.description, n.parents, n.targets) == (w.short_name, w.description, w.parents, w.targets)
    assert number == count
    if detection:
        node = next(n for n in chains[0].nodes if n.short_name == detection)
        assert run(tf.show_rule, node).endswith(f"detection rule '{detection}'.")
        assert f"playbook '{detection}'." in run(tf.show_playbook, node)
    else:
        assert not [n for n in whole.values() if n.rule or n.playbook]


def graphs_are_what_the_program_makes(folder, out):
    spec = importlib.util.spec_from_file_location("make_graphs", ALL / folder / "make_graphs.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.graphs(out)
    parts = lambda p: {n: zipfile.ZipFile(p).read(n) for n in zipfile.ZipFile(p).namelist()}
    made = {p.name: parts(p) for p in out.glob("*.mtgx")}
    assert made and made == {p.name: parts(p) for p in (ALL / folder / "graphs").iterdir()}


def frames(path):
    """The bytes of each packet of a classic pcap file."""
    b, at = path.read_bytes(), 24
    while at < len(b):
        n = struct.unpack("<I", b[at + 8:at + 12])[0]
        yield b[at + 16:at + 16 + n]
        at += 16 + n


def udp(path, port):
    """The data of the UDP packets from or to a port."""
    return [f[42:] for f in frames(path) if f[12:14] == b"\x08\x00" and f[23] == 17 and port in struct.unpack(">HH", f[34:38])]


def addresses(data):
    """The two addresses of each IPv4 header with a correct checksum, also of a packet inside another one."""
    out = set()
    for m in re.finditer(rb"(?=\x45[\x00-\xff]{19})", data):
        h = data[m.start():m.start() + 20]
        s = sum(struct.unpack(">10H", h))
        if (s & 0xFFFF) + (s >> 16) == 0xFFFF and h[9] in (1, 6, 17):
            out |= {dot(h[12:16]), dot(h[16:20])}
    return out


def nmea(data):
    """How far the checksum of a navigation sentence is from the correct one."""
    text, _, told = data.strip().partition(b"*")
    c = 0
    for x in text[1:]:
        c ^= x
    return (int(told, 16) - c) % 256


def clean(folder, more=()):
    """Only addresses that are reserved for examples, the ones in more (a group address), and locally administered hardware addresses."""
    captures = list((ALL / folder).rglob("*.pcap"))
    assert captures
    for p in captures:
        if p.read_bytes()[20:24] != b"\x01\0\0\0":          # a radio recording: its frames have no IP address at this place
            continue
        found = {dot(x) for f in frames(p) if f[12:14] == b"\x08\x00" for x in (f[26:30], f[30:34])}
        assert found and all(x.startswith(EXAMPLES) or x in ("0.0.0.0", "255.255.255.255", *more) for x in found), (p.name, found)
        assert all(f[6] & 2 and (f[0] & 2 or f[0] & 1) for f in frames(p)), p.name          # or a group

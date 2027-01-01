"""Brackenholm Shipping: the chain, the graphs and the files of the folder. No AIS message in it can be sent again."""
import asyncio
import re
from functools import reduce
from operator import xor
from pathlib import Path

from maltego.server import MaltegoGraph

from mfs import chain as ch, harness, transforms as tf

HERE = Path(__file__).resolve().parents[1] / "scenarios/brackenholm-shipping"
NAME, DETECTION, START = "Brackenholm false navigation signal (training)", "All satellites equally strong", {"Positioning", "Steering control", "Lookout by instruments", "Receiver 1", "Receiver 2", "Electronic chart system", "Echo sounder", "Radar"}


class Context:
    def __init__(self):
        self.said = []
        self.log = type("Log", (), {"inform": lambda _, x: self.said.append(x)})()


def run(action, short_name):
    """An action on one element, as it stands in the finished graph."""
    chains, _ = ch.read_graph(HERE / "graphs/brackenholm shipping, result.mtgx")
    graph, context = MaltegoGraph(), Context()
    graph.add_entity(tf.entity_of(next(n for n in chains[0].nodes if n.short_name == short_name)))
    asyncio.run(getattr(action, "__wrapped__", action)(graph, context))
    return " ".join(context.said)


def test_the_chain_the_graphs_and_the_actions():
    whole = {n.key: n for n in ch.find(NAME).nodes}
    assert len(whole) == 21 and not [f for f in ch.check(list(whole.values())) if f.fault] and not harness.check_chain(list(whole.values()))
    for part, count in (("start", len(START)), ("result", 21)):
        chains, _ = ch.read_graph(HERE / f"graphs/brackenholm shipping, {part}.mtgx")
        assert [(c.name, len(c.nodes)) for c in chains] == [(NAME, count)]
        for n in chains[0].nodes:
            w = whole[n.key]
            assert (n.short_name, n.description, n.parents, n.targets) == (w.short_name, w.description, w.parents, w.targets)
        assert part == "result" or {n.short_name for n in chains[0].nodes} == START
    assert run(tf.show_rule, DETECTION).endswith(f"detection rule '{DETECTION}'.")
    assert run(tf.show_playbook, DETECTION).endswith(f"playbook '{DETECTION}'.")


def test_no_ais_message_can_be_sent_again():
    """Each AIS line in each file has a wrong checksum, and a ship number that begins with 200: the ITU gave these digits to no country."""
    lines = 0
    for p in HERE.rglob("*"):
        if not p.is_file() or p.suffix in (".mtgx", ".png"):
            continue
        for body, check in re.findall(rb"[!$]([A-Z]{2}VD[MO],\d[^*\r\n]*)\*([0-9A-Fa-f]{2})", p.read_bytes()):
            assert reduce(xor, body) != int(check, 16), (p.name, body)
            part, text = body.split(b",")[2], body.split(b",")[5]
            if part == b"1":                    # the number is in the first part of a message
                bits = "".join(f"{c - 48 - (8 if c > 88 else 0):06b}" for c in text[:7])
                assert f"{int(bits[8:38], 2):09d}".startswith("200"), (p.name, body)
            lines += 1
    assert lines == 687

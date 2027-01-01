"""Pellingthorpe Marine: the chain, the graphs and the files of the folder. No packet in the downlink is for a real address."""
import training_case as t

HERE = t.ALL / "pellingthorpe"


def test_the_chain_the_graphs_and_the_files(tmp_path):
    t.chain("pellingthorpe", "Pellingthorpe ship email (training)", 6, 0, {"pellingthorpe, ship email, chain with the note.mtgx": 6, "pellingthorpe, ship email, chain.mtgx": 6})
    assert t.ch.read_graph(HERE / "graphs/pellingthorpe, start.mtgx")[0] == []       # the graph that the person draws has no element of a chain
    t.graphs_are_what_the_program_makes("pellingthorpe", tmp_path)
    t.clean("pellingthorpe")
    found = set().union(*(t.addresses(f[42:]) for f in t.frames(HERE / "captures/pellingthorpe, downlink.pcap")))
    assert len(found) > 3 and all(x.startswith(t.EXAMPLES) for x in found), found

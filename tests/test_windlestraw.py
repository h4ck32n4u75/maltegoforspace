"""Windlestraw Satellite Internet: the chain, the graphs and the files of the folder. No packet in the downlink is for a real address."""
import json

import training_case as t

HERE = t.ALL / "windlestraw"


def test_the_chain_the_graphs_and_the_files(tmp_path):
    t.chain("windlestraw", "Windlestraw downlink (training)", 15, 4, {"windlestraw, downlink, chain.mtgx": 15}, "Unanswered packets to one port")
    assert t.ch.read_graph(HERE / "graphs/windlestraw, start.mtgx")[0] == []         # the graph that the person draws has no element of a chain
    t.graphs_are_what_the_program_makes("windlestraw", tmp_path)
    t.clean("windlestraw")
    stream = (HERE / "practice/windlestraw, downlink.ts").read_bytes()
    assert len(stream) == 403 * 188 and set(stream[::188]) == {0x47}
    data = b"".join(stream[i + 4:i + 188] for i in range(0, len(stream), 188) if (stream[i + 1] & 31) << 8 | stream[i + 2] == 256)
    found = t.addresses(data)
    assert len(found) > 3 and all(x.startswith(t.EXAMPLES) for x in found), found
    event = json.loads((HERE / "practice/windlestraw, practice event for misp.json").read_text())["Event"]
    assert event["published"] is False and event["distribution"] == "0" and event["info"].startswith("SIMULATED")

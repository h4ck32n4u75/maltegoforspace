"""Hexwarrin Imaging: the chain, the graphs and the files of the folder. The one command is a sentence of text."""
import training_case as t

HERE = t.ALL / "hexwarrin"


def test_the_chain_the_graphs_and_the_files(tmp_path):
    detection = next(n.short_name for n in t.ch.find("Hexwarrin Imaging false collision warning (training)").nodes if n.rule)
    t.chain("hexwarrin", "Hexwarrin Imaging false collision warning (training)", 24, 4, {"hexwarrin, finished chain.mtgx": 24}, detection)
    t.graphs_are_what_the_program_makes("hexwarrin", tmp_path)
    t.clean("hexwarrin")
    commands = [x for x in t.udp(HERE / "captures/hexwarrin, 1 station link.pcap", 10025) if x[0] & 0x10]
    assert len(commands) == 1 and commands[0][6:].startswith(b"COMMAND HEXWARRIN-2 ")

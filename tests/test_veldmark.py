"""Veldmark Orbital: the chain, the graphs and the files of the folder. No working script."""
import re

import training_case as t

HERE = t.ALL / "veldmark"


def test_the_chain_the_graphs_and_the_files(tmp_path):
    detection = next(n.short_name for n in t.ch.find("Veldmark Orbital incident (training)").nodes if n.rule)
    t.chain("veldmark", "Veldmark Orbital incident (training)", 14, 4, {"veldmark orbital, start.mtgx": 10, "veldmark orbital, result.mtgx": 14}, detection)
    t.graphs_are_what_the_program_makes("veldmark", tmp_path)
    t.clean("veldmark")
    console = (HERE / "captures/veldmark, 1 console.pcap").read_bytes()
    assert b"REMOVED FOR TRAINING" in console and not re.search(rb"<script|javascript:|onerror|fetch\(", console, re.I)
    commands = [x[6:].strip() for x in t.udp(HERE / "captures/veldmark, 2 commands.pcap", 5010) if x[0] & 0x10]
    assert commands == [b"HEATER ON", b"POINT 90"]        # two words of an invented console

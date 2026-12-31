"""Aldermoor Earth: the chain, the graphs and the files of the folder. No command to a satellite."""
import training_case as t

HERE = t.ALL / "aldermoor-earth"


def test_the_chain_the_graphs_and_the_files(tmp_path):
    t.chain("aldermoor-earth", "Aldermoor Earth event (training)", 8, 0, {"aldermoor earth, start.mtgx": 8, "aldermoor earth, result.mtgx": 8})
    t.graphs_are_what_the_program_makes("aldermoor-earth", tmp_path)
    t.clean("aldermoor-earth")
    for name, count in (("1 telemetry alder-1", 2130), ("3 telemetry alder-2", 1980)):
        lines = t.udp(HERE / f"captures/aldermoor earth, {name}.pcap", 10025)
        assert len(lines) == count and all(not x[0] & 0x10 and x[6:].startswith(b"SIMULATED") for x in lines)       # CCSDS: telemetry, no command
    asked = t.udp(HERE / "captures/aldermoor earth, 2 station network.pcap", 161)
    assert len(asked) == 1450 and {x[x.index(b"public") + 6] for x in asked} == {0xA0, 0xA2}       # SNMP: a question or an answer, and no change of a value

"""Veskerfell Deep Space: the chain, the graphs and the files of the folder."""
import training_case as t

HERE = t.ALL / "veskerfell"


def test_the_chain_the_graphs_and_the_files(tmp_path):
    detection = next(n.short_name for n in t.ch.find("Veskerfell Deep Space lost asteroid picture (training)").nodes if n.rule)
    t.chain("veskerfell", "Veskerfell Deep Space lost asteroid picture (training)", 22, 4, {"veskerfell, finished chain.mtgx": 22}, detection)
    t.graphs_are_what_the_program_makes("veskerfell", tmp_path)
    t.clean("veskerfell")
    for name, count in (("1 mission control", 1488), ("2 ground station", 1509)):
        sent = list(t.frames(HERE / f"captures/veskerfell, {name}.pcap"))
        assert len(sent) == count and all(4556 in (int.from_bytes(f[34:36], "big"), int.from_bytes(f[36:38], "big")) for f in sent)          # TCPCL, no radio frame

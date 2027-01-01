"""Corrieshaw Stratospheric: the chain, the graphs and the files of the folder. Tunnels between two addresses for examples only."""
import training_case as t

HERE = t.ALL / "corrieshaw"


def test_the_chain_the_graphs_and_the_files(tmp_path):
    detection = next(n.short_name for n in t.ch.find("Corrieshaw Stratospheric lost phone connections (training)").nodes if n.rule)
    t.chain("corrieshaw", "Corrieshaw Stratospheric lost phone connections (training)", 26, 4, {"corrieshaw, finished chain.mtgx": 26}, detection)
    t.graphs_are_what_the_program_makes("corrieshaw", tmp_path)
    t.clean("corrieshaw")
    clear = t.udp(HERE / "captures/corrieshaw, 1 clear side.pcap", 2152)
    assert len(clear) == 13306 and sum(x[1] == 26 for x in clear) == 384          # GTP-U: message 26 is an error indication
    assert all(f[23] == 50 for f in t.frames(HERE / "captures/corrieshaw, 2 radio side.pcap"))          # only encrypted packets (ESP)

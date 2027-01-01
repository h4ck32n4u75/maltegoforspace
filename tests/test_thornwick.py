"""Thornwick Launch: the chain, the graphs and the files of the folder. Telemetry and time messages, no command."""
import training_case as t

HERE = t.ALL / "thornwick-launch"


def test_the_chain_the_graphs_and_the_files(tmp_path):
    t.chain("thornwick-launch", "Thornwick Launch countdown hold (training)", 37, 4, {"thornwick launch, finished chain.mtgx": 37}, "Time server left GPS")
    t.graphs_are_what_the_program_makes("thornwick-launch", tmp_path)
    t.clean("thornwick-launch")
    recording = HERE / "captures/thornwick launch, 1 range network.pcap"
    assert len(t.udp(recording, 6000)) == 5700 and len(t.udp(recording, 123)) == 36
    login = b"".join(t.frames(HERE / "captures/thornwick launch, 2 maintenance network.pcap"))
    assert b"password=REMOVED-BY-THE-COMPANY" in login                  # no password in the recording

"""Corrievale Drone Inspection: the chain, the graphs and the files of the folder. No Remote ID message in it can be sent again, and no message is a command to a drone."""
import re
import subprocess
import sys

import training_case as t

HERE = t.ALL / "corrievale"


def test_the_chain_the_graphs_and_the_files(tmp_path):
    t.chain("corrievale", "Corrievale Drone Inspection incident (training)", 10, 1, {"corrievale drone inspection, start.mtgx": 9, "corrievale drone inspection, result.mtgx": 10})
    t.graphs_are_what_the_program_makes("corrievale", tmp_path)
    t.clean("corrievale")


def test_no_remote_id_message_can_be_sent_again():
    """The type behind the organization number is 255, and a receiver for Remote ID looks for 13. The serial number says PRACTICE."""
    for name, count in (("1 valley", 120), ("3 airfield", 90)):
        found = [m for f in t.frames(HERE / f"captures/corrievale, {name}.pcap") for m in re.findall(rb"\xfa\x0b\xbc(.)(.*)", f, re.S)]
        assert len(found) == count and all(kind == b"\xff" and b"PRACTICE-0017-DRONE" in rest for kind, rest in found)
        r = subprocess.run([sys.executable, str(HERE / "practice/read-remote-id.py"), str(HERE / f"captures/corrievale, {name}.pcap")], capture_output=True, text=True, timeout=60)
        assert r.returncode == 0 and r.stdout.count("PRACTICE-0017-DRONE") == count
    messages = [f[42:] for f in t.frames(HERE / "captures/corrievale, 2 flight link.pcap")]
    assert len(messages) == 480 and {(m[0], int.from_bytes(m[7:10], "little")) for m in messages} == {(0xFD, 0), (0xFD, 24), (0xFD, 33)}       # MAVLink 2: heartbeat and positions

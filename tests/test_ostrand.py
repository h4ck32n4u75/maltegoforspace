"""Ostrand Space: the chain, the graphs and the files of the folder. Each command has the invented envelope."""
import shutil
import subprocess

import pytest

import training_case as t

HERE = t.ALL / "ostrand"


def test_the_chain_the_graphs_and_the_files(tmp_path):
    detection = next(n.short_name for n in t.ch.find("Ostrand Space incident (training)").nodes if n.rule)
    t.chain("ostrand", "Ostrand Space incident (training)", 14, 4, {"ostrand space, start.mtgx": 10, "ostrand space, result.mtgx": 14}, detection)
    t.graphs_are_what_the_program_makes("ostrand", tmp_path)
    t.clean("ostrand")
    sent = [f[42:] for f in t.frames(HERE / "captures/ostrand, 1 commands.pcap")]
    assert len(sent) == 34 and all(x[:2] == b"OE" for x in sent)
    assert sum(int.from_bytes(x[6:8], "big") != len(x) for x in sent) == 3


@pytest.mark.skipif(not shutil.which("gcc"), reason="gcc is not on this computer")
def test_the_practice_program(tmp_path):
    """With the mistake, the false envelope stops the program. The corrected one rejects it."""
    for name, more, good, false in (("1", [], 0, "stops"), ("2", ["-DCORRECTED"], 0, "Rejected")):
        subprocess.run(["gcc", "-g", "-O0", *more, "-o", str(tmp_path / name), str(HERE / "practice/envelope-guard.c")], check=True, timeout=60)
        a, b = (subprocess.run([str(tmp_path / name), str(HERE / f"practice/{x}.envelope")], capture_output=True, text=True, timeout=20) for x in ("good", "false"))
        assert a.returncode == good and "Passed" in a.stdout
        assert b.returncode < 0 if false == "stops" else false in b.stdout

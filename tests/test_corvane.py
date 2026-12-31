"""Corvane Relay: the training chain, its two graphs, and the files of the exercise. The samples of the channel are synthetic and have no real frequency."""
import importlib.util
import json
import zipfile
from pathlib import Path

from mfs import chain as ch, harness

HERE = Path(__file__).resolve().parents[1] / "scenarios/corvane-relay"
NAME = "Corvane Relay incident (training)"
OPS, MON = (HERE / "captures" / f"corvane relay, {x}.pcap" for x in ("2 operations network", "1 monitoring network"))


def frames(path):
    """The bytes of each packet."""
    b, at = path.read_bytes(), 24
    while at < len(b):
        n = int.from_bytes(b[at + 8:at + 12], "little")
        yield b[at + 16:at + 16 + n]
        at += 16 + n


def test_the_chain_meets_each_rule():
    c = ch.find(NAME)
    assert len(c.nodes) == 9 and not [f for f in ch.check(c.nodes) if f.fault]
    assert not harness.check_chain(c.nodes, 1)      # functions 01 and 02: the threat has no attack path yet


def test_the_two_graphs_have_the_elements_of_the_chain():
    whole = {n.key: n for n in ch.read_file(HERE / "scenarios.yaml")[0].nodes}
    for file, count in (("corvane relay, start.mtgx", 3), ("corvane relay, result.mtgx", 9)):
        chains, _ = ch.read_graph(HERE / "graphs" / file)
        assert [(c.name, len(c.nodes)) for c in chains] == [(NAME, count)]
        for n in chains[0].nodes:
            w = whole[n.key]
            assert (n.parents, n.targets, n.short_name, n.description) == (w.parents, w.targets, w.short_name, w.description)


def test_the_graphs_are_what_the_program_makes(tmp_path):
    spec = importlib.util.spec_from_file_location("corvane_graphs", HERE / "make_graphs.py")
    program = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(program)
    program.graphs(tmp_path)
    parts = lambda p: {n: zipfile.ZipFile(p).read(n) for n in zipfile.ZipFile(p).namelist()}
    made = {p.name: parts(p) for p in tmp_path.glob("*.mtgx")}
    assert len(made) == 2 and made == {p.name: parts(p) for p in (HERE / "graphs").iterdir()}


def test_the_recordings_have_the_numbers_of_the_exercise():
    ops, mon = list(frames(OPS)), list(frames(MON))
    assert len(ops) == 110 and len(mon) == 3074
    reports = [f[42:] for f in ops if f[23] == 17 and int.from_bytes(f[36:38], "big") == 10025]
    assert len(reports) == 99 and not any(x[0] & 0x10 for x in reports)      # telemetry, no command
    for f in ops + mon:
        assert all(".".join(map(str, x)).startswith(("192.0.2.", "198.51.100.")) for x in (f[26:30], f[30:34]))


def test_the_channel_recording_is_synthetic():
    text = (HERE / "practice/corvane relay, channel 3.sigmf-meta").read_text()
    meta = json.loads(text)["global"]
    assert meta["core:sample_rate"] == 32000 and "core:frequency" not in text and "SYNTHETIC" in meta["core:description"]
    assert (HERE / "practice/corvane relay, channel 3.sigmf-data").stat().st_size == 30 * 32000 * 8      # 30 seconds

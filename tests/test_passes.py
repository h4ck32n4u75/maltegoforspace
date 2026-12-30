"""The exercise about passes: the wrong longitude gives the two passes of the list, the right one gives none of them."""
import datetime as dt
import runpy
import struct
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "scenarios/kestrel-passes"


def test_the_files_are_what_the_programs_make(tmp_path):
    m = runpy.run_path(str(HERE / "make_graphs.py"))
    m["orbit_file"](tmp_path / "o"), m["graphs"](tmp_path)
    assert (tmp_path / "o").read_bytes() == (HERE / "orbit data/kestrel-1.tle").read_bytes()
    read = lambda p: zipfile.ZipFile(p).read("Graphs/Graph1.graphml")
    assert read(tmp_path / "kestrel orbital passes, start.mtgx") == read(HERE / "graphs/kestrel orbital passes, start.mtgx")
    c = runpy.run_path(str(HERE / "make_captures.py"))
    day = lambda d, h, n: dt.datetime(2026, 12, d, h, n, tzinfo=dt.timezone.utc)
    c["write"](tmp_path / "c", c["rows"](day(24, 23, 30), day(25, 2, 5)))
    assert (tmp_path / "c").read_bytes() == (HERE / "captures/kestrel orbital, station telemetry 2.pcap").read_bytes()


def test_the_mistake_is_on_the_graph_and_only_there():
    text = zipfile.ZipFile(HERE / "graphs/kestrel orbital passes, start.mtgx").read("Graphs/Graph1.graphml").decode()
    assert text.count(">118.0<") == 1 and text.count(">-118.0<") == 2 and "S-band telemetry downlink" in text


def test_the_storm_is_in_the_table_of_noaa():
    line = [x for x in next(HERE.glob("noaa*.txt")).read_text().splitlines() if x.startswith("2026 12 24")]
    assert len(line) == 1 and line[0].split()[-8:] == "4.33 5.67 4.67 4.00 4.67 5.33 5.67 3.67".split()

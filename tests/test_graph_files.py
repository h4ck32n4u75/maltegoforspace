"""Each graph file that comes with the product is the output of its program, and Maltego can draw the labels in it."""
import importlib.util
import zipfile
from xml.etree import ElementTree as ET

import pytest

from mfs import graphfile, taxonomy as tx, training

SCENARIOS = tx.ROOT / "scenarios"
SHIPPED = sorted(SCENARIOS.glob("*/graphs/*.mtgx"))
MTG = "{http://maltego.paterva.com/xml/mtgx}"


def make(scenario, out):
    if scenario == "aa22-076-satcom":
        return graphfile.build(SCENARIOS / scenario / "scenarios.yaml", out)
    if scenario == "kestrel-orbital":
        return training.write_graph(out / "kestrel orbital (training).mtgx")
    spec = importlib.util.spec_from_file_location("graphs_of_" + scenario.replace("-", "_"), SCENARIOS / scenario / "make_graphs.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    if hasattr(m, "graphs"):
        return m.graphs(out)
    first = next(p.name for p in SHIPPED if p.parts[-3] == scenario and "training" in p.name)
    m.write(out / first, m.NODES, m.LINKS)
    m.write(out / first.replace(" (training)", ", result of the packets"), m.NODES | m.FOUND, m.LINKS + m.FOUND_LINKS)


@pytest.mark.parametrize("scenario", sorted({p.parts[-3] for p in SHIPPED}))
def test_the_program_makes_the_shipped_graphs(scenario, tmp_path):
    make(scenario, tmp_path)
    shipped = [p for p in SHIPPED if p.parts[-3] == scenario]
    assert sorted(p.name for p in tmp_path.glob("*.mtgx")) == [p.name for p in shipped]
    for p in shipped:
        assert (tmp_path / p.name).read_bytes() == p.read_bytes(), f"{p.name}: make it again with its program"


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: p.stem)
def test_each_link_has_its_label_where_maltego_draws_it(path):
    """Error 223: the label was in maltego.link.label. Property View showed it, the graph did not."""
    with zipfile.ZipFile(path) as z:
        links = list(ET.fromstring(z.read("Graphs/Graph1.graphml")).iter(MTG + "MaltegoLink"))
    for link in links:
        v = {p.get("name"): p.findtext(MTG + "Value") for p in link.iter(MTG + "Property")}
        assert link.get("type") == "maltego.link.manual-link" and v["maltego.link.manual.type"] and "maltego.link.label" not in v
        if v["maltego.link.color"] == graphfile.ANALYTIC_LINK:
            assert v["maltego.link.show-label"] == "1"

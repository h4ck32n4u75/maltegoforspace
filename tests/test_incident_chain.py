"""The training chain of the Kestrel Orbital incident, and its start graph."""
from pathlib import Path

from mfs import chain as ch, harness

HERE = Path(__file__).resolve().parents[1] / "scenarios/kestrel-incident"
NAME, GUIDE = "Kestrel Orbital incident (training)", "Kestrel Orbital ground station attack (hypothetical)"


def test_the_chain_meets_each_rule():
    c = ch.find(NAME)
    assert len(c.nodes) == 34 and not [f for f in ch.check(c.nodes) if f.fault] and not harness.check_chain(c.nodes)


def test_the_start_graph_has_seven_elements_of_the_chain():
    chains, notes = ch.read_graph(HERE / "graphs/kestrel orbital incident, start.mtgx")
    assert [(c.name, len(c.nodes)) for c in chains] == [(NAME, 7)] and not notes
    whole = {n.key: n for n in ch.read_file(HERE / "scenarios.yaml")[0].nodes}
    for n in chains[0].nodes:
        assert (n.parents, n.short_name, n.description) == (whole[n.key].parents, whole[n.key].short_name, whole[n.key].description)


def test_the_name_of_guide_4b_stays_free_for_the_user():
    """The product refuses a name that it already knows. Video 1 and guide 4b tell the user to type this one."""
    assert GUIDE in (HERE.parents[1] / "docs/training/4b-find-model-share.md").read_text()
    assert GUIDE not in ch.library()

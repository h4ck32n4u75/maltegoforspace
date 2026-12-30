"""The faults of error log row 240, each with its test."""
import yaml

from mfs import chain, copilot_actions, harness, scor, taxonomy as tx, training
from mfs.texts import T

from test_actions import *          # the fixtures


def test_an_incident_is_found_by_its_full_name():
    name = next(c.name for c in chain.library().values() if c.name.endswith("(training)"))
    assert name in [getattr(x, "name", "") for x in harness.find(name)]


def test_the_steps_of_a_playbook_have_the_numbers_that_its_text_uses():
    p = scor._playbook(yaml.safe_dump({"actions": [{"id": "ACT:00", "stage": "assess", "action": "A."}, {"id": "ACT:01", "stage": "contain", "action": "Do ACT:00 first."}]}))
    assert [x[:7] for x in p["steps"].splitlines()] == ["ACT:00.", "ACT:01."]


def test_the_severity_comes_from_the_rule():
    assert scor.severity_of("name: x\nseverity: high\n") == "high" and scor.severity_of("a: [") == "" and scor.severity_of("text") == ""


def test_one_source_with_three_passages_is_one_source(maltego):
    n = chain.Node(tx.Eten.parse("AN:THR:Threat:07"), "Mine")
    n.sources = [{"title": "S1", "url": "https://example.org/1", "passage": str(i)} for i in range(3)] + [{"title": "S2", "url": "https://example.org/2"}]
    c = chain.Chain("three passages", [n]); n.chain = c.name
    chain.remember(c)
    r = maltego.run("show_sources", [n])
    assert [e["props"]["url"] for e in r["entities"]] == ["https://example.org/1", "https://example.org/2"]


def test_the_limit_of_the_plan_is_said():
    t = T("many_results", n=29, most=24)
    assert "29" in t and "24" in t and "Open Chain in New Graph" in t

"""The MISP actions, through the real service. They run only if a test MISP is given:
MFS_TEST_MISP=https://localhost and MFS_TEST_MISP_KEY_FILE=path. The one event that the test adds is deleted at the end."""
import os
from pathlib import Path

import pytest

from mfs import chain as ch, misp, settings

URL, KEY = os.environ.get("MFS_TEST_MISP"), os.environ.get("MFS_TEST_MISP_KEY_FILE")
live = pytest.mark.skipif(not (URL and KEY), reason="no test MISP was given")
SAT = ("meteorstorm.Satellite", {"properties.satellite": "x"})


def test_addresses():
    assert misp.address("misp.example") == "https://misp.example"
    for bad in ("http://misp.example", "https://me:pw@misp.example", "https://misp.example/?key=1"):
        with pytest.raises(misp.MispError):
            misp.address(bad)


def test_a_draft_keeps_everything():
    c = next(x for x in ch.library().values() if len(x.nodes) > 10)
    e = misp.draft_event(c.name, c.nodes, "clear")
    d = e.to_dict()
    assert d["published"] is False and str(d["distribution"]) == "0" and [t.name for t in e.tags] == ["tlp:clear"]
    import json
    back = misp.elements_in(json.loads(e.to_json()))
    r = misp.compare(c.nodes, back)
    assert len(r["same"]) == len(c.nodes) and not r["different"]
    with pytest.raises(misp.MispError):
        misp.draft_event(c.name, c.nodes, "")


def test_compare_finds_each_difference():
    c = next(x for x in ch.library().values() if len(x.nodes) > 10)
    import copy
    mine = copy.deepcopy(c.nodes)
    mine[0].short_name, gone = "Other", mine.pop()
    r = misp.compare(mine, c.nodes)
    assert [d[1] for d in r["different"]] == [["Short name"]] and [n.key for n in r["only_misp"]] == [gone.key]


def test_reasons_without_a_connection(maltego):
    r = maltego.run("misp_search", [SAT], answers=[{"words": "x", "kind": "all"}])
    assert "Connect to MISP first" in r["text"] and not r["entities"]
    r = maltego.run("misp_search", [SAT])
    assert "Stopped" in r["text"]
    c = next(x for x in ch.library().values() if len(x.nodes) > 10)
    assert "Connect to MISP first" in maltego.run("misp_send", c.nodes)["text"]
    settings.write("misp", url="https://127.0.0.1:9", fingerprint="0" * 64)
    try:
        r = maltego.run("misp_send", c.nodes)                    # the window opens with all elements, and closing it sends nothing
        w = r["prompts"][0]
        assert [len(x["options"]) for x in w["controls"]] == [5, len(c.nodes)] and "Nothing was sent" in r["text"]
        r = maltego.run("misp_send", c.nodes, answers=[{"elements": {n.key: "" for n in c.nodes}, "tlp": {"clear": ""}}])
        assert "does not answer" in r["text"] or "MISP key is stored" in r["text"] or "key store" in r["text"]
        r = maltego.run("misp_send", c.nodes, answers=[{"elements": {}, "tlp": {"clear": ""}}])
        assert "Nothing was sent" in r["text"]
    finally:
        (settings._file()).unlink()


@pytest.fixture
def connected(maltego, monkeypatch):
    """The service process reads the key of the test MISP from the file, through a small key store for the test."""
    settings.write("misp", url=misp.address(URL), fingerprint=misp.certificate_of(misp.address(URL))[0])
    k = Path(KEY).expanduser().read_text().strip()
    monkeypatch.setattr(misp.keystore, "get", lambda n: k)
    return maltego


@live
def test_the_full_path(connected):
    m = misp
    found = m.search("Cosmos 1408", "incident")
    c = m.incident_chain(found[0].uuid)
    assert len(c.nodes) == 14 and any(n.rule and n.playbook for n in c.nodes)
    e = m.draft_event("TEST " + c.name, c.nodes, "clear")
    e.info = "TEST Maltego for Space, automatic test"
    r = m.send(e)
    try:
        assert (r["published"], r["distribution"], r["objects"]) == (False, "0", 14) and r["references"] == sum(len(n.refs) for n in c.nodes)
        back = m.elements_in(m.event(r["number"]))
        assert len(m.compare(c.nodes, back)["same"]) == 14
        assert any(x.uuid == r["uuid"] for x in m.find_value(c.nodes[0].key))
    finally:
        m._good(m.connect(write=True).delete_event(r["uuid"]), "delete the test event")


@pytest.mark.skipif(not (URL and os.environ.get("MFS_TEST_MISP_STORED")), reason="no test MISP was given")
def test_read_with_the_stored_key():
    """The part that only reads, with the key misp-read of the key store. It proves also that this key cannot write."""
    settings.write("misp", url=misp.address(URL), fingerprint=misp.certificate_of(misp.address(URL))[0])
    try:
        assert misp.server_info()["read_only"], "this key can write, so the test stops"
        found = misp.search("Cosmos 1408", "incident")
        c = misp.incident_chain(found[0].uuid)
        assert len(c.nodes) == 14 and any(n.rule and n.playbook for n in c.nodes)
        assert misp.search("Cosmos 1408") and misp.find_tag(misp.tag_of(c.nodes[0].eten)) is not None
        r = misp.connect().add_event(misp.draft_event("TEST must fail", c.nodes, "clear"))
        assert "errors" in r and r["errors"][0] == 403, "the key wrote an event"
    finally:
        settings._file().unlink()


def test_answers_of_windows():
    from types import SimpleNamespace as A
    from mfs import misp_actions as m
    yes = lambda reason, r: m.said_yes(A(reason=reason, result=r))
    assert yes("COMPLETED", {"yes": "Yes. Trust it"})
    assert not any((yes("TIMED_OUT", {"yes": ""}), yes("CANCELLED", {}), yes("COMPLETED", {"no": ""}), yes("COMPLETED", {"yes": False}), yes("COMPLETED", None)))
    assert m.chosen(A(result={"elements": {"a": "x", "b": "y"}}), "elements") == ["a", "b"] and m.chosen(A(result=None), "elements") == []

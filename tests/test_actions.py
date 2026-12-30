"""Each action, through the real service, with the requests that Maltego sends."""
import pytest

from mfs import chain, scor, taxonomy as tx

EXAMPLE = chain.read_file(tx.ROOT / "scenarios/aa22-076-satcom/scenarios.yaml")[0]


def full():
    """A full chain with a rule, a playbook and sources, made from records like those in MISP."""
    rule = "name: Many writes\nseverity: high\ndetection:\n  language: elastic-esql-query\n  body: FROM logs\n"
    book = "name: Stop writes\nroles: {accountable: Lead}\nactions:\n- {stage: contain, action: Disable the account., raci: {r: Security}}\n"
    inc = {"value": "Test case", "meta": {"chain": ["42"], "refs": ["https://example.org/a"], "platform": [
        "PCE:TE:Terrestrial:00:Land in a test. | PARENT: none", "SEG:GR:Ground:00:The test enclave that runs. | PARENT: PCE:TE:Terrestrial:00",
        "SVC:CP:Control Plane:00:The service that sends commands to modems. | PARENT: SEG:GR:Ground:00 | DISTRIBUTED: N",
        "AST:DA:Data:00:The stored data of the modems. | PARENT: SVC:CP:Control Plane:00"]}}
    an = lambda kind, name, **m: (kind, {"value": name, "description": "Text.", "meta": {"ordinal": ["42"], **m}})
    d = ["AST:DA:Data:00"]
    return scor.chain_from(inc, [an("scor-threats", "Bad commands", toe=d), an("scor-attack-paths", "From the network", toe=d),
                                 an("scor-detection-signatures", "Many writes", tdm=d, roota=[rule], playbook=[book], refs=["https://example.org/r"]),
                                 an("scor-resilience-measures", "Second approval", tre=d)])


@pytest.fixture(scope="module")
def known(maltego):
    c = full()
    chain.remember(c)
    return c


def names(r):
    return sorted(e["props"].get("short_name", "") for e in r["entities"])


def results(r):
    return {u["props"]["check_result"] for u in r["updates"] if "check_result" in u["props"]}


def test_records_give_a_good_chain():
    c = full()
    assert not [f for f in chain.check(c.nodes)] and c.get("SVC:CP:Control Plane:00").short_name == "Sends commands"


def test_parents_keep_the_real_names_and_the_direction(maltego):
    n = EXAMPLE.get("SVC:CP:Control Plane:00")
    r = maltego.run("show_parents", [n])
    assert names(r) == ["Provider Teleport"] and r["links"] == [(r["entities"][0]["id"], "in0")]
    assert r["entities"][0]["props"]["chain"] == EXAMPLE.name


def test_no_second_link_if_both_are_selected(maltego):
    a, b = EXAMPLE.get("SVC:CP:Control Plane:00"), EXAMPLE.get("SEG:GR:Ground:00")
    r = maltego.run("show_parents", [a, b], links=[(1, 0)])
    assert "Provider Teleport" not in names(r) and all(("in1", "in0") != l for l in r["links"])


def test_children_targets_analytics_and_full_chain(maltego, known):
    r = maltego.run("show_children", [known.get("SVC:CP:Control Plane:00")])
    assert names(r) == ["Stored data"] and r["links"][0][0] == "in0"
    r = maltego.run("show_analytics", [known.get("AST:DA:Data:00")])
    assert len(r["entities"]) == 4 and all(l[1] == "in0" for l in r["links"])
    r = maltego.run("show_targets", [known.get("AN:THR:Threat:42")])
    assert names(r) == ["Stored data"] and r["links"][0][0] == "in0"
    r = maltego.run("show_full_chain", [known.get("AN:THR:Threat:42")])
    assert len(r["entities"]) == 7 and len(r["links"]) == 7


def test_the_full_chain_says_when_the_plan_of_maltego_cuts_it_off(maltego, known):
    """Error 222: "29 elements" in the output, and only 24 of them came."""
    one = [known.get("AN:THR:Threat:42")]
    assert "click Select All and run Show Full Chain again" in maltego.run("show_full_chain", one, limit=6)["text"]
    assert "Select All" not in maltego.run("show_full_chain", one, limit=7)["text"]


@pytest.mark.parametrize("action,key,reason", [
    ("show_parents", "PCE:TE:Terrestrial:00", "no parent"), ("show_parents", "AN:THR:Threat:42", "Use Show Targets"),
    ("show_children", "AST:DA:Data:00", "last layer"), ("show_analytics", "SEG:GR:Ground:00", "no analytic element"),
    ("show_rule", "SEG:GR:Ground:00", "no detection signature"),
])
def test_an_empty_result_gives_the_reason(maltego, known, action, key, reason):
    r = maltego.run(action, [known.get(key)])
    assert not r["entities"] and reason in r["text"]


def test_an_element_that_nobody_knows(maltego):
    n = chain.Node(tx.Eten.parse("SVC:CP:Control Plane:07"), "Mine", parents=["SEG:GR:Ground:07"])
    r = maltego.run("show_parents", [n])
    assert names(r) == ["Ground 07"] and "Only its name is shown" in r["text"]
    assert "Ctrl+A" in maltego.run("show_children", [n])["text"]


def test_response(maltego, known):
    d = known.get("AN:DET:Detection Signature:42")
    r = maltego.run("show_rule", [d])
    assert "elastic-esql-query" in r["entities"][0]["props"]["rule"] and r["entities"][0]["props"]["severity"] == "high"
    r = maltego.run("show_playbook", [known.get("AN:THR:Threat:42")])
    assert [e for e in r["entities"] if e["props"].get("steps") == "1. contain, Security: Disable the account."] and len(r["links"]) == 1
    assert maltego.run("show_sources", [d])["entities"][0]["props"]["url"] == "https://example.org/r"
    assert "of the full chain" in maltego.run("show_sources", [known.get("AST:DA:Data:00")])["text"]


def test_check(maltego, known):
    r = maltego.run("check_graph", known.nodes)
    assert "0 fault(s), 0 advice" in r["text"] and results(r) == {"Good"}
    bad = [n for n in full().nodes if n.key != "SEG:GR:Ground:00"]
    r = maltego.run("check_graph", bad)
    assert "SEG:GR:Ground:00 is not in the chain" in r["text"] and "Fault" in results(r)
    assert "0 fault(s)" in maltego.run("check_element", [known.get("SVC:CP:Control Plane:00")])["text"]


def test_check_finds_a_link_between_chains(maltego, known):
    r = maltego.run("check_graph", [known.get("PCE:TE:Terrestrial:00"), EXAMPLE.get("SEG:GR:Ground:00")], links=[(0, 1)])
    assert "One root is one chain" in r["text"]


def test_a_wrong_name_is_reported(maltego):
    r = maltego.run("check_element", [("meteorstorm.SVC.CP", {"properties.meteorstorm.svc.cp": "SVC:CP:Control", "short_name": "x"})])
    assert "not LAYER:TAG:LABEL:ORDINAL" in r["text"] and results(r) == {"Fault"}


def test_passes_give_a_reason(maltego):
    sat = lambda **k: ("meteorstorm.Satellite", {"properties.satellite": "ISS", "id": "25544", **k})
    assert "Fill in the field Observer latitude" in maltego.run("satellite_passes", [sat()])["text"]
    assert "from -90 to 90" in maltego.run("satellite_passes", [sat(observer_lat="95", observer_lng="1")])["text"]
    # Only the reason for a missing key can be tested on a computer without a key.


def test_passes_with_a_simulated_reply(monkeypatch):
    import asyncio
    import httpx
    from mfs import keystore, passes
    monkeypatch.setattr(keystore, "get", lambda name: "SECRET")
    seen = []

    class Fake(httpx.AsyncClient):
        def __init__(self, **k):
            def answer(q):
                seen.append(q.url)
                return httpx.Response(200, json={"info": {"satname": "ISS"}, "passes": [{"startUTC": 1700000000, "endUTC": 1700000300, "startAzCompass": "N", "endAzCompass": "S", "maxEl": 50}]})
            super().__init__(transport=httpx.MockTransport(answer), **k)
    monkeypatch.setattr(httpx, "AsyncClient", Fake)
    r = asyncio.run(passes.lookup("25544", "40.5", "-74"))
    assert seen[0].path.endswith("/25544/40.5/-74.0/0.0/2/40") and "2023-11-14 22:13:20 to 2023-11-14 22:18:20 UTC, from N to S" in passes.line(r["passes"][0])


def test_zero_is_a_valid_position():
    from mfs import passes
    assert passes.position("51.4779", None) == ("51.4779", "0") and passes.position("", "0.5") == ("0", "0.5")      # Greenwich, and the equator
    assert passes.position(None, "") == ("", "")                                                                    # not filled in


def test_a_saved_graph_can_be_read(tmp_path, known):
    from mfs import graphfile
    graphfile.arrange(known.nodes)
    graphfile.write_graph(tmp_path / "x.mtgx", known.nodes)
    (c,), notes = chain.read_graph(tmp_path / "x.mtgx")
    assert not notes and c.name == known.name and [(n.key, n.refs, n.short_name) for n in c.nodes] == [(n.key, n.refs, n.short_name) for n in known.nodes]


def test_only_this_user_can_call(maltego):
    import urllib.error
    import urllib.request
    base = maltego.base.rsplit("/", 1)[0]
    for url, h in ((base + "/x/seed", {}), (maltego.base + "/seed", {"Origin": "https://evil.example"}), (maltego.base + "/seed", {"Host": "evil.example"})):
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(urllib.request.Request(url, headers=h), context=maltego.tls)
        assert e.value.code == 403


def test_check_of_one_element_does_not_report_a_parent_that_it_cannot_see(maltego):
    """A user builds two elements by hand. The transform gets only the selected one."""
    ground = ("meteorstorm.SEG.GR", {"properties.meteorstorm.seg.gr": "SEG:GR:Ground:00", "short_name": "Ground", "description": "x", "parent": "PCE:TE:Terrestrial:00"})
    r = maltego.run("check_element", [ground])
    assert "0 fault(s)" in r["text"] and "Check This Graph" in r["text"] and results(r) == {"Advice"}
    r = maltego.run("check_graph", [ground])
    assert "select all (Ctrl+A)" in r["text"]
    assert results(r) == {"Fault"}          # the whole graph is there, so the parent is really absent
    assert not any(u.get("note") for u in r["updates"])

"""MISP in the harness: before function 01, as a source, and the full draft after the approval. The MISP is simulated, except in the test that only reads."""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
from dataclasses import replace
from pathlib import Path

import pytest

import conftest
import simulated_misp
from mfs import chain as ch, copilot, harness, misp, proposals, providers, settings, sources
from test_harness import ACT, ATT, DET, NAME, REPORT, RES, ROOT, SCOPE, THR, begin, clean, take  # noqa: F401
from test_copilot import ask, fake, ready, show  # noqa: F401  the simulated model
from simulated_model import call, text

STORED = misp.keystore.get
EVENT = {"info": "Outage of the Examplefield ground station", "date": "2026-12-01", "Tag": [{"name": "tlp:green"}], "Attribute": [
    {"type": "text", "value": t, "comment": "Report of the operator"} for t in REPORT.split("\n")] + [{"type": "link", "value": "https://example.org/report-1"}]}
RECORD = {"id": "7", "uuid": "11111111-2222-4333-8444-555555555555", "type": "scor-incidents", "value": "Examplefield outage", "description": "Synthetic record of a test.",
          "tag_name": 'misp-galaxy:scor-incidents="Examplefield outage"', "GalaxyElement": [{"key": "chain", "value": "99"}, {"key": "date", "value": "2026-12-01"}, {"key": "tlp", "value": "clear"}]}


@pytest.fixture
def server(monkeypatch):
    s = simulated_misp.SimulatedMisp(clusters=[RECORD])
    settings.write("misp", url=s.url)
    s.key = {"misp-read": simulated_misp.READ, "misp-write": simulated_misp.WRITE}
    monkeypatch.setattr(misp.keystore, "get", lambda n: s.key.get(n))
    yield s
    s.shutdown()
    settings._file().unlink(missing_ok=True)


def made():
    """A finished chain, made with the five functions."""
    begin()
    nodes = take(harness.submit(NAME, [], ROOT, "test"), [])
    harness.confirm(NAME, nodes)
    for r in (THR, ATT, DET, RES):
        nodes = take(harness.submit(NAME, nodes, r, "test"), nodes)
    harness.confirm(NAME, nodes)
    return nodes


def test_a_known_incident_is_found_before_function_01(server):
    server.keep(EVENT)
    server.keep({"info": "A different outage of a ground station", "Tag": []})
    harness.start("Examplefield outage of December 2026")
    harness.look_in_misp("Examplefield outage of December 2026")
    v = harness.view("Examplefield outage of December 2026", [])
    assert v["present"] == 0 and v["not_searched"] == "" and v["sourcing"]
    # the common words "outage" and "ground station" do not make a match
    assert [(x["kind"], x["title"]) for x in v["in_misp"]] == [("incident", "99 Examplefield outage"), ("event", EVENT["info"])]
    # a link finds the event too, when the name does not
    name = "Ground station outage"
    harness.start(name)
    harness.look_in_misp(name)
    assert harness.view(name, [])["in_misp"] == []
    sources.add(name, REPORT, "Report 1", "https://example.org/report-1")
    harness.look_in_misp(name)
    assert [x["title"] for x in harness.view(name, [])["in_misp"]] == [EVENT["info"]]
    assert server.writes == 0
    server.key.clear()
    harness.look_in_misp(name)
    v = harness.view(name, [])
    assert v["in_misp"] == [] and "No MISP key" in v["not_searched"]


def test_an_event_is_the_only_source_of_a_model(server, fake):
    number = server.keep(EVENT)["id"]
    name, g = "Examplefield outage", show([])
    c = ready("anthropic", g)
    copilot.move(c, g, "new", name)
    event = next(x["id"] for x in harness.state(name)["known"] if x["kind"] == "event")
    with pytest.raises(providers.ModelError):
        copilot.source(c, g, "misp", "an-event-that-was-not-shown")
    copilot.source(c, g, "misp", event)
    s, = sources.of(name)
    assert s["title"] == f"MISP event {number}: {EVENT['info']}" and s["kind"] == "misp" and s["url"] == "" and "The person opened the console software." in s["text"]
    copilot.move(c, g, "confirm")
    p = providers.current()
    assert copilot.need(c, g, p) == "graph"                        # the text of the event leaves the computer only after an approval
    copilot.approve(c, g, p, False, False)
    harness.submit(name, [], SCOPE, "test")
    copilot.move(c, g, "confirm")
    fake.script = lambda b: call("submit_step", **ROOT) if isinstance(b["messages"][-1]["content"], str) else text("Proposed.")
    o = next(e["offer"] for e in ask(copilot.load(c["id"]), g, "Do Function 01.") if e["t"] == "offer")
    made = next(x for x in proposals.waiting() if x["id"] == o["proposal"])
    nodes = [proposals.node(e, name) for e in made["elements"]]
    assert len(nodes) == 4 and all(x["source"] == "S1" and x["title"].startswith(f"S1: MISP event {number}") for n in nodes for x in n.sources)
    sent = json.dumps(fake.requests[0]["body"])
    assert "The person opened the console software." in sent and server.url not in sent and simulated_misp.READ not in sent
    assert server.writes == 0
    for x in sources.of(name):
        sources.drop(name, x["id"])


def test_the_mark_of_an_event(server):
    for mark, got in (("tlp:red", "RED"), ("tlp:amber+strict", "AMBER"), ("tlp:green", "")):
        e = server.keep(EVENT | {"Tag": [{"name": mark}], "info": f"Event {mark}"})
        assert sources.add_misp(NAME, e["uuid"], "event")["tlp"] == got
    a = EVENT["Attribute"][0] | {"Tag": [{"name": "tlp:red"}]}      # the mark of one attribute counts for the whole source
    e = server.keep(EVENT | {"Attribute": [a, *EVENT["Attribute"][1:]], "info": "One red attribute"})
    assert sources.add_misp(NAME, e["uuid"], "event")["tlp"] == "RED"


@pytest.mark.parametrize("version,reason", [(2, "has version 2"), (0, "does not have the METEORSTORM taxonomy")])
def test_a_different_taxonomy_stops(server, version, reason):
    server.version = version
    e = server.keep(EVENT)
    with pytest.raises(misp.MispError, match=reason):
        sources.add_misp(NAME, e["uuid"], "event")
    assert not sources.of(NAME)


def test_the_draft_holds_the_full_chain(server):
    nodes = made()
    # an open graph does not hold the rule, the playbook and the sources
    bare = [replace(n, rule={}, playbook={}, sources=[]) for n in nodes]
    full = harness.joined(NAME, bare)
    e = misp.draft_event(NAME, full, "amber", RECORD["tag_name"], harness.about(NAME))
    r = misp.send(e)
    assert (r["published"], r["distribution"], r["objects"], server.writes) == (False, "0", len(nodes), 1)
    got = misp.event(r["number"])
    assert {t["name"] for t in got["Tag"]} == {"tlp:amber", RECORD["tag_name"]} and got["Galaxy"]
    about = got["Attribute"][0]["value"]
    assert "Report 1" in about and "console software" in about and "confirmed by the user: true" in about and "sha256" in about
    assert {x["relationship_type"] for o in got["Object"] for x in o["ObjectReference"]} == {"belongs-to", "targets"}
    d = misp.compare(full, misp.elements_in(got))
    assert not d["different"] and not d["only_here"] and not d["only_misp"] and len(d["same"]) == len(nodes)
    # the comparison is not blind: a change of the rule, the playbook, a passage and a link in MISP is seen
    det = next(o for o in got["Object"] if any(a["object_relation"] == "rule" for a in o["Attribute"]))
    for a in det["Attribute"]:
        if a["object_relation"] in ("rule", "playbook", "passage"):
            a["value"] += " changed"
    det["ObjectReference"] = []
    (n, fields), = misp.compare(full, misp.elements_in(got))["different"]
    assert n.eten.tag == "DET" and fields == ["Rule", "Playbook", "Sources", "Targets"]


def test_an_ordinary_word_is_no_sign_of_the_same_incident():
    assert misp.special("Harrowmere Shipping false position (hypothetical)") == ["Harrowmere", "Shipping"]
    assert misp.special("volt typhoon campaign") == ["volt", "typhoon", "campaign"]      # typed without a capital letter: each word


def test_one_word_in_the_text_is_no_sign_of_the_same_incident(monkeypatch):
    """Error 205: "Survey" in the text of a record brought an unrelated real incident for the company Tarnfell Aerial Survey."""
    rec = lambda u, title: misp.Record(**({f: "" for f in misp.Record.__dataclass_fields__} | {"uuid": u, "title": title, "kind": "incident", "tags": []}))
    store = {"Tarnfell": [rec("a", "Tarnfell drone"), rec("b", "A report")], "Survey": [rec("b", "A report"), rec("c", "Another strike"), rec("d", "Surveyor lost")], "example.org/x": [rec("e", "By its link")]}
    monkeypatch.setattr(misp, "search", lambda q, *a, **k: store.get(q, []))
    assert misp.special("Tarnfell Aerial Survey lost control link (hypothetical)") == ["Tarnfell", "Survey"]
    assert {r.uuid for r in misp.same_incident("Tarnfell Aerial Survey lost control link (hypothetical)", ["https://www.example.org/x/"])} == {"a", "b", "e"}
    assert {r.uuid for r in misp.same_incident("survey")} == set()
    assert {r.uuid for r in misp.same_incident("Survey")} == {"b", "c", "d"}      # one word only: as before


def test_a_name_of_the_taxonomy_is_no_sign_of_the_same_incident(server, monkeypatch):
    """Each record holds PCE:OR:Orbital or a similar name, so "Kestrel Orbital" brought incidents that have nothing to do with it."""
    asked = []
    monkeypatch.setattr(misp, "search", lambda q, *a, **k: asked.append(q) or [])
    misp.same_incident("Kestrel Orbital ground station attack (hypothetical)")
    assert asked == ["Kestrel"]


def test_a_key_that_reads_only_cannot_send(server):
    server.key["misp-write"] = simulated_misp.READ
    with pytest.raises(misp.MispError, match="cannot add events"):
        misp.send(misp.draft_event("x", ch.library()[next(iter(ch.library()))].nodes, "clear"))
    assert server.writes == 0


@pytest.mark.parametrize("company", ["kestrel", "harrowmere", "tarnfell"])
def test_the_chain_of_a_real_run(server, company):
    """The chains that the product made of the two hypothetical companies: draft, read back, 0 differences."""
    replay = pytest.importorskip("replay", reason="the record of the real run is only on the computer of the author")
    record = replay.RECORD.parents[1] / company / "chain.json"
    if not record.is_file():
        pytest.skip("the record of the real run is not here")
    d = json.loads(record.read_text())
    c = ch._load(d["chain"])
    r = misp.send(misp.draft_event(c.name, c.nodes, "clear"))
    x = misp.compare(c.nodes, misp.elements_in(misp.event(r["number"])))
    assert not x["different"] and not x["only_here"] and not x["only_misp"] and len(x["same"]) == len(c.nodes) > 20
    print(f"{c.name}: {r['objects']} elements, {r['references']} links, 0 differences")


@pytest.mark.skipif(not (os.environ.get("MFS_TEST_MISP") and os.environ.get("MFS_TEST_MISP_STORED")), reason="no test MISP was given")
def test_a_record_is_found_in_the_real_misp(monkeypatch):
    """Reads only, with the key misp-read of the key store."""
    monkeypatch.setattr(misp.keystore, "get", STORED)
    u = misp.address(os.environ["MFS_TEST_MISP"])
    settings.write("misp", url=u, fingerprint=misp.certificate_of(u)[0])
    try:
        assert misp.server_info()["read_only"], "this key can write, so the test stops"
        harness.start("Cosmos 1408 debris")
        harness.look_in_misp("Cosmos 1408 debris")
        v = harness.view("Cosmos 1408 debris", [])
        print([(x["kind"], x["title"]) for x in v["in_misp"]], v["not_searched"])
        assert v["sourcing"] and v["present"] == 0 and any(x["kind"] == "incident" and "Cosmos 1408" in x["title"] for x in v["in_misp"])
        # the button Open it
        found = harness.find(next(x["title"] for x in v["in_misp"] if x["kind"] == "incident"))
        assert len(found) == 1 and len(harness.open_record(found[0]).nodes) == 14
        record = next(x["id"] for x in v["in_misp"] if x["kind"] == "incident")
        try:
            assert "Cosmos 1408" in misp.as_source(record, "incident")["text"]
        except misp.MispError as e:                 # an older taxonomy in this MISP: the product stops, and says why
            assert "of the METEORSTORM taxonomy" in str(e)
            print(e)
    finally:
        settings._file().unlink()


@pytest.fixture
def actions(server):
    """The real service with the two keys of the simulated MISP."""
    with socket.socket() as x:              # a free port. The next number can belong to another test that runs at the same time
        x.bind(("127.0.0.1", 0))
        port = str(x.getsockname()[1])
    code = f"import sys; from mfs import keystore; k = {server.key!r}; keystore.get = lambda n: k.get(n); sys.argv = ['mfs', 'service']; from mfs.__main__ import main; main()"
    p = subprocess.Popen([sys.executable, "-W", "ignore", "-c", code], cwd=conftest.ROOT, env=os.environ | {"MFS_PORT": port}, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    c = conftest.Client()
    c.base = c.base.replace(os.environ["MFS_PORT"], port, 1)
    for _ in range(80):
        try:
            c.call("/seed")
            break
        except urllib.error.HTTPError:
            break
        except OSError:
            time.sleep(0.2)
    yield c
    p.terminate()
    p.wait(10)


def test_send_draft_and_compare_in_maltego(server, actions):
    nodes = made()
    harness.look_in_misp(NAME)
    harness._keep(NAME, known=[{"title": "99 Examplefield outage", "id": RECORD["uuid"], "kind": "incident", "number": "7", "date": "", "tag": RECORD["tag_name"]}])
    yes = {"elements": {n.key: "" for n in nodes}, "tlp": {"amber": ""}, "record": {"0": ""}}
    r = actions.run("misp_send", nodes)
    assert [len(x["options"]) for x in r["prompts"][0]["controls"]] == [5, len(nodes), 2] and "Nothing was sent" in r["text"] and server.writes == 0
    server.version = 2
    assert "has version 2" in actions.run("misp_send", nodes, answers=[yes])["text"] and server.writes == 0
    server.version = 3
    r = actions.run("misp_send", nodes, answers=[yes])
    assert f"{len(nodes)} elements" in r["text"] and "not published" in r["text"] and server.writes == 1, r["text"]
    e = server.events["1"]
    assert RECORD["tag_name"] in [t["name"] for t in e["Tag"]] and "Record of the work" == e["Attribute"][0]["comment"]
    r = actions.run("misp_compare", nodes)
    assert f"{len(nodes)} same, 0 different, 0 only here, 0 only in MISP" in r["text"], r["text"]


def test_a_second_organisation_gets_the_same_chain(server, actions):
    """Draft, then the person sets the distribution and publishes in MISP, then the other organisation reads. Before that it sees nothing."""
    nodes = made()
    full = harness.joined(NAME, nodes)
    r = misp.send(misp.draft_event(NAME, full, "green", "", harness.about(NAME)))
    mine, server.key["misp-read"] = server.key["misp-read"], simulated_misp.OTHER
    assert misp.search("Test outage") == [] and misp.stored_chain(NAME)[0] is None
    with pytest.raises(misp.MispError):
        misp.event(r["uuid"])
    e = server.events[r["number"]]
    e["distribution"], e["published"] = "1", True                # the person, in MISP
    assert [x.uuid for x in misp.search("Test outage")] == [r["uuid"]]
    theirs, where, event = misp.stored_chain(NAME)
    d = misp.compare(full, theirs.nodes)
    assert len(d["same"]) == len(nodes) and not d["different"] and not d["only_here"]
    # the whole element, not only the fields of the comparison
    for a in full:
        b = theirs.get(a.key)
        assert (a.target_type, a.source, a.phase, a.subsystem, a.rule.get("text", "").strip(), a.playbook.get("text", "").strip(), sorted(a.refs)) == (b.target_type, b.source, b.phase, b.subsystem, b.rule.get("text", ""), b.playbook.get("text", ""), sorted(b.refs))
    assert misp.sharing(event)[0] == "SHARED" and misp.closed_parts(event) == 0
    # an element with its own closed setting does not reach the other organisation, and the sender gets a warning
    server.key["misp-read"] = mine
    e["Object"][0]["distribution"] = "0"
    r = actions.run("misp_compare", nodes)
    assert "SHARED" in r["text"] and "1 element(s) have their own setting" in r["text"] and "TLP:GREEN" in r["text"]


def test_a_passage_keeps_the_element_that_it_is_about(server):
    """One passage for two waypoints, and a title with the sign that divides the comment."""
    c = ch.Chain(NAME, harness.joined(NAME, made()))
    n = next(n for n in c.nodes if n.eten.tag == "ATT")
    p = {"title": "S1: Report | Operator", "url": "https://example.org/1", "source": "S1", "passage": "The same words.", "standing": "Confirmed"}
    mine = [replace(x, sources=[p | {"about": "SEG:GR:Ground:00"}, p | {"about": "AST:SW:Software:00"}, p | {"passage": "Other words."}]) if x is n else x for x in c.nodes]
    got = misp.elements_in(misp.event(misp.send(misp.draft_event(c.name, mine, "clear"))["number"]))
    order = lambda rows: sorted(rows, key=lambda s: (s["passage"], s.get("about", "")))
    a, b = next(x for x in mine if x.key == n.key), next(x for x in got if x.key == n.key)
    assert order(a.sources) == order(b.sources) and not misp.compare(mine, got)["different"]
    b.sources[0]["about"] = "PCE:TE:Terrestrial:00"
    assert misp.compare(mine, got)["different"][0][1] == ["Sources"]


def test_an_event_opens_as_a_chain(server, actions):
    nodes = made()
    r = misp.send(misp.draft_event(NAME, harness.joined(NAME, nodes), "green"))
    e = ("meteorstorm.MISPEvent", {"properties.mispevent": "x", "kind": "event", "event_id": r["number"], "uuid": r["uuid"]})
    out = actions.run("misp_open_chain", [e])
    assert "It was not replaced" in out["text"] and f"{len(nodes)} elements" in out["text"], out["text"]
    ch.forget(NAME)
    out = actions.run("misp_open_chain", [e])
    assert "not replaced" not in out["text"] and ".mtgx" in out["text"], out["text"]
    got = ch.find(NAME)
    assert {n.key for n in got.nodes} == {n.key for n in nodes} and any(n.rule and n.playbook and n.sources for n in got.nodes)
    plain = server.keep(EVENT)
    e[1].update(event_id=plain["id"], uuid=plain["uuid"])
    assert "no METEORSTORM chain" in actions.run("misp_open_chain", [e])["text"]


def test_draft_and_shared_are_different_words():
    e = lambda d, p: {"distribution": str(d), "published": p, "Orgc": {"name": "Halcyon"}, "Object": []}
    assert [misp.sharing(e(d, p))[0] for d, p in ((0, False), (0, True), (1, False), (1, True), (4, True))] == ["DRAFT", "PUBLISHED, NOT SHARED", "OPEN DRAFT", "SHARED", "SHARED"]
    assert misp.sharing(e(0, False))[1].startswith("only Halcyon")
    warns = {(m, d): bool(misp.mark_against_distribution(m, e(d, True))) for m in ("CLEAR", "GREEN", "AMBER", "AMBER+STRICT", "RED", "") for d in range(5)}
    assert [k for k, v in warns.items() if not v] == [("CLEAR", d) for d in range(5)] + [("GREEN", d) for d in (0, 1, 2, 4)] + [("AMBER", 0), ("AMBER+STRICT", 0)]


def test_the_user_reads_everything_before_it_is_sent(server, actions):
    nodes = made()
    r = actions.run("misp_send", nodes)                          # the window is closed: nothing is sent
    for t in ("WHAT      One event", "READ IT", f"WHERE     {server.url}", "It is not shared", "NOT SIGNED: the Lead Analyst did not read it", "Nothing was sent"):
        assert t in r["text"], (t, r["text"])
    asked = json.dumps(r["prompts"][0], ensure_ascii=False)      # an open window covers the Output window: the same lines are in the window
    for t in ("WHAT      One event", "READ IT", f"WHERE     {server.url}", "It is not shared", "NOT SIGNED: the Lead Analyst did not read it", "NEXT"):
        assert t in asked, (t, asked[:900])
    f = Path(r["text"].split("is in this file: ")[1].split("\n")[0])
    shown, sent = f.read_text(), json.loads(misp.draft_event(NAME, harness.joined(NAME, nodes), "amber", "", harness.about(NAME)).to_json())
    for a in [*sent["Attribute"], *(a for o in sent["Object"] for a in o["Attribute"])]:
        assert a["value"] in shown
    assert f.stat().st_mode & 0o777 == 0o600 and server.writes == 0
    assert "NOT SIGNED" in sent["Attribute"][0]["value"]


def test_the_signature_is_for_exactly_these_elements():
    from mfs import agents
    nodes = harness.joined(NAME, made())
    passed = lambda ns: {"verdict": "PASS", "sha256": agents.seal(ns), "model": "test", "date": "2026-12-27"}
    harness.keep_review(NAME, "reviewer", passed(nodes) | {"verdict": "FIX", "findings": [{"severity": "FIX"}, {"severity": "NOTE"}]})
    assert harness.signature(NAME, nodes) == "NOT SIGNED: the Lead Analyst did not read it. The Chain Reviewer: FIX, 1 correction(s) asked."
    harness.keep_review(NAME, "lead", passed(nodes) | {"verdict": "RETURN"})
    assert "NOT SIGNED: the Lead Analyst gave the verdict RETURN" in harness.signature(NAME, nodes)
    harness.keep_review(NAME, "lead", passed(nodes))
    assert harness.signature(NAME, nodes).startswith("SIGNED") and harness.signature(NAME, nodes[:-1]).startswith("NOT SIGNED")
    assert "SIGNED by" in harness.about(NAME, nodes) and "NOT SIGNED" in harness.about(NAME, nodes[:-1])


def test_a_chain_over_the_limit_goes_complete(server, actions):
    """Maltego gives 24 elements. The draft and the comparison hold all of them."""
    c = next(x for x in ch.library().values() if len(x.nodes) > 10)
    used = {n.eten.ordinal for n in c.nodes}                    # an earlier test can leave elements in this chain
    free = [f"{i:02}" for i in range(40, 100) if f"{i:02}" not in used]
    more = [replace(c.nodes[-1], eten=replace(c.nodes[-1].eten, ordinal=i), chain="Test large chain") for i in free[:27 - len(c.nodes)]]
    nodes = [replace(n, chain="Test large chain") for n in c.nodes] + more
    ch.remember(ch.Chain("Test large chain", nodes))
    first = nodes[:24]
    r = actions.run("misp_send", first, answers=[{"elements": {n.key: "" for n in nodes}, "tlp": {"clear": ""}}])
    assert len(r["prompts"][0]["controls"][1]["options"]) == 27 and "27 elements" in r["text"], r["text"]
    assert "27 same, 0 different, 0 only here, 0 only in MISP" in actions.run("misp_compare", first)["text"]

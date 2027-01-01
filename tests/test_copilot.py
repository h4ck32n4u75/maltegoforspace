"""The copilot with a simulated model service in three formats. No question leaves this computer, and no key is read."""
import json
import os
import re
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from mfs import chain as ch, coach, copilot, desktop, keystore, live, proposals, providers, settings
from mfs.texts import COPILOT_NAME, table
from simulated_model import Simulated, call, text

SERVER = Simulated()
os.environ["MFS_MODEL_TEST_URL"] = SERVER.url
os.environ["MFS_NO_DESKTOP"] = "1"
os.environ["MFS_BROWSER"] = os.path.join(os.environ["MFS_STATE"], "browser.txt")
KINDS = {"anthropic": ("claude-opus-5-6", ""), "compatible": ("model-a", SERVER.url + "/v1x"), "local": ("small:1b", SERVER.url)}


@pytest.fixture(autouse=True)
def fake(monkeypatch):
    SERVER.requests.clear()
    SERVER.script = None
    SERVER.show = {"capabilities": ["completion", "tools"], "model_info": {"x.context_length": 32768}}
    monkeypatch.setattr(keystore, "get", lambda n: "" if n == "model-compatible" else pytest.fail(f"the key {n} was read"))
    settings.write("model", provider="", tokens=100000, roles={})
    for p in proposals.waiting():
        proposals.close(p["id"], [])
    live.GRAPHS.clear()
    copilot._known.clear()
    for f in copilot._folder().glob("*.json"):
        f.unlink()
    return SERVER


def big():
    return next(c for c in ch.library().values() if len(c.nodes) > 16)


class Entity:
    def __init__(self, i, n):
        from mfs import graphfile
        self.maltego_entity_id, self.TYPE_NAME = i, n.eten.element.type_id
        self.p = graphfile.values(n)
        self.value = n.key

    def get_properties(self):
        return {k: type("P", (), {"value": v}) for k, v in self.p.items()}


class Graph:
    def __init__(self, nodes, links=(), start=""):
        self.entities, self.links = [Entity(f"{start}e{i}", n) for i, n in enumerate(nodes)], links


def show(nodes=None, gid="g1", start=""):
    return live.update(gid, Graph(nodes if nodes is not None else big().nodes, start=start))


def ready(kind="anthropic", g=None, amber=False, with_misp=False):
    p = providers.choose(kind, *KINDS[kind])
    c = copilot.of_graph(g)
    if g:
        copilot.approve(c, g, p, amber, with_misp)
    return c


def ask(c, g, q="What is this?", selected=()):
    got = []
    copilot.ask(c, g, q, list(selected), got.append)
    return got


@pytest.mark.parametrize("kind", list(KINDS))
def test_each_provider_streams_and_calls_functions(fake, kind):
    g = show()
    c = ready(kind, g)
    got = ask(c, g, selected=["Stored data (AST:DA:Data:00)"])
    kinds = [e["t"] for e in got]
    assert kinds.count("text") > 3 and "call" in kinds and kinds[-1] == "done"
    assert "SIMULATED" in got[-1]["text"] and got[-1]["calls"] == ["check_graph"] and got[-1]["tokens"] > 0
    assert "Selected now: Stored data" in json.dumps(fake.requests[0]["body"])
    ask(c, g, "Propose a detection.") if kind != "local" else None
    if kind == "anthropic":
        a, b, d = (r["body"]["messages"] for r in fake.requests[:3])
        assert b[:1] == a and d[:3] == b[:3] and b[1]["content"][0]["type"] == "thinking", "the conversation was changed"
        assert "graph_data" not in d[-1]["content"], "the same graph was sent two times"
        assert fake.requests[0]["body"]["fallbacks"] == "default" and fake.requests[0]["body"]["tools"][0]["eager_input_streaming"]


@pytest.mark.parametrize("kind", list(KINDS))
def test_proposal_and_accept(fake, kind):
    g = show()
    c = ready(kind, g)
    got = ask(c, g, "Propose a detection for this threat.")
    o = next(e["offer"] for e in got if e["t"] == "offer")
    assert o["elements"][0]["short_name"] == "Simulated detection" and len(proposals.waiting()) == 1
    assert copilot.load(c["id"])["offers"][o["id"]]["state"] == "open"

    def maltego():
        import time
        while not g.queue:
            time.sleep(.01)
        for n, x in live.take(g):
            g.done[n] = "added " + x["elements"][0]["name"]
    threading.Thread(target=maltego, daemon=True).start()
    assert "AN:DET" in copilot.accept(copilot.load(c["id"]), g, o["id"])
    assert copilot.load(c["id"])["offers"][o["id"]]["state"] == "done"
    with pytest.raises(providers.ModelError):
        copilot.accept(copilot.load(c["id"]), g, o["id"])


def test_the_live_link_adds_the_element(maltego, fake):
    """The whole way, with the real service: link, window, question, accept, element with links on the graph."""
    c = next(x for x in ch.library().values() if len(x.nodes) > 16 and any(n.eten.tag == "THR" for n in x.nodes))
    settings.write("model", provider="anthropic", anthropic={"model": "claude-opus-5-6"})
    r = maltego.run("copilot_link", c.nodes)
    assert not r["entities"] and not r["text"], "the link must be quiet"
    maltego.run("ask_copilot", c.nodes[:1])
    url = Path(os.environ["MFS_BROWSER"]).read_text()

    def post(path, d=None, raw=False):
        q = urllib.request.Request(url + path, json.dumps(d or {}).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(q, timeout=30) as a:
            t = a.read().decode()
        return t if raw else json.loads(t)
    get = lambda p: json.loads(urllib.request.urlopen(url + p, timeout=20).read())
    s = get("state")
    assert s["graph"]["count"] == len(c.nodes) and s["need"] == "graph" and not s["shared"] and len(s["steps"]) == 3
    assert "did not approve" in post("ask", {"question": "x"}, raw=True) and not fake.requests
    post("approve", {})
    lines = [json.loads(l) for l in post("ask", {"question": "Propose a detection."}, raw=True).splitlines()]
    o = next(l["offer"] for l in lines if l["t"] == "offer")
    assert lines[-1]["t"] == "done" and get("state")["shared"]
    got = {}
    t = threading.Thread(target=lambda: got.update(post("accept", {"id": o["id"], "keys": [e["name"] for e in o["elements"]]})))
    t.start()
    while t.is_alive():
        r = maltego.run("copilot_link", c.nodes)
        if r["entities"]:
            new = r
        t.join(.2)
    assert "Simulated detection" in got["text"]
    assert [e["type"] for e in new["entities"]] == ["meteorstorm.AN.DET"] and new["links"], new
    assert "Accepted by you" in new["entities"][0]["props"]["origin"]
    post("stopshare")
    assert get("state")["need"] == "graph"
    page = urllib.request.urlopen(url, timeout=20).read().decode()
    assert COPILOT_NAME in page and "NONCE" not in page and "TEXTS" not in page
    with pytest.raises(urllib.error.HTTPError):
        urllib.request.urlopen(url[:-5] + "/state", timeout=5)
    q = urllib.request.Request(url + "state", headers={"Origin": "https://example.com"})
    with pytest.raises(urllib.error.HTTPError):
        urllib.request.urlopen(q, timeout=5)


def test_nothing_leaves_without_approval(fake):
    g = show()
    c = copilot.of_graph(g)
    with pytest.raises(providers.ModelError, match="Choose a language model"):
        ask(c, g)
    providers.choose("anthropic", *KINDS["anthropic"])
    with pytest.raises(providers.ModelError, match="did not approve"):
        ask(c, g)
    ready("anthropic", g)
    providers.choose("compatible", *KINDS["compatible"])        # another service needs a new approval
    with pytest.raises(providers.ModelError, match="did not approve"):
        ask(copilot.of_graph(g), g)
    assert not fake.requests


def test_tlp(fake):
    red = [*big().nodes]
    red[0] = proposals.node(proposals.plain(red[0]) | {"description": "Secret TLP:RED"}, red[0].chain)
    g = show(red)
    c = ready("anthropic", g)
    with pytest.raises(providers.ModelError, match="TLP:RED"):
        ask(c, g)
    with pytest.raises(providers.ModelError, match="TLP:RED"):
        ask(c, show(), "Is this TLP:RED?")
    assert not fake.requests
    g = show(red)
    c = ready("local", g)
    assert ask(c, g)[-1]["t"] == "done", "a model on this computer can read it"
    g = show()                                                  # the red element is gone, but the conversation had it
    c = ready("anthropic", g)
    n = len(fake.requests)
    with pytest.raises(providers.ModelError, match="TLP:RED"):
        ask(copilot.of_graph(g), g)
    amber = [*big().nodes]
    amber[0] = proposals.node(proposals.plain(amber[0]) | {"description": "TLP:AMBER"}, amber[0].chain)
    g = show(amber, "g2", "x")
    c = ready("anthropic", g)
    with pytest.raises(providers.ModelError, match="TLP:AMBER"):
        ask(c, g)
    assert len(fake.requests) == n
    assert ask(ready("anthropic", g, amber=True), g)[-1]["t"] == "done"


def test_local_means_this_computer(fake):
    with pytest.raises(providers.ModelError, match="not on this computer"):
        providers.choose("local", "small:1b", "https://example.org")
    fake.show = {"remote_host": "https://ollama.com", "capabilities": ["tools"]}
    with pytest.raises(providers.ModelError, match="cloud"):
        providers.choose("local", *KINDS["local"])
    assert providers.Local("", fake.url).models() == ["small:1b"]
    assert providers.Compatible("model-a", "http://127.0.0.1:1/v1").leaves
    with pytest.raises(providers.ModelError, match="https"):
        providers.choose("compatible", "model-a", "http://example.org/v1")


def test_model_without_functions(fake):
    fake.show = {"capabilities": ["completion"]}
    g = show()
    c = ready("local", g)
    fake.script = lambda b: text("Only an answer.")
    assert ask(c, g)[-1]["text"] == "Only an answer." and "tools" not in fake.requests[0]["body"]
    c = ready("compatible", g)
    fake.script = lambda b: (400, {"error": "this model does not support tools"}) if b.get("tools") else text("Only an answer.")
    got = ask(c, g)
    assert any("cannot use functions" in e.get("text", "") for e in got) and got[-1]["text"] == "Only an answer."
    assert providers.current().functions is False


def test_threat_as_target_is_corrected(fake):
    g = show()
    c = ready("local", g)
    t = next(n for n in big().nodes if n.eten.tag == "THR")
    turns = iter([{"text": "", "calls": [("propose_elements", {"chain": big().name, "reason": "x.", "elements": [
        {"name": "AN:DET:Detection Signature:77", "short_name": "D", "description": "d", "parents": [t.key]}]})]}, text("")])
    fake.script = lambda b: next(turns)
    got = ask(c, g, "Add a detection for this threat.")
    o = next(e["offer"] for e in got if e["t"] == "offer")
    assert o["elements"][0]["targets"] == list(t.targets) and t.key in o["reason"] and "card below" in got[-1]["text"]


def test_small_model_gets_the_check_with_the_question(fake):
    """A small model said that a chain with four gaps is complete. It did not call the check."""
    fake.script = lambda b: text("ok")
    g = show()
    c = ready("local", g)
    ask(c, g, "Is this chain complete?")
    sent = fake.requests[0]["body"]["messages"][-1]["content"]
    assert "Result of the METEORSTORM check" in sent and all(f.text in sent for f in ch.check(big().nodes)[:12])
    ask(c, g, "And now?")
    assert "Result of the METEORSTORM check" in fake.requests[1]["body"]["messages"][-1]["content"]


def test_model_reads_only_the_approved_graph(fake):
    g = show()
    other = ch.Chain("Other private chain", big().nodes[:3])
    ch.remember(other)
    c = ready("anthropic", g)
    steps = iter([{"calls": [("check_graph", {"source": "Other private chain"}), ("search_misp", {"words": "x"}), ("read_graph", {"source": "Other private chain"}),
                             ("propose_elements", {"chain": "Other private chain", "elements": [], "reason": 5}), ("show_on_graph", {"what": "chain", "element": "x"})]}, text("ok")])
    fake.script = lambda b: next(steps)
    ask(c, g)
    r = fake.requests[1]["body"]["messages"][-1]["content"]
    assert [x["chain"] for x in json.loads(r[0]["content"])] == [big().name] and all(x["is_error"] for x in r[1:]) and not proposals.waiting()


@pytest.mark.parametrize("script,reason", [
    (lambda b: (401, {"type": "error", "error": {"type": "authentication_error", "message": "x"}}), "refused the key"),
    (lambda b: (404, {"type": "error", "error": {"type": "not_found_error", "message": "x"}}), "was not found"),
    (lambda b: (529, {"type": "error", "error": {"type": "overloaded_error", "message": "x"}}), "did not accept"),
    (lambda b: {"text": "", "stop": "refusal"}, "declined"),
    (lambda b: {"calls": [("propose_elements", {})], "stop": "max_tokens"}, "cut off"),
    (lambda b: text(""), "no text")])
def test_each_failure_has_a_reason(fake, script, reason):
    g = show()
    c = ready("anthropic", g)
    fake.script = script
    with pytest.raises(providers.ModelError, match=reason):
        ask(c, g)
    kept = copilot.load(c["id"])
    assert kept["messages"] == [] and kept["show"] == [] and kept["sent"] == {}, "a failed question stays in the conversation"


def test_limits(fake):
    g = show()
    c = ready("anthropic", g)
    settings.write("model", tokens=1000)
    with pytest.raises(providers.ModelError, match="limit"):
        ask(c, g)
    assert not fake.requests
    settings.write("model", tokens=20000)
    fake.script = lambda b: call("check_graph", source="x")
    with pytest.raises(providers.ModelError, match="limit"):
        ask(c, g)
    assert len(fake.requests) < copilot.ROUNDS and copilot.load(c["id"])["tokens"] > 0


def test_conversation_of_each_graph(fake):
    g = show()
    c = ready("anthropic", g)
    ask(c, g)
    live.GRAPHS.clear()
    copilot._known.clear()
    again = show(gid="after a restart")                         # the same entities, a new identity of the graph
    assert copilot.of_graph(again)["id"] == c["id"] and copilot.need(copilot.of_graph(again), again, providers.current()) == ""
    assert copilot.of_graph(show(big().nodes[:4], "g3", "other"))["id"] != c["id"]
    n = len(fake.requests)
    changed = show([*big().nodes[:-1]], "after a restart")
    ask(copilot.of_graph(changed), changed, "And now?")
    last = fake.requests[n]["body"]["messages"][-1]["content"]
    assert "Removed from the graph" in last and last.count("\n") < 8
    copilot.forget(changed)
    assert copilot.of_graph(changed)["id"] != c["id"]


def test_new_chain_from_an_empty_graph(fake):
    c = ready("anthropic", None)
    assert [s["id"] for s in copilot.steps(c, None)] == ["new_incident", "example", "learn"]
    E = lambda n, s, **k: {"name": n, "short_name": s, "description": s + ".", **k}
    rows = [E("PCE:TE:Terrestrial:00", "Land"), E("SEG:GR:Ground:00", "Station", parents=["PCE:TE:Terrestrial:00"]),
            E("SVC:CP:Control Plane:00", "Control", parents=["SEG:GR:Ground:00"]), E("AST:DA:Data:00", "Accounts", parents=["SVC:CP:Control Plane:00"])]
    short = iter([call("propose_elements", chain="New one", elements=rows[:2], reason="x"), call("propose_elements", chain="New one", elements=rows, reason="x"), text("Proposed.")])
    fake.script = lambda b: next(short)
    got = ask(c, None, "Start a chain")
    assert "has no SVC" in json.dumps(fake.requests[1]["body"]["messages"][-1])
    o = next(e["offer"] for e in got if e["t"] == "offer")
    t = copilot.accept(copilot.load(c["id"]), None, o["id"])
    assert "new one.mtgx" in t and ch.find("New one")
    g = show(ch.find("New one").nodes, "n1", "n")
    seen = []
    for tag, add in (("THR", "AN:THR:Threat:00"), ("ATT", "AN:ATT:Attack Path:00"), ("DET", "AN:DET:Detection Signature:00"), ("RES", "x")):
        s = [x["id"] for x in copilot.steps(copilot.new(), g)]
        seen.append(s[0])
        if add != "x":
            nodes = [n for n in g.data.chains[0].nodes] + [proposals.node(E(add, tag, targets=["AST:DA:Data:00"]), "New one")]
            g = show(nodes, "n1", "n")
    assert seen == ["add_THR", "add_ATT", "add_DET", "add_RES"]


def test_coach(fake, monkeypatch):
    n = lambda k, **v: proposals.node({"name": k, "short_name": k.split(":")[2], **v}, "")
    a, b = n("PCE:TE:Terrestrial:00"), n("SEG:GR:Ground:00")
    coach.go(0, 1)
    assert coach.check()[0] is False
    show()                                                      # not the example: 22 entities are necessary
    ex = next(c for c in ch.library().values() if len(c.nodes) >= 22)
    show(ex.nodes, "ex", "s")
    assert coach.check()[0] and coach.state()["step"] == 2
    coach.go(0, 3)
    i = next(i for i, x in enumerate(ex.nodes) if x.short_name == "Network Management Plane")
    monkeypatch.setattr(desktop, "selection", lambda: {"graph": "", "ids": [f"se{i + 1}"]})
    assert not coach.check()[0]
    monkeypatch.setattr(desktop, "selection", lambda: {"graph": "", "ids": [f"se{i}"]})
    assert coach.check()[0]
    coach.go(0, 7)
    show([a], "mine", "m")
    assert not coach.check()[0]
    g = Graph([a, b], [type("L", (), {"source_id": "me0", "target_id": "me1"})], "m")
    live.update("mine", g)
    assert coach.check()[0] and coach.check()[0] and not coach.check()[0], "Ground, the arrow, and then the red dot"
    g.entities[1].p["check_result"] = "Fault"
    live.update("mine", g)
    assert coach.check()[0] and not coach.check()[0]
    g.entities[1].p |= {"parent": "PCE:TE:Terrestrial:00", "check_result": "Good"}
    g.entities[0].p["description"] = "x"
    live.update("mine", g)
    assert all(coach.check()[0] for _ in range(3))
    for guide in table()["guides"]:
        for s in guide["steps"]:
            assert s["check"][0] == "confirm" or s["no"]


def test_no_company_name_for_the_user(maltego):
    """No model or company name in a menu, an entity type, an icon or a text. The providers have their own names."""
    from mfs import entities
    seen = json.dumps(maltego.call("/transforms")) + json.dumps([(s.title, s.plural, s.description, s.icon) for s in entities.specs().values() if s.type_id != "meteorstorm.ClaudeAnswer"])
    seen += json.dumps({k: v for k, v in table().items() if not k.startswith(("provider_", "place_"))})
    assert not re.search("anthropic|claude|openai's|gpt-|gemini|mistral|deepseek|qwen", seen.replace("meteorstorm.ClaudeAnswer", ""), re.I)


def test_old_key_gets_its_new_name(monkeypatch):
    monkeypatch.undo()
    box = {"anthropic": "sk-ant-old"}
    class B:
        get_password = staticmethod(lambda a, n: box.get(n))
        set_password = staticmethod(lambda a, n, v: box.update({n: v}))
        delete_password = staticmethod(lambda a, n: box.pop(n))
    monkeypatch.setattr(keystore, "_backend", lambda: B)
    assert keystore.get("model-anthropic") == "sk-ant-old" and box == {"model-anthropic": "sk-ant-old"}


def test_accept_window_and_share(maltego):
    c = big()
    new = proposals.node({"name": "AN:DET:Detection Signature:77", "short_name": "By hand", "description": "x", "targets": [next(n.key for n in c.nodes if n.eten.layer == "AST")]}, c.name)
    proposals.add(c.name, [new], "a reason", "test")
    r = maltego.run("accept_proposed", c.nodes[:1], answers=[{"elements": {new.key: True}}])
    assert [e["type"] for e in r["entities"] if e["type"].endswith("DET")], r["text"]
    r = maltego.run("share_graph", c.nodes, answers=[{"yes": True}])
    assert "Shared" in r["text"] and proposals.shared()


def test_two_graphs_do_not_change_places(fake, monkeypatch):
    from mfs import copilot_page as page
    monkeypatch.setattr(page, "_front", "")
    monkeypatch.setattr(page, "_since", 0.0)
    monkeypatch.setattr(page.live, "FRESH", 600)           # a busy computer needs more than 12 seconds for these steps
    settings.write("model", provider="compatible", model="model-a", address=SERVER.url + "/v1x")
    show(gid="one")
    assert page._graph().id == "one"
    first = page._state()["conversation"]
    page._answer("approve", {"conversation": first})
    show(big().nodes[:1], "two", "b")
    assert page._graph().id == "two"                       # the user connected it now
    for _ in range(3):
        show(gid="one")                                    # the first graph reports again, as each 3 seconds
        assert page._graph().id == "two" and not page._state()["shared"]
        show(big().nodes[:1], "two", "b")
        assert page._graph().id == "two"
    second = page._state()["conversation"]
    assert first != second
    for path in ("approve", "accept", "pin", "new"):       # a click on the graph that is no longer in front does nothing
        with pytest.raises(providers.ModelError):
            page._answer(path, {"conversation": first})
    assert not page._state()["shared"] and copilot.load(first)["approved"]
    page._answer("stopshare", {"conversation": first})     # to stop is always possible
    assert not copilot.load(first)["approved"]


def test_a_finished_conversation_is_not_used_again(fake, monkeypatch):
    c = copilot.of_graph(None)
    monkeypatch.setattr(copilot.harness, "state", lambda n: {"kind": "record"} if n == "a record" else {"kind": "new"} if n else None)
    c["incident"] = "a new incident"
    copilot.save(c)
    copilot._known.clear()
    assert copilot.of_graph(None)["id"] == c["id"]         # a new incident without a graph goes on after a restart
    c["incident"] = "a record"
    copilot.save(c)
    assert copilot.of_graph(None)["id"] == c["id"]         # the card stays until the graph is connected
    copilot.of_graph(show())
    assert copilot.of_graph(None)["id"] != c["id"]
    copilot._known.clear()
    assert copilot.of_graph(None)["id"] != c["id"]         # and after a restart


def test_the_key_window_says_what_it_did(monkeypatch):
    import subprocess
    monkeypatch.setattr(desktop, "x11", lambda: True)
    monkeypatch.setattr(desktop, "_gtk", lambda: "python")
    for code, said in ((0, "stored"), (3, "closed"), (1, "")):
        monkeypatch.setattr(subprocess, "run", lambda *a, code=code, **k: subprocess.CompletedProcess(a, code))
        assert desktop.key_window("n2yo") == said


def test_a_graph_over_the_limit_of_maltego_is_never_called_complete():
    nodes = big().nodes[:16]
    assert not show(nodes).data.part
    many = (nodes * 2)[:live.MOST]
    g = show(many, gid="g2")
    assert g.data.part and copilot.function(copilot.of_graph(g), g) is None
    assert "at most 24" in copilot._findings(g) and "no gap" not in copilot._findings(g) and "NOT complete" not in copilot._findings(g)
    settings.write("model", provider="anthropic")
    assert not [s for s in copilot.steps(copilot.of_graph(g), g) if s["id"].startswith(("add_", "cover", "repair", "complete"))]

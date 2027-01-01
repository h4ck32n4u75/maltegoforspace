"""The token meter: the count is the count of the service, for each function and each agent, and the user decides before the limit is passed."""
import json
import threading
import time

import pytest

from mfs import copilot, copilot_page, harness, live, meter, providers, settings
from simulated_model import call, text
from test_copilot import ask, fake  # noqa: F401  the simulated model: 120 tokens for each request
from test_harness import ATT, DET, NAME, REPORT, RES, ROOT, SCOPE, THR, clean, finished, lead, replies, review, take  # noqa: F401

rows = lambda: {r["part"]: r["tokens"] for r in meter.view(NAME)["rows"]}


def begin(fake):
    p = providers.choose("compatible", "model-a", fake.url + "/v1x")
    c = copilot.of_graph(None)
    copilot.move(c, None, "new", NAME)
    copilot.source(c, None, "text", REPORT)
    copilot.move(c, None, "confirm")
    copilot.approve(c, None, p, False, False)
    return c


def step(fake, form):
    fake.script = lambda b: call("submit_step", **form) if b["messages"][-1]["role"] == "user" else text("Proposed.")


def test_the_count_is_the_count_of_the_service(fake):
    c = begin(fake)
    assert meter.view(NAME) == {"rows": [], "total": 0, "limit": 0, "partial": False}
    step(fake, SCOPE)
    ask(copilot.load(c["id"]), None, "Do step 1.")
    copilot.move(copilot.load(c["id"]), None, "confirm")
    fake.script = lambda b: call("submit_step", **ROOT) | {"stop": "length"}             # a request that fails also used tokens
    with pytest.raises(providers.ModelError, match="cut off"):
        ask(copilot.load(c["id"]), None, "Do Function 01.")
    step(fake, ROOT | {"elements": []})
    ask(copilot.load(c["id"]), None, "Do Function 01.")
    assert rows() == {"0": 120 * len(fake.requests)} and len(fake.requests) >= 4
    assert copilot.load(c["id"])["tokens"] == meter.total(NAME) == 120 * len(fake.requests)


def test_each_agent_and_the_questions_after_function_05(fake):
    nodes = finished()
    providers.choose("compatible", "model-a", fake.url + "/v1x")
    c = copilot.of_graph(None) | {"incident": NAME}
    copilot.save(c)
    copilot.approve(c, None, providers.current(), False, False)
    fake.requests.clear()
    say = lambda e: None
    fake.script = replies("submit_review", [review(nodes, verdict="PASS"), review(nodes)])         # the first form is refused
    copilot.ask_agent(copilot.load(c["id"]), None, "reviewer", say)
    fake.script = lambda b: call("submit_lead_review", **lead()) | {"stop": "length"}
    with pytest.raises(providers.ModelError, match="cut off"):
        copilot.ask_agent(copilot.load(c["id"]), None, "lead", say)
    fake.script = replies("submit_lead_review", [lead()])
    copilot.ask_agent(copilot.load(c["id"]), None, "lead", say)
    harness.confirm(NAME, nodes)
    fake.script = lambda b: text("An answer.")
    ask(copilot.load(c["id"]), None, "Is it complete?")
    assert rows() == {"reviewer": 240, "lead": 240, "questions": 120}
    assert copilot.load(c["id"])["tokens"] == meter.total(NAME) == 120 * len(fake.requests) == 600
    harness.again(NAME, 3)
    assert meter.total(NAME) == 600, "a function that is done again keeps the use before it"


def test_the_user_decides_before_the_limit_is_passed(fake):
    c = begin(fake)
    step(fake, SCOPE)
    meter.set_limit(NAME, 5000)
    got, end = [], []

    def go(stop):
        try:
            copilot.ask(copilot.load(c["id"]), None, "Do step 1.", [], got.append, stop)
        except providers.ModelError as e:
            end.append(str(e))

    def waits():
        for _ in range(600):                               # 30 seconds: a busy computer needs more than five
            if any(e["t"] == "limit" for e in got):
                return next(e for e in got if e["t"] == "limit")
            time.sleep(.05)
        raise AssertionError(got)
    stop = threading.Event()
    t = threading.Thread(target=go, args=(stop,))
    t.start()
    e = waits()
    assert e["limit"] == 5000 and e["used"] == 0 and e["need"] > 5000
    time.sleep(.5)
    assert not fake.requests and t.is_alive()              # nothing is sent before the answer
    meter.set_limit(NAME, 200_000)
    t.join(20)
    assert not t.is_alive() and not end and got[-1]["t"] == "done" and harness.state(NAME)["scope"]["objective"] == SCOPE["objective"]
    n = len(fake.requests)
    meter.set_limit(NAME, 1)
    got.clear()
    t = threading.Thread(target=go, args=(stop,))
    t.start()
    waits()
    stop.set()
    t.join(20)
    assert end == ["Stopped."] and len(fake.requests) == n
    with pytest.MonkeyPatch.context() as mp:               # nobody answers
        mp.setattr(meter, "WAIT", .5)
        go(None)
    assert "Your limit of 1 tokens" in end[-1] and len(fake.requests) == n


def test_the_search_and_the_values_of_the_limit(fake, monkeypatch):
    c = begin(fake)
    p = providers.current()
    monkeypatch.setattr(copilot.find, "web", lambda *a: {"tokens": 700, "incidents": [], "pages": []})
    copilot._web(c, p, NAME, name=NAME)
    copilot._web(c, p, "words with no incident")
    assert rows() == {"search": 700} and copilot.load(c["id"])["tokens"] == 1400
    meter.set_limit(NAME, 40_000)
    with pytest.raises(providers.ModelError, match="Change the limit"):
        copilot._web(c, p, NAME, name=NAME)
    assert meter.total(NAME) == 700
    for bad in (-1, True, "5", 1.5, None):
        assert "whole number" in copilot_page._reasoned(copilot_page._answer, "limit", {"conversation": c["id"], "value": bad}).get("error", ""), bad
    assert copilot_page._reasoned(copilot_page._answer, "limit", {"conversation": c["id"], "value": 0}) == {} and meter.limit(NAME) == 0


def test_an_incident_from_before_the_meter(fake):
    begin(fake)
    harness._keep(NAME, metered=False, tokens={})
    assert meter.view(NAME)["partial"]
    harness._keep("A record", kind="record", at=0)
    meter.count("A record", "0", 50)
    assert meter.view("A record") is None and meter.total("A record") == 0

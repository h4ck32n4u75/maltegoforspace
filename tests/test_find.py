"""Find an incident: the fixed order, each service with a simulated search, without a model, without internet. The incidents are synthetic."""
import json
import re

import httpx
import pytest

import simulated_misp
from mfs import chain as ch, copilot, desktop, find, harness, misp, providers, settings, sources
from mfs.texts import T, table
from test_copilot import KINDS, big, fake, ready, show  # noqa: F401
from test_harness_misp import EVENT, RECORD, server  # noqa: F401
from test_providers import SERVICES  # noqa: F401  adds the services to KINDS

SEARCH = ("anthropic", "deepseek", "mistral", "openai", "qwen")
NONE = ("gemini", "compatible", "local")
PAGES = [("https://news.example.net/story?id=7", "A newspaper"), ("https://www.operator.example.com/statement", "The operator"), ("https://agency.gov.uk/alert", "An agency"),
         ("http://plain.example.org/x", "No https"), ("https://eurepoc.eu/case/1", "A database")]


def said(*sources, name="Examplefield outage", **more):
    return json.dumps({"incidents": [{"name": name, "date": "2026-12-01", "sentence": "The ground station stopped.", "sources": [{"url": u, "kind": k} for u, k in sources]} | more]})


GOOD = said(("https://news.example.net/story?id=7", "press"), ("https://operator.example.com/statement/", "operator"), ("https://agency.gov.uk/alert", "press"),
            ("https://eurepoc.eu/case/1", "press"), ("https://invented.example.org/report", "operator"))
CASES = {"a name": "Example Relay", "space": "satellite jamming", "maritime": "maritime spoofing", "a drone": "drone hijack"}


@pytest.fixture(autouse=True)
def no_misp(request):
    if "server" not in request.fixturenames:
        settings._file().unlink(missing_ok=True)


# --- the web, equal for each service ----------------------------------------------

@pytest.mark.parametrize("words", CASES.values(), ids=CASES)
@pytest.mark.parametrize("kind", SEARCH)
def test_each_service_searches_and_gives_incidents(fake, kind, words):
    p = providers.choose(kind, *KINDS[kind])
    fake.script = lambda b: {"text": "Here is the result:\n```json\n" + GOOD + "\n```", "pages": PAGES}
    r = find.web(words, p, "2026-01-01")
    x, = r["incidents"]
    assert (x["name"], x["date"], x["sentence"]) == ("Examplefield outage", "2026-12-01", "The ground station stopped.")
    assert [(s["kind"], s["url"]) for s in x["sources"]] == [("operator", "https://www.operator.example.com/statement"), ("government", "https://agency.gov.uk/alert"),
                                                            ("press", "https://news.example.net/story?id=7"), ("database", "https://eurepoc.eu/case/1")]
    assert [s["title"] for s in x["sources"]][0] == "The operator" or kind in ("openai", "qwen")       # these two give the title only in a citation
    assert not x["one"] and r["tokens"] == 120 and "invented" not in json.dumps(r)
    sent, = fake.requests
    assert words in json.dumps(sent["body"]) and "2026-01-01" in json.dumps(sent["body"])


def test_the_question_is_the_same_for_each_service(fake):
    asked = []
    fake.script = lambda b: {"text": GOOD, "pages": PAGES}
    for kind in SEARCH:
        find.web("Example Relay", providers.choose(kind, *KINDS[kind]))
        b = fake.requests[-1]["body"]
        asked.append(b.get("input") or b.get("inputs") or b["messages"][0]["content"])
    assert len(set(asked)) == 1 and not re.search("anthropic|claude|openai|mistral|deepseek|qwen|gemini", asked[0], re.I)


@pytest.mark.parametrize("kind", SEARCH)
def test_only_the_words_leave_the_computer(fake, kind):
    g = show(big().nodes)
    c = ready(kind)
    fake.script = lambda b: {"text": GOOD, "pages": PAGES}
    copilot.find_incident(c, g, "web", {"words": "satellite jamming"})
    sent = json.dumps(fake.requests[0]["body"])
    assert len(fake.requests) == 1 and not any(n.short_name in sent or n.key in sent for n in big().nodes)
    b = fake.requests[0]["body"]
    assert b.get("store", False) is False
    fake.requests.clear()
    with pytest.raises(providers.ModelError, match="TLP:RED"):
        find.web("Example Relay TLP:RED", providers.current())
    assert not fake.requests


@pytest.mark.parametrize("kind", SEARCH)
def test_a_word_without_a_result_and_each_fault(fake, kind):
    p = providers.choose(kind, *KINDS[kind])
    fake.script = lambda b: {"text": '{"incidents": []}', "pages": PAGES}
    assert find.web("zzqx", p) | {"tokens": 0, "model": ""} == {"incidents": [], "pages": [], "dropped": 0, "tokens": 0, "model": ""}
    fake.script = lambda b: {"text": said(("https://invented.example.org/a", "operator")), "pages": PAGES}
    r = find.web("Example Relay", p)                    # no page of the search supports the only incident
    assert (r["incidents"], r["dropped"]) == ([], 1) and len(r["pages"]) == 4
    fake.script = lambda b: {"text": "I found some pages.", "pages": PAGES}
    assert [x["url"] for x in find.web("Example Relay", p)["pages"]].count("https://agency.gov.uk/alert") == 1
    for answer, why in (((429, {"error": {"message": "slow"}}), "Wait one minute"), ((401, {"error": {"message": "no"}}), "refused the key"), ({"text": "", "pages": [], "stop": "max_tokens"}, "cut off")):
        if kind == "mistral" and isinstance(answer, dict):
            continue                             # its documents give no sign for this
        fake.script = lambda b: answer
        with pytest.raises(providers.ModelError, match=why):
            find.web("Example Relay", p)


def test_a_search_that_fails_or_pauses(fake):
    p = providers.choose("anthropic", *KINDS["anthropic"])
    fake.script = lambda b: {"text": "", "pages": [], "fault": "unavailable"}
    with pytest.raises(providers.ModelError, match="did not work. unavailable"):
        find.web("Example Relay", p)
    fake.requests.clear()
    fake.script = lambda b: {"text": "", "pages": PAGES, "stop": "pause_turn"} if len(b["messages"]) < 3 else {"text": GOOD, "pages": []}
    assert find.web("Example Relay", p)["incidents"] and [len(r["body"]["messages"]) for r in fake.requests] == [1, 2, 3]


def test_wrong_json_never_stops_the_window(fake):
    p = providers.choose("openai", "model-a")
    for bad in ('{"incidents": [1, {"name": 5}, {"name": "X", "sources": 7}, {"name": "Y", "sources": [{"url": 3}, null, "https://agency.gov.uk/alert"], "date": "soon", "sentence": ["a"]}]}', "{" * 50, '{"incidents": {}}'):
        fake.script = lambda b: {"text": bad, "pages": PAGES}
        r = find.web("Example Relay", p)
        assert all(x["date"] == "" and x["sentence"] == "" and x["one"] for x in r["incidents"])


def test_a_name_that_looks_like_a_state_is_not_a_government():
    assert find._kind("https://www.cisa.gov/x", "press") == "government" and find._kind("https://www.enisa.europa.eu/x", "") == "government"
    assert find._kind("https://government.example.com/x", "press") == "press" and find._kind("https://gov.example.com", "") == "" and find._kind("https://x.example.com", "boss") == ""


# --- without a search of the service, without a model, without internet -----------------

@pytest.mark.parametrize("kind", NONE)
def test_a_service_without_a_search_gives_the_reason_and_the_browser(fake, kind, monkeypatch):
    p = providers.choose(kind, *KINDS[kind])
    c, opened = copilot.of_graph(None), []
    monkeypatch.setattr(desktop, "browse", lambda u: opened.append(u) or True)
    fake.requests.clear()
    with pytest.raises(providers.ModelError, match="Use the browser, or the list"):
        copilot.find_incident(c, None, "web", {"words": "satellite jamming"})
    copilot.find_incident(c, None, "browser", {"words": "satellite jamming & more"})
    assert opened == ["https://duckduckgo.com/?q=satellite+jamming+%26+more"] and not fake.requests and not p.searches


def test_without_a_model(monkeypatch):
    settings.write("model", provider="")
    c, opened = copilot.of_graph(None), []
    monkeypatch.setattr(desktop, "browse", lambda u: opened.append(u) or True)
    ch.remember(big())
    assert copilot.find_incident(c, None, "here", {"words": big().name})["rows"][0]["id"] == big().name
    with pytest.raises(providers.ModelError, match="Choose a language model first"):
        copilot.find_incident(c, None, "web", {"words": "x"})
    for s in find.public()["sources"]:
        copilot.find_incident(c, None, "page", {"url": s["address"]})
    assert len(opened) == len(find.public()["sources"])
    for bad in ("file:///etc/passwd", "https://example.org/", ""):
        with pytest.raises(providers.ModelError):
            copilot.find_incident(c, None, "page", {"url": bad})
    assert "new_incident" in [s["id"] for s in copilot.steps(c, None)]


@pytest.mark.parametrize("kind", SEARCH)
def test_without_internet(fake, kind, monkeypatch):
    p = providers.choose(kind, *KINDS[kind])
    monkeypatch.setenv("MFS_MODEL_TEST_URL", "http://127.0.0.1:9")         # nothing answers there
    ch.remember(big())
    assert find.here(big().name)["rows"], "the search on this computer needs no internet"
    with pytest.raises(providers.ModelError, match="cannot be reached"):
        find.web("Example Relay", p)


# --- this computer and MISP ----------------------------------------------------------

def test_here_by_name_topic_tag_and_date(server, fake):
    number = server.keep(EVENT)["id"]
    ch.remember(big())
    r = find.here("Examplefield")
    assert [(x["kind"], x["title"]) for x in r["rows"]] == [("incident", "99 Examplefield outage"), ("event", EVENT["info"])] and r["misp"] == ""
    assert [x["number"] for x in find.here("console station")["rows"] if x["kind"] == "event"] == [number], "each word can be in another place of the event"
    assert [x["number"] for x in find.here("tlp:green")["rows"] if x["kind"] == "event"] == [number]
    assert not find.here("Examplefield", "2027-01-01")["rows"] and len(find.here("Examplefield", "2026-11-30", "2026-12-02")["rows"]) == 2
    assert find.here("zzqx") == {"rows": [], "misp": "", "dates": False}
    n = big().nodes[0]
    assert find.here(n.short_name)["rows"][0]["kind"] == "here"
    with pytest.raises(ValueError):
        find.here("  ")
    with pytest.raises(ValueError, match="year-month-day"):
        find.here("x", "yesterday")
    assert not fake.requests and server.writes == 0, "no model is used and nothing is written"
    server.key.clear()
    r = find.here(big().name)
    assert r["rows"] and "No MISP key" in r["misp"]


def test_a_date_that_is_a_text_stays_complete(server):
    assert misp._when("2022-02-24T00:00:00") == "2022-02-24" and misp._when("ongoing since 2023") == "ongoing since 2023"


def test_the_title_of_a_citation_is_kept(fake):
    fake.script = lambda b: {"text": said((PAGES[0][0], "press")), "pages": PAGES}
    s, = find.web("Example Relay", providers.choose("openai", "model-a"))["incidents"][0]["sources"]
    assert s == {"url": PAGES[0][0], "title": "A newspaper", "kind": "press"}


def test_forms_of_a_word():
    assert find._fits("satellite jamming", "Jammers near a Satellite") and find._fits("spoofing", "GNSS spoofed") and not find._fits("jam", "The logjam") and not find._fits("satellite jamming", "A satellite")


# --- the choice --------------------------------------------------------------------------

def site(monkeypatch, refused=()):
    def one(chain, url):
        if url in refused:
            raise sources.SourceError(T("source_refused", host="x", code=403))
        return sources.add(chain, f"Text of {url}. " * 20, "Title", url, "link")
    monkeypatch.setattr(sources, "add_link", one)


def test_pick_starts_with_the_sources_and_names_a_refused_page(fake, monkeypatch):
    c = ready("openai")
    fake.script = lambda b: {"text": GOOD, "pages": PAGES}
    copilot.find_incident(c, None, "web", {"words": "Examplefield"})
    site(monkeypatch, ["https://www.operator.example.com/statement"])
    r = copilot.find_incident(c, None, "pick", {"place": "web", "n": 0})
    assert r["added"] == 3 and [f["url"] for f in r["failed"]] == ["https://www.operator.example.com/statement"] and "save it as a PDF" in r["failed"][0]["why"]
    v = harness.view(r["chain"], [])
    assert v["sourcing"] and v["confirm"] == "sources" and not v["one_source"], "the user still confirms the sources"
    for s in sources.of(r["chain"])[1:]:
        sources.drop(r["chain"], s["id"])
    assert harness.view(r["chain"], [])["one_source"]
    again = copilot.find_incident(c, None, "pick", {"place": "web", "n": 0})
    assert again["chain"] == r["chain"] + " (2)"
    for bad in ({"place": "web", "n": 9}, {"place": "web", "n": -1}, {"place": "web", "n": "0"}, {"place": "here", "n": 0}):
        with pytest.raises(providers.ModelError):
            copilot.find_incident(c, None, "pick", bad)
    for n in (r["chain"], again["chain"]):
        for s in sources.of(n):
            sources.drop(n, s["id"])


def test_an_event_becomes_the_source(server, fake):
    n = server.keep(EVENT)["id"]
    c = ready("openai")
    rows = copilot.find_incident(c, None, "here", {"words": "Examplefield ground"})["rows"]
    r = copilot.find_incident(c, None, "pick", {"place": "here", "n": next(i for i, x in enumerate(rows) if x["kind"] == "event")})
    assert r["added"] == 1 and not r["failed"] and sources.of(r["chain"])[0]["title"].startswith(f"MISP event {n}")
    sources.drop(r["chain"], "S1")
    server.version = 2                       # the names can be different: the incident starts, and the reason is shown
    r = copilot.find_incident(c, None, "pick", {"place": "here", "n": next(i for i, x in enumerate(rows) if x["kind"] == "event")})
    assert r["added"] == 0 and "version 2" in r["failed"][0]["why"]


# --- the list of public sources -------------------------------------------------------------

def test_the_public_list():
    p = find.public()
    assert re.fullmatch(r"\d{4}-\d\d-\d\d", p["checked"]) and len({s["address"] for s in p["sources"]}) == len(p["sources"]) >= 8
    for s in p["sources"]:
        assert s["address"].startswith("https://") and s["name"] and s["content"] and s["access"] and s["kind"] in ("incidents", "techniques")
    assert {s["id"] for s in p["sources"] if s["kind"] == "techniques"} == {"sparta", "spaceshield"}


def test_each_text_exists():
    page = table()["page"]
    assert all(f"find_kind_{k}" in page for k in (*find.KINDS, ""))
    assert {p.no_search for p in providers.ALL.values()} <= set(table())

"""One test set for each service, with a simulated service in the format of its documents. No question leaves this computer, and no key is read.
A real test exists only for one service and one local model. The table in README.md says which."""
import json
import re
from pathlib import Path

import pytest

from mfs import keycheck, keystore, providers, settings, skills
from mfs.texts import table
from simulated_model import Simulated, call, text
from test_copilot import ask, fake, ready, show, KINDS  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
SERVICES = ("deepseek", "gemini", "mistral", "openai", "qwen")
KINDS.update({k: ("model-a", "") for k in SERVICES})
TOOLS = [{"name": n, "description": "x", "schema": {"type": "object", "properties": {"a": {"type": "string"}}}} for n in ("one", "two")]
SAY = lambda k, t: None


def turn(p, messages, script, tools=TOOLS):
    p_server = turn.server
    p_server.script = script
    return p.stream("Rules.", messages, tools, 50_000, turn.say)


@pytest.fixture(params=SERVICES)
def service(request, fake):
    turn.server, turn.said = fake, []
    turn.say = lambda k, t: turn.said.append((k, t))
    fake.key = "test"
    yield providers.choose(request.param, "model-a")
    fake.key = "test"


def test_stream_and_function_calls(service, fake):
    first = turn(service, [{"role": "user", "text": "Q"}], lambda b: {"text": "One moment, please.", "calls": [("one", {"a": "Kyïv \u4e2d"}), ("two", {"a": "2"})]})
    assert first.text == "One moment, please." and "".join(t for k, t in turn.said) == first.text and len(turn.said) > 1
    assert [(c["name"], c["input"]) for c in first.calls] == [("one", {"a": "Kyïv \u4e2d"}), ("two", {"a": "2"})] and len({c["id"] for c in first.calls}) == 2 and first.tokens == 120
    # the results go back, and the service takes its own answer without a change
    m = [{"role": "user", "text": "Q"}, {"role": "assistant", "text": first.text, "calls": first.calls, "raw": first.raw},
         {"role": "results", "results": [{"id": c["id"], "name": c["name"], "text": f"result {c['name']}", "bad": False} for c in first.calls]}]
    second = turn(service, json.loads(json.dumps(m)), lambda b: text("Ready."))
    sent = json.dumps(fake.requests[-1]["body"])
    assert second.text == "Ready." and not second.calls and "result one" in sent and "result two" in sent
    m += [{"role": "assistant", "text": second.text, "calls": [], "raw": second.raw}, {"role": "user", "text": "And now?"}]
    assert turn(service, m, lambda b: text("Third.")).text == "Third."


def test_a_conversation_of_another_model_goes_on(service, fake):
    m = [{"role": "user", "text": "Q"}, {"role": "assistant", "text": "A", "calls": [{"id": "toolu_1", "name": "one", "input": {"a": "1"}}], "raw": {"by": "other", "content": "x"}},
         {"role": "results", "results": [{"id": "toolu_1", "name": "one", "text": "RESULT", "bad": False}]}, {"role": "assistant", "text": "Done", "calls": [], "raw": None}, {"role": "user", "text": "Next"}]
    assert turn(service, m, lambda b: text("Good.")).text == "Good."
    assert "RESULT" in json.dumps(fake.requests[-1]["body"])


def test_a_long_source_arrives_complete(service, fake):
    source = "\n".join(f"Line {i}: the operator reported a fault \u00e9\u4e2d." for i in range(2500))
    assert len(source) > 100_000
    seen = []
    turn(service, [{"role": "user", "text": source}], lambda b: seen.append((b.get("messages") or b["input"])[-1]["content"]) or text("Read."))
    assert seen == [source]


def test_a_wrong_key(service, fake):
    fake.key = "another"
    with pytest.raises(providers.ModelError, match=f"refused the key.*mfs key set {service.key}") as e:
        turn(service, [{"role": "user", "text": "Q"}], None)
    assert "SECRET-KEY-TEXT" not in str(e.value)


@pytest.mark.parametrize("answer,reason", [((429, {"error": {"message": "slow"}}), "Wait one minute"), ((500, {"error": {"message": "The server had an error"}}), "did not accept"),
                                           ((404, {"error": {"message": "no such model"}}), "was not found"), ({"text": "Half", "stop": "length"}, "cut off"),
                                           ((400, {"error": {"message": "tool schema is wrong"}}), "tool schema is wrong")])
def test_each_error_has_a_reason(service, answer, reason):
    with pytest.raises(providers.ModelError, match=reason):
        turn(service, [{"role": "user", "text": "Q"}], lambda b: answer)


def test_a_refusal_and_a_cut_connection(fake, monkeypatch):
    turn.server, turn.say = fake, SAY
    p = providers.choose("openai", "model-a")
    with pytest.raises(providers.ModelError, match="declined"):
        turn(p, [{"role": "user", "text": "Q"}], lambda b: {"text": "", "stop": "refusal"})
    monkeypatch.setattr(p, "_lines", lambda *a: iter(['data: {"type": "response.output_text.delta", "delta": "Ha"}']))
    with pytest.raises(providers.ModelError, match="cannot be read"):
        p.stream("", [], [], 5000, SAY)


def test_in_the_window_and_no_request_before_the_approval(service, fake):
    g = show()
    fake.script = lambda b: text("Ready.") if "tool" in json.dumps((b.get("messages") or b["input"])[-1])[:60] or "function_call_output" in json.dumps(b.get("input", "")) else call("check_graph", source="shared")
    with pytest.raises(providers.ModelError, match="did not approve"):
        ask(ready(service.id), g)
    assert not fake.requests
    got = ask(ready(service.id, g), g)
    assert got[-1]["t"] == "done" and got[-1]["calls"] == ["check_graph"] and "Ready." in got[-1]["text"]


def test_the_list_is_equal_for_all():
    names = [table()[f"provider_{k}"] for k in providers.ALL]
    assert names == ["Anthropic", "DeepSeek", "Google Gemini", "Mistral", "OpenAI", "Qwen", "Other service (address)", "Local model"]
    assert names[:6] == sorted(names[:6], key=str.lower) and not any(p.model for p in providers.ALL.values()), "a model is proposed"
    settings.write("model", provider="")
    assert providers.current() is None
    for p in providers.ALL.values():
        assert p.key is None or p.key in keystore.KEYS
        assert f"place_{p.id}" in table()


def test_the_key_goes_only_to_the_service(monkeypatch, fake):
    monkeypatch.delenv("MFS_MODEL_TEST_URL")
    for bad in ("https://example.org/v1", "https://aliyuncs.com.example.org/v1", "https://notaliyuncs.com/v1", "http://dashscope.aliyuncs.com/v1"):
        with pytest.raises(providers.ModelError):
            providers.Qwen("m", bad)
    assert providers.Qwen("m", "https://abc.eu-central-1.maas.aliyuncs.com/compatible-mode/v1")._base().startswith("https://abc.")
    assert providers.OpenAI("m", "https://example.org/v1").address == "https://api.openai.com/v1", "a fixed address was changed"
    for k in SERVICES:
        monkeypatch.setattr(keystore, "get", lambda n: None)
        with pytest.raises(providers.ModelError, match="No key is stored"):
            providers.choose(k, "model-a")


def test_lists_and_the_check_of_a_key(fake, monkeypatch):
    assert providers.Gemini().models() == ["model-a"] and providers.OpenAI().models() == ["model-a"]
    with pytest.raises(providers.ModelError, match="Type the name"):
        providers.Qwen().models()
    seen = {}
    import httpx
    for code, said in ((200, ""), (401, "refused this key"), (400, "refused this key"), (404, "")):
        monkeypatch.setattr(httpx, "get", lambda url, headers, code=code, **k: seen.update(url=url, **headers) or httpx.Response(code, json={}))
        assert (said in keycheck.check("model-deepseek", "x" * 20)) and bool(keycheck.check("model-deepseek", "x" * 20)) == bool(said)
    assert seen["url"] == "https://api.deepseek.com/models" and seen["Authorization"] == "Bearer " + "x" * 20


def test_no_provider_name_in_the_agents_the_harness_and_the_skills():
    files = [*(ROOT / "skills").glob("*.md"), ROOT / "mfs/agents.py", ROOT / "mfs/harness.py", ROOT / "mfs/skills.py", ROOT / "mfs/sources.py", ROOT / "mfs/chain.py", ROOT / "mfs/tools.py"]
    assert len(files) > 12
    for f in files:
        assert not (m := re.search(r"anthropic|claude|openai|chatgpt|gemini|mistral|deepseek|qwen|ollama", f.read_text(encoding="utf-8"), re.I)), (f.name, m)


def test_a_long_text_gets_more_length_only_from_a_model_that_has_it():
    """Error 206: the message said "Choose a larger model", but the program always stopped at 16,384 tokens."""
    s = Simulated()
    s.script = lambda body: {"text": "read"}
    ask = lambda n: providers.Local(model="m", address=s.url).stream("s", [{"role": "user", "text": "x" * n}], [], 16_000, lambda *a: None)
    s.show["model_info"] = {"x.context_length": 262_144}
    for n, least, most in ((3_000, 16_384, 16_384), (90_000, 46_000, 50_200)):
        assert ask(n).text == "read"
        assert least <= s.requests[-1]["body"]["options"]["num_ctx"] <= most
    s.show["model_info"] = {"x.context_length": 16_384}
    with pytest.raises(providers.ModelError, match="too large"):
        ask(90_000)

"""The language models. One interface for each provider: stream an answer, call our functions, count tokens, give a clear reason for a fault.

A conversation is kept in a form that belongs to no provider:
  {"role": "user", "text": ...}
  {"role": "assistant", "text": ..., "calls": [{"id", "name", "input"}], "raw": {"by": ..., "content": ...}}
  {"role": "results", "results": [{"id", "name", "text", "bad"}]}
"raw" is the exact answer of a provider. Only the same provider and model gets it back.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Callable
from urllib.parse import urlsplit

from . import keystore, settings
from .texts import T

OUTPUT = 16_000


class ModelError(RuntimeError):
    """A reason that the user can understand. tokens: what the failed request used, so that the count stays complete."""
    def __init__(self, text: str = "", tokens: int = 0):
        super().__init__(text)
        self.tokens = tokens


@dataclass
class Turn:
    text: str
    calls: list[dict] = field(default_factory=list)
    tokens: int = 0
    model: str = ""
    raw: dict | None = None


@dataclass
class Found:
    """The result of a web search of a service: its text, and each page that the search itself gave."""
    text: str
    pages: list[dict]             # [{"url", "title"}]
    tokens: int = 0
    model: str = ""


def _pages(rows) -> list[dict]:
    """Each page one time, from entries that have an address. An address can be one level deeper."""
    out: dict[str, str] = {}
    for x in rows:
        x = x.get("url_citation") if isinstance(x, dict) and isinstance(x.get("url_citation"), dict) else x
        if isinstance(x, dict) and isinstance(x.get("url"), str) and x["url"]:
            out[x["url"]] = out.get(x["url"]) or str(x.get("title") or "")
    return [{"url": u, "title": t} for u, t in out.items()]


def guess(x) -> int:
    """Tokens of a text, on the high side."""
    return len(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)) // 3


def _test_url() -> str:
    """The address of a simulated service on this computer. Then no key is read."""
    test = os.environ.get("MFS_MODEL_TEST_URL", "")
    if test and not re.fullmatch(r"http://127\.0\.0\.1:\d+", test):
        raise ModelError("The test address must be on this computer.")
    return test


def _loopback(url: str) -> bool:
    return urlsplit(url).hostname in ("127.0.0.1", "localhost", "::1")


def _clean_address(text: str) -> str:
    u = text.strip().rstrip("/")
    p = urlsplit(u)
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.query or p.fragment:
        raise ModelError(T("bad_address"))
    if p.scheme == "http" and not _loopback(u):
        raise ModelError(T("no_plain_http"))
    return u


class Provider:
    id = ""
    key: str | None = None        # the entry in the key store
    needs_key = False
    address = ""                  # an empty text: the user cannot change it
    model = ""                    # an empty text: the user chooses
    regions: dict[str, str] = {}  # address: region, if the service has more than one
    window = 0                    # tokens that a model on this computer reads at one time. 0: the full conversation is sent

    def __init__(self, model: str = "", address: str = "", functions: bool = True):
        self.model = (model or type(self).model).strip()
        self.address = _clean_address(address or type(self).address) if type(self).address else ""
        self.functions = functions

    @property
    def title(self) -> str:
        return T(f"provider_{self.id}")

    @property
    def leaves(self) -> bool:
        """True if data leaves this computer."""
        return True

    def ident(self) -> str:
        """The approval of the user is for this text. Another model or address needs a new approval."""
        return f"{self.id}|{self.address}|{self.model}"

    def _key(self) -> str:
        k = keystore.get(self.key) if self.key else None
        if self.needs_key and not k:
            raise ModelError(T("no_key", provider=self.title, key=self.key))
        return k or ""

    def models(self) -> list[str]:
        raise NotImplementedError

    def ready(self) -> None:
        """Stops before a question if something is missing. It sends no data of the user."""
        self._key()
        if not self.model:
            raise ModelError(T("no_model"))

    searches = False              # True: the service can search the web for this program
    no_search = "no_search"       # the text that says why not

    @property
    def search_model(self) -> str:
        """The model that searches. A service can have its web search in one model only."""
        return self.model

    def search(self, question: str) -> Found:
        """One web search by the service. Only the question leaves this computer."""
        raise ModelError(T(self.no_search, provider=self.title))

    def stream(self, system: str, messages: list[dict], tools: list[dict], limit: int, say: Callable[[str, str], None]) -> Turn:
        """say(kind, text): kind is "text" for a part of the answer, "note" for a short progress line."""
        raise NotImplementedError


# --- Anthropic --------------------------------------------------------------

class Anthropic(Provider):
    id, key, needs_key = "anthropic", "model-anthropic", True
    BETAS = ["server-side-fallback-2026-07-01", "thinking-display-updates-2026-08-18"]

    def _client(self):
        import anthropic
        if test := _test_url():
            return anthropic.Anthropic(api_key="test", base_url=test, max_retries=0, timeout=30)
        return anthropic.Anthropic(api_key=self._key(), base_url="https://api.anthropic.com", timeout=300)

    def ready(self) -> None:
        self._client().close()
        if not re.fullmatch(r"claude-[a-z0-9-]{3,60}", self.model):
            raise ModelError(T("bad_model", model=self.model))

    def models(self) -> list[str]:
        with self._faults():
            return [m.id for m in self._client().models.list(limit=100)]

    def _faults(self):
        return _AnthropicFaults(self)

    def _messages(self, messages: list[dict]) -> list[dict]:
        out = []
        for m in messages:
            if m["role"] == "user":
                out.append({"role": "user", "content": m["text"]})
            elif m["role"] == "results":
                out.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": r["id"], "content": r["text"], "is_error": r["bad"]} for r in m["results"]]})
            elif (m.get("raw") or {}).get("by") == self.ident():
                out.append({"role": "assistant", "content": m["raw"]["content"]})
            else:
                out.append({"role": "assistant", "content": ([{"type": "text", "text": m["text"]}] if m["text"].strip() else [])
                            + [{"type": "tool_use", "id": c["id"], "name": c["name"], "input": c["input"]} for c in m["calls"]]})
        return out

    def stream(self, system, messages, tools, limit, say) -> Turn:
        kinds: dict[int, str] = {}
        with self._faults():
            with self._client().beta.messages.stream(
                    model=self.model, max_tokens=min(OUTPUT, limit), system=system, messages=self._messages(messages),
                    tools=[{"name": t["name"], "description": t["description"], "input_schema": t["schema"], "eager_input_streaming": True} for t in tools],
                    cache_control={"type": "ephemeral"}, output_config={"effort": "low"}, thinking={"type": "adaptive", "display": "updates"},
                    betas=self.BETAS, fallbacks="default") as s:
                for e in s:
                    if e.type == "content_block_start":
                        kinds[e.index] = e.content_block.type
                    elif e.type == "content_block_delta" and e.delta.type == "text_delta":
                        say("text", e.delta.text)
                    elif e.type == "content_block_delta" and e.delta.type == "thinking_delta" and e.delta.thinking:
                        say("note", e.delta.thinking)
                r = s.get_final_message()
        u = r.usage
        used = u.input_tokens + (u.cache_creation_input_tokens or 0) + (u.cache_read_input_tokens or 0) + u.output_tokens
        if r.stop_reason == "refusal":
            raise ModelError(T("declined", tokens=used), used)
        if r.stop_reason not in ("end_turn", "tool_use", "stop_sequence"):
            raise ModelError(T("cut_off", tokens=used), used)
        text = "\n".join(b.text for b in r.content if b.type == "text").strip()
        calls = [{"id": b.id, "name": b.name, "input": b.input} for b in r.content if b.type == "tool_use"] if r.stop_reason == "tool_use" else []
        return Turn(text, calls, used, r.model, {"by": self.ident(), "content": [b.to_dict(mode="json") for b in r.content]})

    searches = True

    def search(self, question: str) -> Found:
        messages, text, pages, used, bad, r = [{"role": "user", "content": question}], "", [], 0, "", None
        with self._faults():
            for _ in range(3):                # the service can pause a long search. The same request then goes on
                r = self._client().messages.create(model=self.model, max_tokens=6000, output_config={"effort": "low"}, messages=messages,
                                                   tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 3}])
                u = r.usage
                used += u.input_tokens + (u.cache_creation_input_tokens or 0) + (u.cache_read_input_tokens or 0) + u.output_tokens
                for b in r.content:
                    if b.type == "text":
                        text += b.text
                    elif b.type == "web_search_tool_result":
                        if isinstance(b.content, list):
                            pages += [{"url": x.url, "title": x.title} for x in b.content]
                        else:
                            bad = str(getattr(b.content, "error_code", "") or "error")
                if r.stop_reason != "pause_turn":
                    break
                messages = [*messages, {"role": "assistant", "content": [b.to_dict(mode="json") for b in r.content]}]
        if r.stop_reason in ("refusal", "max_tokens"):
            raise ModelError(T("declined" if r.stop_reason == "refusal" else "cut_off", tokens=used), used)
        if bad and not pages:
            raise ModelError(T("search_failed", provider=self.title, why=bad), used)
        return Found(text, _pages(pages), used, r.model)


class _AnthropicFaults:
    def __init__(self, p: Provider):
        self.p = p

    def __enter__(self):
        return self

    def __exit__(self, kind, e, _):
        import anthropic
        if e is None or not isinstance(e, (anthropic.AnthropicError, ValueError)):
            return False
        t = self.p.title
        if isinstance(e, anthropic.AuthenticationError):
            raise ModelError(T("key_refused", provider=t, key=self.p.key)) from None
        if isinstance(e, anthropic.PermissionDeniedError):
            raise ModelError(T("no_right", model=self.p.model)) from None
        if isinstance(e, anthropic.NotFoundError):
            raise ModelError(T("bad_model", model=self.p.model)) from None
        if isinstance(e, anthropic.RateLimitError):
            raise ModelError(T("too_many")) from None
        if isinstance(e, anthropic.APIStatusError):
            raise ModelError(T("not_accepted", provider=t, code=e.status_code, text=keystore.Redact.clean(str(e.message))[:300])) from None
        if isinstance(e, anthropic.APIConnectionError):
            raise ModelError(T("no_connection", provider=t)) from None
        raise ModelError(T("bad_answer", provider=t)) from None


# --- services and servers with the OpenAI format ----------------------------

class _Http(Provider):
    """What the services with plain HTTP share."""
    can_lack_functions = True     # a refused function means that this model has none. A service whose documents confirm functions shows its own reason

    def _headers(self) -> dict:
        k = self._key()
        return {"Authorization": f"Bearer {k}"} if k else {}

    def _base(self) -> str:
        return self.address

    def _get(self, path: str) -> dict:
        import httpx
        try:
            r = httpx.get(self._base() + path, headers=self._headers(), timeout=20)
        except httpx.HTTPError:
            raise ModelError(T("no_connection", provider=self.title)) from None
        self._status(r.status_code, r.text)
        try:
            return r.json()
        except ValueError:
            raise ModelError(T("bad_answer", provider=self.title)) from None

    def _post(self, path: str, body: dict) -> dict:
        import httpx
        try:
            r = httpx.post(self._base() + path, json=body, headers=self._headers(), timeout=httpx.Timeout(300, connect=10))
        except httpx.HTTPError:
            raise ModelError(T("no_connection", provider=self.title)) from None
        self._status(r.status_code, r.text)
        try:
            d = r.json()
        except ValueError:
            d = None
        if not isinstance(d, dict):
            raise ModelError(T("bad_answer", provider=self.title))
        return d

    def _responses_search(self, question: str, **more) -> Found:
        """A web search with the Responses interface. The pages are in the calls of the search, and in the citations of the text."""
        d = self._post("/responses", {"model": self.model, "input": question, "tools": [{"type": "web_search"}], "max_output_tokens": OUTPUT} | more)
        rows = [i for i in d.get("output") or [] if isinstance(i, dict)]
        used = (d.get("usage") or {}).get("total_tokens") or guess(d)
        parts = [x for i in rows if i.get("type") == "message" for x in i.get("content") or [] if isinstance(x, dict)]
        if any(x.get("type") == "refusal" for x in parts):
            raise ModelError(T("declined", tokens=used), used)
        if d.get("status") == "failed" or d.get("error"):
            raise ModelError(T("search_failed", provider=self.title, why=keystore.Redact.clean(str((d.get("error") or {}).get("message") or ""))[:300]), used)
        if d.get("status") == "incomplete":
            raise ModelError(T("cut_off", tokens=used), used)
        pages = [s for x in parts for s in x.get("annotations") or []] + [s for i in rows if i.get("type") == "web_search_call" for s in (i.get("action") or {}).get("sources") or []]
        return Found("".join(x.get("text") or "" for x in parts if x.get("type") == "output_text"), _pages(pages), used, d.get("model") or self.model)

    def _status(self, code: int, text: str) -> None:
        if code < 400:
            return
        if code in (401, 403) or code == 400 and re.search(r"api.?key", text, re.I):
            raise ModelError(T("key_refused", provider=self.title, key=self.key) if self.key else T("not_accepted", provider=self.title, code=code, text=""))
        if code == 404:
            raise ModelError(T("bad_model", model=self.model))
        if code == 429:
            raise ModelError(T("too_many"))
        raise ModelError(T("not_accepted", provider=self.title, code=code, text=keystore.Redact.clean(text)[:300]))

    def _lines(self, path: str, body: dict):
        import httpx
        try:
            with httpx.stream("POST", self._base() + path, json=body, headers=self._headers(), timeout=httpx.Timeout(600, connect=10)) as r:
                if r.status_code >= 400:
                    r.read()
                    if self.can_lack_functions and r.status_code == 400 and body.get("tools") and re.search(r"tool|function", r.text, re.I):
                        raise NoFunctions()
                    self._status(r.status_code, r.text)
                yield from (l for l in r.iter_lines() if l.strip())
        except httpx.HTTPError:
            raise ModelError(T("no_connection", provider=self.title)) from None


class NoFunctions(Exception):
    """This model cannot call functions."""


def _input(text) -> dict:
    """The input of a function call. Wrong JSON gives a value that no function accepts."""
    if isinstance(text, dict):
        return text
    try:
        d = json.loads(text or "{}")
        return d if isinstance(d, dict) else {"INVALID_JSON": text}
    except ValueError:
        return {"INVALID_JSON": text}


def _function(t: dict) -> dict:
    return {"type": "function", "function": {"name": t["name"], "description": t["description"], "parameters": t["schema"]}}


class Compatible(_Http):
    id, key, address = "compatible", "model-compatible", "https://api.example.com/v1"
    options = {"stream_options": {"include_usage": True}}
    names_results = False         # True: a result has the name of its function
    keeps_raw = False             # True: the service needs its own answers back without a change, and refuses calls of another model

    def ready(self) -> None:
        super().ready()
        if "example.com" in self.address:
            raise ModelError(T("bad_address"))

    def models(self) -> list[str]:
        return sorted(str(m.get("id")) for m in self._get("/models").get("data") or [])

    def _messages(self, system, messages) -> list[dict]:
        out, other = [{"role": "system", "content": system}], False
        for m in messages:
            if m["role"] == "user":
                out.append({"role": "user", "content": m["text"]})
            elif m["role"] == "results" and other:
                out.append({"role": "user", "content": "Results of the functions:\n" + "\n".join(f"{r['name']}: {r['text']}" for r in m["results"])})
            elif m["role"] == "results":
                out += [{"role": "tool", "tool_call_id": r["id"], "content": r["text"]} | ({"name": r["name"]} if self.names_results else {}) for r in m["results"]]
            elif self.keeps_raw and (m.get("raw") or {}).get("by") == self.ident():
                other = False
                out.append(m["raw"]["content"])
            elif self.keeps_raw:      # an answer of another model, as plain text
                other = True
                said = "\n".join([m["text"], *(f"Function {c['name']}: {json.dumps(c['input'], ensure_ascii=False)}" for c in m["calls"])]).strip()
                out.append({"role": "user", "content": "Earlier answer in this conversation:\n" + said})
            else:
                calls = [{"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": json.dumps(c["input"], ensure_ascii=False)}} for c in m["calls"]]
                out.append({"role": "assistant", "content": m["text"] or None} | ({"tool_calls": calls} if calls else {}))
        return out

    def stream(self, system, messages, tools, limit, say) -> Turn:
        body = {"model": self.model, "messages": self._messages(system, messages), "stream": True} | self.options
        if tools:
            body["tools"] = [_function(t) for t in tools]
        text, thought, calls, tokens, model, stop = "", "", {}, 0, self.model, None
        for line in self._lines("/chat/completions", body):
            if not line.startswith("data:") or line[5:].strip() == "[DONE]":
                continue
            try:
                d = json.loads(line[5:])
            except ValueError:
                raise ModelError(T("bad_answer", provider=self.title)) from None
            if d.get("error"):
                raise ModelError(T("not_accepted", provider=self.title, code="", text=keystore.Redact.clean(str(d["error"]))[:300]))
            model = d.get("model") or model
            tokens = (d.get("usage") or {}).get("total_tokens") or tokens
            for c in d.get("choices") or []:
                stop = c.get("finish_reason") or stop
                x = c.get("delta") or {}
                if x.get("content"):
                    text += x["content"]
                    say("text", x["content"])
                thought += x.get("reasoning_content") or ""
                for f in x.get("tool_calls") or []:
                    i = f.get("index")
                    if i is None:         # some services give no number: a new id is a new call
                        i = next((n for n, k in calls.items() if k["id"] == f.get("id")), len(calls)) if f.get("id") else max(calls, default=0)
                    k = calls.setdefault(i, {"id": "", "name": "", "input": "", "more": {}})
                    k["id"] = f.get("id") or k["id"]
                    k["name"] += (f.get("function") or {}).get("name") or ""
                    a = (f.get("function") or {}).get("arguments") or ""
                    k["input"] += a if isinstance(a, str) else json.dumps(a, ensure_ascii=False)
                    k["more"] |= {n: v for n, v in f.items() if n not in ("index", "id", "type", "function")}
        tokens = tokens or guess(body) + guess(text)
        if stop in ("length", "model_length", "content_filter"):
            raise ModelError(T("cut_off" if stop != "content_filter" else "declined", tokens=tokens), tokens)
        if stop in ("error", "aborted", "insufficient_system_resource"):
            raise ModelError(T("bad_answer", provider=self.title))
        for i, c in calls.items():
            c["id"] = c["id"] or f"call_{len(messages)}_{i}"
        raw = {"role": "assistant", "content": text or None} | ({"reasoning_content": thought} if thought else {}) | (
            {"tool_calls": [c["more"] | {"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": c["input"]}} for c in calls.values()]} if calls else {})
        return Turn(text.strip(), [{"id": c["id"], "name": c["name"], "input": _input(c["input"])} for c in calls.values()], tokens, model,
                    {"by": self.ident(), "content": raw} if self.keeps_raw else None)


class _Named(Compatible):
    """A service with a known address. The key goes only to a host of this service."""
    needs_key, host, can_lack_functions = True, "", False

    def __init__(self, model: str = "", address: str = "", functions: bool = True):
        super().__init__(model, address if self.regions else "", functions)
        h = urlsplit(self.address)
        if h.scheme != "https" or not (h.hostname == self.host or h.hostname.endswith("." + self.host)):
            raise ModelError(T("wrong_host", provider=self.title, host=self.host))

    def _base(self) -> str:
        test = _test_url()
        return test + urlsplit(self.address).path if test else self.address

    def _key(self) -> str:
        return "test" if _test_url() else super()._key()

    def models(self) -> list[str]:
        return [m.removeprefix("models/") for m in super().models()]


class DeepSeek(_Named):
    """Its thinking must come back with each later request, or it refuses the request."""
    id, key, address, host, keeps_raw = "deepseek", "model-deepseek", "https://api.deepseek.com", "deepseek.com", True
    searches, search_model = True, "deepseek-flash"      # its documents give the web search to this model only

    def search(self, question: str) -> Found:
        d = self._post("/chat/completions", {"model": self.search_model, "messages": [{"role": "user", "content": question}], "thinking": {"type": "disabled"},
                                             "tools": [{"type": "deepseek_web_search"}], "stream": False})
        c = (d.get("choices") or [{}])[0]
        m, used = c.get("message") or {}, (d.get("usage") or {}).get("total_tokens") or guess(d)
        if c.get("finish_reason") in ("length", "content_filter"):
            raise ModelError(T("cut_off" if c["finish_reason"] == "length" else "declined", tokens=used), used)
        pages = [s for step in m.get("server_tool_calls") or [] for k in step.get("calls") or [] for s in k.get("sources") or []]
        return Found(m.get("content") or "", _pages([*(m.get("annotations") or []), *pages]), used, d.get("model") or self.search_model)


class Gemini(_Named):
    """A function call has a signature that must come back without a change. The calls are kept as they came."""
    id, key, address, host, keeps_raw = "gemini", "model-gemini", "https://generativelanguage.googleapis.com/v1beta/openai", "generativelanguage.googleapis.com", True
    no_search = "no_search_terms"       # its terms forbid to use the links of its search to find pages that a program reads. This program reads them


class Mistral(_Named):
    id, key, address, host = "mistral", "model-mistral", "https://api.mistral.ai/v1", "mistral.ai"
    options: dict = {}            # its documents do not name stream_options
    names_results = True
    regions = {"https://api.mistral.ai/v1": "No fixed region", "https://api.eu.mistral.ai/v1": "European Union", "https://api.us.mistral.ai/v1": "United States"}
    searches = True

    def search(self, question: str) -> Found:
        """Its web search is in the Conversations interface, not in chat completions. store is false, so the service keeps no conversation for later requests."""
        d = self._post("/conversations", {"model": self.model, "inputs": question, "tools": [{"type": "web_search"}], "stream": False, "store": False})
        parts = []
        for o in d.get("outputs") or []:
            if o.get("type") == "message.output":
                parts += [{"type": "text", "text": o["content"]}] if isinstance(o.get("content"), str) else o.get("content") or []
        return Found("".join(x.get("text") or "" for x in parts if x.get("type") == "text"), _pages(x for x in parts if x.get("type") == "tool_reference"),
                     (d.get("usage") or {}).get("total_tokens") or guess(d), self.model)


class Qwen(_Named):
    """A key works in one region only. A workspace can have its own address."""
    id, key, address, host = "qwen", "model-qwen", "https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "aliyuncs.com"
    regions = {"https://dashscope-intl.aliyuncs.com/compatible-mode/v1": "Singapore", "https://dashscope.aliyuncs.com/compatible-mode/v1": "China (Beijing)",
               "https://dashscope-us.aliyuncs.com/compatible-mode/v1": "United States (Virginia)"}
    searches = True

    def search(self, question: str) -> Found:
        return self._responses_search(question)

    def models(self) -> list[str]:
        try:
            return super().models()
        except ModelError as e:
            if str(e) == T("bad_model", model=self.model):          # not found: its documents do not confirm a list
                raise ModelError(T("no_list")) from None
            raise


class OpenAI(_Named):
    """Its newest models call functions only through the Responses interface. store is false, so the service keeps no conversation for later requests."""
    id, key, address, host = "openai", "model-openai", "https://api.openai.com/v1", "api.openai.com"
    searches = True

    def search(self, question: str) -> Found:
        return self._responses_search(question, store=False, include=["web_search_call.action.sources"])

    def _items(self, messages) -> list[dict]:
        out = []
        for m in messages:
            if m["role"] == "user":
                out.append({"role": "user", "content": m["text"]})
            elif m["role"] == "results":
                out += [{"type": "function_call_output", "call_id": r["id"], "output": r["text"]} for r in m["results"]]
            elif (m.get("raw") or {}).get("by") == self.ident():
                out += m["raw"]["content"]
            else:
                out += ([{"role": "assistant", "content": m["text"]}] if m["text"].strip() else []) + [
                    {"type": "function_call", "call_id": c["id"], "name": c["name"], "arguments": json.dumps(c["input"], ensure_ascii=False)} for c in m["calls"]]
        return out

    def stream(self, system, messages, tools, limit, say) -> Turn:
        body = {"model": self.model, "instructions": system, "input": self._items(messages), "stream": True, "store": False, "max_output_tokens": min(OUTPUT, limit)}
        if tools:
            body["tools"] = [{"type": "function", "name": t["name"], "description": t["description"], "parameters": t["schema"], "strict": False} for t in tools]
        end = None
        for line in self._lines("/responses", body):
            if not line.startswith("data:") or line[5:].strip() == "[DONE]":
                continue
            try:
                d = json.loads(line[5:])
            except ValueError:
                raise ModelError(T("bad_answer", provider=self.title)) from None
            kind = d.get("type")
            if kind == "response.output_text.delta":
                say("text", d.get("delta") or "")
            elif kind in ("response.completed", "response.incomplete", "response.failed"):
                end = d["response"]
            elif kind == "error":
                raise ModelError(T("not_accepted", provider=self.title, code=d.get("code") or "", text=keystore.Redact.clean(str(d.get("message")))[:300]))
        if not end:                   # the connection ended before the last event
            raise ModelError(T("bad_answer", provider=self.title))
        rows = end.get("output") or []
        parts = [x for i in rows if i.get("type") == "message" for x in i.get("content") or []]
        text = "\n".join(x["text"] for x in parts if x.get("type") == "output_text").strip()
        used = (end.get("usage") or {}).get("total_tokens") or guess(body) + guess(rows)
        if end.get("status") == "failed" or end.get("error"):
            e = end.get("error") or {}
            raise ModelError(T("not_accepted", provider=self.title, code=e.get("code") or "", text=keystore.Redact.clean(str(e.get("message")))[:300]))
        why = (end.get("incomplete_details") or {}).get("reason")
        if any(x.get("type") == "refusal" for x in parts) or why == "content_filter":
            raise ModelError(T("declined", tokens=used), used)
        if end.get("status") == "incomplete" or why:
            raise ModelError(T("cut_off", tokens=used), used)
        calls = [{"id": i["call_id"], "name": i["name"], "input": _input(i.get("arguments"))} for i in rows if i.get("type") == "function_call"]
        return Turn(text, calls, used, end.get("model") or self.model, {"by": self.ident(), "content": rows})


# --- a model on this computer -----------------------------------------------

class Local(_Http):
    """Ollama, with its own interface: only this one lets us set how much text the model reads."""
    id, address = "local", "http://127.0.0.1:11434"
    window = 16_384

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        if not _loopback(self.address):
            raise ModelError(T("not_local"))
        self._facts: dict | None = None

    def _show(self) -> dict:
        """What the server says about the model. A cloud model of the server is refused: its data would leave the computer."""
        if self._facts is None:
            import httpx
            try:
                r = httpx.post(self.address + "/api/show", json={"model": self.model}, timeout=20)
            except httpx.HTTPError:
                raise ModelError(T("no_local_server", address=self.address)) from None
            self._status(r.status_code, r.text)
            d = r.json()
            if d.get("remote_host") or d.get("remote_model") or re.search(r"[:-]cloud$", self.model):
                raise ModelError(T("cloud_model", model=self.model))
            self._facts = d
        return self._facts

    @property
    def leaves(self) -> bool:
        return False

    def ready(self) -> None:
        super().ready()
        self.functions = self.functions and "tools" in (self._show().get("capabilities") or ["tools"])

    def models(self) -> list[str]:
        try:
            rows = self._get("/api/tags").get("models") or []
        except ModelError:
            raise ModelError(T("no_local_server", address=self.address)) from None
        return sorted(str(m.get("name")) for m in rows if not (m.get("remote_host") or m.get("remote_model")))

    def _messages(self, system, messages) -> list[dict]:
        out = [{"role": "system", "content": system}]
        for m in messages:
            if m["role"] == "user":
                out.append({"role": "user", "content": m["text"]})
            elif m["role"] == "results":
                out += [{"role": "tool", "tool_name": r["name"], "content": r["text"]} for r in m["results"]]
            else:
                calls = [{"function": {"name": c["name"], "arguments": c["input"]}} for c in m["calls"]]
                out.append({"role": "assistant", "content": m["text"]} | ({"tool_calls": calls} if calls else {}))
        return out

    def stream(self, system, messages, tools, limit, say) -> Turn:
        self._show()                  # each time: the model can change behind the same name
        body = {"model": self.model, "messages": self._messages(system, messages), "stream": True, "keep_alive": "10m",
                "options": {"num_ctx": self.window, "num_predict": 1500, "temperature": 0.2}}
        if tools:
            body["tools"] = [_function(t) for t in tools]
        most = max([v for k, v in (self._show().get("model_info") or {}).items() if k.endswith(".context_length")] or [self.window])
        if guess(body) + 1500 > self.window:      # the text does not fit: more length, if the model has it. It takes more memory, so not before
            body["options"]["num_ctx"] = max(self.window, -(-(guess(body) + min(OUTPUT, limit)) // 4096) * 4096)
        size = body["options"]["num_ctx"] = min(most, body["options"]["num_ctx"])
        body["options"]["num_predict"] = max(1500, min(OUTPUT, limit, size - guess(body)))      # an inventory needs more than a short answer
        if guess(body) * 3 // 4 > size:
            raise ModelError(T("too_long_for_model", model=self.model))
        text, calls, tokens, stop = "", [], 0, None
        for line in self._lines("/api/chat", body):
            try:
                d = json.loads(line)
            except ValueError:
                raise ModelError(T("bad_answer", provider=self.title)) from None
            if d.get("error"):
                raise ModelError(T("not_accepted", provider=self.title, code="", text=str(d["error"])[:300]))
            x = d.get("message") or {}
            if x.get("content"):
                text += x["content"]
                say("text", x["content"])
            for f in x.get("tool_calls") or []:
                f = f.get("function") or {}
                calls.append({"id": f"call_{len(messages)}_{len(calls)}", "name": str(f.get("name")), "input": _input(f.get("arguments"))})
            if d.get("done"):
                tokens, stop = (d.get("prompt_eval_count") or 0) + (d.get("eval_count") or 0), d.get("done_reason")
        if stop == "length":
            raise ModelError(T("cut_off", tokens=tokens), tokens)
        return Turn(text.strip(), calls, tokens or guess(body) + guess(text), self.model)


# --- the choice of the user -------------------------------------------------

# The services in alphabetical order, then the two that need an address or a server of the user. No recommendation.
ALL = {p.id: p for p in (Anthropic, DeepSeek, Gemini, Mistral, OpenAI, Qwen, Compatible, Local)}


def current(role: str = "") -> Provider | None:
    """None: the user made no choice. There is no default. role: an agent that can have its own model. Without one it uses the model of the copilot."""
    s = settings.read().get("model") or {}
    mine = (s.get("roles") or {}).get(role) or {}
    p = ALL.get(mine.get("provider") or s.get("provider", ""))
    if not p:
        return None
    mine = mine or s.get(p.id) or {}
    return p(mine.get("model", ""), mine.get("address", ""), mine.get("functions", True))


def choose(provider: str, model: str, address: str = "", role: str = "") -> Provider:
    """Tests the choice, then keeps it."""
    if role:
        every = (settings.read().get("model") or {}).get("roles") or {}
        if not provider:              # the same model as the copilot
            settings.write("model", roles={k: v for k, v in every.items() if k != role})
            return current()
    if provider not in ALL:
        raise ModelError(T("choose_provider"))
    p = ALL[provider](model, address)
    p.ready()
    if role:
        settings.write("model", roles=every | {role: {"provider": provider, "model": p.model, "address": p.address, "functions": p.functions}})
        return p
    settings.write("model", **{"provider": provider, provider: {"model": p.model, "address": p.address, "functions": p.functions}})
    return p


def without_functions(p: Provider) -> None:
    p.functions = False
    settings.write("model", **{p.id: {"model": p.model, "address": p.address, "functions": False}})


def token_limit() -> int:
    return int((settings.read().get("model") or {}).get("tokens", 100_000))

"""A simulated model service on this computer. It gives fixed replies in the three formats, and keeps each request.
It never answers a question. Use it for tests only."""
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Simulated(ThreadingHTTPServer):
    def __init__(self, port=0):
        super().__init__(("127.0.0.1", port), Handler)
        self.key = "test"
        self.requests, self.script, self.show = [], None, {"capabilities": ["completion", "tools"], "model_info": {"x.context_length": 32768}}
        threading.Thread(target=self.serve_forever, daemon=True).start()

    @property
    def url(self):
        return f"http://127.0.0.1:{self.server_address[1]}"


def text(t):
    return {"text": t}


def call(name, **value):
    return {"text": "One moment.", "calls": [(name, value)]}


def reply(last, first):
    """last: the last message, as text or as a list of results. It checks the graph, or proposes a detection, and then answers."""
    if isinstance(last, str):
        if "Propose" not in last:
            return call("check_graph", source="shared")
        chain = re.search(r"^Chain: (.+?) \|", first, re.M).group(1)
        target = re.search(r"^AN:THR.*targets: ([^,\n]+)", first, re.M).group(1)
        n = len(re.findall(r"^AN:DET", first, re.M))
        return call("propose_elements", chain=chain, reason="SIMULATED reply. No real analysis.",
                    elements=[{"name": f"AN:DET:Detection Signature:{n + 40:02}", "short_name": "Simulated detection", "description": "SIMULATED.", "targets": [target]}])
    return text("SIMULATED reply, not from a model.\nIt used: " + last[0][:4000])


# --- the formats of the services, as their documents give them (read on 2026-12-27) ---

def _sse(rows, done=True):
    return ("".join(f"data: {json.dumps(r)}\n\n" for r in rows) + ("data: [DONE]\n\n" if done else "")).encode()


def _chat(name, wrong_key, check, call_rows, asks_usage=True, thinking=False):
    """One service with the chat completions format. check(body) gives the text of a fault. call_rows(calls) gives the deltas of the calls."""
    def answer(h, body):
        if h.headers.get("Authorization") != "Bearer " + h.server.key:
            return h.out(wrong_key[0], json.dumps(wrong_key[1]).encode(), "application/json")
        if fault := check(body):
            return h.out(400, json.dumps({"error": {"message": fault, "type": "invalid_request_error", "param": None, "code": "invalid_request_error"}}).encode(), "application/json")
        made = h.server.script(body)
        if isinstance(made, tuple):
            return h.out(made[0], json.dumps(made[1]).encode(), "application/json")
        words, calls = made.get("text", ""), made.get("calls", [])
        base = lambda delta, stop=None: {"id": "c1", "object": "chat.completion.chunk", "created": 1, "model": body["model"], "choices": [{"index": 0, "delta": delta, "finish_reason": stop}], "usage": None}
        rows = [base({"role": "assistant", "content": ""})]
        rows += [base({"content": None, "reasoning_content": t}) for t in (f"{name} thinks ", "twice.")] if thinking else []
        rows += [base({"content": words[i:i + 9]}) for i in range(0, len(words), 9)] + [base({"tool_calls": [r]}) for r in call_rows(calls, len(body["messages"]))]
        rows.append(base({}, made.get("stop") or ("tool_calls" if calls else "stop")))
        usage = {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120}
        if not asks_usage:
            rows[-1]["usage"] = usage
        elif (body.get("stream_options") or {}).get("include_usage"):
            rows.append(base({}) | {"choices": [], "usage": usage})
        h.out(200, _sse(rows), "text/event-stream")
    return answer


def _first_then_arguments(later):
    """The first part of a call has the id and the name. The later parts have only a piece of the arguments."""
    def rows(calls, n):
        for i, (name, v) in enumerate(calls):
            j = json.dumps(v, ensure_ascii=False)
            yield {"index": i, "id": f"call_{n}_{i}", "type": "function", "function": {"name": name, "arguments": ""}}
            for k in range(0, len(j), 7):
                yield {"index": i, **later, "function": {**({"name": None} if later else {}), "arguments": j[k:k + 7]}}
    return rows


def _gemini_calls(calls, n):
    for i, (name, v) in enumerate(calls):
        yield {"index": i, "id": f"function-call-{n}-{i}", "type": "function", "function": {"name": name, "arguments": json.dumps(v)}} | ({"extra_content": {"google": {"thought_signature": f"SIGNATURE-{n}"}}} if i == 0 else {})


def _mistral_calls(calls, n):
    for i, (name, v) in enumerate(calls):
        yield {"id": f"mis{n}{i}", "function": {"name": name, "arguments": v if i else json.dumps(v)}}       # no index, and the arguments can be an object


def _needs_thinking(body):
    if body.get("tools") and any(m["role"] == "assistant" and not m.get("reasoning_content") for m in body["messages"]):
        return "The reasoning_content in the thinking mode must be passed back to the API."


def _needs_signature(body):
    for m in body["messages"]:
        if m["role"] == "assistant" and m.get("tool_calls") and not m["tool_calls"][0].get("extra_content", {}).get("google", {}).get("thought_signature", "").startswith("SIGNATURE-"):
            return "Function call is missing a thought_signature."


def _strict_mistral(body):
    if "stream_options" in body:
        return "Extra inputs are not permitted: stream_options"
    if any(m["role"] == "tool" and not m.get("name") for m in body["messages"]):
        return "A tool message needs a name."


def _responses(h, body):
    """The Responses interface."""
    if h.headers.get("Authorization") != "Bearer " + h.server.key:
        return h.out(401, json.dumps({"error": {"message": "Incorrect API key provided: SECRET-KEY-TEXT.", "type": "invalid_request_error", "param": None, "code": "invalid_api_key"}}).encode(), "application/json")
    ids = [i["call_id"] for i in body["input"] if i.get("type") == "function_call"]
    fault = "store must be false in this test" if body.get("store") is not False else "messages is not known" if "messages" in body else "No tool call found for function call output." if any(
        i.get("type") == "function_call_output" and i["call_id"] not in ids for i in body["input"]) else ""
    if fault:
        return h.out(400, json.dumps({"error": {"message": fault}}).encode(), "application/json")
    made = h.server.script(body)
    if isinstance(made, tuple):
        return h.out(made[0], json.dumps(made[1]).encode(), "application/json")
    words, n, stop = made.get("text", ""), len(body["input"]), made.get("stop")
    output = [{"type": "reasoning", "id": f"rs_{n}", "summary": [], "encrypted_content": f"SEALED-{n}"}]
    if stop == "refusal":
        output.append({"type": "message", "id": f"msg_{n}", "role": "assistant", "status": "completed", "content": [{"type": "refusal", "refusal": "No."}]})
    elif words:
        output.append({"type": "message", "id": f"msg_{n}", "role": "assistant", "status": "completed", "content": [{"type": "output_text", "text": words, "annotations": []}]})
    output += [{"type": "function_call", "id": f"fc_{n}{i}", "call_id": f"call_{n}{i}", "name": name, "arguments": json.dumps(v), "status": "completed"} for i, (name, v) in enumerate(made.get("calls", []))]
    r = {"id": "resp_1", "object": "response", "model": body["model"], "status": "incomplete" if stop == "length" else "completed", "error": None,
         "incomplete_details": {"reason": "max_output_tokens"} if stop == "length" else None, "output": output, "usage": {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120}}
    rows = [{"type": "response.created", "response": r | {"output": [], "status": "in_progress"}}]
    rows += [{"type": "response.output_text.delta", "item_id": f"msg_{n}", "output_index": 1, "content_index": 0, "delta": words[i:i + 9]} for i in range(0, len(words), 9)]
    rows.append({"type": "response.incomplete" if stop == "length" else "response.completed", "response": r})
    h.out(200, "".join(f"event: {x['type']}\ndata: {json.dumps(x | {'sequence_number': i})}\n\n" for i, x in enumerate(rows)).encode(), "text/event-stream")


# --- the web search of each service, as its documents give it (read on 2026-12-27) ---

def _search(kind):
    """The script gives {"text", "pages": [(address, title)], "stop"}. The answer has the form of the service."""
    def answer(h, body):
        if h.headers.get("Authorization") != "Bearer " + h.server.key and kind != "messages":
            return h.out(401, json.dumps({"error": {"message": "Wrong key SECRET-KEY-TEXT"}}).encode(), "application/json")
        made = h.server.script(body)
        if isinstance(made, tuple):
            return h.out(made[0], json.dumps(made[1]).encode(), "application/json")
        t, pages, model = made["text"], made["pages"], body["model"]
        if kind == "messages":
            found = [{"type": "web_search_result", "url": u, "title": n, "encrypted_content": "x", "page_age": None} for u, n in pages]
            half = len(t) // 2            # citations cut the text into blocks, also in the middle of a word
            d = {"id": "msg_1", "type": "message", "role": "assistant", "model": model, "stop_reason": made.get("stop") or "end_turn", "stop_sequence": None, "usage": {"input_tokens": 90, "output_tokens": 30},
                 "content": [{"type": "server_tool_use", "id": "srvtoolu_1", "name": "web_search", "input": {"query": "q"}},
                             {"type": "web_search_tool_result", "tool_use_id": "srvtoolu_1", "content": {"type": "web_search_tool_result_error", "error_code": made["fault"]} if made.get("fault") else found},
                             {"type": "text", "text": t[:half]}, {"type": "text", "text": t[half:], "citations": []}]}
        elif kind == "responses":
            only = "sources" if "/compatible-mode/" in h.path or "web_search_call.action.sources" in body.get("include", []) else ""
            d = {"id": "resp_1", "object": "response", "model": model, "status": "incomplete" if made.get("stop") else "completed", "error": None, "usage": {"total_tokens": 120}, "output": [
                {"type": "web_search_call", "id": "ws_1", "status": "completed", "action": {"type": "search", "query": "q"} | ({"sources": [{"type": "url", "url": u} for u, _ in pages]} if only else {})},
                {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": t, "annotations": [] if "/compatible-mode/" in h.path else [
                    {"type": "url_citation", "start_index": 0, "end_index": 1, "url": u + ("&" if "?" in u else "?") + "utm_source=service", "title": n} for u, n in pages[:1]]}]}]}
        elif kind == "chat":
            d = {"id": "c1", "object": "chat.completion", "model": model, "usage": {"total_tokens": 120}, "choices": [{"index": 0, "finish_reason": "length" if made.get("stop") else "stop", "message": {
                "role": "assistant", "content": t, "annotations": [{"type": "url_citation", "url_citation": {"url": u, "title": n, "start_index": 0, "end_index": 1}} for u, n in pages[:1]],
                "server_tool_calls": [{"index": 0, "reasoning_content": "", "calls": [{"index": 0, "id": "srvtoolu_1", "type": "deepseek_web_search", "kind": "search", "action": {"type": "search", "queries": ["q"]},
                                                                                      "status": "completed", "sources": [{"url": u, "title": n} for u, n in pages]}]}]}}]}
        else:
            d = {"conversation_id": "conv_1", "object": "conversation.response", "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120, "connector_tokens": 0, "connectors": {"web_search": 1}}, "outputs": [
                {"type": "tool.execution", "name": "web_search", "object": "entry", "id": "tool_1"},
                {"type": "message.output", "object": "entry", "role": "assistant", "model": model, "id": "msg_1", "content": [
                    {"type": "text", "text": t}, *({"type": "tool_reference", "tool": "web_search", "title": n, "url": u, "source": "brave"} for u, n in pages)]}]}
        h.out(200, json.dumps(d).encode(), "application/json")
    return answer


SEARCHES = {("/v1/messages", "web_search_20250305"): _search("messages"), ("/chat/completions", "deepseek_web_search"): _search("chat"), ("/v1/conversations", "web_search"): _search("conversations"),
            ("/v1/responses", "web_search"): _search("responses"), ("/compatible-mode/v1/responses", "web_search"): _search("responses")}


_error = lambda m, c: {"error": {"message": m, "type": "invalid_request_error", "param": None, "code": c}}
FORMATS = {
    "/chat/completions": _chat("deepseek", (401, _error("Authentication Fails", "invalid_request_error")), _needs_thinking, _first_then_arguments({}), thinking=True),
    "/v1beta/openai/chat/completions": _chat("gemini", (400, [{"error": {"code": 400, "message": "API key not valid. Please pass a valid API key.", "status": "INVALID_ARGUMENT"}}]), _needs_signature, _gemini_calls),
    "/v1/chat/completions": _chat("mistral", (401, {"message": "Unauthorized"}), _strict_mistral, _mistral_calls, asks_usage=False),
    "/compatible-mode/v1/chat/completions": _chat("qwen", (401, _error("Invalid API-key provided.", "invalid_api_key")), lambda b: "", _first_then_arguments({"id": "", "type": "function"})),
    "/v1/responses": _responses}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/compatible-mode/v1/models":
            return self.out(404, b"{}", "application/json")
        if self.path == "/v1beta/openai/models":
            return self.out(200, json.dumps({"object": "list", "data": [{"id": "models/model-a", "object": "model"}]}).encode(), "application/json")
        self.out(200, json.dumps({"data": [{"id": "model-a"}], "models": [{"name": "small:1b"}, {"name": "big-cloud", "remote_host": "https://x"}]}).encode(), "application/json")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        s = self.server
        if self.path == "/api/show":
            return self.out(200, json.dumps(s.show).encode(), "application/json")
        s.requests.append({"path": self.path, "headers": dict(self.headers), "body": body})
        if search := next((f for t in body.get("tools") or [] if (f := SEARCHES.get((self.path.split("?")[0], t.get("type"))))), None):
            return search(self, body)
        if self.path in FORMATS:
            return FORMATS[self.path](self, body)
        m = body["messages"]
        if self.path.startswith("/v1/messages"):
            c = m[-1]["content"]
            last, first = (c if isinstance(c, str) else [x["content"] for x in c]), m[0]["content"]
        else:
            last, first = m[-1]["content"] if m[-1]["role"] == "user" else [x["content"] for x in m if x["role"] == "tool"][-1:], m[1]["content"]
        made = s.script(body) if s.script else reply(last, first)
        if isinstance(made, tuple):
            return self.out(made[0], json.dumps(made[1]).encode(), "application/json")
        words, calls, stop = made.get("text", ""), made.get("calls", []), made.get("stop")
        parts = [words[i:i + 9] for i in range(0, len(words), 9)]
        if self.path.startswith("/v1/messages"):
            stop = stop or ("tool_use" if calls else "end_turn")
            ev = [{"type": "message_start", "message": {"id": "msg_1", "type": "message", "role": "assistant", "model": body["model"], "content": [], "stop_reason": None, "stop_sequence": None,
                   "usage": {"input_tokens": len(json.dumps(body)) // 4, "output_tokens": 1}}},
                  {"type": "content_block_start", "index": 0, "content_block": {"type": "thinking", "thinking": "", "signature": ""}},
                  {"type": "content_block_delta", "index": 0, "delta": {"type": "signature_delta", "signature": "c2lt"}}, {"type": "content_block_stop", "index": 0}]
            if parts:
                ev += [{"type": "content_block_start", "index": 1, "content_block": {"type": "text", "text": ""}},
                       *({"type": "content_block_delta", "index": 1, "delta": {"type": "text_delta", "text": p}} for p in parts), {"type": "content_block_stop", "index": 1}]
            for i, (n, v) in enumerate(calls, 2 if parts else 1):
                ev += [{"type": "content_block_start", "index": i, "content_block": {"type": "tool_use", "id": f"toolu_{len(m)}_{i}", "name": n, "input": {}}},
                       {"type": "content_block_delta", "index": i, "delta": {"type": "input_json_delta", "partial_json": json.dumps(v)}}, {"type": "content_block_stop", "index": i}]
            ev += [{"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 50}}, {"type": "message_stop"}]
            raw = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in ev)
            return self.out(200, raw.encode(), "text/event-stream")
        if self.path == "/api/chat":
            rows = [{"message": {"role": "assistant", "content": p}, "done": False} for p in parts]
            rows += [{"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": n, "arguments": v}} for n, v in calls]}, "done": False}] if calls else []
            rows.append({"message": {"role": "assistant", "content": ""}, "done": True, "done_reason": stop or "stop", "prompt_eval_count": 100, "eval_count": 20})
            return self.out(200, "\n".join(json.dumps(r) for r in rows).encode(), "application/x-ndjson")
        rows = [{"choices": [{"index": 0, "delta": {"content": p}}]} for p in parts]
        for i, (n, v) in enumerate(calls):
            j = json.dumps(v)
            rows += [{"choices": [{"index": 0, "delta": {"tool_calls": [{"index": i, "id": f"c{len(m)}{i}", "function": {"name": n, "arguments": j[:7]}}]}}]},
                     {"choices": [{"index": 0, "delta": {"tool_calls": [{"index": i, "function": {"arguments": j[7:]}}]}}]}]
        rows += [{"choices": [{"index": 0, "delta": {}, "finish_reason": stop or ("tool_calls" if calls else "stop")}]}, {"choices": [], "usage": {"total_tokens": 120}}]
        self.out(200, ("".join(f"data: {json.dumps(r)}\n\n" for r in rows) + "data: [DONE]\n\n").encode(), "text/event-stream")

    def out(self, code, raw, kind):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *a):
        pass

"""The window of the copilot: a page that only this computer and this user can open. Text of a model or a graph is shown as text, never as code."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import queue
import secrets
import threading
from pathlib import Path

from . import agents, chain as ch, coach, copilot, desktop, find, harness, keystore, live, meter, misp, normative, providers, service, settings, transforms as tf
from .texts import COPILOT_NAME, T, table

WORD = secrets.token_urlsafe(24)      # new at each start of the service
_port = 0
_front = ""                           # the graph that the user works with
_since = 0.0                          # when the user connected the newest graph that was in front
_old: dict | None = None              # an answer entity that the user wants to read
_stop = threading.Event()
_busy = threading.Lock()


def _graph() -> live.Live | None:
    """The graph in front. It stays until the user connects a new graph, or selects an entity in another one."""
    global _front, _since
    every = live.connected()
    if not every:
        return None
    new, g = max(every, key=lambda x: x.since), live.GRAPHS.get(_front)
    if new.since > _since or not (g and g.connected):
        _front, _since, g = new.id, max(new.since, _since), new
    return g


def _select() -> tuple[live.Live | None, list[str]]:
    """The graph in front and the names of the selected entities."""
    global _front
    got = desktop.selection()
    if got is None:                   # this computer cannot tell: use the last selection of the action Ask
        g = live.GRAPHS.get(live.asked["graph"])
        return (g, live.asked["names"]) if g and g.connected else (_graph(), [])
    if not got["ids"]:
        return _graph(), []
    g = live.by_ids(set(got["ids"]))
    # The Maltego plan can leave out the element that the user clicked. The program knows it if it is in the open incident.
    x = g or _graph()
    out = [n for n in got.get("nodes", ()) if x and x.data.part and (n.chain, n.key) not in x.data.names.values() and n.chain in {c.name for c in x.data.chains} and n.key in {k.key for k in harness.known(n.chain)}]
    g = x if out else g
    if not g and not live.connected() and copilot.of_graph(None).get("incident"):
        return None, []               # a new incident has no graph yet: what is selected in another graph does not belong to it
    if not g:
        raise providers.ModelError(T("connect_first") + (" " + T("part_entity") if (x := _graph()) and x.data.part else ""))
    _front = g.id
    names = {n.key: f"{n.short_name} ({n.key})" for x in g.data.chains for n in x.nodes}
    picked = [names.get(v, v) for i in got["ids"] if i in g.data.names for _, v in [g.data.names[i]]] + [f"{n.short_name} ({n.key})" for n in out]
    return g, picked if len(picked) < g.data.count else []      # all entities: the question is about the graph


def _state() -> dict:
    g = _graph()
    c = copilot.of_graph(g)
    p = providers.current()
    needs = copilot.need(c, g, p) if p else ""
    mark = (g.data.mark if g else "") or c["mark"]
    mine = settings.read().get("model") or {}
    h = copilot.function(c, g)
    team = {r: {"title": q.title, "model": q.model, "leaves": q.leaves, "need": copilot.need(c, g, q), "own": q.ident() != p.ident(), "ready": agents.allowed(h["chain"], r, copilot._nodes(g, h["chain"]))}
            for r in agents.ROLES if h and h["agents"] and p and (q := providers.current(r))}
    choices = []
    for k, q in providers.ALL.items():
        own = mine.get(k) or {}
        choices.append({"id": k, "title": T(f"provider_{k}"), "model": own.get("model") or q.model, "address": own.get("address") or q.address, "leaves": k != "local", "key": bool(q.key), "edit": bool(q.regions) or k in ("compatible", "local"),
                        "regions": [{"address": a, "region": r} for a, r in q.regions.items()], "place": T(f"place_{k}")})
    return {"conversation": c["id"], "count": len(c["show"]), "total": c["tokens"], "graph": {"title": g.data.title(), "count": g.data.count, "part": g.data.part, "chain": len(copilot.of_part(g))} if g else None,
            "provider": {"id": p.id, "title": p.title, "model": p.model, "leaves": p.leaves, "searches": p.searches, "search_model": p.search_model, "no_search": "" if p.searches else T(p.no_search, provider=p.title)} if p else None, "need": needs, "mark": mark,
            "shared": bool(p and p.leaves and c["approved"] and c["approved"]["ident"] == p.ident()), "shared_with": (c["approved"] or {}).get("names", []), "agents": team, "roles": {r: {"provider": x["provider"], "model": x["model"], "address": x["address"]} for r, x in (mine.get("roles") or {}).items()}, "misp": bool((settings.read().get("misp") or {}).get("url")), "with_misp": c["misp"],
            "steps": copilot.steps(c, g), "function": h, "meter": meter.view(h["chain"]) if h else None, "coach": coach.state(), "guides": coach.titles(), "choices": choices, "public": find.public(), "old": _old, "asked": live.asked["n"], "asked_names": live.asked["names"]}


def _stored(choices: list[dict]) -> None:
    for x in choices:
        x["stored"] = False
        if x["key"]:
            try:
                x["stored"] = bool(keystore.get(providers.ALL[x["id"]].key))
            except keystore.KeyStoreError:
                pass


_keys: list = [0.0, []]


def _full_state() -> dict:
    import time
    s = _state()
    if time.monotonic() - _keys[0] > 20 or not _keys[1]:          # the key store is slow, so not at each request
        _stored(s["choices"])
        _keys[:] = [time.monotonic(), [x["stored"] for x in s["choices"]]]
    for x, y in zip(s["choices"], _keys[1]):
        x["stored"] = y
    return s


def _history() -> dict:
    c = copilot.of_graph(_graph())
    return {"show": [m | ({"offers": [c["offers"][i] for i in m["offers"] if i in c["offers"]]} if m["who"] == "copilot" else {}) for m in c["show"]]}


def _data() -> dict:
    g = _graph()
    h = copilot.function(copilot.of_graph(g), g)
    return {"text": "\n".join([*(g.data.rows().values() if g else ()), *((h["note"], h["more"]) if h and h["record"] else ()), *(f"{s['id']}: {s['title']}\n{s['text']}\n" for s in copilot._new_incident(copilot.of_graph(g), g))])}


def _do(what: str) -> dict:
    from . import launcher
    if what == "example":
        f = next(iter(sorted(ch.BUILT_IN.glob("*/graphs/*.mtgx"))))
        own = Path(os.environ.get("MFS_GRAPHS", "~/Maltego for Space")).expanduser() / f.name
        if not launcher.open_graph(own if own.is_file() else f):
            raise providers.ModelError(T("not_possible"))
    elif what == "layout":
        g = _graph()
        for x in g.data.chains if g else []:
            tf.open_file(ch.find(x.name) or x)
    return {}


# --- each address, with its function ----------------------------------------

def _answer(path: str, d: dict) -> dict:
    global _old
    g = _graph()
    c = copilot.of_graph(g)
    if path in SEEN and d.get("conversation", c["id"]) != c["id"]:
        if path != "stopshare":
            raise providers.ModelError(T("other_graph"))
        c = copilot.load(str(d["conversation"]))              # to stop is always possible
    if path == "approve":
        copilot.approve(c, g, providers.current(str(d.get("role") or "")), d.get("amber") is True, d.get("misp") is True)
    elif path == "stopshare":
        _stop.set()
        copilot.stop_sharing(c)
    elif path == "stop":
        _stop.set()
    elif path == "accept":
        keys = d.get("keys")
        text = copilot.accept(c, g, str(d.get("id")), [str(k) for k in keys] if isinstance(keys, list) else None)
        if g:
            threading.Timer(1.2, desktop.full_graph).start()      # Maltego must draw the new entity first
        return {"text": text, "layout": bool(g)}
    elif path == "refuse":
        copilot.refuse(c, str(d.get("id")))
    elif path == "pin":
        text = copilot.pin(c, g, int(d.get("n", -1)))
        threading.Timer(1.2, desktop.full_graph).start()      # Maltego must draw the new entity first
        return {"text": text}
    elif path == "function":
        text = copilot.move(c, g, str(d.get("act")), str(d.get("name") or ""))
        if d.get("act") in ("next", "back", "again"):
            threading.Timer(1.2, desktop.full_graph).start()  # Maltego must draw the new entities first
        return {"text": text}
    elif path == "source":
        return copilot.source(c, g, str(d.get("act")), str(d.get("value") or ""), str(d.get("title") or ""))
    elif path == "limit":
        h = copilot.function(c, g)
        meter.set_limit(h["chain"] if h else "", d.get("value"))
    elif path == "find":
        return copilot.find_incident(c, g, str(d.get("act")), d)
    elif path == "open":
        return {"text": _open(c, g, str(d.get("name") or ""))}
    elif path == "new":
        copilot.forget(g)
    elif path == "do":
        return _do(d.get("what"))
    elif path == "models":
        k = providers.ALL[d.get("provider")]
        return {"models": k("", str(d.get("address") or "")).models()}
    elif path == "choose":
        role = str(d.get("role") or "")
        providers.choose(str(d.get("provider") or ""), str(d.get("model") or ""), str(d.get("address") or ""), role if role in agents.ROLES else "")
    elif path == "key":
        name = providers.ALL[d.get("provider")].key
        if not desktop.key_window(name):
            raise providers.ModelError(T("no_key", provider=T(f"provider_{d.get('provider')}"), key=name))
        _keys[1] = []
        return {"stored": bool(keystore.get(name))}
    elif path == "closeold":
        _old = None
    elif path == "coach":
        s = coach.state()
        if d.get("act") == "start":
            coach.go(int(d.get("guide", 0)), 0)
        elif d.get("act") == "back" and s:
            coach.go(s["guide"], s["step"] - 1)
        elif d.get("act") == "end":
            coach.end()
        elif d.get("act") == "check":
            good, text = coach.check()
            return {"good": good, "text": text}
    return {}


SEEN = ("approve", "stopshare", "accept", "refuse", "pin", "new", "function", "open", "source", "find", "limit")      # these act on the graph that the user saw
POSTS = ("limit", "source", "find", "function", "open", "approve", "stopshare", "stop", "accept", "refuse", "pin", "new", "do", "models", "choose", "key", "closeold", "coach")


def _reasoned(f, *a) -> dict:
    try:
        return f(*a)
    except (ValueError, providers.ModelError, keystore.KeyStoreError, misp.MispError) as e:
        return {"error": keystore.Redact.clean(str(e))}
    except Exception as e:
        logging.getLogger("mfs").exception("The window asked for something that failed")
        return {"error": f"{T('not_possible')} ({type(e).__name__})."}


def _open(c: dict, g, question: str) -> str | list[str]:
    """The name of an incident opens it. No model is necessary. Two or more incidents: their names."""
    got = harness.find(question)
    name = lambda x: x.name if isinstance(x, ch.Chain) else x.title
    got = [x for x in got if name(x) == question] or got
    if not got:
        return ""
    if len(got) > 1:
        return [name(x) for x in got[:20]]
    text = copilot.open_record(c, g, got[0])
    copilot.told(c, question, text)
    return text


def _ask(question: str, emit, role: str = "") -> None:
    """Runs in a thread. The last part is always done or error."""
    def go() -> dict:
        if not _busy.acquire(blocking=False):
            raise providers.ModelError(T("too_many"))
        try:
            _stop.clear()
            if role:
                g = _graph()
                c = copilot.of_graph(g)
                copilot.ask_agent(c, g, role, lambda e: emit(e | ({"n": len(c["show"]) + 1} if e["t"] == "done" else {})), _stop)
                return {}
            g, names = _select()
            emit({"t": "about", "names": names})
            c = copilot.of_graph(g)
            copilot.ask(c, g, question, names, lambda e: emit(e | ({"n": len(c["show"]) - 1} if e["t"] == "done" else {})), _stop)
            return {}
        finally:
            _busy.release()
    r = _reasoned(go)
    if r.get("error"):
        emit({"t": "error", "text": r["error"]})


def app(port: int):
    from starlette.applications import Starlette
    from starlette.responses import HTMLResponse, JSONResponse, StreamingResponse
    from starlette.routing import Route
    safe = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}

    async def page(_):
        n = secrets.token_urlsafe(12)
        t = (Path(__file__).parent / "copilot.html").read_text(encoding="utf-8")
        texts = json.dumps(table()["page"], ensure_ascii=False).replace("<", "\\u003c")
        return HTMLResponse(t.replace("NONCE", n).replace("TITLE", COPILOT_NAME, 1).replace("TEXTS", texts), headers=safe | {
            "Content-Security-Policy": f"default-src 'none'; style-src 'nonce-{n}'; script-src 'nonce-{n}'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
            "Referrer-Policy": "no-referrer"})

    def reader(f):
        async def run(_):
            return JSONResponse(await asyncio.to_thread(_reasoned, f), headers=safe)
        return run

    async def body(request) -> dict | None:
        if request.headers.get("content-type", "").split(";")[0] != "application/json":
            return None
        try:
            d = json.loads((await request.body())[:40_000_000 if request.url.path.endswith("/source") else 100_000])
            return d if isinstance(d, dict) else None
        except ValueError:
            return None

    def writer(path):
        async def run(request):
            d = await body(request)
            return JSONResponse({"error": "Wrong request."}, 400) if d is None else JSONResponse(await asyncio.to_thread(_reasoned, _answer, path, d), headers=safe)
        return run

    async def ask(request):
        d = await body(request)
        if d is None:
            return JSONResponse({"error": "Wrong request."}, 400)
        q: queue.Queue = queue.Queue()

        def work():
            try:
                _ask(str(d.get("question") or ""), q.put, str(d.get("role") or ""))
            finally:
                q.put(None)
        threading.Thread(target=work, daemon=True).start()

        async def parts():
            while (e := await asyncio.to_thread(q.get)) is not None:
                yield json.dumps(e, ensure_ascii=False) + "\n"
        return StreamingResponse(parts(), media_type="application/x-ndjson", headers=safe)

    a = Starlette(routes=[Route(f"/{WORD}/", page), Route(f"/{WORD}/state", reader(_full_state)), Route(f"/{WORD}/history", reader(_history)), Route(f"/{WORD}/data", reader(_data)), Route(f"/{WORD}/normative", reader(normative.table)),
                          Route(f"/{WORD}/ask", ask, methods=["POST"]), *(Route(f"/{WORD}/{p}", writer(p), methods=["POST"]) for p in POSTS)])
    a.add_middleware(service.Guard, word=WORD, port=port, scheme="http")
    return a


def run() -> None:
    """Starts the page beside the service, in a thread that ends with it."""
    import socket
    import uvicorn
    global _port
    s = socket.socket()
    s.bind((service.HOST, 0))         # a free port of this computer
    _port = s.getsockname()[1]
    keystore.Redact.know(WORD)
    c = uvicorn.Config(app(_port), log_config=None, access_log=False, proxy_headers=False, server_header=False)
    logging.getLogger("uvicorn.access").propagate = True      # access_log=False above switches off the log of the main service too
    threading.Thread(target=uvicorn.Server(c).run, kwargs={"sockets": [s]}, daemon=True).start()


def url() -> str:
    return f"http://{service.HOST}:{_port}/{WORD}/" if _port else ""


def open_window() -> bool:
    return bool(url()) and desktop.show(url())


def open_answer(a: dict) -> bool:
    global _old
    _old = a
    return open_window()

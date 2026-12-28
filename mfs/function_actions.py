"""The three actions of the five functions: Open Incident, Next Function, Check This Chain."""
from __future__ import annotations

import time
from dataclasses import replace

from maltego.model.prompt import PromptItem
from maltego.server import MaltegoContext, MaltegoGraph, register_transform

from . import chain as ch, harness, live, misp, proposals, sources, transforms as tf
from .copilot_actions import accept_waiting, graph_id, show_function
from .misp_actions import ANY, asking, said_yes, value_of
from .texts import T
from .transforms import CHECK, ELEMENTS, NAVIGATE, View


@register_transform(display_name="Open Incident", transform_set=NAVIGATE, input_constraint=ANY, interactive=True, description=T("open_incident_help"))
async def open_incident(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(graph, Quiet(context))
    for e in list(graph.entities)[:1]:
        words = value_of(e)
        if harness.own(words.strip()):        # a new incident that an MCP client or the window started
            await continue_new(v, context, words.strip())
            return
        got = harness.find(words)
        if not got:
            context.log.inform(T("no_incident", words=words[:80]))
            return
        if len(got) > 1:
            names = [x.name if isinstance(x, ch.Chain) else x.title for x in got[:20]]
            r = await context.choice_prompt(T("which_incident"), [PromptItem(str(i), n) for i, n in enumerate(names)], "0", timeout=300)
            pick = [i for i in range(len(names)) if r.reason == "COMPLETED" and (r.result or {}).get(str(i)) not in (None, False, "false")]
            if not pick:
                context.log.inform(T("stopped_nothing"))
                return
            got = [got[pick[0]]]
        if isinstance(got[0], ch.Chain) and harness.own(got[0].name):
            await continue_new(v, context, got[0].name)
            return
        try:
            c = harness.open_record(got[0])
        except (ValueError, misp.MispError) as x:
            context.log.inform(str(x))
            return
        g = live.GRAPHS.get(graph_id(context))
        others = {n.chain for n in v.selected} | ({x.name for x in g.data.chains} if g and g.connected else set())
        if others - {c.name}:           # one root is one chain, so another chain keeps its own graph
            context.log.inform(tf.open_file(ch.Chain(c.name, harness.upto(c, 0))))
        else:
            context.log.inform(f"{c.name}. " + show_function(v, c.name, 0))


async def continue_new(v: View, context: MaltegoContext, name: str) -> None:
    """The user confirms the sources, and then accepts the root."""
    say = context.log.inform
    if harness.sourcing(name):
        rows = sources.of(name)
        if not rows:
            say(T("source_none"))
            return
        r = await context.choice_prompt(asking(say, T("confirm_sources"), *(f"{s['id']}: {s['title']}, {s['url'] or s['kind']}, {len(s['text'])} characters" for s in rows)), [PromptItem("no", "No"), PromptItem("yes", "Yes")], "no", timeout=600)
        if said_yes(r):
            harness.confirm(name, [])
            say(T("confirmed_sources"))
        return
    if (harness.view(name, []) or {}).get("confirm") == "scope":
        s = harness.state(name)["scope"]
        lines = [f"{T('scope_objective')}: {s['objective']}", f"{T('scope_requirement')}: {s['requirement']}", f"{T('scope_in')}: {s.get('in_scope', '')}",
                 *(f"{T('scope_out')}: {x['what']}. {x['why']}" for x in s["out_of_scope"])]
        r = await context.choice_prompt(asking(say, T("confirm_scope"), *lines), [PromptItem("no", "No"), PromptItem("yes", "Yes")], "no", timeout=600)
        if said_yes(r):
            harness.confirm(name, [])
            say(T("confirmed_scope"))
        return
    if any(p["chain"] == name for p in proposals.waiting()):
        await accept_waiting(View(v.graph, context), context, {name})
        return
    if (c := ch.find(name)) and not here(v, context, name):          # the graph is closed, and the work goes on
        say(tf.open_file(c))
    say(T("waits_for_result", function=harness.title(harness.present(name, on_graph(v, context, name)))))


class Quiet:
    """An entity that is not an element is the search word here, so it gives no message."""

    def __init__(self, context):
        self.log = type("Log", (), {"inform": staticmethod(lambda t: None)})()


def here(v: View, context: MaltegoContext, name: str) -> dict[str, ch.Node]:
    """What Maltego gives now: the first elements of a connected graph, and the selected ones. A selected one is the newest."""
    g = live.GRAPHS.get(graph_id(context))
    return {n.key: n for x in (g.data.chains if g and g.connected else ()) if x.name == name for n in x.nodes} | {n.key: n for n in v.selected if n.chain == name}


def cut(v: View, context: MaltegoContext, known: int) -> bool:
    """The data is perhaps only a part of the graph. A connected graph below the limit comes complete. Rules and sources use places of the 24 too."""
    g = live.GRAPHS.get(graph_id(context))
    return g.data.part if g and g.connected else max(known, len(v.selected) + len(v.bad)) >= live.MOST


def on_graph(v: View, context: MaltegoContext, name: str) -> list[ch.Node]:
    """The elements of the full graph if it is connected. Else the selected elements."""
    known = harness.known(name)
    part = cut(v, context, len(known))
    if part and not known:
        v.say(T("part_check"))
    base = {n.key: n for n in known} if part else {}
    return harness.joined(name, list((base | here(v, context, name)).values()))


KEEP = 600            # seconds that a compared part counts
PARTS: dict[tuple[str, str], tuple[list, dict[str, tuple[float, ch.Node]]]] = {}    # (graph, chain): the chain at that time, and the elements that came


def text(n: ch.Node) -> tuple:
    return n.key, n.short_name, n.description, sorted(n.refs), n.target_type


def by_layer(nodes: list[ch.Node]) -> str:
    """The names by layer, so that the user can select one part after the other."""
    rows: dict[str, list[str]] = {}
    for n in nodes:
        rows.setdefault(n.eten.layer, []).append(n.key)
    return "; ".join(f"{k}: {', '.join(x)}" for k, x in rows.items())


def compared(v: View, context: MaltegoContext, name: str) -> list[ch.Node] | None:
    """The chain for the check. None: only a part came, and this computer does not know the chain, so each gap can be false.
    Maltego gives a large graph in parts, and the parts of the last minutes are added. A change by hand in a part that did not come is not known,
    so say which part that is. A changed element of a new incident goes to the chain on this computer. A missing element is only named, never removed."""
    s, now = harness.state(name), here(v, context, name)
    c = ch.find(name)
    known = {n.key: n for n in harness.known(name) or (c.nodes if c and not s else [])}
    if not cut(v, context, len(known)):
        g = live.GRAPHS.get(graph_id(context))
        if g and g.connected and s and (gone := [n for k, n in known.items() if k not in now]):
            v.say(T("not_on_graph", names=by_layer(gone)))
        return harness.joined(name, list(now.values()))
    if not known:
        v.say(T("part_check"))
        return None
    at, clock, version = (graph_id(context), name), time.monotonic(), sorted(map(text, known.values()))
    old = PARTS.get(at)
    came = {k: x for k, x in old[1].items() if clock - x[0] < KEEP} if old and old[0] == version else {}      # a changed chain starts again
    came |= {k: (clock, n) for k, n in now.items()}
    seen = {k: n for k, (_, n) in came.items()}
    changed = [k for k, n in seen.items() if k in known and text(n) != text(known[k])]
    new = [k for k in seen if k not in known]
    nodes = harness.joined(name, list((known | seen).values()))
    if (changed or new) and s and s["kind"] == "new":
        ch.remember(replace(c, nodes=nodes))
        version = sorted(map(text, nodes))
    PARTS[at] = (version, came)
    if changed or new:
        v.say(T("changed_by_hand", names=", ".join(changed + new)))
    rest = [n for k, n in known.items() if k not in seen]
    v.say(T("not_compared", count=len(known) - len(rest), total=len(known), names=by_layer(rest)) if rest else T("all_compared", total=len(known)))
    v.say(T("not_known"))
    return nodes


@register_transform(display_name="Next Function", transform_set=NAVIGATE, input_constraint=ELEMENTS, interactive=True, description=T("next_help"))
async def next_function(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(graph, context)
    for name in dict.fromkeys(n.chain for n in v.selected):
        s = harness.state(name)
        if not s:
            v.say(T("not_open", chain=name or "-"))
            continue
        nodes = on_graph(v, context, name)
        now = harness.present(name, nodes)
        if s["kind"] == "record":
            v.say(T("last_function") if (now := max(now, s.get("at", 0))) == 4 else show_function(v, name, now + 1))
            continue
        if any(p["chain"] == name for p in proposals.waiting()):
            await accept_waiting(v, context, {name})
            continue
        ask = harness.view(name, nodes)["confirm"]
        if not ask:
            v.say(T("waits_for_result", function=harness.title(now)))
            continue
        if bad := [b for b in harness.faults(name, nodes, now) if b.seen and b.row != "counts"]:
            v.say(" ".join(bad))
            continue
        r = await context.choice_prompt(T(f"confirm_{ask}"), [PromptItem("no", "No"), PromptItem("yes", "Yes")], "no", timeout=600)
        if said_yes(r):
            harness.confirm(name, nodes)
            v.say(T(f"confirmed_{ask}"))


@register_transform(display_name="Check This Chain", transform_set=CHECK, input_constraint=ELEMENTS, description=T("check_chain_help"))
async def check_this_chain(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(graph, context)
    for name in dict.fromkeys(n.chain for n in v.selected):
        nodes = compared(v, context, name)
        if nodes is None:
            continue
        now = max(harness.part(n) for n in nodes)
        bad = [b for b in (harness.faults(name, nodes, now) if harness.state(name) else harness.check_chain(nodes, now)) if b.seen]
        for b in bad:
            v.say(b)
        for i, rows in enumerate(harness.successes(name, nodes, now) if harness.state(name) else []):
            if rows:
                met, open_ = sum(r["ok"] is True for r in rows), sum(r["ok"] is None for r in rows)
                v.say(T("conditions_met", function=harness.title(i), met=met, all=len(rows)) + (" " + T("conditions_open", count=open_) if open_ else ""))
        a = harness.anchor(nodes)
        v.say(f"{name or 'Chain'}: checked up to {harness.title(now)}. " + (f"{len(bad)} rule(s) not met." if bad else "Each rule is met.") + (f" Anchor: {a[0]}, ordinal {a[1]}." if a else ""))

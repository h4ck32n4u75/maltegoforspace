"""The copilot in Maltego: the machine Connect, the live link, and the actions of the menu."""
from __future__ import annotations

import re
from html import escape
from types import SimpleNamespace

from maltego.model.entity.constants import OverlayPositions, OverlayTypes
from maltego.model.prompt import CheckboxControl, PromptItem
from maltego.server import MaltegoContext, MaltegoEntity, MaltegoGraph, MaltegoMachine, register_machine, register_transform

from . import chain as ch, copilot, entities, harness, live, proposals, settings, taxonomy as tx, transforms as tf
from .constraints import any_of
from .live import Data
from .misp_actions import ANY, asking, chosen, said_yes
from .texts import COPILOT_NAME, T
from .transforms import ELEMENTS, View, helper, props

GROUP = f"Space 5: {COPILOT_NAME}"
QUIET = SimpleNamespace(log=SimpleNamespace(inform=lambda t: None))


def graph_id(context: MaltegoContext) -> str:
    x = context.transform_run_execution_context
    return (x.graph_id if x else "") or ""


# --- the live link ----------------------------------------------------------

@register_transform(display_name=f"{COPILOT_NAME} Live Link", transform_set=GROUP, input_constraint=ANY, description=T("link_help"))
async def copilot_link(graph: MaltegoGraph, context: MaltegoContext) -> None:
    g = live.update(graph_id(context) or "graph", graph)
    for number, o in live.take(g):
        try:
            g.done[number] = put(View(graph, QUIET), o)
        except Exception as e:      # one bad offer must not stop the link
            g.done[number] = f"{T('not_possible')} ({type(e).__name__})."


def put(v: View, o: dict) -> str:
    """Adds an accepted offer to the graph. Gives a text for the user."""
    if o["kind"] == "function":
        return show_function(v, o["chain"], o["to"])
    if o["kind"] == "elements":
        by = next((p["by"] for p in proposals.waiting() if p["id"] == o["proposal"]), COPILOT_NAME)
        take = [proposals.node(e, o["chain"]) for e in o["elements"]]
        add_elements(v, o["chain"], take, by)
        proposals.close(o["proposal"], [])
        return T("added", names=", ".join(n.short_name for n in take))
    if o["kind"] == "answer":
        e = answer_entity(o)
        v.graph.add_entity(e)
        named = [x for (_, key), x in v.on.items() if re.search(re.escape(key) + r"(?!\d)", o["text"]) or key in o.get("about", [])]
        for x in named[:23]:
            v.link(e, x, "about", False)
        return T("answer_added")
    n = v.pool[o["chain"]][o["element"]]
    if o["what"] == "sources":
        rows = n.sources or v.chains[n.chain].sources
        for s in rows:
            v.link(v.show(n), v.graph.add_entity(helper("Source", s.get("title") or s.get("url"), **{k: s.get(k) for k in ("url", "publisher", "date", "tlp")})), "source", False)
        return T("shown", count=len(rows))
    make = tf.rule_entity if o["what"] == "rule" else tf.playbook_entity
    count = 0
    for d in tf.detections(v, n):
        if data := getattr(d, o["what"]):
            v.link(v.show(d), v.graph.add_entity(make(d, data)), {"rule": "detection rule"}.get(o["what"], o["what"]), False)
            for r in v.refs(d):
                v.relate(d, r)
            count += 1
    return T("shown", count=count)


def add_elements(v: View, chain: str, take: list[ch.Node], by: str) -> None:
    pool = v.pool.setdefault(chain, {})
    for n in take:
        pool[n.key] = n
    for n in take:
        e = v.show(n)
        e.set_property("origin", f"Proposed by {by}. Accepted by you on {proposals.now()}.", display_name="Origin")
        for r in v.refs(n):
            v.relate(n, r)
    if chain in v.known:
        c = v.chains[chain]
        have = {n.key for n in c.nodes}
        ch.remember(ch.Chain(c.name, c.nodes + [n for n in take if n.key not in have], c.tlp, c.sources, c.title, c.notes))
    elif harness.state(chain):          # a new incident: from now on this computer knows it
        ch.remember(ch.Chain(chain, list(pool.values())))
    if harness.state(chain):
        colour(v, chain)


BRIGHT, QUIET_COLOUR = "#00B8D4", "#B0BEC5"


def colour(v: View, chain: str) -> None:
    """The present function has a bright dot, each completed one a quiet dot."""
    on = {k: e for (c, k), e in v.on.items() if c == chain}
    nodes = [v.pool[chain][k] for k in on]
    if len(on) >= live.MOST:            # Maltego gave only a part of the elements
        nodes = [*harness.known(chain), *nodes]
    now = harness.present(chain, nodes)
    for k, e in on.items():
        i = harness.part(v.pool[chain][k])
        if props(e).get("function") != (want := harness.title(i)) or props(e).get("function_colour") != (BRIGHT if i == now else QUIET_COLOUR):
            e.set_property("function", want, display_name="Function")
            e.set_property("function_colour", BRIGHT if i == now else QUIET_COLOUR, display_name="Function colour")
            e.add_overlay(OverlayTypes.COLOUR, OverlayPositions.SOUTH_WEST, "function_colour")


def show_function(v: View, chain: str, to: int) -> str:
    """Shows an incident of the record up to one function. Elements of later functions leave the graph. They stay in the record."""
    c = ch.find(chain)
    if not c:
        raise ValueError(T("offer_gone"))
    pool = v.pool.setdefault(chain, {})
    for n in c.nodes:
        pool.setdefault(n.key, n)
    v.chains[chain] = c
    v.known.add(chain)
    late = {n.key for n in c.nodes if harness.part(n) > to}
    for e in list(v.graph.entities):
        p = props(e)
        if (p.get("chain") == chain and p.get(next((x.main_property for x in tx.elements().values() if x.type_id == e.TYPE_NAME), ""), "") in late) or (
                e.TYPE_NAME in ("meteorstorm.DetectionRule", "meteorstorm.Playbook") and (p.get("detects") or p.get("responds_to")) in late):
            v.graph.delete_entity(e)
    v.on = {k: e for k, e in v.on.items() if k[0] != chain or k[1] not in late}
    for n in harness.upto(c, to):
        v.show(n)
        for r in v.refs(n):
            v.relate(n, r)
        if n.eten.tag == "DET" and not any(x.TYPE_NAME == "meteorstorm.DetectionRule" and props(x).get("detects") == n.key for x in v.graph.entities):
            for data, make, label in ((n.rule, tf.rule_entity, "detection rule"), (n.playbook, tf.playbook_entity, "playbook")):
                if data:
                    v.link(v.show(n), v.graph.add_entity(make(n, data)), label, False)
    harness.shown(chain, to)
    colour(v, chain)
    n = len(harness.upto(c, to))
    return harness.title(to) + "." + (" " + T("many_results", n=n, most=live.MOST) if n > live.MOST else "")


def answer_entity(o: dict) -> MaltegoEntity:
    q, text = o["question"], o["text"]
    e = helper("Answer", q if len(q) <= 60 else q[:57] + "...", answer=text, status="proposed", model=o["model"], tokens=o["tokens"], question=q, conversation=o["conversation"])
    e.add_display_label(f"Answer from {COPILOT_NAME}. Check it before you use it", escape(text).replace("\n", "<br>"))
    return e


@register_machine
class Connect(MaltegoMachine):
    """setLayout with the scope "local" closes the layout lock of this graph, so the entities stay in their place."""
    name = "meteorstorm.connect_copilot"
    code = f'''machine("meteorstorm.connect_copilot", displayName:"Connect {COPILOT_NAME}", author:"Ethically Hacking Space",
  description:"{T("connect_help")}") {{
    onTimer({live.EVERY}) {{
        setLayout("Block", scope:"local")
        incoming(moreThan:-1, scope:"global")
        run("paterva.v2.meteorstorm.copilot_link")
    }}
}}
'''


# --- the menu ---------------------------------------------------------------

@register_transform(display_name=f"Ask {COPILOT_NAME}", transform_set=GROUP, input_constraint=ANY, description=T("ask_help"))
async def ask_copilot(graph: MaltegoGraph, context: MaltegoContext) -> None:
    from . import copilot_page
    d = Data(graph)
    gid = graph_id(context)
    live.asked.update(graph=gid, names=[n for _, n in d.names.values()], ids=list(d.names), n=live.asked["n"] + 1)
    shown = copilot_page.open_window()
    g = live.GRAPHS.get(gid)
    context.log.inform(T("window_open") if shown else T("window_failed"))
    if not (g and g.connected):
        context.log.inform(T("connect_first"))


ANSWERS = any_of(["meteorstorm.Answer", "meteorstorm.ClaudeAnswer"])


@register_transform(display_name="Read Answer", transform_set=GROUP, input_constraint=ANSWERS, description=T("read_help"))
async def read_answer(graph: MaltegoGraph, context: MaltegoContext) -> None:
    from . import copilot_page
    p = props(next(iter(graph.entities)))
    shown = copilot_page.open_answer({"question": p.get("question", ""), "text": p.get("answer", ""), "model": p.get("model", ""), "tokens": p.get("tokens", ""), "sources": p.get("sources", "")})
    context.log.inform(T("window_open") if shown else T("window_failed"))


async def approve(context: MaltegoContext, d: Data, question: str) -> bool:
    """One window, and a second one for TLP:AMBER. TLP:RED always stops."""
    say = context.log.inform
    if d.mark == "RED":
        say(T("red_selection"))
        return False
    r = await context.choice_prompt(question, [PromptItem("no", "No"), PromptItem("yes", "Yes")], "no", timeout=600)
    if said_yes(r) and d.mark == "AMBER":
        r = await context.choice_prompt(asking(say, T("amber_question"), T("amber_meaning")), [PromptItem("no", "No. Stop"), PromptItem("yes", "Yes. I am allowed")], "no", timeout=600)
    if not said_yes(r):
        say(T("nothing_given"))
        return False
    return True


@register_transform(display_name="Share Graph with MCP Client", transform_set=GROUP, input_constraint=ANY, interactive=True, description=T("share_help"))
async def share_graph(graph: MaltegoGraph, context: MaltegoContext) -> None:
    d = Data(graph)
    lines: list[str] = []
    d.tell(lines.append)
    if await approve(context, d, asking(context.log.inform, T("share_question", count=d.count), *lines, T("share_what"))):
        proposals.share(d.chains, d.others, d.mark == "AMBER")
        context.log.inform(T("share_done", count=d.count))


@register_transform(display_name="Accept Proposed Elements", transform_set=GROUP, input_constraint=ELEMENTS, interactive=True, description=T("accept_help"))
async def accept_proposed(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(graph, context)
    await accept_waiting(v, context, {n.chain for n in v.selected})


async def accept_waiting(v: View, context: MaltegoContext, names: set[str]) -> None:
    waiting = proposals.waiting()
    mine = [p for p in waiting if p["chain"] in names]
    if not mine:
        v.say("No proposal waits for this chain." + (" Proposals wait for: " + ", ".join(sorted({p["chain"] for p in waiting})) + "." if waiting else ""))
        return
    for p in mine:
        new = [proposals.node(e, p["chain"]) for e in p["elements"]]
        lines = [f"Proposal {p['id']} for '{p['chain']}', {p['date']}, by {p['by']}. Reason: {p['reason']}"]
        for n in new:
            lines.append(f"{n.key}  {n.short_name}: {n.description or 'no description'}" + (f" Source: {n.source}." if n.source else " No source is given.")
                  + f" {'Targets' if n.eten.layer == 'AN' else 'Parent'}: {', '.join(n.refs)}.")
        # No box is on: the user must choose each element.
        a = await context.multi_choice_prompt(asking(v.say, f"Accept which of these {len(new)} proposed elements?", *lines), [CheckboxControl(
            control_id="elements", label="Elements",
            options=[PromptItem(n.key, f"{n.eten.layer}-{n.eten.tag}  {n.short_name}") for n in new], default_option_ids=[])], timeout=600)
        if a.reason != "COMPLETED":
            v.say("Stopped. The proposal still waits.")
            continue
        keys = chosen(a, "elements")
        take = [n for n in new if n.key in keys]
        if not take:
            r = await context.choice_prompt("You accepted no element. Delete this proposal?",
                                            [PromptItem("no", "No. Keep it"), PromptItem("yes", "Yes. Delete it")], "no", timeout=300)
            if said_yes(r):
                proposals.close(p["id"], [])
            v.say("The proposal was deleted." if said_yes(r) else "The proposal still waits.")
            continue
        if faults := proposals.together(list(v.pool.get(p["chain"], {}).values()), take):
            v.say("Not accepted: " + " ".join(faults))
            continue
        add_elements(v, p["chain"], take, f"{p['by']} on {p['date']}")
        proposals.close(p["id"], [e for e in p["elements"] if str(tx.Eten.parse(e["name"])) not in keys])
        v.say(f"Accepted: {len(take)} element(s). Left: {len(new) - len(take)}. Run Check This Graph after it.")

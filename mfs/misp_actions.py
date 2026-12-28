"""The MISP actions in the right-click menu. Text from MISP is only shown. It never starts an action."""
from __future__ import annotations

import asyncio
import os
from pathlib import Path

from maltego.model.entity import MaltegoEntity as Base, MaltegoEntityMeta
from maltego.model.prompt import CheckboxControl, InputPromptItem, InputTypes, PromptItem, RadioControl
from maltego.server import (MaltegoContext, MaltegoEntity, MaltegoEntityConfig, MaltegoEntityProperty, MaltegoGraph, MaltegoMachine, register_machine,
                            register_transform)

from . import chain as ch, entities, harness, misp, settings, taxonomy as tx
from .constraints import any_of
from .transforms import ELEMENTS, View, helper, open_file, props

GROUP = "Space 4: MISP"
LIMIT = 24          # the most results that Maltego shows for one action in the normal plan
# The types of Maltego itself, and the field that holds the value.
BUILT_IN = {"maltego.Phrase": "text", "maltego.IPv4Address": "ipv4-address", "maltego.IPv6Address": "ipv6-address", "maltego.Domain": "fqdn",
            "maltego.DNSName": "fqdn", "maltego.URL": "short-title", "maltego.Hash": "properties.hash", "maltego.EmailAddress": "email"}
FROM_MISP = {"ip-src": "maltego.IPv4Address", "ip-dst": "maltego.IPv4Address", "domain": "maltego.Domain", "hostname": "maltego.DNSName",
             "url": "maltego.URL", "link": "maltego.URL", "md5": "maltego.Hash", "sha1": "maltego.Hash", "sha256": "maltego.Hash",
             "email-src": "maltego.EmailAddress", "email-dst": "maltego.EmailAddress", "email": "maltego.EmailAddress"}
ANY = any_of([*entities.specs(), *BUILT_IN])
EVENT = any_of(["meteorstorm.MISPEvent"])
_classes = {t: MaltegoEntityMeta(t.replace(".", "_"), (Base,), {
    "TYPE_NAME": t, "__module__": __name__, "__annotations__": {"main": str}, "Config": MaltegoEntityConfig(value_property=f, display_property=f),
    "main": MaltegoEntityProperty(name=f, display_name=f)}) for t, f in BUILT_IN.items()}


def built_in(type_id: str, value: str) -> MaltegoEntity:
    e = _classes[type_id](value)
    if type_id == "maltego.URL":
        e.set_property("url", value, display_name="URL")
    return e


def value_of(e: MaltegoEntity) -> str:
    p = props(e)
    if e.TYPE_NAME == "meteorstorm.Satellite" and p.get("id"):
        return p["id"].strip()              # the NORAD number is exact, a name is not
    return str(p.get("url") or e.value or "").strip() if e.TYPE_NAME == "maltego.URL" else str(e.value or "").strip()


def whole(v: View, name: str) -> list[ch.Node]:
    """The selected elements of one chain. At the limit of Maltego perhaps not all came, so the rest comes from the chain on this computer."""
    mine = [n for n in v.selected if n.chain == name]
    if len(v.selected) >= LIMIT and len(v.pool[name]) > len(mine):
        v.say(f"Maltego gives an action {LIMIT} elements at most. The other elements of '{name}' come from the chain that this computer knows.")
        return list(v.pool[name].values())
    return mine


def reasons(f):
    """Shows the reason in the output window and stops."""
    import functools

    @functools.wraps(f)
    async def run(graph: MaltegoGraph, context: MaltegoContext) -> None:
        try:
            await f(graph, context)
        except misp.MispError as e:
            context.log.inform(str(e))
    return run


def record(r: misp.Record) -> MaltegoEntity:
    url = settings.read().get("misp", {}).get("url", "")
    return helper("MISPEvent", r.title or "(no title)", event_id=r.number, uuid=r.uuid, server=url, date=r.date, organisation=r.organisation, tlp=r.tlp,
                  published=r.published, kind=r.kind)


async def ask(context: MaltegoContext, message: str, items: list[InputPromptItem]) -> dict | None:
    r = await context.input_prompt(message, items, timeout=300)
    if r.reason != "COMPLETED":
        context.log.inform("Stopped. Nothing was done.")
        return None
    return {k: ("" if v is None else str(v)).strip() for k, v in (r.result or {}).items()}


def asking(say, question: str, *lines: str) -> str:
    """The question with all that the user must know before the answer. An open window covers the Output window and stops its scroll bar,
    so the lines are in the window itself. They are also in the Output window, to read them later."""
    for line in lines:
        say(line)
    return "\n\n".join((question, *lines))


def said_yes(answer) -> bool:
    """Maltego gives the chosen button as a name in the result. All other answers, also no answer, are a no."""
    r = answer.result or {}
    return answer.reason == "COMPLETED" and "yes" in r and "no" not in r and r["yes"] not in (False, "false")


def chosen(answer, name: str) -> list[str]:
    """The boxes that the user left on. Maltego gives them as names in the result."""
    v = (answer.result or {}).get(name) or {}
    return [str(k) for k in v if not isinstance(v, dict) or v[k] not in (False, "false")]


@register_transform(display_name="Connect to MISP", transform_set=GROUP, input_constraint=ANY, interactive=True,
                    description="Sets the MISP address, tests the connection and shows the rights of your key.")
@reasons
async def misp_connect(graph: MaltegoGraph, context: MaltegoContext) -> None:
    old = settings.read().get("misp") or {}
    a = await ask(context, "Type the address only. Never type a key here.",
                  [InputPromptItem("url", InputTypes.str, old.get("url", "https://localhost"), "MISP address")])
    if a is None:
        return
    url = misp.address(a["url"])
    pin, trusted = await asyncio.to_thread(misp.certificate_of, url)
    if not trusted and pin != old.get("fingerprint"):
        shown = ":".join(pin[i:i + 2] for i in range(0, 64, 2)).upper()
        r = await context.choice_prompt(asking(context.log.inform, "New certificate. Is its fingerprint correct?", f"Certificate of {url}, SHA-256: {shown}",
                                               "Compare it with the fingerprint from the person who manages MISP."),
                                        [PromptItem("no", "No. Do not connect"), PromptItem("yes", "Yes. Trust it")], "no", timeout=300)
        if not said_yes(r):
            context.log.inform("Not connected. The certificate was not trusted.")
            return
    settings.write("misp", url=url, fingerprint="" if trusted else pin)
    i = await asyncio.to_thread(misp.server_info)
    context.log.inform(f"Connected to MISP {i['version']} at {i['url']}. Organisation: {i['organisation']}. Role of the key: {i['role']}.")
    context.log.inform("This key can only read. That is correct." if not i["add"] else
                       "Advice: this key can also add events. For the key misp-read, use a key with the role Read Only.")


@register_transform(display_name="Search MISP", transform_set=GROUP, input_constraint=ANY, interactive=True,
                    description="Finds events and incidents by words and dates.")
@reasons
async def misp_search(graph: MaltegoGraph, context: MaltegoContext) -> None:
    a = await ask(context, "Type words, dates, or both.",
                  [InputPromptItem("words", InputTypes.str, "", "Words"), InputPromptItem("kind", InputTypes.str, "all", "Type: all, event or incident"),
                   InputPromptItem("since", InputTypes.str, "", "From date (2026-12-01)"), InputPromptItem("until", InputTypes.str, "", "To date (2026-12-31)")])
    if a is None:
        return
    kind = (a.get("kind") or "all").lower().rstrip("s")
    if kind not in ("all", "event", "incident"):
        raise misp.MispError("The type must be all, event or incident.")
    rows = await asyncio.to_thread(misp.search, a.get("words", ""), kind, a.get("since", ""), a.get("until", ""))
    for r in rows:
        graph.add_entity(record(r))
    n = sum(r.kind == "incident" for r in rows)
    context.log.inform(f"{len(rows)} result(s): {n} incident(s) and {len(rows) - n} event(s)." + (" There can be more. Use more words." if len(rows) == 20 else "")
                       + ("" if rows else " Try fewer words."))


def _event_number(e: MaltegoEntity) -> tuple[str, str, str]:
    p = props(e)
    return p.get("kind", ""), p.get("event_id", "").strip(), p.get("uuid", "").strip()


@register_transform(display_name="Open Event", transform_set=GROUP, input_constraint=EVENT,
                    description="Shows the attributes, objects, tags and galaxy records of this event.")
@reasons
async def misp_open_event(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(MaltegoGraph(), context)
    v.graph = graph
    for src in list(graph.entities):
        kind, number, uuid = _event_number(src)
        if kind == "incident":
            context.log.inform(f"{src.value}: this is an incident. Use Open Incident Chain.")
            continue
        if not (uuid or number):
            context.log.inform("This entity has no event number. Run Search MISP first, then use an event from the result.")
            continue
        e = await asyncio.to_thread(misp.event, uuid or number)
        nodes = misp.elements_in(e)
        rows: list[tuple[MaltegoEntity, str]] = []
        for g in e.get("Galaxy") or []:
            for c in g["GalaxyCluster"]:
                rows.append((record(misp._incident_record(c)), "incident") if c["type"] == "scor-incidents" else
                            (built_in("maltego.Phrase", f"{g['name']}: {c['value']}"), "galaxy"))
        for a in e.get("Attribute") or []:
            rows.append((attribute(a), a["type"]))
        for o in e.get("Object") or []:
            if o["name"] != misp.OBJECT:
                rows += [(attribute(a), f"{o['name']}: {a['object_relation']}") for a in o["Attribute"]]
        for t in e.get("Tag") or []:
            if not t["name"].startswith("misp-galaxy:"):
                rows.append((built_in("maltego.Phrase", t["name"]), "tag"))
        for name in dict.fromkeys(n.chain for n in nodes):
            mine = [n for n in nodes if n.chain == name]
            v.pool[name] = {n.key: n for n in mine}
            if ch.find(name) is None:          # a draft can hold a part of a chain, so it never replaces a known chain
                ch.remember(ch.Chain(name, mine))
            for n in mine:
                v.show(n)
                if n.eten.layer == "PCE":
                    v.link(src, v.show(n), "chain", False)
                for r in v.refs(n):
                    v.relate(n, r)
        room = max(0, LIMIT - len(nodes))
        for x, label in rows[:room]:
            v.link(src, graph.add_entity(x), label, False)
        context.log.inform(f"Event {e['id']}: {len(nodes)} METEORSTORM element(s) and {len(rows)} other value(s)."
                           + (f" Maltego shows {LIMIT} results at most. {len(rows) - room} value(s) are not shown." if len(rows) > room else ""))


def attribute(a: dict) -> MaltegoEntity:
    value, t = str(a["value"]), FROM_MISP.get(a["type"], "maltego.Phrase")
    if t == "maltego.IPv4Address" and ":" in value:
        t = "maltego.IPv6Address"
    x = built_in(t, value if t != "maltego.Phrase" or len(value) <= 200 else value[:197] + "...")
    x.set_property("misp_type", a["type"], display_name="MISP type")
    if a.get("comment"):
        x.set_property("misp_comment", a["comment"], display_name="MISP comment")
    return x


def tell(v, e: dict) -> None:
    """Where an event is, who can see it now, and what comes next. The same words after each step."""
    state, who, then = misp.sharing(e)
    mark = misp._tlp([t["name"] for t in e.get("Tag") or []])
    v(f"STATE     {state}. Event {e['id']} in {settings.read().get('misp', {}).get('url', '')}.")
    v(f"WHO       {who}")
    v(f"MARK      {'TLP:' + mark if mark else 'no TLP mark'}: a rule for people. Distribution '{misp.LEVELS.get(str(e.get('distribution')), '?')}': the setting that decides who gets the event.")
    if w := misp.mark_against_distribution(mark, e):
        v(f"WARNING   {w}")
    if n := misp.closed_parts(e):
        v(f"WARNING   {n} element(s) have their own setting 'Your organisation only'. Other organisations get the event without them. Set them to 'Inherit event' in MISP.")
    v(f"NEXT      {then}")


@register_transform(display_name="Open Incident Chain", transform_set=GROUP, input_constraint=EVENT,
                    description="Draws the full METEORSTORM chain of this incident or event, with the rule and the playbook. Opens it in a new tab.")
@reasons
async def misp_open_chain(graph: MaltegoGraph, context: MaltegoContext) -> None:
    for src in list(graph.entities):
        kind, number, uuid = _event_number(src)
        if not (uuid or number):
            context.log.inform("This entity has no event number. Run Search MISP first, then use an event from the result.")
            continue
        if kind != "incident":
            e = await asyncio.to_thread(misp.event, uuid or number)
            nodes = misp.elements_in(e)
            if not nodes:
                context.log.inform(f"{src.value}: this event has no METEORSTORM chain. Use Open Event to see its values.")
            for name in dict.fromkeys(n.chain for n in nodes):
                c = ch.Chain(name, [n for n in nodes if n.chain == name], misp._tlp([t["name"] for t in e.get("Tag") or []]))
                if ch.find(name) is None:          # the copy of the user is never replaced
                    ch.remember(c)
                else:
                    context.log.inform(f"This computer has a chain '{name}' already. It was not replaced. The new tab shows the elements of MISP. Compare with MISP shows the differences.")
                context.log.inform(f"Chain '{name}' from event {e['id']} of {(e.get('Orgc') or {}).get('name', '')}: {len(c.nodes)} elements.")
                context.log.inform(open_file(c))
            continue
        c = await asyncio.to_thread(misp.incident_chain, uuid)
        ch.remember(c)
        det = [n for n in c.nodes if n.rule]
        context.log.inform(f"Chain '{c.name}': {len(c.nodes)} elements, {len(det)} detection rule(s), {sum(bool(n.playbook) for n in det)} playbook(s).")
        context.log.inform(open_file(c))
        context.log.inform("To see the rule and the playbook: right-click the detection signature, then Show Detection Rule or Show Playbook.")


@register_transform(display_name="Find This in MISP", transform_set=GROUP, input_constraint=ANY,
                    description="Finds events that hold the same value or the same METEORSTORM tag.")
@reasons
async def misp_find(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(MaltegoGraph(), context)
    v.graph = graph
    for e in list(graph.entities):
        n, _ = ch.from_properties(e.TYPE_NAME, props(e))
        value = n.key if n else value_of(e)
        rows = [(r, "same value") for r in await asyncio.to_thread(misp.find_value, value)]
        if n:
            known = {r.uuid for r, _ in rows}
            rows += [(r, "same tag") for r in await asyncio.to_thread(misp.find_tag, misp.tag_of(n.eten)) if r.uuid not in known]
        for r, why in rows[:LIMIT]:
            v.link(e, graph.add_entity(record(r)), why, False)
        same = sum(w == "same value" for _, w in rows)
        context.log.inform(f"'{(n.short_name if n else value)[:80]}': {same} event(s) with the same value" + (f", {len(rows) - same} with the same tag." if n else "."))


@register_transform(display_name="Compare with MISP", transform_set=GROUP, input_constraint=ELEMENTS,
                    description="Select all elements first (Ctrl+A). Shows which elements are the same, missing or different in MISP.")
@reasons
async def misp_compare(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(graph, context)
    for name in dict.fromkeys(n.chain for n in v.selected):
        mine = whole(v, name)
        if len(mine) == 1 and name in v.known:
            mine = list(v.pool[name].values())
        if not name:
            v.say("The field Chain is empty. Fill it in, so that MISP can find the same chain.")
            continue
        theirs, where, event = await asyncio.to_thread(misp.stored_chain, name)
        if theirs is None:
            v.say(f"Chain '{name}' is not in MISP. All {len(mine)} elements are missing there.")
            continue
        d = misp.compare(mine, theirs.nodes)
        for n, fields in d["different"]:
            v.say(f"DIFFERENT  {n.short_name} ({n.key}): {', '.join(fields)}")
        for n in d["only_here"]:
            v.say(f"ONLY HERE  {n.short_name} ({n.key}) is missing in MISP.")
        for n in d["only_misp"]:
            v.say(f"ONLY MISP  {n.short_name} ({n.key}) is missing in your graph.")
        state = {n.key: "Different" for n, _ in d["different"]} | {n.key: "Only here" for n in d["only_here"]} | {k: "Same" for k in d["same"]}
        for (c, k), e in v.on.items():
            if c == name and k in state:
                e.set_property("misp_state", state[k], display_name="Compared with MISP")
        v.say(f"Chain '{name}' and {where}: {len(d['same'])} same, {len(d['different'])} different, {len(d['only_here'])} only here, {len(d['only_misp'])} only in MISP.")
        if event:
            tell(v.say, event)


def preview(name: str, nodes: list[ch.Node], tlp: str) -> str:
    """Writes the full text of the draft to a file that only the user can read. Nothing leaves the computer."""
    out = Path(os.environ.get("MFS_GRAPHS", "~/Maltego for Space")).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    f = out / f"draft for misp, {ch._slug(name)}.txt"
    text = misp.full_text(misp.draft_event(name, nodes, tlp if tlp in misp.TLP else "amber", "", harness.about(name, nodes)))
    f.unlink(missing_ok=True)
    with os.fdopen(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as h:
        h.write("This is the text of the draft. Nothing was sent yet. Your choice of the TLP mark and of the elements in the window comes after this file.\n\n" + text)
    return str(f)


@register_transform(display_name="Send Draft to MISP", transform_set=GROUP, input_constraint=ELEMENTS, interactive=True,
                    description="Select all elements first (Ctrl+A). Shows the full list, then adds one event that is not published.")
@reasons
async def misp_send(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(graph, context)
    names = list(dict.fromkeys(n.chain for n in v.selected))
    if v.bad or not v.selected:
        raise misp.MispError("Correct the faults first. Run Check This Graph.")
    if len(names) != 1 or not names[0]:
        raise misp.MispError("Send one chain at a time. Select the elements of one chain only, and fill in the field Chain.")
    every = whole(v, names[0])
    if faults := [f for f in ch.check(every, coverage=False) if f.fault]:
        for f in faults[:10]:
            v.say(f"FAULT  {f.key}: {f.text}")
        raise misp.MispError("Nothing was sent. Correct the faults first.")
    url = (settings.read().get("misp") or {}).get("url")
    if not url:
        raise misp.MispError("MISP is not connected. Run the action Connect to MISP first.")
    known = v.chains[names[0]].tlp.lower().removeprefix("tlp:").strip() if names[0] in v.chains else ""
    whole_text = await asyncio.to_thread(preview, names[0], every, known)
    lines = [
        f"WHAT      One event, 'Chain from Maltego: {names[0]}': {len(every)} elements, {sum(bool(n.rule) for n in every)} rule(s), {sum(bool(n.playbook) for n in every)} playbook(s), the sources, and the record of the work.",
        f"READ IT   Everything that will be sent is in this file: {whole_text}",
        f"WHERE     {url}",
        "WHO       After Send, only your organisation and the administrators of this MISP can see it. It is a draft. It is not shared.",
        f"CHECKED   No faults. {harness.signature(names[0], every)}",
        "NEXT      Choose the TLP mark. Clear the box of an element to leave it out. Click OK to send, or Close to stop."]
    records = [x for x in (harness.state(names[0]) or {}).get("known") or [] if x.get("tag")]
    rows = sorted(every, key=lambda n: (list(tx.LAYERS).index(n.eten.layer), n.eten.tag, n.short_name))
    a = await context.multi_choice_prompt(
        asking(v.say, f"Send {len(every)} elements to {url}?", *lines),
        [RadioControl(control_id="tlp", label="TLP mark", options=[PromptItem(t, f"TLP:{t.upper()}") for t in misp.TLP],
                      default_option_id=known if known in misp.TLP else "amber"),
         CheckboxControl(control_id="elements", label="Elements", options=[PromptItem(n.key, f"{n.eten.layer}-{n.eten.tag}  {n.short_name}") for n in rows],
                         default_option_ids=[n.key for n in rows])]
        + ([RadioControl(control_id="record", label="Relation to a record in MISP", default_option_id="none",
                         options=[PromptItem("none", "None"), *(PromptItem(str(i), x["title"]) for i, x in enumerate(records))])] if records else []), timeout=600)
    keys = chosen(a, "elements")
    if a.reason != "COMPLETED" or not keys:
        v.say("Stopped. Nothing was sent.")
        return
    nodes = [n for n in every if n.key in keys]
    lost = sorted({r for n in nodes for r in n.refs} - set(keys))
    await asyncio.to_thread(misp.check_taxonomy)
    pick = (chosen(a, "record") or ["none"])[0]
    mark = (chosen(a, "tlp") or ["amber"])[0]
    e = misp.draft_event(names[0], nodes, mark, records[int(pick)]["tag"] if pick.isdigit() and int(pick) < len(records) else "",
                         harness.about(names[0], nodes))
    r = await asyncio.to_thread(misp.send, e)
    if r["published"] or r["distribution"] != "0":
        v.say("WARNING: MISP changed the event. Look at it in MISP now: it is published or other organisations can see it.")
    v.say(f"MISP has the draft as event {r['number']}: {r['objects']} elements, {r['references']} links, "
          f"{'published' if r['published'] else 'not published'}.")
    tell(v.say, r["event"])
    if lost:
        v.say(f"These parents or targets were not sent: {', '.join(lost)}.")


@register_machine
class BuildChainFromIncident(MaltegoMachine):
    name = "meteorstorm.build_chain"
    code = '''machine("meteorstorm.build_chain", displayName:"Build Chain from Incident", author:"Ethically Hacking Space",
  description:"Run it from an element of the graph. It searches MISP and opens the full chain of the incident that you choose.") {
    start {
        run("paterva.v2.meteorstorm.misp_search")
        type("meteorstorm.MISPEvent")
        userFilter(title:"Choose one incident", heading:"Incidents in MISP", description:"Select the incident to open, then click Next.", proceedButtonText:"Next>", selectEntities:false)
        run("paterva.v2.meteorstorm.misp_open_chain")
    }
}
'''

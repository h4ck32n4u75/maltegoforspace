"""The actions in the right-click menu of Maltego: navigate, check, response and space.

Each action takes the elements that the user selected. If it has no result, it gives the reason
in the output window of Maltego.
"""
from __future__ import annotations

import datetime as dt

from maltego.model.link import MaltegoLink
from maltego.model.types import LinkStyle, LinkThickness
from maltego.model.entity.constants import OverlayPositions, OverlayTypes
from maltego.server import MaltegoContext, MaltegoEntity, MaltegoGraph, MaltegoMachine, register_machine, register_transform

from . import chain as ch, entities, graphfile, taxonomy as tx
from .constraints import any_of

NAVIGATE, CHECK, RESPONSE, SPACE = ("Space 1: Navigate", "Space 2: Check", "Space 3: Response", "Space 6: Satellite")
ELEMENTS = any_of(e.type_id for e in tx.elements().values())
STRUCTURE = any_of(e.type_id for e in tx.elements().values() if e.layer != "AN")
ANALYTIC = any_of(e.type_id for e in tx.elements().values() if e.layer == "AN")


# --- between the graph and the chain ---------------------------------------

def props(e: MaltegoEntity) -> dict[str, str]:
    return {k: "" if p.value is None else str(p.value) for k, p in e.get_properties().items()}


def name_of(e: MaltegoEntity) -> str:
    p = props(e)
    return f"{p.get('chain', '')}|{e.value}"


def entity_of(n: ch.Node) -> MaltegoEntity:
    """The entity for a known element, with all its fields."""
    s = entities.specs()[n.eten.element.type_id]
    e = entities.classes()[s.type_id](n.key)
    for name, value in graphfile.values(n).items():
        if value and name != s.value.name and e.has_property(name):
            e.set_property(name, value)
    return e


class View:
    """The selected elements, together with the full chains that this computer knows."""

    def __init__(self, graph: MaltegoGraph, context: MaltegoContext):
        self.graph, self.say = graph, context.log.inform
        self.on: dict[tuple[str, str], MaltegoEntity] = {}
        self.selected: list[ch.Node] = []
        self.bad: list[tuple[MaltegoEntity, str]] = []
        self.drawn = {(l.source_id, l.target_id) for l in graph.links}
        library = ch.library()
        for e in list(graph.entities):
            n, why = ch.from_properties(e.TYPE_NAME, props(e))
            if n is None:
                self.bad.append((e, why))
                self.say(why + ".")
            else:
                self.on.setdefault((n.chain, n.key), e)
                self.selected.append(n)
        self.pool: dict[str, dict[str, ch.Node]] = {}
        for n in self.selected:
            c = self.pool.setdefault(n.chain, {k.key: k for k in library[n.chain].nodes} if n.chain in library else {})
            c[n.key] = self._join(n, c.get(n.key))
        self.selected = [self.pool[n.chain][n.key] for n in self.selected]
        self.known = {n.chain for n in self.selected if n.chain in library}
        self.chains = {k: library[k] for k in self.known}

    @staticmethod
    def _join(n: ch.Node, known: ch.Node | None) -> ch.Node:
        """The graph is right about the fields that the user can edit. The library adds the rule, playbook and sources."""
        if known:
            n.rule, n.playbook, n.sources = known.rule, known.playbook, known.sources
        return n

    def show(self, n: ch.Node) -> MaltegoEntity:
        e = self.on.get((n.chain, n.key))
        if e is None:
            e = self.on[n.chain, n.key] = self.graph.add_entity(entity_of(n))
        return e

    def link(self, a: MaltegoEntity, b: MaltegoEntity, label: str, show: bool) -> None:
        if (a.maltego_entity_id, b.maltego_entity_id) in self.drawn:
            return
        self.drawn.add((a.maltego_entity_id, b.maltego_entity_id))
        l = MaltegoLink(a.maltego_entity_id, b.maltego_entity_id, style=LinkStyle.DASHED if show else LinkStyle.NORMAL,
                        thickness=LinkThickness.THICKNESS_2 if show else LinkThickness.THICKNESS_1, label=label,
                        maltego_link_id=graphfile.link_id(name_of(a), name_of(b), label))
        self.graph._MaltegoGraph__add_link(l)   # add_link has no way to give the identity (kit 1.4.2)
        l.set_property("maltego.link.show-label", 1 if show else 2)
        l.color = graphfile.ANALYTIC_LINK if show else graphfile.STRUCTURE_LINK

    def relate(self, child: ch.Node, ref: str) -> None:
        """Draws one relation in the reading direction: parent to child, or analytic element to target."""
        there = self.pool[child.chain].get(ref)
        if there is None:
            there = ch.Node(tx.Eten.parse(ref), chain=child.chain)
            there.short_name = ch.label_of(there.eten)
            self.pool[child.chain][ref] = there
            self.say(f"{ref} is not in a chain that this computer knows. Only its name is shown.")
        a, b = self.show(child), self.show(there)
        if child.eten.layer == "AN":
            self.link(a, b, tx.TARGET_NAME[child.target_type or tx.TARGET_TYPE[child.eten.tag]], True)
        else:
            self.link(b, a, "contains", False)

    def refs(self, n: ch.Node) -> list[str]:
        good, bad = tx.parse_refs(",".join(n.refs))
        for b in bad:
            self.say(f"{n.short_name}: this reference is not correct: {b}.")
        return [str(g) for g in good]

    def users(self, n: ch.Node, analytic: bool) -> list[ch.Node]:
        return [u for u in self.pool[n.chain].values() if n.key in u.refs and (u.eten.layer == "AN") == analytic]

    def unknown(self, n: ch.Node) -> str:
        """Why the elements around this one are not known."""
        if n.chain in self.known:
            return ""
        if n.chain:
            return f" The chain '{n.chain}' is not on this computer. Select all elements (Ctrl+A) and run it again."
        return " The field Chain is empty, so only the selected elements are known. Select all elements (Ctrl+A) and run it again."


# --- navigate --------------------------------------------------------------

@register_transform(display_name="Show Parents", transform_set=NAVIGATE, input_constraint=ELEMENTS,
                    description="Shows the elements that this element belongs to, one layer up.")
async def show_parents(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(graph, context)
    for n in v.selected:
        if n.eten.layer == "AN":
            v.say(f"{n.short_name}: an analytic element has targets, not parents. Use Show Targets.")
        elif n.eten.layer == "PCE":
            v.say(f"{n.short_name}: an environment is the start of a chain. It has no parent.")
        elif not (refs := v.refs(n)):
            v.say(f"{n.short_name}: the field Parent is empty.")
        else:
            for r in refs:
                v.relate(n, r)
            v.say(f"{n.short_name}: {len(refs)} parent(s).")


@register_transform(display_name="Show Children", transform_set=NAVIGATE, input_constraint=STRUCTURE,
                    description="Shows the elements that belong to this element, one layer down.")
async def show_children(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(graph, context)
    for n in v.selected:
        found = v.users(n, analytic=False)
        for u in found:
            v.relate(u, n.key)
        if n.eten.layer == "AST":
            v.say(f"{n.short_name}: an asset is the last layer. It has no children.")
        else:
            v.say(f"{n.short_name}: " + (f"{len(found)} child element(s)." if found else "no child element." + v.unknown(n)))


@register_transform(display_name="Show Targets", transform_set=NAVIGATE, input_constraint=ANALYTIC,
                    description="Shows the elements that this threat, attack path, detection or resilience measure concerns.")
async def show_targets(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(graph, context)
    for n in v.selected:
        refs = v.refs(n)
        for r in refs:
            v.relate(n, r)
        v.say(f"{n.short_name}: " + (f"{len(refs)} target(s)." if refs else "the field Targets is empty."))


@register_transform(display_name="Show Analytics on This Element", transform_set=NAVIGATE, input_constraint=STRUCTURE,
                    description="Shows the threats, attack paths, detections and resilience measures that have this element as a target.")
async def show_analytics(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(graph, context)
    for n in v.selected:
        found = v.users(n, analytic=True)
        for u in found:
            v.relate(u, n.key)
        v.say(f"{n.short_name}: " + (f"{len(found)} analytic element(s)." if found else "no analytic element has it as a target." + v.unknown(n)))


@register_transform(display_name="Show Full Chain", transform_set=NAVIGATE, input_constraint=ELEMENTS,
                    description="Shows all elements and links of the chain of this element.")
async def show_full_chain(graph: MaltegoGraph, context: MaltegoContext, limit: int) -> None:
    v = View(graph, context)
    before = len(v.on)
    for name in dict.fromkeys(n.chain for n in v.selected):
        first = next(n for n in v.selected if n.chain == name)
        if name not in v.known:
            v.say(f"{first.short_name}: the full chain is not known." + v.unknown(first))
        for n in list(v.pool[name].values()):
            v.show(n)
            for r in v.refs(n):
                v.relate(n, r)
        v.say(f"Chain '{name or 'without a name'}': {len(v.pool[name])} elements.")
    if limit and len(v.on) - before > limit:      # Maltego cuts the rest off and does not say it
        v.say(f"Your Maltego plan shows at most {limit} results for each action. To see the other elements, click Select All and run Show Full Chain again.")


@register_transform(display_name="Open Chain in New Graph", transform_set=NAVIGATE, input_constraint=ELEMENTS,
                    description="Opens the full chain of this element in a new tab, with a clear layout from left to right.")
async def open_chain(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(graph, context)
    for name in dict.fromkeys(n.chain for n in v.selected):
        first = next(n for n in v.selected if n.chain == name)
        if name not in v.known:
            v.say(f"{first.short_name}: the full chain is not known." + v.unknown(first))
            continue
        v.say(open_file(v.chains[name]))


def open_file(c: ch.Chain) -> str:
    """Writes the chain as a new graph file and opens it. It never replaces a file."""
    from . import launcher
    try:
        path = graphfile.write_new(c)
    except ValueError as e:
        return f"The chain '{c.name}' has faults, so it was not opened: {e}"
    return f"{path} " + ("opens in a new tab." if launcher.open_graph(path) else "is ready. Open it with the folder icon Open.")


# --- check -----------------------------------------------------------------

COLOUR = {"Fault": "#D32F2F", "Advice": "#F9A825", "Good": "#2E7D32"}


def mark(e: MaltegoEntity, found: list[ch.Finding]) -> None:
    """A coloured dot: red is a fault, yellow is advice, green is good. The text is a property, not a note:
    Maltego adds a new note to the old one, so old faults stayed in the note after they were repaired."""
    result = "Fault" if any(f.fault for f in found) else "Advice" if found else "Good"
    e.set_property("check_result", result, display_name="Check result")
    e.set_property("check_text", " ".join(("Fault: " if f.fault else "Advice: ") + f.text for f in found) or "No remarks.", display_name="Check text")
    e.set_property("check_colour", COLOUR[result], display_name="Check colour")
    e.add_overlay(OverlayTypes.COLOUR, OverlayPositions.NORTH_WEST, "check_colour")


def report(v: View, whole: bool) -> None:
    faults = advice = absent = 0
    for e, why in v.bad:
        mark(e, [ch.Finding("", True, why + ".")])
        faults += 1
    for name in dict.fromkeys(n.chain for n in v.selected):
        mine = [n for n in v.selected if n.chain == name]
        nodes = mine if whole else [n for n in v.pool[name].values() if n not in mine] + mine
        found = ch.check(nodes, coverage=whole, whole=whole)
        absent += sum("is not in the chain" in f.text for f in found)
        for n in mine:
            here = [f for f in found if f.key == n.key]
            mark(v.on[name, n.key], here)
            for f in here:
                v.say(f"{'FAULT ' if f.fault else 'Advice'} {n.short_name} ({n.key}): {f.text}")
            faults += sum(f.fault for f in here)
            advice += sum(not f.fault for f in here)
        for f in found:
            if not f.key:
                v.say(f"{'FAULT ' if f.fault else 'Advice'} {name or 'Chain'}: {f.text}")
                faults, advice = faults + f.fault, advice + (not f.fault)
    if whole and absent:
        v.say(f"Some parents or targets are not in the {len(v.selected)} elements that you selected. If they are in the graph, select all (Ctrl+A) and run this check again.")
    v.say(f"Checked {len(v.selected) + len(v.bad)} elements: {faults} fault(s), {advice} advice. Red dot: fault. Yellow: advice. Green: good.")


@register_transform(display_name="Check This Element", transform_set=CHECK, input_constraint=ELEMENTS,
                    description="Checks the name, the parents and the targets of the selected element.")
async def check_element(graph: MaltegoGraph, context: MaltegoContext) -> None:
    report(View(graph, context), whole=False)


@register_transform(display_name="Check This Graph", transform_set=CHECK, input_constraint=ELEMENTS,
                    description="Select all elements first (Ctrl+A). Checks all of them, and what a full chain needs.")
async def check_graph(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(graph, context)
    a = {e.maltego_entity_id: k for k, e in v.on.items()}
    for l in graph.links:
        x, y = a.get(l.source_id), a.get(l.target_id)
        if x and y and x[0] != y[0]:
            v.say(f"FAULT  A link joins two chains: {x[1]} in '{x[0]}' and {y[1]} in '{y[0]}'. One root is one chain.")
    report(v, whole=True)
    if len(list(graph.entities)) >= 24:
        v.say("NOTE   Maltego gave 24 entities, its limit for one action. If the graph has more, some results above can be false.")


# --- response --------------------------------------------------------------

def helper(name: str, value: str, **fields) -> MaltegoEntity:
    e = entities.classes()[f"meteorstorm.{name}"](value)
    for k, t in fields.items():
        if t:
            e.set_property(k, t)
    return e


def detections(v: View, n: ch.Node) -> list[ch.Node]:
    """The element itself, or the detection signatures that cover the same target."""
    if n.eten.tag == "DET":
        return [n]
    goals = set(n.targets) if n.eten.layer == "AN" else {n.key}
    return [d for d in v.pool[n.chain].values() if d.eten.layer == "AN" and d.eten.tag == "DET" and goals & set(d.targets)]


def rule_entity(n: ch.Node, r: dict) -> MaltegoEntity:
    return helper("DetectionRule", r.get("name") or n.short_name, detects=n.key, format=r.get("format"), rule=r.get("text"), severity=r.get("severity"))


def playbook_entity(n: ch.Node, p: dict) -> MaltegoEntity:
    return helper("Playbook", p.get("name") or n.short_name, responds_to=n.key, steps=p.get("steps"), owner=p.get("owner"))


def respond(v: View, field: str, what: str, make) -> None:
    for n in v.selected:
        found = detections(v, n)
        if not found:
            v.say(f"{n.short_name}: no detection signature covers it." + v.unknown(n))
        for d in found:
            if not (data := getattr(d, field)):
                v.say(f"{d.short_name}: no {what} is recorded for this detection signature." + v.unknown(d))
                continue
            v.link(v.show(d), v.graph.add_entity(make(d, data)), what, False)
            v.say(f"{d.short_name}: {what} '{data.get('name', '')}'.")


@register_transform(display_name="Show Detection Rule", transform_set=RESPONSE, input_constraint=ELEMENTS,
                    description="Shows the rule that finds this threat in the logs.")
async def show_rule(graph: MaltegoGraph, context: MaltegoContext) -> None:
    respond(View(graph, context), "rule", "detection rule", rule_entity)


@register_transform(display_name="Show Playbook", transform_set=RESPONSE, input_constraint=ELEMENTS,
                    description="Shows the steps to do when the rule gives an alert.")
async def show_playbook(graph: MaltegoGraph, context: MaltegoContext) -> None:
    respond(View(graph, context), "playbook", "playbook", playbook_entity)


@register_transform(display_name="Show Sources", transform_set=RESPONSE, input_constraint=ELEMENTS,
                    description="Shows the documents that support this element, or its chain.")
async def show_sources(graph: MaltegoGraph, context: MaltegoContext) -> None:
    v = View(graph, context)
    for n in v.selected:
        own = n.sources
        rows = own or (v.chains[n.chain].sources if n.chain in v.chains else [])
        rows = list({(s.get("title"), s.get("url")): s for s in reversed(rows)}.values())[::-1]      # one source can support an element with more than one passage
        for s in rows:
            v.link(v.show(n), v.graph.add_entity(helper("Source", s.get("title") or s.get("url"), **{k: s.get(k) for k in ("url", "publisher", "date", "tlp")})),
                   "source", False)
        v.say(f"{n.short_name}: " + (f"{len(rows)} source(s)" + ("." if own else " of the full chain.") if rows else "no source is recorded." + v.unknown(n)))


# --- space -----------------------------------------------------------------

@register_transform(display_name="Lookup Satellite Passes", transform_set=SPACE, input_constraint=any_of(["meteorstorm.Satellite"]),
                    description="Asks n2yo.com for the next radio passes above the observer. Sends the NORAD number and the position.")
async def satellite_passes(input_entity: MaltegoEntity, context: MaltegoContext) -> list[MaltegoEntity]:
    from . import passes
    p = props(input_entity)
    try:
        r = await passes.lookup(p.get("id"), *passes.position(p.get("observer_lat"), p.get("observer_lng")), p.get("observer_alt"), p.get("days"), p.get("min_elevation"))
    except passes.PassError as e:
        context.log.inform(str(e))
        return []
    rows = r["passes"]
    context.log.inform(f"{r['satellite']}: {len(rows)} pass(es) above latitude {r['lat']}, longitude {r['lng']}." + ("" if rows else " Use more days or a smaller minimum elevation."))
    return [helper("SatellitePasses", f"{r['satellite']} ({len(rows)} passes)", norad=r["norad"], count=len(rows), first_start=rows[0]["start"] if rows else "",
                   passes="\n".join(passes.line(x) for x in rows), retrieved=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"))]


def _joined(graph: MaltegoGraph, a: MaltegoEntity, b: MaltegoEntity, label: str) -> None:
    graph._MaltegoGraph__add_link(MaltegoLink(a.maltego_entity_id, b.maltego_entity_id, label=label,      # with an identity: a second run draws no second link
                                              maltego_link_id=graphfile.link_id(str(a.value), str(b.value), label)))


def _one(graph: MaltegoGraph) -> tuple[MaltegoEntity, dict]:
    e = next(e for e in graph.entities if e.TYPE_NAME == "meteorstorm.Satellite")
    return e, props(e)


@register_transform(display_name="Check Past Passes", transform_set=SPACE, input_constraint=any_of(["meteorstorm.Satellite"]),
                    description="Shows if the satellite was above the observer at the report time. Sends only the NORAD number to celestrak.org.")
async def past_passes(graph: MaltegoGraph, context: MaltegoContext) -> None:
    from . import passes, sky
    s, p = _one(graph)
    try:
        r = await sky.past_passes(str(s.value), p.get("id"), p.get("elements"), *passes.position(p.get("observer_lat"), p.get("observer_lng")), p.get("observer_alt"),
                                  p.get("min_elevation"), p.get("report_time"))
    except ValueError as e:
        context.log.inform(str(e))
        return
    context.log.inform(sky.answer(r))
    context.log.inform(f"Orbit data of {r['epoch']} UTC, {r['origin']}. {len(r['passes'])} pass(es) from 12 hours before to 12 hours after.")
    rows = r["passes"]
    e = graph.add_entity(helper("SatellitePasses", f"{r['satellite']} at {r['report'][:16]}: {'in view' if r['visible'] else 'not in view'}", norad=int(p.get("id") or 0), count=len(rows), first_start=rows[0]["start"] if rows else "",
                                passes="\n".join([sky.answer(r)] + [passes.line(x) for x in rows]), retrieved=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")))
    _joined(graph, s, e, "passes at the report time")


@register_transform(display_name="Check Close Approaches", transform_set=SPACE, input_constraint=any_of(["meteorstorm.Satellite"]),
                    description="Shows the predicted close approaches of the next seven days, nearer than 5 km. Downloads the public list of celestrak.org.")
async def close_approaches(graph: MaltegoGraph, context: MaltegoContext) -> None:
    from . import sky
    s, p = _one(graph)
    if (p.get("elements") or "").strip():
        context.log.inform("This satellite has an own orbit. The public list does not have it. Use Compare Two Satellites (RPO).")
        return
    try:
        r = await sky.approaches(str(s.value), p.get("id"))
    except ValueError as e:
        context.log.inform(str(e))
        return
    context.log.inform(f"{r['satellite']}: {r['count']} other object(s) nearer than 5 km in the next days, in the list of CelesTrak SOCRATES. Each one is shown with its nearest approach." +
                       (f" The {len(r['rows'])} nearest are shown." if r["count"] > len(r["rows"]) else "") +
                       (f" The same public orbit, so docked or together: {', '.join(r['together'][:5])}." if r["together"] else "") + " A close approach is not a threat by itself.")
    for x in r["rows"]:
        e = graph.add_entity(helper("CloseApproach", f"{x['name']}, docked or together" if x["together"] else f"{x['name']}, {x['km']:g} km, {x['time'][:16]}", time=x["time"], distance=f"{x['km']:g}", speed=x["speed"], probability=x["probability"], source="CelesTrak SOCRATES Plus"))
        other = graph.add_entity(helper("Satellite", x["name"], id=int(x["norad"])))
        _joined(graph, s, e, "close approach")
        _joined(graph, e, other, "with")


@register_transform(display_name="Show Space Weather", transform_set=SPACE, input_constraint=any_of(["meteorstorm.Satellite"]),
                    description="Shows the geomagnetic activity in the 24 hours before the report time. Gets public data of NOAA. Sends nothing about the satellite.")
async def space_weather(graph: MaltegoGraph, context: MaltegoContext) -> None:
    from . import sky
    s, p = _one(graph)
    try:
        r = await sky.weather(p.get("report_time"))
    except ValueError as e:
        context.log.inform(str(e))
        return
    context.log.inform(f"Highest Kp {r['kp']:g} at {r['at']} UTC: {r['level']}. {r['noaa']} {r['meaning']}")
    e = graph.add_entity(helper("SpaceWeather", f"{r['level']} before {r['report']}", level=r["level"], kp=f"{r['kp']:g}", kp_time=r["at"], period=r["period"], radio=r["radio"], radiation=r["radiation"],
                                noaa=r["noaa"], meaning=r["meaning"], source="NOAA Space Weather Prediction Center"))
    _joined(graph, s, e, "space weather")


@register_transform(display_name="Compare Two Satellites (RPO)", transform_set=SPACE, input_constraint=any_of(["meteorstorm.Satellite"]),
                    description="Shows if one satellite stays near another one, or only crosses it. Select two satellites. Sends the two NORAD numbers to celestrak.org.")
async def compare_satellites(graph: MaltegoGraph, context: MaltegoContext) -> None:
    from . import rpo
    pair = [e for e in graph.entities if e.TYPE_NAME == "meteorstorm.Satellite"]
    if len(pair) != 2:
        context.log.inform(f"Select two satellites, then run this again. {len(pair)} selected.")
        return
    p = [props(e) for e in pair]
    try:
        r = await rpo.look(*({"name": str(e.value), "id": x.get("id"), "elements": x.get("elements"), "report": x.get("report_time")} for e, x in zip(pair, p)))
    except rpo.RpoError as e:
        context.log.inform(str(e))
        return
    for t in rpo.lines(r):
        context.log.inform(t)
    e = graph.add_entity(helper("ProximityCheck", f"{r['result']}: {r['names'][0]} and {r['names'][1]}", result=r["result"], minimum=str(r["minimum_km"]), closest=r["closest"],
                                speed=r["speed"], hours=str(r["hours_near"]), stay=r["stay"], period=r["period"], meaning=r["meaning"], limits=r["limits"],
                                sets="\n".join(f"{n}: {t}, {o}" for n, t, o in zip(r["names"], r["epochs"], r["origin"])),
                                retrieved=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")))
    for x in pair:
        _joined(graph, x, e, "compared")


# --- the simulated company -------------------------------------------------

@register_transform(display_name="Look Up Training Target (simulated)", transform_set="Space 7: Training", input_constraint=any_of(["maltego.Domain", "maltego.DNSName", "maltego.IPv4Address"]),
                    description="Only for the hypothetical company kestrel-orbital.example. Goes from the domain to the hosts, the addresses and the open ports. No request leaves this computer.")
async def training_target(graph: MaltegoGraph, context: MaltegoContext) -> None:
    from . import training
    from .misp_actions import built_in
    kinds = {"host": "maltego.DNSName", "address": "maltego.IPv4Address", "open": "maltego.Phrase"}
    for e in list(graph.entities):
        found = training.look_up(str(e.value))
        if not found:
            context.log.inform(training.OTHER)
            continue
        for kind, value in found:
            _joined(graph, e, graph.add_entity(built_in(kinds[kind], value)), "simulated")
        context.log.inform(f"{e.value}: {', '.join(v for _, v in found)}. {training.NOTE}")


# --- machines --------------------------------------------------------------

@register_machine
class CheckAndReport(MaltegoMachine):
    name = "meteorstorm.check_and_report"
    code = '''machine("meteorstorm.check_and_report", displayName:"Check and Report", author:"Ethically Hacking Space",
  description:"Checks all elements on the graph and marks each fault. Run it from one element.") {
    start {
        incoming(moreThan:-1, scope:"global")
        run("paterva.v2.meteorstorm.check_graph")
    }
}
'''

"""Removes each success condition one time from a finished chain. The function must then fail and name the clause.

Used by the test suite with the synthetic chain, and with a real model of the product where that file exists."""
import copy
from dataclasses import replace

import yaml

from mfs import chain as ch, harness, success


def _node(nodes, tag, **new):
    return [replace(n, **new) if n.eten.tag == tag and n.eten.layer == "AN" else n for n in nodes]


def _yaml(field, change):
    """Changes the rule or the playbook of the signature."""
    def run(nodes, s):
        n = next(n for n in nodes if n.eten.layer == "AN" and n.eten.tag == "DET")
        d = yaml.safe_load(getattr(n, field)["text"])
        change(d)
        return _node(nodes, "DET", **{field: getattr(n, field) | {"text": yaml.safe_dump(d, sort_keys=False, allow_unicode=True)}}), s
    return run


def _found(i, **new):
    def run(nodes, s):
        s["found"][str(i)] |= new
        return nodes, s
    return run


def _an(tag, **new):
    return lambda nodes, s: (_node(nodes, tag, **new), s)


def _root(layer, change):
    """Changes the last element of a layer."""
    def run(nodes, s):
        n = [n for n in nodes if n.eten.layer == layer][-1]
        return [x for m in nodes for x in (change(m) if m is n else [m])], s
    return run


def _state(state, **more):
    def run(nodes, s):
        x = s["found"]["2"]["rds"][0]
        x |= {"state": state, "record": "", "owner": ""}
        s["found"]["3"] |= {"log_source": x["name"]} | more
        return nodes, s
    return run


def _each(change):
    return lambda p: [change(a) for a in p["actions"]]


def _drop(k):
    return lambda d: d.pop(k)


def _text(tag, old, new):
    def run(nodes, s):
        n = next(n for n in nodes if n.eten.layer == "AN" and n.eten.tag == tag)
        assert old in n.description, old
        return _node(nodes, tag, description=n.description.replace(old, new)), s
    return run


def _scope(**new):
    def run(nodes, s):
        s["scope"] |= new
        return nodes, s
    return run


def _wrong_label(n):
    return [replace(n, eten=replace(n.eten, label="Machine"))]


def _raci(k, v):
    return _yaml("playbook", _each(lambda a: a["raci"].update({k: v})))


def _loop(nodes, s):
    a = [n for n in nodes if n.eten.layer == "SEG"][-1]
    return [replace(n, parents=[a.key]) if n is a else n for n in nodes], s


ELEMENT = "AST:HW:Hardware:77"
# For each condition: a change of the finished chain that breaks it.
BREAK = {
    0: {"scope": _scope(objective=""), "outside": _scope(out_of_scope=[]), "gate": lambda n, s: (s["found"]["0"]["kinds"].update({[x for x in n if x.eten.layer == "AST"][0].key: "zone"}), (n, s))[1],
        "label": _root("AST", _wrong_label), "ordinal": _root("AST", lambda n: [replace(n, eten=replace(n.eten, ordinal="7"))]),
        "root": _root("PCE", lambda n: [replace(n, parents=["PCE:TE:Terrestrial:00"])]), "zone": _root("PCE", lambda n: [replace(n, description="Land.")]),
        "begins": lambda nodes, s: ([replace(n, description="x " + n.description) if n.eten.layer == "AST" else n for n in nodes] + [replace(next(n for n in nodes if n.eten.layer == "AST"), eten=harness.tx.Eten.parse("AST:HW:Hardware:88"), description="A box.")], s),
        "service": _root("SVC", lambda n: [replace(n, description="Sends commands.")]),
        "seg": _root("SEG", lambda n: [replace(n, parents=[])]), "svc": _root("SVC", lambda n: [replace(n, parents=[])]), "ast": _root("AST", lambda n: [replace(n, parents=[])]), "walk": _loop,
        "fields": _root("SEG", lambda n: [replace(n, description="")]), "one": _root("AST", lambda n: [n, replace(n, description=n.description + " Another text.")]),
        "counts": _root("AST", lambda n: [n, replace(n, eten=replace(n.eten, ordinal="66"))])},
    1: {"kind": _found(1, source_kind="rumour"), "source": _an("THR", source=""), "ordinal": lambda n, s: ([replace(x, eten=replace(x.eten, ordinal="0")) if x.eten.tag == "THR" and x.eten.layer == "AN" else x for x in n], s),
        "target": _an("THR", targets=[ELEMENT]), "single": lambda n, s: (_node(n, "THR", targets=[x.key for x in n if x.eten.layer == "AST"][:1] + ["SVC:CP:Control Plane:00"]), s), "lowest": _found(1, lowest_layer=""),
        "description": _found(1, actor=""), "confidence": _found(1, confidence="High"), "excluded": _found(1, exclusions=[{"candidate": "x", "gate_reason": ""}]), "coverage": None},
    2: {"source": _an("ATT", source="report"), "confidence": _found(2, confidence="Low. No reason at all here."), "ordinal": lambda n, s: ([replace(x, eten=replace(x.eten, ordinal="05")) if x.eten.tag == "ATT" else x for x in n], s),
        "target": lambda n, s: (_node(n, "ATT", targets=["SVC:CP:Control Plane:00"]), s), "waypoints": lambda n, s: (s["found"]["2"]["waypoints"].__delitem__(slice(2, None)), (n, s))[1],
        "observable": lambda n, s: (s["found"]["2"]["waypoints"][0].update(observable=""), (n, s))[1],
        "fourth": lambda n, s: (s["found"]["2"].update(waypoints=(s["found"]["2"]["waypoints"] * 2)[:4], fourth_waypoint=""), (n, s))[1], "citation": _an("ATT", description=""),
        "rds": lambda n, s: (s["found"]["2"].pop("rds"), (n, s))[1], "rss": lambda n, s: (s["found"]["2"].pop("rss"), (n, s))[1], "empty": _found(2, rds=[], rss=[]),
        "available": _state("Available"), "partial": _state("Partial"), "gap": _state("Gap"), "unassessed": _state("unassessed")},
    3: {"rule": _yaml("rule", lambda d: d["detection"].update(body="index=x user=*")), "fields": _yaml("rule", lambda d: (m := d.pop("meteorstorm"), d.update(title="x", meteorstorm=m))), "source": _an("DET", source=""),
        "block": _yaml("rule", lambda d: d["meteorstorm"].pop("seg")), "ordinal": lambda n, s: ([replace(x, eten=replace(x.eten, ordinal="05")) if x.eten.tag == "DET" else x for x in n], s),
        "target": lambda n, s: (_node(n, "DET", targets=["SVC:CP:Control Plane:00"]), s), "references": _yaml("rule", lambda d: d.update(references=[])),
        "available": lambda n, s: (s["found"]["2"]["rds"][0].update(state="Available", record="index-77"), s["found"]["3"].update(log_source=s["found"]["2"]["rds"][0]["name"]), (n, s))[2],
        "partial": _state("Partial", cannot_see=""), "gap": _state("Gap", gap_owner=""), "both": _an("DET", playbook={}), "trigger": _yaml("playbook", lambda p: p.update(trigger="A login.")),
        "m1": _yaml("playbook", lambda p: p.update(actions=[a for a in p["actions"] if a["stage"] != "recover"])), "m2": _yaml("playbook", _each(lambda a: a.pop("reversibility"))),
        "m3": _raci("a", "Security Operations"), "m4": _raci("r", "Mission Lead"), "m5": _yaml("playbook", lambda p: p["actions"][0]["raci"].update(r="Payload Operations")), "m6": _yaml("playbook", lambda p: p["actions"][0].update(level="escalated")),
        "m7": _yaml("playbook", lambda p: [a["raci"].update(c=[]) for a in p["actions"]]), "m8": lambda n, s: _yaml("playbook", _each(lambda a: a.update(element=next(x.key for x in n if x.eten.layer == "SEG"), why="x")))(n, s),
        "m9": _yaml("playbook", lambda p: [a.update(action="Tell the operator.") for a in p["actions"] if a["stage"] == "report"])},
    4: {"count": _text("RES", "Recurrence: ", "Count: "), "goal": _found(4, goal="Anticipate, Adapt"), "why": _found(4, goal_reason=""), "source": _an("RES", source="x"),
        "ordinal": lambda n, s: ([replace(x, eten=replace(x.eten, ordinal="05")) if x.eten.tag == "RES" else x for x in n], s), "target": lambda n, s: (_node(n, "RES", targets=["SVC:CP:Control Plane:00"]), s),
        "lifecycle": _found(4, lifecycle="fixed", cadence="in-force"), "counters": _text("RES", "AN:ATT:Attack Path:00", "the path"), "cadence": _found(4, cadence=""),
        "control": _found(4, cadence="phased", compensating_controls=[], residual_risks=[]), "applied": _found(4, cadence="phased", compensating_controls=[{"element": ELEMENT, "control": "x"}]),
        "risk": _found(4, cadence="phased", residual_risks=[{"risk": "x", "owner": "", "closed_by": ""}]), "inforce": _found(4, cadence="in-force", residual_risks=[{"risk": "x", "owner": "y", "closed_by": "z"}]),
        "owners": _found(4, satellite_operations=""), "every": lambda n, s: ([replace(x, eten=replace(x.eten, ordinal="05")) if x.eten.tag == "RES" else x for x in n], s),
        "one": lambda n, s: ([*n, replace(next(x for x in n if x.eten.tag == "RES"))], s)},
}
# The taxonomy has no other tags, so an invented one cannot be read at all. The test looks at that separately.
NOT_BY_CHANGE = {(0, "tag")}


def check(name, nodes, state):
    """Each condition is met first. Then each one is broken alone. Gives the rows (clause, reason)."""
    harness._keep(name, **copy.deepcopy(state))
    ch.remember(ch.Chain(name, nodes))
    for i, rows in enumerate(harness.successes(name, nodes, 4)):
        assert len(rows) == len(success.CONDITIONS[i]) and all(r["ok"] for r in rows), [r for r in rows if not r["ok"]]
    out = []
    for i, conditions in enumerate(success.CONDITIONS):
        for k, (row, where, _) in enumerate(conditions):
            if (i, row) in NOT_BY_CHANGE:
                continue
            change = BREAK[i][row] or (lambda n, s: _no_coverage(n, s))
            harness._keep(name, **copy.deepcopy(state))
            new, s = change(copy.deepcopy(nodes), copy.deepcopy(state))
            harness._keep(name, **s)
            ch.remember(ch.Chain(name, new if i == 3 else nodes))        # the library holds the rule and the playbook
            r = harness.successes(name, new, 4)[i][k]
            assert r["ok"] is False and r["clause"] == success.clause(i, where) and r["why"].startswith(harness.title(i)), (i + 1, row, r)
            out.append((r["clause"], row, r["why"]))
    harness._keep(name, **copy.deepcopy(state))
    ch.remember(ch.Chain(name, nodes))
    return out


def _no_coverage(nodes, s):
    """A new segment that the threat does not cover, with no word about it."""
    n = next(n for n in nodes if n.eten.layer == "SEG")
    s["found"]["1"]["thin_coverage"] = []
    return [*nodes, replace(n, eten=harness.tx.Eten.parse("SEG:LA:Launch:00"))], s

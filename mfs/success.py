"""The success conditions of each function. Each one is a sentence of the published function, word for word, with its clause.

A fault of a result names the condition that it breaks, so the refusal, the check and the list in the window are the same rules.
A test looks for each sentence in the skill file of its function."""
from __future__ import annotations

V, MIN = "Validation before done", "The minimum (all nine)"
# (name, clause, the words of the clause). A number is a published step.
CONDITIONS: tuple[tuple[tuple[str, int | str, str], ...], ...] = (
    (("scope", 1, "From the resilience objective and the requirements that drive the decomposition"),
     ("outside", 1, "An element outside the scope is not enumerated."),
     ("gate", 2, "Confirm the element passes the layer gate."),
     ("tag", 3, "Never invent one."),
     ("label", 4, "Exactly as the taxonomy publishes it."),
     ("ordinal", 5, "Two digits from 00, counted per TAG within the layer."),
     ("root", 6, "PCE is the root and takes no parent."),
     ("zone", 8, "PCE: the zone, its location, role and jurisdiction."),
     ("begins", 8, "AST: begins with its element class"),
     ("service", 8, "SVC: begins The service that ..."),
     ("seg", V, "Every SEG names an enumerated PCE."),
     ("svc", V, "Every SVC names at least one SEG, with DISTRIBUTED honest."),
     ("ast", V, "Every AST names at least one SVC, and every service it carries."),
     ("walk", V, "Every upward walk reaches a PCE. Reconvergence is legal; cycles are not."),
     ("fields", V, "All five fields are present on every element."),
     ("one", V, "One identifier carries exactly one description, everywhere it appears."),
     ("counts", V, "Counts are derived from the inventory and compared.")),
    (("kind", 2, "Threat-intelligence report, government attribution, peer-shared profile, OSINT, or internal hunt."),
     ("source", 2, "Declare SOURCE observable or synthetic."),
     ("ordinal", 4, "Two digits from 00, one per distinct threat."),
     ("target", 5, "One enumerated platform element (PCE, SEG, SVC, or AST) the source states the threat is directed against."),
     ("single", 5, "One element, not a list"),
     ("lowest", 5, "at the lowest layer the source resolves"),
     ("description", 6, "Threat actor or class, assessed capability, and the source citation"),
     ("confidence", "NR-13", "The DESCRIPTION also has a confidence level with its reason (NR-13)."),
     ("excluded", "Exclusions, coverage, scope", "A candidate with no enumerable target is excluded on the record with its gate reason."),
     ("coverage", "Exclusions, coverage, scope", "At least one threat per segment in scope, and you can name where coverage is thin.")),
    (("source", 2, "SOURCE is observable or synthetic."),
     ("confidence", 2, "Record confidence honestly alongside it"),
     ("ordinal", 4, "Each path keeps the ordinal of the threat it realizes"),
     ("target", 5, "it is the same element the AN-THR this path realizes names"),
     ("waypoints", 6, "three waypoints, four at most"),
     ("observable", 6, "each a fully qualified element where the adversary must act in a way a detection can observe"),
     ("fourth", 6, "A fourth is earned only by a second pivot crossing a trust boundary the first did not."),
     ("citation", 6, "Close with the source citation."),
     ("rds", 7, "Each record carries a sub-ordinal from 00, one element, and a state."),
     ("rss", 8, "Same fields, its own counter from 00."),
     ("empty", 8, "If both fields are empty, the path as written cannot be detected, and that is a finding to record rather than a blank to leave."),
     ("available", "State: Available", "Record the source identifier"),
     ("partial", "State: Partial", "Record what is short"),
     ("gap", "State: Gap", "Record what would close it, and name the owner"),
     ("unassessed", "State: unassessed", "Chase the owner.")),
    (("rule", 2, "A complete RootA rule: the mandatory name and detection (language plus body), the optional fields the source supports, and the METEORSTORM block appended last."),
     ("fields", 2, "No status, falsepositives or title fields"),
     ("source", 2, "SOURCE is observable or synthetic."),
     ("block", "The METEORSTORM block", "carry the target's parent chain from the CONOPS, down to the layer it resolves."),
     ("ordinal", 4, "taken from the path the signature covers"),
     ("target", 5, "One enumerated platform element the signature observes, the same element the related AN-THR targets."),
     ("references", 6, "with the covered AN entries in references and the source citation"),
     ("available", "State: Available", "Put that identifier in logsource."),
     ("partial", "State: Partial", "record in details exactly what the rule cannot see"),
     ("gap", "State: Gap", "The playbook is marked status: gap-blocked"),
     ("both", 7, "A signature with no playbook is not shippable, and neither is a playbook with no signature."),
     ("trigger", "Trigger", "names the signature, the element it watches, the confidence at which the playbook runs, and why that threshold and not a higher one."),
     ("m1", f"{MIN}, 1", "Every stage has an action."),
     ("m2", f"{MIN}, 2", "Every record is complete, with why where needed."),
     ("m3", f"{MIN}, 3", "One A, and it is Mission Lead."),
     ("m4", f"{MIN}, 4", "One R, never Mission Lead."),
     ("m5", f"{MIN}, 5", "R matches the domain."),
     ("m6", f"{MIN}, 6", "Level matches the ladder."),
     ("m7", f"{MIN}, 7", "Every collaborative action names its co-signer."),
     ("m8", f"{MIN}, 8", "At least one action names the TDM."),
     ("m9", f"{MIN}, 9", "A report action names a clock and who starts it.")),
    (("count", "Count recurrence", "The next measure this platform needs is not chosen by which threat is scariest, it is chosen by counting."),
     ("goal", 2, "Exactly one goal"),
     ("why", 2, "Choose by what the measure changes about the attack, not by how important it feels."),
     ("source", 2, "SOURCE is observable or synthetic."),
     ("ordinal", 4, "Each measure keeps the ordinal of the chain it closes."),
     ("target", 5, "it is the same element the AN-THR this measure counters names as its TOE"),
     ("lifecycle", 5, "Then run the lifecycle test on that element"),
     ("counters", 6, "The measure, its goal, the AN-ATT and AN-THR it counters, and the source citation."),
     ("cadence", 6, "Record the cadence"),
     ("control", 6, "Anything not in force must name a compensating control or a recorded residual risk."),
     ("applied", 6, "A compensating control names the element it is applied to."),
     ("risk", 6, "A residual risk names its owner and what closes it."),
     ("inforce", 6, "Where the cadence is in-force, both are empty"),
     ("owners", "NR-16", "Give the part of Satellite Operations and the part of Satellite Design and Engineering in the same measure."),
     ("every", "Then repeat", "every enumerated path carries a measure or a recorded residual risk"),
     ("one", "One measure per ordinal", "would put two measures on one ordinal")),
)
# What the program cannot judge. The window says it, so that a pass is not read as more than it is.
LIMITS = {(0, "outside"): "The user decides if an element is outside the scope.", (0, "ast"): "The program checks at least one. A person or the Lead Analyst checks every service.",
          (0, "gate"): "The program compares the layer with what the analyst wrote that the element is.", (1, "lowest"): "The program checks that a reason is given. A person or the Lead Analyst checks the reason.",
          (3, "rule"): "The program cannot tell if the rule works on real data."}


class Fault(str):
    """A rule that is not met. row is the name of its condition. seen=False: the record has no field for it, so nobody can tell."""
    row: str = ""
    seen: bool = True

    def __new__(cls, text: str, row: str = "", seen: bool = True):
        x = super().__new__(cls, text)
        x.row, x.seen = row, seen
        return x


def clause(i: int, where: int | str) -> str:
    return f"Function {i + 1:02}, " + (f"step {where}" if isinstance(where, int) else where)


def rows(i: int, faults: list[str], proof: dict[str, str]) -> list[dict]:
    """Each condition of function i: ok is True, False, or None if the record does not tell. A fault without a condition gets its own row."""
    out, names = [], {n for n, _, _ in CONDITIONS[i]}
    for name, where, words in CONDITIONS[i]:
        mine = [f for f in faults if getattr(f, "row", "") == name]
        bad = [f for f in mine if f.seen]
        out.append({"text": words, "clause": clause(i, where), "ok": False if bad else None if mine else True, "why": " ".join(bad or mine) or proof.get(name, ""), "limit": LIMITS.get((i, name), "")})
    return out + [{"text": str(f), "clause": clause(i, "")[:11], "ok": False, "why": "", "limit": ""} for f in faults if getattr(f, "row", "") not in names]

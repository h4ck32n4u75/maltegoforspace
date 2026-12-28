"""Every entity type that Maltego shows: 30 from the taxonomy, and 8 that are not part of it.

One list makes both outputs: the classes that the service gives to Maltego,
and the entity files that travel inside each graph file.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from html import escape

from . import icons, taxonomy as tx
from .texts import COPILOT_NAME

TAXONOMY_GROUP = "METEORSTORM"
HELPER_GROUP = "Maltego for Space"


@dataclass(frozen=True)
class Field:
    name: str
    title: str
    help: str = ""
    sample: str = ""
    kind: type = str


@dataclass(frozen=True)
class Spec:
    type_id: str
    title: str
    plural: str
    description: str
    icon: str
    group: str
    value: Field                       # identity of the entity
    fields: tuple[Field, ...] = field(default=())
    display: str = ""                  # field that is the label on the graph

    @property
    def all_fields(self) -> tuple[Field, ...]:
        return (self.value, *self.fields)

    @property
    def icon_name(self) -> str:
        return f"{TAXONOMY_GROUP}/{self.icon}"


SHORT = Field("short_name", "Short name", "The label on the graph. Use a few plain words, for example Network management.")


def _taxonomy_spec(e: tx.Element) -> Spec:
    layer = tx.layer_names()[e.layer]
    label = e.eten_label
    f = [
        Field(SHORT.name, SHORT.title, SHORT.help, label),
        Field("description", "Description", "What this element is, where it is, and what it does."),
        Field("layer", "Layer", f"{e.layer}: {layer}.", e.layer),
        Field("tag", "Tag", f"{e.tag}: {e.name}. {e.definition}", e.tag),
        Field("label", "Label", "The taxonomy label of this type. Do not change it.", label),
        Field("chain", "Chain", "The name of the incident chain. Elements of different chains stay apart."),
        Field("ordinal", "Ordinal", "Two digits. The first element of this type is 00, the next is 01.", "00"),
    ]
    if e.layer in tx.PARENT_LAYER:
        p = tx.PARENT_LAYER[e.layer]
        f.append(Field("parent", f"Parent ({p})", f"The full names (ETEN) of the {p} elements above this one, with commas between them."))
    if e.layer == "SVC":
        f.append(Field("distributed", "Distributed (Y or N)", "Y if this service works in more than one segment."))
    if e.layer == "AST":
        f.append(Field("subsystem", "Subsystem", "Optional. The same word for assets that work together."))
    if e.layer == "AN":
        t = tx.TARGET_TYPE[e.tag]
        f += [
            Field("target_type", "Target type", f"{t}: {tx.TARGET_NAME[t]}.", t),
            Field("target_refs", "Targets", "The full names (ETEN) of the elements in layers 1 to 4 that this concerns, with commas between them."),
            Field("source", "Source", "Real, Modeled or Synthetic."),
            Field("phase", "Phase", "Operational, System Development or Exercise."),
        ]
    return Spec(e.type_id, f"{e.name} ({e.layer}-{e.tag})", f"{e.name} ({e.layer}-{e.tag})",
                f"{e.definition} {layer}, {e.layer}-{e.tag}.", f"{e.layer}_{e.tag}", TAXONOMY_GROUP,
                Field(e.main_property, "Full name (ETEN)", "LAYER:TAG:LABEL:ORDINAL. Other elements use this name to refer to this one.",
                      f"{e.layer}:{e.tag}:{label}:00"), tuple(f), SHORT.name)


def _helper(name: str, title: str, plural: str, description: str, value: Field, *fields: Field) -> Spec:
    return Spec(f"meteorstorm.{name}", title, plural, description + " Not part of the METEORSTORM taxonomy.",
                name, HELPER_GROUP, value, fields, value.name)


ANSWER = (Field("answer", "Answer"), Field("status", "Status", "Proposed or accepted.", "proposed"), Field("sources", "Sources"), Field("model", "Model"),
          Field("tokens", "Tokens used", "", "", int), Field("question", "Full question"),
          Field("conversation", "Conversation", "The number of the conversation on this computer. Do not change it."))


def _helpers() -> list[Spec]:
    F = Field
    return [
        # No key field: a key in a graph goes to each person who gets the graph.
        _helper("Satellite", "Satellite", "Satellites", "A satellite with its NORAD number and the position of the observer.",
                F("properties.satellite", "Satellite", "The name of the satellite.", "Space Station (ISS)"),
                F("id", "NORAD number", "The catalogue number of the satellite.", "25544", int),
                F("observer_lat", "Observer latitude", "Decimal degrees, north is positive.", "", float),
                F("observer_lng", "Observer longitude", "Decimal degrees, east is positive.", "", float),
                F("observer_alt", "Observer altitude (m)", "Metres above sea level.", "0.0", float),
                F("days", "Days (1 to 10)", "The number of days to look ahead.", "2", int),
                F("min_elevation", "Minimum elevation", "Passes below this angle, in degrees, are left out.", "40", int),
                F("report_time", "Report time (UTC)", "The time of a report, for example 2026-12-27 14:10. Leave it empty for now."),
                F("elements", "Element set (optional)", "Two lines of an own or simulated orbit, for training. Leave it empty to use the public data of CelesTrak.")),
        _helper("ProximityCheck", "Proximity Check", "Proximity Checks", "The comparison of the orbits of two satellites.",
                F("properties.proximitycheck", "Result", "Stays near, Crosses, Not clear or Not near, and the two satellites.", "Stays near: A and B"),
                F("result", "Pattern"), F("minimum", "Smallest distance (km, estimate)"), F("closest", "Time of the smallest distance (UTC)"),
                F("speed", "Relative speed at that time"), F("hours", "Longest time nearer than 50 km (hours)"), F("stay", "Near from, to (UTC)"),
                F("period", "Period of the comparison (UTC)"), F("sets", "Element sets", "The time and the origin of each element set."),
                F("meaning", "Meaning"), F("limits", "Limits"), F("retrieved", "Calculated (UTC)")),
        _helper("CloseApproach", "Close Approach", "Close Approaches", "One predicted close approach of two objects in orbit, from CelesTrak SOCRATES.",
                F("properties.closeapproach", "Close approach", "The other object and the distance.", "COSMOS DEB, 0.8 km"),
                F("time", "Time (UTC)"), F("distance", "Distance (km, prediction)"), F("speed", "Relative speed"),
                F("probability", "Maximum probability of collision", "From CelesTrak, with fixed sizes of the objects."), F("source", "Source")),
        _helper("SpaceWeather", "Space Weather", "Space Weather", "The measured geomagnetic activity before a time, from NOAA.",
                F("properties.spaceweather", "Space weather", "The highest level and the time.", "G2 before 2026-12-27 14:10"),
                F("level", "Geomagnetic storm level"), F("kp", "Highest Kp"), F("kp_time", "Time of the highest Kp (UTC)"), F("period", "Period (UTC)"),
                F("radio", "Radio blackout scale of that day"), F("radiation", "Solar radiation scale of that day"), F("noaa", "Effect, in the words of NOAA"), F("meaning", "Meaning"), F("source", "Source")),
        _helper("SatellitePasses", "Satellite Passes", "Satellite Passes", "The predicted radio passes of one satellite.",
                F("properties.satellitepasses", "Passes", "The satellite and the number of passes.", "ISS (3 passes)"),
                F("norad", "NORAD number", "The catalogue number of the satellite.", "", int),
                F("count", "Number of passes", "", "", int),
                F("first_start", "First pass starts (UTC)"), F("passes", "All passes", "One line for each pass."),
                F("retrieved", "Retrieved (UTC)")),
        _helper("MISPEvent", "MISP Event", "MISP Events", "One event in your MISP.",
                F("properties.mispevent", "Event", "The title of the event.", "Satellite modem outage"),
                F("event_id", "Event number"), F("uuid", "UUID"), F("server", "MISP address"), F("date", "Date"),
                F("organisation", "Organisation"), F("tlp", "TLP"), F("published", "Published (Y or N)"), F("kind", "Kind", "Event or incident.")),
        _helper("DetectionRule", "Detection Rule", "Detection Rules", "A rule that finds a threat in the logs.",
                F("properties.detectionrule", "Rule", "The name of the rule.", "Mass modem command"),
                F("detects", "Detection signature (ETEN)"), F("format", "Format", "RootA with Elastic ES|QL."),
                F("rule", "Rule text"), F("severity", "Severity")),
        _helper("Playbook", "Playbook", "Playbooks", "The steps to do when a rule gives an alert.",
                F("properties.playbook", "Playbook", "The name of the playbook.", "Isolate the management network"),
                F("responds_to", "Detection signature (ETEN)"), F("steps", "Steps"), F("owner", "Owner")),
        _helper("Source", "Source", "Sources", "A document that supports a statement.",
                F("properties.source", "Source", "The title of the document.", "CISA advisory AA22-076A"),
                F("url", "Address"), F("publisher", "Publisher"), F("date", "Date"), F("tlp", "TLP")),
        _helper("Answer", f"{COPILOT_NAME} Answer", f"{COPILOT_NAME} Answers", f"An answer from {COPILOT_NAME}. Check it before you use it.",
                F("properties.answer", "Question", "A short form of the question.", "Which assets have no detection?"), *ANSWER),
        # The type of the first version. It stays, so that old graphs open.
        _helper("ClaudeAnswer", "Answer (old)", "Answers (old)", "An answer in a graph of an earlier version.",
                F("properties.claudeanswer", "Question", "A short form of the question.", "Which assets have no detection?"), *ANSWER),
    ]


@lru_cache(maxsize=1)
def specs() -> dict[str, Spec]:
    order = {l: i for i, l in enumerate(tx.LAYERS)}
    s = [_taxonomy_spec(e) for e in sorted(tx.elements().values(), key=lambda e: order[e.layer])] + _helpers()
    return {x.type_id: x for x in s}


# --- output 1: entity files inside a graph or a configuration file ---------

_XML_KIND = {str: "string", int: "int", float: "double"}


def to_xml(s: Spec) -> str:
    a = lambda t: escape(t, quote=True)
    rows = "\n".join(
        f'         <Field name="{a(f.name)}" type="{_XML_KIND[f.kind]}" nullable="true" hidden="false" readonly="false" '
        f'description="{a(f.help)}" displayName="{a(f.title)}">\n'
        f"            <SampleValue>{escape(f.sample)}</SampleValue>\n         </Field>" for f in s.all_fields)
    return (f'<MaltegoEntity id="{s.type_id}" displayName="{a(s.title)}" displayNamePlural="{a(s.plural)}" '
            f'description="{a(s.description)}" category="{a(s.group)}" smallIconResource="{s.icon_name}" '
            f'largeIconResource="{s.icon_name}" allowedRoot="true" conversionOrder="2147483647" visible="true">\n'
            f'   <Properties value="{s.value.name}" displayValue="{s.display}">\n      <Groups/>\n      <Fields>\n{rows}\n'
            f"      </Fields>\n   </Properties>\n</MaltegoEntity>\n")


def icon_files(s: Spec) -> dict[str, bytes]:
    # Only names with a size: a second file without one stops the import in Maltego.
    return {f"Icons/{s.icon_name}{size}.png": png for size, png in icons.render(s.icon).items()}


# --- output 2: classes for the service -------------------------------------

@lru_cache(maxsize=1)
def classes() -> dict[str, type]:
    from maltego.model.entity import MaltegoEntity, MaltegoEntityMeta
    from maltego.model.types import MATCHING_RULE_LOOSE, MATCHING_RULE_STRICT
    from maltego.server import MaltegoEntityConfig, MaltegoEntityProperty
    out = {}
    for s in specs().values():
        body: dict = {"TYPE_NAME": s.type_id, "__module__": __name__, "__annotations__": {},
                      "Config": MaltegoEntityConfig(value_property=s.value.name, display_property=s.display,
                                                    display_name=s.title, display_name_plural=s.plural,
                                                    description=s.description, category=s.group,
                                                    icon_resource=s.icon_name)}
        for f in s.all_fields:
            attr = "main" if f is s.value else f"{f.name}_"
            sample = f.kind(f.sample) if f.sample else None
            body[attr] = MaltegoEntityProperty(name=f.name, display_name=f.title, description=f.help, sample_value=sample,
                                               matching_rule=MATCHING_RULE_STRICT if f is s.value or f.name in ("chain", "uuid") else MATCHING_RULE_LOOSE)
            body["__annotations__"][attr] = f.kind
        out[s.type_id] = MaltegoEntityMeta(s.type_id.replace(".", "_"), (MaltegoEntity,), body)
    return out

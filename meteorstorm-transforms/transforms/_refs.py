"""Shared helpers for parsing METEORSTORM enumerated refs and materializing
the concrete entity type they point at.

A ref string is `LAYER:TAG:LABEL:ORDINAL`. Multiple refs are comma-separated.
Every (LAYER, TAG) pair maps to one of the 30 concrete entity types in
`meteorstorm.mtz` per Appendix A: pairs outside that set are silently dropped
(analyst sees only valid parents/targets on the graph).
"""
from maltego_trx.maltego import MaltegoTransform

# The 30 (LAYER, TAG) pairs that Appendix A admits. Single source of truth is
# `tools/build_meteorstorm_mtz.py::APPENDIX_A`; this set mirrors it. The
# build-time validator in that file guarantees all 30 are present, and the
# bundle won't ship out of sync.
VALID_LAYER_TAG: set[tuple[str, str]] = {
    ("PCE", "TE"), ("PCE", "AQ"), ("PCE", "AE"), ("PCE", "OR"), ("PCE", "DS"),
    ("SEG", "LA"), ("SEG", "LI"), ("SEG", "GR"), ("SEG", "US"), ("SEG", "AQ"),
    ("SEG", "LO"), ("SEG", "HI"), ("SEG", "NE"), ("SEG", "SP"), ("SEG", "DE"),
    ("SVC", "CP"), ("SVC", "DP"), ("SVC", "HY"),
    ("AST", "HW"), ("AST", "FW"), ("AST", "SW"),
    ("AST", "DA"), ("AST", "SI"), ("AST", "HY"),
    ("AN", "ATT"), ("AN", "IOC"), ("AN", "IOA"),
    ("AN", "THR"), ("AN", "DET"), ("AN", "RES"),
}


def entity_id_for(layer: str, tag: str) -> str:
    """Concrete METEORSTORM entity id for a (LAYER, TAG) pair."""
    return f"meteorstorm.{layer}.{tag}"


def parse_refs(raw: str) -> list[tuple[str, str, str, str]]:
    """Split a comma-separated ref string into (LAYER, TAG, LABEL, ORDINAL)
    tuples. Empty / malformed entries are silently dropped: the analyst sees
    only the parseable references on the graph; bad refs stay in the source
    field for them to fix."""
    out: list[tuple[str, str, str, str]] = []
    for ref in (raw or "").split(","):
        ref = ref.strip()
        if not ref:
            continue
        parts = [p.strip() for p in ref.split(":")]
        if len(parts) != 4 or not all(parts):
            continue
        out.append((parts[0], parts[1], parts[2], parts[3]))
    return out


def add_ref_entity(
    response: MaltegoTransform,
    ref: tuple[str, str, str, str],
    *,
    only_layer: str | None = None,
):
    """Emit a fully-populated entity for one parsed ref.

    `only_layer` filters by LAYER prefix, for example pass "PCE" when invoking from
    a Segment "show parent PCE(s)" transform so a stray non-PCE ref in the
    `parent` field is ignored rather than producing the wrong entity type.

    Refs whose (LAYER, TAG) pair is not in Appendix A are silently dropped:
    there is no concrete entity type for them to materialize as.
    """
    layer, tag, label, ordinal = ref
    if only_layer is not None and layer != only_layer:
        return None
    if (layer, tag) not in VALID_LAYER_TAG:
        return None

    entity_id = entity_id_for(layer, tag)
    enumerated = f"{layer}:{tag}:{label}:{ordinal}"
    main_prop = f"properties.meteorstorm.{layer.lower()}.{tag.lower()}"

    # The main property holds the ETEN: it is the value shown on the graph
    # node. Maltego routes the addEntity Value into the main property field;
    # we also addProperty it explicitly for symmetry with the other fields.
    ent = response.addEntity(entity_id, enumerated)
    ent.addProperty(main_prop, value=enumerated)
    ent.addProperty("layer", value=layer)
    ent.addProperty("tag", value=tag)
    ent.addProperty("label", value=label)
    ent.addProperty("ordinal", value=ordinal)
    return ent

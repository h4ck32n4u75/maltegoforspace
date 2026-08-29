"""Build meteorstorm.mtz from the METEORSTORM Enumeration Guide.

Entity model:
  Five entities, one per taxonomic layer (PCE, Segment, Service, Asset, Analytic).
  Each entity's main display value is the *taxonomic* identifier (LAYER-TAG-LABEL).
  Each entity carries the five-field nomenclature (LAYER, TAG, LABEL, ORDINAL,
  DESCRIPTION) plus an `enumerated` field holding LAYER:TAG:LABEL:ORDINAL for
  use in PARENT / TOE / TDM / TRE references, plus the ontological-relationship
  fields appropriate to the layer.

Run: python3 tools/build_meteorstorm_mtz.py  -> writes meteorstorm.mtz in repo root.
"""
from __future__ import annotations

import io
import json
import os
import zipfile
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CATEGORY = "METEORSTORM"
NS = "meteorstorm"
OUT = Path(__file__).resolve().parent.parent / "meteorstorm.mtz"

# ---------------------------------------------------------------------------
# APPENDIX A: Consolidated Data-Model Definitions (canonical source).
# ---------------------------------------------------------------------------
# Single source of truth for the METEORSTORM controlled vocabulary. Each
# layer entry holds metadata (display name, layer index, icon theme key, the
# canonical layer definition, the ontology rule for the layer) plus the
# enumerated rows from Appendix A. Every concrete entity in `meteorstorm.mtz`
# is derived from one row here: there is no separate hand-maintained list of
# entities to drift out of sync.
#: The published exports. Labels, Definitions and layer names are read from
#: these at build time rather than transcribed here: a hand-copied definition
#: drifts, and this bundle is what every user imports and reads in Maltego.
#: Override the directory with METEORSTORM_TAXONOMY_DIR.
TAXONOMY_DIR = Path(os.environ.get(
    "METEORSTORM_TAXONOMY_DIR", str(Path.home() / "Downloads")))
TAXONOMY_FILES = ("meteorstorm_data_model_v2.json",
                  "meteorstorm_analytic_layer_v2.json")


def _published() -> tuple[dict, dict]:
    """(layer -> published layer name, (layer, tag) -> (Label, Definition))."""
    layers, rows = {}, {}
    for name in TAXONOMY_FILES:
        f = TAXONOMY_DIR / name
        if not f.exists():
            raise SystemExit(
                f"taxonomy export not found: {f}\n"
                "The entity bundle is built from the published exports. Put "
                "them in ~/Downloads or set METEORSTORM_TAXONOMY_DIR.")
        d = json.loads(f.read_text())
        for pr in d["predicates"]:
            layers[pr["value"]] = pr["expanded"]
        for v in d["values"]:
            for e in v["entry"]:
                layer, tag = e["value"].split("-", 1)
                rows[(layer, tag)] = (e["expanded"],
                                      e["description"].rstrip(".") + ".")
    return layers, rows


PUBLISHED_LAYERS, PUBLISHED_ROWS = _published()

#: The published TEN Label names the TYPE, and carries a category suffix:
#: "Terrestrial Environment", "Hardware Asset", "Hybrid Service". The ETEN
#: LABEL field drops that suffix, so an instance reads PCE:TE:Terrestrial:00
#: rather than PCE:TE:Terrestrial Environment:00. The entity's display name
#: and its definition use the published Label; its ETEN fields use the short
#: form. Getting these the same way round is the whole point of the split.
_ETEN_SUFFIXES = (" Environment", " Asset", " Service")


def eten_label(published: str) -> str:
    for suffix in _ETEN_SUFFIXES:
        if published.endswith(suffix):
            return published[: -len(suffix)]
    return published


APPENDIX_A: dict[str, dict] = {
    "PCE": {
        "name": "Primary Capability Environment",
        "index": 1,
        "section": "A.1",
        "icon": "PCE",
        "definition": (
            "Operational zone in which a capability primarily exists or is "
            "exercised. PCE is the root of the structural ontology; PCE "
            "taxonomic elements enumerate no PARENT reference."
        ),
        "ontology": (
            "PCE is the root layer. PCE taxonomic elements do NOT enumerate "
            "a PARENT reference. They are themselves referenced by Segment, "
            "Service, Asset, and Analytic entities through PARENT or TARGET "
            "fields."
        ),
        "rows": [
            ("TE", "Terrestrial",  "Surface-based operational zones on planetary bodies."),
            ("AQ", "Aquatic",      "Water-based operational zones, including maritime domains."),
            ("AE", "Aerial",       "Atmospheric operational zones spanning low, high, and near-space regions."),
            ("OR", "Orbital",      "Operational zones within planetary or satellite orbits."),
            ("DS", "Deep Space",   "Operational zones beyond planetary orbital regimes."),
        ],
    },
    "SEG": {
        "name": "Mission Segment",
        "index": 2,
        "section": "A.2",
        "icon": "Segment",
        "definition": (
            "Service and asset enclaves that compose the system across "
            "environments. Every Segment taxonomic element enumerates a "
            "PARENT reference to one or more PCE taxonomic elements."
        ),
        "ontology": (
            "Every Segment enumerates a PARENT reference to one or more PCE "
            "taxonomic elements (comma-separated PCE ETENs)."
        ),
        "rows": [
            ("LA", "Launch",        "Surface-based services and assets for primary launch operations."),
            ("LI", "Link",          "Services and assets enabling platform communications across signal paths."),
            ("GR", "Ground",        "Surface-based services and assets for primary platform operations, serving as the primary locus of control plane activity."),
            ("US", "User",          "Services and assets for primary end-user operations."),
            ("AQ", "Aquatic",       "Water-based services and assets for primary platform operations."),
            ("LO", "Low Altitude",  "Aerial services and assets in the lower atmosphere."),
            ("HI", "High Altitude", "Aerial services and assets above the lower atmosphere but below near space."),
            ("NE", "Near Space",    "Aerial services and assets above high altitude and below orbital regions."),
            ("SP", "Space",         "Services and assets operating in planetary or satellite orbits."),
            ("DE", "Deep Space",    "Services and assets operating beyond planetary orbital regimes."),
        ],
    },
    "SVC": {
        "name": "Service Plane",
        "index": 3,
        "section": "A.3",
        "icon": "Service",
        "definition": (
            "Functional planes that organize control and data "
            "responsibilities. Every Service taxonomic element enumerates a "
            "PARENT reference to one or more Segment taxonomic elements and a "
            "DISTRIBUTED flag indicating whether the Service spans multiple "
            "Segments."
        ),
        "ontology": (
            "Every Service enumerates a PARENT reference to one or more "
            "Segment taxonomic elements. DISTRIBUTED=Y when the Service spans "
            "more than one Segment; N when confined to exactly one."
        ),
        "rows": [
            ("CP", "Control Plane", "Services for managing and orchestrating platform control functions."),
            ("DP", "Data Plane",    "Services for managing and orchestrating mission product functions."),
            ("HY", "Hybrid",        "Services integrating both control and data plane functionalities."),
        ],
    },
    "AST": {
        "name": "Asset",
        "index": 4,
        "section": "A.4",
        "icon": "Asset",
        "definition": (
            "Asset classes composing the system and its interfaces. Every "
            "Asset taxonomic element enumerates a PARENT reference to exactly "
            "one Service taxonomic element and may optionally enumerate a "
            "SUBSYSTEM grouping."
        ),
        "ontology": (
            "Every Asset enumerates a PARENT reference to exactly one Service "
            "taxonomic element. SUBSYSTEM is optional free-text that groups "
            "related Assets which jointly deliver one Service."
        ),
        "rows": [
            ("HW", "Hardware", "Physical components supporting platform operations."),
            ("FW", "Firmware", "Embedded control code governing hardware functions."),
            ("SW", "Software", "Applications and logic executing operational tasks."),
            ("DA", "Data",     "Information generated, processed, or consumed by the platform."),
            ("SI", "Signal",   "Communication channels and transmission frequencies."),
            ("HY", "Hybrid",   "Composite elements combining multiple asset types."),
        ],
    },
    "AN": {
        "name": "Analytic Element",
        "index": 5,
        "section": "A.5",
        "icon": "Analytic",
        "definition": (
            "Classifies what an analyst knows about the platform. Analytic "
            "taxonomic elements do not enumerate a PARENT reference; they "
            "enumerate a TARGET reference (TOE, TDM, or TRE, depending on the "
            "analytic element) that binds the analytic claim to the "
            "structural hierarchy."
        ),
        "ontology": (
            "Analytic taxonomic elements do NOT enumerate a PARENT reference. "
            "They enumerate a TARGET reference whose name depends on the "
            "TAG: TOE (Target of Exploitation) for ATT/IOC/IOA/THR; TDM "
            "(Target of Detection Method) for DET; TRE (Target of Resilience "
            "Enhancement) for RES. Every Analytic entity additionally records "
            "a SOURCE phase (Real, Modeled, or Synthetic) per the METEORSTORM "
            "Integration Process."
        ),
        "rows": [
            ("ATT", "Attack Path",              "Known or modeled attack path for a converged space system."),
            ("IOC", "Indicator of Compromise",  "Verifiable indication that the platform has been compromised."),
            ("IOA", "Indicator of Attack",      "Verifiable indication that the platform has been targeted."),
            ("THR", "Threat",                   "Known adversarial threat to the platform."),
            ("DET", "Detection Signature",      "Pattern, signal, or logic that triggers on contextualized threat behavior."),
            ("RES", "Resilience Measure",       "Protective capability ensuring resistance or recovery from threats, for either immediate implementation or as feedback for future platform engineering efforts."),
        ],
    },
}


# Every hand-transcribed Label and Definition above is replaced by the
# published text. The dict keeps only what the taxonomy does not carry: the
# icon, the section number, the layer index and the ontology sentence.
for _layer, _meta in APPENDIX_A.items():
    _meta["name"] = PUBLISHED_LAYERS[_layer]
    _meta["rows"] = [
        (_tag, PUBLISHED_ROWS[(_layer, _tag)][0], PUBLISHED_ROWS[(_layer, _tag)][1])
        for _tag, _, _ in _meta["rows"]
    ]


def vocabulary_table_text(layer: str) -> str:
    """Format Appendix A's vocabulary table for the given layer as inline text
    suitable for a Maltego field `description` attribute (which surfaces as
    the field-level info icon in the entity property panel)."""
    rows = APPENDIX_A[layer]["rows"]
    return "  ||  ".join(
        f"{code} = {label}: {desc}" for code, label, desc in rows
    )

#: A bold sans for the icon monograms. The first that exists wins, so the
#: admin build runs on a maintainer's Linux box or laptop rather than only on
#: the machine it was first written on. Override with METEORSTORM_ICON_FONT.
FONT_CANDIDATES = (
    os.environ.get("METEORSTORM_ICON_FONT", ""),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
)


def _font_path() -> str:
    for c in FONT_CANDIDATES:
        if c and Path(c).exists():
            return c
    raise SystemExit(
        "no bold sans font found for the icon monograms. Set "
        "METEORSTORM_ICON_FONT to one, or install fonts-dejavu.")


FONT_PATH = _font_path()
ICON_SIZES = (16, 24, 32, 48, 96)

# (monogram, fill hex, ring hex)
ICON_THEME: dict[str, tuple[str, str, str]] = {
    "PCE":      ("PCE", "#3A8FB7", "#FFFFFF"),   # sky blue: environment
    "Segment":  ("SEG", "#5C6BC0", "#FFFFFF"),   # indigo: connections
    "Service":  ("SVC", "#F39C12", "#FFFFFF"),   # amber: operational planes
    "Asset":    ("AST", "#7F8C8D", "#FFFFFF"),   # slate: hardware/composite
    "Analytic": ("AN",  "#C0392B", "#FFFFFF"),   # crimson: analytic/threat
}


def _fit_font(text: str, max_width: int, max_height: int) -> ImageFont.FreeTypeFont:
    """Largest font size where text fits inside (max_width, max_height)."""
    lo, hi = 4, max_height
    best = ImageFont.truetype(FONT_PATH, lo)
    while lo <= hi:
        mid = (lo + hi) // 2
        font = ImageFont.truetype(FONT_PATH, mid)
        bbox = font.getbbox(text)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        if tw <= max_width and th <= max_height:
            best = font
            lo = mid + 1
        else:
            hi = mid - 1
    return best


def render_badge(monogram: str, fill_hex: str, ring_hex: str, size: int) -> bytes:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad = max(1, size // 16)
    ring_w = max(1, size // 22)
    draw.ellipse(
        [pad, pad, size - pad, size - pad],
        fill=fill_hex,
        outline=ring_hex,
        width=ring_w,
    )
    # Fit monogram to ~72% of the disc's inscribed square so it reads cleanly
    # and doesn't graze the ring.
    inner = size - 2 * pad - 2 * ring_w
    text_box = int(inner * 0.72)
    font = _fit_font(monogram, text_box, text_box)
    bbox = draw.textbbox((0, 0), monogram, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(
        ((size - tw) // 2 - bbox[0], (size - th) // 2 - bbox[1]),
        monogram,
        fill=(255, 255, 255, 255),
        font=font,
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def icon_resource(suffix: str) -> str:
    """Maltego resource path that goes into smallIconResource/largeIconResource."""
    return f"{CATEGORY}/{suffix}"


def icon_files(suffix: str) -> dict[str, bytes]:
    """Map of zip-internal path -> PNG bytes for one entity's icon set."""
    monogram, fill, ring = ICON_THEME[suffix]
    out: dict[str, bytes] = {}
    for sz in ICON_SIZES:
        png = render_badge(monogram, fill, ring, sz)
        out[f"Icons/{CATEGORY}/{suffix}{sz}.png"] = png
    # Intentionally no unsuffixed Icons/<CATEGORY>/<suffix>.png: Maltego routes
    # each PNG into a size bucket (TINY/16, SMALL/24, NORMAL/32, LARGE/48,
    # HUGE/96) and a same-size duplicate triggers "Duplicate key <BUCKET>" on
    # import. The explicit size-suffixed files cover every bucket.
    return out

VERSION_PROPS = (
    "#\n#Built by tools/build_meteorstorm_mtz.py\n"
    "maltego.client.version=4.5.0\n"
    "maltego.client.subtitle=\n"
    "maltego.pandora.version=1.4.2\n"
    "maltego.client.name=Maltego Community Edition\n"
    "maltego.mtz.version=1.0\n"
    "maltego.graph.version=1.2\n"
)


@dataclass
class F:
    name: str
    display: str
    sample: str = ""
    ftype: str = "string"
    desc: str = ""

    def xml(self) -> str:
        return (
            f'         <Field name="{self.name}" type="{self.ftype}" nullable="true" '
            f'hidden="false" readonly="false" description="{escape(self.desc)}" '
            f'displayName="{escape(self.display)}">\n'
            f"            <SampleValue>{escape(self.sample)}</SampleValue>\n"
            f"         </Field>"
        )


@dataclass
class Entity:
    suffix: str
    display: str
    plural: str
    description: str
    main_field: F
    extra_fields: list[F] = field(default_factory=list)
    icon: str = ""
    category: str = CATEGORY
    namespace: str = NS
    # If True, `icon` refers to a Maltego built-in (e.g. "Technology/Satellite")
    # and no PNGs are rendered into the bundle for this entity.
    builtin_icon: bool = False

    @property
    def eid(self) -> str:
        return f"{self.namespace}.{self.suffix}"

    def xml(self) -> str:
        fields = [self.main_field, *self.extra_fields]
        fields_block = "\n".join(f.xml() for f in fields)
        return (
            f'<MaltegoEntity id="{self.eid}" displayName="{escape(self.display)}" '
            f'displayNamePlural="{escape(self.plural)}" '
            f'description="{escape(self.description)}" category="{escape(self.category)}" '
            f'smallIconResource="{self.icon}" largeIconResource="{self.icon}" '
            f'allowedRoot="true" conversionOrder="2147483647" visible="true">\n'
            f'   <Properties value="{self.main_field.name}" '
            f'displayValue="{self.main_field.name}">\n'
            f"      <Groups/>\n"
            f"      <Fields>\n{fields_block}\n      </Fields>\n"
            f"   </Properties>\n"
            f"</MaltegoEntity>"
        )


# --- Field-level helpers ---------------------------------------------------
# Each helper builds one Maltego <Field>. The descriptions are what surfaces
# under Maltego's per-field info icon: for LAYER / TAG / LABEL we embed
# the full Appendix A vocabulary table for the entity's layer so analysts can
# verify they picked the right TEN starting point.

def _layer_field(layer_code: str) -> F:
    meta = APPENDIX_A[layer_code]
    return F(
        "layer", "Layer", layer_code,
        desc=(
            f"LAYER (1 of 5, Table 1.4). Three-letter decomposition layer code: "
            f"PCE, SEG, SVC, AST, or AN. PRE-SET on this entity to '{layer_code}' "
            f"({meta['name']}) and not user-editable. "
            f"Canonical definition (Appendix {meta['section']}): {meta['definition']}"
        ),
        ftype="string",
    )


def _element_field(layer_code: str, element_code: str) -> F:
    return F(
        "tag", "Tag", element_code,
        desc=(
            f"TAG (2 of 5, Table 1.4). Two- or three-letter taxonomy value "
            f"within layer {layer_code}. PRE-SET on this entity to '{element_code}' "
            f"and not user-editable; this is the TEN starting point. "
            f"Full Appendix {APPENDIX_A[layer_code]['section']} vocabulary: "
            f"{vocabulary_table_text(layer_code)}"
        ),
        ftype="string",
    )


def _label_field(layer_code: str, label: str) -> F:
    return F(
        "label", "Label", label,
        desc=(
            f"LABEL (3 of 5, Table 1.4). Human-readable label paired 1:1 with "
            f"TAG (not free text). PRE-SET on this entity to '{label}' and "
            f"not user-editable. "
            f"Full Appendix {APPENDIX_A[layer_code]['section']} vocabulary: "
            f"{vocabulary_table_text(layer_code)}"
        ),
        ftype="string",
    )


def _ordinal_field() -> F:
    return F(
        "ordinal", "Ordinal", "00",
        desc=(
            "ORDINAL (4 of 5, Table 1.4). Two-digit ordinal starting at 00 that "
            "distinguishes multiple instances of the same TAG within one "
            "platform enumeration. The first instance of this entity type is "
            ":00, the second is :01, and so on. Ordinals are never reused. "
            "ANALYST FILLS."
        ),
    )


def _description_field() -> F:
    return F(
        "description", "Description", "",
        desc=(
            "DESCRIPTION (5 of 5, Table 1.4). Free-text operational scoping of "
            "this specific instance: what it is, where it is, the role it plays, "
            "and any context downstream functions will need. The description is "
            "what turns a taxonomy code into a concrete operational entry. "
            "ANALYST FILLS."
        ),
    )


def _main_field(layer_code: str, element_code: str, label: str) -> F:
    """The entity's main display field: holds the Enumerated Taxonomic
    Element Nomenclature (ETEN) value that shows on the Maltego graph node.
    The internal property name stays namespaced under properties.meteorstorm.*
    to keep Maltego's per-property registry happy across all 30 entity types
    (anything in the `properties.*` namespace registers globally; an
    unnamespaced name like `enumerated` collides across types). The TEN form
    (hyphen-delimited LAYER-TAG-LABEL) is derivable from the separate LAYER,
    TAG, and LABEL fields below."""
    slug = f"{layer_code.lower()}.{element_code.lower()}"
    return F(
        f"properties.meteorstorm.{slug}",
        "Enumerated Taxonomic Element Nomenclature (ETEN)",
        f"{layer_code}:{element_code}:{label}:00",
        desc=(
            "ENUMERATED TAXONOMIC ELEMENT NOMENCLATURE (ETEN). Colon-delimited "
            "LAYER:TAG:LABEL:ORDINAL form that uniquely names this populated "
            "instance (e.g. PCE:TE:Terrestrial:00). This is the value shown "
            "on the Maltego graph node and the value other entities use in "
            "their PARENT or TARGET references. ANALYST EDITS THE ORDINAL "
            "PORTION (and keeps the ORDINAL field below in sync). The "
            "underlying TEN form (LAYER-TAG-LABEL) is derivable from the "
            "LAYER, TAG, and LABEL fields and does not need its own slot."
        ),
    )


def _parent_field(parent_layer: str, sample: str) -> F:
    return F(
        "parent",
        f"Parent (Enumerated Ontology → {parent_layer})",
        sample,
        desc=(
            f"PARENT (Enumerated Ontology). Comma-separated list of Enumerated "
            f"Taxonomic Element Nomenclatures from the parent layer "
            f"({parent_layer}) that this entity nests beneath. Each reference "
            f"is in the colon-delimited LAYER:TAG:LABEL:ORDINAL form and "
            f"shall already exist in the platform enumeration. ANALYST FILLS."
        ),
    )


def _distributed_field() -> F:
    return F(
        "distributed", "Distributed (Y / N)", "N",
        desc=(
            "DISTRIBUTED flag (Service layer). Y when this Service spans more "
            "than one Segment (multi-Segment PARENT). N when this Service is "
            "confined to exactly one Segment. ANALYST FILLS."
        ),
    )


def _subsystem_field() -> F:
    return F(
        "subsystem", "Subsystem (optional)", "",
        desc=(
            "Optional SUBSYSTEM grouping (Asset layer). Free-text name reused "
            "verbatim across related Assets that jointly deliver or support one "
            "Service. Operational shorthand only; does not alter the structural "
            "ontology. ANALYST FILLS (optional)."
        ),
    )


# Per-AN-element TARGET semantics from Appendix A.5.
TARGET_TYPE_BY_ELEMENT: dict[str, str] = {
    "ATT": "TOE", "IOC": "TOE", "IOA": "TOE", "THR": "TOE",
    "DET": "TDM",
    "RES": "TRE",
}


def _target_type_field(element_code: str) -> F:
    target = TARGET_TYPE_BY_ELEMENT[element_code]
    return F(
        "target_type",
        "Target Type (Ontology: TOE | TDM | TRE)",
        target,
        desc=(
            f"TARGET TYPE (Ontology). Names the kind of TARGET reference this "
            f"analytic entity carries. PRE-SET to '{target}' for AN-{element_code} "
            f"per Appendix A.5: TOE (Target of Exploitation) for ATT/IOC/IOA/THR; "
            f"TDM (Target of Detection Method) for DET; TRE (Target of "
            f"Resilience Enhancement) for RES."
        ),
    )


def _target_refs_field() -> F:
    return F(
        "target_refs",
        "Target References (Enumerated Ontology → structural ETENs)",
        "AST:SW:Software:00, SVC:CP:Control Plane:00",
        desc=(
            "TARGET REFERENCES (Enumerated Ontology). Comma-separated list of "
            "Enumerated Taxonomic Element Nomenclatures of the structural "
            "entities (PCE, SEG, SVC, AST) this analytic claim attaches to. "
            "Each reference is in the colon-delimited LAYER:TAG:LABEL:ORDINAL "
            "form. The TARGET TYPE field determines whether these are read as "
            "TOE, TDM, or TRE references. ANALYST FILLS."
        ),
    )


def _source_field() -> F:
    return F(
        "source", "Source (Real | Modeled | Synthetic)", "Real",
        desc=(
            "SOURCE phase. Real = Systems Operation Integration (production-"
            "grounded observation). Modeled = Systems Engineering Integration "
            "(threat-informed modeling of a system under design). Synthetic = "
            "Systems Experimentation Integration (exercise scenario). "
            "ANALYST FILLS."
        ),
    )


def _phase_field() -> F:
    return F(
        "phase", "Phase (Operational | System Development | Exercise)", "Operational",
        desc=(
            "Integration Process phase this entry was enumerated in. "
            "Operational = Systems Operation Integration. System Development = "
            "Systems Engineering Integration. Exercise = Systems Experimentation "
            "Integration. ANALYST FILLS."
        ),
    )


# --- Per-layer extra-field schema ------------------------------------------
# Returns the extra (non-five-field) fields specific to a layer. Element-
# specific tweaks (e.g. Analytic target_type) take the element code.

def _layer_extra_fields(layer_code: str, element_code: str) -> list[F]:
    if layer_code == "PCE":
        return []
    if layer_code == "SEG":
        return [_parent_field("PCE", "PCE:TE:Terrestrial:00")]
    if layer_code == "SVC":
        return [_parent_field("SEG", "SEG:GR:Ground:00"), _distributed_field()]
    if layer_code == "AST":
        return [_parent_field("SVC", "SVC:CP:Control Plane:00"), _subsystem_field()]
    if layer_code == "AN":
        return [
            _target_type_field(element_code),
            _target_refs_field(),
            _source_field(),
            _phase_field(),
        ]
    raise ValueError(f"unknown layer: {layer_code}")


# --- Entity-level description ----------------------------------------------

def _entity_description(layer_code: str, element_code: str, label: str, row_desc: str) -> str:
    meta = APPENDIX_A[layer_code]
    return (
        f"METEORSTORM Taxonomic Element Nomenclature (TEN): "
        f"{layer_code}-{element_code}-{label}. "
        f"Layer {meta['index']} of 5: {meta['name']} ({layer_code}); "
        f"Appendix {meta['section']}. "
        f"{row_desc} | "
        f"USE: this entity is the starting template (TEN). To create an "
        f"Enumerated Taxonomic Element Nomenclature (ETEN), drop this entity "
        f"on the graph, set the ORDINAL field (starting at 00 for the first "
        f"instance), supply a DESCRIPTION with operational scoping, and fill in "
        f"the PARENT / TARGET references as appropriate for the layer. The "
        f"first instance becomes {layer_code}:{element_code}:{label}:00; "
        f"subsequent instances increment the ordinal. | "
        f"LAYER DEFINITION (Appendix {meta['section']}): {meta['definition']} | "
        f"ONTOLOGY: {meta['ontology']}"
    )


# --- Generate the 30 METEORSTORM concrete entity types ---------------------

def _generate_meteorstorm_entities() -> list[Entity]:
    out: list[Entity] = []
    for layer_code, meta in APPENDIX_A.items():
        for element_code, label, row_desc in meta["rows"]:
            suffix = f"{layer_code}.{element_code}"
            out.append(Entity(
                suffix=suffix,
                display=f"{label} ({layer_code}-{element_code})",
                plural=f"{label} entries ({layer_code}-{element_code})",
                description=_entity_description(layer_code, element_code,
                                                label, row_desc),
                main_field=_main_field(layer_code, element_code,
                                       eten_label(label)),
                extra_fields=[
                    _layer_field(layer_code),
                    _element_field(layer_code, element_code),
                    _label_field(layer_code, eten_label(label)),
                    _ordinal_field(),
                    _description_field(),
                    *_layer_extra_fields(layer_code, element_code),
                ],
                icon=icon_resource(meta["icon"]),
            ))
    return out

# --- n2yo Satellite, bundled inside the METEORSTORM suite ------------------
# Lives in the METEORSTORM EntityCategory so it sits next to the 30 TEN
# entity types in the palette, but it is OUTSIDE the five-layer taxonomy
# itself: no LAYER/TAG/LABEL/ORDINAL/DESCRIPTION schema, no PARENT/TARGET
# ontology. Reuses a Maltego built-in icon (Technology/Satellite).
SATELLITE = Entity(
    suffix="Satellite",
    display="Satellite",
    plural="Satellites",
    description=(
        "METEORSTORM suite bonus entity (OUTSIDE the five-layer taxonomy). "
        "Earth-orbiting satellite identified by NORAD catalog number. Carries "
        "the observer's geographic position so the n2yo radio-pass lookup "
        "transform has every parameter it needs. Useful in METEORSTORM "
        "workflows as an OSINT seed for the Orbital PCE and the Space Segment, "
        "but is itself not a Taxonomic Element Nomenclature."
    ),
    main_field=F(
        "properties.satellite", "Satellite", "International Space Station (ISS)",
        desc=("Satellite display name. Free text. Does not need to match the NORAD "
              "catalog name; the ID field is the authoritative identifier."),
    ),
    extra_fields=[
        F("id", "NORAD Catalog ID", "25544", ftype="int",
          desc=("NORAD catalog number identifying this satellite. ISS = 25544. The "
                "n2yo Lookup Satellite Passes transform uses this value to query "
                "n2yo.com.")),
        F("observer_lng", "Observer Longitude (decimal degrees)", "-76.014", ftype="float",
          desc="Observer longitude in decimal degrees (east positive)."),
        F("observer_lat", "Observer Latitude (decimal degrees)", "41.702", ftype="float",
          desc="Observer latitude in decimal degrees (north positive)."),
        F("observer_alt", "Observer Altitude (meters)", "0.0", ftype="float",
          desc="Observer altitude above mean sea level in meters."),
        F("days", "Days (1-10)", "2", ftype="int",
          desc=("Number of days to forecast radio passes for. n2yo accepts 1 through "
                "10 days.")),
        F("min_elevation", "Minimum Elevation (degrees)", "40", ftype="int",
          desc=("Minimum pass elevation (degrees above horizon) below which passes "
                "are excluded from the result. Higher values filter to better-quality "
                "passes.")),
        F("api_key", "n2yo.com API Key", "",
          desc=("API key for n2yo.com. PASTE YOUR KEY HERE before running the "
                "Lookup Satellite Passes transform. Register for a free key at "
                "https://www.n2yo.com/api/. If you prefer not to store the key "
                "on the entity, you can leave this blank and export "
                "N2YO_API_KEY=<your-key> in the shell that launches Maltego; the "
                "transform falls back to that environment variable when this "
                "field is empty.")),
    ],
    icon="Technology/Satellite",
    category=CATEGORY,
    namespace=NS,
    builtin_icon=True,
)

ENTITIES: list[Entity] = [*_generate_meteorstorm_entities(), SATELLITE]


def _validate_against_appendix_a() -> None:
    """Build-time guarantee: every METEORSTORM entity corresponds to one
    Appendix A row, and the row count equals 5+10+3+6+6 = 30. Catches drift
    if anyone edits ENTITIES by hand without updating APPENDIX_A."""
    expected: set[tuple[str, str]] = set()
    for layer_code, meta in APPENDIX_A.items():
        for element_code, _label, _desc in meta["rows"]:
            expected.add((layer_code, element_code))
    if len(expected) != 30:
        raise SystemExit(
            f"APPENDIX_A has {len(expected)} rows; expected exactly 30."
        )

    found: set[tuple[str, str]] = set()
    for e in ENTITIES:
        # Skip suite-bonus entities that aren't TEN rows (e.g. Satellite has
        # suffix "Satellite", not "<LAYER>.<TAG>").
        if "." not in e.suffix:
            continue
        layer_code, element_code = e.suffix.split(".", 1)
        if layer_code not in APPENDIX_A:
            continue
        found.add((layer_code, element_code))

    missing = expected - found
    extra = found - expected
    if missing or extra:
        raise SystemExit(
            f"Entity set drifted from Appendix A. "
            f"Missing: {sorted(missing)}. Extra: {sorted(extra)}."
        )


def main() -> None:
    _validate_against_appendix_a()
    categories = sorted({e.category for e in ENTITIES})
    # Each layer icon set is rendered once and reused across that layer's
    # concrete TEN entity types (PCE, Segment, Service, Asset, Analytic = 5
    # icon sets), so 30 TEN entities share 5 icons instead of duplicating.
    icon_suffixes_done: set[str] = set()
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("version.properties", VERSION_PROPS)
        for cat in categories:
            safe = cat.lower().replace(" ", "_")
            z.writestr(
                f"EntityCategories/{safe}.category",
                f'<EntityCategory name="{escape(cat)}"/>',
            )
        for e in ENTITIES:
            z.writestr(f"Entities/{e.eid}.entity", e.xml())
            if e.builtin_icon:
                continue
            # Icon path stored on the entity (e.g. "METEORSTORM/PCE") is the
            # layer-shared resource; render its files once per layer.
            icon_suffix = e.icon.rsplit("/", 1)[-1]
            if icon_suffix in icon_suffixes_done:
                continue
            icon_suffixes_done.add(icon_suffix)
            for path, png in icon_files(icon_suffix).items():
                z.writestr(path, png)
    print(
        f"wrote {OUT} ({OUT.stat().st_size} bytes, "
        f"{len(ENTITIES)} entities across {len(categories)} categor"
        f"{'y' if len(categories) == 1 else 'ies'})"
    )


if __name__ == "__main__":
    main()

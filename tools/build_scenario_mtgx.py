"""Build .mtgx Maltego graphs from a project's scenarios.yaml.

For each scenario in the project, emit one .mtgx file that opens in Maltego
CE as a fully laid-out PCE -> SEG -> SVC -> AST tree of pre-populated ETENs.
Also emit a combined all_scenarios.mtgx with every scenario side by side.
Each .mtgx bundles the entity type definitions and icons it needs, so the
graph imports cleanly into a Maltego instance even without entities.mtz
pre-installed (though importing entities.mtz first is still recommended).

Usage:
    python3 tools/build_scenario_mtgx.py              # build every scenarios/project-*/
    python3 tools/build_scenario_mtgx.py project-01   # build one project
    python3 tools/build_scenario_mtgx.py --all        # explicit "every project"

Output: scenarios/<project>/graphs/*.mtgx
"""
from __future__ import annotations

import hashlib
import sys
import uuid
import zipfile
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS_DIR = ROOT / "scenarios"
ENTITIES_MTZ = ROOT / "meteorstorm.mtz"

# --- layout knobs ----------------------------------------------------------
LAYER_Y: dict[str, float] = {"PCE": 100.0, "SEG": 280.0, "SVC": 460.0,
                             "AST": 640.0, "AN": 860.0}
NODE_SPACING = 200.0  # px between sibling-row nodes
MARGIN = 60.0         # left padding before first node in a row
SCENARIO_GAP = 120.0  # px gap between scenarios in the combined graph

# Layer code -> base icon stem used in entities.mtz Icons/METEORSTORM/<stem><sz>.png
LAYER_ICON: dict[str, str] = {
    "PCE": "PCE", "SEG": "Segment", "SVC": "Service",
    "AST": "Asset", "AN": "Analytic",
}

VERSION_PROPS = (
    "#\n#Built by tools/build_scenario_mtgx.py\n"
    "maltego.client.version=4.11.3\n"
    "maltego.client.subtitle=\n"
    "maltego.pandora.version=1.4.7\n"
    "maltego.client.name=Maltego Graph (Desktop)\n"
    "maltego.mtz.version=1.1\n"
    "maltego.graph.version=1.1\n"
)

GRAPH_PROPS = (
    "#\n#Built by tools/build_scenario_mtgx.py\n"
    "author=METEORSTORM scenario builder\n"
    "created=2026-05-15 00\\:00\\:00.000 +0000\n"
    "modified=2026-05-15 00\\:00\\:00.000 +0000\n"
)


def new_id(seed: str = "") -> str:
    """
    Maltego-style per-instance id: 13-char base36.

    Derived from a seed when one is given, so the same scenario file builds
    a byte-identical graph every time. That is what lets a graph be diffed,
    lets a published digest stay valid across a rebuild, and lets the same
    exercise be run twice and produce the same artifact. It was uuid4, which
    made every build a different file for no gain.
    """
    if seed:
        n = int.from_bytes(hashlib.sha256(seed.encode("utf-8")).digest(), "big")
    else:
        n = uuid.uuid4().int
    alphabet = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = ""
    while n > 0:
        n, r = divmod(n, 36)
        out = alphabet[r] + out
    return out[-13:].rjust(13, "0")


# --- node model ------------------------------------------------------------

@dataclass
class Node:
    inst_id: str         # base36 maltego entity id
    layer: str           # PCE, SEG, SVC, AST
    tag: str
    label: str
    ordinal: str
    description: str
    parent_eten: str = ""
    # L5 analytic elements only. An AN element has no structural parent: it
    # anchors to the elements it concerns through its target field, TOE for a
    # threat, TDM for a detection, TRE for a resilience measure.
    target_type: str = ""
    target_refs: str = ""
    source: str = ""
    phase: str = ""
    nid: str = ""        # n0, n1, ... assigned later
    x: float = 0.0
    y: float = 0.0

    @property
    def eten(self) -> str:
        return f"{self.layer}:{self.tag}:{self.label}:{self.ordinal}"

    @property
    def ten(self) -> str:
        return f"{self.layer}-{self.tag}-{self.label}"

    @property
    def entity_type(self) -> str:
        return f"meteorstorm.{self.layer}.{self.tag}"

    @property
    def main_prop_name(self) -> str:
        return f"properties.meteorstorm.{self.layer.lower()}.{self.tag.lower()}"


def parse_eten(eten: str) -> tuple[str, str, str, str]:
    parts = [p.strip() for p in eten.split(":")]
    if len(parts) != 4:
        raise ValueError(f"bad ETEN {eten!r}")
    return parts[0], parts[1], parts[2], parts[3]


def node_from_yaml(d: dict, parent_eten: str) -> Node:
    layer, tag, label, ordinal = parse_eten(d["eten"])
    # The tree nests one parent, but an enumeration may be a DAG: a source
    # file (H3 emits this) lists the rest under `additional_parents`. All
    # parents are comma-joined into the `parent` property, which is exactly
    # what transforms/_refs.py::parse_refs reads, and build_graphml draws an
    # edge per resolvable parent, so the DAG survives both on the graph and
    # under right-click.
    extra = [str(x) for x in d.get("additional_parents", []) if x]
    parts = ([parent_eten] if parent_eten else []) + extra
    return Node(
        inst_id=new_id(d["eten"]),
        layer=layer,
        tag=tag,
        label=label,
        ordinal=ordinal,
        description=d.get("description", "") or "",
        parent_eten=",".join(parts),
    )


def analytic_from_yaml(d: dict) -> Node:
    layer, tag, label, ordinal = parse_eten(d["eten"])
    refs = d.get("target_refs") or []
    return Node(
        inst_id=new_id(d["eten"]),
        layer=layer, tag=tag, label=label, ordinal=ordinal,
        description=d.get("description", "") or "",
        target_type=d.get("target_type", "TOE"),
        target_refs=",".join(str(x) for x in refs),
        source=d.get("source", "Modeled"),
        phase=d.get("phase", "Exercise"),
    )


def walk_scenario(scenario: dict) -> list[Node]:
    """Flatten one scenario's PCE -> SEG -> SVC -> AST tree, then its
    analytic elements, which sit outside that tree."""
    nodes: list[Node] = []
    pces = scenario.get("pces") or ([scenario["pce"]] if scenario.get("pce") else [])
    for pce_data in pces:
        pce = node_from_yaml(pce_data, parent_eten="")
        nodes.append(pce)
        for seg_data in pce_data.get("segments", []):
            seg = node_from_yaml(seg_data, parent_eten=pce.eten)
            nodes.append(seg)
            for svc_data in seg_data.get("services", []):
                svc = node_from_yaml(svc_data, parent_eten=seg.eten)
                nodes.append(svc)
                for ast_data in svc_data.get("assets", []):
                    ast = node_from_yaml(ast_data, parent_eten=svc.eten)
                    nodes.append(ast)
    for an_data in scenario.get("analytics", []) or []:
        nodes.append(analytic_from_yaml(an_data))
    return nodes


# --- layout ----------------------------------------------------------------

def layout_one_scenario(nodes: list[Node], x_offset: float = 0.0) -> float:
    """Place nodes in a 4-row grid. Returns total width used so the combined
    builder can offset the next scenario."""
    by_layer: dict[str, list[Node]] = {"PCE": [], "SEG": [], "SVC": [],
                                       "AST": [], "AN": []}
    for n in nodes:
        if n.layer in by_layer:
            by_layer[n.layer].append(n)
    max_count = max(len(v) for v in by_layer.values()) or 1
    row_width = max_count * NODE_SPACING

    for layer in ("PCE", "SEG", "SVC", "AST", "AN"):
        row = by_layer[layer]
        if not row:
            continue
        # Center each row within row_width.
        offset = (row_width - len(row) * NODE_SPACING) / 2.0 + NODE_SPACING / 2.0
        for i, n in enumerate(row):
            n.x = x_offset + MARGIN + offset + i * NODE_SPACING
            n.y = LAYER_Y[layer]

    return row_width + 2 * MARGIN


def assign_nids(nodes: list[Node]) -> None:
    for i, n in enumerate(nodes):
        n.nid = f"n{i}"


# --- XML emission ----------------------------------------------------------

def _prop_xml(name: str, display: str, ptype: str, value: str) -> str:
    return (
        f'            <mtg:Property displayName="{escape(display)}" hidden="false" '
        f'name="{escape(name)}" nullable="true" readonly="false" type="{ptype}">\n'
        f"              <mtg:Value>{escape(value)}</mtg:Value>\n"
        f"            </mtg:Property>"
    )


# Parent layer that the `parent` field of each non-root structural layer points at.
PARENT_LAYER: dict[str, str] = {"SEG": "PCE", "SVC": "SEG", "AST": "SVC"}


def node_xml(n: Node) -> str:
    props: list[tuple[str, str, str, str]] = [
        # Main display property: the ETEN is what shows on the Maltego graph
        # node. The internal name stays namespaced under properties.meteorstorm.*
        # for Maltego's per-property registry; the TEN form is derivable from
        # the LAYER, TAG, and LABEL fields and doesn't need its own slot.
        (n.main_prop_name, "Enumerated Taxonomic Element Nomenclature (ETEN)", "string", n.eten),
        ("layer", "Layer", "string", n.layer),
        ("tag", "Tag", "string", n.tag),
        ("label", "Label", "string", n.label),
        ("ordinal", "Ordinal", "string", n.ordinal),
        ("description", "Description", "string", n.description),
    ]
    if n.layer in PARENT_LAYER:
        parent_layer = PARENT_LAYER[n.layer]
        props.append((
            "parent", f"Parent (Enumerated Ontology -> {parent_layer})",
            "string", n.parent_eten,
        ))
    if n.layer == "SVC":
        props.append(("distributed", "Distributed (Y / N)", "string", ""))
    if n.layer == "AST":
        props.append(("subsystem", "Subsystem (optional)", "string", ""))
    if n.layer == "AN":
        props += [
            ("target_type", "Target Type (Ontology: TOE | TDM | TRE)",
             "string", n.target_type),
            ("target_refs",
             "Target References (Enumerated Ontology -> structural ETENs)",
             "string", n.target_refs),
            ("source", "Source (Real | Modeled | Synthetic)", "string", n.source),
            ("phase", "Phase (Operational | System Development | Exercise)",
             "string", n.phase),
        ]

    props_xml = "\n".join(_prop_xml(name, disp, t, v) for name, disp, t, v in props)
    return (
        f'    <node id="{n.nid}">\n'
        f'      <data key="d0">\n'
        f'        <mtg:MaltegoEntity id="{n.inst_id}" type="{n.entity_type}">\n'
        f"          <mtg:Properties>\n"
        f"{props_xml}\n"
        f"          </mtg:Properties>\n"
        f"        </mtg:MaltegoEntity>\n"
        f"      </data>\n"
        f'      <data key="d1">\n'
        f"        <mtg:EntityRenderer>\n"
        f'          <mtg:Position x="{n.x:.1f}" y="{n.y:.1f}"/>\n'
        f"        </mtg:EntityRenderer>\n"
        f"      </data>\n"
        f"    </node>"
    )


def _put(z: "zipfile.ZipFile", name: str, data) -> None:
    """
    Write one zip entry with a fixed timestamp.

    zipfile stamps entries with the current clock, so an archive built twice
    from identical content differs in bytes. A graph you cannot diff is a
    graph you cannot review, so the epoch is pinned and the mode is fixed.
    """
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    z.writestr(info, data)


def edge_xml(eid: str, source_nid: str, target_nid: str,
             label: str = "PARENT") -> str:
    """Child -> parent edge as maltego.link.manual-link (no transform metadata
    so the graph reads as a deliberate authoring artifact rather than a
    transform run's output)."""
    return (
        f'    <edge id="{eid}" source="{source_nid}" target="{target_nid}">\n'
        f'      <data key="d2">\n'
        f'        <mtg:MaltegoLink id="{new_id(eid + source_nid + target_nid)}" type="maltego.link.manual-link">\n'
        f"          <mtg:Properties>\n"
        f'            <mtg:Property displayName="Label" hidden="false" name="maltego.link.label" nullable="true" readonly="false" type="string">\n'
        f"              <mtg:Value>{escape(label)}</mtg:Value>\n"
        f"            </mtg:Property>\n"
        f'            <mtg:Property displayName="Show Label" hidden="false" name="maltego.link.show-label" nullable="true" readonly="false" type="int">\n'
        f"              <mtg:Value>0</mtg:Value>\n"
        f"            </mtg:Property>\n"
        f'            <mtg:Property displayName="Reversed" hidden="false" name="maltego.link.is_reversed" nullable="true" readonly="false" type="boolean">\n'
        f"              <mtg:Value>false</mtg:Value>\n"
        f"            </mtg:Property>\n"
        f"          </mtg:Properties>\n"
        f"        </mtg:MaltegoLink>\n"
        f"      </data>\n"
        f'      <data key="d3"><mtg:LinkRenderer/></data>\n'
        f"    </edge>"
    )


def build_graphml(nodes: list[Node]) -> str:
    by_eten: dict[str, str] = {n.eten: n.nid for n in nodes}
    nodes_xml = "\n".join(node_xml(n) for n in nodes)

    edges: list[str] = []
    edge_counter = 0
    for n in nodes:
        if not n.parent_eten:
            continue
        for pref in (x.strip() for x in n.parent_eten.split(",") if x.strip()):
            target = by_eten.get(pref)
            if target is None:
                # Parent ETEN referenced but not present in this graph: skip
                # the edge. The `parent` property still records the ref.
                continue
            edges.append(edge_xml(f"e{edge_counter}", n.nid, target))
            edge_counter += 1
    # An analytic element has no structural parent. It anchors to every
    # element named in its target field, and the link is labelled with the
    # target type so a reader can tell an anchor from the parent chain.
    for n in nodes:
        if n.layer != "AN" or not n.target_refs:
            continue
        for ref in (x.strip() for x in n.target_refs.split(",") if x.strip()):
            target = by_eten.get(ref)
            if target is None:
                continue
            edges.append(edge_xml(f"e{edge_counter}", n.nid, target,
                                  label=n.target_type or "TOE"))
            edge_counter += 1
    edges_xml = "\n".join(edges)

    return (
        "<?xml version='1.1' encoding='UTF-8'?>\n"
        '<graphml xmlns="http://graphml.graphdrawing.org/xmlns" '
        'xmlns:mtg="http://maltego.paterva.com/xml/mtgx">\n'
        '  <VersionInfo createdBy="METEORSTORM scenario builder" subtitle="" version="1.0"/>\n'
        '  <key attr.name="MaltegoEntity" for="node" id="d0"/>\n'
        '  <key for="node" id="d1" yfiles.type="nodegraphics"/>\n'
        '  <key attr.name="MaltegoLink" for="edge" id="d2"/>\n'
        '  <key for="edge" id="d3" yfiles.type="edgegraphics"/>\n'
        '  <graph edgedefault="directed" id="G">\n'
        f"{nodes_xml}\n"
        f"{edges_xml}\n"
        "  </graph>\n"
        "</graphml>\n"
    )


# --- bundling --------------------------------------------------------------

def bundle_mtgx(out_path: Path, graphml: str, types_used: set[str]) -> None:
    """Write the .mtgx archive with bundled entity definitions and icons."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ENTITIES_MTZ, "r") as src:
        with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
            _put(z, "version.properties", VERSION_PROPS)
            _put(z, "Graphs/Graph1.graphml", graphml)
            _put(z, "Graphs/Graph1.properties", GRAPH_PROPS)
            for entity_type in sorted(types_used):
                src_name = f"Entities/{entity_type}.entity"
                try:
                    _put(z, src_name, src.read(src_name))
                except KeyError:
                    print(f"WARN: entity type {entity_type} not found in {ENTITIES_MTZ.name}")
            layers_used = {t.split(".")[1] for t in types_used}
            # sorted, because set iteration order over strings varies per
            # process with hash randomisation, which wrote the icons in a
            # different order every build and made the archive unreproducible
            # for no reason a reader could see.
            for layer in sorted(layers_used):
                icon_stem = LAYER_ICON.get(layer)
                if not icon_stem:
                    continue
                for sz in (16, 24, 32, 48, 96):
                    src_name = f"Icons/METEORSTORM/{icon_stem}{sz}.png"
                    try:
                        _put(z, src_name, src.read(src_name))
                    except KeyError:
                        pass


# --- entry points ----------------------------------------------------------

def build_one(scenario: dict, out_path: Path) -> int:
    nodes = walk_scenario(scenario)
    assign_nids(nodes)
    layout_one_scenario(nodes)
    types_used = {n.entity_type for n in nodes}
    bundle_mtgx(out_path, build_graphml(nodes), types_used)
    return len(nodes)


def build_combined(scenarios: list[dict], out_path: Path) -> int:
    all_nodes: list[Node] = []
    x_cursor = 0.0
    for s in scenarios:
        nodes = walk_scenario(s)
        width = layout_one_scenario(nodes, x_offset=x_cursor)
        all_nodes.extend(nodes)
        x_cursor += width + SCENARIO_GAP
    assign_nids(all_nodes)
    types_used = {n.entity_type for n in all_nodes}
    bundle_mtgx(out_path, build_graphml(all_nodes), types_used)
    return len(all_nodes)


def build_project(project_dir: Path) -> None:
    yaml_path = project_dir / "scenarios.yaml"
    if not yaml_path.exists():
        print(f"   {project_dir.name}: no scenarios.yaml; skipping")
        return
    out_dir = project_dir / "graphs"
    out_dir.mkdir(parents=True, exist_ok=True)

    data = yaml.safe_load(yaml_path.read_text())
    scenarios = data["scenarios"]

    print(f"== {project_dir.name} ==")
    for s in scenarios:
        out = out_dir / f"{s['name'].lower()}.mtgx"
        n = build_one(s, out)
        print(f"   {out.relative_to(ROOT)}  ({n} nodes, {out.stat().st_size} bytes)")
    out = out_dir / "all_scenarios.mtgx"
    n = build_combined(scenarios, out)
    print(f"   {out.relative_to(ROOT)}  ({n} nodes, {out.stat().st_size} bytes)")


def discover_projects() -> list[Path]:
    return sorted(p for p in SCENARIOS_DIR.glob("project-*") if p.is_dir())


def main(argv: list[str]) -> None:
    if not ENTITIES_MTZ.exists():
        raise SystemExit(
            f"{ENTITIES_MTZ.name} not found. Run tools/admin-build.sh first to "
            f"build the entity bundle (icons and .entity definitions are pulled "
            f"from it)."
        )

    args = argv[1:]
    if not args or args == ["--all"]:
        targets = discover_projects()
    else:
        targets = [SCENARIOS_DIR / name for name in args]
        for t in targets:
            if not t.is_dir():
                raise SystemExit(f"project directory not found: {t}")

    if not targets:
        raise SystemExit("no project-* directories found under scenarios/")

    for project_dir in targets:
        build_project(project_dir)


if __name__ == "__main__":
    main(sys.argv)

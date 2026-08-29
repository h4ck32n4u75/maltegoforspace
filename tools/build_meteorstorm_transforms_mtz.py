"""Build meteorstorm-transforms.mtz: a Maltego import bundle that registers
the four local transforms in `meteorstorm-transforms/` in one shot.

Bakes absolute paths to the venv python + project.py + working dir at build
time, so this .mtz is machine-specific. Re-run on each machine. The entity
ontology .mtz (`meteorstorm.mtz`) is unaffected and stays portable.

Run: python3 tools/build_meteorstorm_transforms_mtz.py
"""
from __future__ import annotations

import zipfile
from dataclasses import dataclass
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_DIR = ROOT / "meteorstorm-transforms"
OUT = ROOT / "meteorstorm-transforms.mtz"

PYTHON = PLUGIN_DIR / ".venv" / "bin" / "python"
PROJECT = PLUGIN_DIR / "project.py"
WORKDIR = PLUGIN_DIR

VERSION_PROPS = (
    "#\n#Built by tools/build_meteorstorm_transforms_mtz.py\n"
    "maltego.client.version=4.5.0\n"
    "maltego.client.subtitle=\n"
    "maltego.pandora.version=1.4.2\n"
    "maltego.client.name=Maltego Community Edition\n"
    "maltego.mtz.version=1.0\n"
    "maltego.graph.version=1.2\n"
)


# Per-layer concrete entity types: mirrors APPENDIX_A in
# tools/build_meteorstorm_mtz.py. Kept locally so this script has no cross-
# module dependency; the entity-bundle build is the single source of truth and
# would fail loudly if these drifted (its validator catches missing IDs).
LAYER_ELEMENTS: dict[str, list[str]] = {
    "PCE": ["TE", "AQ", "AE", "OR", "DS"],
    "SEG": ["LA", "LI", "GR", "US", "AQ", "LO", "HI", "NE", "SP", "DE"],
    "SVC": ["CP", "DP", "HY"],
    "AST": ["HW", "FW", "SW", "DA", "SI", "HY"],
    "AN":  ["ATT", "IOC", "IOA", "THR", "DET", "RES"],
}


def layer_inputs(layer: str) -> list[str]:
    """All concrete entity IDs for one METEORSTORM layer."""
    return [f"meteorstorm.{layer}.{el}" for el in LAYER_ELEMENTS[layer]]


@dataclass
class Transform:
    transform_id: str          # internal id, e.g. meteorstorm.showparentpces
    local_name: str            # maltego-trx local command, e.g. showparentpces
    display_name: str          # UI label, e.g. "Show Parent PCE(s)"
    description: str
    input_entities: list[str]  # concrete entity types the transform accepts
    set_name: str = "METEORSTORM"


TRANSFORMS: list[Transform] = [
    Transform(
        "meteorstorm.showparentpces", "showparentpces",
        "Show Parent PCE(s)",
        "Materialize each PCE referenced in this Segment's parent field.",
        layer_inputs("SEG"),
    ),
    Transform(
        "meteorstorm.showparentsegments", "showparentsegments",
        "Show Parent Segment(s)",
        "Materialize each Segment referenced in this Service's parent field.",
        layer_inputs("SVC"),
    ),
    Transform(
        "meteorstorm.showparentservices", "showparentservices",
        "Show Parent Service(s)",
        "Materialize each Service referenced in this Asset's parent field.",
        layer_inputs("AST"),
    ),
    Transform(
        "meteorstorm.showanalytictargets", "showanalytictargets",
        "Show Targets",
        "Materialize every structural entity referenced in this Analytic's "
        "target_refs field.",
        layer_inputs("AN"),
    ),
    Transform(
        "meteorstorm.lookupsatellitepasses", "lookupsatellitepasses",
        "Lookup Satellite Passes (n2yo)",
        "Query n2yo.com for upcoming radio passes of this satellite over the "
        "observer location. Requires N2YO_API_KEY environment variable.",
        ["meteorstorm.Satellite"],
    ),
]


def transform_xml(t: Transform) -> str:
    inputs = "\n".join(
        f'      <Entity type="{escape(et)}" min="1" max="1"/>'
        for et in t.input_entities
    )
    return f'''<MaltegoTransform name="{t.transform_id}" displayName="{escape(t.display_name)}" abstract="false" template="false" visibility="public" description="{escape(t.description)}" author="METEORSTORM" requireDisplayInfo="false">
   <TransformAdapter>com.paterva.maltego.transform.protocol.v2api.LocalTransformAdapterV2</TransformAdapter>
   <Properties>
      <Fields>
         <Property name="transform.local.command" type="string" nullable="false" hidden="false" readonly="false" description="The command to execute" popup="false" abstract="false" visibility="public" auth="false" displayName="Command line">
            <SampleValue></SampleValue>
         </Property>
         <Property name="transform.local.parameters" type="string" nullable="true" hidden="false" readonly="false" description="The command parameters" popup="false" abstract="false" visibility="public" auth="false" displayName="Command parameters">
            <SampleValue></SampleValue>
         </Property>
         <Property name="transform.local.working-directory" type="string" nullable="true" hidden="false" readonly="false" description="The working directory" popup="false" abstract="false" visibility="public" auth="false" displayName="Working directory">
            <DefaultValue>/</DefaultValue>
            <SampleValue></SampleValue>
         </Property>
         <Property name="transform.local.debug" type="boolean" nullable="true" hidden="false" readonly="false" description="Show debug info" popup="false" abstract="false" visibility="public" auth="false" displayName="Show debug info.">
            <SampleValue>false</SampleValue>
         </Property>
      </Fields>
   </Properties>
   <InputConstraints>
{inputs}
   </InputConstraints>
   <OutputEntities/>
   <defaultSets>
      <Set name="{t.set_name}"/>
   </defaultSets>
   <StealthLevel>0</StealthLevel>
</MaltegoTransform>
'''


def transformsettings_xml(t: Transform) -> str:
    parameters = f"{PROJECT} local {t.local_name}"
    return f'''<TransformSettings enabled="true" disclaimerAccepted="false" showHelp="true" runWithAll="true" favorite="false">
   <Properties>
      <Property name="transform.local.command" type="string" popup="false">{escape(str(PYTHON))}</Property>
      <Property name="transform.local.parameters" type="string" popup="false">{escape(parameters)}</Property>
      <Property name="transform.local.working-directory" type="string" popup="false">{escape(str(WORKDIR))}</Property>
      <Property name="transform.local.debug" type="boolean" popup="false">false</Property>
   </Properties>
</TransformSettings>
'''


def server_xml() -> str:
    inner = "\n".join(f'      <Transform name="{t.transform_id}"/>' for t in TRANSFORMS)
    return f'''<MaltegoServer name="Local" enabled="true" description="Local transforms hosted on this machine" url="http://localhost">
   <LastSync>2026-05-13 00:00:00.000 UTC</LastSync>
   <Protocol version="0.0"/>
   <Authentication type="none"/>
   <Transforms>
{inner}
   </Transforms>
   <Seeds/>
</MaltegoServer>
'''


def set_xml(set_name: str, members: list[Transform]) -> str:
    inner = "\n".join(f'      <Transform name="{t.transform_id}"/>' for t in members)
    return f'''<TransformSet name="{escape(set_name)}" description="{escape(set_name)} transforms">
   <Transforms>
{inner}
   </Transforms>
</TransformSet>
'''


def main() -> None:
    # Sanity: the venv python must exist or every transform will fail silently
    # at right-click time. Fail loudly here instead.
    if not PYTHON.exists():
        raise SystemExit(
            f"venv python not found at {PYTHON}\n"
            f"Run: cd {PLUGIN_DIR} && python3 -m venv .venv && "
            f".venv/bin/pip install -r requirements.txt"
        )
    if not PROJECT.exists():
        raise SystemExit(f"project.py not found at {PROJECT}")

    # Group transforms by set so multi-set bundles (METEORSTORM + #maltegoforspace)
    # produce one TransformSets/<name>.set file per set.
    sets: dict[str, list[Transform]] = {}
    for t in TRANSFORMS:
        sets.setdefault(t.set_name, []).append(t)

    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("version.properties", VERSION_PROPS)
        z.writestr("Servers/Local.tas", server_xml())
        for set_name, members in sets.items():
            z.writestr(f"TransformSets/{set_name}.set", set_xml(set_name, members))
        for t in TRANSFORMS:
            z.writestr(
                f"TransformRepositories/Local/{t.transform_id}.transform",
                transform_xml(t),
            )
            z.writestr(
                f"TransformRepositories/Local/{t.transform_id}.transformsettings",
                transformsettings_xml(t),
            )

    print(
        f"wrote {OUT} ({OUT.stat().st_size} bytes, "
        f"{len(TRANSFORMS)} transforms across {len(sets)} set"
        f"{'' if len(sets) == 1 else 's'})"
    )
    print(f"  python:  {PYTHON}")
    print(f"  project: {PROJECT}")
    print(f"  workdir: {WORKDIR}")


if __name__ == "__main__":
    main()

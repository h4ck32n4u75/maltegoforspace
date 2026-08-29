"""Generate docs/METEORSTORM_Analyst_Setup_Guide.docx: a Word document that
walks an analyst through unpacking the deployment package, installing the
METEORSTORM suite into Maltego CE, and producing their first ETEN.

Reproducible from source: re-running regenerates the .docx. Edit the
build_doc() function to change content.

Requires python-docx (installed in .venv-build/).
"""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "METEORSTORM_Analyst_Setup_Guide.docx"


def _add_code_block(doc: Document, text: str) -> None:
    """Add a monospace shaded paragraph that reads like a terminal block."""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = "Courier New"
    run.font.size = Pt(10)
    # Light grey shading
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F2F2F2")
    pPr.append(shd)


def _add_kv_table(doc: Document, headers: tuple[str, str], rows: list[tuple[str, str]]) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=2)
    table.style = "Light Grid Accent 1"
    h0, h1 = table.rows[0].cells
    h0.text = headers[0]
    h1.text = headers[1]
    for r, (k, v) in enumerate(rows, start=1):
        table.rows[r].cells[0].text = k
        table.rows[r].cells[1].text = v


def _add_three_col_table(doc: Document, headers: tuple[str, str, str], rows: list[tuple[str, str, str]]) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=3)
    table.style = "Light Grid Accent 1"
    for i, h in enumerate(headers):
        table.rows[0].cells[i].text = h
    for r, row in enumerate(rows, start=1):
        for i, v in enumerate(row):
            table.rows[r].cells[i].text = v


def build_doc() -> Document:
    doc = Document()

    # Title page
    title = doc.add_heading("METEORSTORM Maltego Setup Guide for Analysts", level=0)
    sub = doc.add_paragraph()
    r = sub.add_run("Prometheus Plugin · METEORSTORM Suite · Version 1.0.1")
    r.italic = True
    r.font.size = Pt(11)
    doc.add_paragraph(
        "This guide walks an analyst through unpacking the deployment package, "
        "installing the METEORSTORM suite into Maltego Community Edition, and "
        "producing their first Enumerated Taxonomic Element Nomenclature on a "
        "graph. About fifteen minutes end-to-end on a system that already has "
        "Maltego CE and Python installed."
    )

    # ---- §1 Overview ----
    doc.add_heading("1. Overview", level=1)
    doc.add_paragraph(
        "The METEORSTORM Maltego suite installs a 30-entity taxonomy and five "
        "right-click transforms into Maltego Community Edition. Together they "
        "let an analyst decompose a converged platform: terrestrial, aquatic, "
        "aerial, orbital, deep-space: into a queryable graph, then auto-resolve "
        "PARENT and TARGET ontology with one click."
    )
    doc.add_paragraph("After setup, you can:")
    for line in [
        "Drag any of 30 Taxonomic Element Nomenclature (TEN) templates from the entity palette onto a graph.",
        "Create Enumerated TENs (ETENs) by assigning an ordinal and description on each instance.",
        "Right-click any structural entity to walk the parent ontology automatically.",
        "Open four pre-built sample scenarios (Maritime, Aerial, Orbital, Terrestrial) to see the data model worked out end-to-end.",
        "Query the public n2yo satellite-pass API as an OSINT pivot.",
    ]:
        doc.add_paragraph(line, style="List Bullet")

    # ---- §2 Prerequisites ----
    doc.add_heading("2. Prerequisites", level=1)
    _add_kv_table(doc, ("Component", "Requirement"), [
        ("Operating system", "Linux or macOS (Windows untested)"),
        ("Maltego CE", "4.11 or newer: https://www.maltego.com/downloads/"),
        ("Python", "3.10 or newer with the venv module"),
        ("Shell", "bash"),
        ("Disk", "~10 MB for the unpacked package and venv"),
        ("Network", "Internet access for pip during setup; n2yo.com if using the satellite transform"),
        ("Time", "About 15 minutes end-to-end"),
    ])

    # ---- §3 Install ----
    doc.add_heading("3. Install the METEORSTORM Suite", level=1)

    doc.add_heading("3.1 Unpack the deployment package", level=2)
    doc.add_paragraph("Unzip the deployment package somewhere stable on the same machine that runs Maltego:")
    _add_code_block(doc, "unzip deploymaltego.zip -d ~/maltego-meteorstorm\ncd ~/maltego-meteorstorm/deploymaltego")
    doc.add_paragraph("You should see:")
    _add_kv_table(doc, ("File", "Purpose"), [
        ("README.txt", "Package overview and full reference"),
        ("VERSION", "Release identifier"),
        ("setup.sh", "Installer script (run this in §3.2)"),
        ("entities.mtz", "Entity ontology: pre-built, imported into Maltego in §3.4"),
        ("transforms.mtz", "(generated by setup.sh) Transform registration with this machine's paths"),
        ("plugin/", "Python source the transforms run from"),
        ("docs/", "Reference: METEORSTORM_Quick_Guide.md (data model), this Setup Guide"),
        ("scenarios/", "Sample platform enumerations under project-NN/ subfolders; each has its own scenarios.yaml and graphs/"),
        ("build_transforms_mtz.py", "Invoked by setup.sh: no manual edits"),
    ])

    doc.add_heading("3.2 Run setup.sh", level=2)
    _add_code_block(doc, "./setup.sh")
    doc.add_paragraph(
        "This creates plugin/.venv/ (the Python runtime Maltego will invoke "
        "per right-click) and writes transforms.mtz with this machine's "
        "absolute paths baked into the local-transform definitions. Safe to "
        "re-run any time; it will not duplicate anything."
    )
    doc.add_paragraph("When it finishes you have two .mtz files at the package root: entities.mtz and transforms.mtz.")

    doc.add_heading("3.3 Clean prior METEORSTORM state (skip on a first install)", level=2)
    doc.add_paragraph(
        "If this Maltego instance has any older METEORSTORM entities or "
        "transforms, remove them before importing. The new release uses the "
        "TAG field name (older builds used ELEMENT); leftovers cause "
        "confusing duplicates in the palette."
    )
    for line in [
        "Launch Maltego CE.",
        "Top ribbon → Entities → Manage Entities. Filter by category METEORSTORM. Select every entity in the list and delete.",
        "Top ribbon → Transforms → Manage Local Transforms. Filter to METEORSTORM. Delete the transforms and the METEORSTORM transform set.",
        "Quit Maltego completely and relaunch it.",
    ]:
        doc.add_paragraph(line, style="List Number")

    doc.add_heading("3.4 Import entities.mtz", level=2)
    for line in [
        "In Maltego home → Import Config.",
        "Choose: Import config from file → Maltego file (.mtz).",
        "Browse to entities.mtz inside the unpacked deployment folder.",
        "The wizard shows 31 entities (30 TEN templates + 1 Satellite bonus) and 1 category (METEORSTORM). Tick everything, Next, Finish.",
    ]:
        doc.add_paragraph(line, style="List Number")

    doc.add_heading("3.5 Import transforms.mtz", level=2)
    for line in [
        "Maltego home → Import Config → Maltego file (.mtz).",
        "Browse to transforms.mtz (in the same folder as entities.mtz).",
        "The wizard shows: 1 server (Local), 1 transform set (METEORSTORM), 5 transforms: Show Parent PCE(s), Show Parent Segment(s), Show Parent Service(s), Show Targets, Lookup Satellite Passes (n2yo). Tick everything, Next, Finish.",
    ]:
        doc.add_paragraph(line, style="List Number")

    doc.add_heading("3.6 Verify the palette", level=2)
    doc.add_paragraph("Open a new graph (File → New). Find the Entity Palette panel on the left and filter to category METEORSTORM. You should see 31 entries, grouped by layer:")
    _add_three_col_table(doc, ("Layer", "Count", "Examples"), [
        ("PCE (Primary Capability Environment)", "5", "Terrestrial (PCE-TE), Aquatic, Aerial, Orbital, Deep Space"),
        ("SEG (Mission Segment)", "10", "Launch, Link, Ground, User, Aquatic, Low Altitude, High Altitude, Near Space, Space, Deep Space"),
        ("SVC (Service Plane)", "3", "Control Plane (SVC-CP), Data Plane, Hybrid"),
        ("AST (Asset)", "6", "Hardware (AST-HW), Firmware, Software, Data, Signal, Hybrid"),
        ("AN (Analytic Element)", "6", "Attack Path (AN-ATT), IOC, IOA, Threat, Detection Signature, Resilience Measure"),
        ("Satellite (suite bonus)", "1", "Used by the n2yo lookup transform"),
    ])
    doc.add_paragraph("If you see fewer than 31, open Entity Manager (Entities → Manage Entities) and filter to METEORSTORM. The Entity Manager count is the source of truth; the palette filter can hide entries.")

    # ---- §4 Using the Suite ----
    doc.add_heading("4. Using the Suite", level=1)

    doc.add_heading("4.1 Create your first ETEN", level=2)
    doc.add_paragraph(
        "Each of the 30 METEORSTORM entity types is a Taxonomic Element "
        "Nomenclature (TEN): a template with LAYER, TAG, and LABEL pre-set "
        "per Appendix A. To capture a specific instance on your platform "
        "(an Enumerated TEN, or ETEN), do this:"
    )
    for line in [
        "Drag the appropriate TEN entity from the palette onto your graph. Example: Hardware (AST-HW) for a hardware asset.",
        "The entity's main display value defaults to the ETEN with ordinal 00, for example AST:HW:Hardware:00. That string is what shows on the graph node and is what other entities reference in their PARENT / TARGET fields.",
        "In the property panel: LAYER, TAG, LABEL are already filled: do not change them.",
        "Set the ORDINAL field. Use 00 for the first instance of this TAG on your platform, 01 for the second, and so on. Ordinals are never reused. Also update the trailing digits in the Enumerated Taxonomic Element Nomenclature (ETEN) field so the displayed node label stays in sync, for example change AST:HW:Hardware:00 to AST:HW:Hardware:01.",
        "Set the DESCRIPTION field with operational scoping: what it is, where it is, the role it plays.",
        "Set the PARENT field (for SEG, SVC, AST) or TARGET fields (for AN) with the ETEN of the parent or target entity. Example for an Asset: SVC:CP:Control Plane:00.",
    ]:
        doc.add_paragraph(line, style="List Number")
    doc.add_paragraph(
        "The info icon next to LAYER, TAG, and LABEL shows the full per-layer "
        "Appendix A controlled vocabulary, so you can verify you picked the "
        "right starting template."
    )

    doc.add_heading("4.2 Auto-link transforms", level=2)
    doc.add_paragraph(
        "Once ETENs have their PARENT or TARGET fields populated, right-click "
        "any structural entity to walk the ontology automatically. Each "
        "transform reads the relevant field, materializes the referenced "
        "entities, and draws the edge on the graph."
    )
    _add_three_col_table(doc, ("Transform", "Input", "What it does"), [
        ("Show Parent PCE(s)", "Any Segment", "Reads the segment's parent field and materializes every referenced PCE."),
        ("Show Parent Segment(s)", "Any Service", "Reads the service's parent field and materializes every referenced Segment."),
        ("Show Parent Service(s)", "Any Asset", "Reads the asset's parent field and materializes the referenced Service."),
        ("Show Targets", "Any Analytic", "Reads target_refs and materializes every structural entity the analytic claim attaches to (TOE / TDM / TRE)."),
    ])

    doc.add_heading("4.3 n2yo Satellite Passes (optional)", level=2)
    doc.add_paragraph(
        "If you want satellite radio-pass lookups against the public "
        "n2yo.com API:"
    )
    for line in [
        "Register for a free API key at https://www.n2yo.com/api/.",
        "Drag a Satellite entity onto your graph. Defaults point at the ISS over a sample observer location, so you can run the transform without changing any fields.",
        "Paste your key into the n2yo.com API Key field in the property panel.",
        "Right-click → Lookup Satellite Passes (n2yo).",
        "A SatellitePasses entity appears with the satellite name, pass count, and azimuth fields in the Note.",
    ]:
        doc.add_paragraph(line, style="List Number")
    doc.add_paragraph(
        "If you prefer not to store the key on the entity, leave the field "
        "blank and export N2YO_API_KEY in the shell that launches Maltego: "
        "the transform falls back to that environment variable. Without a key "
        "in either place, the transform displays an informational message "
        "instead of crashing."
    )

    # ---- §5 Sample Scenarios ----
    doc.add_heading("5. Sample Scenarios", level=1)
    doc.add_paragraph(
        "Sample platform enumerations are organized under scenarios/ as "
        "numbered project folders. Each project contains a scenarios.yaml "
        "(the machine-readable platform decomposition) and a graphs/ "
        "subfolder with five pre-built .mtgx files: four single-scenario "
        "graphs plus a combined graph that shows all four side by side. "
        "Every graph is laid out as a PCE-to-AST tree with the structural "
        "ontology already drawn."
    )
    doc.add_paragraph(
        "Two projects ship with this release; both share the same content "
        "for now (project-00 is the baseline reference dataset; project-01 "
        "is the starting point to fork from when authoring a new platform)."
    )
    _add_three_col_table(doc, ("Graph file", "ETENs", "Scenario"), [
        ("maritime.mtgx", "7", "Maritime oil vessel platform (Aquatic PCE)."),
        ("aerial.mtgx", "13", "Tactical drone platform with ISR (Aerial PCE)."),
        ("orbital.mtgx", "10", "Dual GNSS + communications satellite (Orbital PCE, MEO and LEO)."),
        ("terrestrial.mtgx", "17", "Ground control with cross-domain data validation and SIEM (Terrestrial PCE)."),
        ("all_scenarios.mtgx", "47", "All four scenarios laid out side by side."),
    ])
    doc.add_paragraph("To open a graph in Maltego:")
    _add_code_block(doc, "Maltego → File → Open → scenarios/project-01/graphs/<name>.mtgx")
    doc.add_paragraph(
        "Once open, right-click any AST and run Show Parent Service(s); the "
        "Service node will already be on the graph, but the transform "
        "confirms the parent edge resolves correctly. Doing this on every "
        "layer from AST up to PCE walks the full structural ontology."
    )

    # ---- §6 Troubleshooting ----
    doc.add_heading("6. Troubleshooting", level=1)
    _add_kv_table(doc, ("Symptom", "Fix"), [
        ("Duplicate key warning on import",
         "An older METEORSTORM is still present. Follow §3.3 to wipe it, restart Maltego, and re-import."),
        ("Right-click transform does nothing",
         "Confirm setup.sh completed successfully and transforms.mtz was imported AFTER it ran. The transform .mtz contains absolute paths to plugin/.venv/bin/python: if you moved the unzipped folder after running setup.sh, re-run setup.sh and re-import transforms.mtz."),
        ("Property panel shows an Element field instead of Tag",
         "Stale entity from a prior import. Follow §3.3 to wipe METEORSTORM cleanly and re-import."),
        ("n2yo transform reports 'API key required'",
         "Paste your n2yo.com API key into the n2yo.com API Key field on the Satellite entity. Free key at https://www.n2yo.com/api/."),
        ("Palette shows fewer than 31 entities",
         "Open Entity Manager and check the actual count. If Entity Manager shows 31 but the palette shows fewer, it's a palette-filter issue (check active categories). If Entity Manager also shows fewer, the import wizard didn't tick everything: re-import and select all on the wizard's entity-list step."),
        ("Wrong Python version",
         "setup.sh requires python3 with the venv module. If 'python3 -m venv' fails, install the python3-venv package (Debian / Ubuntu / Kali) or equivalent."),
    ])

    # ---- §7 Reference ----
    doc.add_heading("7. Reference", level=1)
    doc.add_paragraph(
        "For the full data-model walkthrough: five layers, four identifier "
        "nomenclatures (TEN, ETEN, Ontology, Enumerated Ontology), and the "
        "complete Appendix A controlled vocabulary: see "
        "docs/METEORSTORM_Quick_Guide.md inside the deployment package."
    )
    doc.add_paragraph(
        "For sample data in machine-readable form, see scenarios/project-NN/"
        "scenarios.yaml. Each project folder contains the same four scenarios "
        "as its .mtgx graphs but in YAML: useful as input to your own "
        "tooling, or as a reference when enumerating a new platform. Fork "
        "project-01 into project-02 (and so on) when authoring a new dataset."
    )
    doc.add_paragraph(
        "Operational depth lives in the SCORP² Cookbook Series: Volume 0 "
        "(Foundations) develops the data model and the analytic method end "
        "to end; subsequent volumes develop each of the five functions; the "
        "Exercises volume develops the Systems Experimentation Integration "
        "phase."
    )

    return doc


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = build_doc()
    doc.save(OUT)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()

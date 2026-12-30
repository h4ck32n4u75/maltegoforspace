"""Makes a Maltego graph file (.mtgx) from a chain file (scenarios.yaml).

The same chain file always gives the same graph file, byte for byte.
"""
from __future__ import annotations

import hashlib
import os
import re
import zipfile
from html import escape
from pathlib import Path

from . import chain as ch, entities, layout, taxonomy as tx
from .chain import Node

CHAIN_GAP = 140.0
STRUCTURE_LINK, ANALYTIC_LINK = "#6B7780", "#B3261E"
_VERSION = ("#\n#Made by Maltego for Space\nmaltego.client.version=4.11.3\nmaltego.client.subtitle=\nmaltego.pandora.version=1.4.7\n"
            "maltego.client.name=Maltego Graph (Desktop)\nmaltego.mtz.version=1.1\nmaltego.graph.version=1.1\n")
_GRAPH = ("#\n#Made by Maltego for Space\nauthor=Maltego for Space\ncreated=2026-01-01 00\\:00\\:00.000 +0000\n"
          "modified=2026-01-01 00\\:00\\:00.000 +0000\n")


def arrange(nodes: list[Node], top: float = layout.MARGIN) -> tuple[list[layout.Item], float]:
    items = [layout.Item(n.key, n.eten.layer, n.eten.tag, n.short_name, n.refs) for n in nodes]
    label = max((tx.TARGET_NAME[n.target_type] for n in nodes if n.target_type), key=len, default="")
    height = layout.place(items, label, top)
    for n, i in zip(nodes, items):
        n.x, n.y = i.x, i.y
    return items, height


def _id(seed: str) -> str:
    n = int.from_bytes(hashlib.sha256(seed.encode()).digest(), "big")
    out = ""
    while n:
        n, r = divmod(n, 36)
        out = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + out
    return out[-13:].rjust(13, "0")


def link_id(a: str, b: str, label: str) -> str:
    """The same relation always has the same identity, so Maltego draws it one time. a and b are "chain|name"."""
    return _id(f"{a}>{b}>{label}")


def _prop(name: str, title: str, value: str, kind: str = "string") -> str:
    return (f'<mtg:Property displayName="{escape(title)}" hidden="false" name="{escape(name)}" nullable="true" readonly="false" '
            f'type="{kind}"><mtg:Value>{escape(value)}</mtg:Value></mtg:Property>')


def values(n: Node) -> dict[str, str]:
    """The fields of an element, by the names that Maltego uses."""
    return {n.eten.element.main_property: n.key, "short_name": n.short_name, "description": n.description, "layer": n.eten.layer,
            "tag": n.eten.tag, "label": n.eten.label, "ordinal": n.eten.ordinal, "parent": ",".join(n.parents), "target_type": n.target_type,
            "target_refs": ",".join(n.targets), "source": n.source, "phase": n.phase, "subsystem": n.subsystem, "chain": n.chain,
            "distributed": "Y" if len(n.parents) > 1 else "N"}


def _node_xml(n: Node, nid: str) -> str:
    s, v = entities.specs()[n.eten.element.type_id], values(n)
    props = "".join(_prop(f.name, f.title, v.get(f.name, "")) for f in s.all_fields)
    return (f'<node id="{nid}"><data key="d0"><mtg:MaltegoEntity id="{_id(f"{n.chain}|{n.key}")}" type="{s.type_id}">'
            f"<mtg:Properties>{props}</mtg:Properties></mtg:MaltegoEntity></data>"
            f'<data key="d1"><mtg:EntityRenderer><mtg:Position x="{n.x:.1f}" y="{n.y:.1f}"/></mtg:EntityRenderer></data></node>')


def _link_xml(eid: str, a: str, b: str, label: str, show: bool, identity: str) -> str:
    # Show Label: 0 follows the setting of the program, 1 always shows, 2 never shows.
    # Maltego draws the label of a manual link only from this field (error 223)
    props = (_prop("maltego.link.manual.type", "Label", label) + _prop("maltego.link.show-label", "Show Label", "1" if show else "2", "int")
             + _prop("maltego.link.is_reversed", "Reversed", "false", "boolean")
             + _prop("maltego.link.color", "Color", ANALYTIC_LINK if show else STRUCTURE_LINK, "color")
             + _prop("maltego.link.style", "Style", "1" if show else "0", "int")
             + _prop("maltego.link.thickness", "Thickness", "2" if show else "1", "int"))
    return (f'<edge id="{eid}" source="{a}" target="{b}"><data key="d2"><mtg:MaltegoLink id="{identity}" '
            f'type="maltego.link.manual-link"><mtg:Properties>{props}</mtg:Properties></mtg:MaltegoLink></data>'
            f'<data key="d3"><mtg:LinkRenderer/></data></edge>')


def graphml(nodes: list[Node], part: bool = False) -> str:
    """part: the picture has only some elements of a chain. Each one keeps its fields, and only the relations inside the picture are drawn."""
    ids = {(n.chain, n.key): f"n{i}" for i, n in enumerate(nodes)}
    links = []
    for n in nodes:
        me = ids[n.chain, n.key]
        # The arrow goes from the parent to the child, so that it follows the reading order.
        links += [(ids[n.chain, p], me, "contains", False, link_id(f"{n.chain}|{p}", f"{n.chain}|{n.key}", "contains")) for p in n.parents if not part or (n.chain, p) in ids]
        name = tx.TARGET_NAME[n.target_type] if n.targets else ""
        links += [(me, ids[n.chain, t], name, True, link_id(f"{n.chain}|{n.key}", f"{n.chain}|{t}", name)) for t in n.targets if not part or (n.chain, t) in ids]
    return ("<?xml version='1.0' encoding='UTF-8'?>\n"
            '<graphml xmlns="http://graphml.graphdrawing.org/xmlns" xmlns:mtg="http://maltego.paterva.com/xml/mtgx">\n'
            '<VersionInfo createdBy="Maltego for Space" subtitle="" version="1.0"/>\n'
            '<key attr.name="MaltegoEntity" for="node" id="d0"/>\n<key for="node" id="d1" yfiles.type="nodegraphics"/>\n'
            '<key attr.name="MaltegoLink" for="edge" id="d2"/>\n<key for="edge" id="d3" yfiles.type="edgegraphics"/>\n'
            '<graph edgedefault="directed" id="G">\n'
            + "\n".join(_node_xml(n, ids[n.chain, n.key]) for n in nodes) + "\n"
            + "\n".join(_link_xml(f"e{i}", *l) for i, l in enumerate(links)) + "\n</graph>\n</graphml>\n")


def _write_zip(path: Path, files: dict[str, str | bytes]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))   # a fixed date keeps the file repeatable
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, data)


def _definitions(type_ids) -> dict[str, str | bytes]:
    out: dict[str, str | bytes] = {}
    for t in sorted(type_ids):
        s = entities.specs()[t]
        out[f"Entities/{t}.entity"] = entities.to_xml(s)
        out.update(entities.icon_files(s))
    return out


def write_graph(path: Path, nodes: list[Node]) -> None:
    _write_zip(path, {"version.properties": _VERSION, "Graphs/Graph1.graphml": graphml(nodes), "Graphs/Graph1.properties": _GRAPH,
                      **_definitions({n.eten.element.type_id for n in nodes})})


def write_configuration(path: Path) -> None:
    """All entity types and icons in one file, for File, Import, Import Configuration in Maltego."""
    groups = sorted({s.group for s in entities.specs().values()})
    _write_zip(path, {"version.properties": _VERSION,
                      **{f"EntityCategories/{g.lower().replace(' ', '_')}.category": f'<EntityCategory name="{escape(g)}"/>' for g in groups},
                      **_definitions(entities.specs())})


def file_name(chain_name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "-", chain_name).strip(" .").lower() + ".mtgx"


def write_chain(c: ch.Chain, out: Path) -> tuple[Path, list[layout.Item]]:
    boxes, _ = arrange(c.nodes)
    p = out / file_name(c.name)
    write_graph(p, c.nodes)
    return p, boxes


def write_new(c: ch.Chain) -> Path:
    """Writes the chain in the graph folder of the user. It never replaces a file."""
    ch.must_be_good(c)
    out = Path(os.environ.get("MFS_GRAPHS", "~/Maltego for Space")).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    stem, n = file_name(c.name)[:-5], 1
    while (p := out / (f"{stem}.mtgx" if n == 1 else f"{stem} {n}.mtgx")).exists():
        n += 1
    arrange(c.nodes)
    write_graph(p, c.nodes)
    return p


def build(chain_file: Path, out: Path) -> list[tuple[Path, list[layout.Item]]]:
    """One graph for each chain, and one with all chains if there are two or more."""
    chains = [ch.must_be_good(c) for c in ch.read_file(chain_file)]
    if len({c.name for c in chains}) != len(chains):
        raise ValueError(f"{chain_file}: two chains have the same name")
    done, every, items, top = [], [], [], layout.MARGIN
    for c in chains:
        done.append(write_chain(c, out))
        if len(chains) > 1:
            boxes, h = arrange(c.nodes, top)
            top += h + CHAIN_GAP
            every += c.nodes
            items += boxes
    if every:
        p = out / "all_scenarios.mtgx"
        write_graph(p, every)
        done.append((p, items))
    return done

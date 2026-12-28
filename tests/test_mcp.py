"""The MCP server, through a real client over standard input and output, and the two Maltego actions that belong to it."""
import asyncio
import json
import os
import sys
from pathlib import Path

import pytest

from mfs import chain as ch, graphfile, proposals, tools

ROOT = Path(__file__).resolve().parent.parent
FUNCTIONS = {"describe_element", "check_graph", "read_graph", "search_misp", "get_misp_event", "get_incident_chain", "satellite_passes", "compare_satellites",
             "check_past_passes", "close_approaches", "space_weather",
             "propose_elements", "write_graph_file", "open_incident", "next_step", "submit_step"}


def big():
    return next(c for c in ch.library().values() if len(c.nodes) > 10)


def new_threat(c, ordinal="77"):
    asset = next(n for n in c.nodes if n.eten.layer == "AST")
    return {"name": f"AN:THR:Threat:{ordinal}", "short_name": "Supplier account abuse", "description": "Test.", "targets": [asset.key]}


def client(calls, *args):
    """Starts `mfs mcp` as Claude Code does, and gives the tools and (is_error, text) of each call."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def go():
        p = StdioServerParameters(command=sys.executable, args=["-W", "ignore", "-m", "mfs", "mcp", *args], cwd=str(ROOT), env=dict(os.environ))
        async with stdio_client(p) as (r, w), ClientSession(r, w) as s:
            await s.initialize()
            t = await s.list_tools()
            out = []
            for name, a in calls:
                x = await s.call_tool(name, a)
                out.append((x.is_error, x.content[0].text))
            return t.tools, out
    return asyncio.run(asyncio.wait_for(go(), 60))


@pytest.fixture(autouse=True)
def empty():
    for p in proposals.waiting():
        proposals.close(p["id"], [])


def test_a_client_reads_checks_and_proposes(tmp_path):
    c = big()
    f = graphfile.write_new(c)
    t, r = client([("describe_element", {"name": "SEG-GR"}), ("read_graph", {"source": str(f)}), ("check_graph", {"source": c.name}),
                   ("propose_elements", {"chain": c.name, "elements": [new_threat(c)], "reason": "A test."}),
                   ("propose_elements", {"chain": c.name, "elements": [{**new_threat(c), "targets": ["AST:HW:Hardware:88"]}], "reason": "x"}),
                   ("search_misp", {"words": "x"}), ("read_graph", {"source": "/etc/passwd"}), ("write_graph_file", {"chain": c.name})])
    assert {x.name for x in t} == FUNCTIONS
    assert all(x.description for x in t)
    assert not r[0][0] and "definition" in r[0][1]
    assert len(json.loads(r[1][1])["chains"][0]["elements"]) == len(c.nodes)
    assert json.loads(r[2][1])[0]["elements"] == len(c.nodes)
    assert not r[3][0] and [p["chain"] for p in proposals.waiting()] == [c.name]
    assert r[4][0] and "is not in the chain" in r[4][1]
    assert r[5][0] and "Connect to MISP" in r[5][1]
    assert r[6][0] and "No chain has the name" in r[6][1]
    new = Path(json.loads(r[7][1])["file"])
    assert new.is_file() and new != f, "a file was replaced"


def test_the_skill_files_are_resources_and_prompts():
    from mfs import mcp_server, skills

    async def go():
        s = mcp_server.server()
        return [str(r.uri) for r in await s.list_resources()], [p.name for p in await s.list_prompts()], await s.read_resource("skill://maltego-for-space/chain-reviewer"), await s.get_prompt("05-adversary-management", {})
    uris, prompts, text, prompt = asyncio.run(go())
    assert uris == [f"skill://maltego-for-space/{n}" for n in skills.ALL] and prompts == list(skills.ALL)
    assert skills.read("chain-reviewer") in [x.content for x in text] and prompt.messages[0].content.text == skills.read("05-adversary-management")


def test_no_function_sends_or_deletes():
    names = {f.__name__ for f in tools.functions()}
    assert names == FUNCTIONS and not any(w in n for n in names for w in ("send", "delete", "publish", "add_"))


def test_tlp_marks():
    c = big()
    for mark, amber, good in (("RED", True, False), ("AMBER", False, False), ("AMBER+STRICT", False, False), ("AMBER", True, True), ("CLEAR", False, True)):
        proposals.share([ch.Chain("My chain", c.nodes, f"TLP:{mark}")], [], False)
        read = next(f for f in tools.functions(amber) if f.__name__ == "read_graph")
        if good:
            assert "My chain" in read("shared")
        else:
            with pytest.raises(tools.ToolError):
                read("shared")
    proposals.share([], [{"type": "MISP Event", "value": "x", "tlp": "red"}], True)
    with pytest.raises(tools.ToolError):
        next(f for f in tools.functions(True) if f.__name__ == "read_graph")("shared")


def test_share_and_accept(maltego):
    c = big()
    sat = ("meteorstorm.Satellite", {"properties.satellite": "ISS", "id": "25544", "observer_lat": "12.345"})
    (service_state := Path(os.environ["MFS_STATE"]) / "shared-graph.json").unlink(missing_ok=True)
    r = maltego.run("share_graph", [*c.nodes, sat])
    assert "Stopped" in r["text"] and not service_state.exists()
    yes = {"yes": True}
    r = maltego.run("share_graph", [*c.nodes, sat], answers=[yes, yes])
    assert "Shared" in r["text"] and "12.345" not in service_state.read_text()
    assert len(proposals.shared()["chains"][0]["elements"]) == len(c.nodes)

    assert "No proposal" in maltego.run("accept_proposed", c.nodes[:1])["text"]
    propose = next(f for f in tools.functions(True) if f.__name__ == "propose_elements")
    propose(c.name, [new_threat(c, "77"), new_threat(c, "78")], "Two tests.")
    r = maltego.run("accept_proposed", c.nodes)
    assert not r["entities"] and len(proposals.waiting()) == 1
    r = maltego.run("accept_proposed", c.nodes, answers=[{"elements": {"AN:THR:Threat:77": True}}])
    added = [e for e in r["entities"] if e["type"] == "meteorstorm.AN.THR"]
    assert len(added) == 1 and "Accepted by you" in added[0]["props"]["origin"] and len(r["links"]) == 1
    assert [e["name"] for p in proposals.waiting() for e in p["elements"]] == ["AN:THR:Threat:78"]
    assert ch.find(c.name).get("AN:THR:Threat:77")
    with pytest.raises(tools.ToolError):
        propose(c.name, [new_threat(c, "77")], "again")

"""The tests use their own state folder and port, never those of the user."""
import atexit
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
os.environ["MFS_STATE"] = tempfile.mkdtemp(prefix="mfs-test-")
os.environ["MFS_GRAPHS"] = tempfile.mkdtemp(prefix="mfs-graphs-")
for _d in (os.environ["MFS_STATE"], os.environ["MFS_GRAPHS"]):
    atexit.register(shutil.rmtree, _d, ignore_errors=True)     # the tests leave no files behind
os.environ["PYTHON_KEYRING_BACKEND"] = "keyring.backends.null.Keyring"     # the tests never use the password store of the user
os.environ["MFS_MALTEGO"] = "/bin/true"     # the tests never open a file in the Maltego of the user
with socket.socket() as _s:
    _s.bind(("127.0.0.1", 0))
    os.environ["MFS_PORT"] = str(_s.getsockname()[1])


class Client:
    """Runs an action with the same requests as Maltego."""

    def __init__(self):
        from mfs import certificate, service
        self.base, self.tls = service.base_url(), certificate.client_context(service.STATE)

    def call(self, path, body=None, method=None):
        r = urllib.request.Request(self.base + path, None if body is None else json.dumps(body).encode(), {
            "Content-Type": "application/json", "Maltego-Client-Capabilities": "promptBase,choiceControlType,multiChoiceControls,inputConstraints",
            "User-Agent": "Maltego Desktop/4.15.0"}, method=method)
        with urllib.request.urlopen(r, timeout=30, context=self.tls) as a:
            t = a.read()
            return json.loads(t) if t else None

    def run(self, name, nodes, links=(), answers=None, settings=(), graph="graph-of-the-test", limit=255):
        """nodes: elements of a chain, or (type, fields). Returns entities, links, updates and messages."""
        from mfs import entities, graphfile
        rows = []
        for i, n in enumerate(nodes):
            t, v = n if isinstance(n, tuple) else (n.eten.element.type_id, graphfile.values(n))
            rows.append({"id": f"in{i}", "type": t, "valueRef": entities.specs()[t].value.name if t in entities.specs() else next(iter(v)),
                         "properties": [{"name": k, "displayName": k, "type": "STRING", "value": str(x)} for k, x in v.items()]})
        g = {"entities": rows, "links": [{"id": f"l{i}", "sourceId": f"in{a}", "targetId": f"in{b}", "properties": []} for i, (a, b) in enumerate(links)]}
        kinds = {}
        for r in rows:
            kinds[r["type"]] = kinds.get(r["type"], 0) + 1
        body = {"input": {"metadata": {"entitiesTypesStat": kinds, "entitiesTotalCount": len(rows)}, "graph": g},
                "transformSettings": list(settings), "limit": limit,
                "transformRunExecutionContext": {"graphId": graph, "runSource": "SET", "sourceName": "test"}}
        path = f"/transforms/meteorstorm.{name}/run"
        res = self.call(path, body)["result"]
        run, seen, prompts = res["runId"], 0, []
        out = {"entities": [], "links": [], "updates": [], "messages": [], "prompts": prompts}
        end = time.time() + 300   # a busy computer needs longer
        while time.time() < end:
            res = self.call(f"{path}/{run}/results?eventPointer={seen}&eventLimit=200")["result"]
            for e in res["events"]:
                seen += 1
                d = e["data"]
                k = d["inputType"]
                if k == "ENTITY":
                    x = d["entity"]
                    x["props"] = {p["name"]: p["value"] for p in x.get("properties") or []}
                    out["updates" if d["eventType"] == "UPDATE" else "entities"].append(x)
                elif k == "LINK":
                    if d["eventType"] == "ADD":
                        out["links"].append((d["link"]["sourceId"], d["link"]["targetId"]))
                elif k == "STATUS_MESSAGE":
                    out["messages"].append(d["statusMessage"]["text"])
                else:
                    prompts.append(d)
                    a = (answers or []).pop(0) if answers else None
                    self.call(f"{path}/{run}/prompts/{d['id']}", {"reason": "COMPLETED" if a is not None else "CANCELLED", "result": a or {}})
            if res["state"] in ("COMPLETED", "FINISHED", "FAILED", "CANCELED", "TIMED_OUT") and not res["events"]:
                break
            time.sleep(0.03)
        out["state"], out["text"] = res["state"], "\n".join(out["messages"])
        return out


@pytest.fixture(scope="session")
def maltego():
    from mfs import service
    out = Path(os.environ["MFS_STATE"]) / "service-of-the-test.log"       # a pipe that nobody reads fills up and stops the service
    p = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "mfs", "service"], cwd=ROOT, stdout=out.open("w"), stderr=subprocess.STDOUT, text=True)
    for _ in range(80):
        if service.status(1) or p.poll() is not None:
            break
        time.sleep(0.2)
    if p.poll() is not None:
        raise RuntimeError(out.read_text()[-3000:])
    yield Client()
    p.terminate()
    p.wait(10)

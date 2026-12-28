"""A simulated MISP on this computer, for tests only. It has the endpoints that the product uses, and answers in the format of MISP:
numbers are strings, texts are trimmed, a key that only reads gets 403. It keeps what it gets, and has no function to publish.
The second organisation gets an event, an object and an attribute only if its distribution permits it, as in MISP."""
import json
import re
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

READ, WRITE, OTHER = "r" * 40, "w" * 40, "o" * 40            # not real keys. OTHER reads only, for a second organisation


class SimulatedMisp(ThreadingHTTPServer):
    def __init__(self, version=3, clusters=()):
        super().__init__(("127.0.0.1", 0), Handler)
        self.events, self.clusters, self.version, self.writes = {}, list(clusters), version, 0
        threading.Thread(target=self.serve_forever, daemon=True).start()

    @property
    def url(self):
        return f"http://127.0.0.1:{self.server_address[1]}"

    def keep(self, e):
        n = str(len(self.events) + 1)
        tag = lambda t: {"id": "1", "name": t["name"], "colour": "#000000"}
        attribute = lambda a: {"id": "1", "type": a["type"], "category": a.get("category", "Other"), "uuid": a.get("uuid") or str(uuid.uuid4()), "value": str(a["value"]).replace("\r\n", "\n").strip(),
                               "comment": a.get("comment", ""), "to_ids": bool(a.get("to_ids")), "distribution": str(a.get("distribution", 5)),
                               **({"object_relation": a["object_relation"]} if a.get("object_relation") else {}), **({"Tag": [tag(t) for t in a["Tag"]]} if a.get("Tag") else {})}
        out = {"id": n, "uuid": e.get("uuid") or str(uuid.uuid4()), "info": e["info"].strip(), "date": e.get("date", "2026-12-01"), "timestamp": str(int(time.time()) + len(self.events)), "published": False,
               "distribution": str(e.get("distribution", 0)), "Orgc": {"id": "1", "name": "Test organisation"}, "Tag": [tag(t) for t in e.get("Tag") or []], "Attribute": [attribute(a) for a in e.get("Attribute") or []],
               "Object": [{"id": "1", "name": o["name"], "uuid": o["uuid"], "distribution": str(o.get("distribution", 5)), "Attribute": [attribute(a) for a in o["Attribute"]],
                           "ObjectReference": [{"id": "1", "referenced_uuid": r["referenced_uuid"], "relationship_type": r["relationship_type"]} for r in o.get("ObjectReference") or []]} for o in e.get("Object") or []],
               "Galaxy": []}
        for c in self.clusters:
            if c["tag_name"] in [t["name"] for t in out["Tag"]]:
                out["Galaxy"].append({"name": "Incidents", "type": c["type"], "GalaxyCluster": [c]})
        self.events[n] = out
        return out


def for_other(e):
    if e["distribution"] == "0":
        return None
    part = lambda rows: [a for a in rows if a["distribution"] != "0"]
    return e | {"Attribute": part(e["Attribute"]), "Object": [o | {"Attribute": part(o["Attribute"])} for o in part(e["Object"])]}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.answer(None)

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.answer(json.loads(raw or b"{}"))

    def answer(self, d):
        s, key = self.server, self.headers.get("Authorization")
        p = self.path.strip("/").split("?")[0]
        if key not in (READ, WRITE, OTHER):
            return self.out(403, {"name": "Authentication failed.", "message": "Authentication failed.", "url": self.path})
        events = {n: x for n, e in s.events.items() if (x := for_other(e) if key == OTHER else e)}
        role = {"id": "1", "name": "Test", "perm_add": key == WRITE, "perm_publish": False, "perm_auth": True}
        if p == "servers/getVersion":
            return self.out(200, {"version": "2.5.20", "pymisp_recommended_version": "2.5.20", "perm_sync": False})
        if p.startswith("servers/getPyMISPVersion"):
            return self.out(200, {"version": "2.5.20"})
        if p.startswith("users/view/me"):
            return self.out(200, {"User": {"id": "1", "email": "test@example.org", "org_id": "1", "role_id": "1"}, "Role": role, "Organisation": {"id": "1", "name": "Test organisation"}, "UserSetting": []})
        if p == "auth_keys/index":
            return self.out(200, [{"AuthKey": {"id": "1", "authkey_start": k[:4], "authkey_end": k[-4:], "read_only": k == READ}} for k in (READ, WRITE)])
        if p == "taxonomies/index":
            return self.out(200, [{"Taxonomy": {"id": "1", "namespace": "meteorstorm", "version": str(s.version), "enabled": True}, "total_count": 1}] if s.version else [])
        if p.startswith("galaxies/index") or p == "galaxies":
            return self.out(200, [{"Galaxy": {"id": str(i), "type": t, "name": t}} for i, t in enumerate(dict.fromkeys(c["type"] for c in s.clusters), 1)])
        if m := re.fullmatch(r"galaxy_clusters/index/(\d+)", p):
            w = (d or {}).get("searchall", "").lower()
            return self.out(200, [{"GalaxyCluster": c} for c in s.clusters if w in json.dumps(c).lower()])
        if m := re.fullmatch(r"galaxy_clusters/view/([\w-]+)", p):
            c = next((c for c in s.clusters if m[1] in (c["uuid"], c["id"])), None)
            return self.out(200, {"GalaxyCluster": c}) if c else self.out(404, {"message": "Invalid galaxy cluster"})
        if p.startswith("events/add"):
            if key != WRITE:
                return self.out(403, {"name": "You do not have permission to use this functionality.", "url": self.path})
            s.writes += 1
            return self.out(200, {"Event": s.keep(d.get("Event", d))})
        if m := re.fullmatch(r"events/view/([\w-]+)", p):
            e = next((e for e in events.values() if m[1] in (e["id"], e["uuid"])), None)
            return self.out(200, {"Event": e}) if e else self.out(404, {"message": "Invalid event"})
        if p == "events/restSearch":
            w, v = str(d.get("searchall") or "").strip("%").lower(), d.get("value")
            hit = lambda e: (not w or w in json.dumps(e, ensure_ascii=False).lower()) and (not d.get("tags") or any(t.strip("%").lower() in x["name"].lower() for t in d["tags"] for x in e["Tag"])) and (d.get("date_from") or d.get("from") or "") <= e["date"] <= (d.get("date_to") or d.get("to") or "9999") and (not v or any(a["value"] == v for o in [e, *e["Object"]] for a in o["Attribute"]))
            return self.out(200, {"response": [{"Event": {k: x for k, x in e.items() if k not in ("Object", "Attribute")} if d.get("metadata") else e} for e in events.values() if hit(e)]})
        self.out(404, {"message": f"The simulated MISP does not have {self.path}"})

    def out(self, code, d):
        raw = json.dumps(d).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *a):
        pass

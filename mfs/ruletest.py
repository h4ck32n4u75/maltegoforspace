"""Tests the ES|QL query of a detection rule on synthetic logs, in an Elasticsearch on this computer.

The address is the setting rule_test.url (mfs rule-test ADDRESS). Without it the rule is marked "not tested".
Only an own index with the name mfs-synthetic-... is made. It is deleted after the test."""
from __future__ import annotations

import datetime as dt
import json
import re
import secrets

from . import settings
from .texts import T

KINDS = ("keyword", "long", "double", "boolean", "date", "ip")
MOST = 3000


def address() -> str:
    from .providers import _loopback
    u = str((settings.read().get("rule_test") or {}).get("url") or "").rstrip("/")
    return u if u and _loopback(u) else ""


def expand(rows: list[dict]) -> list[dict]:
    """A log row with a count makes many rows: {n} is the number of the row, and @timestamp moves by step_seconds."""
    out = []
    for r in rows:
        for n in range(max(1, int(r["count"]))):
            if len(out) >= MOST:
                raise ValueError(f"the synthetic logs have more than {MOST} rows.")
            d = json.loads(r["row"].replace("{n}", str(n)))
            if not isinstance(d, dict):
                raise ValueError("each synthetic log row is a JSON object.")
            if d.get("@timestamp"):
                t = dt.datetime.fromisoformat(str(d["@timestamp"]).replace("Z", "+00:00")) + dt.timedelta(seconds=n * int(r["step_seconds"]))
                d["@timestamp"] = t.isoformat().replace("+00:00", "Z")
            out.append(d | {"synthetic": True})
    return out


def faults(query: str, fields: list[dict], alert: list[dict], normal: list[dict]) -> list[str]:
    """What is wrong before a test."""
    out = []
    if re.search(r"\bNOW\s*\(", query, re.I):
        out.append("the query does not use NOW(), so that it can be tested on logs with fixed times.")
    if re.search(r"\b(ENRICH|LOOKUP\s+JOIN|FORK|INLINESTATS)\b", query, re.I) or len(re.findall(r"\bFROM\b", re.sub(r'"[^"]*"', "", query), re.I)) != 1:
        out.append("the query reads one index only.")
    names = {f["name"] for f in fields} | {"synthetic"}
    try:
        for d in expand(alert) + expand(normal):
            if more := set(d) - names:
                out.append(f"the log rows have fields that are not in log_fields: {', '.join(sorted(more))}.")
                break
            if "@timestamp" in query and not d.get("@timestamp"):      # without a time, all rows are in one group and the time limit is not tested
                out.append("the query uses @timestamp, so each log row has an @timestamp, for example 2026-01-01T00:00:00Z.")
                break
    except (ValueError, TypeError, OverflowError) as e:
        out.append(f"a synthetic log row cannot be read: {str(e)[:160]}")
    if not alert or not normal:
        out.append("the test has log rows that must give an alert, and log rows that must not.")
    return out


def run(query: str, fields: list[dict], alert: list[dict], normal: list[dict]) -> dict:
    """good: None without a test, else True or False. text: the result for the user and the model."""
    import httpx
    base = address()
    if not base:
        return {"good": None, "text": T("rule_not_tested")}
    index = f"mfs-synthetic-{secrets.token_hex(6)}"
    q = re.sub(r"\bFROM\s+[^|\n]+?(?=\s*(?:\||\n|$|METADATA\b))", f"FROM {index}", query, count=1, flags=re.I)
    try:
        with httpx.Client(base_url=base, timeout=30) as c:
            version = c.get("/").json()["version"]["number"]
            r = c.put(f"/{index}", json={"settings": {"number_of_shards": 1, "number_of_replicas": 0},
                                         "mappings": {"_meta": {"synthetic": True}, "dynamic": "strict", "subobjects": False, "properties": {f["name"]: {"type": f["type"]} for f in fields} | {"synthetic": {"type": "boolean"}}}})
            if r.status_code >= 400:
                return {"good": False, "text": "the log fields are not accepted: " + _why(r)}
            try:
                seen = []
                for rows in (expand(normal), expand(alert)):
                    b = c.post(f"/{index}/_bulk?refresh=true", content="".join('{"create":{}}\n' + json.dumps(d) + "\n" for d in rows), headers={"Content-Type": "application/x-ndjson"})
                    if b.status_code >= 400 or b.json().get("errors"):
                        return {"good": False, "text": "a synthetic log row does not fit its fields: " + b.text[:300]}
                    a = c.post("/_query", json={"query": q})
                    if a.status_code >= 400:
                        return {"good": False, "text": "Elasticsearch refused the query: " + _why(a).replace(index, "index")}
                    seen.append(len(a.json().get("values") or []))
            finally:
                c.delete(f"/{index}")
    except (httpx.HTTPError, KeyError, ValueError):
        return {"good": None, "text": T("rule_not_tested")}
    if seen[0]:
        return {"good": False, "text": f"the query gives {seen[0]} result(s) on the logs that must not give an alert."}
    if not seen[1]:
        return {"good": False, "text": "the query gives no result on the logs that must give an alert."}
    return {"good": True, "text": T("rule_tested", alerts=seen[1], bad=len(expand(alert)), normal=len(expand(normal)), version=version)}


def _why(r) -> str:
    try:
        e = r.json()["error"]
        return str(e.get("reason") or e)[:500]
    except (ValueError, KeyError, AttributeError):
        return f"code {r.status_code}"

"""The connection to MISP, through PyMISP.

The key misp-read is used for all reading. The key misp-write is used only to add one draft event.
There is no function that publishes, changes or deletes an event. Text from MISP is data: it is only shown.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import socket
import ssl
import warnings
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from . import chain as ch, keystore, scor, settings, taxonomy as tx

OBJECT = "meteorstorm-element"
TEMPLATE_UUID = "5b0f5d0e-6f0a-4c39-9a51-3d6d2c8e7a10"
TLP = ("clear", "green", "amber", "amber+strict", "red")
_FIELDS = {"eten": "eten", "chain": "chain", "short-name": "short_name", "description": "description", "target-type": "target_type",
           "source": "source", "phase": "phase", "subsystem": "subsystem"}


class MispError(ValueError):
    """The reason, for the user."""


@dataclass
class Record:
    kind: str                # event or incident
    title: str
    uuid: str
    number: str = ""
    date: str = ""
    organisation: str = ""
    tlp: str = ""
    published: str = ""
    tags: list[str] = field(default_factory=list)


# --- connection ------------------------------------------------------------

def address(text: str) -> str:
    u = urlsplit(text.strip() if "://" in text else "https://" + text.strip())
    if u.scheme != "https" or not u.hostname or u.username or u.query:
        raise MispError("The MISP address must start with https:// and must not hold a name, a password or a key.")
    return f"https://{u.netloc}{u.path.rstrip('/')}"


def certificate_of(url: str) -> tuple[str, bool]:
    """The fingerprint of the server, and whether this computer trusts it already."""
    u = urlsplit(url)
    where = (u.hostname, u.port or 443)
    try:
        with socket.create_connection(where, 8) as s, ssl._create_unverified_context().wrap_socket(s, server_hostname=u.hostname) as t:
            print_ = hashlib.sha256(t.getpeercert(True)).hexdigest()
        try:
            with socket.create_connection(where, 8) as s, ssl.create_default_context().wrap_socket(s, server_hostname=u.hostname):
                return print_, True
        except ssl.SSLError:
            return print_, False
    except OSError as e:
        raise MispError(f"MISP does not answer at {url} ({type(e).__name__}). Is it started?") from None


def _pinned(fingerprint: str):
    """Accepts one certificate only: the one that the user approved."""
    from requests.adapters import HTTPAdapter

    class Pinned(HTTPAdapter):
        def init_poolmanager(self, *a, **k):
            super().init_poolmanager(*a, assert_fingerprint=fingerprint, **k)
    return Pinned()


def connect(write: bool = False):
    s = settings.read().get("misp") or {}
    if not s.get("url"):
        raise MispError("MISP is not connected. Run the action Connect to MISP first.")
    name = "misp-write" if write else "misp-read"
    try:
        key = keystore.get(name)
    except keystore.KeyStoreError as e:
        raise MispError(str(e)) from None
    if not key:
        raise MispError(f"No {'second ' if write else ''}MISP key is stored. Type this in a terminal: ~/.local/bin/mfs key set {name}")
    logging.getLogger("pymisp").setLevel(logging.CRITICAL)
    warnings.filterwarnings("ignore", message="Unverified HTTPS request")
    warnings.filterwarnings("ignore", module="pymisp")
    from pymisp import PyMISP, PyMISPError
    pin = s.get("fingerprint")
    try:
        return PyMISP(s["url"], key, ssl=not pin, tool="maltego-for-space", timeout=30, https_adapter=_pinned(pin) if pin else None)
    except (PyMISPError, OSError) as e:
        t = str(e)
        if "ingerprint" in t:
            raise MispError("The certificate of MISP changed. If you expect this, run Connect to MISP again.") from None
        if "403" in t or "uthentication" in t:
            raise MispError(f"MISP refused the key {name}. Store the correct one: ~/.local/bin/mfs key set {name}") from None
        raise MispError(f"MISP does not answer at {s['url']} ({type(e).__name__}). Is it started?") from None


def _good(r, what: str):
    if isinstance(r, dict) and r.get("errors"):
        code = r["errors"][0] if isinstance(r["errors"], (tuple, list)) else ""
        raise MispError(f"MISP could not {what} (answer {code}).")
    return r


def _get(m, path: str, what: str):
    from pymisp import PyMISPError
    try:
        return _good(m._check_json_response(m._prepare_request("GET", path)), what)
    except PyMISPError as e:
        raise MispError(f"MISP could not {what} ({type(e).__name__}).") from None


def _key_reads_only(m, key: str) -> bool:
    """The setting of the key itself. The role belongs to the user, and a key can have fewer rights."""
    from pymisp import PyMISPError
    try:
        rows = m._check_json_response(m._prepare_request("GET", "auth_keys/index"))
        mine = [r["AuthKey"] for r in rows if key.startswith(r["AuthKey"].get("authkey_start") or "\0") and key.endswith(r["AuthKey"].get("authkey_end") or "\0")]
        return len(mine) == 1 and bool(mine[0].get("read_only"))
    except (PyMISPError, KeyError, TypeError, AttributeError):
        return False                # an older MISP has no such list


def server_info(write: bool = False) -> dict:
    m = connect(write)
    fixed = _key_reads_only(m, keystore.get("misp-write" if write else "misp-read") or "")
    me = _get(m, "users/view/me", "read the rights of the key")
    r = me.get("Role") or {}
    return {"version": (m.misp_instance_version or {}).get("version", "unknown"), "url": settings.read()["misp"]["url"],
            "organisation": (me.get("Organisation") or {}).get("name", ""), "role": r.get("name", ""),
            "read_only": fixed, "add": bool(r.get("perm_add")) and not fixed, "publish": bool(r.get("perm_publish")) and not fixed}


# --- read ------------------------------------------------------------------

def _tlp(tags: list[str]) -> str:
    return next((t[4:].upper() for t in tags if t.lower().startswith("tlp:")), "")


def _event_record(e: dict) -> Record:
    tags = [t["name"] for t in e.get("Tag") or []]
    return Record("event", e.get("info", ""), e.get("uuid", ""), str(e.get("id", "")), e.get("date", ""), (e.get("Orgc") or {}).get("name", ""),
                  _tlp(tags), "Y" if e.get("published") else "N", tags)


def _meta(c: dict) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for x in c.get("GalaxyElement") or []:
        out.setdefault(x["key"], []).append(x["value"])
    return out


def _plain(c: dict) -> dict:
    return {"value": c.get("value", ""), "description": c.get("description", ""), "meta": _meta(c)}


def _galaxy_number(m, kind: str) -> str:
    g = next((x["Galaxy"] for x in _good(m.galaxies(), "read the galaxies") if x["Galaxy"]["type"] == kind), None)
    if not g:
        raise MispError("The SCOR galaxies are not in this MISP. Without them there are no incident chains.")
    return g["id"]


def _incident_name(c: dict) -> str:
    n = "".join(_meta(c).get("chain") or [])[:2]
    return f"{n} {c['value']}".strip()


def _when(t: str) -> str:
    """A date without its time. A text such as "ongoing since 2023" stays complete."""
    return t[:10] if re.match(r"\d{4}-\d\d-\d\d", t) else " ".join(t.split())[:60]


def _incident_record(c: dict) -> Record:
    k = _meta(c)
    return Record("incident", _incident_name(c), c["uuid"], str(c["id"]), _when("".join(k.get("date") or [])), "", "".join(k.get("tlp") or [])[:20].upper(), tags=[c["tag_name"]] if c.get("tag_name") else [])


def _day(t: str, name: str) -> str | None:
    t = str(t or "").strip()[:10]
    if t and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", t):
        raise MispError(f"Write {name} as year-month-day, for example 2026-12-27.")
    return t or None


def search(words: str, kind: str = "all", since: str = "", until: str = "", limit: int = 20) -> list[Record]:
    words = " ".join(str(words or "").split())
    a, b = _day(since, "the first date"), _day(until, "the last date")
    if not (words or a or b):
        raise MispError("Type at least one word or one date.")
    m, out = connect(), []
    if kind in ("all", "incident") and words:
        try:
            cs = [x["GalaxyCluster"] for x in _good(m.search_galaxy_clusters(_galaxy_number(m, scor.INCIDENTS), searchall=words), "search the incidents")]
        except MispError:
            if kind == "incident":
                raise
            cs = []
        out += [_incident_record(c if c.get("GalaxyElement") else _cluster(m, c["uuid"])) for c in cs[:limit]]
    if kind in ("all", "event"):
        q = {k: v for k, v in {"searchall": f"%{words}%" if words else None, "date_from": a, "date_to": b}.items() if v}
        rows = _good(m.search(controller="events", metadata=True, limit=limit, **q), "search the events")
        out += [_event_record(x["Event"]) for x in rows]
    return out[:limit]


def topic(words: str, since: str = "", until: str = "", limit: int = 20) -> list[Record]:
    """Records and events that hold each of these words, in the name, a value or a tag. Dates are year-month-day."""
    m, each = connect(), [w for w in dict.fromkeys(re.findall(r"[^\W_][\w:.+=\"-]*", words)) if len(w) > 1][:6] or [words]
    when = {k: v for k, v in {"date_from": since, "date_to": until}.items() if v}
    hits: list[dict[str, Record]] = []
    for w in each:
        got = {}
        for q in ({"searchall": f"%{w}%"}, {"tags": [f"%{w}%"]}):
            for x in _good(m.search(controller="events", metadata=True, limit=500, **q, **when), "search the events"):
                r = _event_record(x["Event"])
                got[r.uuid] = r
        hits.append(got)
    out = [r for i, r in hits[0].items() if all(i in h for h in hits[1:])]
    try:
        n = _galaxy_number(m, scor.INCIDENTS)
    except MispError:                    # a MISP without the SCOR galaxies has events only
        return out[:limit]
    ids: list[dict[str, dict]] = [{x["GalaxyCluster"]["uuid"]: x["GalaxyCluster"] for x in _good(m.search_galaxy_clusters(n, searchall=w), "search the incidents")} for w in each]
    known = [_incident_record(c if c.get("GalaxyElement") else _cluster(m, i)) for i, c in ids[0].items() if all(i in h for h in ids[1:])]
    dated = lambda r: re.match(r"\d{4}-\d\d-\d\d$", r.date)          # a record without a clear date stays in the result, and the window shows its text
    return ([r for r in known if not dated(r) or (not since or r.date >= since) and (not until or r.date <= until)] + out)[:limit]


def event(number: str) -> dict:
    r = _good(connect().get_event(number), f"open event {number}")
    return r["Event"]


# Words that are in many incidents. They do not tell if two incidents are the same.
COMMON = set("""attack attacks cyber incident incidents network networks unauthorized unauthorised access breach hack hacking system systems data ransomware malware outage against with from the and for
after during satellite satellites space ground station january february march april may june july august september october november december
orbit hypothetical simulated training exercise""".split())
# The names of the taxonomy are in each record of a chain, for example Orbital in PCE:OR:Orbital:00.
COMMON |= {w.lower() for e in tx.elements().values() for w in e.eten_label.split()}


def special(name: str) -> list[str]:
    """The words of the name of an incident that can point to it. If the name has words with a capital letter or a digit, only these: "false position" is in many records."""
    words = [w for w in dict.fromkeys(re.findall(r"[^\W_][\w-]{2,}", name)) if w.lower() not in COMMON and not w.isdigit()]
    return ([w for w in words if w != w.lower() or re.search(r"\d", w)] or words)[:4]


def same_incident(name: str, links: list[str] = ()) -> list[Record]:
    """What MISP has already about this incident: a record or event with one of the links, with a special word of the name in its title, or with two of these words in its text.
    One word in the text alone is not enough if the name has more: "Survey" is in the text of records that have nothing to do with a company of that name."""
    words, out, hits = special(name), {}, {}
    for q in words:
        for r in search(q):
            out.setdefault(r.uuid, r)
            hits[r.uuid] = hits.get(r.uuid, 0) + 1
    out = {u: r for u, r in out.items() if len(words) == 1 or hits[u] > 1 or any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", r.title, re.I) for w in words)}
    for u in links:
        for r in search(re.sub(r"^https?://(www\.)?|[?#].*$|/$", "", u)):
            out.setdefault(r.uuid, r)
    return sorted(out.values(), key=lambda r: r.kind != "incident")[:12]


def check_taxonomy() -> None:
    """The names in this MISP and in this program come from the same version of the published taxonomy. Else stop."""
    rows = _good(connect().taxonomies(), "read the taxonomies")
    mine, t = tx.version(), next((x["Taxonomy"] for x in rows if x.get("Taxonomy", {}).get("namespace") == "meteorstorm"), None)
    if not t:
        raise MispError(f"This MISP does not have the METEORSTORM taxonomy. Version {mine} is necessary. The person who manages MISP can update the taxonomies.")
    if str(t.get("version")) != str(mine):
        raise MispError(f"This MISP has version {t.get('version')} of the METEORSTORM taxonomy, and this program has version {mine}. The definitions can be different, so nothing was done.")


def as_source(uuid: str, kind: str) -> dict:
    """An event or an incident of the SCOR galaxy as the text of a source: title, text and TLP mark."""
    check_taxonomy()
    if kind == "incident":
        c = _cluster(connect(), uuid)
        k = _meta(c)
        return {"title": f"MISP galaxy record: {c['value']}", "tlp": "".join(k.get("tlp") or []), "text": "\n".join([c["value"], c.get("description", ""), *(f"{a}: {'; '.join(v)}" for a, v in k.items())])}
    e = event(uuid)
    tags = [t["name"] for t in e.get("Tag") or []]
    line = lambda a, name: f"{name}: {a['value']}" + (f" ({a['comment']})" if a.get("comment") else "")
    rows = [f"MISP event {e['id']}: {e.get('info', '')}", f"Date: {e.get('date', '')}. Organisation: {(e.get('Orgc') or {}).get('name', '')}.", f"Tags: {', '.join(tags)}" if tags else ""]
    rows += [line(a, a["type"]) for a in e.get("Attribute") or []]
    rows += [line(a, f"{o['name']}, {a['object_relation']}") for o in e.get("Object") or [] for a in o.get("Attribute") or []]
    every = [t["name"] for x in [*(e.get("Attribute") or []), *(a for o in e.get("Object") or [] for a in o.get("Attribute") or [])] for t in x.get("Tag") or []]
    rows += [f"Galaxy {g.get('name', '')}: {c['value']}. {c.get('description', '')}" for g in e.get("Galaxy") or [] for c in g.get("GalaxyCluster") or []]
    marks = {t[4:].upper() for t in [*tags, *every] if t.lower().startswith("tlp:")}
    return {"title": f"MISP event {e['id']}: {e.get('info', '')}", "tlp": next((m for m in ("RED", "AMBER+STRICT", "AMBER") if m in marks), _tlp(tags)), "text": "\n".join(rows)}


def _cluster(m, uuid: str) -> dict:
    return _good(m.get_galaxy_cluster(uuid), "open the incident")["GalaxyCluster"]


def incident_chain(uuid: str) -> ch.Chain:
    m = connect()
    c = _cluster(m, uuid)
    if c["type"] != scor.INCIDENTS:
        raise MispError(f"'{c['value']}' is not a SCOR incident.")
    number = "".join(_meta(c).get("chain") or [])
    if not number:
        raise MispError(f"The incident '{c['value']}' has no chain in MISP. It has only a text.")
    ids = {x["Galaxy"]["type"]: x["Galaxy"]["id"] for x in _good(m.galaxies(), "read the galaxies")}
    others = []
    for kind in scor.KINDS:
        if kind in ids:
            rows = _get(m, f"galaxies/view/{ids[kind]}", f"read {kind}")["GalaxyCluster"]
            others += [(kind, _plain(x)) for x in rows if number in (_meta(x).get("chain") or _meta(x).get("ordinal") or [])]
    return scor.chain_from(_plain(c), others)


def find_value(value: str, limit: int = 20) -> list[Record]:
    """Events that hold this value in an attribute."""
    return [_event_record(x["Event"]) for x in _good(connect().search(controller="events", metadata=True, value=value, limit=limit), "search the value")]


def find_tag(tag: str, limit: int = 20) -> list[Record]:
    return [_event_record(x["Event"]) for x in _good(connect().search(controller="events", metadata=True, tags=[tag], limit=limit), "search the tag")]


def tag_of(e: tx.Eten) -> str:
    return f'meteorstorm:{e.layer}="{e.layer}-{e.tag}"'


# --- elements in an event --------------------------------------------------

def elements_in(e: dict) -> list[ch.Node]:
    """The METEORSTORM elements that an event holds as objects."""
    objects = [o for o in e.get("Object") or [] if o["name"] == OBJECT]
    nodes, by_uuid = [], {}
    for o in objects:
        v = {a["object_relation"]: a["value"] for a in o["Attribute"]}
        try:
            n = ch.Node(tx.Eten.parse(v.get("eten", "")), **{f: v.get(r, "") for r, f in _FIELDS.items() if r != "eten"})
        except (ValueError, KeyError):
            continue
        n.chain = n.chain or e.get("info", "")
        if v.get("rule"):
            n.rule = {"name": n.short_name, "format": "RootA with Elastic ES|QL", "severity": scor.severity_of(v["rule"]), "text": v["rule"]}
        if v.get("playbook"):
            n.playbook = scor._playbook(v["playbook"])
        n.sources = [{"title": re.sub(r"^https?://(www\.)?", "", a["value"]).split("/")[0], "url": a["value"]} for a in o["Attribute"] if a["object_relation"] == "reference"]
        for a in o["Attribute"]:
            if a["object_relation"] == "passage":
                where, standing, title, url, about = (x.replace(" \\| ", " | ") for x in ([*str(a.get("comment", "")).split(" | "), "", "", "", "", ""])[:5])
                n.sources = [s for s in n.sources if s["url"] != url or s.get("passage")] + [
                    {"title": title, "url": url, "source": where, "passage": a["value"], "standing": standing} | ({"about": x} if x else {}) for x in about.split("; ")]
        by_uuid[o["uuid"]] = n
        nodes.append((o, n))
    for o, n in nodes:
        for r in o.get("ObjectReference") or []:
            if to := by_uuid.get(r["referenced_uuid"]):
                (n.targets if n.eten.layer == "AN" else n.parents).append(to.key)
    return [n for _, n in nodes]


def stored_chain(name: str) -> tuple[ch.Chain | None, str, dict | None]:
    """The same chain in MISP: the SCOR incident first, then the last event that holds it, with that event."""
    m = connect()
    try:
        words = re.sub(r"^\d\d ", "", name)
        for x in _good(m.search_galaxy_clusters(_galaxy_number(m, scor.INCIDENTS), searchall=words), "search the incidents"):
            c = x["GalaxyCluster"]
            c = c if c.get("GalaxyElement") else _cluster(m, c["uuid"])
            if _incident_name(c) == name:
                return incident_chain(c["uuid"]), f"incident '{name}'", None
    except MispError as e:
        if "SCOR galaxies" not in str(e):
            raise
    rows = _good(m.search(controller="events", value=name, limit=50), "search the events")
    for x in sorted(rows, key=lambda x: -int(x["Event"]["timestamp"])):
        nodes = [n for n in elements_in(x["Event"]) if n.chain == name]
        if nodes:
            return ch.Chain(name, nodes, _event_record(x["Event"]).tlp), f"event {x['Event']['id']}", x["Event"]
    return None, "", None


def compare(mine: list[ch.Node], theirs: list[ch.Node]) -> dict[str, list]:
    """same: keys. only_here and only_misp: elements. different: (element, names of the fields)."""
    a, b = {n.key: n for n in mine}, {n.key: n for n in theirs}
    flat = lambda t: " ".join(str(t).split())
    out: dict[str, list] = {"same": [], "different": [], "only_here": [n for k, n in a.items() if k not in b], "only_misp": [n for k, n in b.items() if k not in a]}
    for k in a.keys() & b.keys():
        x, y = a[k], b[k]
        d = [name for name, f in (("Short name", "short_name"), ("Description", "description")) if flat(getattr(x, f)) != flat(getattr(y, f))]
        d += [name for name, f in (("Rule", "rule"), ("Playbook", "playbook")) if (t := getattr(x, f).get("text")) and flat(t) != flat(getattr(y, f).get("text", ""))]
        said = lambda n: {(flat(s["passage"]), s.get("standing", ""), s.get("about", "")) for s in n.sources if s.get("passage")}
        d += ["Sources"] if said(x) and said(x) != said(y) else []
        d += [name for name, f in (("Parent", "parents"), ("Targets", "targets")) if set(getattr(x, f)) != set(getattr(y, f))]
        (out["different"].append((x, d)) if d else out["same"].append(k))
    return out


# --- who can see an event --------------------------------------------------

LEVELS = {"0": "Your organisation only", "1": "This community only", "2": "Connected communities", "3": "All communities", "4": "Sharing group"}      # the words of MISP


def sharing(e: dict) -> tuple[str, str, str]:
    """(DRAFT, OPEN DRAFT, PUBLISHED or SHARED; who can see it now; what comes next). Publication does not decide who can see an event on its own MISP: the distribution does."""
    d, out, owner = str(e.get("distribution", "0")), bool(e.get("published")), (e.get("Orgc") or {}).get("name") or "the organisation that made it"
    who = {"0": f"only {owner}", "1": "each organisation on this MISP", "2": "each organisation on this MISP, and on the MISP servers that are connected to it",
           "3": "each organisation on this MISP, and on all MISP servers behind it", "4": f"the members of the sharing group '{(e.get('SharingGroup') or {}).get('name', '')}'"}.get(d, "not known, look in MISP")
    who += ". The administrators of this MISP can see each event."
    if d == "0" and not out:
        return "DRAFT", who, "A person checks the event in MISP, sets the distribution, and publishes it. This product cannot do that."
    if d == "0":
        return "PUBLISHED, NOT SHARED", who, "To share it, a person changes the distribution in MISP and publishes it again."
    if not out:
        return "OPEN DRAFT", who + " It is not published, but the distribution decides who can see it.", "A person publishes it in MISP, or sets the distribution back to 'Your organisation only'."
    return "SHARED", who, "The other organisation searches its MISP, and runs Open Incident Chain on the event."


def mark_against_distribution(tlp: str, e: dict) -> str:
    """The TLP mark is a rule for people. The distribution is a setting that MISP uses. A warning if they do not agree, else empty."""
    d, t = str(e.get("distribution", "0")), tlp.lower().removeprefix("tlp:").strip()
    level = LEVELS.get(d, d)
    if not t:
        return "This event has no TLP mark. Nobody can know who may read it."
    if t == "red":
        return f"TLP:RED is for named persons only. With the distribution '{level}', more persons can see the event."
    if t == "amber+strict" and d != "0":
        return f"TLP:AMBER+STRICT is for your organisation only. The distribution '{level}' gives the event to others."
    if t == "amber" and d in ("1", "2", "3"):
        return f"TLP:AMBER is for your organisation, and its clients who need to know. The distribution '{level}' gives the event to others."
    if t == "amber" and d == "4":
        return "TLP:AMBER is for your organisation, and its clients who need to know. Check each member of the sharing group."
    if t == "green" and d == "3":
        return "TLP:GREEN is for your community, not for the public. The distribution 'All communities' can go farther than your community."
    return ""


def closed_parts(e: dict) -> int:
    """Elements with a setting of their own that hides them from the others, although the event is open."""
    return sum(str(o.get("distribution", "5")) == "0" for o in e.get("Object") or []) if str(e.get("distribution")) != "0" else 0


def full_text(e) -> str:
    """Everything that a draft holds, as text. It is made from the event itself, so nothing can be missing."""
    d = json.loads(e.to_json())
    names = {o["uuid"]: next(a["value"] for a in o["Attribute"] if a["object_relation"] == "eten") for o in d.get("Object") or []}
    line = lambda k, a: f"{k}: {a['value']}" + (f"  [{a['comment']}]" if a.get("comment") else "")
    rows = [f"Title: {d['info']}", f"Distribution: {LEVELS[str(d['distribution'])]}", f"Published: {'yes' if d.get('published') else 'no'}", f"Tags: {', '.join(t.name for t in e.tags)}"]
    rows += ["\n" + line(a.get("comment") or a["type"], {"value": a["value"]}) for a in d.get("Attribute") or []]
    for o in d.get("Object") or []:
        rows += [f"\n=== {names[o['uuid']]} ==="] + [line(a["object_relation"], a) for a in o["Attribute"]]
        rows += [f"{x['relationship_type']}: {names.get(x['referenced_uuid'], x['referenced_uuid'])}" for x in o.get("ObjectReference") or []]
    return "\n".join(rows) + "\n"


# --- send one draft --------------------------------------------------------

def _passages(n: ch.Node) -> list[tuple[str, str]]:
    """(passage, comment). One element can use a passage for two or more other elements. MISP keeps equal values one time, so the comment names all of them."""
    out: dict[tuple, list[str]] = {}
    for s in n.sources or []:
        if s.get("passage"):
            out.setdefault((s["passage"], *(str(s.get(k, "")) for k in ("source", "standing", "title", "url"))), []).append(s.get("about", ""))
    rows = []
    for (t, *rest), about in out.items():
        parts = [x.replace(" | ", " \\| ") for x in (*rest, "; ".join(dict.fromkeys(about)))]
        while parts and not parts[-1]:          # MISP trims a text, so an empty part at the end would leave its sign behind
            parts.pop()
        rows.append((t, " | ".join(parts)))
    return rows


def draft_event(name: str, nodes: list[ch.Node], tlp: str, galaxy: str = "", about: str = ""):
    """An event that is not published and that only the own organisation can see. galaxy: the tag of an existing record of the same incident.
    about: the record of the work, for example names, conflicts, sources and the model used."""
    from pymisp import MISPEvent, MISPObject
    if tlp not in TLP:
        raise MispError("Choose a TLP mark.")
    e = MISPEvent()
    e.info, e.distribution, e.published, e.analysis, e.threat_level_id = f"Chain from Maltego: {name}", 0, False, 0, 4
    e.add_tag(f"tlp:{tlp}")
    if galaxy:
        e.add_tag(galaxy)
    if about:
        e.add_attribute("text", value=about, comment="Record of the work", disable_correlation=True, to_ids=False, distribution=5)
    made = {}
    for n in nodes:
        o = MISPObject(OBJECT, standalone=False)
        o.template_uuid, o.template_version, o.description = TEMPLATE_UUID, "1", "One element of a METEORSTORM chain"
        setattr(o, "meta-category", "misc")
        o.distribution = 5                  # as the event: only the own organisation now, and the same organisations as the event after a person shares it
        for r, f in _FIELDS.items():
            if v := (n.key if f == "eten" else getattr(n, f)):
                a = o.add_attribute(r, type="text", value=v, disable_correlation=r not in ("eten", "chain"), to_ids=False, distribution=5)
                if r == "eten":
                    a.add_tag(tag_of(n.eten))
        for r, v in (("rule", (n.rule or {}).get("text")), ("playbook", (n.playbook or {}).get("text"))):
            if v:
                o.add_attribute(r, type="text", value=v, disable_correlation=True, to_ids=False, distribution=5)
        for u in dict.fromkeys(s["url"] for s in n.sources or [] if s.get("url")):
            o.add_attribute("reference", type="link", value=u, disable_correlation=True, to_ids=False, distribution=5)
        for t, c in _passages(n):
            o.add_attribute("passage", type="text", value=t, comment=c, disable_correlation=True, to_ids=False, distribution=5)
        made[n.key] = e.add_object(o)
    for n in nodes:
        for r in n.refs:
            if r in made:
                made[n.key].add_reference(made[r].uuid, "targets" if n.eten.layer == "AN" else "belongs-to")
    return e


def send(e) -> dict:
    """Adds the draft, then reads it again to prove what MISP stored."""
    m = connect(write=True)
    me = _get(m, "users/view/me", "read the rights of the key").get("Role") or {}
    if not me.get("perm_add"):
        raise MispError("The key misp-write cannot add events. Ask for a key with the right to add events.")
    if e.published or int(e.distribution) != 0:
        raise MispError("Only a draft for your own organisation can be sent.")
    r = _good(m.add_event(e, metadata=False), "add the draft")["Event"]
    got = _good(m.get_event(r["id"]), "read the draft again")["Event"]
    return {"event": got, "number": got["id"], "uuid": got["uuid"], "published": bool(got["published"]), "distribution": str(got["distribution"]),
            "objects": len(got.get("Object") or []), "references": sum(len(o.get("ObjectReference") or []) for o in got.get("Object") or [])}

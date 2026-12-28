"""The command mfs."""
from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

from . import __version__, keystore


def main() -> int:
    a = argparse.ArgumentParser(prog="mfs", description="Maltego for Space")
    a.add_argument("--version", action="version", version=__version__)
    s = a.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("start", help="start the service and Maltego"); c.add_argument("graph", nargs="*")
    c = s.add_parser("service", help="start only the service"); c.add_argument("--with-parent", action="store_true", help=argparse.SUPPRESS)
    c = s.add_parser("address", help="show the address for the Transform Hub of Maltego"); c.add_argument("--new", action="store_true", help="make a new secret word, if others saw the old one")
    c = s.add_parser("build", help="make graph files from a chain file"); c.add_argument("chain", type=Path); c.add_argument("out", type=Path)
    c = s.add_parser("records", help="make graph files from a folder with SCOR galaxy records"); c.add_argument("folder", type=Path); c.add_argument("out", type=Path)
    c = s.add_parser("configuration", help="make the entity file for Maltego"); c.add_argument("out", type=Path)
    c = s.add_parser("mcp", help="start the MCP server, for each program that is an MCP client")
    c.add_argument("--allow-amber", action="store_true", help="also give data with the mark TLP:AMBER to the MCP client")
    s.add_parser("doctor", help="test all parts")
    c = s.add_parser("icon", help=argparse.SUPPRESS); c.add_argument("out", type=Path)
    c = s.add_parser("key", help="store, delete or list keys"); c.add_argument("action", choices=["set", "delete", "list", "keep"], metavar="{set,delete,list}"); c.add_argument("name", nargs="?")
    c = s.add_parser("rule-test", help="set the Elasticsearch on this computer that tests detection rules on synthetic logs"); c.add_argument("url", nargs="?", default="")
    o = a.parse_args()
    try:
        return COMMANDS[o.cmd](o) or 0
    except (ValueError, keystore.KeyStoreError) as e:
        print(f"Fault: {e}", file=sys.stderr)
        return 1


def _start(o):
    from . import launcher
    return launcher.start(o.graph)


def _service(o):
    from . import service
    service.run(o.with_parent)


def _address(o):
    from . import service
    if o.new:
        if service.status():
            raise ValueError("the service runs. Close Maltego first, wait some seconds, and do this again")
        service.new_token()
        print("The secret word is new. The old address does not work any more. In Maltego, remove the hub item Maltego for Space, and do the part 'Connect Maltego' of README.md again with this address:")
    print(service.seed_url())


def _report(path, items) -> bool:
    from . import layout
    bad = layout.overlaps(items)
    print(f"{path}: {len(items)} elements, {len(bad)} labels overlap, {len(layout.links_through(items))} links go through an element, "
          f"{layout.crossings(items)} links cross")
    return bool(bad)


def _build(o):
    from . import chain, graphfile
    done = graphfile.build(o.chain, o.out)
    for c in chain.read_file(o.chain):
        chain.remember(c)
    return max(_report(p, i) for p, i in done)


def _records(o):
    from . import chain, graphfile, scor
    fault = False
    for c in scor.read_clusters(o.folder).values():
        chain.remember(chain.must_be_good(c))
        fault |= _report(*graphfile.write_chain(c, o.out))
    return fault


def _configuration(o):
    from . import entities, graphfile
    graphfile.write_configuration(o.out)
    print(f"{o.out}: {len(entities.specs())} entity types")


def _mcp(o):
    from . import mcp_server
    mcp_server.run(o.allow_amber)


def _doctor(o):
    from . import doctor
    return doctor.run()


def _rule_test(o):
    from . import ruletest, settings
    settings.write("rule_test", url=o.url)
    if o.url and not ruletest.address():
        raise ValueError("give an address on this computer, for example http://127.0.0.1:9201")
    print(f"Rules are tested in {ruletest.address()}." if o.url else "Rules are not tested.")


def _icon(o):
    o.out.write_bytes((Path(__file__).parent / "brand" / "rubani-icon.png").read_bytes())


def _key(o):
    if o.action == "list":
        for k, what in keystore.KEYS.items():
            print(f"{k:11} {'stored' if keystore.get(k) else 'not stored':11} {what}")
        return 0
    if not o.name:
        raise ValueError(f"give the name of the key: {', '.join(keystore.KEYS)}")
    if o.action == "delete":
        print("Deleted." if keystore.delete(o.name) else "This key was not stored.")
        return 0
    if o.name not in keystore.KEYS:
        raise ValueError(f"'{o.name}' is not a key of this product. Use one of: {', '.join(keystore.KEYS)}")
    from . import desktop, keycheck
    if o.action == "keep":              # for the key window: the key comes through a pipe, never as an argument
        value = "".join(sys.stdin.read().split())
        fault = keycheck.check(o.name, value)
        if not fault:
            keystore.put(o.name, value)
            fault = "" if keystore.get(o.name) == value else "The key store is empty after the save. Nothing was stored."
        print(keystore.Redact.clean(fault) or "ok")
        return 1 if fault else 0
    if done := desktop.key_window(o.name):
        print("The key works. It is stored in the system key store." if done == "stored" else
              "Nothing was stored. " + ("The key from before is still there." if keystore.get(o.name) else "There is no key."))
        return 0
    if not sys.stdin.isatty():
        raise ValueError("type the key at the hidden prompt in a terminal")
    value = "".join(getpass.getpass(f"{keystore.KEYS[o.name]} (hidden, nothing shows when you paste): ").split())
    print(f"{len(value)} characters. Checking.")
    if fault := keycheck.check(o.name, value):
        raise ValueError(fault)
    keystore.put(o.name, value)
    print("The key works. It is stored in the system key store.")


COMMANDS = {"start": _start, "service": _service, "address": _address, "build": _build, "records": _records, "configuration": _configuration, "key": _key, "doctor": _doctor, "mcp": _mcp, "icon": _icon, "rule-test": _rule_test}

if __name__ == "__main__":
    sys.exit(main())

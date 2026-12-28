"""mfs doctor: tests each part and says in one line what is wrong and what to do."""
from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from . import __version__, certificate, chain, entities, keystore, launcher, service

PROFILE = Path("~/.maltego").expanduser()


def run() -> int:
    bad = 0

    def line(good: bool | None, name: str, text: str) -> None:
        nonlocal bad
        bad += good is False
        print(f"{'ok   ' if good else 'FAIL ' if good is False else 'note '} {name}: {text}")

    line(sys.version_info >= (3, 11), "Python", sys.version.split()[0])
    line(True, "Maltego for Space", __version__)
    line(bool(launcher.program()), "Maltego", launcher.program() or "not installed")
    s, own = service.status(), None
    if not s:
        own = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "mfs", "service", "--with-parent"], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, cwd=Path(__file__).resolve().parent.parent)
        for _ in range(60):
            if (s := service.status(1)) or own.poll() is not None:
                break
            time.sleep(0.25)
    try:
        line(bool(s), "Service", f"version {s['version']}, only on this computer" if s else "it does not start. Run: ~/.local/bin/mfs service")
        line((service.STATE.stat().st_mode & 0o077) == 0, "State folder", f"{service.STATE}, only this user can open it")
        if s:
            with urllib.request.urlopen(service.base_url() + "/transforms", timeout=10, context=certificate.client_context(service.STATE)) as r:
                offered = len(json.loads(r.read())["transforms"])
            line(offered == s["transforms"], "Actions", f"{offered} are offered to Maltego")
            line(True, "Entities", f"{len(entities.specs())} types")
    except (OSError, ValueError) as e:
        line(False, "Service", type(e).__name__)
    finally:
        if own and own.poll() is None:
            own.terminate()
            own.wait(10)

    used = max(PROFILE.glob("v*/var/log/messages.log"), key=lambda f: f.stat().st_mtime, default=PROFILE / "none/var/log/x").parents[2]
    installed = {f.name for f in used.glob("config/Maltego/TransformRepositories/Remote/paterva.v2.meteorstorm.*.transform")}
    line(bool(installed) or None, "Hub item in Maltego", f"{len(installed)} actions installed" if installed else "not installed. See README.md, part 'Connect Maltego'")
    if s and installed and len(installed) != s["transforms"]:
        line(None, "Hub item in Maltego", "it is older than the service. Press REFRESH on the hub item")
    old = list(used.glob("config/Maltego/TransformRepositories/Local/meteorstorm.*.transform"))
    line(None if old else True, "Old version", f"{len(old)} old actions are still in Maltego" if old else "none")
    try:
        for k, what in keystore.KEYS.items():
            good = bool(keystore.get(k))
            line(good or None, f"Key {k}", "stored" if good else f"not stored ({what}). To store it: ~/.local/bin/mfs key set {k}")
    except keystore.KeyStoreError as e:
        line(False, "Key store", str(e))
    line(True, "Chains", f"{len(chain.library())} known on this computer")
    for extra in EXTRA:
        for r in extra():
            line(*r)
    print("All tests passed." if not bad else f"{bad} test(s) failed.")
    return 1 if bad else 0


def _misp():
    from . import misp, settings
    if not settings.read().get("misp", {}).get("url"):
        yield None, "MISP", "not connected. Use the action Connect to MISP in Maltego"
        return
    try:
        i = misp.server_info()
        yield True, "MISP", f"{i['version']} at {i['url']}, role of the user: {i['role']}, " + ("the key can only read" if i["read_only"] else "the key has the rights of the role")
        if i["add"]:
            yield None, "MISP", "the key misp-read can also add events. A key with the role Read Only is safer"
    except misp.MispError as e:
        yield False, "MISP", str(e)


def _copilot():
    """Sends nothing to a model."""
    from . import providers
    from .texts import COPILOT_NAME
    p = providers.current()
    if not p:
        yield None, COPILOT_NAME, "no language model is chosen. Choose one in the copilot window"
        return
    where = "data leaves this computer" if p.leaves else "a model on this computer, no data leaves it"
    try:
        p.ready()
        yield True, COPILOT_NAME, f"{p.title}, model {p.model}, {where}"
    except (providers.ModelError, keystore.KeyStoreError) as e:
        yield False, COPILOT_NAME, str(e)


def _window():
    from . import desktop
    lost = desktop.missing()
    yield (None, "Copilot window", f"not found: {', '.join(lost)}. The window then opens in the browser, or you select with the action Ask") if lost else (True, "Copilot window", "it can stand beside Maltego and read the selection")


EXTRA: list = [_misp, _copilot, _window]

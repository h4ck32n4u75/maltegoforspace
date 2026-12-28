"""What the copilot does with the windows of the desktop: its own window beside Maltego, the selection, the key window.

It uses only functions that the user has also: the copy key of Maltego, and the size of a window. If a program is not
there, the copilot works without this part.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import chain as ch, service

HERE = Path(__file__).resolve().parent
MALTEGO = "^Maltego Graph|^Maltego "
WIDTH = 0.34                  # part of the screen for the copilot
_lock = threading.Lock()


def _has(*programs: str) -> bool:
    return all(shutil.which(p) for p in programs)


def x11() -> bool:
    return sys.platform == "linux" and bool(os.environ.get("DISPLAY")) and not os.environ.get("MFS_NO_DESKTOP")


def _browser() -> str | None:
    return next((p for b in ("chromium", "chromium-browser", "google-chrome", "brave-browser", "microsoft-edge") if (p := shutil.which(b))), None)


def _gtk(more: str = "") -> str | None:
    """A Python that has the window library GTK 3. The Python of the system has it on most desktops."""
    for p in ("/usr/bin/python3", shutil.which("python3")):
        if p and subprocess.run([p, "-c", "import gi; gi.require_version('Gtk','3.0')" + more], capture_output=True, env=_env()).returncode == 0:
            return p
    return None


def _env() -> dict:
    return {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV")}


def missing() -> list[str]:
    return [n for n, ok in (("a Chromium browser", _browser()), ("xdotool", _has("xdotool")), ("xsel", _has("xsel")), ("GTK 3", x11() and _gtk()),
                             ("Wnck 3", x11() and _gtk("; gi.require_version('Wnck','3.0')"))) if not ok]


def key_window(name: str) -> str:
    """The small window to paste a key: "stored", or "closed" without a change. Empty if this computer has no desktop for it."""
    p = _gtk() if x11() else None
    if not p:
        return ""
    from . import keystore
    r = subprocess.run([p, str(HERE / "keywin.py"), name, keystore.KEYS[name], sys.executable], env=_env() | {"MFS_APP": str(HERE.parent)})
    return {0: "stored", 3: "closed"}.get(r.returncode, "")


def _tool(*a: str, timeout: float = 3) -> str:
    try:
        return subprocess.run(["xdotool", *a], capture_output=True, text=True, timeout=timeout).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _clip(text: str | None = None) -> str:
    """Reads or sets the clipboard."""
    try:
        if text is None:
            return subprocess.run(["xsel", "-bo"], capture_output=True, timeout=2, stdin=subprocess.DEVNULL).stdout.decode("utf-8", "replace")
        subprocess.run(["xsel", "-bi" if text else "-bc"], input=text.encode() if text else None, timeout=2, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        pass
    return ""


def selection() -> dict | None:
    """The entities that are selected in Maltego: {"graph": name, "ids": [...], "nodes": [the elements of the taxonomy]}. None if this computer cannot tell.
    It uses the copy key of Maltego, and then puts the old text of the clipboard back."""
    if not x11() or not _has("xdotool", "xsel"):
        return None
    with _lock:
        m, mine = (_tool("search", "--onlyvisible", "--name", MALTEGO).splitlines() or [""])[-1], _tool("getactivewindow")
        if not m:
            return None
        old, mark = _clip(), f"mfs-{time.time_ns()}"
        _clip(mark)
        got = mark
        try:
            _tool("windowactivate", "--sync", m)
            if _tool("getactivewindow") != m:
                return None                      # another window is in front, for example a question of Maltego
            _tool("key", "--clearmodifiers", "ctrl+c")
            end = time.monotonic() + 0.6
            while time.monotonic() < end and got == mark:
                time.sleep(0.02)
                got = _clip()
        finally:
            _clip(old)
            if mine and mine != m:
                _tool("windowactivate", mine)
    if got == mark:
        return {"graph": "", "ids": []}
    try:
        d = json.loads(got)
        nodes = [ch.from_properties(str(e.get("type")), {p["id"]: p.get("value") for p in e.get("props") or []})[0] for e in d["entities"]]
        return {"graph": str(d.get("name", "")), "ids": [str(e["id"]) for e in d["entities"]], "nodes": [n for n in nodes if n]}
    except (ValueError, KeyError, TypeError):
        return {"graph": "", "ids": []}


def full_graph() -> None:
    """Shows the full graph in Maltego (its key Ctrl+Q), because a new entity can be outside the view."""
    if not x11() or not _has("xdotool"):
        return
    with _lock:
        m, mine = (_tool("search", "--onlyvisible", "--name", MALTEGO).splitlines() or [""])[-1], _tool("getactivewindow")
        if m:
            _tool("windowactivate", "--sync", m)
            if _tool("getactivewindow") == m:
                _tool("key", "--clearmodifiers", "ctrl+q")
                time.sleep(0.2)
            if mine and mine != m:
                _tool("windowactivate", mine)


def show(url: str) -> bool:
    """Opens the copilot in its own window, or brings it to the front."""
    if os.environ.get("MFS_BROWSER"):            # for the tests
        Path(os.environ["MFS_BROWSER"]).write_text(url)
        return True
    if x11() and _browser():
        shown = service.STATE / "window.url"      # the address changes at each start of the service
        if w := _window():
            if shown.is_file() and shown.read_text() == url:
                _tool("windowactivate", w)
                return True
            _tool("windowclose", w)
            time.sleep(0.5)
        shown.touch(mode=0o600)
        shown.write_text(url)
        subprocess.Popen([_browser(), f"--app={url}", f"--user-data-dir={service.STATE / 'window'}", "--class=maltego-for-space-copilot", "--no-first-run",
                          "--no-default-browser-check", "--disable-sync", "--disable-background-networking", "--window-size=430,740", "--password-store=basic"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        threading.Thread(target=_place_new, daemon=True).start()
        return True
    import webbrowser
    return webbrowser.open(url)


def browse(url: str) -> bool:
    """Opens a page in the browser of the user, not in the window of the copilot."""
    if os.environ.get("MFS_BROWSER"):            # for the tests
        Path(os.environ["MFS_BROWSER"] + ".page").write_text(url)
        return True
    import webbrowser
    return webbrowser.open(url)


def _window() -> str:
    return (_tool("search", "--onlyvisible", "--class", "maltego-for-space-copilot").splitlines() or [""])[-1]


def side_by_side() -> bool:
    """Maltego at the left, the copilot at the right, no overlap."""
    p = _gtk() if x11() else None
    return bool(p) and subprocess.run([p, str(HERE / "place.py"), str(WIDTH)], env=_env(), capture_output=True, timeout=30).returncode == 0


def _place_new() -> None:
    """The browser moves its new window one time after it opens, so the place is set again after that."""
    good = 0
    for _ in range(40):
        time.sleep(0.7)
        good += side_by_side()
        if good == 3:
            return


def close() -> None:
    if x11() and (w := _window()):
        _tool("windowclose", w)

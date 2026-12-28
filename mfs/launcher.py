"""Starts the service, tests it, then starts Maltego. When Maltego ends, the service ends."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import desktop, service


def start_service() -> subprocess.Popen | None:
    """None means that a good service runs already."""
    if service.status():
        return None
    service.STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    log = service.STATE / "service.log"
    if log.exists() and log.stat().st_size > 5_000_000:
        log.replace(log.with_suffix(".log.1"))
    with open(log, "a") as h:
        os.chmod(log, 0o600)
        p = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "mfs", "service", "--with-parent"], stdin=subprocess.DEVNULL,
                             stdout=h, stderr=h, cwd=Path(__file__).resolve().parent.parent)
    for _ in range(120):
        if p.poll() is not None:
            break
        s = service.status(1)
        if s and s["pid"] == p.pid:
            return p
        time.sleep(0.25)
    p.kill()
    raise SystemExit(f"The service did not start. The reason is in {log}")


def maltego_runs() -> bool:
    """Two copies of Maltego with one profile can damage the profile, so there must be only one."""
    for d in Path("/proc").glob("[0-9]*"):
        try:
            if d.stat().st_uid == os.getuid() and b"/maltego/" in (c := (d / "cmdline").read_bytes()) and c.split(b"\0")[0].endswith(b"java"):
                return True
        except OSError:
            continue
    return False


def program() -> str | None:
    return os.environ.get("MFS_MALTEGO") or shutil.which("maltego")


def open_graph(path: Path) -> bool:
    """Opens a file in the Maltego that runs now."""
    if not (program() and maltego_runs()):
        return False
    subprocess.Popen([program(), str(path)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return True


def _windows() -> None:
    """Waits for the window of Maltego, then puts the copilot beside it."""
    for _ in range(240):
        if desktop._tool("search", "--onlyvisible", "--name", "^Maltego Graph") if desktop.x11() else maltego_runs():
            break
        time.sleep(0.5)
    else:
        return
    if url := (service.status() or {}).get("window"):
        desktop.show(url)


def start(files: list[str]) -> int:
    if not program():
        raise SystemExit("Maltego is not installed.")
    paths = [str(Path(f).resolve()) for f in files]
    p = start_service()
    already = maltego_runs()
    m = subprocess.Popen([program(), *paths]) if paths or not already else None
    if not (already and p is None):
        threading.Thread(target=_windows, daemon=True).start()
    try:
        while True:
            time.sleep(2)
            if (m is None or m.poll() is not None) and not maltego_runs():
                desktop.close()
                return 0
            if already and p is None:
                _windows()
                return 0                  # another launcher looks after the service
            if p and p.poll() is not None and not service.status():
                p = start_service()       # the service stopped, but Maltego still needs it
                _windows()                # its address is new
    finally:
        if p and p.poll() is None:
            p.terminate()
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()

"""The installer keeps a version that an open Maltego still uses. It runs in a temporary folder, with a stand-in for the Python libraries."""
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_a_version_in_use_stays(tmp_path):
    py = tmp_path / "python"            # makes a small .venv, so that no library is loaded from the internet
    py.write_text(f'''#!/bin/sh
if [ "$2" = venv ]; then mkdir -p "$3/bin"; printf '#!/bin/sh\\nexit 0\\n' > "$3/bin/pip"; printf '#!/bin/sh\\necho test\\n' > "$3/bin/python"; chmod 755 "$3/bin/pip" "$3/bin/python"; exit 0; fi
exec {sys.executable} "$@"
''')
    py.chmod(0o755)
    home = tmp_path / "home"
    home.mkdir()
    app = home / "app"
    env = os.environ | {"HOME": str(home), "PYTHON": str(py), "MFS_HOME": str(app), "MFS_BIN": str(home / "bin"), "MFS_MENU": str(home / "menu"), "MFS_DESKTOP": str(home / "none"), "MFS_GRAPHS": str(home / "graphs")}
    for n in ("1", "2", "3"):
        (app / "releases" / n).mkdir(parents=True)
    (app / "current").symlink_to(app / "releases" / "3")
    used = subprocess.Popen(["sleep", "60"], cwd=app / "releases" / "1")
    try:
        r = subprocess.run([str(ROOT / "install.sh")], env=env, capture_output=True, text=True, timeout=60)
    finally:
        used.kill()
    assert r.returncode == 0, r.stdout + r.stderr
    # each report has the name of its own company, and its text (error 172)
    reports = {f"{c}, report {n}.txt": (c, n) for c in ("brackenholm shipping", "calderbeck", "corvane relay", "ellerwick air", "fennimoor deep space", "harrowmere shipping", "kestrel orbital", "pellingthorpe", "tarnfell aerial", "thornwick launch", "vannick bay", "windlestraw", "hexwarrin", "veskerfell", "corrieshaw", "ostlemere orbital") for n in ("1 platform", "2 incident")} | {f"aldermoor earth, report {n}.txt": ("aldermoor earth", n) for n in ("1 platform", "2 event")} | {f"corrievale, report {n}.txt": ("corrievale", n) for n in ("1 platform", "2 incident", "3 authority")} | {f"veldmark, report {n}.txt": ("veldmark", n) for n in ("1 platform", "2 incident", "3 answers")} | {f"ostrand, report {n}.txt": ("ostrand", n) for n in ("1 platform", "2 incident", "3 partner", "4 ground test")}
    # a folder with several companies: each text has the name of its own company and stands with the practice files
    several = {p.name: p for c in ("skerrowmouth-and-marrowstone", "quendale-blackmere-corvantis", "false-time", "five-companies") for p in (ROOT / "scenarios" / c / "practice").iterdir()}
    assert len(several) == 43 and all((home / "graphs" / f).read_bytes() == p.read_bytes() for f, p in several.items())
    assert {p.name for p in (home / "graphs").glob("*.txt")} == set(reports) | {f for f in several if f.endswith(".txt")} | {"brackenholm shipping, report.txt", "vannick bay, report.txt", "ellerwick air, report.txt", "veldmark, 3 console log.txt", "aldermoor earth, pass plan.txt", "calderbeck, address sheet.txt", "calderbeck, terminal 17 log.txt", "windlestraw, address sheet.txt", "windlestraw, clinic firewall log.txt", "pellingthorpe, address sheet.txt", "port plan, office copy.txt", "port plan, published copy.txt", "fennimoor deep space, switch record.txt", "noaa daily geomagnetic data, 2026-12-30.txt", "kestrel orbital platform, address sheet.txt", "kestrel orbital, practice logs.txt", "kestrel orbital, practice change now.txt"}
    for f, (c, n) in reports.items():
        assert (home / "graphs" / f).read_text() == (ROOT / "scenarios" / c.replace(" ", "-") / "sources" / f"{n.replace(' ', '-')}.md").read_text()
    assert {"aldermoor earth, 1 telemetry alder-1.pcap", "aldermoor earth, 2 station network.pcap", "aldermoor earth, 3 telemetry alder-2.pcap", "brackenholm shipping, 1 navigation network.pcap", "brackenholm shipping, 2 radar and ais.pcap", "calderbeck, customer site, night.pcap", "calderbeck, hub, terminal 17.pcap", "windlestraw, clinic router.pcap", "windlestraw, institute edge.pcap", "pellingthorpe, downlink.pcap", "pellingthorpe, ship gateway with TLS.pcap", "pellingthorpe, ship gateway.pcap", "corvane relay, 1 monitoring network.pcap", "corvane relay, 2 operations network.pcap", "fennimoor deep space, 1 laboratory network.pcap", "fennimoor deep space, 2 mission network.pcap", "harrowmere shipping, 1 navigation network.pcap", "harrowmere shipping, 2 satellite link.pcap", "kestrel orbital platform, practice scan.pcap", "kestrel orbital platform, site traffic.pcap", "kestrel orbital, attack path.pcap", "kestrel orbital, normal pass.pcap", "kestrel orbital, station telemetry 1.pcap", "kestrel orbital, station telemetry 2.pcap", "kestrel orbital, telecommands.pcap", "tarnfell aerial, 1 field network.pcap", "tarnfell aerial, 2 field wi-fi.pcap", "vannick bay, 1 own receivers.pcap", "vannick bay, 2 shared feed.pcap", "ellerwick air, 1 ads-b station.pcap", "ellerwick air, 2 radar.pcap", "corrievale, 1 valley.pcap", "corrievale, 2 flight link.pcap", "corrievale, 3 airfield.pcap", "veldmark, 1 console.pcap", "veldmark, 2 commands.pcap", "thornwick launch, 1 range network.pcap", "thornwick launch, 2 maintenance network.pcap", "skerrowmouth, 1 vessel networks.pcap", "quendale, 1 inside the drone.pcap", "blackmere, 2 maintenance wi-fi.pcap", "corvantis, 3 command network.pcap", "ostrand, 1 commands.pcap", "ostrand, 2 telemetry.pcap", "ostlemere orbital, 1 upload.pcap", "ostlemere orbital, 2 transfer server.pcap", "corrieshaw, 1 clear side.pcap", "corrieshaw, 2 radio side.pcap", "corrieshaw, 3 station network.pcap", "veskerfell, 1 mission control.pcap", "veskerfell, 2 ground station.pcap", "hexwarrin, 1 station link.pcap", "hexwarrin, 2 warning intake.pcap", "fallowbeck, 1 ship.pcap", "orrismere, 2 aircraft.pcap", "selkmoor, 3 ground station.pcap", "penhallam, 4 telemetry.pcap", "hollinsclough, 1 antenna network.pcap", "larkmoss, 3 flight.pcap", "perrimund, 5 commands and plan.pcap", "tolverne, 2 sensor messages.pcap", "vantrell, 4 uploads.pcap"} == {p.name for p in (home / "graphs").glob("*.pcap")}
    assert (home / "graphs/mavlink_2_common.lua").is_file() and (home / "graphs/kestrel practice.rules").is_file()
    assert os.access(home / "graphs/practice network/practice-network.sh", os.X_OK) and (home / "graphs/practice network/gateway.py").is_file()
    assert (home / "graphs/orbit data/kestrel-1.tle").read_bytes() == (ROOT / "scenarios/kestrel-passes/orbit data/kestrel-1.tle").read_bytes()
    assert (home / "graphs/kestrel orbital passes, start.mtgx").is_file() and (home / "graphs/kestrel orbital incident, start.mtgx").is_file()
    assert all((home / "graphs" / f"corvane relay, {x}").is_file() for x in ("start.mtgx", "result.mtgx", "channel 3.sigmf-meta", "channel 3.sigmf-data"))
    assert all((home / "graphs" / x).is_file() for x in ("aldermoor earth, start.mtgx", "aldermoor earth, result.mtgx", "aldermoor earth, pass plan.txt", "alder-1.tle", "alder-2.tle", "fennimoor deep space, start.mtgx", "fennimoor deep space, result.mtgx", "fennimoor deep space, inventory.csv", "calderbeck, terminal 17, chain.mtgx", "video-11.rules", "windlestraw, start.mtgx", "windlestraw, downlink, chain.mtgx", "windlestraw, downlink.ts", "windlestraw, practice event for misp.json", "pellingthorpe, start.mtgx", "pellingthorpe, ship email, chain.mtgx", "pellingthorpe, ship email, chain with the note.mtgx", "brackenholm shipping, start.mtgx", "brackenholm shipping, result.mtgx", "brackenholm shipping, read signals.py", "vannick bay, start.mtgx", "vannick bay, result.mtgx", "vannick bay, read ais.py", "vannick bay, stations.csv", "vannick bay, radar picture.png", "vannick bay, radar picture, with the reports.png", "ellerwick air, start.mtgx", "ellerwick air, result.mtgx", "ellerwick air, compare.py", "corrievale drone inspection, start.mtgx", "corrievale drone inspection, result.mtgx", "read-remote-id.py", "veldmark orbital, start.mtgx", "veldmark orbital, result.mtgx", "thornwick launch (training).mtgx", "thornwick launch, result of the packets.mtgx", "thornwick launch, finished chain.mtgx", "irig106.lua", "hexwarrin (training).mtgx", "hexwarrin, result of the packets.mtgx", "hexwarrin, finished chain.mtgx", "veskerfell (training).mtgx", "veskerfell, result of the packets.mtgx", "veskerfell, finished chain.mtgx", "cfdp-in-bundles.lua", "corrieshaw (training).mtgx", "corrieshaw, result of the packets.mtgx", "corrieshaw, finished chain.mtgx", "ostlemere orbital (training).mtgx", "ostlemere orbital, result of the packets.mtgx", "ostlemere orbital, finished chain.mtgx", "rebuild-file.py", "skerrowmouth and marrowstone, start.mtgx", "skerrowmouth harbor, chain.mtgx", "marrowstone teleport, chain.mtgx", "quendale blackmere corvantis, start.mtgx", "quendale aerial, chain.mtgx", "blackmere ground station, chain.mtgx", "corvantis orbital, chain.mtgx", "ostrand space, start.mtgx", "ostrand space, result.mtgx", "ostrand-envelope.lua", "envelope-guard.c", "good.envelope", "false.envelope"))
    left = {p.name for p in (app / "releases").iterdir()}
    assert {"1", "3"} < left and "2" not in left and len(left) == 3


def test_a_new_secret_word(tmp_path):
    """The old word stops, the new one works. With a service that runs, the word stays."""
    from mfs import service
    run = lambda *a, **k: subprocess.run([sys.executable, "-W", "ignore", "-m", "mfs", *a], cwd=ROOT, env=os.environ | {"MFS_STATE": str(tmp_path), "MFS_PORT": port}, capture_output=True, text=True, timeout=30)
    with socket.socket() as x:
        x.bind(("127.0.0.1", 0))
        port = str(x.getsockname()[1])
    old = run("address").stdout.strip()
    r = run("address", "--new")
    new = r.stdout.strip().splitlines()[-1]
    assert r.returncode == 0 and new != old and run("address").stdout.strip() == new
    assert (tmp_path / "service-token").stat().st_mode & 0o777 == 0o600
    p = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "mfs", "service"], cwd=ROOT, env=os.environ | {"MFS_STATE": str(tmp_path), "MFS_PORT": port}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        from mfs import certificate
        get = lambda u: urllib.request.urlopen(u, timeout=5, context=certificate.client_context(tmp_path)).status
        for _ in range(60):
            try:
                assert get(new) == 200
                break
            except OSError:
                time.sleep(0.2)
        else:
            raise AssertionError("the service did not start")
        with pytest.raises(urllib.error.HTTPError) as e:
            get(old)
        assert e.value.code == 403
        r = run("address", "--new")
        assert r.returncode == 1 and "Close Maltego first" in r.stderr and run("address").stdout.strip() == new
    finally:
        p.terminate()
        p.wait(10)


def test_the_logo_is_in_the_window_and_in_the_desktop_icon(tmp_path):
    """The approved logo: the page shows it with a name for screen readers, and `mfs icon` writes the approved picture."""
    import subprocess, sys
    from pathlib import Path
    brand = Path(__file__).parent.parent / "mfs" / "brand"
    page = (brand.parent / "copilot.html").read_text(encoding="utf-8")
    head = page[page.index("<header>"):page.index("</header>")]
    assert head.count('aria-label="Rubani"') == 1
    assert "$('name').textContent" not in page   # the title text must not replace the logo
    for path in __import__("re").findall(r' d="([^"]+)"', (brand / "rubani-logo.svg").read_text(encoding="utf-8")):
        assert path in head
    subprocess.run([sys.executable, "-m", "mfs", "icon", str(tmp_path / "icon.png")], check=True, cwd=brand.parent.parent)
    assert (tmp_path / "icon.png").read_bytes() == (brand / "rubani-icon.png").read_bytes()

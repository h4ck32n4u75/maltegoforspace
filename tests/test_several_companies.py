"""The folders with several companies: each company has its own chain. No real device takes the messages of the recordings."""
import json
import re

import pytest

import training_case as t

FOLDERS = {
    "skerrowmouth-and-marrowstone": {"Skerrowmouth Harbor": ("skerrowmouth harbor", 21), "Marrowstone Teleport": ("marrowstone teleport", 20)},
    "quendale-blackmere-corvantis": {"Quendale Aerial": ("quendale aerial", 19), "Blackmere Ground Station": ("blackmere ground station", 20), "Corvantis Orbital": ("corvantis orbital", 18)},
    "false-time": {"Fallowbeck Lines": ("fallowbeck", 19), "Orrismere Air Survey": ("orrismere", 20), "Selkmoor Ground Services": ("selkmoor", 20), "Penhallam Orbital": ("penhallam", 19)},
    "five-companies": {"Hollinsclough Relay": ("hollinsclough", 19), "Tolverne Subsea": ("tolverne", 20), "Larkmoss Weather Flight": ("larkmoss", 20), "Vantrell Orbit": ("vantrell", 22), "Perrimund Deep Space": ("perrimund", 22)}}


@pytest.mark.parametrize("folder", FOLDERS)
def test_the_chains_the_graphs_and_the_files(folder, tmp_path):
    assert [c.name for c in t.ch.read_file(t.ALL / folder / "scenarios.yaml")] == [f"{x} incident (training)" for x in FOLDERS[folder]]
    for company, (file, count) in FOLDERS[folder].items():
        detection = next(n.short_name for n in t.ch.find(f"{company} incident (training)").nodes if n.rule)
        t.chain(folder, f"{company} incident (training)", count, 4, {f"{file}, chain.mtgx": count}, detection)
    t.graphs_are_what_the_program_makes(folder, tmp_path)
    t.clean(folder, ("224.0.1.129",))                           # the group address of the time protocol PTP


@pytest.mark.parametrize("file, count", [("skerrowmouth-and-marrowstone/captures/skerrowmouth, 1 vessel networks.pcap", 3000), ("false-time/captures/fallowbeck, 1 ship.pcap", 3600), ("false-time/captures/orrismere, 2 aircraft.pcap", 1205)])
def test_a_real_display_refuses_the_sentences(file, count):
    """The checksum of each depth, position and time sentence is one too high."""
    sent = t.udp(t.ALL / file, 10110)
    assert len(sent) == count and {t.nmea(x) for x in sent} == {1}


def test_a_real_clock_ignores_the_time_messages():
    """PTP domain 200 is a reserved number."""
    sent = [x for port in (319, 320) for x in t.udp(t.ALL / "false-time/captures/orrismere, 2 aircraft.pcap", port)]
    assert len(sent) == 3012 and {x[4] for x in sent} == {200}


def test_the_wifi_has_no_frame_that_throws_a_device_out():
    kinds = {f[int.from_bytes(f[2:4], "little")] for f in t.frames(t.ALL / "quendale-blackmere-corvantis/captures/blackmere, 2 maintenance wi-fi.pcap")}
    assert not kinds & {0xC0, 0xA0}                             # deauthentication, disassociation


def test_the_logs_of_the_five_companies():
    files = sorted((t.ALL / "five-companies/practice").glob("*, zeek conn.log"))
    found = {x for p in files for x in re.findall(r"\d+\.\d+\.\d+\.\d+", p.read_text())}
    assert len(files) == 4 and found and all(x.startswith(t.EXAMPLES) for x in found)
    lines = [json.loads(x) for x in (t.ALL / "five-companies/practice/five-teams.ndjson").read_text().splitlines()]
    assert len(lines) == 6238 and all(x.startswith(t.EXAMPLES) for l in lines for x in re.findall(r"\d+\.\d+\.\d+\.\d+", json.dumps(l)))

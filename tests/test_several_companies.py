"""The folders with several companies: each company has its own chain. No real device takes the messages of the recordings."""
import pytest

import training_case as t

FOLDERS = {
    "skerrowmouth-and-marrowstone": {"Skerrowmouth Harbor": ("skerrowmouth harbor", 21), "Marrowstone Teleport": ("marrowstone teleport", 20)},
    "quendale-blackmere-corvantis": {"Quendale Aerial": ("quendale aerial", 19), "Blackmere Ground Station": ("blackmere ground station", 20), "Corvantis Orbital": ("corvantis orbital", 18)}}


@pytest.mark.parametrize("folder", FOLDERS)
def test_the_chains_the_graphs_and_the_files(folder, tmp_path):
    assert [c.name for c in t.ch.read_file(t.ALL / folder / "scenarios.yaml")] == [f"{x} incident (training)" for x in FOLDERS[folder]]
    for company, (file, count) in FOLDERS[folder].items():
        detection = next(n.short_name for n in t.ch.find(f"{company} incident (training)").nodes if n.rule)
        t.chain(folder, f"{company} incident (training)", count, 4, {f"{file}, chain.mtgx": count}, detection)
    t.graphs_are_what_the_program_makes(folder, tmp_path)
    t.clean(folder)


@pytest.mark.parametrize("file, count", [("skerrowmouth-and-marrowstone/captures/skerrowmouth, 1 vessel networks.pcap", 3000)])
def test_a_real_display_refuses_the_sentences(file, count):
    """The checksum of each depth sentence is one too high."""
    sent = t.udp(t.ALL / file, 10110)
    assert len(sent) == count and {t.nmea(x) for x in sent} == {1}


def test_the_wifi_has_no_frame_that_throws_a_device_out():
    kinds = {f[int.from_bytes(f[2:4], "little")] for f in t.frames(t.ALL / "quendale-blackmere-corvantis/captures/blackmere, 2 maintenance wi-fi.pcap")}
    assert not kinds & {0xC0, 0xA0}                             # deauthentication, disassociation

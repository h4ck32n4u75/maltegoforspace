"""The threats of the AA22-076 example quote the advisory word for word (error log, row 238).
Source: https://www.cisa.gov/news-events/cybersecurity-advisories/aa22-076a, compared with the page on 2026-12-30."""
import re

import yaml

from mfs import taxonomy as tx

FOLDER = tx.ROOT / "scenarios/aa22-076-satcom"
QUOTES = {
    "00": ["The presence of insecure remote access tools", "facilitating communications to and from SATCOM terminals"],
    "01": ["Unauthorized use of local or backup accounts within SATCOM networks."],
    "02": ["Threat actors are known to exploit trust relationships between providers and their customers to gain access to customer networks and data."],
    "03": ["Network traffic from SATCOM networks to other unexpected network segments."],
    "04": ["Brute force login attempts over SATCOM network segments."],
    "05": ["Unexpected SATCOM terminal to SATCOM terminal traffic."],
    "06": ["immediately patch known exploited vulnerabilities"],
}


def test_each_threat_quotes_the_advisory():
    threats = yaml.safe_load((FOLDER / "scenarios.yaml").read_text())["scenarios"][0]["analytics"]
    assert {t["eten"][-2:]: re.findall(r"'([^']+)'", t["description"]) for t in threats} == QUOTES


def test_no_text_says_that_the_advisory_describes_an_incident():
    for p in (tx.ROOT / "README.md", FOLDER / "README.md"):
        t = " ".join(p.read_text().split()).lower()
        assert "threats are real" not in t and "real activity" not in t and "actual activity" not in t, p


def test_source_is_observable_or_synthetic():
    """NR-04 (error log, row 240)."""
    from mfs import entities
    assert {f.help for s in entities.specs().values() if s.type_id.startswith("meteorstorm.AN.") for f in s.fields if f.name == "source"} == {"observable or synthetic."}
    for p in tx.ROOT.glob("scenarios/*/scenarios.yaml"):
        for s in yaml.safe_load(p.read_text())["scenarios"]:
            assert {a["source"] for a in s.get("analytics") or []} <= {"observable", "synthetic"}, p

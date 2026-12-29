"""METEORSTORM is described with its published words, in each text for a user or a model."""
import json, re
from pathlib import Path

R = Path(__file__).resolve().parent.parent
FILES = [R / "README.md", *sorted((R / "docs").rglob("*.md")), *sorted((R / "mfs").glob("*.py")), R / "mfs/texts/en.json"]
WRONG = r"no space system|no system in space|part of a space system|every element of a\s+space platform|chains of space incidents|analysis \(AN\)|one name and one layer|list of (tags with fixed )?names"


def test_no_text_makes_the_framework_smaller():
    assert [(f.name, m[0]) for f in FILES for m in re.finditer(WRONG, f.read_text(), re.I)] == []


def test_the_published_description_is_used():
    d = json.loads((R / "taxonomy/machinetag.json").read_text())["description"]
    for f in ("mfs/texts/en.json", "docs/training/2-meteorstorm.md"):
        assert d in " ".join((R / f).read_text().split()), f

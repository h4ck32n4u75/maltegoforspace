"""The info buttons show the published text, word for word."""
import json
import re

from mfs import normative, skills, success, taxonomy as tx


def test_each_text_is_cut_from_its_file():
    t = normative.table()
    for i, f in enumerate(t["functions"]):
        file = (skills.FOLDER / f"{skills.FUNCTIONS[i]}.md").read_text(encoding="utf-8")
        assert f["text"] in file and skills.PROGRAM.strip() not in f["text"]
        assert [int(n) for n in f["steps"]] == skills.steps(i)
        assert all(s in file and s.startswith(f"{n}. ") for n, s in f["steps"].items())
        for _, where, words in success.CONDITIONS[i]:
            got = f["clauses"][success.clause(i, where)]
            if str(where).startswith("NR-"):
                assert got == ""                      # the register is not public
            else:
                assert got in file and normative.flat(words) in normative.flat(got), (i + 1, where, words)
        lines = [l for l in f["text"].split("\n") if l.strip()]          # no part is lost, and the order stays
        assert [l for _, b in normative.blocks(f["text"]) for l in b.split("\n") if l.strip()] == lines


def test_each_element_has_the_words_of_the_taxonomy():
    d = json.loads(tx.FILE.read_text(encoding="utf-8"))
    said = {x["description"] for v in d["values"] for x in v["entry"]} | {p["description"] for p in d["predicates"]}
    e = normative.table()["elements"]
    assert set(e) == {f"{a}:{b}" for a, b in tx.elements()} and all(r[1] in said for x in e.values() for r in x["rows"])
    assert e["AN:THR"]["rows"][0] == ["AN-THR: Threat", tx.elements()["AN", "THR"].definition]


def test_no_text_of_the_register():
    assert not re.search(r"TLP:GREEN|Interim default", json.dumps(normative.table()))

import logging
import os
import random
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from mfs import chain, entities, graphfile, icons, keystore, layout, taxonomy as tx

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "scenarios/aa22-076-satcom/scenarios.yaml"


def test_types():
    assert len(tx.elements()) == 30 and len(entities.specs()) == 41
    for e in tx.elements().values():
        s = entities.specs()[e.type_id]
        assert e.definition in s.description and e.name in s.title
        assert s.display == "short_name" and s.value.name == e.main_property


def test_no_key_field_in_a_graph():
    assert not [f.name for s in entities.specs().values() for f in s.all_fields if "key" in f.name.lower()]


def test_each_type_has_its_own_icon():
    big = {icons.render(s.icon)[96] for s in entities.specs().values()}
    small = {icons.render(s.icon)[24] for s in entities.specs().values()}
    assert len(big) == len(small) == 40  # the old answer type has the icon of the new one


def test_classes_equal_files():
    for t, c in entities.classes().items():
        x = ET.fromstring(entities.to_xml(entities.specs()[t]))
        assert {f.get("name") for f in x.iter("Field")} == {p.name for p in c.entity_properties.values()}


def test_example(tmp_path):
    (a, items), = graphfile.build(EXAMPLE, tmp_path / "a")
    (b, _), = graphfile.build(EXAMPLE, tmp_path / "b")
    assert a.read_bytes() == b.read_bytes()
    assert len(items) == 22 and not layout.overlaps(items)
    x = {i.layer: set() for i in items}
    for i in items:
        x[i.layer].add(i.x)
    order = [x[l] for l in tx.LAYERS]
    assert all(len(c) == 1 for c in order) and [min(c) for c in order] == sorted(min(c) for c in order)
    with zipfile.ZipFile(a) as z:
        g = z.read("Graphs/Graph1.graphml").decode()
        ET.fromstring(g)
    assert g.count("<edge ") == 21 and g.count("Target of Exploitation</mtg:Value>") == 7


@pytest.mark.parametrize("seed", range(40))
def test_no_overlap_in_random_chains(seed):
    r = random.Random(seed)
    items, last = [], []
    for layer, tag in (("PCE", "TE"), ("SEG", "GR"), ("SVC", "CP"), ("AST", "HW")):
        now = [layout.Item(f"{layer}{n}", layer, tag, "W" * r.randint(2, 32), r.sample(last, r.randint(1, min(3, len(last)))) if last else [])
               for n in range(r.randint(1, 9))]
        items += now
        last = [i.key for i in now]
    up = [i.key for i in items]
    items += [layout.Item(f"AN{n}", "AN", r.choice(list(layout.AN_ORDER)), "W" * r.randint(2, 32), r.sample(up, r.randint(1, 2))) for n in range(r.randint(0, 12))]
    layout.place(items, "Target of Resilience Enhancement")
    assert not layout.overlaps(items)


@pytest.mark.parametrize("change,message", [
    (lambda c: c["analytics"][0].update(target_refs=["AST:SW:Software:09"]), "not in the chain"),
    (lambda c: c["analytics"][0].update(target_refs=[]), "no target"),
    (lambda c: c["analytics"][0].update(target_type="TRE"), "target type"),
    (lambda c: c["analytics"][0].update(eten="AN:XXX:Threat:00"), "no type AN-XXX"),
    (lambda c: c["analytics"][0].update(short_name="x" * 33), "limit is 32"),
    (lambda c: c["pces"][0]["segments"][0].update(additional_parents=["SVC:CP:Control Plane:00"]), "wrong layer"),
])
def test_a_fault_stops_the_build(change, message):
    import yaml
    c = yaml.safe_load(EXAMPLE.read_text())["scenarios"][0]
    change(c)
    with pytest.raises(ValueError, match=message):
        chain.must_be_good(chain.parse(c))


def test_keys_never_reach_a_log(caplog):
    keystore.Redact.know("abcdef-123456")
    r = logging.LogRecord("x", 20, "f", 1, "GET %s", ("https://api.n2yo.com/a?apiKey=QQQ-WWW-EEE&x=1 abcdef-123456 sk-ant-api03-zzz",), None)
    keystore.Redact().filter(r)
    assert not any(k in r.getMessage() for k in ("QQQ", "abcdef-123456", "zzz")) and "x=1" in r.getMessage()
    try:
        raise RuntimeError("url?apiKey=TOPSECRETVALUE")
    except RuntimeError:
        import sys
        r = logging.LogRecord("x", 40, "f", 1, "fault", (), sys.exc_info())
    keystore.Redact().filter(r)
    assert "TOPSECRETVALUE" not in logging.Formatter().format(r)


def test_plain_text_key_store_is_refused(monkeypatch):
    import keyring
    from keyring.backends import null
    monkeypatch.setattr(keyring, "get_keyring", lambda: null.Keyring())
    with pytest.raises(keystore.KeyStoreError):
        keystore.put("n2yo", "test-value-1")


@pytest.mark.skipif(sys.platform != "linux", reason="only for the key store of Linux")
def test_a_read_makes_no_new_key_store(monkeypatch):
    """A new user has no key store yet. The library would make one and wait for a password, so 'mfs doctor' did not end."""
    import secretstorage
    from keyring.backends import SecretService
    b, calls = SecretService.Keyring(), []

    class Bus:
        def close(self): pass

    def no_collection(bus, *a):
        raise secretstorage.exceptions.ItemNotFoundException("no default")
    monkeypatch.setattr(keystore, "_backend", lambda: b)
    monkeypatch.setattr(secretstorage, "dbus_init", Bus)
    monkeypatch.setattr(secretstorage, "Collection", no_collection)
    monkeypatch.setattr(SecretService.Keyring, "get_password", lambda *a: calls.append(a))
    assert keystore.get("n2yo") is None and keystore.get("model-anthropic") is None and not calls


@pytest.mark.skipif(not os.environ.get("MFS_TEST_KEYSTORE"), reason="it uses the password store of the user: only with MFS_TEST_KEYSTORE=1")
def test_real_key_store(monkeypatch):
    monkeypatch.delenv("PYTHON_KEYRING_BACKEND", raising=False)
    import keyring
    keyring.core.init_backend()
    monkeypatch.setattr(keystore, "APP", "maltego-for-space-test")
    try:
        keystore.put("n2yo", "dummy-value-for-test")
    except keystore.KeyStoreError as e:
        pytest.skip(str(e))
    assert keystore.get("n2yo") == "dummy-value-for-test" and keystore.delete("n2yo") and keystore.get("n2yo") is None

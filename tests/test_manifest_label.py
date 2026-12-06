"""The signed list's manifest names no test set (owner, 2026-12-05, clean-up PR B: "Correct
the "EMS-TEST" label in manifest.json; the bank and kit fingerprints must not change").
"""
import hashlib
import json

from engine.bank import BANK_DIR, TEST_SET

MANIFEST = json.loads((BANK_DIR / "manifest.json").read_text())


def test_the_manifest_names_the_ems_set_not_the_test_list():
    assert TEST_SET not in json.dumps(MANIFEST)
    assert MANIFEST["converted_by"] == "EdgeCDSS export_pocket_bank.py (EMS set, 2026-11-15); signed in Pocket"
    assert MANIFEST["set"] == "EMS"


def test_the_label_left_the_fingerprints_alone():
    for name in ("bank.json", "kit.json"):
        assert hashlib.sha256((BANK_DIR / name).read_bytes()).hexdigest() == MANIFEST["sha256"][name]
    assert MANIFEST["sha256"] == {
        "bank.json": "0bf1938e0644269f228f484bc98bce4b5bd1cc10cf8fc0c1bd54c285225daa2a",
        "kit.json": "dc2ba5a1885784334e9f4c11eca7369cea0d44e45dc535bb372ce570b6b28aff"}

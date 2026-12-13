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
    """The label changed no fingerprint. The bank's moved once since, with the dose-check
    signing of 2026-12-06 (tests/test_dose_check_read.py), then with the dose rulings of the same day
    (tests/test_dose_rulings_read.py), EMS-004's adult-dose cap (tests/test_adult_dose_cap.py) and
    the child caps (tests/test_child_cap.py), with the v2.0 label (tests/test_list_label.py), and with the adult midazolam anticonvulsant
    line's category (tests/test_midazolam_adult_category.py);
    the kit's has not."""
    for name in ("bank.json", "kit.json"):
        assert hashlib.sha256((BANK_DIR / name).read_bytes()).hexdigest() == MANIFEST["sha256"][name]
    assert MANIFEST["sha256"] == {
        "bank.json": "fa9f2d468fd26f7fc81fce5d69f70ac04601bbeeee5fbaf332aacb3d0b48a432",   # 2026-12-13, EMS-158 to 160 filed under seizure
        "kit.json": "dc2ba5a1885784334e9f4c11eca7369cea0d44e45dc535bb372ce570b6b28aff"}

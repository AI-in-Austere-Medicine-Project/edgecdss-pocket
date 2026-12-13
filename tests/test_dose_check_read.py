"""Dose check, owner, 2026-12-06: "For these 17 the table only rounds to a drawable volume,
so the per-kg dose stays: EMS-006, 044, 045, 046, 062, 063, 086, 102, 132, 133, 134, 135,
141, 165, 166, 167, 168. Mark them individually read. ... Change no doses yet."

The owner read each one against its page in the dose-check packet (weight table against the
per-kg dose, kept outside the repository). EMS-006 was already individually read (signing
batch 1, 2026-11-22) and keeps its record; the other 16 change from bulk-signed to read.

This is a new signing of bank.json, so "fent" leaves fentanyl's aliases in it (owner,
2026-12-05, docs/NEXT_SIGNING.md item 1). Nothing else in any entry changes: no dose, cap,
floor, route, indication, quote or caution.
"""
import hashlib
import json

from engine.bank import BANK_DIR, BULK, READ, load_bank
from grammar.vocabulary import REMOVED, build

BANK = load_bank(BANK_DIR)
BY_ID = {e["ems_id"]: e for e in BANK.entries}
RULED = ["EMS-%03d" % n for n in (6, 44, 45, 46, 62, 63, 86, 102, 132, 133, 134, 135, 141,
                                  165, 166, 167, 168)]
NOTE = ("dose-check packet, read against the page by the owner, 2026-12-06: the weight "
        "table only rounds to a drawable volume; the per-kg dose stays")
# Everything in the list except each entry's review, review_note and the "fent" alias, as
# signed on 2026-11-22 (Pocket main 0013df3).
UNCHANGED = "938c9cbdcff784eeb7a22036ffcc6ae01b7e7a7a56d41db05a2e6b2820b7f01f"
# The label before v2.0; the v2.0 label changed nothing else (tests/test_list_label.py, 2026-12-11).
OLD_LABEL = "1.5.0+2026-11-22.ems-signed"


def test_the_seventeen_are_individually_read():
    assert all(BY_ID[i]["review"] == READ for i in RULED)


def test_the_sixteen_carry_the_dose_check_note_and_ems_006_keeps_its_own():
    assert all(BY_ID[i]["review_note"] == NOTE for i in RULED if i != "EMS-006")
    assert BY_ID["EMS-006"]["review_note"] == "EMS signing batch 1, 2026-11-22"


def test_the_manifest_counts_follow():
    m = json.loads((BANK_DIR / "manifest.json").read_text())
    entries = BANK.entries + BANK.silent
    # 62 and 144 at this signing; the dose rulings of the same day (tests/test_dose_rulings_read.py)
    # read seven more: 69 and 137.
    assert m["counts"]["individually_read"] == sum(e["review"] == READ for e in entries) == 69
    assert m["counts"]["bulk_signed"] == sum(e["review"] == BULK for e in entries) == 137


def test_fent_left_the_list_in_this_signing():
    assert not any("fent" in (e.get("aliases") or []) for e in BANK.entries + BANK.silent)
    assert not REMOVED
    assert "fent" not in build(BANK).drug_terms


def test_no_dose_or_other_signed_text_changed():
    b = json.loads((BANK_DIR / "bank.json").read_text())

    from tests.test_dose_rulings_read import RULED      # the later rulings of the same day
    def rest(e):
        e = dict(e)
        e.pop("review", None), e.pop("review_note", None)
        if e["ems_id"] in RULED:
            e.pop("disagreement", None), e.pop("ruling", None)
        if e["ems_id"] == "EMS-004":                       # adult-dose cap, owner rule 2026-12-06
            e["cap"] = {"max_cumulative": None, "max_single": None}
            e.pop("ruling", None)
        if e["ems_id"] in ("EMS-003", "EMS-036", "EMS-037", "EMS-102", "EMS-103", "EMS-104", "EMS-105", "EMS-106", "EMS-107", "EMS-108"):   # child cap, tests/test_child_cap.py
            e["cap"]["max_single"] = None
            if (e.get("ruling") or "").startswith("Owner ruling 2026-12-06: a child's dose never"):
                e.pop("ruling", None)
        e["aliases"] = [a for a in e.get("aliases") or [] if a != "fent"]
        if e["ems_id"] in ("EMS-158", "EMS-159", "EMS-160"):   # filed under seizure, tests/test_midazolam_adult_category.py
            e["indication_class"] = "opioid withdrawal"
        return e
    blob = json.dumps([rest(e) for e in b["entries"]] + [b["signed_silent"], b["no_signed_dose"],
                      b["unsigned_left_out"], OLD_LABEL, b["set"], b["notice"]],
                      sort_keys=True, ensure_ascii=False)
    assert hashlib.sha256(blob.encode()).hexdigest() == UNCHANGED


def test_the_grammar_and_dry_runs_name_this_list():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    g = json.loads((root / "voice" / "hearing_list.json").read_text())
    assert g["bank_hash"] == BANK.hash

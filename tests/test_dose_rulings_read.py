"""Dose rulings, owner, 2026-12-06. "Signed: Andrew Azelton. Mark each entry individually
read and note the table disagreement in its record."

Per-kg dose stands, no change to what Pocket gives: EMS-081 (epinephrine IV, arrest, 500 g),
EMS-131 (ketamine IV, pain, 24 to 36 kg), EMS-114 (hydroxocobalamin, 2 kg), EMS-199
(pralidoxime IM, 20 to 23 kg), EMS-103 and EMS-104 (fentanyl IV and IM, 6 kg).
Atropine EMS-024 (owner, later the same day): "the row stands ... Pocket keeps 0.02 mg/kg up to
the printed maximum of 2 mL (0.8 mg). Record that the table's repeated 1.3 mL at 30 to 36 kg
is treated as a slip." No dose changes.
Dextrose EMS-052: "Pocket matches the page. Mark it individually read. No change."

Each record carries the table's disagreement and the ruling, as EMS-037, 149 and 150 do.
EMS-024 was already individually read (signing batch 1) and keeps its review note.
"""
import hashlib
import json

from engine.bank import BANK_DIR, BULK, READ, load_bank

BANK = load_bank(BANK_DIR)
BY_ID = {e["ems_id"]: e for e in BANK.entries}
NOTE = "dose rulings, owner, 2026-12-06 (signed Andrew Azelton): read against the page; see disagreement and ruling"
STANDS = "Owner ruling 2026-12-06: the per-kg dose stands; no change to what Pocket gives."
RULED = {
    "EMS-081": ("500 g band: the table prints 0.5 mL of 1:10,000 (0.05 mg, 0.1 mg/kg), ten times "
                "0.01 mg/kg (0.05 mL), out of step with every other band.",
                STANDS + " 0.01 mg/kg; the table's 0.5 mL is out of step with every other band."),
    "EMS-131": ("The table prints 'None' up to 23 kg, then 0.1 mL (10 mg) at 24-36 kg: 0.28-0.42 "
                "mg/kg, above 0.2 mg/kg.",
                STANDS + " 0.2 mg/kg at 24 to 36 kg."),
    "EMS-114": ("2 kg band: the table prints 8.4 mL x 25 mg/mL = 210 mg (105 mg/kg); 70 mg/kg x "
                "2 kg is 5.6 mL. 8.4 mL is the 3 kg dose.",
                STANDS + " 70 mg/kg at 2 kg."),
    "EMS-199": ("20-23 kg band: the table prints 8 mL = 400 mg (50 mg/mL), above the 300-345 mg "
                "that 15 mg/kg gives.",
                STANDS + " 15 mg/kg at 20 to 23 kg."),
    "EMS-103": ("6 kg band: the table prints 0.08 mL = 4 mcg, below the 6 mcg that 1 mcg/kg gives; "
                "the table repeats its 4 kg row.",
                STANDS + " 1 mcg/kg at 6 kg; the table repeats its 4 kg row."),
    "EMS-104": ("6 kg band: the table prints 0.08 mL = 4 mcg, below the 6 mcg that 1 mcg/kg gives; "
                "the table repeats its 4 kg row.",
                STANDS + " 1 mcg/kg at 6 kg; the table repeats its 4 kg row."),
    "EMS-024": ("30-36 kg band: the table prints 1.3 mL = 0.52 mg (printed 0.5 mg, as at 24-29 kg), "
                "below the 0.6-0.72 mg that 0.02 mg/kg gives.",
                "Owner ruling 2026-12-06: the row stands; Pocket keeps 0.02 mg/kg up to the printed "
                "maximum of 2 mL (0.8 mg). The table's repeated 1.3 mL at 30 to 36 kg is treated as a "
                "slip (on the formulary misprint list)."),
    "EMS-052": (None,
                "Owner ruling 2026-12-06: Pocket matches the page (1 g/kg, 10 mL/kg of D10W, max "
                "250 mL); no change."),
}
# Everything in the list except review, review_note, disagreement and ruling of the seven
# ruled entries, as on main 6630c1a: the hash below.
# The label before v2.0; the v2.0 label changed nothing else (tests/test_list_label.py, 2026-12-11).
OLD_LABEL = "1.5.0+2026-11-22.ems-signed"


def test_each_ruled_entry_is_individually_read():
    assert all(BY_ID[i]["review"] == READ for i in RULED)
    assert all(BY_ID[i]["review_note"] == NOTE for i in RULED if i != "EMS-024")
    assert BY_ID["EMS-024"]["review_note"] == "EMS signing batch 1, 2026-11-22"


def test_each_record_notes_the_table_disagreement_and_the_ruling():
    for i, (disagreement, ruling) in RULED.items():
        assert (BY_ID[i].get("disagreement"), BY_ID[i].get("ruling")) == (disagreement, ruling), i
    assert "disagreement" not in BY_ID["EMS-052"]          # Pocket matches the page


def test_the_manifest_counts_follow():
    m = json.loads((BANK_DIR / "manifest.json").read_text())
    entries = BANK.entries + BANK.silent
    assert m["counts"]["individually_read"] == sum(e["review"] == READ for e in entries) == 69
    assert m["counts"]["bulk_signed"] == sum(e["review"] == BULK for e in entries) == 137


def _rest() -> str:
    b = json.loads((BANK_DIR / "bank.json").read_text())

    def rest(e):
        e = dict(e)
        if e["ems_id"] in RULED:
            for k in ("review", "review_note", "disagreement", "ruling"):
                e.pop(k, None)
        if e["ems_id"] == "EMS-004":                       # adult-dose cap, tests/test_adult_dose_cap.py
            e["cap"] = {"max_cumulative": None, "max_single": None}
            e.pop("ruling", None)
        if e["ems_id"] in ("EMS-003", "EMS-036", "EMS-037", "EMS-102", "EMS-103", "EMS-104", "EMS-105", "EMS-106", "EMS-107", "EMS-108"):   # child cap, tests/test_child_cap.py
            e["cap"]["max_single"] = None
            if (e.get("ruling") or "").startswith("Owner ruling 2026-12-06: a child's dose never"):
                e.pop("ruling", None)
        if e["ems_id"] in ("EMS-158", "EMS-159", "EMS-160"):   # filed under seizure, tests/test_midazolam_adult_category.py
            e["indication_class"] = "opioid withdrawal"
        return e
    blob = json.dumps([rest(e) for e in b["entries"]] + [b["signed_silent"], b["no_signed_dose"],
                      b["unsigned_left_out"], OLD_LABEL, b["set"], b["notice"]],
                      sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def test_nothing_else_in_the_list_changed():
    assert _rest() == "187a03344ea25cf1930f6cc5d7c6a27c0938583d83072146a9780f01251f85b4"


def test_the_grammar_names_this_list():
    from pathlib import Path
    g = json.loads((Path(__file__).resolve().parents[1] / "voice" / "hearing_list.json").read_text())
    assert g["bank_hash"] == BANK.hash

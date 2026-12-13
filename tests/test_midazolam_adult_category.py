"""The adult midazolam anticonvulsant line's category (owner, 2026-12-13): EMS-158, EMS-159 and EMS-160,
"Anticonvulsant; EtOH withdrawal" (formulary p.43), were filed under "opioid withdrawal", which is wrong.
They are filed under "seizure", with the children's anticonvulsant line (EMS-165 to EMS-167). Signed
content: the owner's merge is the signature. Nothing else in the entries changes."""
import json
import pathlib

from engine.bank import BANK_DIR, load_bank

ROOT = pathlib.Path(__file__).resolve().parents[1]
BANK = load_bank(BANK_DIR)
ADULT = ("EMS-158", "EMS-159", "EMS-160")


def test_the_adult_anticonvulsant_line_is_filed_under_seizure():
    for e in BANK.entries:
        if e["ems_id"] in ADULT:
            assert e["indication"] == "Anticonvulsant; EtOH withdrawal"
            assert e["indication_class"] == "seizure", e["ems_id"]


def test_opioid_withdrawal_holds_buprenorphine_only():
    assert {e["drug"] for e in BANK.entries if e["indication_class"] == "opioid withdrawal"} == {"buprenorphine"}


def test_every_midazolam_anticonvulsant_line_is_under_seizure():
    for e in BANK.entries:
        if e["drug"] == "midazolam" and e["indication"].startswith("Anticonvulsant"):
            assert e["indication_class"] == "seizure", e["ems_id"]

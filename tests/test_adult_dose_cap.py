"""A child's dose never exceeds the adult dose (owner rule, 2026-12-06, signed Andrew Azelton):
"Acetaminophen IV, child, EMS-004: a child's dose never exceeds the adult dose, here 1 g.
Owner rule, since the page prints no cap. Pocket says "Capped at the adult dose." ...
change only EMS-004 for now."

EMS-004 (15 mg/kg, "over ten minutes") passes EMS-002's 1 g above 66.7 kg. Its single cap is
now the adult dose, marked as such, and Pocket says so in place of "Capped at the signed
maximum." Ten more child entries carry one since 2026-12-06 (tests/test_child_cap.py).
"""
import pytest

from engine.bank import BANK_DIR, load_bank
from engine.session import CAPPED_ADULT, boot

BANK = load_bank(BANK_DIR)
BY_ID = {e["ems_id"]: e for e in BANK.entries}


def _said(kg, years):
    s = boot(log=lambda r: None)
    t = s.handle(f"acetaminophen for fever iv child {kg} kilos {years} years")
    if t.kind == "readback":
        t = s.handle("confirm")
    assert t.kind == "dose", t.written_text
    return t.written_text


def test_the_words():
    assert CAPPED_ADULT == "Capped at the adult dose."


@pytest.mark.parametrize("kg, years", [(67, 14), (80, 15), (120, 17)])
def test_above_the_adult_dose_the_child_gets_one_gram(kg, years):
    assert _said(kg, years) == ("Acetaminophen one thousand milligrams. Capped at the adult dose. One hundred mils of "
                                "one gram per one hundred. Over ten minutes.")


@pytest.mark.parametrize("kg, years, said", [
    (66, 14, "Acetaminophen nine hundred and ninety milligrams. Ninety-nine mils of one gram per one hundred. Over ten minutes."),
    (20, 6, "Acetaminophen three hundred milligrams. Thirty mils of one gram per one hundred. Over ten minutes."),
])
def test_below_it_nothing_changes(kg, years, said):
    assert _said(kg, years) == said


def test_the_record_holds_the_rule_and_only_ems_004_has_it():
    cap = BY_ID["EMS-004"]["cap"]["max_single"]
    assert (cap["value"], cap["units"], cap["adult_dose"]) == (1.0, "g", "EMS-002")
    assert BY_ID["EMS-002"]["rule"] == {"max": 1.0, "min": 1.0, "per_kg": False, "units": "g"}
    assert "never exceeds the adult dose" in BY_ID["EMS-004"]["ruling"]
    from tests.test_child_cap import CAPS                  # the owner's ruling of 2026-12-06 adds ten
    assert sorted(e["ems_id"] for e in BANK.entries + BANK.silent
                  if ((e.get("cap") or {}).get("max_single") or {}).get("adult_dose")) == sorted(["EMS-004", *CAPS])

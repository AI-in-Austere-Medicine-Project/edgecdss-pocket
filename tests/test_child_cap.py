"""Owner ruling, 2026-12-06 (signed Andrew Azelton): "Child cap, for EMS-003, 036, 037 and 102
to 108: a child's dose never exceeds the adult's signed maximum for the same drug, route and
use. Where the adult dose is a range, the cap is the top of the range, not the low end Pocket
serves."

Each child entry's single cap is its adult entry's maximum, marked as such (as EMS-004's is,
2026-12-06); Pocket says "Capped at the adult dose." Below the weight where it first applies,
nothing changes.
"""
import pytest

from engine.bank import BANK_DIR, load_bank
from engine.session import CAPPED_ADULT, boot

BANK = load_bank(BANK_DIR)
BY_ID = {e["ems_id"]: e for e in BANK.entries}

# child entry: (adult entry, cap as the record logs it, phrase, first kg capped, dose a kg below)
CAPS = {
    "EMS-003": ("EMS-001", "650 mg", "acetaminophen for fever po child {} kilos", 44, "645 mg"),
    "EMS-036": ("EMS-034", "1000 mg", "calcium chloride for blood product administration iv child {} kilos", 101, "1000 mg"),
    "EMS-037": ("EMS-033", "1000 mg", "calcium chloride for calcium channel blocker overdose iv child {} kilos", 51, "1000 mg"),
    "EMS-102": ("EMS-092", "100 mcg", "fentanyl for pain i n child {} kilos", 67, "99 mcg"),
    "EMS-103": ("EMS-090", "100 mcg", "fentanyl for pain iv child {} kilos", 101, "100 mcg"),
    "EMS-104": ("EMS-091", "100 mcg", "fentanyl for pain im child {} kilos", 101, "100 mcg"),
    "EMS-105": ("EMS-096", "100 mcg", "fentanyl for crush injury iv child {} kilos", 101, "100 mcg"),
    "EMS-106": ("EMS-097", "100 mcg", "fentanyl for crush injury im child {} kilos", 101, "100 mcg"),
    "EMS-107": ("EMS-099", "100 mcg", "fentanyl for procedural sedation iv child {} kilos", 101, "100 mcg"),
    "EMS-108": ("EMS-100", "100 mcg", "fentanyl for procedural sedation im child {} kilos", 101, "100 mcg"),
}


def _dose(phrase, kg):
    s = boot(log=lambda r: None)
    t = s.handle(phrase.format(kg))
    if t.kind == "readback":
        t = s.handle("confirm")
    assert t.kind == "dose", t.written_text
    return t


@pytest.mark.parametrize("ems_id", sorted(CAPS))
def test_from_the_first_capped_weight_the_child_gets_the_adult_maximum(ems_id):
    _, cap, phrase, kg, _ = CAPS[ems_id]
    for w in (kg, kg + 20, 150):
        t = _dose(phrase, w)
        assert t.data["record"]["dose"] == cap, (w, t.written_text)
        assert CAPPED_ADULT in t.written_text


@pytest.mark.parametrize("ems_id", sorted(CAPS))
def test_a_kilo_below_nothing_changes(ems_id):
    _, _, phrase, kg, below = CAPS[ems_id]
    t = _dose(phrase, kg - 1)
    assert t.data["record"]["dose"] == below and "Capped" not in t.written_text, t.written_text


@pytest.mark.parametrize("ems_id", sorted(CAPS))
def test_the_cap_is_the_adult_maximum_the_top_of_a_range(ems_id):
    adult = BY_ID[CAPS[ems_id][0]]
    child = BY_ID[ems_id]
    assert (adult["drug"], adult["route"], adult["population"]) == (child["drug"], child["route"], "adult")
    cap = child["cap"]["max_single"]
    assert cap["adult_dose"] == adult["ems_id"]
    assert (cap["value"], cap["units"]) == (adult["rule"]["max"], adult["rule"]["units"])
    assert "never exceeds the adult's signed maximum" in cap["rule"]
    assert "never exceeds the adult" in child["ruling"] or ems_id in ("EMS-037", "EMS-103", "EMS-104")   # their own ruling stays


def test_only_these_and_ems_004_carry_an_adult_cap():
    have = [e["ems_id"] for e in BANK.entries + BANK.silent
            if ((e.get("cap") or {}).get("max_single") or {}).get("adult_dose")]
    assert sorted(have) == sorted([*CAPS, "EMS-004"])

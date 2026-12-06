"""Rulings, owner, 2026-12-06 (dose check). Neither changes what Pocket says; each is pinned
so a later change cannot undo it quietly.

1. "EMS-190 ondansetron: keep the floor as the row prints it, above 6 kg." The row prints
   "Only if >6kg"; the table prints a dose in its 6 kg band. Pocket holds at 6 kg and doses
   above it.
2. "Low end of a signed range: confirmed for Pocket, provided it says the range aloud with
   the dose." A ranged dose (not an infusion rate) serves its minimum
   (engine/contracts.resolve_dose) and then says "Signed range ..." in the same turn.
"""
import pytest

from engine import contracts
from engine.bank import BANK_DIR, load_bank
from engine.session import NO_DOSE_AT_WEIGHT, boot
from tests.test_ems_reachable import UNREACHABLE, reach

BANK = load_bank(BANK_DIR)
BY_ID = {e["ems_id"]: e for e in BANK.entries}
RANGED = [e for e in BANK.entries if e["rule"]["min"] != e["rule"]["max"]
          and contracts.classify_units(e["rule"]["units"], bool(e["rule"]["per_kg"]))[0] != contracts.RATE]


def _says(*phrases):
    s = boot(log=lambda r: None)
    out = None
    for p in phrases:
        out = s.handle(p)
    return out


def test_ondansetron_im_floor_is_above_six_kilos_as_the_row_prints():
    floor = BY_ID["EMS-190"]["min_weight"]
    assert (floor["kg"], floor["exclusive"]) == (6.0, True) and ">6kg" in floor["from"]
    held = _says("ondansetron for nausea im child 6 kilos one years")
    assert (held.kind, held.written_text) == ("hold", NO_DOSE_AT_WEIGHT)
    dosed = _says("ondansetron for nausea im child 7 kilos one years", "confirm")
    assert dosed.kind == "dose" and dosed.written_text.startswith("Ondansetron zero point seven milligrams.")


def test_there_are_twenty_eight_ranged_doses():
    assert len(RANGED) == 28


@pytest.mark.parametrize("e", RANGED, ids=lambda e: e["ems_id"])
def test_a_ranged_dose_serves_its_minimum_and_says_the_range_aloud(e):
    got = reach(e)
    if got is None:
        assert e["ems_id"] in UNREACHABLE          # EMS-170: two entries alike, never reached
        return
    dose, _logged, kg = got
    assert dose.kind == "dose"
    low = e["rule"]["min"] * (kg if e["rule"]["per_kg"] else 1)          # the bottom of the range
    assert dose.data["record"]["dose"] == f"{low:g} {e['rule']['units'].split('/')[0]}"
    assert "Signed range " in dose.text and "Signed range " in dose.written_text
    assert dose.text.index("Signed range") > 0                  # with the dose, in the same turn

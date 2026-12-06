"""An independent dose check (owner, 2026-12-05, clean-up PR A): "where the formulary row
prints both a dose and a volume, Pocket's volume must equal the printed one."

The printed row is each signed entry's quote (the formulary's own cells, copied word for
word when it was signed). Pocket's volume comes from the signed kit vial (engine/vials.py,
the same call the session makes). The two are worked out separately, so a wrong vial, a
wrong strength or a rounding slip shows as a mismatch. No dose is changed here.

Two kinds of printed volume are checked:
- a dose with its volume ("100mg 5mL", "25-50mg 0.25-0.5mL", "Max: 1mg(1mL)"): Pocket's
  volume for that dose must equal the printed volume (each end of a range);
- a dose per kg with a volume cap ("0.1mg/kg Max: 1mL"): at no weight from 1 to 120 kg may
  Pocket's volume exceed the printed cap.

Not checked, by design: entries pinned to a vial (Pocket says milligrams only), and the one
entry with no signed vial (dextrose 25 g, 250 mL: Pocket says no volume).
"""
import re

import pytest

from engine import contracts, vials
from engine.bank import BANK_DIR, load_bank
from engine.session import signed_as_infusion

BANK = load_bank(BANK_DIR)
NUM = r"(\d+(?:\.\d+)?)"
# A dose (not per kg), an optional ratio such as (1:10,000), then its volume.
PAIR = re.compile(rf"{NUM}(?:\s*-\s*{NUM})?\s*(mcg|mg|g|G)\b(?!\s*/\s*kg)(?:\s*\(1:[\d,]+\))?"
                  rf"\s*\(?\s*{NUM}(?:\s*-\s*{NUM})?\s*m[lL]\b")
# A dose per kg, then a volume cap.
CAP = re.compile(rf"/kg\)?\s*(?:\([^)]*\)\s*)?(?:Min:? [\d.]+\s*mg\s*)?Max:?\s*{NUM}\s*m[lL]\b", re.I)
VOLUME = re.compile(r"m[lL]\b")
TO_MG = {"mcg": 0.001, "mg": 1, "g": 1000, "G": 1000}
NO_SIGNED_VIAL = {"EMS-050"}


def printed(e) -> str:
    """The quote's cells after the indication."""
    return " | ".join(e["quote"].split(" | ")[1:])


def pinned(e) -> bool:
    return e.get("kit_vial") is not None


PAIRED = [e for e in BANK.entries if PAIR.search(printed(e)) and not pinned(e) and e["ems_id"] not in NO_SIGNED_VIAL]
CAPPED = [e for e in BANK.entries if CAP.search(printed(e)) and not pinned(e)]


def pocket_ml(e, dose_mg, weight=None):
    return vials.dose_volume(BANK.kit, e, round(dose_mg, 4),
                             contracts.signed_max_mg(e, weight) if weight else None,
                             signed_as_infusion(e))["volume_ml"]


@pytest.mark.parametrize("e", PAIRED, ids=lambda e: e["ems_id"])
def test_pocket_s_volume_for_a_printed_dose_is_the_printed_volume(e):
    for d1, d2, unit, v1, v2 in PAIR.findall(printed(e)):
        for dose, volume in ((d1, v1), (d2, v2)):
            if dose:
                assert pocket_ml(e, float(dose) * TO_MG[unit]) == float(volume), (e["ems_id"], printed(e))


@pytest.mark.parametrize("e", CAPPED, ids=lambda e: e["ems_id"])
def test_pocket_s_volume_never_passes_a_printed_volume_cap(e):
    cap = float(CAP.search(printed(e)).group(1))
    for kg in (x / 2 for x in range(2, 241)):
        r = contracts.resolve_dose(e, kg)
        if r["dose_mg"] is not None:
            ml = pocket_ml(e, r["dose_mg"], kg)
            assert ml is None or ml <= cap, (e["ems_id"], kg, ml, printed(e))


def test_what_the_check_covers():
    """127 entries print a volume: 80 with a dose, 24 as a per-kg cap, 22 pinned to a vial
    (milligrams only), 1 with no signed vial."""
    prints = [e for e in BANK.entries if VOLUME.search(printed(e))]
    assert (len(prints), len(PAIRED), len(CAPPED)) == (127, 80, 24)
    assert sum(pinned(e) for e in prints) == 22
    assert {e["ems_id"] for e in prints} == ({e["ems_id"] for e in PAIRED + CAPPED}
                                             | {e["ems_id"] for e in prints if pinned(e)} | NO_SIGNED_VIAL)

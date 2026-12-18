"""Failed airway for a child: the under-12 line on both branches (owner, 2026-12-12).

Owner: "for a child under 12, or a child of unknown age, the under-12 needle cric line
replaces the surgical cricothyroidotomy wording on BOTH branches, "yes" and "no"."

"yes" (FA3) is the surgical airway line whole, so P5 replaces it, as before. "no" (FA4)
ends with "Supraglottic airway or Surgical cricothyroidotomy.": for a child, the step
keeps its signed start and P5 takes the place of the surgical cricothyroidotomy words
(FA4C). An adult, and a child of 12 or more, hear FA3 and FA4 unchanged.
"""
import json

import pytest

from engine.bank import BANK_DIR
from engine.session import boot

FA3 = "YES → Surgical airway (Cricothyroidotomy or tracheostomy)."
FA4 = "NO → Emergency pathway. Seconds matter. Supraglottic airway or Surgical cricothyroidotomy."
P5 = ("Avoid surgical airway in <12 years old - use needle cricothyroidotomy (12-14 gauge), "
      "tracheostomy preferred over surgical cricothyroidotomy")
FA4C = "NO → Emergency pathway. Seconds matter. Supraglottic airway. " + P5


def _branch(start, answer):
    """The branch's last step. Since 2026-12-18 (owner) the question comes first: yes reads FA1, FA2, then
    FA3 (or P5); no reads FA4 (or FA4C) at once."""
    s = boot(BANK_DIR)
    s.handle(start)
    said = [s.handle(answer).written]
    while not said[-1].startswith("End of"):
        said.append(s.handle("next").written)
    return said[-2]


UNDER_12 = ["failed airway child six years", "failed airway child 6 years",
            "failed airway child twenty kilos", "failed airway child"]


@pytest.mark.parametrize("start", UNDER_12)
def test_a_child_under_12_or_of_unknown_age_hears_p5_on_yes(start):
    assert _branch(start, "yes") == f"Step three of three. {P5}"


@pytest.mark.parametrize("start", UNDER_12)
def test_a_child_under_12_or_of_unknown_age_hears_p5_in_place_of_surgical_cric_on_no(start):
    said = _branch(start, "no")
    assert said == f"Step one of one. {FA4C}"
    assert "Surgical cricothyroidotomy." not in said
    assert "needle cricothyroidotomy" in said


@pytest.mark.parametrize("start", ["failed airway", "failed airway eighty kilos", "failed airway adult",
                                   "failed airway child fourteen years"])
def test_an_adult_or_a_child_of_12_or_more_hears_fa3_and_fa4_unchanged(start):
    assert _branch(start, "yes") == f"Step three of three. {FA3}"
    assert _branch(start, "no") == f"Step one of one. {FA4}"


def test_the_ruling_is_recorded_in_the_signed_file():
    raw = json.loads((BANK_DIR / "procedures.json").read_text())
    fa = next(p for p in raw["procedures"] if p["name"] == "failed airway")
    steps = {s["id"]: s for s in fa["steps"]}
    assert fa["child_under"] == {"years": 12, "replace": {"FA3": "P5", "FA4": "FA4C"}}
    assert steps["FA4"]["text"] == FA4 and steps["FA3"]["text"] == FA3 and steps["P5"]["text"] == P5
    assert steps["FA4C"]["text"] == FA4C
    assert steps["FA4C"]["signed"].startswith("amended by owner, 2026-12-12")
    assert any(a["date"] == "2026-12-12" and a["by"] == "owner" and "FA4C" in a["what"]
               for a in raw["amended"])

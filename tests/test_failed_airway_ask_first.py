"""Failed airway asks "Can you mask ventilate?" first (owner, 2026-12-18; draft for the owner's signature).

Owner: ask "Can you mask ventilate?" first. YES: the "Improve position..." line (FA1), then the three-attempts
line (FA2), then the surgical airway line (FA3; under 12: the needle cric line, P5, as now). NO: FA4 at once
(under 12: FA4C). Wording unchanged, only the order.
"""
import json

import pytest

from engine.bank import BANK_DIR
from engine.session import boot

FA1_SIGNED = ("Unable to Intubate: Can You Mask Ventilate? Improve position, video laryngoscope, gum elastic bougie "
              "change blade/operator.")
FA1 = "Improve position, video laryngoscope, gum elastic bougie change blade/operator."   # owner, 2026-12-18
FA2 = "More than ≈ 3 attempts at intubation may abolish your ability to mask ventilate due to edema caused by laryngoscopy."
FA3 = "YES → Surgical airway (Cricothyroidotomy or tracheostomy)."
FA4 = "NO → Emergency pathway. Seconds matter. Supraglottic airway or Surgical cricothyroidotomy."
P5 = ("Avoid surgical airway in <12 years old - use needle cricothyroidotomy (12-14 gauge), "
      "tracheostomy preferred over surgical cricothyroidotomy")
FA4C = "NO → Emergency pathway. Seconds matter. Supraglottic airway. " + P5
ASK = "Can you mask ventilate? Say yes or no."
UNDER_12 = ["failed airway child six years", "failed airway child twenty kilos", "failed airway child"]
ADULT = ["failed airway", "failed airway adult", "failed airway eighty kilos", "failed airway child fourteen years"]


def walk(start, answer):
    s = boot(BANK_DIR)
    first = s.handle(start)
    said = [first.written, s.handle(answer).written]
    while not said[-1].startswith("End of"):
        said.append(s.handle("next").written)
        assert len(said) < 10
    return first, said


@pytest.mark.parametrize("start", ADULT + UNDER_12)
def test_the_question_comes_first(start):
    first, _ = walk(start, "yes")
    assert first.kind == "ask" and first.written.endswith(ASK)


def test_the_question_is_read_with_the_procedure_and_patient():
    assert walk("failed airway", "yes")[1][0] == f"Failed airway. {ASK}"
    assert walk("failed airway eighty kilos", "yes")[1][0] == f"Failed airway, adult, eighty kilos. {ASK}"


@pytest.mark.parametrize("start", ADULT)
def test_adult_yes_reads_improve_position_then_three_attempts_then_surgical_airway(start):
    assert walk(start, "yes")[1][1:] == [f"Step one of three. {FA1}", f"Step two of three. {FA2}",
                                         f"Step three of three. {FA3}", "End of failed airway steps."]


@pytest.mark.parametrize("start", ADULT)
def test_adult_no_reads_the_emergency_pathway_at_once(start):
    assert walk(start, "no")[1][1:] == [f"Step one of one. {FA4}", "End of failed airway steps."]


@pytest.mark.parametrize("start", UNDER_12)
def test_child_under_12_yes_ends_on_the_needle_cric_line(start):
    assert walk(start, "yes")[1][1:] == [f"Step one of three. {FA1}", f"Step two of three. {FA2}",
                                         f"Step three of three. {P5}", "End of failed airway steps."]


@pytest.mark.parametrize("start", UNDER_12)
def test_child_under_12_no_reads_fa4c_at_once(start):
    assert walk(start, "no")[1][1:] == [f"Step one of one. {FA4C}", "End of failed airway steps."]


def test_back_from_the_first_answer_step_asks_again_and_back_from_the_question_is_the_first_step():
    s = boot(BANK_DIR)
    s.handle("failed airway")
    s.handle("yes")
    assert s.handle("back").written == ASK
    assert s.handle("back").written == "First step."
    assert s.handle("no").written == f"Step one of one. {FA4}"


def test_a_drug_named_at_the_question_or_an_answer_step_does_not_break_the_reader():
    s = boot(BANK_DIR)
    s.handle("failed airway eighty kilos")
    assert s.handle("ketamine").kind
    s = boot(BANK_DIR)
    s.handle("failed airway eighty kilos")
    s.handle("yes")
    assert s.handle("ketamine").kind


def test_the_signed_file_has_the_new_order_and_unchanged_wording():
    raw = json.loads((BANK_DIR / "procedures.json").read_text())
    fa = next(p for p in raw["procedures"] if p["name"] == "failed airway")
    assert fa["order"] == {"adult": [], "child": []}
    assert fa["branch"] == {"ask": "Can you mask ventilate?", "yes": ["FA1", "FA2", "FA3"], "no": ["FA4"]}
    assert fa["child_under"] == {"years": 12, "replace": {"FA3": "P5", "FA4": "FA4C"}}
    steps = {s["id"]: s["text"] for s in fa["steps"]}
    assert (steps["FA1"], steps["FA2"], steps["FA3"], steps["FA4"], steps["P5"], steps["FA4C"]) == (
        FA1, FA2, FA3, FA4, P5, FA4C)
    assert any(a["date"] == "2026-12-18" and a["by"] == "owner" and "ask" in a["what"] for a in raw["amended"])


def test_fa1_loses_its_heading_and_keeps_it_as_the_signed_original():
    """Owner, 2026-12-18: the question is asked first, so FA1 loses "Unable to Intubate: Can You Mask
    Ventilate?". The heading stays in FA1's original_text, the signed text the question is taken from."""
    raw = json.loads((BANK_DIR / "procedures.json").read_text())
    fa = next(p for p in raw["procedures"] if p["name"] == "failed airway")
    fa1 = next(s for s in fa["steps"] if s["id"] == "FA1")
    assert fa1["text"] == FA1 and fa1["original_text"] == FA1_SIGNED
    assert fa1["signed"].startswith("amended by owner, 2026-12-18")
    assert any(a["date"] == "2026-12-18" and "FA1" in a["what"] and "heading" in a["what"] for a in raw["amended"])
    assert "mask ventilate" not in FA1.lower()

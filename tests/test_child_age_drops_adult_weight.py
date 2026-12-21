"""A stated child age drops a carried adult weight (owner, 2026-12-21).

"80 kg", then "6 year old", then "fentanyl for pain IV" gave "Fentanyl eighty micrograms": the child word rule
(2026-12-13) dropped a carried weight of 40 kg or more for "child", not for an age. An age under 18 with no weight
of its own now does the same, so the weight is asked again. A weight said with the age, a weight under 40 kg, and
an adult age keep it.
"""
from __future__ import annotations

import pytest

import pocket_portal
from engine.bank import BANK_DIR, load_bank
from engine.session import Session

BANK = load_bank(BANK_DIR)
PROCS = pocket_portal.load_procedures(BANK_DIR, BANK)
VOCAB = pocket_portal.vocabulary(BANK)


def _run(*turns, spoken=False):
    s = Session(BANK, log=lambda r: None, procedures=PROCS)
    return s, [s.handle(pocket_portal.pocket_words(t, VOCAB) or t, spoken=spoken) for t in turns]


@pytest.mark.parametrize("spoken", [False, True])
@pytest.mark.parametrize("child", ["6 year old", "18 month old", "a 6 year old boy", "six years old"])
def test_a_child_age_drops_the_carried_adult_weight_and_no_dose_is_given(child, spoken):
    s, out = _run("80 kg", child, "fentanyl for pain IV", "confirm", spoken=spoken)
    assert s.patient.weight_kg is None
    assert out[2].written_text == "Weight?", out[2].written_text
    assert not any(t.kind == "dose" for t in out), [t.written_text for t in out]


def test_the_same_when_the_age_comes_with_the_dose_question():
    s, out = _run("80 kg", "6 year old fentanyl for pain IV")
    assert out[-1].written_text == "Weight?", out[-1].written_text


def test_a_weight_said_with_the_age_stays():
    s, _ = _run("80 kg", "6 year old 20 kg")
    assert s.patient.weight_kg == 20


def test_a_carried_weight_that_fits_a_child_stays():
    s, _ = _run("20 kg", "6 year old")
    assert s.patient.weight_kg == 20


def test_an_adult_age_keeps_the_weight():
    s, _ = _run("80 kg", "40 year old")
    assert s.patient.weight_kg == 80

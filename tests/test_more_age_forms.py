"""More age forms and child words (owner, 2026-12-21; the same rule as #98: a stated child age drops a carried
adult weight and asks "Weight?").

Ages in weeks and days ("2 week old", "10 days old"), "18 mo", "6 yr old", "age 6", "aged 6", "6 years of age", and
the child words newborn, neonate and toddler. Typed as Pocket's own page sends them (no pocket_words).
"""
from __future__ import annotations

import pytest

import pocket_portal
from engine.bank import BANK_DIR, load_bank
from engine.session import Session

BANK = load_bank(BANK_DIR)
PROCS = pocket_portal.load_procedures(BANK_DIR, BANK)

CHILD_AGES = [
    ("6 yr old", "six years"), ("6 yrs old", "six years"), ("age 6", "six years"), ("aged 6", "six years"),
    ("6 years of age", "six years"), ("18 mo", "eighteen months"), ("18 mos", "eighteen months"),
    ("2 week old", "two weeks"), ("2 weeks old", "two weeks"), ("2 weeks", "two weeks"), ("2 wk old", "two weeks"),
    ("2 wks", "two weeks"), ("10 days old", "ten days"), ("10 day old", "ten days"), ("10 days", "ten days"),
]
CHILD_WORDS = ["newborn", "neonate", "toddler"]


def _run(*turns, spoken=False):
    s = Session(BANK, log=lambda r: None, procedures=PROCS)
    return s, [s.handle(t, spoken=spoken) for t in turns]


@pytest.mark.parametrize("age, said", CHILD_AGES)
def test_the_age_is_noted(age, said):
    s, out = _run(age)
    assert out[0].written_text == f"Noted: child, {said}.", out[0].written_text


@pytest.mark.parametrize("word", CHILD_WORDS)
def test_the_child_word_is_noted(word):
    s, out = _run(word)
    assert out[0].written_text == "Noted: child.", out[0].written_text


@pytest.mark.parametrize("said", [a for a, _ in CHILD_AGES] + CHILD_WORDS)
def test_a_carried_adult_weight_is_dropped_and_no_dose_is_given(said):
    s, out = _run("80 kg", said, "fentanyl for pain IV", "confirm")
    assert s.patient.weight_kg is None and out[2].written_text == "Weight?", [t.written_text for t in out]
    assert not any(t.kind == "dose" for t in out)


@pytest.mark.parametrize("age", ["aged 40", "age 40", "40 yr old"])
def test_an_adult_age_keeps_the_weight(age):
    s, out = _run("80 kg", age)
    assert s.patient.weight_kg == 80 and "forty years" in out[1].written_text, out[1].written_text


def test_newborn_with_a_drug_is_still_the_dextrose_use():
    s, out = _run("dextrose for newborn")
    assert "Newborn" in out[0].written_text or out[0].written_text == "Weight?", out[0].written_text

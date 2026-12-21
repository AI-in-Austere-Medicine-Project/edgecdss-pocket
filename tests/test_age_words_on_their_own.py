"""Ages as typed on Pocket's own page (owner, 2026-12-21, wrong dose; found while pinning v2.0.3).

The /pocket page sends the medic's text to the session as typed. "80 kg", "6 year old", "fentanyl for pain IV",
"confirm" gave "Not recognised." for the age, then read back "eighty kilos" and gave an 80 kg dose: Pocket's parser
reads "6 years", not "6 year old". Now "year old", "years old", "month old", "yo", "y/o", "yr" and "yrs" after a
number are read as the age, so #98's rule drops the carried adult weight.
"""
from __future__ import annotations

import pytest

import pocket_portal
from engine.bank import BANK_DIR, load_bank
from engine.session import Session

BANK = load_bank(BANK_DIR)
PROCS = pocket_portal.load_procedures(BANK_DIR, BANK)


def _run(*turns, spoken=False):
    s = Session(BANK, log=lambda r: None, procedures=PROCS)
    return s, [s.handle(t, spoken=spoken) for t in turns]          # as the page sends them: no pocket_words


@pytest.mark.parametrize("age, said", [
    ("6 year old", "Noted: child, six years."), ("6 years old", "Noted: child, six years."),
    ("six year old", "Noted: child, six years."), ("6-year-old", "Noted: child, six years."),
    ("6 yo", "Noted: child, six years."), ("6yo", "Noted: child, six years."), ("6 y/o", "Noted: child, six years."),
    ("6 yrs", "Noted: child, six years."), ("18 month old", "Noted: child, eighteen months."),
    ("40 year old", "Noted: forty years."),
])
def test_an_age_as_typed_is_read(age, said):
    s, out = _run(age)
    assert out[0].written_text == said, out[0].written_text


@pytest.mark.parametrize("age", ["6 year old", "6 y/o", "18 month old"])
def test_the_owners_sequence_on_the_pocket_page_gives_no_adult_dose(age):
    s, out = _run("80 kg", age, "fentanyl for pain IV", "confirm")
    assert out[2].written_text == "Weight?", [t.written_text for t in out]
    assert not any(t.kind == "dose" for t in out), [t.written_text for t in out]


def test_an_adult_age_as_typed_keeps_the_weight():
    s, _ = _run("80 kg", "40 year old")
    assert s.patient.weight_kg == 80

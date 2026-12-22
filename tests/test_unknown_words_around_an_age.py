"""Owner rulings, 2026-12-21 (the #98 rule, without adding "a", "boy" or "girl" as words):

1. An age phrase is read wherever it appears in the turn, with unknown words around it ignored: "a 6 year old",
   "6 year old boy", "two year old girl", "this is a 3 week old male".
2. After any turn that was not recognised, a carried weight is not used silently. Before the next dose read-back
   Pocket asks "Same patient, eighty kilos? Say yes or no." Yes: carry on. No: the weight is cleared and Pocket
   asks "Weight?". A weight stated after the unrecognised turn needs no question.
"""
from __future__ import annotations

import pytest

import pocket_portal
from engine.bank import BANK_DIR, load_bank
from engine.session import Session

BANK = load_bank(BANK_DIR)
PROCS = pocket_portal.load_procedures(BANK_DIR, BANK)
SAME = "Same patient, eighty kilos? Say yes or no."


def _run(*turns, spoken=False):
    s = Session(BANK, log=lambda r: None, procedures=PROCS)
    return s, [s.handle(t, spoken=spoken) for t in turns]


# ── 1. an age phrase among unknown words ──
@pytest.mark.parametrize("said, noted", [
    ("a 6 year old", "Noted: child, six years."), ("6 year old boy", "Noted: child, six years."),
    ("two year old girl", "Noted: child, two years."), ("this is a 3 week old male", "Noted: child, three weeks."),
    ("she is a 40 year old woman", "Noted: forty years."),
])
def test_an_age_phrase_among_unknown_words_is_read(said, noted):
    s, out = _run(said)
    assert out[0].written_text == noted, out[0].written_text


@pytest.mark.parametrize("said", ["a 6 year old", "6 year old boy", "two year old girl", "this is a 3 week old male"])
def test_then_the_carried_adult_weight_is_dropped(said):
    s, out = _run("80 kg", said, "fentanyl for pain IV", "confirm")
    assert out[2].written_text == "Weight?", [t.written_text for t in out]
    assert not any(t.kind == "dose" for t in out)


@pytest.mark.parametrize("said", ["now a little girl", "the patient is different", "blah"])
def test_no_age_in_it_is_still_not_recognised(said):
    s, out = _run(said)
    assert out[0].written_text == "Not recognised."


# ── 2. after an unrecognised turn, a carried weight is asked about ──
def test_the_owners_sequence_asks_same_patient():
    s, out = _run("80 kg", "now a little girl", "fentanyl for pain IV")
    assert out[1].written_text == "Not recognised."
    assert out[2].written_text == SAME, out[2].written_text
    assert out[2].data.get("asks") == "yes_no"


def test_yes_carries_on_to_the_read_back():
    s, out = _run("80 kg", "now a little girl", "fentanyl for pain IV", "yes")
    assert out[3].kind == "readback" and "eighty kilos" in out[3].written_text, out[3].written_text
    assert s.handle("confirm").kind == "dose"


def test_no_clears_the_weight_and_asks_weight():
    s, out = _run("80 kg", "now a little girl", "fentanyl for pain IV", "no")
    assert out[3].written_text == "Weight?" and s.patient.weight_kg is None, out[3].written_text
    t = s.handle("20 kg")
    assert t.kind == "readback" and "twenty kilos" in t.written_text, t.written_text


def test_a_weight_stated_after_the_unrecognised_turn_needs_no_question():
    s, out = _run("80 kg", "now a little girl", "20 kg", "fentanyl for pain IV")
    assert out[3].kind == "readback" and "twenty kilos" in out[3].written_text, out[3].written_text
    s, out = _run("80 kg", "now a little girl", "fentanyl for pain IV 20 kg")
    assert out[2].kind == "readback" and "twenty kilos" in out[2].written_text, out[2].written_text


def test_asked_once_then_not_again():
    s, out = _run("80 kg", "now a little girl", "fentanyl for pain IV", "yes", "confirm", "ketamine for pain IV")
    assert out[5].written_text != SAME, out[5].written_text


def test_no_unrecognised_turn_no_question():
    s, out = _run("80 kg", "fentanyl for pain IV")
    assert out[1].kind == "readback"


def test_no_carried_weight_no_question():
    s, out = _run("blah", "fentanyl for pain IV")
    assert out[1].written_text != SAME

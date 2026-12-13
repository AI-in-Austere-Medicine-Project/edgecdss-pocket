"""Owner, 2026-12-13 (EdgeCDSS v6 finding 15): numbers typed as separate figures are never joined into one
number. "30 4 year old" is 30, then 4 years: never thirty-four years. Typed "ketamine for pain IV 30 4 year"
read back "thirty-four years", an adult's dose for a 4-year-old. A number said as words is read as before:
Vosk gives "thirty four" for 34, and that is 34.
"""
import pytest

import pocket_portal as pp
from engine.bank import BANK_DIR, load_bank
from engine.procedures import load_procedures
from engine.session import Session
from grammar.parser import parse, tokens
from grammar.vocabulary import build

BANK = load_bank(BANK_DIR)
PROCS = load_procedures(BANK_DIR, BANK)
VOCAB = build(BANK)


def _run(*turns, spoken=False):
    s = Session(BANK, log=lambda r: None, procedures=PROCS)
    out = None
    for t in turns:
        out = s.handle(t, spoken=spoken)
    return s, out


@pytest.mark.parametrize("typed", ["30 4 year", "30, 4 year", "30. 4 year", "30  4 year", "30-4 year"])
def test_separate_typed_figures_are_never_one_number(typed):
    p = parse(typed, VOCAB)
    assert p.age is not None and p.age.years == 4, p.age


@pytest.mark.parametrize("typed, kg", [("80 kg", 80), ("80kg", 80), ("120 kilos", 120), ("0.5 kg", 0.5),
                                       ("1000 grams", None)])
def test_one_typed_figure_is_read_as_before(typed, kg):
    p = parse(typed, VOCAB)
    assert (p.weight.kg if p.weight else None) == kg


@pytest.mark.parametrize("said, years", [("thirty four year", 34), ("one hundred and two kilos", None)])
def test_a_number_said_as_words_is_read_as_before(said, years):
    p = parse(said, VOCAB)
    assert (p.age.years if p.age else None) == years
    if "kilos" in said:
        assert p.weight.kg == 102


def test_the_finding_15_turn_is_read_back_as_four_years_never_thirty_four():
    s, out = _run("ketamine for pain IV 30 4 year")
    said = out.written_text
    assert "thirty-four" not in said and "thirty four" not in said, said
    assert s.patient.age is not None and s.patient.age.years == 4


def test_the_portal_never_hands_on_a_joined_number():
    words = pp.pocket_words("ketamine for pain, RR 30 4 year old", VOCAB)
    p = pp.read(words, VOCAB)
    assert p.age is not None and p.age.years == 4, words


def test_the_separator_is_a_word_pocket_reads_and_skips():
    toks = tokens("30 4 year")
    assert toks[0] == "thirty" and toks[-2:] == ["four", "year"] and "thirty four" not in " ".join(toks)

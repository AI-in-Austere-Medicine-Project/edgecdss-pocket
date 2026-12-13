"""Spoken numbers and units in a signed line (owner, 2026-12-13).

"Any signed line whose number or unit the voice rules cannot say cleanly must fail its test, not be read
as written. Fix "3.25in/8cm" and ordinals ("fourth or fifth"). Spell >=, mL/kg, mmHg and ranges like
24-48h in words. For "/" and "+" between words, propose spoken wording per line for my signature."

The rules are engine/words.py's say_step, which EdgeCDSS v6 copies for its signed cards. unsaid() lists
what the voice still could not say. A line with "/", "+" or "=" between words is said by its own wording,
voice/spoken_lines.json, once the owner signs it; until then its test fails.
"""
import json
import pathlib

import pytest

from engine import words

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROCEDURES = json.loads((ROOT / "bank" / "ems" / "procedures.json").read_text(encoding="utf-8"))
SPOKEN_LINES = json.loads((ROOT / "voice" / "spoken_lines.json").read_text(encoding="utf-8"))


def said(text):
    return words.say_routes(words.say_step(text))


@pytest.mark.parametrize("signed, spoken", [
    ("3.25in/8cm catheter in the 4th or 5th intercostal space",
     "three point two five inches or eight centimetres catheter in the fourth or fifth intercostal space."),
    ("a 2nd dose, the 1st and 3rd", "a second dose, the first and third."),
    ("SpO2 >= 94%", "SpO2 at least ninety-four percent."),
    ("SpO2 ≥ 94%", "SpO2 at least ninety-four percent."),
    ("pH <= 7.20", "pH at most seven point two zero."),
    ("6 mL/kg IBW", "six millilitres per kilogram IBW."),
    ("SBP >= 110 mmHg", "SBP at least one hundred and ten millimetres of mercury."),
    ("below 30 cm H2O", "below thirty centimetres of water."),
    ("worsens over 24-48h", "worsens over twenty-four to forty-eight hours."),
    ("every 2 hrs", "every two hours."),
    ("short (5 cm) catheters", "short (five centimetres) catheters."),
    ("Plateau > 30", "Plateau over thirty."),
    ("target I:E 1:4 or longer", "target I:E one to four or longer."),
    ("EtCO2 in the minutes after", "EtCO2 in the minutes after."),          # a name's digit is not an amount
])
def test_numbers_and_units_are_said_in_words(signed, spoken):
    assert said(signed) == spoken
    assert words.unsaid(said(signed)) == []


@pytest.mark.parametrize("spoken, left", [
    ("three.25in catheter", ["25"]),
    ("change blade/operator.", ["/"]),
    ("peak pressures + hypotension", ["+"]),
    ("requirement = shunt", ["="]),
    ("six mL/kg", ["six mL", "/"]),
    ("eight cm catheter", ["eight cm"]),
    ("CO2 detector, FiO2 and SpO2.", []),
])
def test_unsaid_lists_what_the_voice_cannot_say_in_order(spoken, left):
    assert words.unsaid(spoken) == left


def _steps():
    for p in PROCEDURES["procedures"]:
        for i, s in enumerate(p["steps"]):
            yield pytest.param(s["text"], id=f"{p['name']}-{i + 1}")


@pytest.mark.parametrize("line", list(_steps()))
def test_every_signed_step_is_said_cleanly(line):
    """Fails for a line the rules cannot say, until the owner signs its spoken wording."""
    entry = SPOKEN_LINES["lines"].get(line)
    if entry is not None:
        assert entry["signed"] is True, "spoken wording proposed, awaiting the owner's signature"
    assert words.unsaid(said(line)) == []


def test_each_proposal_is_for_a_line_the_rules_cannot_say_and_is_itself_clean():
    steps = {s["text"] for p in PROCEDURES["procedures"] for s in p["steps"]}
    for line, entry in SPOKEN_LINES["lines"].items():
        assert line in steps
        assert words.unsaid(said(line)) or entry["signed"]          # the rules alone cannot say it
        assert words.unsaid(entry["spoken"]) == []
        assert set(entry) == {"spoken", "signed", "why"}


def test_a_signed_wording_is_said_and_an_unsigned_one_never(monkeypatch):
    line = "Unable to Intubate: Can You Mask Ventilate? Improve position, video laryngoscope, gum elastic " \
           "bougie change blade/operator."
    turn = "Failed airway. Step one of three. " + line
    assert "blade/operator" in said(turn)                                        # unsigned: as before
    monkeypatch.setitem(words.SPOKEN_LINES, line, {"spoken": SPOKEN_LINES["lines"][line]["spoken"],
                                                   "signed": True, "why": "test"})
    assert said(turn) == "Failed airway. Step one of three. " + SPOKEN_LINES["lines"][line]["spoken"]

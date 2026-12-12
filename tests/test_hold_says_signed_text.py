"""Ruling 2 (owner, 2026-12-12): a hold speaks the signed contraindication text, not the
shorter word the medic said.

- No hold is loosened: every word that fires a hold today still fires it.
- "Held. Ketamine is contraindicated with uncontrolled hypertension."
- Droperidol and ondansetron: "long qt" and "qt prolongation" hold on each drug's own signed
  "Long QT/QTc" line and cite that line, not the drug-interaction line.
- Magnesium: "renal failure" and "kidney failure" still hold, and the hold says the signed text.
- Adenosine and the other close calls follow the same rule.

Spoken lines judged by ear (owner, 2026-12-12): the signed text stays word for word; only the
words around it change. Magnesium "is contraindicated in routine dialysis patients"; adenosine
"is contraindicated with a history of long QT syndrome"; droperidol and ondansetron say
"long Q T or Q T C" (a slash is said "or", as in "IV/IO"), and the written form keeps "Long QT/QTc".
"""
import pytest

from engine.bank import BANK_DIR, load_bank
from engine.session import held_lines, holding_conditions
from grammar.vocabulary import CONDITIONS, CONDITION_PATTERNS
from tests.test_ems_cautions import REACHED, walk
from tests.test_ems_reachable import fresh

BANK = load_bank(BANK_DIR)


def _said(line: str) -> str:
    return line if line[1:2].isupper() else line[:1].lower() + line[1:]


# Every (entry, condition word) that holds today, counted on main before this ruling.
HOLDS = [(e, word) for e in REACHED for cond in holding_conditions(e, CONDITION_PATTERNS)
         for word, c in CONDITIONS.items() if c == cond]


def test_every_word_that_held_still_holds_and_says_a_signed_line():
    assert len(HOLDS) == 168
    for e, word in HOLDS:
        turn, _, _ = walk(e, word)
        assert turn.kind == "hold", (e["ems_id"], word, turn.say)
        lines = held_lines(e, [CONDITIONS[word]])
        assert lines and all(line in e["contraindications"] for line in lines), (e["ems_id"], word)
        assert turn.written.startswith("Held. ") and " is contraindicated " in turn.written, turn.written
        for line in lines:                         # the signed text, word for word
            assert _said(line) in turn.written, (e["ems_id"], turn.written)


# Every hold line on the EMS list, as written and as spoken (the table judged by ear, #85).
LINES = [
    ("ketamine for rsi iv eighty kilos hypertension",
     "Held. Ketamine is contraindicated with uncontrolled hypertension.", None),
    ("ketamine for rsi iv eighty kilos hypertensive",
     "Held. Ketamine is contraindicated with uncontrolled hypertension.", None),
    ("midazolam for seizure iv eighty kilos glaucoma",
     "Held. Midazolam is contraindicated with closed-angle glaucoma.", None),
    ("midazolam for seizure iv eighty kilos hypotension",
     "Held. Midazolam is contraindicated with hypotension.", None),
    ("acetaminophen for fever po eighty kilos liver failure",
     "Held. Acetaminophen is contraindicated with severe hepatic impairment.", None),
    ("ibuprofen for fever po eighty kilos liver disease",
     "Held. Ibuprofen is contraindicated with severe hepatic impairment.", None),
    ("ibuprofen for fever po eighty kilos renal failure",
     "Held. Ibuprofen is contraindicated with renal impairment.", None),
    ("magnesium for eclampsia iv eighty kilos renal failure",
     "Held. Magnesium sulfate is contraindicated in routine dialysis patients.", None),
    ("magnesium for eclampsia iv eighty kilos hypotension",
     "Held. Magnesium sulfate is contraindicated with hypotension.", None),
    ("buprenorphine for opioid withdrawal eighty kilos drunk",
     "Held. Buprenorphine is contraindicated with alcohol intoxication.", None),
    ("adenosine for svt iv eighty kilos long qt",
     "Held. Adenosine is contraindicated with a history of long QT syndrome.",
     "Held. Adenosine is contraindicated with a history of long Q T syndrome."),
    ("ondansetron for nausea im eighty kilos long qt",
     "Held. Ondansetron is contraindicated with long QT/QTc.",
     "Held. Ondansetron is contraindicated with long Q T or Q T C."),
    ("ondansetron for nausea im eighty kilos qt prolongation",
     "Held. Ondansetron is contraindicated with long QT/QTc.",
     "Held. Ondansetron is contraindicated with long Q T or Q T C."),
    ("droperidol for nausea iv eighty kilos long qt",
     "Held. Droperidol is contraindicated with long QT/QTc.",
     "Held. Droperidol is contraindicated with long Q T or Q T C."),
]


@pytest.mark.parametrize("asked,written,spoken", LINES)
def test_the_hold_says_the_signed_text(asked, written, spoken):
    turn = fresh().handle(asked)
    assert (turn.kind, turn.written) == ("hold", written), turn.written
    assert turn.text == (spoken or written), turn.text


@pytest.mark.parametrize("word", ["long qt", "qt prolongation"])
@pytest.mark.parametrize("drug", ["droperidol", "ondansetron"])
def test_qt_cites_the_drugs_own_long_qt_line_not_the_interaction_line(drug, word):
    for e in (e for e in REACHED if e["drug"] == drug):
        assert held_lines(e, [CONDITIONS[word]]) == ["Long QT/QTc"], e["ems_id"]
        turn, _, _ = walk(e, word)
        assert turn.written.endswith(" is contraindicated with long QT/QTc."), (e["ems_id"], turn.written)
        assert turn.text.endswith(" is contraindicated with long Q T or Q T C."), (e["ems_id"], turn.text)


@pytest.mark.parametrize("word", ["renal failure", "kidney failure", "dialysis"])
def test_magnesium_still_holds_on_renal_words_and_says_the_signed_text(word):
    held = [e for e in REACHED if e["drug"] == "magnesium sulfate"]
    assert held
    for e in held:
        turn, _, _ = walk(e, word)
        assert turn.kind == "hold", (e["ems_id"], word)
        assert turn.written.endswith(" is contraindicated in routine dialysis patients."), turn.written


def test_an_interaction_line_alone_still_holds():
    """No hold is loosened: a line that names a drug interaction is cited when it is the
    only signed line the condition matches. SYNTHETIC DATA, not a signed entry."""
    e = {"contraindications": ["Do not use concurrently with Ondansetron within 1 hour due to QT prolongation"]}
    assert held_lines(e, ["qt prolongation"]) == e["contraindications"]


def test_two_conditions_on_one_line_say_it_once():
    e = {"contraindications": ["Long QT/QTc"]}
    assert held_lines(e, ["qt prolongation", "qt prolongation"]) == ["Long QT/QTc"]

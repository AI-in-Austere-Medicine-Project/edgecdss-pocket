"""The cautions rulings on the EMS list in use (owner, 2026-12-05, clean-up PR A: the EMS
version of test_cautions.py, which runs on the retired PFC list). The rulings, 2026-11-08:

1. Dose first. A caution is spoken after the dose only when it names a condition stated for
   this patient; the rest go to "why".
2. When no volume was computed, no spoken caution states a volume. Quotes under "why" are
   shown word for word.
3. A stated contraindication holds the dose. The hold says why it held and stops: it never
   names another drug as an alternative (owner, 2026-12-07).
"""
import json
import re

import pytest

from engine import indications
from engine.bank import BANK_DIR, load_bank
from engine.session import NO_DOSE_AT_WEIGHT, boot, held_lines, holding_conditions, without_pl_olmc
from engine.words import say_name
from grammar.vocabulary import CONDITIONS, CONDITION_PATTERNS, build
from tests.test_ems_reachable import UNREACHABLE, fresh, phrases

BANK = load_bank(BANK_DIR)
VOCAB = build(BANK)
REACHED = [e for e in BANK.entries if e["ems_id"] not in UNREACHABLE]
VOLUME = re.compile(r"(?i)(?<![a-z/])(ml|cc)(?![a-z])")


def walk(e, conditions=""):
    """(why before the dose, the dose, why after it) for e, with conditions said first. A hold
    is returned only when no phrase reads e back (a child under its weight floor holds, and
    the next weight is tried)."""
    held = None
    for first, more, _kg in phrases(e):
        s = fresh()
        if conditions:
            s.handle(conditions)
        t = s.handle(first)
        if t.kind == "ask" and t.say.startswith("Which one"):
            tell = indications.TELL.get(e["ems_id"])
            t = s.handle(tell[1][0] if tell else more)
        if t.kind == "readback" and s._pending["ems_id"] == e["ems_id"]:
            before = s.handle("why")
            dose = s.handle("confirm")
            return before, dose, s.handle("why")
        if t.kind == "hold":
            if held is None or held.say == NO_DOSE_AT_WEIGHT:   # a weight floor yields to any other hold
                held = t
    if held:
        return held, None, None
    raise AssertionError(f"{e['ems_id']} not reached")


def not_gating(e):
    """Every condition word whose condition no contraindication of e holds on."""
    gates = holding_conditions(e, CONDITION_PATTERNS)
    return " ".join(sorted(k for k, c in CONDITIONS.items() if c not in gates))


@pytest.mark.parametrize("e", REACHED, ids=lambda e: e["ems_id"])
def test_with_no_condition_stated_nothing_follows_the_dose(e):
    _, dose, _ = walk(e)
    assert dose.kind == "dose" and dose.after == [], (e["ems_id"], dose.after)


@pytest.mark.parametrize("e", REACHED, ids=lambda e: e["ems_id"])
def test_no_spoken_caution_states_a_volume_unless_one_was_computed(e):
    before, dose, after = walk(e, not_gating(e))
    assert (before.kind, dose.kind, after.kind) == ("why", "dose", "why"), e["ems_id"]
    assert not any(VOLUME.search(line) for line in before.after), "why before the dose"
    if dose.data["record"]["volume_ml"] is None:
        for turn in (dose, after):
            assert [line for line in turn.after if VOLUME.search(line)] == [], e["ems_id"]


@pytest.mark.parametrize("e", REACHED, ids=lambda e: e["ems_id"])
def test_the_quote_under_why_is_shown_word_for_word(e):
    """Word for word, less provider-level and OLMC text (owner rule, 2026-11-23): three
    entries' quotes print one (EMS-086, EMS-087 "ALS PROVIDERS"; EMS-168 "PL-5 may use")."""
    before, _, _ = walk(e)
    shown = " | ".join(c for c in (without_pl_olmc(c) for c in e["quote"].split(" | ")) if c)
    assert shown in before.written_text, e["ems_id"]
    assert (shown == e["quote"]) == (e["ems_id"] not in {"EMS-086", "EMS-087", "EMS-168"})


def test_every_hold_says_why_and_stops():
    """Owner ruling, 2026-12-07: "A hold never names another drug as an alternative. It says
    why it held and stops." Every hold on the list, each entry with each word that holds it."""
    others = {say_name(d) for d in BANK.signed_drugs}
    held = 0
    for e in REACHED:
        for cond in holding_conditions(e, CONDITION_PATTERNS):
            said = next(k for k, v in CONDITIONS.items() if v == cond)
            turn, _, _ = walk(e, said)
            assert turn.kind == "hold", (e["ems_id"], said)
            held += 1
            line = held_lines(e, [cond])[0]   # the signed text, not the word said (owner ruling 2, 2026-12-12)
            assert " is contraindicated " in turn.written and turn.written.endswith(
                f"{line[:1].lower() + line[1:] if not line[1:2].isupper() else line}."), (e["ems_id"], turn.written)
            assert turn.text == turn.say and "alternative" not in turn.say.lower(), turn.say
            named = {n for n in others - {say_name(e["drug"])}
                     if re.search(rf"\b{re.escape(n)}\b", turn.say.lower())}
            assert not named, (e["ems_id"], turn.say)
    assert held == 86


@pytest.mark.parametrize("asked", [
    "ketamine for rsi iv eighty kilos hypertension",                    # was: Rocuronium is the signed alternative.
    "ketamine for procedural sedation iv eighty kilos hypertension",    # was: Fentanyl is the signed alternative.
])
def test_a_held_ketamine_names_no_other_drug(asked):
    turn = fresh().handle(asked)
    assert (turn.kind, turn.text) == ("hold", "Held. Ketamine is contraindicated with uncontrolled hypertension.")


# These condition words are also words of an EMS indication. After "for" they are read as
# the indication (owner, 2026-12-02: "a condition after 'for' is an indication too");
# anywhere else as a condition. On the PFC list there were none.
# hypotension: a condition since the owner's ruling of 2026-12-06 ("Midazolam is contraindicated
# with hypotension."); after "for" it is still the use asked for (epinephrine, norepinephrine).
BOTH = {"altered", "burn", "crush", "hypotension"}


@pytest.mark.parametrize("term", sorted(CONDITIONS))
def test_no_condition_word_is_a_drug_or_class_word_and_only_these_are_indication_words(term):
    assert term not in set(VOCAB.drug_terms) | set(VOCAB.class_terms)
    if " " not in term:
        assert (term in VOCAB.label_words) == (term in BOTH), term


@pytest.mark.parametrize("phrase,label", [
    ("calcium chloride for hydrofluoric acid burn iv eighty kilos", "Hydrofluoric acid burn"),
    ("fentanyl for crush injury iv eighty kilos", "Constant crush injury > 4hrs"),
    ("dextrose for altered mental status iv eighty kilos", "Hypoglycemia / altered mental status with glucose < 50")])
def test_after_for_a_word_that_is_both_asks_for_the_indication(phrase, label):
    s = boot()
    assert s.handle(phrase).kind == "readback" and s._pending["indication"] == label
    assert s.handle("confirm").kind == "dose"


def test_the_signed_text_in_the_bank_is_unchanged_by_speaking_it():
    raw = json.loads((BANK_DIR / "bank.json").read_text())
    for e in REACHED[::10]:
        walk(e, not_gating(e))
    assert [e["serve_cautions"] for e in raw["entries"]] == [e["serve_cautions"] for e in BANK.entries]

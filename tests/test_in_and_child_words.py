"""Owner rulings, 2026-12-13.

1. A lowercase "in" always asks "IM or IN?", typed or spoken (replaced 2026-12-21: "in" inside a sentence is no route;
   see test_in_inside_a_sentence.py). "intranasal", "i n" and a typed capital "IN"
   count as the route.
2. Child words: kid, peds, pediatric, infant, baby (with "child"). A child word with no weight or age makes
   Pocket ask for the weight before any read-back.
3. A turn with a drug and no use makes Pocket ask what it is for (pinned here; Pocket already does).
"""
import pytest

from engine.bank import BANK_DIR, load_bank
from engine.procedures import load_procedures
from engine.session import Session
from grammar.parser import parse
from grammar.vocabulary import build

BANK = load_bank(BANK_DIR)
PROCS = load_procedures(BANK_DIR, BANK)
VOCAB = build(BANK)
CHILD_WORDS = ("child", "kid", "peds", "pediatric", "infant", "baby")


def _run(*turns, spoken=False):
    s = Session(BANK, log=lambda r: None, procedures=PROCS)
    out = None
    for t in turns:
        out = s.handle(t, spoken=spoken)
    return out


# ── 1. "in" ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("spoken", [False, True])
@pytest.mark.parametrize("turn", ["midazolam in for seizure", "midazolam in seizure", "fentanyl in for pain"])
def test_a_lowercase_in_inside_a_sentence_is_no_route(turn, spoken):
    """Owner, 2026-12-21 (replaces 2026-12-13's "always asks"): "in" inside a sentence is not a route, so Pocket asks
    which of the use's signed routes."""
    t = _run("eighty kilos", turn, spoken=spoken)
    assert t.written_text != "IM or IN?"
    assert t.kind == "ask" and t.data.get("asks") == "route" and "IN" in [c["label"] for c in t.data["choices"]], t.written_text


@pytest.mark.parametrize("turn", ["midazolam IN for seizure", "midazolam intranasal for seizure",
                                  "midazolam i n for seizure"])
def test_typed_intranasal_i_n_and_capital_IN_are_the_route(turn):
    t = _run("eighty kilos", turn)
    assert t.kind == "readback" and ", IN, " in t.written_text, t.written_text


def test_spoken_intranasal_is_the_route():
    t = _run("eighty kilos", "midazolam intranasal for seizure", spoken=True)
    assert t.kind == "readback" and ", IN, " in t.written_text


def test_the_answer_to_im_or_in_is_taken():
    s = Session(BANK, log=lambda r: None, procedures=PROCS)
    s.handle("eighty kilos")
    assert s.handle("midazolam in for seizure").data.get("asks") == "route"      # which signed route (2026-12-21)
    t = s.handle("intranasal")
    assert t.kind == "readback" and ", IN, " in t.written_text


def test_an_amount_in_a_volume_is_not_a_route():
    p = parse("five hundred milligrams in ten mils", VOCAB)
    assert p.routes == []


# ── 2. child words ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("word", CHILD_WORDS)
def test_each_child_word_is_read_as_a_child(word):
    p = parse(f"midazolam for seizure {word}", VOCAB)
    assert p.child is True and not p.unknown, word


@pytest.mark.parametrize("word", CHILD_WORDS)
@pytest.mark.parametrize("turn", ["midazolam IV for seizure {w}", "{w} midazolam IV for seizure", "versed seizing {w}"])
def test_a_child_word_with_no_weight_or_age_asks_the_weight_before_any_readback(word, turn):
    t = _run(turn.format(w=word))
    assert (t.kind, t.written_text) == ("ask", "Weight?"), (turn.format(w=word), t.written_text)


@pytest.mark.parametrize("word", CHILD_WORDS)
def test_a_child_word_with_a_weight_reads_back(word):
    t = _run(f"midazolam IV for seizure {word} twenty kilos")
    assert t.kind == "readback", t.written_text


def test_the_child_words_are_in_the_word_list():
    assert set(CHILD_WORDS) <= VOCAB.words()


# ── 3. a drug and no use ───────────────────────────────────────────────────

@pytest.mark.parametrize("drug", ["midazolam", "ketamine", "fentanyl"])
def test_a_drug_with_no_use_asks_what_it_is_for(drug):
    t = _run("eighty kilos", drug)
    assert t.kind == "ask" and t.written_text.startswith("Which indication:"), t.written_text


def test_a_drug_with_no_use_and_no_weight_asks_the_weight_first_then_what_it_is_for():
    s = Session(BANK, log=lambda r: None, procedures=PROCS)
    assert s.handle("midazolam").written_text == "Weight?"
    assert s.handle("eighty kilos").written_text.startswith("Which indication:")


# ── owner rulings, 2026-12-13 (second set) ─────────────────────────────────

@pytest.mark.parametrize("word", CHILD_WORDS)
@pytest.mark.parametrize("carried", ["eighty kilos", "forty kilos", "estimated sixty kilos"])
def test_a_child_word_drops_a_carried_weight_above_the_child_ceiling_and_asks(word, carried):
    s = Session(BANK, log=lambda r: None, procedures=PROCS)
    s.handle(carried)
    t = s.handle(f"midazolam IV for seizure {word}")
    assert (t.kind, t.written_text) == ("ask", "Weight?"), (carried, word, t.written_text)
    t = s.handle("twenty kilos")
    assert t.kind == "readback" and "twenty kilos" in t.written_text and "eighty" not in t.written_text


@pytest.mark.parametrize("word", CHILD_WORDS)
def test_a_carried_weight_that_fits_a_child_stays(word):
    t = _run("twenty kilos", f"midazolam IV for seizure {word}")
    assert t.kind == "readback" and "twenty kilos" in t.written_text, t.written_text


def test_a_child_word_with_its_own_weight_keeps_it():
    t = _run("eighty kilos", "midazolam IV for seizure child twenty kilos")
    assert t.kind == "readback" and "twenty kilos" in t.written_text


def test_spoken_i_n_still_asks():
    t = _run("eighty kilos", "midazolam i n for seizure", spoken=True)
    assert (t.kind, t.written_text) == ("ask", "IM or IN?")


@pytest.mark.parametrize("turn", ["MIDAZOLAM IN FOR SEIZURE", "MIDAZOLAM IN SEIZURE", "FENTANYL IN FOR PAIN"])
def test_a_turn_typed_all_in_capitals_reads_IN_as_in_and_asks(turn):
    """"IN" in an all-capitals turn is "in" (2026-12-13); inside a sentence it is no route (2026-12-21): Pocket asks
    which of the use's signed routes."""
    t = _run("eighty kilos", turn)
    assert t.kind == "ask" and t.data.get("asks") == "route" and t.written_text != "IM or IN?", (turn, t.written_text)


def test_IN_alone_answers_the_route_question():
    s = Session(BANK, log=lambda r: None, procedures=PROCS)
    s.handle("eighty kilos")
    assert s.handle("midazolam for seizure").written_text == "Which route: IV, IM or IN?"
    t = s.handle("IN")
    assert t.kind == "readback" and ", IN, " in t.written_text

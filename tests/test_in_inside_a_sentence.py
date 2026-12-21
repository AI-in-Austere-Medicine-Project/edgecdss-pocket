"""Owner rulings, 2026-12-21 (found on the public copy: "epi dose in cardiac arrest" asked "IM or IN?", then "im" gave
"No signed IM dose of epinephrine for cardiac arrest.").

1. The word "in" inside a sentence ("dose in cardiac arrest", "in a child") is not a route. A bare "in" answering a
   route question, "i n", "intranasal" or a capital IN still count.
2. A route question offers only routes with a signed entry for the stated use. If there is one such route, it is not
   asked.
"""
import pytest

from engine.bank import BANK_DIR, load_bank
from engine.procedures import load_procedures
from engine.session import Session
import pocket_portal

BANK = load_bank(BANK_DIR)
PROCS = load_procedures(BANK_DIR, BANK)


def _session():
    return Session(BANK, log=lambda r: None, procedures=PROCS)


VOCAB = pocket_portal.vocabulary(BANK)


def _run(*turns, spoken=False):
    """Each turn as EdgeCDSS sends it: pocket_words, then the session."""
    s = _session()
    return [s.handle(pocket_portal.pocket_words(t, VOCAB) or t, spoken=spoken) for t in turns]


@pytest.mark.parametrize("spoken", [False, True])
@pytest.mark.parametrize("turn", ["epi dose in cardiac arrest", "epinephrine in cardiac arrest",
                                  "ketamine dose in a burn patient for pain", "fentanyl for pain in a child"])
def test_in_inside_a_sentence_is_not_a_route(turn, spoken):
    for t in _run("eighty kilos", turn, spoken=spoken):
        assert t.written_text != "IM or IN?", t.written_text


def test_epi_in_cardiac_arrest_reads_back_its_one_signed_route():
    t = _run("eighty kilos", "epi dose in cardiac arrest")[-1]
    assert t.kind == "readback" and "cardiac arrest" in t.written_text.lower(), t.written_text
    assert "No signed" not in t.written_text


@pytest.mark.parametrize("turn", ["midazolam IN for seizure", "midazolam intranasal for seizure",
                                  "midazolam i n for seizure"])
def test_i_n_intranasal_and_capital_IN_still_count(turn):
    t = _run("eighty kilos", turn)[-1]
    assert t.kind == "readback" and ", IN, " in t.written_text, t.written_text


def test_a_bare_in_answering_a_route_question_counts():
    s = _session()
    s.handle("eighty kilos")
    q = s.handle("fentanyl for pain")
    assert q.data.get("asks") == "route" and "IN" in [c["label"] for c in q.data["choices"]], q.written_text
    t = s.handle("in")
    assert t.kind == "readback" and ", IN, " in t.written_text, t.written_text


@pytest.mark.parametrize("turn", ["ketamine im for pain", "ketamine i m for pain"])
def test_im_or_in_is_not_asked_when_only_im_is_signed_for_the_use(turn):
    """Ketamine for pain is signed IM and IV, not IN: a spoken "im" is not asked "IM or IN?"."""
    t = _run("eighty kilos", turn, spoken=True)[-1]
    assert t.written_text != "IM or IN?", t.written_text
    assert t.kind == "readback" and ", IM, " in t.written_text, t.written_text


def test_a_route_question_offers_only_the_routes_signed_for_the_use():
    t = _run("eighty kilos", "ketamine for pain")[-1]
    assert t.data.get("asks") == "route", t.written_text
    assert {c["label"] for c in t.data["choices"]} == {"IM", "IV"}

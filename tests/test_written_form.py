"""Two forms of every answer (owner, 2026-11-19): the spoken form for the voice ("eye
vee", "pee oh") and a written form for a screen, with the route letters IV, IM, IO, IN,
PO and NEB. Only the routes differ; the written form is never spoken.

The examples are now on the EMS list (2026-12-07); the retired PFC list is no longer used."""
import re

import pytest

from engine import indications, words
from engine.bank import BANK_DIR, load_bank
from engine.session import Session
from tests.test_ems_reachable import UNREACHABLE, fresh, phrases

BANK = load_bank(BANK_DIR)
SPOKEN_ROUTE = re.compile(r"(?i)\b(eye vee|eye em|eye oh|pee oh|nebuliser)\b")
BARE = re.compile(r"(?<![A-Za-z])(IV|IM|IO|IN|PO|NEB)(?![A-Za-z])")


def _forms(turn):
    assert turn.written_text == " ".join([turn.written, *turn.written_after])
    assert len(turn.written_after) == len(turn.after)
    pairs = list(zip([turn.written, *turn.written_after], [turn.say, *turn.after]))
    if "written" in turn.data:  # "why" (and its repeat): shown: the full source line; said: document and page (owner, 2026-12-05)
        assert not SPOKEN_ROUTE.search(turn.written) and turn.written.startswith("Source: ")
        assert not BARE.search(turn.say) and turn.say == words.say_routes(turn.say)
        pairs = pairs[1:]
    for written, said in pairs:
        assert not SPOKEN_ROUTE.search(written), written     # on screen: letters
        assert not BARE.search(said), said                    # in the voice: words
        assert words.say_routes(written) == said, (written, said)


def _read_back(e):
    """The session and read-back of e, asked with the typed words of test_ems_reachable;
    every turn on the way has both forms."""
    for first, more, _kg in phrases(e):
        s = fresh()
        turn = s.handle(first)
        _forms(turn)
        if turn.kind == "ask" and turn.say.startswith("Which one"):
            tell = indications.TELL.get(e["ems_id"])
            turn = s.handle(tell[1][0] if tell else more)
            _forms(turn)
        if turn.kind == "readback" and s._pending["ems_id"] == e["ems_id"]:
            return s, turn
    raise AssertionError(f"{e['ems_id']} not reached")


@pytest.mark.parametrize("e", [e for e in BANK.entries if e["ems_id"] not in UNREACHABLE],
                         ids=lambda e: e["ems_id"])
def test_every_signed_entry_has_both_forms(e):
    s, turn = _read_back(e)
    assert turn.kind == "readback"
    assert re.search(rf"(?<![A-Za-z]){e['route']}(?![A-Za-z])", turn.written), turn.written
    for said in ("why", "repeat", "confirm", "why", "repeat"):
        _forms(s.handle(said))


def test_the_written_read_back_has_the_letters_and_the_spoken_one_the_words():
    s = Session(BANK)
    turn = s.handle("fentanyl for pain iv eighty kilos")
    assert turn.written == "Fentanyl, Pain management, IV, eighty kilos. Confirm?"
    assert turn.say == "Fentanyl, Pain management, eye vee, eighty kilos. Confirm?"
    po = Session(BANK).handle("acetaminophen for pain po seventy kilos")
    assert po.written == "Acetaminophen, Fever or Pain, PO, seventy kilos. Confirm?"
    assert "pee oh" in po.say


def test_questions_holds_and_the_pair_question_have_both_forms():
    s = Session(BANK)
    turn = s.handle("ketamine for pain eighty kilos")
    assert turn.written == "Which route: IV or IM?"
    _forms(turn)
    pair = Session(BANK).handle("fentanyl for pain i n eighty kilos", spoken=True)
    assert (pair.written, pair.say) == ("IM or IN?", "Eye em or intranasal?")
    held = Session(BANK).handle("ketamine for pain i n eighty kilos")
    assert held.written == "No signed IN dose of ketamine for pain."
    _forms(held)


def test_the_boot_line_and_an_expired_read_back_have_both_forms():
    s = Session(BANK)
    _forms(s.announce)
    t = [0.0]
    s = Session(BANK, clock=lambda: t[0])
    s.handle("fentanyl for pain iv eighty kilos")
    t[0] = 31.0
    _forms(s.expire_pending())

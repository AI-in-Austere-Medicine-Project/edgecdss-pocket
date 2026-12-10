"""Routes as they sound (owner's choices, 2026-11-19): IV "eye vee", IM "eye em", IO "eye
oh", IN "intranasal", PO "pee oh", NEB "nebuliser". No spoken line has a bare route
abbreviation: not a read-back, question or hold, and not the signed text when it is
spoken ("why", cautions). The signed text, the bank and the log keep the letters.

The examples are now on the EMS list (2026-12-07); the retired PFC list is no longer used."""
import json
import re

import pytest

from engine import indications, words
from engine.bank import BANK_DIR, load_bank
from engine.session import Session
from tests.test_ems_reachable import LOG, UNREACHABLE, fresh, phrases

BANK = load_bank(BANK_DIR)
BARE = re.compile(r"(?<![A-Za-z])(IV|IM|IO|IN|PO|NEB)(?![A-Za-z])")
CHOSEN = {"IV": "eye vee", "IM": "eye em", "IO": "eye oh", "IN": "intranasal",
          "PO": "pee oh", "NEB": "nebuliser"}


def _no_bare(turn):
    for line in [turn.say, *turn.after]:
        assert not BARE.search(line), line


def test_the_owners_spellings():
    assert words.ROUTE_WORDS == CHOSEN


@pytest.mark.parametrize("text, said", [
    ("IV", "Eye vee"), ("IM", "Eye em"), ("IO", "Eye oh"), ("IN", "Intranasal"),
    ("PO", "Pee oh"), ("NEB", "Nebuliser"), ("IM or IN?", "Eye em or intranasal?"),
    ("by IV", "by eye vee"),
    ("Load 1 mg/kg IV/IO over 60 seconds", "Load 1 mg/kg eye vee or eye oh over 60 seconds"),
    ("0.4–2mg IV/IM/SC/IN; repeat", "0.4–2mg eye vee or eye em or SC or intranasal; repeat"),
    ("breakthrough pain — IM/IN", "breakthrough pain — eye em or intranasal"),
    ("NASEMSO prefers IN/IM over IV or IO", "NASEMSO prefers intranasal or eye em over eye vee or eye oh"),
    # Words that only contain the letters are left alone.
    ("IVP via the ETT, in labour, INR, POCUS, nebulised", "IVP via the ETT, in labour, INR, POCUS, nebulised"),
])
def test_say_routes(text, said):
    assert words.say_routes(text) == said


def _read_back(e):
    """The session and read-back of e, asked with the typed words of test_ems_reachable;
    no turn on the way has a bare route."""
    for first, more, _kg in phrases(e):
        s = fresh()
        turn = s.handle(first)
        _no_bare(turn)
        if turn.kind == "ask" and turn.say.startswith("Which one"):
            tell = indications.TELL.get(e["ems_id"])
            turn = s.handle(tell[1][0] if tell else more)
            _no_bare(turn)
        if turn.kind == "readback" and s._pending["ems_id"] == e["ems_id"]:
            return s, turn
    raise AssertionError(f"{e['ems_id']} not reached")


@pytest.mark.parametrize("e", [e for e in BANK.entries if e["ems_id"] not in UNREACHABLE],
                         ids=lambda e: e["ems_id"])
def test_every_signed_entry_spoken_without_bare_routes(e):
    s, turn = _read_back(e)
    assert turn.kind == "readback", turn.text
    assert CHOSEN[e["route"]] in turn.say, turn.say
    for said in ("why", "repeat", "confirm", "why", "repeat"):
        turn = s.handle(said)
        _no_bare(turn)
    assert LOG[-1]["route"] in CHOSEN   # the log keeps the letters (the shared session logs to LOG)


def test_questions_and_holds_say_routes():
    s = Session(BANK)
    s.handle("eighty kilos")
    asked = s.handle("ketamine for pain")
    assert asked.say.startswith("Which route: eye vee"), asked.say
    _no_bare(asked)
    held = Session(BANK)
    held.handle("eighty kilos")
    turn = held.handle("ketamine for pain po")
    _no_bare(turn)
    io = Session(BANK).handle("ketamine for agitation io eighty kilos")
    assert "eye oh" in io.say, io.say


def test_confusable_route_question_said_as_routes():
    s = Session(BANK)
    turn = s.handle("fentanyl for pain i n eighty kilos", spoken=True)   # "IM or IN?"
    _no_bare(turn)


def test_signed_text_and_log_keep_the_letters():
    bank = json.loads((BANK_DIR / "bank.json").read_text())
    assert any("IV/IO" in c for e in bank["entries"] for c in e["serve_cautions"])
    s = Session(BANK)
    s.handle("fentanyl for pain iv eighty kilos")
    dose = s.handle("confirm")
    assert dose.kind == "dose"
    assert dose.data["record"]["route"] == "IV"

"""The read-back names every choice that picked the entry (owner ruling, 2026-12-06):

"the read-back names every choice that picked the entry, including the product, for example
'Naloxone, opiate overdose, nasal spray, I N, adult. Confirm?' The same for auto-injector or
vial, initial or second dose, and large or small patient."

The use, route and patient were already read back; the told-apart choice (indications.TELL)
was not, so "nasal spray" and "vial" gave the same read-back. Now the choice follows the use,
whether it was said at once, answered at "Which one", or tapped.
"""
import pytest

import pocket_portal as pp
from engine import indications
from engine.bank import BANK_DIR, load_bank
from engine.procedures import load_procedures
from tests.test_ems_reachable import reach
from tests.test_tap_choices import tap_walk

BANK = load_bank(BANK_DIR)
PROCS = load_procedures(BANK_DIR, BANK)
TOLD = [e for e in BANK.entries if e.get("ems_id") in indications.TELL]


def test_ten_entries_are_told_apart():
    assert sorted(e["ems_id"] for e in TOLD) == sorted(indications.TELL)
    assert len(TOLD) == 10


def readback(steps):
    s = pp.session(BANK, lambda r: None, PROCS)
    for x in steps:
        t = s.handle(x)
    assert t.kind == "readback", t.written_text
    return t, s._pending["ems_id"]


def test_naloxone_nasal_spray_and_vial_read_back_differently():
    spray, a = readback(["naloxone", "adult 80 kilos", "intranasal", "nasal spray"])
    vial, b = readback(["naloxone", "adult 80 kilos", "intranasal", "vial"])
    assert (a, b) == ("EMS-169", "EMS-170")
    assert spray.written_text == "Naloxone, Opiate overdose, nasal spray, IN, eighty kilos. Confirm?"
    assert vial.written_text == "Naloxone, Opiate overdose, vial, IN, eighty kilos. Confirm?"


def test_said_at_once_reads_back_the_choice_too():
    t, ems = readback(["naloxone nasal spray intranasal 80 kilos adult"])
    assert ems == "EMS-169" and ", nasal spray, " in t.written_text


@pytest.mark.parametrize("e", TOLD, ids=lambda e: e["ems_id"])
def test_every_told_apart_entry_reads_back_its_choice_after_the_use(e):
    """By taps alone: the read-back before the dose names the choice, once, after the use."""
    choice = indications.TELL[e["ems_id"]][0]
    _, _, seen = tap_walk(e, reach(e)[2])
    back = [w for w, asks, _ in seen if asks == "confirm"]
    assert back, seen
    line = back[-1]
    assert line.count(choice) == 1, line
    # drug, use, choice, route, patient: the choice on its own, just before the route
    assert f", {choice}, {e['route']}, " in line, line
    assert not line.split(f", {choice}, ")[0].endswith(choice), line

"""Owner ruling, 2026-12-06: "Pocket never speaks a drip rate, in a dose line or on "why". It
says the time only. Remove "150 gtt/min" from EMS-015 and check every entry. The log keeps
the full quote."

The signed caution text is unchanged in the list; Pocket says it without the drip rate (a
number of drops per minute, or a drop set run "wide open"), keeping the time. What "why"
writes to the log (and shows) keeps the signed line in full.
"""
import re

import pytest

from engine.bank import BANK_DIR, load_bank
from engine.session import boot, caution_lines

BANK = load_bank(BANK_DIR)
BY_ID = {e["ems_id"]: e for e in BANK.entries}
RATE = re.compile(r"gtts?\s*/\s*min|wide open", re.I)


def test_no_line_pocket_says_for_any_entry_names_a_drip_rate():
    for e in BANK.entries:
        for volume in (True, False):
            for line in caution_lines(e, volume):
                assert not RATE.search(line), (e["ems_id"], line)


def _why(phrase):
    s = boot(log=lambda r: None)
    t = s.handle(phrase)
    if t.kind == "readback":
        t = s.handle("confirm")
    assert t.kind == "dose", t.written_text
    return t, s.handle("why")


@pytest.mark.parametrize("phrase, said, signed", [
    ("amiodarone for wide complex tachycardia iv child 20 kilos",          # EMS-015
     "Caution: In 100 cc over 20 min.", "In 100 cc over 20 min at 150 gtt/min"),
    ("magnesium sulfate for wide complex tachycardia iv 80 kilos",          # EMS-144
     "Caution: In 100 mL NS over 5 min.", "In 100 mL NS over 5 min (200 gtt/min, 10 gtt set)."),
    ("amiodarone for wide complex tachycardia iv 80 kilos",                 # EMS-012
     "Caution: Infusion over 10 min.", "Infusion over 10 min, 60 gtt set wide open."),
])
def test_why_says_the_time_only_and_the_log_keeps_the_signed_line(phrase, said, signed):
    dose, why = _why(phrase)
    assert not RATE.search(dose.text) and not RATE.search(why.text), why.text
    assert said in why.after and said in why.written_after
    assert signed in why.written                                 # logged as "written"


def test_the_signed_list_is_unchanged():
    assert BY_ID["EMS-015"]["serve_cautions"][0] == "In 100 cc over 20 min at 150 gtt/min; Consult OLMC."
    assert BY_ID["EMS-012"]["serve_cautions"][1] == "Infusion over 10 min, 60 gtt set wide open."

"""Pocket carries none of the formulary's misprints (owner, 2026-12-06): "One test per line
that pins Pocket's answer, so a misprint can never come back through a re-export or a
re-signing." The 20 lines are the owner's list for the formulary's maintainer, kept outside
the repository; docs/MISPRINTS.md gives each line, what the page prints, what Pocket says and
what decides it.

Each test pins Pocket's whole answer, word for word, and checks the misprinted figure is not
in it. Drip rates (lines 4, 16, 17, 18): Pocket never says one, in a dose line or on "why" (owner
ruling 2026-12-06: the time only). Four signed cautions state a drip rate (EMS-015, 144, 145,
146); "why" says them without it and logs them as signed (tests/test_no_drip_rate.py).
"""
import re

import pytest

from engine.bank import BANK_DIR, load_bank
from engine.session import boot
from tests.test_ems_reachable import UNREACHABLE, reach

BANK = load_bank(BANK_DIR)
RATE = re.compile(r"\d+\s*gtts?\s*/\s*min|gtts?\s+per\s+minute|drops? per minute", re.I)


def ask(*phrases):
    """(entry, kind, written text, what "why" says) for a typed request; a follow-up phrase
    answers a question only."""
    s = boot(log=lambda r: None)
    t = s.handle(phrases[0])
    for p in phrases[1:]:
        if t.kind == "ask":
            t = s.handle(p)
    entry = None
    if t.kind == "readback":
        entry = s._pending["ems_id"]
        t = s.handle("confirm")
    why = s.handle("why").text if t.kind == "dose" else ""
    return entry, t.kind, t.written_text, why


CYANIDE = "cyanide inhalation known smoke suspected"
# (line, phrases, entry, what Pocket says, figures the misprint would put in it)
LINES = [
    (1, ["epinephrine for cardiac arrest iv child zero point five kilos zero years"], "EMS-081",
     "Epinephrine zero point zero zero five milligrams. Milligrams only, no volume.", ["zero point five mils"]),
    (2, ["fentanyl for pain iv child six kilos zero years"], "EMS-103",
     "Fentanyl six micrograms. Zero point one two mils of fifty micrograms per mil. Use a one mil syringe.",
     ["zero point zero eight", "four micrograms"]),
    (3, ["hydroxocobalamin for cyanide poisoning iv child two kilos zero years", CYANIDE], "EMS-114",
     "Hydroxocobalamin one hundred and forty milligrams. Five point six mils of five grams per two hundred. Over fifteen minutes.",
     ["eight point four", "two hundred and ten"]),
    (4, ["hydroxocobalamin for cyanide poisoning iv child twenty kilos six years", CYANIDE], "EMS-114",
     "Hydroxocobalamin one thousand four hundred milligrams. Fifty-six mils of five grams per two hundred. Over fifteen minutes.",
     ["133", "one hundred and thirty-three", "gtt"]),
    (5, ["pralidoxime for organophosphate poisoning im child twenty kilos six years"], "EMS-199",
     "Pralidoxime three hundred milligrams. Six mils of fifty per mil.", ["eight mils", "four hundred"]),
    (5, ["pralidoxime for organophosphate poisoning im child twenty three kilos six years"], "EMS-199",
     "Pralidoxime three hundred and forty-five milligrams. Six point nine mils of fifty per mil.", ["eight mils"]),
    (6, ["ketamine for pain iv child twenty four kilos seven years"], "EMS-131",
     "Ketamine four point eight milligrams. Too small to draw. No volume. Over ten minutes.", ["ten milligrams", "zero point one mils"]),
    (6, ["ketamine for pain iv child thirty six kilos twelve years"], "EMS-131",
     "Ketamine seven point two milligrams. Zero point zero seven mils of one hundred per mil. Use a one mil syringe. Over ten minutes.",
     ["ten milligrams", "zero point one mils"]),
    (7, ["atropine for symptomatic bradycardia iv child two kilos zero years"], "EMS-024",
     "Atropine zero point one milligrams. Raised to the signed minimum. Zero point two five mils of zero point four per mil. Use a one mil syringe.",
     ["zero point three mils"]),
    (7, ["atropine for symptomatic bradycardia iv child four kilos zero years"], "EMS-024",
     "Atropine zero point one milligrams. Raised to the signed minimum. Zero point two five mils of zero point four per mil. Use a one mil syringe.",
     ["zero point three mils"]),
    (8, ["atropine for symptomatic bradycardia iv child thirty kilos ten years"], "EMS-024",
     "Atropine zero point six milligrams. One point five mils of zero point four per mil.", ["one point three mils"]),
    (8, ["atropine for symptomatic bradycardia iv child thirty six kilos twelve years"], "EMS-024",
     "Atropine zero point seven two milligrams. One point eight mils of zero point four per mil.", ["one point three mils"]),
    (10, ["adenosine for svt iv eighty kilos adult"], "EMS-005",
     "Adenosine twelve milligrams. Four mils of twelve per four.", ["one hundred per mil", "zero point one two"]),
    (10, ["adenosine for svt iv child ten kilos two years"], "EMS-006",
     "Adenosine two milligrams. Zero point six seven mils of twelve per four.", ["tablet", "one hundred per mil"]),
    (11, ["calcium chloride for hyperkalemia iv eighty kilos adult"], "EMS-032",
     "Calcium chloride one gram. Ten mils of one gram per ten. Over three minutes.", ["ten per mil", "one hundred mils"]),
    (11, ["calcium chloride for blood product administration iv child two kilos zero years"], "EMS-036",
     "Calcium chloride twenty milligrams. Zero point two mils of one gram per ten. Use a one mil syringe. Over three minutes.",
     ["ten per mil"]),     # at 10 mg/mL it would be two mils; the exact line above pins 0.2
    (12, ["magnesium sulfate for torsades iv eighty kilos adult"], "EMS-145",
     "Magnesium sulfate two grams. Four mils of five hundred per mil. Over five minutes.", ["five per mil", "four hundred mils"]),
    (13, ["pralidoxime for organophosphate poisoning im child two kilos zero years"], "EMS-199",
     "Pralidoxime thirty milligrams. Zero point six mils of fifty per mil.", ["thirty per mil", "one mil of"]),
    (14, ["diphenhydramine for allergic reaction po eighty kilos adult"], "EMS-055",
     "Diphenhydramine twenty-five milligrams. Milligrams only, no volume.", ["twenty-five mils"]),
    (15, ["dextrose for hypoglycemia iv child zero point five kilos zero years"], "EMS-051",
     "Dextrose zero point five grams. Five mils of twenty-five grams per two fifty, as an infusion.", ["five hundred milligrams"]),
    (16, ["amiodarone for post resuscitation care iv child twenty kilos six years"], "EMS-015",
     "Amiodarone one hundred milligrams. Two mils of fifty per mil. Over twenty minutes.", ["forty minutes", "gtt"]),
    (17, ["calcium chloride for calcium channel iv child twenty kilos six years"], "EMS-037",
     "Calcium chloride four hundred milligrams. Four mils of one gram per ten. Over ten minutes.", ["twenty minutes", "gtt", "ten per mil"]),
    (18, ["magnesium sulfate for wide complex tachycardia iv child twenty kilos six years"], "EMS-149",
     "Magnesium sulfate one thousand milligrams. Two mils of five hundred per mil. Over five minutes.", ["ten minutes", "gtt"]),
]
HOLDS = [   # lines whose misprint would give a dose where Pocket holds
    (9, ["diphenhydramine for allergic reaction po child two kilos zero years"], "No signed dose of diphenhydramine for a child."),
    (9, ["diphenhydramine for allergic reaction po child thirty kilos ten years"], "No signed dose of diphenhydramine for a child."),
    (19, ["ondansetron for nausea iv child six kilos one years"], "No signed dose at this weight."),
    (19, ["ondansetron for nausea im child six kilos one years"], "No signed dose at this weight."),
    (20, ["acetaminophen for fever iv child four kilos zero years"], "No signed dose at this weight."),
    (20, ["acetaminophen for fever iv child eight kilos one years"], "No signed dose at this weight."),
    (6, ["ketamine for pain iv child twenty kilos six years"], "No signed dose at this weight."),
]


@pytest.mark.parametrize("line, phrases, entry, said, never", LINES,
                         ids=[f"line{x[0]}-{x[2]}-{i}" for i, x in enumerate(LINES)])
def test_pocket_says_the_signed_answer_not_the_misprint(line, phrases, entry, said, never):
    got_entry, kind, text, _why = ask(*phrases)
    assert (got_entry, kind, text) == (entry, "dose", said)
    assert not [n for n in never if n.lower() in text.lower()]


@pytest.mark.parametrize("line, phrases, said", HOLDS, ids=[f"line{x[0]}-{i}" for i, x in enumerate(HOLDS)])
def test_pocket_holds_where_the_misprint_would_give_a_dose(line, phrases, said):
    _entry, kind, text, _why = ask(*phrases)
    assert (kind, text) == ("hold", said)


def test_every_line_is_pinned():
    assert {x[0] for x in LINES} | {x[0] for x in HOLDS} == set(range(1, 21))


# Drip rates (lines 4, 16, 17, 18) ---------------------------------------------------------

@pytest.mark.parametrize("e", [e for e in BANK.entries if e["ems_id"] not in UNREACHABLE], ids=lambda e: e["ems_id"])
def test_no_dose_line_ever_says_a_drip_rate(e):
    got = reach(e)
    if got is not None:
        assert not RATE.search(got[0].text) and "gtt" not in got[0].text.lower()


SAYS_A_RATE_ON_WHY = {"EMS-015", "EMS-144", "EMS-145", "EMS-146"}


def test_only_these_signed_cautions_state_a_drip_rate():
    """These four signed cautions state a drip rate; "why" says them without it. Pinned so a
    new one cannot appear unseen."""
    assert {e["ems_id"] for e in BANK.entries if any(RATE.search(c) for c in e["serve_cautions"])} == SAYS_A_RATE_ON_WHY


def test_why_says_magnesiums_time_and_no_rate():
    """EMS-144 to 146 (adult): the row's five minutes, and no drip rate, neither the row's
    200 gtt/min nor the table's 600 gtt/min (line 18)."""
    _e, _k, _t, why = ask("magnesium sulfate for wide complex tachycardia iv eighty kilos adult")
    assert "over 5 min" in why and "gtt" not in why and "600" not in why


@pytest.mark.parametrize("line, phrases", [
    (4, ["hydroxocobalamin for cyanide poisoning iv child twenty kilos six years", CYANIDE]),
    (17, ["calcium chloride for calcium channel iv child twenty kilos six years"]),
    (18, ["magnesium sulfate for wide complex tachycardia iv child twenty kilos six years"]),
])
def test_why_says_no_drip_rate(line, phrases):
    assert not RATE.search(ask(*phrases)[3])


def test_why_says_no_drip_rate_for_amiodarone_child():
    """Line 16 (owner ruling 2026-12-06): the time only, "In 100 cc over 20 min."."""
    why = ask("amiodarone for post resuscitation care iv child twenty kilos six years")[3]
    assert not RATE.search(why) and "In 100 cc over 20 min." in why

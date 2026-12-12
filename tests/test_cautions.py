"""Owner ruling, 2026-11-08, on what follows a dose.

1. Dose first, always. A caution or contraindication is spoken after the dose only
   when it names a condition the medic stated for this patient ("burns"); every
   other caution goes to "why".
2. When no volume was computed, no spoken caution states a volume. Concentrations
   (mg/mL, 1:1,000) are kept (owner, 2026-11-08 second review). The signed text in
   bank.json is unchanged; the spoken form is derived from it. Quotes under "why" are
   read word for word.
3. A stated contraindication holds the dose, as EdgeCDSS's A12 does: it is a gate,
   not a caution (owner, second review). Dose first means dose before caution when
   the dose serves.

The examples are now on the EMS list (2026-12-07); the retired PFC list is no longer used.
"""
import copy
import dataclasses
import re

import pytest

from engine.bank import BANK_DIR, load_bank
from engine.session import Session, boot
from grammar.vocabulary import CONDITIONS, CONDITION_PATTERNS

BANK = load_bank(BANK_DIR)
TXA = "tranexamic acid for hemorrhage iv eighty kilos"
KETAMINE_RSI = "ketamine for rsi iv eighty kilos"


@pytest.fixture
def s():
    return boot(BANK_DIR)


def _with(which, **change):
    """SYNTHETIC DATA: the EMS bank with deep copies of the entries `which` picks, each
    field in `change` replaced by change[field](entry). Not signed entries; the bank on
    disk and BANK are untouched."""
    entries = []
    for e in BANK.entries:
        if which(e):
            e = copy.deepcopy(e)
            e.update({k: f(e) for k, f in change.items()})
        entries.append(e)
    assert entries != BANK.entries
    return dataclasses.replace(BANK, entries=entries)


# ── 1. Spoken only when it names a stated condition ─────────────────────────

def test_a_stated_condition_a_caution_names_is_spoken_after_the_dose(s):
    readback = s.handle(f"{TXA} hypotension")
    assert readback.say == ("Tranexamic acid, Acute obvious or suspected moderate to severe hemorrhage"
                            " with or without hypotension, eye vee, eighty kilos, hypotension. Confirm?")
    dose = s.handle("confirm")
    assert dose.say == "Tranexamic acid two grams. Twenty mils of one gram per ten."
    assert dose.after == ["Caution: Slow push; monitor for hypotension."]


def test_a_condition_said_on_its_own_is_noted_and_kept_for_this_patient(s):
    assert s.handle("hypotension").say == "Noted: hypotension."
    s.handle(TXA)
    assert s.handle("confirm").after == ["Caution: Slow push; monitor for hypotension."]


def test_a_condition_the_entry_does_not_name_speaks_nothing(s):
    s.handle("fentanyl for pain iv eighty kilos burns")
    dose = s.handle("confirm")
    assert dose.kind == "dose"
    assert dose.after == []


def test_new_patient_clears_the_conditions(s):
    s.handle("hypotension")
    s.handle("new patient")
    assert s.handle(TXA).kind == "readback"
    assert s.handle("confirm").after == []


# ── 3. A stated contraindication holds ─────────────────────────────────────

HELD_KETAMINE = "Held. Ketamine is contraindicated with {}."   # no alternative named (owner ruling 1, 2026-12-07)


def test_a_condition_said_first_holds_the_later_request(s):
    s.handle("hypertension")
    assert s.handle(KETAMINE_RSI).text == HELD_KETAMINE.format("uncontrolled hypertension")


def test_a_condition_said_at_the_read_back_holds(s):
    assert s.handle(KETAMINE_RSI).kind == "readback"
    assert s.handle("hypertension").text == HELD_KETAMINE.format("uncontrolled hypertension")
    assert s.handle("confirm").say == "Nothing to confirm."


def test_a_child_is_held_too(s):
    assert s.handle(f"{KETAMINE_RSI} hypertension").text == HELD_KETAMINE.format("uncontrolled hypertension")
    s.handle("new patient")
    turn = s.handle("ketamine for rsi child six years twenty kilos hypertension")
    assert turn.text == HELD_KETAMINE.format("uncontrolled hypertension")


def test_after_the_hold_another_drug_can_be_asked_for(s):
    s.handle(f"{KETAMINE_RSI} hypertension")
    assert s.handle("rocuronium for rsi").kind == "readback"
    dose = s.handle("confirm")
    assert dose.say.startswith("Rocuronium") and dose.after == []


def test_a_hold_names_no_other_drug_even_one_this_patient_could_have(s):
    # Ketamine lists uncontrolled hypertension; fentanyl's procedural sedation entry does not.
    assert s.handle("ketamine for procedural sedation iv eighty kilos hypertension").text == (
        "Held. Ketamine is contraindicated with uncontrolled hypertension.")


def test_a_drug_both_list_holds_the_same_way():
    # Both list the condition. SYNTHETIC DATA, not a signed entry: no other EMS drug for the
    # same use lists a condition that holds ketamine, so a copy of fentanyl's procedural
    # sedation entries is given ketamine's "Uncontrolled hypertension" for this test.
    s = Session(_with(lambda e: e["drug"] == "fentanyl" and e["indication"] == "Procedural Sedation",
                      contraindications=lambda e: e["contraindications"] + ["Uncontrolled hypertension"]))
    assert s.handle("ketamine for procedural sedation iv eighty kilos hypertension").text == (
        "Held. Ketamine is contraindicated with uncontrolled hypertension.")


def test_a_relative_or_qualified_contraindication_does_not_hold(s):
    # "Respiratory depression — unless airway is established or using for procedural
    # sedation": spoken after the dose, not a gate.
    s.handle("fentanyl for pain iv eighty kilos respiratory depression")
    dose = s.handle("confirm")
    assert dose.kind == "dose"
    assert dose.after[0].startswith("Contraindicated: Respiratory depression — unless")


# ── the condition words ────────────────────────────────────────────────────

# Read as conditions, but no signed EMS contraindication or caution names them.
NAMES_NO_EMS_LINE = {
    "altered", "altered mental status", "aneurysm", "aortic aneurysm", "aortic dissection", "asthma",
    "asthmatic", "blood clot", "brain tumor", "brain tumour", "burn", "burns", "cephalosporin allergy",
    "crush", "crush injury", "delirium tremens", "denervation", "diabetic coma", "digoxin toxicity",
    "dvt", "egg allergy", "elderly", "enlarged prostate", "eye injury", "head injury", "head trauma",
    "high potassium", "hypercalcaemia", "hypercalcemia", "hyperglycaemia", "hyperglycemia",
    "hyperkalaemic", "hyperkalemic", "hypokalaemia", "hypokalemia", "hypothermia", "hypothermic",
    "hypoxia", "hypoxic", "i c p", "icp", "ileus", "in labor", "in labour", "intracranial bleed",
    "intubated", "m a o i", "maoi", "on digoxin", "peanut allergy", "penicillin allergy",
    "pyloric stenosis", "raised icp", "sarcoidosis", "sleep apnea", "sleep apnoea", "soy allergy",
    "spinal cord injury", "spinal injury", "subarachnoid haemorrhage", "subarachnoid hemorrhage",
    "thrombosis", "unable to swallow",
}
_NO_LINE = pytest.mark.xfail(strict=True, reason="names no line on the EMS list (finding 2026-12-07; fixed in its own PR)")


@pytest.mark.parametrize("term", [pytest.param(t, marks=_NO_LINE) if t in NAMES_NO_EMS_LINE else t
                                  for t in sorted(CONDITIONS)])
def test_every_condition_word_names_at_least_one_signed_line(term):
    pattern = re.compile(CONDITION_PATTERNS[CONDITIONS[term]], re.I)
    lines = [t for e in BANK.entries for t in e["contraindications"] + e["serve_cautions"]]
    assert any(pattern.search(t) for t in lines), term


def test_a_condition_is_heard_whole(s):
    p = s.parse("spinal cord injury")
    assert p.conditions == ["spinal cord injury"] and p.labels == []


# ── 2. No spoken mL unless a volume was computed ───────────────────────────

@pytest.mark.parametrize("request_,line", [
    ("norepinephrine for non-hemorrhagic hypotension iv eighty kilos",
     "Caution: From the 16 mcg/mL bag; push over 1 min (p.2)."),
])
def test_concentration_warnings_are_spoken(s, request_, line):
    # Was epinephrine on the PFC list; no EMS epinephrine line states a concentration
    # without a volume, so the EMS example is norepinephrine's push dose.
    s.handle(request_)
    assert s.handle("confirm").data["record"]["volume_ml"] is None
    assert line in s.handle("why").after


def test_with_a_volume_the_signed_caution_is_spoken_whole(s):
    # Adenosine IV: 4 mL of the vial, so the signed lines keep their mL.
    s.handle("adenosine for svt iv eighty kilos")
    dose = s.handle("confirm")
    assert dose.data["record"]["volume_ml"] == 4.0
    why = s.handle("why").after
    assert any(w.startswith("Caution: ") for w in why)
    assert "Caution: Rapid push with 10 mL flush." in why


def test_without_a_volume_only_the_sentences_with_a_volume_drop():
    # "1 g is 10 mL of 10%. Slow push into a large vein; ..." keeps its second sentence.
    # SYNTHETIC DATA, not a signed entry: no EMS line mixes a sentence with a volume and
    # one without, so a copy of norepinephrine's push dose (no volume computed) is given
    # that line for this test.
    line = "1 g is 10 mL of 10%. Slow push into a large vein; extravasation causes tissue necrosis (SMOG p.101)."
    s = Session(_with(lambda e: e["ems_id"] == "EMS-182",
                      serve_cautions=lambda e: e["serve_cautions"] + [line]))
    s.handle("norepinephrine for non-hemorrhagic hypotension iv eighty kilos")
    assert s.handle("confirm").data["record"]["volume_ml"] is None
    why = s.handle("why")
    assert "Caution: Slow push into a large vein; extravasation causes tissue necrosis (SMOG p.101)." in why.after


def test_a_condition_gates_only_on_what_the_contraindication_says(s):
    # "Closed-angle glaucoma" holds midazolam. "Alcohol intoxication" holds buprenorphine
    # but not midazolam, whose entries do not list it; "alcohol" alone is not a condition.
    assert s.handle("midazolam for seizure iv eighty kilos glaucoma").kind == "hold"
    for word in ("diabetic", "diabetes", "alcohol"):
        assert word not in CONDITIONS
    s.handle("new patient")
    assert s.handle("versed for seizure iv eighty kilos intoxicated").kind == "readback"
    s.handle("new patient")
    assert s.handle("buprenorphine for opioid withdrawal po eighty kilos alcohol intoxication").kind == "hold"

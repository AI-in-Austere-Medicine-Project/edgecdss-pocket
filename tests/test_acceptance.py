"""README acceptance tests A1, B1, C1, C2, E1, G1, typed. They become spoken
tests in phase 2."""
import json
import pathlib
import shutil

import pytest

from engine.session import START_UP_LINE, boot
from engine.bank import BANK_DIR

# The EMS list (moved off the retired PFC list, 2026-12-07): the examples are midazolam for
# seizure (EMS-158, its 5 mg/mL vial) where they were PFC ketamine for agitation, and drugs
# with no signed EMS dose (morphine, succinylcholine) where they were magnesium and amiodarone.
BANK = BANK_DIR
REQUEST = "midazolam for seizure iv eighty kilos"
READBACK_SAID = "Midazolam, Anticonvulsant, EtOH withdrawal, eye vee, eighty kilos. Confirm?"
DOSE_SAID = "Midazolam five milligrams. One mil of five per mil."


@pytest.fixture
def s():
    return boot(BANK)


def play(session, *phrases):
    return [session.handle(p) for p in phrases]


# ── A1 ─────────────────────────────────────────────────────────────────────

def test_a1_new_patient_clears_weight_and_the_next_dose_asks_for_it(s):
    *_, dose = play(s, REQUEST, "confirm")
    assert dose.kind == "dose"
    cleared = s.handle("new patient")
    assert cleared.say == "New patient. Weight and age cleared."
    next_turn = s.handle("midazolam for seizure iv")
    assert next_turn.say == "Weight?"
    assert "eighty" not in next_turn.text


def test_a1_new_patient_never_reuses_a_child_either(s):
    play(s, "child midazolam for seizure iv twenty kilos", "confirm", "new patient")
    # No weight and no "child" left: an adult's entry can only come from a new weight.
    assert s.handle("midazolam for seizure iv").say == "Weight?"
    readback = s.handle("eighty kilos")
    assert readback.say == READBACK_SAID


def test_a1_new_patient_in_the_read_back_drops_the_pending_dose(s):
    play(s, REQUEST, "new patient")
    assert s.handle("confirm").say == "Nothing to confirm."


def test_a1_new_patient_and_a_request_in_one_phrase_asks_for_weight(s):
    play(s, REQUEST, "confirm")
    assert s.handle("new patient midazolam for seizure iv").say.endswith("Weight?")


# ── B1 ─────────────────────────────────────────────────────────────────────

def _b1(session, spoken):
    first = session.handle(f"midazolam {spoken}")
    session.handle("eighty kilos")
    session.handle("seizure")
    readback = session.handle("iv")
    dose = session.handle("confirm")
    return first, readback, dose


def test_b1_the_spoken_amount_is_read_back_as_spoken(s):
    first, readback, _ = _b1(s, "five hundred milligrams")
    assert first.say == "Heard midazolam five hundred milligrams. Weight?"
    assert readback.say == ("Midazolam, Anticonvulsant, EtOH withdrawal, eye vee, eighty kilos. "
                            "You said five hundred milligrams. Confirm?")


def test_b1_the_engines_own_dose_is_given(s):
    _, _, dose = _b1(s, "five hundred milligrams")
    assert dose.say == DOSE_SAID
    assert "five hundred milligrams" not in dose.text


@pytest.mark.parametrize("spoken", ["one milligram", "five hundred milligrams",
                                    "nine thousand milligrams", "two grams",
                                    "zero point five micrograms"])
def test_b1_the_spoken_number_is_never_computed_on(spoken):
    """Same dose, same volume, whatever was said."""
    _, _, dose = _b1(boot(BANK), spoken)
    assert dose.say == DOSE_SAID


def test_b1_the_parser_keeps_the_amount_as_words_only(s):
    parsed = s.parse("midazolam five hundred milligrams")
    assert parsed.stated == ["five hundred milligrams"]
    assert all(isinstance(x, str) for x in parsed.stated)
    assert parsed.weight is None
    assert parsed.age is None


@pytest.mark.parametrize("vial", ["five milligrams per mil", "five mg per ml",
                                  "five milligrams in one mil"])
def test_b1_a_stated_vial_that_is_the_signed_vial_gives_the_volume(s, vial):
    # Owner ruling 2026-11-08. The words are compared with the signed vial's own
    # words; the volume is the kit's, never worked out from what was said.
    play(s, f"{REQUEST} {vial}")
    dose = s.handle("confirm")
    assert dose.say == DOSE_SAID
    assert dose.data["record"]["volume_ml"] == 1


@pytest.mark.parametrize("vial", ["one hundred milligrams per mil", "five hundred milligrams in five mils",
                                  "ten mils", "fifty micrograms per mil", "one milligram per mil"])
def test_b1_a_stated_vial_that_is_not_the_signed_vial_is_not_used(s, vial):
    play(s, f"{REQUEST} {vial}")
    dose = s.handle("confirm")
    assert dose.say == "Midazolam five milligrams. Stated vial not used, no volume."
    assert dose.data["record"]["volume_ml"] is None


def test_b1_one_stated_vial_that_is_not_signed_withholds_the_volume(s):
    play(s, f"{REQUEST} five milligrams per mil one hundred milligrams per mil")
    assert s.handle("confirm").say.endswith("Stated vial not used, no volume.")


def test_b1_another_drugs_vial_is_not_this_drugs(s):
    # Rocuronium's signed vial is 10 mg/mL; said for midazolam it is not midazolam's.
    play(s, f"{REQUEST} ten milligrams per mil")
    assert s.handle("confirm").say.endswith("Stated vial not used, no volume.")


# ── C1 ─────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("phrase", ["keto", "keto for pain", "keto for pain eighty kilos iv",
                                    "ket", "keta"])
def test_c1_a_name_close_to_two_drugs_asks(s, phrase):
    turn = s.handle(phrase)
    assert turn.kind == "ask"
    assert turn.say == "Ketamine or ketorolac?"


def test_c1_there_is_no_auto_resolution_on_repeat(s):
    s.handle("keto for pain eighty kilos iv")
    assert s.handle("keto").say == "Ketamine or ketorolac?"
    assert s.handle("confirm").say == "Nothing to confirm."


def test_c1_the_answer_keeps_what_was_already_said(s):
    s.handle("keto for rsi eighty kilos iv")       # EMS: ketamine for RSI (was PFC ketamine for agitation)
    assert s.handle("ketamine").say == "Ketamine, Rapid Sequence Induction, eye vee, eighty kilos. Confirm?"


def test_c1_answering_ketorolac_holds(s):
    s.handle("keto for pain eighty kilos iv")
    assert s.handle("ketorolac").say == "No signed dose for ketorolac."


# ── C2 ─────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("phrase,heard", [
    ("morphine", "morphine"), ("morphine for pain eighty kilos iv", "morphine"),
    ("ketorolac for pain", "ketorolac"), ("toradol", "toradol"), ("succinylcholine", "succinylcholine"),
])
def test_c2_an_unsigned_drug_speaks_the_hold_and_nothing_else(s, phrase, heard):
    turn = s.handle(phrase)
    assert turn.kind == "hold"
    assert turn.text == f"No signed dose for {heard}."


def test_c2_nothing_follows_the_hold(s):
    s.handle("morphine")
    assert s.handle("confirm").say == "Nothing to confirm."
    assert s.handle("why").say == "No dose to explain."


# ── E1 ─────────────────────────────────────────────────────────────────────

def _tampered(tmp_path, edit, rehash=True):
    import hashlib
    d = tmp_path / "bank"
    shutil.copytree(BANK, d)   # a scratch copy
    bank = json.loads((d / "bank.json").read_text())
    edit(bank)
    (d / "bank.json").write_text(json.dumps(bank))
    if rehash:
        man = json.loads((d / "manifest.json").read_text())
        man["sha256"]["bank.json"] = hashlib.sha256((d / "bank.json").read_bytes()).hexdigest()
        (d / "manifest.json").write_text(json.dumps(man))
    return d


def _unsign(bank):
    bank["entries"][0]["signoff"] = False


def _pending_signer(bank):
    bank["entries"][0]["signer"] = "PENDING_CLINICAL_SIGNOFF"


def _sentinel(bank):
    bank["entries"][0]["cautions"][0]["text"] = "NEEDS_MANUAL_ENTRY"


def _example(bank):
    bank["bank_version"] = "EXAMPLE-1"


@pytest.mark.parametrize("edit", [_unsign, _pending_signer, _sentinel, _example])
def test_e1_an_unsigned_or_example_bank_is_announced_and_refuses_all_doses(tmp_path, edit):
    s = boot(_tampered(tmp_path, edit))
    assert s.announce.kind == "refused"
    assert s.announce.say.startswith("Bank refused")
    for phrase in (REQUEST, "confirm", "why",
                   "new patient", "morphine"):
        turn = s.handle(phrase)
        assert turn.kind == "refused"
        assert "milligrams" not in turn.text


def test_e1_a_bank_whose_hash_does_not_match_is_refused(tmp_path):
    s = boot(_tampered(tmp_path, lambda b: None, rehash=False))
    # json re-serialised: the bytes moved, so the manifest no longer describes them.
    assert s.announce.kind == "refused"


def test_e1_a_missing_bank_is_refused(tmp_path):
    assert boot(tmp_path / "nothing").announce.kind == "refused"


# ── G1 ─────────────────────────────────────────────────────────────────────

ENTRIES = json.loads((BANK / "bank.json").read_text())["entries"]


def test_g1_boot_says_pocket_ready_and_logs_the_set_the_full_version_and_hash():
    """Owner, 2026-11-21: "Pocket ready." and the prototype sentence are spoken; the set name,
    version and hash go to the log, not the speaker."""
    man = json.loads((BANK / "manifest.json").read_text())
    records = []
    s = boot(BANK, log=records.append)
    assert s.announce.kind == "boot"
    assert s.announce.data["bank_version"] == man["bank_version"]
    assert s.announce.data["hash"] == man["sha256"]["bank.json"][:8]
    assert s.announce.say == START_UP_LINE                # names no set (owner, 2026-11-23: one drug list)
    assert (records[0]["bank_version"], records[0]["bank_hash"]) == (man["bank_version"],
                                                                    man["sha256"]["bank.json"])


def test_g1_why_speaks_the_source_of_the_dose_just_given(s):
    from engine.session import why_said
    play(s, REQUEST, "confirm")
    entry = next(e for e in ENTRIES if e["drug"] == "midazolam" and e["route"] == "IV"
                 and e["population"] == "adult" and e["indication"] == "Anticonvulsant; EtOH withdrawal")
    why = s.handle("why")
    assert why.kind == "why"
    assert entry["source"] in why.written                 # shown and logged in full
    assert why.say == why_said(entry)                     # said: document and page (owner, 2026-12-05)
    assert entry["signer"] in why.written                 # who signed: shown and logged, not said
    assert entry["date"] in why.written and entry["date"] not in why.say   # no dates said


def test_g1_why_works_at_the_read_back_and_does_not_lose_it(s):
    s.handle(REQUEST)
    assert s.handle("why").kind == "why"
    assert s.handle("confirm").kind == "dose"


@pytest.mark.parametrize("i", range(len(ENTRIES)))
def test_g1_every_entry_can_speak_its_source(i):
    """Through the engine's own `why`, for each of the signed entries."""
    from engine.session import why_text, without_pl_olmc
    e = ENTRIES[i]
    text = why_text(e)
    assert e["source"] in text
    assert e["signer"] in text and e["date"] in text
    if e["quote"]:
        # Word for word, less provider-level and OLMC text (owner rule, 2026-11-23): on the EMS
        # list three entries' quotes print one (EMS-086, EMS-087, EMS-168; see test_ems_cautions).
        shown = " | ".join(c for c in (without_pl_olmc(c) for c in e["quote"].split(" | ")) if c)
        assert shown in text
        assert (shown == e["quote"]) == (e["ems_id"] not in {"EMS-086", "EMS-087", "EMS-168"})
    if e["page"] is not None:
        assert "Page" in text


# ── D1: read-back on every dose flow; only a confirm word proceeds ──────────
# Owner, 2026-11-16: confirm words confirm, yes, correct, affirmative; anything else at the
# read-back asks "Say confirm or cancel." (why and repeat excepted), two misses cancel
# (tests/test_confirm_step.py holds the rest, and the invariant).

def test_only_a_confirm_word_proceeds(s):
    s.handle(REQUEST)
    for phrase in ("why", "repeat", "ok"):
        assert s.handle(phrase).kind != "dose", phrase
    assert s.handle("yes").kind == "dose"


def test_d1_two_misses_cancel_and_no_dose_follows(s):
    s.handle(REQUEST)
    assert s.handle("go").say == "Say confirm or cancel."
    assert s.handle("give it").say == "Cancelled."
    assert s.handle("confirm").say == "Nothing to confirm."

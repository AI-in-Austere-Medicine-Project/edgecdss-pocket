"""RSI and failed airway on the one drug list, the EMS set (owner decision, 2026-11-23):
"RSI and failed airway keep their signed step text. For each dose step, tell me whether a
signed EMS entry exists for that drug and indication, and what dose it gives compared with
the step. Change no doses. Steps with no EMS entry hold; list them for me."

A step's dose links to an EMS entry only when it is the same drug, indication and
population and gives the dose the step states, or the owner has amended the step to that
entry's dose (6 and 6b, 2026-11-23); every other dose holds, with why, until the
owner rules. Pocket never computes a dose that disagrees with the step it has just read.
"""
import copy
import hashlib
import json
import pathlib

import pytest

from engine.bank import BANK_DIR, load_bank
from engine.procedures import ProceduresRefused, load_procedures
from engine.session import STEP_HELD, STEP_HELD_AFTER, boot

EMS_FILE = BANK_DIR / "procedures.json"
RAW = json.loads(EMS_FILE.read_text())


def _steps(raw):
    return {(p["name"], s["id"]): s for p in raw["procedures"] for s in p["steps"]}


def test_the_signed_steps_file_is_unchanged():
    """The sha256 of bank/ems/procedures.json at tag pre-v2.0-archive. There its step text,
    order and branch were compared with the PFC steps file (the text as signed 2026-11-20),
    and each dose with the PFC dose it was: unchanged but for 6 and 6b, amended by the owner.
    Re-pinned 2026-12-12 for the owner's failed-airway ruling (FA4C and child_under; no other
    step text changed), was 2d9c483b61b4b7ef4750e03a000f25cf1569f9733bc8ecb821d53d85773888de.
    Re-pinned 2026-12-18 for the owner's failed-airway order (the question first, then each answer's steps)
    and FA1 without its heading (the signed wording kept in its original_text), was 77d2f2f870f98ff1f8adc54e621be3fce238b6b7dfe0bd3d165ddf4ec4b6f361."""
    assert hashlib.sha256(EMS_FILE.read_bytes()).hexdigest() == (
        "c00246d47c248882eee32cd4fbec97d917341404ff99bbd22eb19cf0477eb44e")


def test_the_childs_linked_dose_gives_the_dose_the_step_states():
    bank = load_bank(BANK_DIR)
    e = next(x for x in bank.entries if x.get("ems_id") == "EMS-135")
    assert (e["drug"], e["indication_class"], e["population"]) == ("ketamine", "RSI", "peds")
    assert e["rule"] == {"max": 2.0, "min": 2.0, "per_kg": True, "units": "mg/kg"}
    assert "2mg/kg" in _steps(RAW)[("rsi", "P3")]["text"].replace(" ", "")


def _walk(*said):
    s = boot()
    for line in said:
        t = s.handle(line)
    return t


def test_the_adult_dose_steps_say_the_formulary_doses():
    """Steps 6 and 6b, amended by the owner (tests/test_rsi_adult_fixed_doses.py)."""
    assert _walk("rsi eighty kilos", *["next"] * 5).after == ["For the dose, say ketamine."]
    assert _walk("rsi eighty kilos", *["next"] * 6).after == ["For the dose, say rocuronium."]


def test_the_child_steps_are_recorded_but_rsi_holds_whole_for_a_child():
    """Owner, 2026-11-23: the child's RSI holds whole (tests/test_rsi_child_holds.py). The
    child steps keep their links and holds in the file; none is read."""
    t = _walk("rsi child twenty kilos")
    assert (t.kind, t.say) == ("hold", "No signed RSI steps for a child.")
    assert _walk("rsi child twenty kilos", *["next"] * 7, "ketamine").kind != "dose"


def test_failed_airway_is_unchanged():
    # Owner, 2026-12-18: the question first; "yes" reads the signed FA1 first.
    assert _walk("failed airway").kind == "ask"
    t = _walk("failed airway", "yes")
    assert t.kind == "step" and t.say.endswith("Improve position, video laryngoscope, gum elastic bougie change blade/operator.")


def _load(tmp_path, mutate):
    import shutil
    d = tmp_path / "b"
    shutil.copytree(BANK_DIR, d)
    raw = copy.deepcopy(RAW)
    mutate(raw)
    (d / "procedures.json").write_text(json.dumps(raw))
    return load_procedures(d)


def _p6(raw):
    return next(s for p in raw["procedures"] for s in p["steps"] if s["id"] == "6")


@pytest.mark.parametrize("mutate, why", [
    (lambda r: _p6(r)["doses"][0].update(held=""), "held dose needs its drug and why"),
    (lambda r: _p6(r)["doses"].__setitem__(0, {"drug": "ketamine", "ems_id": "EMS-201"}), "EMS-201 is not ketamine"),
    (lambda r: _p6(r)["doses"].__setitem__(0, {"drug": "ketamine", "ems_id": "EMS-999"}), "is not one signed entry"),
])
def test_a_dose_that_is_neither_one_signed_entry_nor_held_with_why_refuses_the_file(tmp_path, mutate, why):
    with pytest.raises(ProceduresRefused, match=why):
        _load(tmp_path, mutate)

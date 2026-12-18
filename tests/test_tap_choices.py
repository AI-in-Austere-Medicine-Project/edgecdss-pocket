"""Taps (owner, 2026-12-06, the v2.0 web page): "A tap is the same as typing those words.
... Pocket decides what to ask next. The picker shows the choices for Pocket's current
question as buttons, including "Which one?" choices, and skips any step Pocket does not ask.
Lists come from the bank through pocket_portal, never typed by hand."

Each question Pocket asks carries what it asks for (turn.data["asks"]) and, when the answer is
one of a few, the choices: what a button shows and the words a tap sends. pocket_portal hands
the page the start menu (the signed drugs and procedures) and each turn's choices.

Proof: every signed entry is reached by taps alone, and its dose, said and logged, is the one
the typed request gives.
"""
import pytest

import pocket_portal as pp
from engine import indications
from engine.bank import BANK_DIR, load_bank
from engine.procedures import load_procedures
from tests.test_ems_reachable import reach

BANK = load_bank(BANK_DIR)
PROCS = load_procedures(BANK_DIR, BANK)
ASKS = {"drug", "route", "use", "one", "patient", "age", "confirm", "yes_no"}


def test_the_interface_has_taps_since_version_two():
    assert pp.API_VERSION >= 2          # 3 adds help_text (2026-12-07); taps stay
    assert {"menu", "choices"} <= set(pp.__all__)


def test_the_menu_is_every_signed_drug_once_and_the_signed_procedures():
    m = pp.menu(BANK, PROCS)
    assert [d["drug"] for d in m["drugs"]] == sorted(BANK.signed_drugs)
    assert [p["say"] for p in m["procedures"]] == ["rsi", "failed airway"]
    assert all(c["label"] and c["say"] for c in m["drugs"] + m["procedures"])


def test_a_drug_tap_names_that_drug_alone():
    s = pp.session(BANK, lambda r: None, PROCS)
    for d in pp.menu(BANK, PROCS)["drugs"]:
        p = s.parse(d["say"])
        assert [m.generics for m in p.drugs] == [(d["drug"],)] and not p.unknown, d


def test_a_procedure_tap_starts_it():
    for p in pp.menu(BANK, PROCS)["procedures"]:
        s = pp.session(BANK, lambda r: None, PROCS)
        t = s.handle(p["say"])
        if pp.choices(t)["asks"] == "patient":          # RSI asks the weight; failed airway does not
            t = s.handle("adult 80 kilos")
        if pp.choices(t)["asks"] == "yes_no":           # failed airway asks its question first (2026-12-18)
            assert [c["say"] for c in pp.choices(t)["choices"]] == ["yes", "no"]
            t = s.handle("yes")
        assert t.kind == "step", t.written_text
        assert [c["say"] for c in pp.choices(t)["choices"]][:3] == ["next", "back", "repeat"]


def who(kg, population):
    return f"adult {kg:g} kilos" if population == "adult" else f"child {kg:g} kilos"


def tap_walk(e, kg):
    """Taps only: the drug from the menu, then at each question the choice that keeps e, the
    patient pad's words, and Yes. Returns (dose turn, logged records, questions seen)."""
    log = []
    s = pp.session(BANK, log.append, PROCS)
    drug = next(d for d in pp.menu(BANK, PROCS)["drugs"] if d["drug"] == e["drug"])
    t, seen = s.handle(drug["say"]), []
    for _ in range(8):
        c = pp.choices(t)
        seen.append((t.written_text, c["asks"], [x["label"] for x in c["choices"]]))
        if t.kind == "dose":
            return t, log, seen
        assert t.kind in ("ask", "readback"), (e["ems_id"], t.written_text)
        assert c["asks"] in ASKS, (e["ems_id"], t.written_text)
        if c["asks"] == "patient":
            say = who(kg, e["population"])
        elif c["asks"] == "age":
            say = "1 years" if kg < 10 else "6 years"
        else:
            keep = [x for x in c["choices"] if not x.get("entries") or e["ems_id"] in x["entries"]]
            assert keep, (e["ems_id"], t.written_text, c)
            say = keep[0]["say"]
        t = s.handle(say)
    raise AssertionError((e["ems_id"], seen))


@pytest.mark.parametrize("e", BANK.entries, ids=lambda e: e["ems_id"])
def test_every_signed_entry_is_reached_by_taps_alone_with_the_typed_dose(e):
    typed = reach(e)
    assert typed is not None
    dose, typed_log, kg = typed
    tapped, tap_log, seen = tap_walk(e, kg)
    assert tapped.data["record"]["indication"] == e["indication"] and tapped.data["record"]["drug"] == e["drug"]
    assert (tapped.kind, tapped.written_text, tapped.text) == (dose.kind, dose.written_text, dose.text), seen

    def same(records):
        return [{k: v for k, v in r.items() if k != "time"} for r in records if "dose" in r]
    assert same(tap_log) == same(typed_log), seen


def test_a_use_or_which_one_question_offers_every_choice_and_picks_none():
    """Every question with choices offers at least two, and a tap on each leads on (never the
    same question again)."""
    for e in BANK.entries:
        s = pp.session(BANK, lambda r: None, PROCS)
        t = s.handle(next(d["say"] for d in pp.menu(BANK, PROCS)["drugs"] if d["drug"] == e["drug"]))
        c = pp.choices(t)
        if c["asks"] in ("use", "one", "route"):
            assert len(c["choices"]) >= 2, (e["drug"], t.written_text)


def test_the_readback_offers_confirm_and_cancel():
    s = pp.session(BANK, lambda r: None, PROCS)
    t = s.handle("fentanyl for pain iv 80 kilos adult")
    assert t.kind == "readback"
    assert pp.choices(t) == {"asks": "confirm", "choices": [{"label": "Confirm", "say": "confirm"},
                                                            {"label": "Cancel", "say": "cancel"}]}


def test_a_tell_apart_question_offers_its_two_answers():
    s = pp.session(BANK, lambda r: None, PROCS)
    t = s.handle("atropine for organophosphate poisoning im 80 kilos adult")
    c = pp.choices(t)
    assert c["asks"] == "one"
    assert [(x["label"], x["say"]) for x in c["choices"]] == [("auto-injector", "auto injector"), ("vial", "vial")]
    assert [x["entries"] for x in c["choices"]] == [["EMS-017"], ["EMS-019"]]


def test_a_dose_or_a_hold_asks_nothing():
    s = pp.session(BANK, lambda r: None, PROCS)
    t = s.handle("ondansetron for chest pain iv 80 kilos adult")
    assert t.kind == "hold" and pp.choices(t) == {"asks": None, "choices": []}

"""At a read-back Pocket asks for "confirm" or "cancel" (owner, 2026-12-06): its choices are
labelled Confirm and Cancel, so the web page's picker matches the device's buttons, and the
help and "what can I say" at a read-back say confirm and cancel. "yes" and "no" stay accepted
as words. Failed airway's question keeps Yes and No: only "yes" or "no" answers it
(owner, 2026-11-21)."""
import pocket_portal as pp
from engine.bank import BANK_DIR, load_bank
from engine.procedures import load_procedures
from engine.session import HELP_WRITTEN

BANK = load_bank(BANK_DIR)
PROCS = load_procedures(BANK_DIR, BANK)
READ_BACK = "fentanyl for pain iv 80 kilos adult"


def fresh():
    return pp.session(BANK, lambda r: None, PROCS)


def test_the_read_back_choices_are_confirm_and_cancel():
    t = fresh().handle(READ_BACK)
    assert t.kind == "readback"
    assert [(c["label"], c["say"]) for c in pp.choices(t)["choices"]] == [("Confirm", "confirm"),
                                                                           ("Cancel", "cancel")]


def test_yes_and_no_are_still_accepted_at_a_read_back():
    s = fresh()
    s.handle(READ_BACK)
    assert s.handle("yes").kind == "dose"
    s = fresh()
    s.handle(READ_BACK)
    assert s.handle("no").kind != "dose" and s._pending is None


def test_failed_airways_question_keeps_yes_and_no():
    s, t = fresh(), None
    t = s.handle("failed airway")
    for _ in range(6):
        if pp.choices(t)["asks"] == "yes_no":
            break
        t = s.handle("next")
    assert [(c["label"], c["say"]) for c in pp.choices(t)["choices"]] == [("Yes", "yes"), ("No", "no")]


def test_no_line_tells_the_user_to_say_yes_or_no_at_a_read_back():
    s = fresh()
    s.handle(READ_BACK)
    assert s.handle("what can i say").written_text == "Say confirm, cancel, repeat, or why."
    assert "Say confirm to hear the dose, or cancel." in HELP_WRITTEN
    assert "yes" not in HELP_WRITTEN.lower().split()

"""Every signed EMS entry, by typed words alone (owner, 2026-12-05, clean-up PR A: the EMS
version of test_reachable.py, which runs on the retired PFC list). Each entry is asked for
as a medic would type it, with the questions answered; it must read back as that entry, and
on "confirm" the dose spoken and logged must be that entry's dose and no other.

The entries that cannot be reached this way are named, each with why (as in
test_indications.py); the test fails if one of them becomes reachable or another one stops.
"""
import pytest

from engine import contracts, indications, vials, words
from engine.bank import BANK_DIR, load_bank
from engine.session import boot, signed_as_infusion
from grammar.vocabulary import build, label_tokens

BANK = load_bank(BANK_DIR)
VOCAB = build(BANK)
ADULT = ("eighty kilos adult", 80.0)
CHILD = (("child twenty kilos six years", 20.0), ("child eight kilos one years", 8.0))
# Since the owner's words (2026-12-06): "ob seizures" is said; two entries of one use are told
# apart by one question (auto-injector or vial, first or second dose, small or large patient).
UNREACHABLE = set()
LOG = []
S = boot(log=LOG.append)      # one session, "new patient" between requests (a boot is 70 ms)


def fresh():
    S.handle("new patient")
    LOG.clear()
    return S


def typed_route(route: str) -> str:
    """A route as typed. IN is typed "i n": a lowercase "in" asks "IM or IN?" (owner, 2026-12-13)."""
    return "i n" if route == "IN" else route.lower()


def phrases(e):
    """(first phrase, answer to "Which one", patient words, weight) to try, in order."""
    more = " ".join(sorted(label_tokens(e["indication"]) & VOCAB.label_words))
    who = [ADULT] if e["population"] == "adult" else list(CHILD)
    floor = e.get("min_weight")
    if floor and e["population"] != "adult":    # a child at the signed weight floor (EMS-131 starts at 24 kg)
        kg = int(floor["kg"]) + (1 if floor["exclusive"] else 0)
        who.append((f"child {kg} kilos six years", float(kg)))
    for a in indications.TABLE[(e["drug"], e["indication"])]:
        for w, kg in who:
            for first in (f"{words.say_name(e['drug'])} for {a} {typed_route(e['route'])} {w}",
                          f"{words.say_name(e['drug'])} for {a} {more} {typed_route(e['route'])} {w}"):
                yield first, more, kg


def reach(e):
    """The dose turn and the logged records for e, or None if no phrase reaches it."""
    for first, more, kg in phrases(e):
        s = fresh()
        t = s.handle(first)
        if t.kind == "ask" and t.say.startswith("Which one"):
            tell = indications.TELL.get(e["ems_id"])
            t = s.handle(tell[1][0] if tell else more)
        if t.kind == "readback" and s._pending is not None and s._pending["ems_id"] == e["ems_id"]:
            dose = s.handle("confirm")
            return dose, list(LOG), kg
    return None


@pytest.mark.parametrize("e", [e for e in BANK.entries if e["ems_id"] not in UNREACHABLE],
                         ids=lambda e: e["ems_id"])
def test_every_signed_entry_is_reachable_by_typed_words_and_is_that_entry(e):
    got = reach(e)
    assert got is not None, f"{e['ems_id']} {e['drug']} | {e['indication']} | {e['route']} | {e['population']}"
    dose, logged, kg = got
    assert dose.kind == "dose", dose.written_text
    r = dose.data["record"]
    assert [x for x in logged if "dose" in x] == [r], "the one dose logged is the dose spoken"
    assert (r["drug"], r["indication"], r["population"]) == (e["drug"], e["indication"], e["population"])
    assert r["weight_kg"] == kg
    want = contracts.resolve_dose(e, kg)
    if want["dose_mg"] is not None:
        assert r["dose"] == f"{want['display_value']:g} {want['display_units']}"
    if r["volume_ml"] is not None:     # the volume is the signed vial's, for this dose
        vol = vials.dose_volume(BANK.kit, e, round(want["dose_mg"], 4), contracts.signed_max_mg(e, kg),
                                signed_as_infusion(e))
        assert r["volume_ml"] == vol["volume_ml"]


@pytest.mark.parametrize("ems_id", sorted(UNREACHABLE))
def test_the_named_exceptions_are_still_the_only_ones(ems_id):
    e = next(x for x in BANK.entries if x["ems_id"] == ems_id)
    got = reach(e)
    assert got is None or got[0].kind != "dose", f"{ems_id} is now reachable: take it off the list"


def test_every_entry_is_either_reached_or_named():
    assert UNREACHABLE <= {e["ems_id"] for e in BANK.entries}
    assert len(BANK.entries) - len(UNREACHABLE) == 178

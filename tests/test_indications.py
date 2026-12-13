"""A drug is offered and accepted only for its own signed entries' indications (owner,
2026-12-02). Bug on the board: the shared class "pain / fever" was offered for ketamine and
midazolam, and "fever" for either (and "pain" for midazolam) gave a dose."""
import pytest

from engine.session import boot
from tests.test_ems_reachable import typed_route


def says(*phrases):
    s = boot()
    return [s.handle(p) for p in phrases]


@pytest.mark.parametrize("drug,what", [("midazolam", "fever"), ("midazolam", "pain"), ("versed", "pain"),
                                       ("versed", "fever"), ("ketamine", "fever")])
@pytest.mark.parametrize("who", ["iv eighty kilos", "iv child twenty kilos"])
def test_an_unsigned_drug_and_indication_pair_holds(drug, what, who):
    generic = "midazolam" if drug == "versed" else drug
    asked, confirmed = says(f"{drug} for {what} {who}", "confirm")
    assert asked.kind == "hold" and asked.say.startswith(f"No signed dose of {generic} for {what}. Signed for: ")
    assert confirmed.kind != "dose"


@pytest.mark.parametrize("drug,what", [("midazolam", "fever"), ("midazolam", "pain"), ("ketamine", "fever")])
def test_the_same_as_an_answer_to_the_question(drug, what):
    question, answer, confirmed = says(f"{drug} iv eighty kilos", what, "confirm")
    assert question.kind == "ask" and "fever" not in question.say.lower()
    assert answer.kind == "hold" and answer.say.startswith(f"No signed dose of {drug} for {what}. Signed for: ")
    assert confirmed.kind != "dose"


# ── the whole list ──────────────────────────────────────────────────────────
import re  # noqa: E402

from engine import indications, words  # noqa: E402
from engine.session import _say_label  # noqa: E402
from grammar.vocabulary import CONDITIONS, build, label_tokens  # noqa: E402

S = boot()
BANK = S.bank
VOCAB = build(BANK)
WHO = ("eighty kilos adult", "child twenty kilos six years", "child eight kilos one years")
ROUTES = ("iv", "im", "in", "po", "neb")
ASKED = sorted(set(VOCAB.class_terms) | set(CONDITIONS) | {a for x in indications.TABLE.values() for a in x})
# Asked for by the printed words only (the owner's words are tests/test_indication_words.py).
NOT_SAYABLE = set()     # "OB Seizures" (EMS-147): "ob" is heard since the owner's words (2026-12-06)
AS_BEFORE = {"EMS-131"}                       # ketamine, child, pain, IV: "No signed dose at this weight."


def own(drug):
    return [e for e in BANK.entries if e["drug"] == drug]


def test_every_signed_indication_has_a_line_and_every_phrase_is_printed_in_it():
    assert set(indications.TABLE) == {(e["drug"], e["indication"]) for e in BANK.entries}
    for (drug, label), phrases in indications.TABLE.items():
        for a in phrases:
            assert set(indications.same(a)) <= indications.printed(label), (drug, label, a)


def test_every_indication_offered_for_a_drug_is_one_of_its_signed_entries():
    asked = 0
    for drug in sorted(BANK.signed_drugs):
        labels = {_say_label(e["indication"]) for e in own(drug)}
        for who in WHO:
            for route in ("", *ROUTES):
                S.handle("new patient")
                say = S.handle(f"{words.say_name(drug)} {route} {who}").written_text
                m = re.fullmatch(r"Which (?:indication|one): (.*)\?", say)
                if not m:
                    continue
                asked += 1
                left = m.group(1)
                tells = {c for i, (c, _) in indications.TELL.items() if any(x["ems_id"] == i for x in own(drug))}
                for lb in sorted(labels | tells, key=len, reverse=True):
                    left = left.replace(lb, "")
                assert not re.sub(r"\bor\b|[, ]", "", left), (drug, say)
                assert not re.search(r"\bPL\b|OLMC", say), say
    assert asked > 50


def test_every_unsigned_drug_and_indication_pair_holds():
    """Every drug x every indication or condition Pocket hears x patient x route: a read-back
    only when the entry prints what was said; a pair no entry prints is a hold that names it."""
    for drug in sorted(BANK.signed_drugs):
        name = words.say_name(drug)
        routes = sorted({typed_route(e["route"]) for e in own(drug)})
        for what in ASKED:
            signed = any(indications.answers(e, [what]) for e in own(drug))
            for who in WHO[:2]:
                for route in (routes if signed else [""]):
                    S.handle("new patient")
                    t = S.handle(f"{name} for {what} {route} {who}")
                    if t.kind == "readback":
                        e = S._pending
                        assert e["drug"] == drug and signed, (name, what, route, who)
                        assert set(indications.same(what)) <= indications.allowed(e)   # printed, or the owner's words
                    elif not signed and t.kind != "unrecognised":
                        assert t.kind == "hold" and t.written_text.startswith(f"No signed dose of {name} for "), \
                            (name, what, t.written_text)


def test_every_signed_entry_can_still_be_asked_for():
    reached = set()
    for e in BANK.entries:
        who = WHO if e["population"] != "adult" else WHO[:1]
        for a in indications.TABLE[(e["drug"], e["indication"])]:
            more = " ".join(sorted((label_tokens(e["indication"]) & VOCAB.label_words)))
            for w in who:
                for first in (f"{words.say_name(e['drug'])} for {a} {typed_route(e['route'])} {w}",
                              f"{words.say_name(e['drug'])} for {a} {more} {typed_route(e['route'])} {w}"):
                    S.handle("new patient")
                    t = S.handle(first)
                    if t.kind == "ask" and t.say.startswith("Which one"):
                        tell = indications.TELL.get(e["ems_id"])
                        t = S.handle(tell[1][0] if tell else more)
                    if t.kind == "readback":
                        reached.add(S._pending["ems_id"])
    missed = {e["ems_id"] for e in BANK.entries} - reached
    assert missed == NOT_SAYABLE | AS_BEFORE

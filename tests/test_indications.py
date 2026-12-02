"""A drug is offered and accepted only for its own signed entries' indications (owner,
2026-12-02). Bug on the board: the shared class "pain / fever" was offered for ketamine and
midazolam, and "fever" for either (and "pain" for midazolam) gave a dose."""
import pytest

from engine.session import boot


def says(*phrases):
    s = boot()
    return [s.handle(p) for p in phrases]


@pytest.mark.parametrize("drug,what", [("midazolam", "fever"), ("midazolam", "pain"), ("versed", "pain"),
                                       ("versed", "fever"), ("ketamine", "fever")])
@pytest.mark.parametrize("who", ["iv eighty kilos", "iv child twenty kilos"])
def test_an_unsigned_drug_and_indication_pair_holds(drug, what, who):
    generic = "midazolam" if drug == "versed" else drug
    asked, confirmed = says(f"{drug} for {what} {who}", "confirm")
    assert (asked.kind, asked.say) == ("hold", f"No signed dose of {generic} for {what}.")
    assert confirmed.kind != "dose"


@pytest.mark.parametrize("drug,what", [("midazolam", "fever"), ("midazolam", "pain"), ("ketamine", "fever")])
def test_the_same_as_an_answer_to_the_question(drug, what):
    question, answer, confirmed = says(f"{drug} iv eighty kilos", what, "confirm")
    assert question.kind == "ask" and "fever" not in question.say.lower()
    assert (answer.kind, answer.say) == ("hold", f"No signed dose of {drug} for {what}.")
    assert confirmed.kind != "dose"

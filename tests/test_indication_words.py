"""The owner's words for each signed use (owner, signed Andrew Azelton, 2026-12-06):

"Both columns are approved, "same" and "wider", for every row. ... Record the wider ones as
"owner ruling: accepted as this use".
- Plurals and common endings count as the same word.
- A word that fits two signed uses of one drug asks "Which one?" and never picks.
- A word signed only for another drug holds and names this drug's signed uses.
- Refuse any word that collides with a drug name, a number, a route or a command, and list
  the ones you refused."

Also "questions that tell apart the entries nobody can reach today: atropine for
organophosphate poisoning, naloxone for opiate overdose, diltiazem first and second dose,
ketamine large and small patient, and pralidoxime vial."

The words are grammar/indication_words.tsv, one row per line of grammar/indications.tsv.
"""
import pytest

from engine import indications, words
from engine.session import boot, use_said
from grammar.vocabulary import label_tokens

S = boot(log=lambda r: None)
BANK = S.bank
ROUTE_WORD = {"IV": "iv", "IM": "im", "IN": "i n", "PO": "po", "NEB": "neb"}   # "in" asks (owner, 2026-12-13)


def who(e):
    if e["population"] == "adult":
        return "eighty kilos adult"
    floor = e.get("min_weight")
    kg = int(floor["kg"]) + (1 if floor["exclusive"] else 0) if floor else 20
    return f"child {max(kg, 20)} kilos twelve years"


def turn(*phrases):
    S.handle("new patient")
    t = None
    for p in phrases:
        t = S.handle(p)
    return t


# ── the refused words ───────────────────────────────────────────────────────

REFUSED = {
    ("buprenorphine", "COWS ≥8 at time of follow-up", "repeat dose"): "a command: repeat",
    ("buprenorphine", "Opioid withdrawal & COWS ≥8", "first dose"): "a drug name: versed (its spelling 'first')",
    ("calcium chloride", "Calcium channel blocker/beta blocker OD", "calcium channel blocker overdose"): "a drug name: calcium",
    ("calcium chloride", "Calcium channel or beta blocker OD with a pulse", "calcium channel blocker overdose"): "a drug name: calcium",
    ("calcium chloride", "Magnesium OD", "magnesium toxicity"): "a drug name: magnesium",
    ("dextrose", "Hypoglycemia", "low glucose"): "a drug name: glucose",
    ("dextrose", "Hypoglycemia / altered mental status with glucose < 50", "low glucose"): "a drug name: glucose",
    ("diltiazem", "A-fib with RVR, Symptomatic A-flutter, or Paroxysmal SVT", "first dose"): "a drug name: versed (its spelling 'first')",
    ("diltiazem", "A-fib with RVR, Symptomatic A-flutter, or Paroxysmal SVT (2nd dose)", "repeat dose"): "a command: repeat",
    ("glucagon", "Hypoglycemia", "low glucose"): "a drug name: glucose",
    ("lidocaine", "IO Flush", "io"): "a route: io",
    ("lidocaine", "IO Flush", "io pain"): "a route: io",
    ("magnesium sulfate", "OB Seizures", "seizure in pregnancy"): "a route: in",
}


def test_exactly_these_words_are_refused_and_why():
    assert indications.REFUSED == REFUSED


def test_every_owner_row_is_a_signed_indication_and_both_columns_are_kept():
    assert set(indications.OWNER) == set(indications.TABLE)
    assert sum(len(v["same"]) + len(v["wider"]) for v in indications.OWNER.values()) == 325


# ── each accepted word reaches its own use ─────────────────────────────────

def accepted():
    for (drug, label), cols in sorted(indications.OWNER.items()):
        for kind in ("same", "wider"):
            for phrase in cols[kind]:
                if (drug, label, phrase) not in REFUSED:
                    yield drug, label, phrase


ACCEPTED = list(accepted())


def finish(t, e):
    """Answer "Which one" with the told-apart choice, or the printed label's words."""
    for _ in range(3):
        if t.kind != "ask" or not t.say.startswith("Which one"):
            break
        tell = indications.TELL.get(e["ems_id"])
        t = S.handle(tell[1][0] if tell else " ".join(sorted(label_tokens(e["indication"]) & S.vocab.label_words)))
    return t


@pytest.mark.parametrize("drug, label, phrase", ACCEPTED, ids=lambda x: x if isinstance(x, str) else "")
def test_an_accepted_word_reaches_every_entry_of_its_use(drug, label, phrase):
    for e in [x for x in BANK.entries if (x["drug"], x["indication"]) == (drug, label)]:
        t = finish(turn(f"{words.say_name(drug)} for {phrase} {ROUTE_WORD[e['route']]} {who(e)}"), e)
        assert t.kind == "readback" and S._pending["ems_id"] == e["ems_id"], (e["ems_id"], phrase, t.written_text)


def test_a_wider_word_is_recorded_as_the_owners_ruling():
    assert indications.WIDER_RULING == "owner ruling: accepted as this use"
    assert ("fentanyl", "Pain management", "burn pain") in indications.WIDER


# ── the rules ───────────────────────────────────────────────────────────────

@pytest.mark.parametrize("said, label", [
    ("fentanyl for fractures iv eighty kilos adult", "Pain management"),
    ("albuterol for wheezes neb eighty kilos adult", "Bronchospasm"),
    ("midazolam for convulsions im eighty kilos adult", "Anticonvulsant, EtOH withdrawal"),
    ("diphenhydramine for dystonic reactions im eighty kilos adult", "Dystonia"),
])
def test_plurals_and_common_endings_are_the_same_word(said, label):
    t = turn(said)
    assert t.kind == "readback" and label in t.written_text, t.written_text


def test_a_word_that_fits_two_signed_uses_asks_and_never_picks():
    """Every accepted word, for every drug, route and patient: when it fits two of the drug's
    entries that differ in use, Pocket asks; it never reads one back unasked."""
    for drug, label, phrase in ACCEPTED:
        for e in [x for x in BANK.entries if (x["drug"], x["indication"]) == (drug, label)]:
            fits = {x["indication"] for x in BANK.entries
                    if x["drug"] == drug and x["route"] == e["route"] and x["population"] == e["population"]
                    and indications.answers(x, [phrase])}
            group = [x for x in BANK.entries if x["indication"] in fits and x["ems_id"] in indications.TELL
                     and x["route"] == e["route"] and x["population"] == e["population"]]
            if len(group) == len(fits) and len(indications.told(group, [phrase])) == 1:
                continue                   # the word is the answer that tells them apart ("first dose")
            if len(fits) > 1:
                t = turn(f"{words.say_name(drug)} for {phrase} {ROUTE_WORD[e['route']]} {who(e)}")
                assert t.kind == "ask" and t.say.startswith("Which one"), (drug, phrase, t.written_text)


@pytest.mark.parametrize("said, held", [
    ("ondansetron for chest pain iv eighty kilos adult", "No signed dose of ondansetron for chest pain."),
    ("aspirin for nausea po eighty kilos adult", "No signed dose of aspirin for nausea."),
    ("naloxone for seizure i n eighty kilos adult", "No signed dose of naloxone for seizure."),
])
def test_a_word_signed_only_for_another_drug_holds_and_names_this_drugs_uses(said, held):
    t = turn(said)
    assert t.kind == "hold" and t.written_text.startswith(held + " Signed for: "), t.written_text
    drug = t.written_text.split(" for ")[0].split(" of ")[1]
    for e in [x for x in BANK.entries if words.say_name(x["drug"]) == drug]:
        assert use_said(e) in t.written_text, (e["ems_id"], t.written_text)


# ── the five rulings on the #55 findings ────────────────────────────────────

def test_ruling_1_a_stated_contraindication_holds_and_says_the_reason():
    t = turn("midazolam for seizure im eighty kilos adult hypotension")
    assert t.kind == "hold" and "Midazolam is contraindicated with hypotension." in t.written_text, t.written_text
    t = turn("midazolam for seizure im eighty kilos adult hypotensive")
    assert t.kind == "hold" and "Midazolam is contraindicated with hypotension." in t.written_text, t.written_text


def test_ruling_1_hypotension_is_still_what_epinephrine_and_norepinephrine_are_for():
    assert turn("norepinephrine for hypotension iv eighty kilos adult").kind == "readback"
    assert turn("epinephrine for hypotension iv child twenty kilos six years").kind == "readback"


def test_ruling_2_constant_crush_injury_reaches_the_crush_entry_said_once_in_hours():
    t = turn("fentanyl for constant crush injury iv eighty kilos adult")
    assert t.kind == "readback" and S._pending["indication"] == "Constant crush injury > 4hrs", t.written_text
    assert t.written_text.lower().count("crush injury") == 1 and "hours" in t.written_text
    assert "hrs" not in t.written_text and "hrs" not in t.say
    t = turn("fentanyl for crush injury iv eighty kilos adult")
    assert t.written_text.lower().count("crush injury") == 1, t.written_text


def test_ruling_3_burn_holds_and_names_the_signed_uses_burn_pain_reaches_pain():
    t = turn("fentanyl for burn iv eighty kilos adult")
    assert t.kind == "hold" and t.written_text.startswith("No signed dose of fentanyl for burn. Signed for: ")
    assert "Pain management" in t.written_text
    t = turn("fentanyl for burn pain iv eighty kilos adult")
    assert t.kind == "readback" and S._pending["indication"] == "Pain management", t.written_text


def test_ruling_4_provider_level_text_stays_out_of_why():
    for e in BANK.entries:
        from engine.session import why_said, why_text
        for text in (why_said(e), why_text(e)):
            assert "PROVIDERS" not in text and "PL-5" not in text and "PL5" not in text, (e["ems_id"], text)


@pytest.mark.parametrize("word", ["seizure", "seizures"])
@pytest.mark.parametrize("who_, ems", [("eighty kilos adult", "EMS-159"), ("child twenty kilos six years", "EMS-166")])
def test_ruling_5_seizure_and_seizures_reach_the_anticonvulsant_entries(word, who_, ems):
    t = turn(f"midazolam for {word} im {who_}")
    assert t.kind == "readback" and S._pending["ems_id"] == ems, t.written_text


# ── questions that tell apart the entries nobody could reach ───────────────

@pytest.mark.parametrize("first, question, answer, ems", [
    ("atropine for organophosphate poisoning im eighty kilos adult",
     "Which one: auto-injector, or vial?", "vial", "EMS-019"),
    ("atropine for organophosphate poisoning im eighty kilos adult",
     "Which one: auto-injector, or vial?", "auto injector", "EMS-017"),
    ("naloxone for opiate overdose i n eighty kilos adult",
     "Which one: nasal spray, or vial?", "nasal spray", "EMS-169"),
    ("naloxone for opiate overdose i n eighty kilos adult",
     "Which one: nasal spray, or vial?", "vial", "EMS-170"),
    ("diltiazem for atrial fibrillation iv eighty kilos adult",
     "Which one: initial dose, or second dose?", "second dose", "EMS-054"),
    ("diltiazem for atrial fibrillation iv eighty kilos adult",
     "Which one: initial dose, or second dose?", "initial dose", "EMS-053"),
    ("ketamine for delirium im eighty kilos adult",
     "Which one: small patient, or large patient?", "large patient", "EMS-128"),
    ("ketamine for delirium im eighty kilos adult",
     "Which one: small patient, or large patient?", "small patient", "EMS-127"),
    ("pralidoxime for organophosphate poisoning im eighty kilos adult",
     "Which one: auto-injector, or vial?", "vial", "EMS-198"),
    ("pralidoxime for organophosphate poisoning im eighty kilos adult",
     "Which one: auto-injector, or vial?", "auto injector", "EMS-197"),
])
def test_a_question_tells_apart_two_entries_of_one_use(first, question, answer, ems):
    q = turn(first)
    assert (q.kind, q.say) == ("ask", question), q.written_text
    t = S.handle(answer)
    assert t.kind == "readback" and S._pending["ems_id"] == ems, t.written_text


@pytest.mark.parametrize("said, ems", [
    ("diltiazem for afib second dose iv eighty kilos adult", "EMS-054"),
    ("diltiazem for afib initial dose iv eighty kilos adult", "EMS-053"),
    ("ketamine for agitated large patient im eighty kilos adult", "EMS-128"),
    ("naloxone for overdose nasal spray i n eighty kilos adult", "EMS-169"),
    ("atropine for organophosphate vial im eighty kilos adult", "EMS-019"),
])
def test_said_up_front_the_choice_needs_no_question(said, ems):
    t = turn(said)
    assert t.kind == "readback" and S._pending["ems_id"] == ems, t.written_text


def test_every_told_apart_word_is_safe():
    for ems, (choice, answers) in indications.TELL.items():
        for a in answers:
            assert indications.collides(a) is None, (ems, a)


# Every owner's word that asks "Which one" (reported to the owner before merge), with the
# choices: the drug's entries for that route and patient that the word fits.
ASKS = {
    ('atropine', 'op poisoning', 'IM adult'): 'Which one: auto-injector, or vial?',
    ('atropine', 'organophosphate', 'IM adult'): 'Which one: auto-injector, or vial?',
    ('atropine', 'pesticide poisoning', 'IM adult'): 'Which one: auto-injector, or vial?',
    ('diltiazem', 'a fib', 'IV adult'): 'Which one: initial dose, or second dose?',
    ('diltiazem', 'a flutter', 'IV adult'): 'Which one: initial dose, or second dose?',
    ('diltiazem', 'afib', 'IV adult'): 'Which one: initial dose, or second dose?',
    ('diltiazem', 'afib rvr', 'IV adult'): 'Which one: initial dose, or second dose?',
    ('diltiazem', 'psvt', 'IV adult'): 'Which one: initial dose, or second dose?',
    ('diltiazem', 'rapid a fib', 'IV adult'): 'Which one: initial dose, or second dose?',
    ('ketamine', 'agitated', 'IM adult'): 'Which one: small patient, or large patient?',
    ('ketamine', 'combative', 'IM adult'): 'Which one: small patient, or large patient?',
    ('ketamine', 'delirium', 'IM adult'): 'Which one: small patient, or large patient?',
    ('ketamine', 'severe agitation', 'IM adult'): 'Which one: small patient, or large patient?',
    ('naloxone', 'narcotic overdose', 'IN adult'): 'Which one: nasal spray, or vial?',
    ('naloxone', 'od', 'IN adult'): 'Which one: nasal spray, or vial?',
    ('naloxone', 'opioid overdose', 'IN adult'): 'Which one: nasal spray, or vial?',
    ('naloxone', 'overdose', 'IN adult'): 'Which one: nasal spray, or vial?',
    ('norepinephrine', 'low blood pressure', 'IV adult'): 'Which one: Hypotension or Septic shock or Persistent shock after volume replacement, or Non-hemorrhagic Hypotension or BP support prior to sedation?',
    ('pralidoxime', 'nerve agent', 'IM adult'): 'Which one: auto-injector, or vial?',
    ('pralidoxime', 'op poisoning', 'IM adult'): 'Which one: auto-injector, or vial?',
    ('pralidoxime', 'organophosphate', 'IM adult'): 'Which one: auto-injector, or vial?',
    ('pralidoxime', 'pesticide poisoning', 'IM adult'): 'Which one: auto-injector, or vial?',
}


def test_these_owner_words_and_only_these_ask_which_one():
    asks = {}
    for (drug, label), ps in sorted(indications.accepted().items()):
        for ph in ps:
            for e in [x for x in BANK.entries if x["drug"] == drug]:
                t = turn(f"{words.say_name(drug)} for {ph} {ROUTE_WORD[e['route']]} {who(e)}")
                if t.kind == "ask" and t.say.startswith("Which one"):
                    asks[(drug, ph, f"{e['route']} {e['population']}")] = t.say
    assert asks == ASKS

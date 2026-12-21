"""Portal API 4: what EdgeCDSS v6's router reads from Pocket (V6_PLAN.md section 2, rules 3 and 4, and
section 3; build row 3). "The drug names, the indication words and the dose-request shape all come from
Pocket (pocket_portal), so there is one vocabulary, not two."

The router's turns are free text, not Pocket requests: "can I give ketamine in head injury?" has words
Pocket's parser does not know, and parse() reads nothing in it. These three read what Pocket knows in such
a turn and ignore the rest. None of them gives a dose, and none of them decides a route for the turn:
that is EdgeCDSS's routing.
"""
import pocket_portal as pp
from engine.bank import BANK_DIR

BANK = pp.load_bank(BANK_DIR)
VOCAB = pp.vocabulary(BANK)
DOSE_KEYS = {"rule", "cap", "kit_vial", "dilution", "floor", "quote", "cautions", "serve_cautions", "repeat"}


# ── names_a_drug ────────────────────────────────────────────────────────────

def _names(text):
    return [(n["drug"], n["in_pocket"]) for n in pp.names_a_drug(text, VOCAB)]


def test_a_drug_named_in_free_text_is_found():
    assert _names("can I give ketamine in head injury?") == [("ketamine", True)]
    assert _names("why ketamine over fentanyl?") == [("ketamine", True), ("fentanyl", True)]
    assert _names("should I give TXA after 3 hours?") == [("tranexamic acid", True)]


def test_a_brand_or_a_medic_name_is_the_generic():
    assert _names("versed for the seizure") == [("midazolam", True)]


def test_a_drug_not_in_pockets_signed_list_is_found_and_marked():
    named = pp.names_a_drug("what about methylprednisolone", VOCAB)
    assert [n["drug"] for n in named] == ["methylprednisolone"] and named[0]["in_pocket"] is False


def test_no_drug():
    assert pp.names_a_drug("what do we have for pain?", VOCAB) == []
    assert pp.names_a_drug("eighty kilos", VOCAB) == []
    assert pp.names_a_drug("calcium channel blocker overdose", VOCAB) == []   # an indication, not calcium


def test_each_name_says_the_words_it_was_found_in():
    assert pp.names_a_drug("give him some fent", VOCAB) == [] or \
        pp.names_a_drug("give him some fent", VOCAB)[0]["term"] != "fent"       # the owner took "fent" out
    n = pp.names_a_drug("narcan for overdose", VOCAB)[0]
    assert n == {"term": "narcan", "drug": "naloxone", "in_pocket": True, "asks": []}


# ── dose_request ────────────────────────────────────────────────────────────

def test_the_dose_request_shape():
    r = pp.dose_request("fentanyl for pain IV eighty kilos", VOCAB)
    assert r["drugs"] == ["fentanyl"] and r["uses"] == ["pain / fever"] and r["routes"] == ["IV"]
    assert r["weight_kg"] == 80 and r["age_years"] is None and r["shape"] is True


def test_drug_plus_one_of_use_route_weight_or_age_is_the_shape():
    assert pp.dose_request("ketamine IM", VOCAB)["shape"] is True
    assert pp.dose_request("midazolam for seizure", VOCAB)["shape"] is True
    assert pp.dose_request("how much fentanyl for a 5 year old", VOCAB)["age_years"] == 5
    assert pp.dose_request("how much fentanyl for a 5 year old", VOCAB)["shape"] is True
    assert pp.dose_request("fentanyl adult", VOCAB)["shape"] is True


def test_a_drug_alone_or_no_drug_is_not_the_shape():
    assert pp.dose_request("ketamine", VOCAB)["shape"] is False
    assert pp.dose_request("eighty kilos", VOCAB)["shape"] is False
    assert pp.dose_request("what do we have for pain?", VOCAB)["shape"] is False


def test_a_stated_amount_is_reported_never_read_as_a_dose():
    r = pp.dose_request("should I give 100 of fentanyl?", VOCAB)
    assert r["drugs"] == ["fentanyl"] and r["stated_amount"] is True
    r = pp.dose_request("give fentanyl 50 mcg IV", VOCAB)
    assert r["stated_amount"] is True and r["routes"] == ["IV"]
    assert pp.dose_request("fentanyl for pain IV eighty kilos", VOCAB)["stated_amount"] is False


def test_the_shape_ignores_words_pocket_does_not_know():
    r = pp.dose_request("ok so can you give me the fentanyl for his pain, IV, he's about eighty kilos", VOCAB)
    assert r["drugs"] == ["fentanyl"] and r["routes"] == ["IV"] and r["weight_kg"] == 80


# ── signed_uses ─────────────────────────────────────────────────────────────

def test_signed_uses_for_a_category_name_drugs_uses_and_routes_only():
    uses = pp.signed_uses("pain", BANK, VOCAB)
    drugs = {u["drug"] for u in uses}
    assert {"fentanyl", "ketamine"} <= drugs and "morphine" not in drugs      # morphine is not in the EMS list
    for u in uses:
        assert set(u) == {"drug", "uses", "routes", "entries"}
        assert u["routes"] and u["entries"] and all(e.startswith("EMS-") for e in u["entries"])
        assert not any(ch.isdigit() for use in u["uses"] for ch in use if use.startswith("Repeat"))


def test_signed_uses_carry_no_dose():
    for u in pp.signed_uses("seizure", BANK, VOCAB):
        assert not DOSE_KEYS & set(u)
        assert u["drug"] in VOCAB.signed
    assert {u["drug"] for u in pp.signed_uses("seizure", BANK, VOCAB)} >= {"midazolam"}


def test_signed_uses_are_the_signed_list_only():
    every = {e["ems_id"] for e in BANK.entries}
    for category in ("pain", "seizure", "anaphylaxis", "nausea"):
        for u in pp.signed_uses(category, BANK, VOCAB):
            assert set(u["entries"]) <= every


def test_an_unknown_category_has_no_signed_uses():
    assert pp.signed_uses("dragon bite", BANK, VOCAB) == []


def test_the_same_category_words_as_a_dose_request():
    """One vocabulary: a category dose_request reads is one signed_uses answers."""
    assert pp.dose_request("fentanyl for pain", VOCAB)["uses"] == ["pain / fever"]
    assert "fentanyl" in {u["drug"] for u in pp.signed_uses("pain", BANK, VOCAB)}


def test_in_is_not_a_route_in_free_text():
    """"ketamine in head injury": "in" is a preposition. Pocket's own requests say "intranasal" or "i n"."""
    r = pp.dose_request("can I give ketamine in head injury?", VOCAB)
    assert r["routes"] == [] and r["shape"] is False
    assert pp.dose_request("midazolam intranasal", VOCAB)["routes"] == ["IN"]
    assert pp.dose_request("midazolam i n for seizure", VOCAB)["routes"] == ["IN"]


def test_a_number_of_something_pocket_does_not_count_is_not_a_stated_amount():
    r = pp.dose_request("should I give TXA after 3 hours?", VOCAB)
    assert r["stated_amount"] is False and r["shape"] is False
    assert pp.dose_request("ketamine, he's had 2 doses already", VOCAB)["stated_amount"] is False
    assert pp.dose_request("should I give 100 of fentanyl?", VOCAB)["stated_amount"] is True


def test_a_word_of_a_signed_use_counts_after_for():
    assert pp.dose_request("ketamine for a fracture", VOCAB)["uses"] == ["fracture"]
    assert pp.dose_request("ketamine for a fracture", VOCAB)["shape"] is True


def test_a_spoken_in_is_never_taken_as_a_route():
    """Owner, 2026-12-13: a spoken "I-N" transcribed as "in" makes Pocket ask for the route; it never
    assumes one. dose_request reports no route, and Pocket's own session asks "IM or IN?" for heard text."""
    from engine.bank import BANK_DIR as D
    procs = pp.load_procedures(D, BANK)
    for turn in ("fentanyl in for pain", "midazolam in seizure", "midazolam in for seizure"):
        assert pp.dose_request(turn, VOCAB)["routes"] == []
        s = pp.session(BANK, lambda r: None, procs)
        s.handle("eighty kilos")
        t = s.handle(turn, spoken=True)
        # inside a sentence "in" is no route (owner, 2026-12-21): the use's signed routes are asked, none assumed
        assert t.kind == "ask" and t.data.get("asks") == "route" and t.written_text != "IM or IN?", (turn, t.written_text)


# ── owner rulings, 2026-12-13 (second set) ─────────────────────────────────

def test_a_typed_capital_IN_is_the_route_and_a_lowercase_in_is_not():
    assert pp.dose_request("midazolam IN for seizure", VOCAB)["routes"] == ["IN"]
    assert pp.dose_request("midazolam in for seizure", VOCAB)["routes"] == []
    assert pp.dose_request("midazolam intranasal for seizure", VOCAB)["routes"] == ["IN"]
    assert pp.dose_request("midazolam i n for seizure", VOCAB)["routes"] == ["IN"]


def _uses(text):
    return pp.dose_request(text, VOCAB)["uses"]


def test_an_owners_use_word_right_after_the_drug_counts_without_for():
    assert _uses("versed seizing kid") == ["seizing"]
    assert _uses("ketamine fracture") == ["fracture"]
    assert _uses("ketamine IM fracture") == ["fracture"]
    assert _uses("ketamine broken bone") == ["broken bone"]
    assert _uses("ketamine acute injury") == ["acute injury"]
    assert pp.dose_request("ketamine fracture", VOCAB)["shape"] is True


def test_the_adjacency_rule_does_not_bring_back_after_or_injury():
    for turn in ("can I give ketamine in head injury?", "ketamine head injury", "TXA after 3 hours",
                 "should I give TXA after 3 hours?", "why ketamine over fentanyl?", "ketamine, he has a head injury"):
        assert _uses(turn) == [] and pp.dose_request(turn, VOCAB)["shape"] is False, turn


def test_burn_is_not_a_use_word():
    """Owner, 2026-12-13: "burn" is not added as a use word."""
    assert _uses("fentanyl burn") == []


def test_signed_uses_follow_the_signed_indications_not_the_bank_class():
    """Pocket answers "<drug> for <category>" by each entry's own signed indication (engine/indications.py:
    the class "never decides what an entry of the EMS set is for"). signed_uses gives the same entries."""
    def ids(cat):
        return {i for u in pp.signed_uses(cat, BANK, VOCAB) for i in u["entries"]}
    assert {"EMS-158", "EMS-159", "EMS-160", "EMS-165", "EMS-166", "EMS-167"} <= ids("seizure")  # adult and peds
    assert not {"EMS-152", "EMS-153", "EMS-154"} & ids("pain")      # midazolam: stimulant chest pain
    assert "midazolam" not in {u["drug"] for u in pp.signed_uses("pain", BANK, VOCAB)}


def test_signed_uses_are_what_pockets_session_serves_for_drug_for_category():
    from engine import indications
    for cat in ("seizure", "pain", "nausea", "anaphylaxis", "bleeding"):
        for u in pp.signed_uses(cat, BANK, VOCAB):
            for i in u["entries"]:
                e = next(x for x in BANK.entries if x["ems_id"] == i)
                assert indications.answers(e, cat.split()), (cat, i)


def test_a_turn_typed_all_in_capitals_has_no_IN_route():
    """Owner, 2026-12-13: in a turn typed all in capitals, "IN" is read as "in"."""
    assert pp.dose_request("MIDAZOLAM IN FOR SEIZURE", VOCAB)["routes"] == []
    assert pp.dose_request("KETAMINE IN HEAD INJURY", VOCAB)["shape"] is False
    assert pp.dose_request("MIDAZOLAM INTRANASAL FOR SEIZURE", VOCAB)["routes"] == ["IN"]


# ── pocket_words: the turn as Pocket reads it (EdgeCDSS hands it to Pocket's session) ──

def _session_says(text):
    from engine.bank import BANK_DIR as D
    s = pp.session(BANK, lambda r: None, pp.load_procedures(D, BANK))
    return s.handle(pp.pocket_words(text, VOCAB))


def test_pocket_words_keep_only_what_pocket_reads():
    assert pp.pocket_words("how much fentanyl for a 5 year old", VOCAB) == "fentanyl for five year"
    assert pp.pocket_words("ok so can you give me the fentanyl for his pain, IV, he's about eighty kilos",
                           VOCAB) == "give the fentanyl for pain iv eighty kilos"


def test_a_free_text_dose_request_reaches_pockets_read_back():
    t = _session_says("ok so can you give me the fentanyl for his pain, IV, he's about eighty kilos")
    assert t.kind == "readback" and t.written_text == "Fentanyl, Pain management, IV, eighty kilos. Confirm?"


def test_pocket_words_keep_a_lowercase_in_so_pocket_asks():
    """Pocket's session then asks "IM or IN?" (#93)."""
    assert pp.pocket_words("fentanyl in for pain eighty kilos", VOCAB) == "fentanyl in for pain eighty kilos"


def test_pocket_words_keep_a_stated_amount_for_pocket_to_judge():
    assert "one hundred" in pp.pocket_words("should I give 100 of fentanyl?", VOCAB)


def test_pocket_words_keep_controls_and_answers():
    for said in ("confirm", "cancel", "new patient", "eighty kilos", "i v"):
        assert pp.pocket_words(said, VOCAB) == said

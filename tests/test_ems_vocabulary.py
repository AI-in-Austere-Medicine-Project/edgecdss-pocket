"""The word list on the EMS list in use (owner, 2026-12-05, clean-up PR A: the EMS version of
test_vocabulary.py, which runs on the retired PFC list). The word list is made from the
signed list; nothing outside it is recognised, and no name is guessed.

The number, pound and "estimated" readings do not depend on the list; test_vocabulary.py
covers them.
"""
import hashlib
import json
import shutil

import pytest

from engine import indications, words
from engine.bank import BANK_DIR, load_bank
from engine.session import boot
from grammar.parser import parse
from grammar.vocabulary import MEDIC_NAMES, REMOVED, _reserved, build

BANK = load_bank(BANK_DIR)
VOCAB = build(BANK)


@pytest.mark.parametrize("drug", sorted(BANK.signed_drugs))
def test_every_signed_drug_can_be_named_and_reads_as_itself(drug):
    assert VOCAB.named(drug), drug
    p = parse(words.say_name(drug), VOCAB)
    assert not p.unknown and [d.generics for d in p.drugs] == [(drug,)], drug


@pytest.mark.parametrize("key", sorted(indications.TABLE), ids=lambda k: f"{k[0]}|{k[1][:30]}")
def test_every_way_to_ask_for_a_signed_indication_is_in_the_word_list(key):
    """Every phrase that asks for a signed indication parses with no unknown word, except
    "OB Seizures" ("ob" is not in the word list; held, test_indications.py)."""
    for asked in indications.TABLE[key]:
        unknown = parse(asked, VOCAB).unknown
        assert not unknown or key == ("magnesium sulfate", "OB Seizures"), (key, asked, unknown)


@pytest.mark.parametrize("phrase", ["zzz", "ketamine 1000000", "ketamine please", "ketamin",
                                    "fent", "mag sulphate"])
def test_a_word_outside_the_list_refuses_the_whole_phrase(phrase):
    """"fent" and the "sulphate" spellings were taken out (owner, 2026-12-05)."""
    p = parse(phrase, VOCAB)
    assert p.unknown and p.drugs == []


def test_the_names_taken_out_are_not_in_the_word_list():
    assert not (REMOVED | {"mag sulphate", "magnesium sulphate"}) & set(VOCAB.drug_terms)
    assert "fentanyl" in VOCAB.drug_terms and "mag sulfate" in VOCAB.drug_terms


def test_every_common_name_reads_as_its_signed_drug():
    for said, generic in MEDIC_NAMES.items():
        if generic in BANK.signed_drugs and said in VOCAB.drug_terms:
            p = parse(said, VOCAB)
            assert generic in p.drugs[0].generics, (said, generic)


def test_longest_name_wins():
    assert [d.generics for d in parse("calcium chloride", VOCAB).drugs] == [("calcium chloride",)]
    assert [d.generics for d in parse("tranexamic acid", VOCAB).drugs] == [("tranexamic acid",)]


def test_a_name_close_to_two_drugs_is_never_resolved_to_one():
    two = {t: g for t, g in VOCAB.drug_terms.items() if len(g) > 1}
    for term, generics in two.items():
        assert len(parse(term, VOCAB).drugs[0].generics) > 1, term


def test_no_drug_name_shadows_a_class_route_or_control_word():
    assert not set(VOCAB.drug_terms) & (set(VOCAB.class_terms) | _reserved() | VOCAB.label_words)


def test_a_bank_unit_with_no_words_refuses_the_bank(tmp_path):
    d = tmp_path / "bank"
    shutil.copytree(BANK_DIR, d)
    bank = json.loads((d / "bank.json").read_text())
    bank["entries"][0]["rule"]["units"] = "mcg/fortnight/min"
    (d / "bank.json").write_text(json.dumps(bank))
    man = json.loads((d / "manifest.json").read_text())
    man["sha256"]["bank.json"] = hashlib.sha256((d / "bank.json").read_bytes()).hexdigest()
    (d / "manifest.json").write_text(json.dumps(man))
    assert boot(d).announce.kind == "refused"

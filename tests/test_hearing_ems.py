"""Hearing the one drug list, the EMS set (owner decision, 2026-11-23): "rebuild the grammar
from the EMS list only." It replaces hearing both sets (2026-11-22).

The grammar is built from the EMS set alone: every signed EMS drug can be said, and no word
that only a retired PFC drug used is in it, so a retired name cannot pull a sound to itself.
"""
import json
import pathlib

from engine.bank import BANK_DIR, load_bank
from engine.session import boot
from grammar.vocabulary import MEDIC_NAMES, build

ROOT = pathlib.Path(__file__).resolve().parents[1]
GRAMMAR = json.loads((ROOT / "voice" / "hearing_list.json").read_text())
EMS = load_bank(BANK_DIR)
VOCAB = build(EMS)
# The names and aliases of the drugs only the retired PFC list signed (its bank.json, as
# it stood at tag pre-v2.0-archive): none is an EMS drug.
RETIRED_NAMES = ["3% nacl", "3% saline", "3% sodium chloride", "artesunate", "ativan", "calcium gluconate",
                 "cefazolin", "ceftriaxone", "diprivan", "ertapenem", "hypertonic saline", "keppra",
                 "levetiracetam", "lorazepam", "morphia", "morphine", "moxifloxacin", "phytomenadione",
                 "phytonadione", "propofol", "rocephin", "sodium chloride 3%", "succinylcholine", "succs",
                 "sux", "suxamethonium", "vitamin k", "vitamin k1"]


def test_the_vocabulary_is_the_ems_set():
    assert VOCAB.signed == EMS.signed_drugs | EMS.silent_drugs
    assert len(VOCAB.signed) == 32


def test_the_grammar_is_built_from_the_ems_set_and_every_signed_drug_can_be_said():
    assert (GRAMMAR["bank_version"], GRAMMAR["bank_hash"]) == (EMS.version, EMS.hash)
    assert GRAMMAR["signed_drugs_not_sayable"] == []
    # 484 with the rebuilt model (2026-12-01: 59 names heard as themselves lost their spellings);
    # 738 before, 1,041 with both sets, 748 before the nine spellings went
    assert len(GRAMMAR["words"]) == 559          # less "fent" and "sulphate" (owner, 2026-12-05); plus 82 owner's indication words (2026-12-06); less 46 with step 6a, plus 41 with round 4 (2026-12-12)


def test_no_word_only_a_retired_drug_used_is_in_the_grammar():
    only = {w for t in RETIRED_NAMES for w in t.lower().replace("-", " ").split()} - VOCAB.words(signed_only=True)
    assert {"artesunate", "keppra", "levetiracetam", "succinylcholine", "ertapenem"} <= only
    heard = {w for e in GRAMMAR["words"] for w in e.split()}
    assert not only & heard, sorted(only & heard)


def test_every_ems_common_name_names_its_drug():
    for said, generic in MEDIC_NAMES.items():
        assert generic in VOCAB.signed, said
        assert generic in VOCAB.drug_terms.get(said, ()), said
    assert VOCAB.drug_terms["benadryl"] == ("diphenhydramine",)
    assert VOCAB.drug_terms["zofran"] == ("ondansetron",)


def test_a_signed_but_silent_drug_is_heard_and_says_it_cannot_say_its_dose():
    assert boot().handle("bicarb").written == "Sodium bicarbonate is signed, but Pocket cannot say its dose yet."


def test_the_dry_run_covers_the_ems_set_and_hears_no_drug_as_another():
    """Before, with both sets' grammar, the same 258 EMS clips: 246 heard, 0 as another drug.
    246 with the EMS grammar; 242 once the nine rule-breaking spellings were removed (owner
    ruling, 2026-11-23): bicarb in all three voices and one diphenhydramine. The rebuilt models:
    252 of 258 (2026-12-01); 245 of 252 (2026-12-05, the sulphate names dropped); 243 of 249
    (2026-12-05, "fent" dropped)."""
    d = json.loads((ROOT / "results" / "dryrun_drugs.json").read_text())
    assert {r["drug"] for r in d["rows"]} == VOCAB.signed
    assert (d["names"], d["clips"]) == (83, 249)          # less the sulphates and fent (2026-12-05)
    assert d["heard"] >= 242 and d["heard_as_another_drug"] == 0


def test_an_indication_longer_than_a_drug_name_is_read_as_the_indication():
    """"calcium channel" (blocker overdose) is an indication; "calcium" is a drug name. The
    longer reading wins, so the indication can be asked for."""
    from grammar.parser import parse
    p = parse("calcium chloride for calcium channel blocker overdose", VOCAB)
    assert [d.generics for d in p.drugs] == [("calcium chloride",)] and p.classes == [VOCAB.class_terms["calcium channel"]]
    assert boot().handle("calcium chloride for calcium channel blocker overdose iv twenty kilos").kind == "readback"


def test_every_indication_term_can_be_said():
    """EMS classes carry punctuation ("TCA / phenobarbital overdose, crush",
    "post-intubation paralysis"); a term with punctuation could never be heard."""
    import re
    assert not [t for t in VOCAB.class_terms if re.search(r"[^a-z ]", t)]
    assert VOCAB.class_terms["phenobarbital overdose"] == "TCA / phenobarbital overdose, crush"
    assert VOCAB.class_terms["post intubation paralysis"] == "post-intubation paralysis"
    assert "crush" not in VOCAB.class_terms                  # one word: fentanyl's crush injury


def test_fent_and_the_sulphate_spellings_are_gone():
    """Owner, 2026-12-05: "fent: remove it from Pocket entirely, speech and hearing. Say
    fentanyl in full." and "drop the sulphate spellings ... from the spoken and teach lists"."""
    from engine.session import boot
    from grammar.vocabulary import build
    from engine.bank import BANK_DIR, load_bank
    vocab = build(load_bank(BANK_DIR))
    assert not {"fent", "mag sulphate", "magnesium sulphate"} & set(vocab.drug_terms)
    assert not {"fent", "sulphate"} & set(GRAMMAR["words"])
    assert vocab.signed_terms()["mag sulfate"] == ("magnesium sulfate",)
    assert boot().handle("fent for pain in eighty kilos", spoken=True).kind == "unrecognised"


def test_the_dry_run_drops_the_names_the_owner_took_out():
    """Owner, 2026-12-05: "fent: remove it from Pocket entirely, speech and hearing." The
    dry run read the bank's aliases directly and still tried "fent"."""
    from grammar.vocabulary import REMOVED
    from tools.dryrun_drugs import names
    assert not REMOVED & {r["name"] for r in names()}
    d = json.loads((ROOT / "results" / "dryrun_drugs.json").read_text())
    assert not REMOVED & {r["name"] for r in d["rows"]}

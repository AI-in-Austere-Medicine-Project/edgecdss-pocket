"""Changes that wait for the next signing of the EMS list (docs/NEXT_SIGNING.md).

"fent" (owner, 2026-12-05): "keep excluding it in code. Do not re-sign the list for an
alias. Add a note so it is removed from the bank the next time the list is signed for
another reason." While bank.json is the list signed on 2026-11-22, the alias stays and the
code leaves it out. Once bank.json changes (a new signing), the alias must be gone.
"""
import hashlib
import json
import pathlib

from engine.bank import BANK_DIR, load_bank
from grammar.vocabulary import REMOVED, build

ROOT = pathlib.Path(__file__).resolve().parents[1]
SIGNED_2026_11_22 = "0bf1938e0644269f228f484bc98bce4b5bd1cc10cf8fc0c1bd54c285225daa2a"
NOTE = (ROOT / "docs" / "NEXT_SIGNING.md").read_text()


def fentanyl_aliases() -> set:
    entries = json.loads((BANK_DIR / "bank.json").read_text())["entries"]
    return {a for e in entries if e["drug"] == "fentanyl" for a in e["aliases"]}


def test_fent_waits_for_the_next_signing_and_goes_with_it():
    signed_then = hashlib.sha256((BANK_DIR / "bank.json").read_bytes()).hexdigest() == SIGNED_2026_11_22
    if signed_then:
        assert "fent" in fentanyl_aliases() and "fent" in REMOVED
        assert 'Take "fent" out of fentanyl' in NOTE
    else:
        assert "fent" not in fentanyl_aliases(), (
            "bank.json was signed again: take \"fent\" out of fentanyl's aliases in the same "
            "signing (docs/NEXT_SIGNING.md item 1)")


def test_until_then_the_code_leaves_it_out():
    assert "fent" not in build(load_bank(BANK_DIR)).drug_terms

"""What "why" says (owner, 2026-12-05): "Say only the document and page, for example
"Agency formulary, page 32", then the signed cautions. No codes, dates, "page 1 of 1" or
table fragments. The log keeps the full source line."
"""
import re

import pytest

from engine.bank import BANK_DIR, load_bank
from engine.session import boot

BANK = load_bank(BANK_DIR)
SAID = re.compile(r"Medication Formulary, page [a-z]+(?:[ -][a-z]+)*\.")


def ask_why(*phrases):
    s = boot()
    for p in phrases:
        s.handle(p, spoken=True)
    return s, s.handle("why", spoken=True)


def test_why_says_the_document_and_page_then_the_cautions():
    s, why = ask_why("cyanokit", "eighty kilos")
    e = s._pending or s._last_entry
    assert why.kind == "why"
    assert why.say == "Medication Formulary, page thirty-two."
    assert why.after and all(a.startswith(("Caution:", "Contraindicated:", "No contraindications"))
                             for a in why.after)


def test_no_codes_dates_page_of_or_table_fragments_are_said():
    s, why = ask_why("ketamine for pain iv eighty kilos")
    assert re.fullmatch(SAID, why.say), why.say
    for bad in ("MD ", "updated", " of ", "|", "Quote", "Signed", "PDF", "(", "2026", "2025"):
        assert bad not in why.say, bad


def test_the_screen_and_the_log_keep_the_full_source_line():
    s, why = ask_why("cyanokit", "eighty kilos")
    e = s._pending or s._last_entry
    assert e["source"] in why.written_text
    assert "Quote:" in why.written_text and f"Signed by {e['signer']}, {e['date']}." in why.written_text


@pytest.mark.parametrize("entry", BANK.entries, ids=[e.get("ems_id") or e["drug"] for e in BANK.entries])
def test_every_signed_entry_s_why_is_document_and_page(entry):
    from engine.session import why_said
    assert re.fullmatch(SAID, why_said(entry)), why_said(entry)

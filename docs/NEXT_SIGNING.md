# The next time the list is signed

Changes to the signed EMS list (`bank/ems/bank.json`) that wait for the next time you sign it
for another reason. Each one alone was not worth a new signature. When the list is signed
again, make each change below in the same signing, then delete its item here.
`tests/test_next_signing.py` fails if `bank.json` changes while an item is still undone.

1. **Take "fent" out of fentanyl's aliases** (owner, 2026-12-05: "keep excluding it in code.
   Do not re-sign the list for an alias. Add a note so it is removed from the bank the next
   time the list is signed for another reason."). Until then Pocket leaves it out in code:
   `grammar/vocabulary.REMOVED` (speech and hearing) and the drug dry run. After the
   signing, empty `REMOVED` too.

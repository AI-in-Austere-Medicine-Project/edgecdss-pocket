"""The v2.0 README (owner's draft, 2026-12-06) against the clean-up list's section 2b.

Owner, 2026-12-11: the README PR comes first, from the owner's draft and section 2b. Every count
the README states is read here from the list itself, and none of the outdated lines 2b names
comes back.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
BANK = json.loads((ROOT / "bank/ems/bank.json").read_text())
MANIFEST = json.loads((ROOT / "bank/ems/manifest.json").read_text())
WORDS = json.loads((ROOT / "voice/hearing_list.json").read_text())["words"]


def _row(label):
    m = re.search(r"^\| " + re.escape(label) + r" \| (\d+)", README, re.M)
    assert m, label
    return int(m.group(1))


def test_the_counts_are_the_lists_own():
    entries = BANK["entries"]
    silent = BANK.get("signed_silent") or []
    one_by_one = sum(e["review"] == "individually read by owner" for e in entries)
    assert _row("Drugs") == MANIFEST["counts"]["drugs"] == 29
    assert _row("Entries Pocket can say") == len(entries) == 178
    assert _row("of these, signed individually, read entry by entry") == one_by_one == 65
    assert _row("of these, signed in bulk, against written rules") == len(entries) - one_by_one == 113
    assert _row("Signed but silent (not in the 178; Pocket cannot say them yet)") == len(silent) == 28


def test_the_manifest_counts_are_stated_as_the_manifests():
    c = MANIFEST["counts"]
    assert c["individually_read"] + c["bulk_signed"] == len(BANK["entries"]) + c["signed_silent"]
    assert (f"all {c['individually_read'] + c['bulk_signed']} signed entries" in README
            and f"{c['individually_read']} read individually" in README
            and f"{c['bulk_signed']} signed in bulk" in README)


def test_the_word_count_is_the_hearing_lists():
    """The hearing list's words, less Vosk's unknown-word token."""
    real = [w for w in WORDS if w != "[unk]"]
    assert _row("Words it can hear") == len(real) == 558
    assert f"Pocket's own {len(real)} words" in README


OUTDATED = [  # section 2b of the clean-up list
    "Shokz", "Runtime on the ZERO 3W is not yet measured", "Raspberry Pi OS",
    "Same tests", "exported from EdgeCDSS", "About forty words", "vosk_grammar.json",
    "voice/grammar.py", "voice.device", "rocuronium and succinylcholine", "## Build order",
    "Succinylcholine is contraindicated",
]


def test_no_outdated_line_from_section_2b_is_left():
    for text in OUTDATED:
        assert text not in README, text


def test_every_relative_link_resolves():
    for link in re.findall(r"\]\((?!https?:)([^)#]+)", README):
        assert (ROOT / link).exists(), link


LIMIT_CONDITIONS = ('- Pocket understands nine stated conditions, and any other condition word stops the '
                    'request ("Not recognised."). "A fib" is not yet heard.')


def test_the_known_limits_say_which_conditions_are_understood_and_that_a_fib_is_not_heard():
    """Owner, 2026-12-12, after step 6a (#86) and the round 4 model (#87): "A fib" was heard as
    "fib" in all three synthetic voices."""
    from grammar.vocabulary import CONDITION_PATTERNS
    assert len(CONDITION_PATTERNS) == 9
    limits = README.split("## Known limits", 1)[1].split("\n## ", 1)[0]
    assert LIMIT_CONDITIONS in limits

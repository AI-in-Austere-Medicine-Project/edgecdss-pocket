"""Layout batch 5 (owner, 2026-12-06, docs/LAYOUT_PROPOSAL.md item 17): live spellings apart
from their history. grammar/sounds_like.json keeps only what hearing and the model build read;
the 14 sections that record dropped spellings and their notes moved, unchanged, to
docs/history/sounds_like_dropped.json.

The proof: the two files together are the old file, byte for byte once joined, so nothing was
lost or changed; and every section Pocket reads is still in the live file.
"""
import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
LIVE = json.loads((ROOT / "grammar" / "sounds_like.json").read_text())
HISTORY = json.loads((ROOT / "docs" / "history" / "sounds_like_dropped.json").read_text())
# grammar/sounds_like.json on Pocket main be0415d, before the split.
BEFORE = "68449d7b2838af25ed06c3e3511407449160b3a406f0313399de702b65e2179f"
# voice.spoken.spellings() on be0415d: 1,008 spellings.
SPELLINGS_LOADED = "eb90383edf84c5df4df920b43c936524f546dfc2b0c07639426780c3e818ef2f"
READ = {"spellings", "no_spelling", "voices", "model", "model_am_sha256", "teach_added",
        "teach_refused", "teach_note", "owner_clips_added", "owner_clips_added_note"}


def test_the_live_file_keeps_exactly_what_is_read():
    assert set(LIVE) == READ


def test_the_history_holds_the_fourteen_dropped_sections():
    old = {k: v for k, v in HISTORY.items() if k != "about"}
    assert len(old) == 14 and not set(old) & READ
    assert all(k.endswith(("_dropped", "_note")) for k in old)


def test_together_they_are_the_old_file():
    joined = {**LIVE, **{k: v for k, v in HISTORY.items() if k != "about"}}
    blob = json.dumps(joined, indent=1, sort_keys=True) + "\n"
    assert hashlib.sha256(blob.encode()).hexdigest() == BEFORE


def test_hearing_reads_the_same_spellings():
    """{spelling: name} as hearing loads it (voice.spoken.spellings), the same before the split."""
    from voice import spoken
    blob = json.dumps(spoken.spellings(), sort_keys=True)
    assert hashlib.sha256(blob.encode()).hexdigest() == SPELLINGS_LOADED

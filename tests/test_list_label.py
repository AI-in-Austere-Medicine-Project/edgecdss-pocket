"""The EMS list carries the v2.0 label (owner, 2026-12-11, clean-up item 2.8).

The list changed on 2026-12-06 (#58, #64, #65, #69) under the label it had on 2026-11-22, and
Pocket logs the label at start-up, so two different lists logged one label. v2.0 carries its own.
The label is the only field that changes: no entry, dose or kit line.
"""
import json

from engine.bank import BANK_DIR, load_bank

LABEL = "2.0.0+2026-12-11.ems-signed"
ROOT = BANK_DIR.parents[1]


def test_the_list_carries_the_v2_label_everywhere():
    bank = json.loads((BANK_DIR / "bank.json").read_text())
    manifest = json.loads((BANK_DIR / "manifest.json").read_text())
    hearing = json.loads((ROOT / "voice" / "hearing_list.json").read_text())
    assert bank["bank_version"] == manifest["bank_version"] == hearing["bank_version"] == LABEL


def test_the_hearing_list_is_for_this_list():
    hearing = json.loads((ROOT / "voice" / "hearing_list.json").read_text())
    loaded = load_bank(BANK_DIR)
    assert (loaded.version, loaded.hash) == (LABEL, hearing["bank_hash"])

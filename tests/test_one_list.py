"""One drug list, the EMS set (owner decision, 2026-11-23): "Pocket carries one drug list,
the EMS set only. Load only the EMS set. Remove set switching ("E M S set", "P F C set")
and the other-set messages. Start-up line no longer names a set. Retire the PFC bank: keep
the file in the repo, unloaded and marked retired with the date. Do not delete signed work."

This replaces the set choice of 2026-11-22 (#32).
"""
import json
import pathlib
import shutil
import subprocess

import pytest

from engine.bank import BANK_DIR, RETIRED_FILE, BankRefused, load_bank
from engine.session import START_UP_LINE, boot
from grammar.vocabulary import CONTROLS
from voice import spoken

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_pocket_loads_the_ems_set_and_nothing_else():
    assert BANK_DIR == ROOT / "bank" / "ems"
    s = boot()
    assert s.bank.kit_id.startswith("ems-formulary") and len(s.bank.entries) == 178
    assert s.records[0]["set"] == "EMS set" and sorted(s.procedures) == ["failed airway", "rsi"]
    assert not (ROOT / "bank" / "bank.json").exists()          # nothing left where the PFC set was


def test_the_start_up_line_names_no_set():
    s = boot()
    assert s.announce.say == s.announce.written == START_UP_LINE == (
        "Pocket ready. Research prototype, not for patient care. Say drugs, procedures, or help.")
    assert s.records[0]["set"] == "EMS set"                    # the set is logged, not said


@pytest.mark.parametrize("said", ["e m s set", "p f c set", "ems set", "pfc set"])
def test_the_set_words_are_gone(said):
    assert "ems set" not in CONTROLS and "pfc set" not in CONTROLS
    s = boot()
    t = s.handle(spoken.normalise(said), spoken=True)
    assert t.kind == "unrecognised"


@pytest.mark.parametrize("name", ["artesunate", "keppra", "succinylcholine", "sux", "lorazepam"])
def test_a_drug_only_the_retired_set_signed_holds_and_names_no_other_set(name):
    """No other-set message. Typed, the name is one the EMS formulary lists without a signed
    dose, so it holds; spoken, it is not in the grammar (tests/test_hearing_ems.py)."""
    t = boot().handle(name)
    assert t.kind in ("hold", "unrecognised") and "set" not in t.say, t.say
    assert t.say in (f"No signed dose for {name}.", "Not recognised."), t.say


def test_a_list_marked_retired_is_refused(tmp_path):
    """A list with a retired marker is never loaded (the PFC list was retired so, 2026-11-23)."""
    d = tmp_path / "ems"
    shutil.copytree(BANK_DIR, d)
    (d / RETIRED_FILE).write_text(json.dumps({"date": "2026-11-23", "by": "owner"}))
    with pytest.raises(BankRefused, match="retired on 2026-11-23"):
        load_bank(d)
    assert boot(d).refused == "this bank was retired on 2026-11-23"
    load_bank(BANK_DIR)                                        # the list itself, unmarked, loads


def test_no_code_can_load_a_retired_bank():
    """v2.0 clean slate (owner, 2026-12-07): the retired PFC list and its fixtures are gone from
    main, kept at tag pre-v2.0-archive. No code can ask for a retired list any more."""
    code = subprocess.run(["git", "grep", "-l", "-e", "retired_ok", "-e", "PFC_RETIRED", "-e", "RETIRED_DIR",
                           "--", "*.py", "*.sh", ":!tests/test_one_list.py"],
                          cwd=ROOT, capture_output=True, text=True).stdout.split()
    assert code == []


def test_the_retired_list_and_its_fixtures_are_gone():
    """Recover them with: git checkout pre-v2.0-archive -- bank/retired/pfc tests/replay_corpus.json
    tests/fixtures/edgecdss_golden.json tools/gen_edgecdss_golden.py"""
    for gone in ("bank/retired", "tests/replay_corpus.json", "tests/fixtures/edgecdss_golden.json",
                 "tools/gen_edgecdss_golden.py"):
        assert not (ROOT / gone).exists(), gone


def test_the_device_and_power_up_load_the_ems_set():
    import argparse

    from voice import autostart, push_to_talk as device
    assert device._boot(argparse.Namespace(bank=None), None).bank.kit_id.startswith("ems-formulary")
    for gone in ("SETS", "SET_FILE", "saved_set", "save_set"):
        assert not hasattr(autostart, gone)
    with pytest.raises(SystemExit):
        device.main(["--set", "EMS", "--typed"])

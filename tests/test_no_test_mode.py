"""Pocket has no test mode (owner, 2026-12-05, clean-up PR B: "the unused test-list switch in
engine/bank.py" removed). No test list ships. Anything marked as a bench test list is still
refused, under any file name, and POCKET_TEST=1 no longer changes anything.
"""
import hashlib
import inspect
import json
import pathlib
import shutil

import pytest

from engine import bank as bank_module
from engine.bank import BANK_DIR, NOT_TESTING, BankRefused, load_bank
from engine.session import START_UP_LINE, boot

ROOT = pathlib.Path(__file__).resolve().parents[1]


def marked(tmp_path, where):
    """A scratch copy of the signed list with one test mark, its hash redone."""
    d = tmp_path / "bank"
    shutil.copytree(BANK_DIR, d)
    bank = json.loads((d / "bank.json").read_text())
    man = json.loads((d / "manifest.json").read_text())
    if where == "entry status":
        bank["entries"][0]["status"] = "test"
    elif where == "entry set":
        bank["entries"][0]["set"] = "EMS-TEST"
    elif where == "bank":
        bank["test"] = True
    elif where == "manifest":
        man["test"] = True
    elif where == "manifest set":
        man["set"] = "EMS-TEST"
    (d / "bank.json").write_text(json.dumps(bank))
    man["sha256"]["bank.json"] = hashlib.sha256((d / "bank.json").read_bytes()).hexdigest()
    (d / "manifest.json").write_text(json.dumps(man))
    return d


@pytest.mark.parametrize("where", ["entry status", "entry set", "bank", "manifest", "manifest set"])
@pytest.mark.parametrize("switch", [None, "1"])
def test_anything_marked_test_is_refused_with_or_without_the_old_switch(tmp_path, monkeypatch, where, switch):
    if switch:
        monkeypatch.setenv("POCKET_TEST", switch)
    else:
        monkeypatch.delenv("POCKET_TEST", raising=False)
    d = marked(tmp_path, where)
    with pytest.raises(BankRefused, match="test set"):
        load_bank(d)
    assert boot(d).announce.kind == "refused"


def test_the_refusal_says_pocket_loads_no_test_sets():
    assert NOT_TESTING == "this is a test set; Pocket does not load test sets"


def test_the_old_switch_changes_nothing(monkeypatch):
    monkeypatch.setenv("POCKET_TEST", "1")
    s = boot()
    assert s.announce.kind == "boot" and s.announce.say == START_UP_LINE
    assert "test" not in s.records[0] and "test" not in s.announce.data
    s.handle("fentanyl for pain iv eighty kilos adult")
    dose = s.handle("confirm")
    assert dose.kind == "dose" and "test" not in dose.data["record"]


def test_there_is_no_way_to_ask_for_a_test_list():
    assert list(inspect.signature(load_bank).parameters) == ["directory"]   # no way to load a retired list (v2.0, 2026-12-07)
    for gone in ("testing", "TEST_NAMES", "_test_entry_problem"):
        assert not hasattr(bank_module, gone), gone
    for path in [*ROOT.glob("engine/*.py"), *ROOT.glob("voice/*.py"), *ROOT.glob("grammar/*.py")]:
        assert "POCKET_TEST" not in path.read_text().replace("POCKET_TEST=1, 2026-11-13", ""), path

"""The portal's one interface (owner, 2026-12-05, code clean-up PR C): "one small module the
portal imports instead". The web page (pi-cloud-cdss /pocket and /pocket/teach) imports
`pocket_portal` and nothing else of Pocket, so Pocket can rename or move its own files
without breaking the page at its next pin. These tests pin what the module offers; changing
it means changing the portal in step (bump API_VERSION).

The teach page's drug names and Pocket's drug dry run come from one list here, so a name
the owner took out ("fent") is left out once, not once in each repo.
"""
import inspect
import json
import shutil

import pytest

import pocket_portal as pp
from engine.bank import BANK_DIR, RETIRED_FILE
from tools import dryrun_drugs, dryrun_words

BANK = pp.load_bank(BANK_DIR)
PROCS = pp.load_procedures(BANK_DIR, BANK)
VOCAB = pp.vocabulary(BANK)

API = {"API_VERSION", "BankRefused", "ProceduresRefused", "load_bank", "load_procedures", "menu", "choices",
       "session", "start_up_line", "vocabulary", "read", "drug_names", "words",
       "dry_run_misses", "grammar_file", "model_fingerprint", "hearing", "install_names", "help_text",
       "names_a_drug", "dose_request", "signed_uses", "pocket_words"}


def test_the_interface_is_exactly_what_the_portal_uses():
    assert set(pp.__all__) == API
    assert pp.API_VERSION == 4      # 3: help_text (2026-12-07); 4: names_a_drug, dose_request, signed_uses
    assert all(hasattr(pp, n) for n in API)


def test_the_signed_ems_list_loads_and_names_its_set():
    assert BANK.set == "EMS" and len(BANK.entries) == 178


def test_a_retired_list_is_refused(tmp_path):
    d = tmp_path / "ems"
    shutil.copytree(BANK_DIR, d)                               # a copy of the list, marked retired
    (d / RETIRED_FILE).write_text(json.dumps({"date": "2026-11-23", "by": "owner"}))
    with pytest.raises(pp.BankRefused):
        pp.load_bank(d)


def test_load_bank_takes_no_test_switch():
    assert list(inspect.signature(pp.load_bank).parameters) == ["directory"]


def test_a_session_answers_as_the_engine_does():
    log = []
    s = pp.session(BANK, log.append, PROCS)
    t = s.handle("fentanyl for pain iv twenty kilos")
    assert t.kind == "readback"
    assert t.written_text == "Fentanyl, Pain management, IV, child, twenty kilos. Confirm?"
    assert [r.get("event") for r in log] == ["boot"]
    assert pp.session(BANK, log.append, PROCS).handle("rsi eighty kilos").kind == "step"   # procedures loaded


def test_heard_text_asks_a_confused_pair_first():
    s = pp.session(BANK, lambda r: None, PROCS)
    assert s.handle("fentanyl for pain i n eighty kilos", spoken=True).written_text.startswith("IM or IN?")


def test_the_start_up_line_is_the_engines_own():
    assert pp.start_up_line(BANK, PROCS) == pp.session(BANK, lambda r: None, PROCS).announce.written_text
    assert pp.start_up_line(BANK, PROCS).startswith("Pocket ready.")


def test_read_is_what_the_parser_makes_of_heard_text():
    assert [d.generics for d in pp.read("versed", VOCAB).drugs] == [("midazolam",)]
    assert list(pp.read("i v", VOCAB).routes) == ["IV"]


def test_drug_names_leave_out_what_the_owner_took_out():
    names = pp.drug_names(BANK)
    assert "fent" not in {n["name"] for n in names}
    fentanyl = [n["name"] for n in names if n["drug"] == "fentanyl"]
    assert fentanyl[0] == "fentanyl"
    assert all(n["primary"] == next(m["name"] for m in names if m["drug"] == n["drug"]) for n in names)


def test_the_teach_page_and_the_dry_run_use_one_list():
    assert [{k: r[k] for k in ("drug", "name", "primary")} for r in dryrun_drugs.names()] == pp.drug_names(BANK)
    assert dryrun_words.words() == pp.words()


def test_words_are_routes_procedures_and_commands():
    kinds = {w["kind"] for w in pp.words()}
    assert kinds == {"route", "procedure", "command"}
    said = [w["word"] for w in pp.words()]
    assert "iv" in said and "i v" not in said and "rsi" in said and "new patient" in said


def test_dry_run_misses_are_the_committed_results():
    missed = pp.dry_run_misses(VOCAB)
    drugs = json.loads((pp.ROOT / "results" / "dryrun_drugs.json").read_text())["rows"]
    words = json.loads((pp.ROOT / "results" / "dryrun_words.json").read_text())["rows"]
    assert {r["word"] for r in words if not r.get("ok")} <= set(missed)
    assert set(missed) <= {r["name"] for r in drugs} | {r["word"] for r in words}
    assert all(why == "missed in Pocket's dry run" for why in missed.values())


def test_the_grammar_file_is_the_committed_one():
    g = json.loads(pp.grammar_file().read_text())
    assert g["bank_hash"] == BANK.hash and g["model_sha256"]


def test_every_function_says_what_it_gives():
    for name in pp.__all__:
        obj = getattr(pp, name)
        if inspect.isfunction(obj):
            assert (obj.__doc__ or "").strip(), name


# ── help as text (owner, 2026-12-07: the web page's Help tab) ─────────────────

def test_help_text_is_the_help_pocket_shows_and_says():
    """The page shows Pocket's own help, so it matches the spoken help: the written form is
    what Pocket shows for "help", the spoken form is what it says (routes as words, RSI
    letter by letter)."""
    turn = pp.session(BANK, lambda r: None, PROCS).handle("help")
    h = pp.help_text()
    assert h == {"written": turn.written_text, "spoken": turn.text}
    assert h["written"].startswith("Pocket gives signed drug doses and procedure steps by voice.")
    assert "fentanyl for pain, IV, eighty kilos" in h["written"]
    assert "fentanyl for pain, eye vee, eighty kilos" in h["spoken"] and "R S I, eighty kilos" in h["spoken"]


def test_help_text_is_the_same_in_every_state():
    s = pp.session(BANK, lambda r: None, PROCS)
    s.handle("fentanyl for pain iv eighty kilos")                 # a read-back waiting
    assert s.handle("help").written_text == pp.help_text()["written"]

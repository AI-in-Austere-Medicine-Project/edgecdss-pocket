"""The one module the web portal imports (owner, 2026-12-05, code clean-up PR C).

pi-cloud-cdss runs Pocket on the web (/pocket) and its teach page (/pocket/teach) from a
checkout pinned by commit. It imports this module and nothing else of Pocket, so Pocket's
own files can be renamed or moved without breaking the page at its next pin. What is here
is pinned by tests/test_pocket_portal.py; a change to it is a change to the portal too, so
bump API_VERSION and change the portal in the same step.

Nothing here decides a dose. It hands the portal the same engine, list, hearing and voice
the device uses.
"""
import json
import pathlib

from engine import bank as _bank
from engine import procedures as _procedures
from engine import session as _session
from engine import words as _words
from grammar import parser as _parser
from grammar import vocabulary as _vocabulary
from voice import hearing_list as _hearing_list
from voice import spoken as _spoken

__all__ = ["API_VERSION", "BankRefused", "ProceduresRefused", "load_bank", "load_procedures",
           "session", "start_up_line", "menu", "choices", "vocabulary", "read", "drug_names", "words",
           "dry_run_misses", "grammar_file", "model_fingerprint", "hearing", "install_names",
           "help_text"]

API_VERSION = 3          # 2: menu and choices, for taps (owner, 2026-12-06); 3: help_text (2026-12-07)
ROOT = pathlib.Path(__file__).resolve().parent

BankRefused = _bank.BankRefused
ProceduresRefused = _procedures.ProceduresRefused
MISSED = "missed in Pocket's dry run"


# ── the list and the engine ─────────────────────────────────────────────────

def load_bank(directory):
    """The signed list in `directory`, or BankRefused. A test list and a retired list are
    always refused. The result has .entries, .silent, .version, .hash and .set ("EMS")."""
    return _bank.load_bank(directory)


def load_procedures(directory, bank) -> dict:
    """The signed procedures shipped with the list (RSI, failed airway), or
    ProceduresRefused. A refused file means every procedure holds; doses are unaffected."""
    return _procedures.load_procedures(directory, bank)


def session(bank, log, procedures=None):
    """A fresh Pocket session on a loaded list: .handle(text, spoken=False) gives a Turn
    (.kind, .text spoken, .written_text shown); .parse(text) gives what was read. `log` is
    called with each record: the start-up record first ("event": "boot"), then each dose.
    spoken=True for heard text: a confused pair asks "X or Y?" first."""
    return _session.Session(bank, log=log, procedures=procedures or {})


def start_up_line(bank, procedures=None) -> str:
    """Pocket's start-up line as shown on screen, from a session never used and never
    logged."""
    return _session.Session(bank, log=lambda record: None,
                            procedures=procedures or {}).announce.written_text


def help_text() -> dict:
    """Pocket's help, the owner's text: {"written": as shown (route letters, "RSI"),
    "spoken": as said (routes as words, RSI letter by letter)}. The same in every state;
    the page's Help tab shows it, so it matches what Pocket says for "help"."""
    return {"written": _session.HELP_WRITTEN, "spoken": _session.HELP_SPOKEN}


# ── taps (owner, 2026-12-06, the v2.0 web page) ───────────────────────────────

def menu(bank, procedures=None) -> dict:
    """What the page offers before Pocket asks anything, from the list itself:
    {"drugs": [{"drug", "label", "say", "entries"}], "procedures": [{"label", "say"}]}.
    "say" is the words a tap sends; a tap is the same as typing them."""
    s = _session.Session(bank, log=lambda record: None, procedures=procedures or {})
    drugs = [{"drug": d, **s._drug_tap(d)} for d in sorted(bank.signed_drugs)]
    procs = [{"label": _words.sentence(p.title), "say": name} for name, p in (procedures or {}).items()]
    return {"drugs": drugs, "procedures": procs}


def choices(turn) -> dict:
    """What Pocket's turn asks for and the choices it offers, as taps:
    {"asks": "drug" | "use" | "one" | "route" | "patient" | "age" | "confirm" | "yes_no" |
    "step" | None, "choices": [{"label", "say", "entries"?}]}. Nothing is asked of a dose,
    a hold or a line that is not a question."""
    data = getattr(turn, "data", None) or {}
    return {"asks": data.get("asks"), "choices": [dict(c) for c in data.get("choices", ())]}


# ── words ───────────────────────────────────────────────────────────────────

def vocabulary(bank):
    """The word list built from a loaded list: what the parser and hearing know."""
    return _vocabulary.build(bank)


def read(text: str, vocab):
    """What Pocket reads in heard (or typed) text: the parser's result after the heard-text
    clean-up (.drugs with .generics, .routes, .classes, .procedures, .controls, .weight, .age)."""
    return _parser.parse(_spoken.normalise(text), vocab)


def drug_names(bank) -> list:
    """Every sayable name of every drug in the list, generic first, then its aliases, then
    the names medics use: [{"drug", "name", "primary"}]. Names the owner took out of Pocket
    ("fent") are left out here, once, for the teach page and the drug dry run alike."""
    groups = {}
    for e in list(bank.entries) + list(bank.silent):
        groups.setdefault(e["drug"], [e["drug"]])
        groups[e["drug"]] += [a for a in e.get("aliases") or []
                              if a not in groups[e["drug"]] and a not in _vocabulary.REMOVED]
    for said, generic in _vocabulary.MEDIC_NAMES.items():
        if generic in groups:
            groups[generic].append(said)
    out = []
    for drug, raw in sorted(groups.items()):
        said = [s for s in dict.fromkeys(_vocabulary._say_term(n) for n in raw) if s]
        out += [{"drug": drug, "name": name, "primary": said[0]} for name in said]
    return out


def words() -> list:
    """[{"word", "kind"}]: Pocket's routes ("i v" and "iv" once, as "iv"), procedures and
    commands, in Pocket's own order. kind is "route", "procedure" or "command"."""
    out, seen = [], set()

    def add(word, kind):
        if word not in seen:
            seen.add(word)
            out.append({"word": word, "kind": kind})
    for r in _vocabulary.ROUTES:
        add(r.replace(" ", "") if len(r) == 3 and r[1] == " " else r, "route")
    for p in ("rsi", *_vocabulary.PROCEDURE_TERMS):
        add(p, "procedure")
    for c in _vocabulary.CONTROLS:
        add(c, "command")
    return out


def dry_run_misses(vocab) -> dict:
    """{name or word: why} for what Pocket's committed synthetic dry runs did not hear every
    time (results/dryrun_drugs.json, results/dryrun_words.json). A drug name heard as the pair
    Pocket asks between counts as heard. Empty when the results are not there."""
    out = {}
    for name, key in (("dryrun_drugs.json", "drugs"), ("dryrun_words.json", "words")):
        try:
            rows = json.loads((ROOT / "results" / name).read_text())["rows"]
        except (OSError, ValueError, KeyError):
            continue
        for r in rows:
            if key == "drugs":
                pair = list(vocab.confusable.get(r["drug"], ()))
                ok = (r["heard_as"] == [r["drug"]] or (r.get("asks") and r["heard_as"] == r["asks"])
                      or (pair and r["heard_as"] == pair))
                if not ok:
                    out[r["name"]] = MISSED
            elif not r.get("ok"):
                out[r["word"]] = MISSED
    return out


# ── hearing and voice ───────────────────────────────────────────────────────

def grammar_file() -> pathlib.Path:
    """The committed Vosk grammar: its bank_hash names the list and its model_sha256 the
    model folder it was made for."""
    return ROOT / "voice" / "hearing_list.json"


def model_fingerprint(model_dir) -> str:
    """sha256 over every file of a Vosk model folder, as the grammar's model_sha256."""
    return _hearing_list.model_fingerprint(model_dir)


def hearing(model, grammar: dict, bank):
    """Pocket's two-decoder hearing on a loaded vosk.Model with the committed grammar:
    .start() gives an utterance; .feed(pcm16k) then .finish() gives (text, decoder)."""
    from voice.hear import Hearing
    return Hearing(model, grammar, vocabulary(bank))


def install_names(voice):
    """Make a loaded PiperVoice say drug names as the owner signed them (only a name's
    phonemes change; the text shown and logged keeps the written name). Returns the voice."""
    from voice import say_names
    return say_names.install(voice)

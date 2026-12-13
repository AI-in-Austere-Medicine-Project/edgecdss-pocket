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
import re

from engine import bank as _bank
from engine import indications as _indications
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
           "help_text", "names_a_drug", "dose_request", "signed_uses", "pocket_words"]

API_VERSION = 4          # 2: menu and choices, for taps (owner, 2026-12-06); 3: help_text (2026-12-07);
                         # 4: names_a_drug, dose_request, signed_uses, pocket_words, for EdgeCDSS v6's router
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


# ── EdgeCDSS v6's router (API 4) ────────────────────────────────────────────
# V6_PLAN.md section 2: "The drug names, the indication words and the dose-request shape all come
# from Pocket (pocket_portal), so there is one vocabulary, not two." A router turn is free text: words
# Pocket does not know are skipped here, where parse() would read nothing. Nothing here gives a dose
# or decides where a turn goes.

_CAPITAL_IN = re.compile(r"(?<![A-Za-z])IN(?![A-Za-z])")


def _free_tokens(text: str) -> list:
    """A free-text turn's tokens. A typed capital "IN" is the route, written "i n" as Pocket reads it
    (owner, 2026-12-13); a lowercase "in" stays "in" and is never a route here."""
    words = [w for w in re.findall(r"[A-Za-z]+", text) if w != "IN"]
    all_capitals = bool(words) and not any(c.islower() for c in text)    # "IN" there is "in" (2026-12-13)
    return _parser.tokens(_spoken.normalise(text if all_capitals else _CAPITAL_IN.sub("i n", text)))


def _known_tokens(text: str, vocab, keep_in: bool = False) -> list:
    """The turn's tokens Pocket's parser reads whole, the rest skipped: each word it cannot place is
    dropped and the rest read again (the parser reads a whole request or nothing). A number of something
    Pocket does not count ("3 hours", "2 doses") is not kept. keep_in: a lowercase "in" is kept, for
    Pocket's session to ask "IM or IN?"; left out, it is no route."""
    toks = _free_tokens(text)
    known = vocab.words()
    kept, i = [], 0
    while i < len(toks):
        if toks[i] in _vocabulary.NUMBERS:
            end = _parser._number_run(toks, i)
            if end < len(toks) and toks[end] not in known:
                i = end + 1
                continue
            kept += toks[i:end]
            i = end
            continue
        if toks[i] in known and (keep_in or toks[i] != "in"):
            kept.append(toks[i])
        i += 1
    for _ in range(len(kept) + 1):
        p = _parser.parse(" ".join(kept), vocab)
        if not p.unknown:
            return kept
        drop = set(p.unknown)
        kept = [t for t in kept if t not in drop]
    return []


def _read_known(text: str, vocab):
    """Pocket's parse of a free-text turn, the words it cannot place skipped."""
    return _parser.parse(" ".join(_known_tokens(text, vocab)), vocab)


def pocket_words(text: str, vocab) -> str:
    """A free-text turn as Pocket's session can read it: the words Pocket reads, in order, the rest left
    out ("how much fentanyl for a 5 year old" -> "fentanyl for five year"). A lowercase "in" stays, so
    Pocket asks "IM or IN?"; a stated amount stays, for Pocket to judge. EdgeCDSS hands this to the
    session; Pocket, not EdgeCDSS, decides the answer."""
    return " ".join(_known_tokens(text, vocab, keep_in=True))


def names_a_drug(text: str, vocab) -> list:
    """The drugs a free-text turn names, in order, each once: [{"term", "drug", "in_pocket", "asks"}].
    "drug" is the generic; a term that names more than one ("calcium") has drug None and "asks" the
    generics Pocket would ask between. "in_pocket": the drug has a signed entry. An indication that
    contains a drug's name ("calcium channel blocker overdose") is not a drug."""
    toks = _parser.tokens(_spoken.normalise(text))
    out, seen, i = [], set(), 0
    while i < len(toks):
        term, n = _parser._match(toks, i, vocab.drug_terms)
        cls, cn = _parser._match(toks, i, vocab.class_terms, 4)
        if cls and cn >= n:
            i += cn
            continue
        if term:
            generics = vocab.drug_terms[term]
            drug = generics[0] if len(generics) == 1 else None
            key = drug or term
            if key not in seen:
                seen.add(key)
                out.append({"term": term, "drug": drug, "in_pocket": any(g in vocab.signed for g in generics),
                            "asks": [] if drug else list(generics)})
            i += n
            continue
        i += 1
    return out


_NEXT_TO_DRUG = ((set(_vocabulary.ROUTES) - {"in"}) | {"i", "n"} | set(_vocabulary.PATIENT) | set(_vocabulary.NUMBERS)
                 | set(_vocabulary.WEIGHT_UNITS) | set(_vocabulary.AGE_UNITS) | {"a", "an", "the"})


def dose_request(text: str, vocab) -> dict:
    """What of Pocket's dose-request shape a free-text turn has (free text: "in" is not a route, and a
    number of something Pocket does not count, "3 hours", is not an amount): {"drugs", "uses", "routes",
    "weight_kg", "age_years", "child", "adult", "stated_amount", "shape"}. "shape" is true when the
    turn names a drug and at least one of a use (a category; a word of a signed use after "for"; or one
    of the owner's use words right after the drug), a route, a weight, an age or child/adult. A stated
    amount ("100 of fentanyl", "50 mcg") is reported, never read as a dose."""
    p = _read_known(text, vocab)
    drugs = [n["drug"] or n["term"] for n in names_a_drug(text, vocab)]
    uses = list(dict.fromkeys(p.classes))
    # A word of a signed use's label is a use only after "for" ("ketamine for a fracture"); alone it
    # is any word ("after", "injury" in "ketamine in head injury").
    toks = _free_tokens(text)
    for i, t in enumerate(toks):
        if t in p.labels:
            j = i - 1
            while j >= 0 and toks[j] in ("a", "an", "the", "his", "her", "their", "this", "that", "some"):
                j -= 1
            if j >= 0 and toks[j] == "for" and t not in uses:
                uses.append(t)
    # With no "for", one of the owner's words for a signed use counts when it comes right after the
    # drug name; a route, a weight, an age, child or adult, "a" or "the" may come between, but not "in"
    # and not a word Pocket does not know (owner, 2026-12-13: "ketamine fracture", not "ketamine in
    # head injury"). A word of a use's label that is not one of the owner's words ("after") never does.
    i = 0
    while i < len(toks):
        term, n = _parser._match(toks, i, vocab.drug_terms)
        if not term:
            i += 1
            continue
        k = i + n
        while k < len(toks) and toks[k] in _NEXT_TO_DRUG:
            k += 1
        phrase, _ = _parser._match_phrase(toks, k, vocab)
        if phrase and phrase not in uses:
            uses.append(phrase)
        i = max(k, i + n)
    routes = list(dict.fromkeys(p.routes))
    weight = p.weight.value if p.weight is not None and p.weight.unit == "kilos" else None
    age = p.age.value * (1 / 12 if p.age.unit == "months" else 1) if p.age is not None else None
    stated = bool(p.stated or p.stated_vial or p.bare_number)
    shape = bool(drugs) and bool(uses or routes or weight is not None or age is not None
                                 or p.child or p.adult)
    return {"drugs": drugs, "uses": uses, "routes": routes, "weight_kg": weight, "age_years": age,
            "child": p.child, "adult": p.adult, "stated_amount": stated, "shape": shape}


def signed_uses(category: str, bank, vocab) -> list:
    """The signed drugs for a category ("pain", "seizure"): names, uses and routes only, never a dose.
    [{"drug", "uses", "routes", "entries"}], one per drug, in the list's order. An entry counts when its
    own signed indication answers the category, as Pocket's session decides "<drug> for <category>"
    (engine/indications.py; the bank's class never decides it). An unknown category has none."""
    known = vocab.words()
    said = [t for t in _free_tokens(category) if t in known and t not in _vocabulary.FILLERS
            and t not in ("a", "an", "the")]
    if not said:
        return []
    out = {}
    for e in bank.entries:
        if e.get("signoff") is not True or not _indications.answers(e, said):
            continue
        row = out.setdefault(e["drug"], {"drug": e["drug"], "uses": [], "routes": [], "entries": []})
        if e["indication"] not in row["uses"]:
            row["uses"].append(e["indication"])
        for r in str(e.get("route") or "").split("/"):
            if r and r not in row["routes"]:
                row["routes"].append(r)
        row["entries"].append(e["ems_id"])
    return list(out.values())

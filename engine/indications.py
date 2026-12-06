"""What a drug can be asked for: its own signed entries' indications, and nothing else
(owner, 2026-12-02). The bank's `indication_class` is shared between drugs ("pain / fever"
holds ketamine's pain, midazolam's stimulant chest pain and ibuprofen's fever), so it never
decides what an entry of the EMS set is for.

grammar/indications.tsv says how each signed indication can be asked for. An entry answers a
request when one of its phrases is wholly said, and nothing is said that it does not print.
An entry with no line there (a retired or test bank, never served) keeps its class.

grammar/indication_words.tsv holds the owner's words for each signed use (signed Andrew
Azelton, 2026-12-06): "same" (the same use in other words) and "wider" (owner ruling:
accepted as this use). An owner's word is a phrase of its row's entries, and its words are
words those entries may be asked by. Plurals and common endings count as the same word
(stem). A word that collides with a drug name, a number, a route or a command is refused
(REFUSED). Two entries of one use that differ only by product, dose step or patient size
are told apart by one question (TELL).
"""
import pathlib
import re

TSV = pathlib.Path(__file__).resolve().parents[1] / "grammar" / "indications.tsv"
OWNER_TSV = TSV.with_name("indication_words.tsv")
WIDER_RULING = "owner ruling: accepted as this use"
# The same words written short in the formulary.
ABBREVIATIONS = {"od": "overdose", "hyperk": "hyperkalemia", "a-fib": "atrial fibrillation",
                 "svt": "supraventricular tachycardia", "supraventricular tachycardia": "svt",
                 "rapid sequence induction": "rsi"}


def stem(word: str) -> str:
    """One form of a word (owner, 2026-12-06: "Plurals and common endings count as the same
    word"): seizures/seizure, fractures/fracture, wheezing/wheezes/wheeze, reactions/reaction."""
    w = word
    if len(w) <= 3:
        return w
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith("ing") and len(w) > 5:
        w = w[:-3]
    elif w.endswith("ed") and len(w) > 4:
        w = w[:-2]
    elif w.endswith(("ches", "shes", "xes", "zes", "sses")):
        w = w[:-2]
    elif w.endswith("s") and not w.endswith(("ss", "us", "is")):
        w = w[:-1]
    if w.endswith("e") and len(w) > 3:
        w = w[:-1]
    return w


def same(text: str) -> list:
    """The words of `text`, one spelling and one form each: haemorrhage/hemorrhage,
    behavioural/behavioral, seizures/seizure."""
    text = text.lower().replace("r s i", "rsi").replace("behaviour", "behavior")
    return [stem(w.replace("aem", "em")) for w in re.findall(r"[a-z]+", text)]


def printed(indication: str) -> set:
    """Every word the entry prints, with its abbreviations written out."""
    low = indication.lower()
    more = [v for k, v in ABBREVIATIONS.items() if re.search(rf"(?<![a-z]){re.escape(k)}(?![a-z])", low)]
    return set(same(" ".join([low, *more])))


def load(path=TSV) -> dict:
    """{(drug, indication): (phrase, ...)}"""
    out = {}
    for line in pathlib.Path(path).read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            drug, indication, asked = line.split("\t")
            out[(drug, indication)] = tuple(a.strip() for a in asked.split(";"))
    return out


TABLE = load()


def _phrases(cell: str) -> tuple:
    return tuple(p.strip() for p in cell.split(";") if p.strip())


def load_owner(path=OWNER_TSV) -> dict:
    """{(drug, indication): {"same": (phrase, ...), "wider": (phrase, ...)}}, as signed."""
    out = {}
    for line in pathlib.Path(path).read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            drug, indication, same_, wider = (line.split("\t") + ["", ""])[:4]
            out[(drug, indication)] = {"same": _phrases(same_), "wider": _phrases(wider)}
    return out


OWNER = load_owner()
WIDER = {(d, i, p) for (d, i), cols in OWNER.items() for p in cols["wider"]}

# Two entries of one signed use that differ only by product, dose step or patient size: one
# question tells them apart (owner, 2026-12-06). ems_id -> (the choice said, answers accepted).
# Each choice is printed in the entry's own row (its quote or its label).
TELL = {
    "EMS-017": ("auto-injector", ("auto injector",)),   # atropine, organophosphate
    "EMS-019": ("vial", ("vial",)),
    "EMS-169": ("nasal spray", ("nasal spray", "spray")),             # naloxone, opiate overdose
    "EMS-170": ("vial", ("vial",)),
    # diltiazem: not "first", which the hearing model's spellings read as "versed" (midazolam)
    "EMS-053": ("initial dose", ("initial dose", "initial")),
    "EMS-054": ("second dose", ("second dose", "second")),
    "EMS-127": ("small patient", ("small patient", "small")),         # ketamine, delirium
    "EMS-128": ("large patient", ("large patient", "large")),
    "EMS-197": ("auto-injector", ("auto injector",)),   # pralidoxime
    "EMS-198": ("vial", ("vial",)),
}


def _contains(toks: list, term: str) -> bool:
    t = term.split()
    return any(toks[i:i + len(t)] == t for i in range(len(toks) - len(t) + 1))


def collides(phrase: str):
    """Why `phrase` cannot be an indication word, or None: it holds a drug name (or a word the
    hearing model's spellings turn into one: "first" is heard for "versed"), a number, a route
    or a command, which the parser would read as that instead."""
    from engine.bank import BANK_DIR, load_bank
    from grammar.vocabulary import CONTROLS, NUMBERS, ROUTES, build
    global _DRUG_TERMS
    if _DRUG_TERMS is None:
        _DRUG_TERMS = sorted(build(load_bank(BANK_DIR), owner_words=False).drug_terms)
    toks = phrase.lower().replace("-", " ").split()
    for kind, terms in (("a drug name", _DRUG_TERMS), ("a number", NUMBERS), ("a route", sorted(ROUTES)),
                        ("a command", sorted(CONTROLS))):
        hit = next((x for x in terms if _contains(toks, x)), None)
        if hit:
            return f"{kind}: {hit}"
    from voice.spoken import spellings
    heard = next((s for s in sorted(spellings()) if _contains(toks, s)), None)
    if heard:
        return f"a drug name: {spellings()[heard]} (its spelling {heard!r})"
    return None


_DRUG_TERMS = None
_ACCEPTED = None


def accepted() -> dict:
    """{(drug, indication): (phrase, ...)}: the owner's words less the refused ones."""
    global _ACCEPTED
    if _ACCEPTED is None:
        _ACCEPTED = {k: tuple(p for p in cols["same"] + cols["wider"] if collides(p) is None)
                     for k, cols in OWNER.items()}
    return _ACCEPTED


def __getattr__(name):
    if name == "REFUSED":       # {(drug, indication, phrase): why}, worked out once
        return {(d, i, p): collides(p) for (d, i), cols in OWNER.items()
                for p in cols["same"] + cols["wider"] if collides(p)}
    raise AttributeError(name)


def ruled(entry: dict) -> bool:
    """An entry of the served set: only its own indication counts."""
    return entry.get("set") == "EMS"


def _group(entry: dict, bank_entries=None) -> list:
    """The entries told apart from this one by one question (itself alone if none)."""
    if entry.get("ems_id") not in TELL:
        return [entry]
    return [e for e in (bank_entries or _BANK_ENTRIES.get(entry["drug"], [entry]))
            if e.get("ems_id") in TELL and e["drug"] == entry["drug"]] or [entry]


_BANK_ENTRIES = {}


def know(entries) -> None:
    """The told-apart entries of the served list, so each knows its group. Other entries (and
    any other list) are not recorded."""
    for e in entries:
        if e.get("ems_id") in TELL:
            group = _BANK_ENTRIES.setdefault(e["drug"], [])
            group[:] = [x for x in group if x["ems_id"] != e["ems_id"]] + [e]


def _key_of(e):
    return (e["drug"], e["indication"])


def asked_by(entry: dict) -> tuple:
    """Every phrase that asks for this entry: the printed ones and the owner's accepted ones,
    for it and the entries it is told apart from."""
    out = []
    for e in _group(entry):
        out += list(TABLE.get(_key_of(e), ())) + list(accepted().get(_key_of(e), ()))
        # The answer that tells it apart names this use too: "naloxone, nasal spray" (2026-12-06,
        # a tap answering "Which one" before any use was said).
        out += list(TELL.get(e.get("ems_id"), ("", ()))[1])
    return tuple(dict.fromkeys(out))


def allowed(entry: dict) -> set:
    """The words this entry may be asked by: what it prints, the owner's words, and for a
    told-apart entry its group's and the answers that tell them apart."""
    out = set()
    for e in _group(entry):
        out |= printed(e["indication"])
        for p in accepted().get(_key_of(e), ()):
            out |= set(same(p))
        if e.get("ems_id") in TELL:
            for a in TELL[e["ems_id"]][1]:
                out |= set(same(a))
    return out


def answers(entry: dict, said: list) -> bool:
    """Is this EMS entry signed for what was said? Not in the table: for nothing."""
    if _key_of(entry) not in TABLE:
        return False
    words = set(same(" ".join(said)))
    return bool(words) and words <= allowed(entry) and any(set(same(a)) <= words for a in asked_by(entry))


def told(fit: list, said: list) -> list:
    """Of entries told apart by one question, those whose answer was said."""
    words = set(same(" ".join(said)))
    return [e for e in fit if any(set(same(a)) <= words for a in TELL[e["ems_id"]][1])]


def phrase_terms() -> set:
    """Every accepted owner's word and every told-apart answer, as said (lower case)."""
    out = {p.lower() for ps in accepted().values() for p in ps}
    out |= {a for _, answers_ in TELL.values() for a in answers_}
    return out

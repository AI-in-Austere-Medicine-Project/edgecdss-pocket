"""What a drug can be asked for: its own signed entries' indications, and nothing else
(owner, 2026-12-02). The bank's `indication_class` is shared between drugs ("pain / fever"
holds ketamine's pain, midazolam's stimulant chest pain and ibuprofen's fever), so it never
decides what an entry of the EMS set is for.

grammar/indications.tsv says how each signed indication can be asked for. An entry answers a
request when one of its phrases is wholly said, and nothing is said that it does not print.
An entry with no line there (a retired or test bank, never served) keeps its class.
"""
import pathlib
import re

TSV = pathlib.Path(__file__).resolve().parents[1] / "grammar" / "indications.tsv"
# The same words written short in the formulary.
ABBREVIATIONS = {"od": "overdose", "hyperk": "hyperkalemia", "a-fib": "atrial fibrillation",
                 "svt": "supraventricular tachycardia", "supraventricular tachycardia": "svt",
                 "rapid sequence induction": "rsi"}


def same(text: str) -> list:
    """The words of `text`, one spelling each: haemorrhage/hemorrhage, behavioural/behavioral."""
    text = text.lower().replace("r s i", "rsi").replace("behaviour", "behavior")
    return [w.replace("aem", "em") for w in re.findall(r"[a-z]+", text)]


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


def ruled(entry: dict) -> bool:
    """An entry of the served set: only its own indication counts."""
    return entry.get("set") == "EMS"


def answers(entry: dict, said: list) -> bool:
    """Is this EMS entry signed for what was said? Not in the table: for nothing."""
    words = set(same(" ".join(said)))
    return bool(words) and words <= printed(entry["indication"]) and any(
        set(same(a)) <= words for a in TABLE.get((entry["drug"], entry["indication"]), ()))

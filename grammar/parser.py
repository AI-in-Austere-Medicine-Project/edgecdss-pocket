"""Typed phrase -> slots, over the generated word list. Stands in for Vosk: a word
outside the list refuses the whole phrase, and nothing is corrected or guessed.

A dose or vial amount that is spoken stays words (B1): this module computes no number
from it and nothing downstream can. Weight and age are the only spoken numbers read.
"""
import dataclasses
import re
from typing import Optional

from engine.words import number_words
from grammar.vocabulary import (AGE_UNITS, CHILD_OR_USE, CONDITIONS, CONTROL_WORDS, CONTROLS, DOSE_UNITS, FILLERS, NUMBERS, PATIENT, CHILD_WORDS, PROCEDURE_TERMS,
                                ROUTE_WORDS, ROUTES, VOLUME_UNITS, WEIGHT_UNITS, Vocabulary)

_ONES = {w: i for i, w in enumerate("zero one two three four five six seven eight nine".split())}
_TEENS = {w: i + 10 for i, w in enumerate(
    "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
_TENS = {w: (i + 2) * 10 for i, w in enumerate(
    "twenty thirty forty fifty sixty seventy eighty ninety".split())}
_NUMBER_TOKENS = set(NUMBERS)
KG_PER_POUND = 0.453592


@dataclasses.dataclass
class Weight:
    value: float
    unit: str
    estimated: bool = False

    @property
    def kg(self) -> float:
        # EdgeCDSS: round(pounds * 0.453592, 1)
        return self.value if self.unit == "kilos" else round(self.value * KG_PER_POUND, 1)


@dataclasses.dataclass
class Age:
    value: float
    unit: str

    @property
    def years(self) -> float:
        return self.value * AGE_UNITS[self.unit]


@dataclasses.dataclass
class DrugMatch:
    term: str
    generics: tuple


@dataclasses.dataclass
class Parsed:
    controls: list = dataclasses.field(default_factory=list)
    drugs: list = dataclasses.field(default_factory=list)
    classes: list = dataclasses.field(default_factory=list)
    labels: list = dataclasses.field(default_factory=list)
    # The indication as it was said, in order ("chest", "pain"): engine/indications.py.
    indication: list = dataclasses.field(default_factory=list, compare=False)
    # Each condition as said, and whether "for" came before it ("aspirin for asthma").
    condition_terms: list = dataclasses.field(default_factory=list, compare=False)
    routes: list = dataclasses.field(default_factory=list)
    # The words each route was said by ("i m", "intramuscular"): what was heard, not what
    # was asked for, so two phrases asking the same thing still compare equal.
    route_terms: list = dataclasses.field(default_factory=list, compare=False)
    weight: Optional[Weight] = None
    age: Optional[Age] = None
    child: bool = False
    adult: bool = False
    stated: list = dataclasses.field(default_factory=list)  # words, never numbers
    stated_vial: list = dataclasses.field(default_factory=list)  # words, never numbers
    conditions: list = dataclasses.field(default_factory=list)
    bare_number: bool = False
    bad_number: bool = False
    procedures: list = dataclasses.field(default_factory=list)   # "failed airway"
    unknown: list = dataclasses.field(default_factory=list)

    def has_slots(self) -> bool:
        return bool(self.drugs or self.classes or self.labels or self.routes or self.weight
                    or self.age or self.child or self.adult or self.stated or self.stated_vial or self.conditions
                    or self.bare_number or self.bad_number or self.procedures or self.indication)


def _under_100(toks: list):
    if not toks:
        return None, toks
    t = toks[0]
    if t in _TENS:
        if len(toks) > 1 and toks[1] in _ONES and toks[1] != "zero":
            return _TENS[t] + _ONES[toks[1]], toks[2:]
        return _TENS[t], toks[1:]
    if t in _TEENS:
        return _TEENS[t], toks[1:]
    if t in _ONES:
        return _ONES[t], toks[1:]
    return None, toks


def _under_1000(toks: list):
    if len(toks) >= 2 and toks[1] == "hundred" and toks[0] in _ONES and toks[0] != "zero":
        value, rest = _ONES[toks[0]] * 100, toks[2:]
        if rest[:1] == ["and"]:
            rest = rest[1:]
            sub, after = _under_100(rest)
            if sub is None:
                return None, toks
            return value + sub, after
        sub, after = _under_100(rest)
        return (value + sub, after) if sub else (value, rest)
    return _under_100(toks)


def parse_number(toks: list) -> Optional[float]:
    """The value of number words, or None when they do not read as one number."""
    if "point" in toks:
        i = toks.index("point")
        whole, frac = toks[:i], toks[i + 1:]
        if not frac or any(t not in _ONES for t in frac):
            return None
    else:
        whole, frac = toks, []
    value, rest = _under_1000(whole)
    if value is None:
        return None
    if rest[:1] == ["thousand"]:
        value *= 1000
        rest = rest[1:]
        if rest[:1] == ["and"]:
            rest = rest[1:]
        if rest:
            sub, rest = _under_1000(rest)
            if sub is None:
                return None
            value += sub
    if rest:
        return None
    if frac:
        return float(f"{value}." + "".join(str(_ONES[t]) for t in frac))
    return value


def _number_run(toks: list, i: int) -> int:
    """Index past the run of number words at i. "and" only joins two number words."""
    j = i
    while j < len(toks):
        if toks[j] in _NUMBER_TOKENS:
            j += 1
        elif toks[j] == "and" and j > i and j + 1 < len(toks) and toks[j + 1] in _NUMBER_TOKENS:
            j += 2
        else:
            break
    return j


def _match(toks: list, i: int, table, longest: int = 5):
    for n in range(min(longest, len(toks) - i), 0, -1):
        term = " ".join(toks[i:i + n])
        if term in table:
            return term, n
    return None, 0


def _stem(word: str) -> str:
    from engine.indications import stem
    return stem(word)


def _match_phrase(toks: list, i: int, vocab, longest: int = 6):
    """The longest owner's word starting at toks[i], matched by stems, or (None, 0)."""
    if not vocab.phrases:
        return None, 0
    for n in range(min(longest, len(toks) - i), 0, -1):
        key = " ".join(_stem(t) for t in toks[i:i + n])
        if key in vocab.phrases:
            return vocab.phrases[key], n
    return None, 0


_DIGITS = re.compile(r"\d+(?:\.\d+)?")
_GLUED_UNIT = re.compile(r"(\d)([a-z])")


def _digits_as_words(m) -> str:
    try:
        return f" {number_words(m.group(0))} "
    except ValueError:          # a million or more: left as digits, so not recognised
        return f" {m.group(0)} "


# Two typed figures with only a space, punctuation or a hyphen between them ("30 4", "30, 4", "30-4"); a
# decimal point inside a figure ("0.5") is not a gap.
_FIGURE_GAP = re.compile(r"(\d)(?:\s+|\.\s+|[,;:?!\-\u2013\u2014][\s,;:?!\-\u2013\u2014]*)(?=\d)")
FIGURE_BREAK = "the"     # a filler: it stops a number run and the parser skips it


# An age as typed (owner, 2026-12-21, wrong dose): "6 year old", "6-year-old", "18 month old" drop "old"; "6 yo",
# "6yo", "6 y/o", "6 yrs" are years. Only after a figure or a number word, so "old" and "yo" mean nothing alone.
_NUM = r"(\d|\b(?:" + "|".join(sorted(NUMBERS, key=len, reverse=True)) + r"))"
_AGE_OLD = re.compile(r"\b(years?|months?|weeks?|days?)[\s-]+old\b|\b(years?)\s+of\s+age\b")
_AGE_YEARS = re.compile(_NUM + r"[\s-]*(?:y/o|y\.o\.?|yo|yrs?)(?![\w/])")
# owner, 2026-12-21: "18 mo", "2 wk", "age 6", "aged 6"
_AGE_MONTHS = re.compile(_NUM + r"[\s-]*(?:mos?)(?![\w/])")
_AGE_WEEKS = re.compile(_NUM + r"[\s-]*(?:wks?)(?![\w/])")
_AGED = re.compile(r"\bage[ds]?\s+(\d+(?:\.\d+)?|" + "|".join(sorted(NUMBERS, key=len, reverse=True)) + r")\b"
                   r"(?!\s*(?:years?|months?|weeks?|days?|yrs?|mos?|wks?|y/o|yo)\b)")


_AGE_BEFORE_UNIT = re.compile(r"\bage[ds]?\s+(?=\S+\s*(?:years?|months?|weeks?|days?|yrs?|mos?|wks?|y/o|yo)\b)")


def _age_forms(text: str) -> str:
    text = _AGE_BEFORE_UNIT.sub("", text)        # "age 6 years", "aged 18 months"
    text = _AGE_OLD.sub(lambda m: m.group(1) or m.group(2), text)
    text = _AGE_WEEKS.sub(r"\1 weeks", _AGE_MONTHS.sub(r"\1 months", _AGE_YEARS.sub(r"\1 years", text)))
    return _AGE_OLD.sub(lambda m: m.group(1) or m.group(2), _AGED.sub(r"\1 years", text))


def tokens(text: str) -> list:
    """Typed digits are read as their words ("80kg" is "eighty kg"; owner, 2026-11-21), so
    a typed phrase goes the way the same phrase said would. Vosk only ever gives words.
    Separate typed figures are never joined into one number (owner, 2026-12-13): "30 4 year" is
    thirty, then four years, never thirty-four years."""
    text = _age_forms(text.lower())
    text = _GLUED_UNIT.sub(r"\1 \2", text)
    text = _FIGURE_GAP.sub(rf"\1 {FIGURE_BREAK} ", text)
    text = _DIGITS.sub(_digits_as_words, text)
    return re.sub(r"[,.;:?!]", " ", text).replace("-", " ").split()


def _names_a_drug(toks: list, vocab) -> bool:
    return any(_match(toks, k, vocab.drug_terms)[0] for k in range(len(toks)))


def parse(text: str, vocab: Vocabulary) -> Parsed:
    p, toks, i = Parsed(), tokens(text), 0
    estimated = False
    while i < len(toks):
        t = toks[i]
        term, n = _match(toks, i, CONTROLS, CONTROL_WORDS)
        if term:
            p.controls.append(term)
            i += n
            continue
        term, n = _match(toks, i, PROCEDURE_TERMS, 3)
        if term:
            p.procedures.append(PROCEDURE_TERMS[term])
            i += n
            continue
        if t in _NUMBER_TOKENS:
            i = _read_number(toks, i, p)
            continue
        if t in WEIGHT_UNITS or t in AGE_UNITS or t in DOSE_UNITS or t in VOLUME_UNITS:
            p.bare_number = True       # a unit with no number
            i += 1
            continue
        if t in CHILD_OR_USE:
            p.child = True              # a newborn: a child, and the words of its use (owner, 2026-12-21)
            if not _names_a_drug(toks, vocab):
                i += 1                  # no drug: the child word alone
                continue
        if t in PATIENT:
            p.child = p.child or t in CHILD_WORDS
            p.adult = p.adult or t == "adult"
            estimated = estimated or t == "estimated"
            i += 1
            continue
        phrase, pn = _match_phrase(toks, i, vocab)
        term, n = _match(toks, i, CONDITIONS, 3)
        if phrase and pn > max(n, _match(toks, i, vocab.drug_terms)[1], _match(toks, i, vocab.class_terms, 4)[1]):
            p.labels += phrase.split()
            p.indication.append(phrase)          # an owner's word for a signed use (2026-12-06)
            i += pn
            continue
        if term:
            p.conditions.append(CONDITIONS[term])
            j = i - 1
            # "for" before it, over fillers and the words of the use ("for constant crush injury")
            while j >= 0 and (toks[j] in FILLERS or toks[j] in vocab.label_words) and toks[j] != "for":
                j -= 1
            p.condition_terms.append((term, j >= 0 and toks[j] == "for"))
            i += n
            continue
        term, n = _match(toks, i, vocab.drug_terms)
        cls, cn = _match(toks, i, vocab.class_terms, 4)
        if cls and cn > n:        # "calcium channel" (an indication) over "calcium" (a drug name)
            p.classes.append(vocab.class_terms[cls])
            p.indication.append(cls)
            i += cn
            continue
        if term:
            p.drugs.append(DrugMatch(term, vocab.drug_terms[term]))
            i += n
            continue
        term, n = _match(toks, i, ROUTES, ROUTE_WORDS)
        if term:
            p.routes.append(ROUTES[term])
            p.route_terms.append(term)
            i += n
            continue
        term, n = _match(toks, i, vocab.class_terms, 4)
        if term:
            p.classes.append(vocab.class_terms[term])
            p.indication.append(term)
            i += n
            continue
        if t in vocab.label_words or (len(t) > 3 and _stem(t) in vocab.label_stems):
            p.labels.append(t)
            p.indication.append(t)
        elif t not in FILLERS:
            p.unknown.append(t)
        i += 1
    if p.unknown:
        return Parsed(unknown=p.unknown)
    if p.weight is not None:
        p.weight.estimated = estimated
    return p


def _read_number(toks: list, i: int, p: Parsed) -> int:
    end = _number_run(toks, i)
    words, unit = toks[i:end], toks[end] if end < len(toks) else None
    value = parse_number(words)
    if unit in DOSE_UNITS:
        said = " ".join(words + [unit])
        return _read_strength(toks, end + 1, p, said, i)
    if unit in VOLUME_UNITS:
        p.stated_vial.append(" ".join(words + [unit]))
        return end + 1
    if unit in WEIGHT_UNITS:
        if value is None or value <= 0:
            p.bad_number = True
        else:
            p.weight = Weight(value, WEIGHT_UNITS[unit])
        return end + 1
    if unit in AGE_UNITS:
        if value is None:
            p.bad_number = True
        else:
            p.age = Age(value, unit if unit.endswith("s") else unit + "s")
        return end + 1
    if value is None:
        p.bad_number = True
    else:
        p.bare_number = True
    return end


def _read_strength(toks: list, j: int, p: Parsed, said: str, _start: int) -> int:
    """After a stated amount: "per mil" or "in ten mils" makes it a claim about a vial."""
    if j < len(toks) and toks[j] in ("per", "in"):
        k = _number_run(toks, j + 1)
        if k < len(toks) and toks[k] in VOLUME_UNITS:
            p.stated_vial.append(" ".join([said, *toks[j:k + 1]]))
            return k + 1
    p.stated.append(said)
    return j

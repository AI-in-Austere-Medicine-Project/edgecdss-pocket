"""What Pocket says besides the dose: the spoken form of a signed line, the administration
time, the PL/OLMC rule, the drip rate, the cautions, and "why" (moved from engine/session.py,
layout batch 6, 2026-12-06; engine.session still exports every name)."""
import re

from engine import words
from grammar.vocabulary import names_condition

NO_CONTRAINDICATIONS = "No contraindications listed."
# A stated volume ("10 mL", "0.1 mL/kg", "100 cc"); "1 mg/mL" is a concentration, kept.
_VOLUME = re.compile(r"(?i)(?<![a-z/])(ml|cc)(?![a-z])")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def spoken_line(text: str, volume: bool):
    """The spoken form of a signed line: whole when a volume was computed; otherwise
    without what states a volume (owner rulings 2026-11-08). A sentence that states one
    is dropped, unless the volume comes after an em dash: then the sentence is cut there.
    Concentrations stay. None when nothing is left. The signed text is never changed."""
    if volume or not _VOLUME.search(text):
        return text
    kept = []
    for sentence in _SENTENCE.split(text):
        head = []
        for part in sentence.split(" — "):
            if _VOLUME.search(part):
                break
            head.append(part)
        if head:
            cut = " — ".join(head)
            kept.append(cut if cut[-1] in ".!?\"" else cut + ".")
    return " ".join(kept) or None


# The administration time, said with the dose (owner, 2026-11-22). "Slow push" is not one.
_ADMIN_TIME = re.compile(r"(?i)\bover\s+(\d+(?:\.\d+)?)(?:\s*[-–]\s*(\d+(?:\.\d+)?))?\s*"
                         r"(min(?:ute)?s?|sec(?:ond)?s?|h(?:ou)?rs?|hr)\b")
_TIME_UNITS = {"m": ("minute", "minutes"), "s": ("second", "seconds"), "h": ("hour", "hours")}


def admin_time(e: dict):
    """"Over ten minutes." from the first served caution that states a time ("or" between
    alternatives in it); for an EMS entry, else from its printed row's route cell. None
    when no time is stated."""
    texts = list(e.get("serve_cautions") or [])
    if e.get("set") == "EMS" and e.get("quote"):
        texts.append(e["quote"].split(" | ")[-1])
    for text in texts:
        said = []
        for m in _ADMIN_TIME.finditer(text):
            lo, hi, unit = m.group(1), m.group(2), _TIME_UNITS[m.group(3)[0].lower()]
            how = (f"{words.num(float(lo))} to {words.num(float(hi))} {unit[1]}" if hi
                   else f"{words.num(float(lo))} {unit[0] if float(lo) == 1 else unit[1]}")
            if how not in said:
                said.append(how)
        if said:
            return words.sentence(" or ".join(f"over {h}" for h in said)) + "."
    return None


# Signed as an infusion (owner, 2026-12-06): the printed route says "infusion" or the entry
# states an administration time. Its volume is given above 60 mL (the signed cap still
# holds); where the printed route says "infusion" and states no time, the volume is said
# "as an infusion". Only EMS-050, 051, 052, 113 and 114 change (tests/test_infusion_volume.py).
def _route_cell(e: dict) -> str:
    return e["quote"].split(" | ")[-1] if e.get("set") == "EMS" and e.get("quote") else ""


def signed_as_infusion(e: dict) -> bool:
    return "infusion" in _route_cell(e).lower() or admin_time(e) is not None


def says_as_an_infusion(e: dict) -> bool:
    return "infusion" in _route_cell(e).lower() and admin_time(e) is None


# Owner rule, 2026-11-23, the whole EMS list: Pocket ignores provider levels (PL) and online
# medical control (OLMC). It never gates a dose on them and never says them. The signed
# text keeps them; a clause that names one is left out of what is said.
_PL_OLMC = re.compile(r"\bPL\s?\d|≥\s?PL|\bPLs?\b|OLMC|provider level|medical control", re.I)
_OLMC_EXCEPT = re.compile(r",?\s*except (?:for|with) OLMC\b[^;,.]*", re.I)
_CLAUSE = re.compile(r"(?<=[;,.])\s+")
_PROVIDERS = re.compile(r"\s*(?:—\s*)?\b(?:ALS|BLS) PROVIDERS\b", re.I)


def said_indication(label: str) -> str:
    """An indication as Pocket says it: without a provider group ("Anaphylaxis — ALS
    providers (infusion)" -> "Anaphylaxis (infusion)"), under the PL/OLMC rule."""
    return _PROVIDERS.sub("", re.sub(r"\s*\([^()]*\bPL-?\s?\d[^()]*\)", "", label)).strip()


def without_pl_olmc(text: str):
    """A signed line as Pocket says it under the PL/OLMC rule: a "Provider level:" line is
    not said; a clause naming OLMC is dropped ("Infusion over 10 min; OLMC required." ->
    "Infusion over 10 min."); "except for OLMC approval" is cut. None when nothing is left.
    A "Repeat:" line whose only repeat is through OLMC is not said."""
    if text.strip().lower().startswith("provider level"):
        return None
    text = _PROVIDERS.sub("", _OLMC_EXCEPT.sub("", text))
    if not _PL_OLMC.search(text):
        return text
    label = ""
    m = re.match(r"(Repeat:\s*)", text)
    if m:
        label, text = m.group(1), text[m.end():]
    kept = [c for c in _CLAUSE.split(text) if not _PL_OLMC.search(c)]
    if not kept:
        return None
    out = " ".join(kept).rstrip(";,. ")
    return label + out + "."


# A drip rate: drops per minute ("at 150 gtt/min", "(200 gtt/min, 10 gtt set)") or a drop set
# run "wide open". Pocket never says one (owner ruling 2026-12-06): it says the time only.
_DRIP = re.compile(r"\s*\(\s*\d+\s*gtts?\s*/\s*min\b[^)]*\)"
                   r"|,?\s*(?:at\s+)?\d+\s*gtts?\s*/\s*min\b"
                   r"|,?\s*\d+\s*gtts?\s+set\s+wide\s+open", re.I)


def without_drip_rate(text: str) -> str:
    """A signed line as Pocket says it: the drip rate taken out, the time kept ("In 100 cc
    over 20 min at 150 gtt/min." -> "In 100 cc over 20 min."). The signed line itself is
    unchanged in the list, and "why" logs it in full (why_text)."""
    return re.sub(r"\s+([;,.])", r"\1", _DRIP.sub("", text))


def caution_lines(e: dict, volume: bool, conditions=None) -> list:
    """Contraindications, then cautions, as spoken lines. With `conditions`, only the
    lines that name one of them; without, every line ("why")."""
    def pick(lines):
        lines = [without_drip_rate(x) for x in (without_pl_olmc(x) for x in lines) if x]
        lines = [x for x in lines if conditions is None or names_condition(x, conditions)]
        return [s for s in (spoken_line(x, volume) for x in lines) if s]
    out = []
    ci = pick(e["contraindications"])
    if ci:
        out.append("Contraindicated: " + "; ".join(ci) + ".")
    elif conditions is None:
        out.append(NO_CONTRAINDICATIONS)
    cautions = ["Caution: " + c for c in pick(e["serve_cautions"])]
    return cautions + out if conditions is None else out + cautions


def why_said(e: dict) -> str:
    """What "why" says (owner, 2026-12-05): the document and the page only, "Medication
    Formulary, page thirty-six."; the signed cautions follow. No codes, dates, "page 1 of 3"
    or table cells: those stay in why_text, shown and logged."""
    document = e["source"].split(" — ")[0]
    if "Medication Formulary" in document:          # the served set: one document
        document = "Medication Formulary"
    document = re.sub(r"\s*\([^)]*\)|,?\s*\d{4}-\d\d-\d\d|\s+v\d+(?:\.\d+)*", "", document).strip(" ,")
    if e["page"] is None:
        return f"{document}."
    return f"{document}, page {words.number_words(str(e['page']))}."


def why_text(e: dict) -> str:
    """The full source line, as shown on a screen and written to the log."""
    parts = [f"Source: {e['source']}."]
    if e["page"] is not None:
        parts.append(f"Page {words.number_words(str(e['page']))}.")
    if e["quote"]:
        cells = [c for c in (without_pl_olmc(c) for c in e["quote"].split(" | ")) if c]
        parts.append(f"Quote: {' | '.join(cells)}")
    for c in e["serve_cautions"]:                # said without its drip rate; logged as signed
        c = without_pl_olmc(c)
        if c and without_drip_rate(c) != c:
            if not parts[-1].endswith("."):
                parts[-1] += "."
            parts.append(f"Caution as signed: {c}")
    parts.append(f"Signed by {e['signer']}, {e['date']}.")
    return " ".join(parts)

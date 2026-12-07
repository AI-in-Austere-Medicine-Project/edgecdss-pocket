"""How a vial and a volume are said (moved from engine/session.py, layout batch 6,
2026-12-06; engine.session still exports every name)."""
from engine import vials, words
from grammar.vocabulary import VOLUME_UNITS

NO_SIGNED_VIAL = "No signed vial, no volume."
# No dilution in Pocket (owner rule, 2026-11-22): under 0.5 mL, the nearest 0.01 mL and this.
ONE_MIL_SYRINGE = "Use a one mil syringe."


_MG = {"milligrams", "milligram", "mg"}


def _vial_words(text: str) -> str:
    """Stated vial words, normalised for comparison only: unit spellings, "and", hyphens,
    and a leading "zero" before "point"."""
    toks = text.lower().replace("-", " ").split()
    out = []
    for i, w in enumerate(toks):
        if w == "and" or (w == "zero" and toks[i + 1:i + 2] == ["point"] and not out):
            continue
        out.append("mg" if w in _MG else "ml" if w in VOLUME_UNITS else w)
    return " ".join(out)


def _vial_phrasings(v: dict) -> set:
    """How a signed vial can be said: its strength per mil, or its mass in its volume."""
    conc, mass, vol = (words.num(v[k]) for k in ("concentration_mg_ml", "mass_mg", "volume_ml"))
    said = [f"{conc} mg per ml", f"{conc} mg per one ml", f"{conc} mg in one ml"]
    if v.get("mass_mg") and v.get("volume_ml"):
        said += [f"{mass} mg in {vol} ml", f"{mass} mg per {vol} ml"]
    return {_vial_words(s) for s in said}


def _volume_words(vol: dict, withheld: bool, as_infusion: bool = False) -> str:
    if withheld:
        return "Stated vial not used, no volume."   # K1: not the signed vial
    if vol["volume_ml"] is not None:
        said = (f"{words.sentence(words.mils(vol['volume_ml']))} of "
                f"{vol['strength'] or words.num(vol['concentration_mg_ml'])}"   # as the label reads
                f"{', as an infusion' if as_infusion else ''}.")
        return f"{said} {ONE_MIL_SYRINGE}" if vol["volume_ml"] < vials.ONE_MIL_BELOW_ML else said
    if vol["refusal"] == vials.TOO_SMALL:
        return "Too small to draw. No volume."
    if vol["refusal"] == vials.TOO_LARGE:
        return "Over sixty mils, an infusion. No volume."
    if vol["status"] == vials.NEEDS_CONFIRMATION:
        return "More than one signed vial, no volume."
    return NO_SIGNED_VIAL

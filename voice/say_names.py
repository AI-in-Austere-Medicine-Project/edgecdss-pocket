"""Drug names as the owner says them, for Piper (owner, 2026-12-02): the voice only.

Piper reads a whole sentence as it always has, and only the phonemes of a name listed in
grammar/spoken_names.tsv are replaced. The words around it (routes, numbers, units), the
pauses and the sentence breaks cannot change. Piper's own [[phonemes]] in the text were
tried: they drop the punctuation after a name and change the words beside it.

The text itself is never touched, so the screen and the log keep the written name.
A listed name may be two words ("tranexamic acid", said "T X A", owner 2026-12-05), and
"|" in its phones is the break between spoken words.
"""
import pathlib
import re

TSV = pathlib.Path(__file__).resolve().parents[1] / "grammar" / "spoken_names.tsv"

# CMU phones as the en_US voice's own symbols (espeak-ng's en-us).
_IPA = {"AA": "ɑː", "AE": "æ", "AH": "ʌ", "AO": "ɔː", "AW": "aʊ", "AY": "aɪ", "EH": "ɛ", "ER": "ɜː",
        "EY": "eɪ", "IH": "ɪ", "IY": "iː", "OW": "oʊ", "OY": "ɔɪ", "UH": "ʊ", "UW": "uː",
        "B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "F": "f", "G": "ɡ", "HH": "h", "JH": "dʒ",
        "K": "k", "L": "l", "M": "m", "N": "n", "NG": "ŋ", "P": "p", "R": "ɹ", "S": "s", "SH": "ʃ",
        "T": "t", "TH": "θ", "V": "v", "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ"}
_UNSTRESSED = {"AH": "ə", "ER": "ɚ", "IY": "i"}
_STRESS = {"0": "", "1": "ˈ", "2": "ˌ"}


def rows(path=TSV) -> list:
    """[(word, phones with stress, phones from, stress from)]"""
    return [tuple(line.split("\t")) for line in pathlib.Path(path).read_text().splitlines()
            if line.strip() and not line.startswith("#")]


def ipa(phones: str) -> str:
    out = []
    for p in phones.split():
        if p == "|":                                # between the words of a name said as letters
            out.append(" ")
        elif p[-1] in _STRESS:
            v, s = p[:-1], p[-1]
            out.append(_STRESS[s] + (_UNSTRESSED.get(v, _IPA[v]) if s == "0" else _IPA[v]))
        else:
            out.append(_IPA[p])
    return "".join(out)


def _bare(s: str) -> str:
    return re.sub("[ˈˌ]", "", s)


def _pattern(plain: str):
    """Piper's own reading of a name as a whole word, whatever the stress; with the glide or
    "r" it adds before a vowel, and the "t" it softens there."""
    body = "[ˈˌ]*".join("[tɾ]" if c == "t" else re.escape(c) for c in _bare(plain))
    return re.compile(rf"(?<![^\s(\"'\-])[ˈˌ]*{body}[ʲɹ]?(?![^\s.,?!;:)\"'\-])")


def install(voice, names=None):
    """Make this PiperVoice say the listed names the owner's way. Returns the voice."""
    names = {w: ipa(p) for w, p, *_ in rows()} if names is None else names
    if not names:
        return voice
    piper = voice.phonemize
    word = re.compile(r"(?i)(?<![a-z])(%s)(?![a-z])" % "|".join(sorted(names, key=len, reverse=True)))
    seen = {}

    def phonemize(text: str) -> list:
        # "AtroPen" in a quote: Piper splits a word at a capital inside it.
        text = word.sub(lambda m: m[0] if m[0][1:] == m[0][1:].lower() else m[0].lower(), text)
        found = [m[1].lower() for m in word.finditer(text)]
        sentences = piper(text)
        if not found:
            return sentences
        joined, pos = "\n".join("".join(s) for s in sentences), 0
        for name in found:
            if name not in seen:
                seen[name] = _pattern("".join(piper(name)[0]))
            m = seen[name].search(joined, pos)
            if m:                                   # not found: Piper's own reading stays
                joined = joined[:m.start()] + names[name] + joined[m.end():]
                pos = m.start() + len(names[name])
        return [list(s) for s in joined.split("\n")]

    voice.phonemize = phonemize
    return voice

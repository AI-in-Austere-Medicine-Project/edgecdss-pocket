"""The owner's pronunciations and the phrases the hearing model is rebuilt with
(owner, 2026-12-01, ADOPTION.md part 2).

    python3 -m model.lexicon check                  the file is well formed (as the tests)
    python3 -m model.lexicon respell                rewrite the sounds-like column from the phones
    python3 -m model.lexicon extra-dic OUT          "word PHONES" lines for the build (signed rows only)
    python3 -m model.lexicon phrases OUT            the signed drug names, one per line (the LM text)
    python3 -m model.lexicon unread EN_DIC PHRASES  refuse a phrase word with no pronunciation:
                                                    neither in the dictionary nor in the file

grammar/pronunciations.tsv is ruled content: one line per pronunciation, tab-separated,
    word  phones (CMU, no stress)  sounds like  read
A word listed there loses every dictionary pronunciation and has only its lines (two lines:
said both ways). "sounds like" is made from the phones by respell(), never typed, so the two
columns cannot disagree. A line whose "read" is empty is refused: the model is built only
from pronunciations the owner has read, as only signed entries speak.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
TSV = ROOT / "grammar" / "pronunciations.tsv"

VOWELS = {"AA": "ah", "AE": "a", "AH": "uh", "AO": "aw", "AW": "ow", "AY": "eye", "EH": "eh",
          "ER": "er", "EY": "ay", "IH": "ih", "IY": "ee", "OW": "oh", "OY": "oy", "UH": "uu",
          "UW": "oo"}
CONSONANTS = {"B": "b", "CH": "ch", "D": "d", "DH": "dh", "F": "f", "G": "g", "HH": "h",
              "JH": "j", "K": "k", "L": "l", "M": "m", "N": "n", "NG": "ng", "P": "p", "R": "r",
              "S": "s", "SH": "sh", "T": "t", "TH": "th", "V": "v", "W": "w", "Y": "y", "Z": "z",
              "ZH": "zh"}
PHONES = set(VOWELS) | set(CONSONANTS)        # the model's 39 phones (db/phone in the package)
# Consonant clusters that can start an English syllable ("maximal onset"): a single
# consonant (not NG), and these pairs and triples.
ONSETS = {(c,) for c in CONSONANTS if c != "NG"} | {tuple(s.split()) for s in (
    "P R", "B R", "T R", "D R", "K R", "G R", "F R", "TH R", "SH R", "P L", "B L", "K L",
    "G L", "F L", "S L", "S P", "S T", "S K", "S M", "S N", "S W", "T W", "D W", "K W",
    "P Y", "B Y", "K Y", "M Y", "F Y", "V Y", "HH Y", "S P R", "S T R", "S K R", "S P L",
    "S K W", "S K Y")}


def respell(phones: str) -> str:
    """CMU phones -> a plain respelling, one hyphen per syllable: "AE T R OW P IY N" ->
    "at-roh-peen". Mechanical: between two vowels, the next syllable starts with the
    longest cluster that can start an English syllable (ONSETS: "dr", "ky", "str"), the
    rest ends the syllable before. "eye" after a consonant is "y"
    ("B AY K AA R B" -> "by-kahrb"). The phones carry no stress, so neither does this."""
    ps = phones.split()
    bad = [p for p in ps if p not in PHONES]
    if bad:
        raise ValueError(f"not a phone of the model: {bad}")
    nuclei = [i for i, p in enumerate(ps) if p in VOWELS]
    if not nuclei:
        return "".join(CONSONANTS[p] for p in ps)
    cuts = []
    for a, b in zip(nuclei, nuclei[1:]):
        cluster = ps[a + 1:b]                # the consonants between two vowels
        k = max((n for n in range(len(cluster) + 1)
                 if n == 0 or tuple(cluster[len(cluster) - n:]) in ONSETS), default=0)
        cuts.append(b - k)                   # the next syllable starts with the longest onset
    bounds = [0] + cuts + [len(ps)]
    out = []
    for s, e in zip(bounds, bounds[1:]):
        text = ""
        for j in range(s, e):
            p = ps[j]
            if p == "AY" and j > s and ps[j - 1] in CONSONANTS:
                text += "y"
            else:
                text += VOWELS.get(p) or CONSONANTS[p]
        out.append(text)
    return "-".join(out)


def rows(path=TSV) -> list:
    """[(word, phones, sounds_like, read)] in file order; '#' lines are comments."""
    out = []
    for n, line in enumerate(pathlib.Path(path).read_text().splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.split("\t")
        if len(cells) != 4:
            raise ValueError(f"{path}:{n}: want 4 tab-separated cells, got {len(cells)}")
        out.append(tuple(c.strip() for c in cells))
    return out


def problems(path=TSV) -> list:
    """Every reason the file is not fit to build from (empty when it is)."""
    out, seen = [], set()
    for word, phones, said, read in rows(path):
        if word != word.lower() or not word.isalpha():
            out.append(f"{word}: a word is lower-case letters only")
        try:
            if said != respell(phones):
                out.append(f"{word}: sounds like {said!r}, but the phones say {respell(phones)!r}")
        except ValueError as e:
            out.append(f"{word}: {e}")
        if not read:
            out.append(f"{word}: not read by the owner")
        if (word, phones) in seen:
            out.append(f"{word}: {phones} twice")
        seen.add((word, phones))
    return out


def extra_dic(path=TSV) -> str:
    bad = problems(path)
    if bad:
        raise SystemExit("REFUSED: grammar/pronunciations.tsv:\n  " + "\n  ".join(bad))
    return "".join(f"{w} {p}\n" for w, p, _, _ in rows(path))


def phrases() -> str:
    """The signed drugs' names as the bank says them, one per line, sorted. A spelled name
    ("txa", said "t x a") is heard by its letters, so it is not a word to the model."""
    from engine.bank import BANK_DIR, load_bank
    from grammar.vocabulary import build
    from voice.spoken import SPELLED
    vocab = build(load_bank(BANK_DIR))
    names = {t for d in vocab.signed for t in vocab.named(d)} - set(SPELLED)
    return "".join(f"{t}\n" for t in sorted(names))


def unread(en_dic, phrases_file, path=TSV) -> list:
    known = {line.split()[0] for line in pathlib.Path(en_dic).read_text().splitlines() if line.strip()}
    known |= {w for w, _, _, _ in rows(path)}
    words = {w for line in pathlib.Path(phrases_file).read_text().splitlines() for w in line.split()}
    return sorted(words - known)


def main(argv):
    cmd = argv[0]
    if cmd == "check":
        bad = problems()
        print("\n".join(bad) or f"ok: {len(rows())} lines, {len({r[0] for r in rows()})} words")
        return 1 if bad else 0
    if cmd == "respell":
        lines = []
        for line in TSV.read_text().splitlines():
            if line.strip() and not line.startswith("#"):
                w, p, _, r = line.split("\t")
                line = "\t".join((w, p, respell(p), r))
            lines.append(line)
        TSV.write_text("\n".join(lines) + "\n")
        return 0
    if cmd == "extra-dic":
        pathlib.Path(argv[1]).write_text(extra_dic())
        return 0
    if cmd == "phrases":
        pathlib.Path(argv[1]).write_text(phrases())
        return 0
    if cmd == "unread":
        missing = unread(argv[1], argv[2])
        if missing:
            print("REFUSED: no pronunciation the owner has read for: " + ", ".join(missing))
            return 1
        return 0
    raise SystemExit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

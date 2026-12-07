"""Every word Pocket speaks by name, numbered, one at a time: for the owner to note the ones
that sound wrong (owner, 2026-11-21).

  sudo systemctl stop pocket          # the session holds the speaker and its button
  ~/pocket-venv/bin/python -m tools.say_all [--from N] [--to N] [--only 3,7,12] [--pause S]
  sudo systemctl start pocket

Says "Number N." then the word, as Pocket says it in its answers: the drug names (each
signed drug, and every other name it is asked for by), the routes, the procedure names
and the command words; then the names it knows but has no signed dose for (said in "No signed
dose for morphine.", when typed or when a procedure step names one).
A name in grammar/spoken_names.tsv is said from its phones (voice/say_names.py), as Pocket
says it; the list shows them as "sounds like". The same list, with what is shown and what is said, is printed.
The owner's listening pass covers 1 to 116, the names Pocket can dose and the routes,
procedures and commands; 117 on keep Piper's reading until the owner hears one wrong in use
(owner, 2026-12-05).
The numbers do not move while the bank, the vocabulary and the spoken forms stay the
same, so "7, 12" means the same words the next time.
"""
import argparse
import pathlib
import re
import time

from engine import words
from engine.bank import BANK_DIR, load_bank
from grammar.vocabulary import CONTROLS, PROCEDURE_TITLES, build
from model.lexicon import respell
from voice import say_names

ROOT = pathlib.Path(__file__).resolve().parents[1]


def items(bank_dir=None) -> list:
    """[(n, group, written, spoken)], numbered from 1. Both sets' drugs (owner, 2026-11-22),
    signed-but-silent ones included, or one bank's with bank_dir."""
    bank = load_bank(bank_dir or BANK_DIR)
    vocab = build(bank)
    rows = []
    signed = sorted(bank.signed_drugs | bank.silent_drugs, key=words.say_name)
    for d in signed:
        rows.append(("drug", d, words.say_name(d)))
    others = sorted(t for t, g in vocab.signed_terms().items()
                    if len(g) == 1 and t != words.say_name(g[0]).lower() and t not in signed)
    for t in others:
        rows.append(("drug name", t, words.say_name(t)))
    for letters, said in words.ROUTE_WORDS.items():
        rows.append(("route", letters, said))
    for title in PROCEDURE_TITLES.values():
        rows.append(("procedure", title, title))
    rows.append(("procedure", "RSI", "R S I"))
    for c in CONTROLS:
        rows.append(("command", c, c))
    listed = {r[2].lower() for r in rows}            # last, so the numbers above never move
    unsigned = {words.say_name(t).lower() for t, g in vocab.drug_terms.items() if len(g) == 1}
    unsigned |= {words.say_name(n["drug"]).lower() for n in bank.no_signed_dose}
    rows += [("no signed dose", t, t) for t in sorted(unsigned - listed)]
    return [(i, *r) for i, r in enumerate(rows, 1)]


def sounds_like(said: str) -> str:
    """The name with each name of grammar/spoken_names.tsv respelled from its phones (a
    two-word name first; a name said as letters, letter by letter); "" if none."""
    table = {w: " ".join(respell(re.sub(r"\d", "", part)) for part in p.split("|"))
             for w, p, *_ in say_names.rows()}
    out, hit = said.lower(), False
    for w in sorted(table, key=len, reverse=True):
        new = re.sub(rf"(?<![a-z\x00]){re.escape(w)}(?![a-z\x00])", lambda m: "\x00" + table[w] + "\x00", out)
        hit, out = hit or new != out, new
    return out.replace("\x00", "") if hit else ""


def run(speaker, rows, pause=1.5, sleep=time.sleep, print=print) -> None:
    for n, group, written, said in rows:
        like = sounds_like(said)
        print(f"{n:3d}. [{group}] {written}" + (f"  (said: {said})" if said != written else "")
              + (f"  (sounds like: {like})" if like else ""), flush=True)
        speaker.say(f"Number {words.num(n)}. {said}.")
        sleep(pause)


def pick(rows, start=1, only=None, to=None) -> list:
    keep = set(only) if only else None
    return [r for r in rows if r[0] >= start and (to is None or r[0] <= to) and (keep is None or r[0] in keep)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from", dest="start", type=int, default=1)
    ap.add_argument("--to", type=int, help="stop after this number")
    ap.add_argument("--only", help="numbers, comma separated: just these")
    ap.add_argument("--pause", type=float, default=1.5)
    ap.add_argument("--list", action="store_true", help="print the list, say nothing")
    a = ap.parse_args(argv)
    rows = pick(items(), a.start, [int(x) for x in a.only.split(",")] if a.only else None, a.to)
    if a.list:
        run(_Silent(), rows, 0, sleep=lambda s: None)
        return
    from voice import push_to_talk as device
    from voice.speak import Speaker
    speaker = Speaker(device.PIPER)
    print(f"speaker: {speaker.device}; {len(rows)} words", flush=True)
    run(speaker, rows, a.pause)


class _Silent:
    def say(self, text, interrupted=lambda: False):
        return True


if __name__ == "__main__":
    main()

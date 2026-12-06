"""The replay phrases on the EMS list in use (owner, 2026-12-05, clean-up PR A: the EMS
version of test_replay.py, which runs on the retired PFC list).

tests/ems_replay_corpus.json: 31 conversations, every phrase with the exact answer expected.
Each case's "checked" says what its answer was checked against by hand: the signed entry,
its printed dose and volume, the vial, or the ruling.
"""
import json
import pathlib

import pytest

from engine.session import SAY_CONFIRM_OR_CANCEL, boot
from grammar.vocabulary import CONFIRM_WORDS

ROOT = pathlib.Path(__file__).resolve().parents[1]
CORPUS = json.loads((ROOT / "tests" / "ems_replay_corpus.json").read_text())


def test_the_corpus_covers_doses_holds_and_questions():
    assert len(CORPUS) >= 30 and len({c["id"] for c in CORPUS}) == len(CORPUS)
    kinds = {t[1] for c in CORPUS for t in c["turns"]}
    assert {"dose", "readback", "ask", "hold", "unrecognised", "why", "repeat", "control"} <= kinds
    assert all(c["checked"] for c in CORPUS)


@pytest.mark.parametrize("case", CORPUS, ids=[c["id"] for c in CORPUS])
def test_replay(case):
    s = boot()
    read_back = False
    for phrase, kind, say, *after in case["turns"]:
        turn = s.handle(phrase)
        assert (turn.kind, turn.say) == (kind, say), phrase
        if after:
            assert turn.after == after[0], phrase
        # Rule 2 on every path: a dose only straight after a read-back and a confirm word.
        if turn.kind == "dose":
            assert phrase in CONFIRM_WORDS and read_back
        read_back = turn.kind == "readback" or (read_back and (
            turn.kind in ("why", "repeat", "unrecognised") or turn.say == SAY_CONFIRM_OR_CANCEL))

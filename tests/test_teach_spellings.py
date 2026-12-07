"""The spelling step from the teach page (owner, 2026-11-21): tools/teach_spellings.py.

Owner: "build the spelling step as one repeatable command: read the teach results (my
clips plus contributors' heard text), add the safe sound-alike spellings, refuse any that
collide with another drug, number or command, re-score my clips as the gate, and report
before/after."

The teach page's files and the decoders are stand-ins here (the owner's clips stay out of
the repo); the rules, the bank and the committed spellings are the real ones.

Now on the EMS list (2026-12-07), was the retired PFC list: lorazepam and propofol, unsigned
on EMS, are midazolam and ketamine; "pam" (2-PAM) is no name on EMS, so the other-name word
is "dose", of epinephrine's "push dose epi".
"""
import json
import pathlib
import wave

import pytest

from engine.bank import BANK_DIR, load_bank
from grammar.parser import parse
from grammar.vocabulary import build
from voice import spoken
from tools import teach_spellings as ts

ROOT = pathlib.Path(__file__).resolve().parents[1]
VOCAB = build(load_bank(BANK_DIR))
SOUNDS = json.loads((ROOT / "grammar" / "sounds_like.json").read_text())
HISTORY = json.loads((ROOT / "docs" / "history" / "sounds_like_dropped.json").read_text())
GRAMMAR = json.loads((ROOT / "voice" / "hearing_list.json").read_text())
CURRENT = {s: t for t, ss in SOUNDS["spellings"].items() for s in ss}


BANK = load_bank(BANK_DIR)


def rules():
    return ts.Rules(VOCAB, lambda w: True, CURRENT, BANK)


def _wav(path):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000)
        w.writeframes(b"\0\0" * 1600)


def take(root, speaker, word, n, heard, open_="", audio=False, kind="drug"):
    d = root / speaker / f"{kind}-{word.replace(' ', '-')}"
    d.mkdir(parents=True, exist_ok=True)
    rec = {"word_id": d.name, "kind": kind, "say": word, "take": n, "open": open_ or heard,
           "open_alternatives": [open_ or heard, "an alternative it ranked lower"],
           "pocket": {"heard": heard, "text": heard, "decoder": "spelled"}}
    (d / f"take{n}.json").write_text(json.dumps(rec))
    if audio:
        _wav(d / f"take{n}.wav")
    return d


# ── reading what the teach page saved ───────────────────────────────────────

def test_it_reads_every_speakers_takes_and_says_what_was_saved(tmp_path):
    take(tmp_path, "speaker-1", "atropine", 1, "add troy pin", audio=True)
    take(tmp_path, "speaker-1", "atropine", 2, "atropine", audio=True)
    take(tmp_path, "speaker-4", "atropine", 1, "add troy pin")
    take(tmp_path, "speaker-4", "kilos", 1, "kilos", kind="weight")       # not a name
    (tmp_path / "speaker-4" / "session.jsonl").write_text('{"event": "skip"}\n{"event": "take"}\n')
    takes = ts.read_takes(tmp_path)
    assert [(t.speaker, t.say, t.wav is not None) for t in takes] == [
        ("speaker-1", "atropine", True), ("speaker-1", "atropine", True), ("speaker-4", "atropine", False)]
    assert "an alternative it ranked lower" not in takes[0].heard       # n-best guesses are not evidence
    s = ts.summary(takes, tmp_path)
    assert s["speaker-1"] == {"names": 1, "takes": 2, "with_audio": 2, "takes_per_name": {2: 1}, "skips": 0}
    assert s["speaker-4"]["with_audio"] == 0 and s["speaker-4"]["skips"] == 1


# ── what is refused ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("token, spelling, why", [
    ("fentanyl", "i don't know", "'i'"),                    # "i" is half of "i v"
    ("fentanyl", "you don't know", "everyday words only"),
    ("epi", "at the", "everyday words only"),
    ("fent", "french", "one everyday word"),
    ("versed", "first said", "too unlike"),
    ("atropine", "add repeat", "'repeat'"),                       # a command
    ("atropine", "add eight pin", "'eight'"),                     # a number
    ("acetaminophen", "the pain of fun", "'pain'"),               # an indication word
    ("atropine", "at i v pin", "'i'"),                            # a route's letters
    ("atropine", "atropine", "is the name itself"),
    ("atropine", "add trope ketamine", "'ketamine'"),            # another drug
    ("dextrose", "the dazzle drugs", "'drugs'"),                 # the home menu's command
    ("dextrose", "dexter dose", "another drug's name"),          # "dose": of "push dose epi"
])
def test_a_spelling_that_collides_or_is_everyday_speech_is_refused(token, spelling, why):
    got = rules().refuse(token, spelling)
    assert got is not None and why in got, got


def test_a_spelling_another_drug_already_has_is_refused():
    other, token = "amiodarone", "atropine"      # amiodarone keeps its spellings (2026-12-01)
    s = "am ja du rhone"
    assert s in SOUNDS["spellings"][other]
    assert "already spells amiodarone" in rules().refuse(token, s)


def test_the_teach_pages_six_are_safe_by_these_rules():
    for token, spellings in SOUNDS["teach_added"].items():
        for s in spellings:
            r = ts.Rules(VOCAB, lambda w: True, {k: v for k, v in CURRENT.items() if k != s}, BANK)
            assert r.refuse(token, s) is None, (token, s)


def _takes(tmp_path, rows):
    for i, (speaker, word, heard) in enumerate(rows, 1):
        take(tmp_path, speaker, word, i, heard)
    return ts.read_takes(tmp_path)


def test_a_hearing_needs_two_takes_or_a_missed_clip_to_count(tmp_path):
    takes = _takes(tmp_path, [("speaker-4", "midazolam", "mitt as all am cool"),
                              ("speaker-4", "midazolam", "mitt as all am cool"),
                              ("speaker-2", "atropine", "add troy pin cool")])
    kept, refused, _ = ts.propose(takes, VOCAB, rules())
    assert kept == {"midazolam": ["mitt as all am cool"]}
    assert "heard once" in refused["atropine"]["add troy pin cool"]
    kept, _, _ = ts.propose(takes, VOCAB, rules(), rescues={"add troy pin cool"})
    assert kept["atropine"] == ["add troy pin cool"]


def test_a_hearing_heard_for_two_drugs_is_refused_for_both(tmp_path):
    takes = _takes(tmp_path, [("speaker-1", "midazolam", "rob a pam"), ("speaker-1", "midazolam", "rob a pam"),
                              ("speaker-4", "ketamine", "rob a pam"), ("speaker-4", "ketamine", "rob a pam")])
    kept, refused, _ = ts.propose(takes, VOCAB, rules())
    assert not kept
    assert "two names" in refused["midazolam"]["rob a pam"] and "two names" in refused["ketamine"]["rob a pam"]


def test_a_hearing_that_is_already_the_name_adds_nothing(tmp_path):
    takes = _takes(tmp_path, [("speaker-1", "atropine", "atropine"), ("speaker-1", "atropine", "atropine")])
    kept, refused, _ = ts.propose(takes, VOCAB, rules())
    assert kept == {} and refused == {}


# ── before and after, and nothing kept that misleads a clip ────────────────

class Ears:
    """Each clip is heard as given; the text is read with the spellings scored."""

    def __init__(self, heard):
        self.heard = heard                    # wav name -> what the decoder heard

    def known(self, w):
        return True

    def hear_with(self, sounds):
        def hear(wav):
            h = self.heard[pathlib.Path(wav).parent.name + "/" + pathlib.Path(wav).name]
            return h, spoken.normalise(h, sounds)
        return hear


def test_the_gate_is_scored_before_and_after_and_a_misleading_spelling_is_dropped(tmp_path, monkeypatch):
    clips, gate = tmp_path / "clips", tmp_path / "gate"
    gate.mkdir()
    for i, name in enumerate(["midazolam", "atropine"], 1):
        _wav(gate / f"{i:03d}.wav")
    (gate / "results.jsonl").write_text('{"typed": "midazolam"}\n{"typed": "atropine"}\n')
    take(clips, "speaker-1", "midazolam", 1, "mid as all am cool", audio=True)
    take(clips, "speaker-1", "midazolam", 2, "mid as all am cool", audio=True)
    take(clips, "speaker-4", "atrovent", 1, "add troy pin cool")
    take(clips, "speaker-4", "atrovent", 2, "add troy pin cool")
    ears = Ears({"gate/001.wav": "mid as all am cool", "gate/002.wav": "add troy pin cool",
                 "drug-midazolam/take1.wav": "mid as all am cool", "drug-midazolam/take2.wav": "midazolam"})
    monkeypatch.setattr(ts, "SOUNDS_LIKE", ROOT / "grammar" / "sounds_like.json")
    r = ts.run(None, clips, gate, ears=ears, out_dir=tmp_path / "out", print=lambda *a: None)
    assert r["before"]["gate"]["heard"] == 0 and r["after"]["gate"]["heard"] == 1      # midazolam, rescued
    assert r["added"] == {"midazolam": ["mid as all am cool"]}
    # "add troy pin cool", taught for atrovent, would make the atropine gate clip ipratropium
    assert r["refused"]["atrovent"]["add troy pin cool"] == "made a clip heard as another drug"
    assert r["after"]["gate"]["another_drug"] == []
    assert r["teach"]["speaker-1"]["with_audio"] == 2
    assert json.loads((tmp_path / "out" / "report.json").read_text())["added"] == r["added"]
    assert r["applied"] is False


def test_apply_writes_the_spellings_and_keeps_nothing_if_the_dry_run_gets_worse(tmp_path, monkeypatch):
    sounds, grammar, dry = tmp_path / "sounds.json", tmp_path / "grammar.json", tmp_path / "dry.json"
    sounds.write_text(json.dumps({"spellings": {"atropine": ["add true pin"]}}))
    grammar.write_text("{}")
    dry.write_text(json.dumps({"heard": 177, "heard_as_another_drug": 0}))
    monkeypatch.setattr(ts, "SOUNDS_LIKE", sounds)
    monkeypatch.setattr(ts, "GRAMMAR", grammar)
    monkeypatch.setattr(ts, "ROOT", tmp_path)
    (tmp_path / "results").mkdir()
    dry.rename(tmp_path / "results" / "dryrun_drugs.json")
    from voice import hearing_list as vg
    from tools import dryrun_drugs
    monkeypatch.setattr(vg, "generate", lambda model: {"words": ["new"]})
    monkeypatch.setattr(pathlib.Path, "home", lambda: tmp_path)
    (tmp_path / "projects" / "pocket-hearing" / "bench-out" / "dryrun-union").mkdir(parents=True)
    result = {"heard": 177, "heard_as_another_drug": 0}

    def score(model, w):
        (tmp_path / "results" / "dryrun_drugs.json").write_text(json.dumps(result))
    monkeypatch.setattr(dryrun_drugs, "score", score)
    raw = json.loads(sounds.read_text())
    assert ts._apply(raw, {"atropine": ["add troy pin"]}, {"atropine": {"at the": "everyday words only"}},
                     "model", print=lambda *a: None) is True
    new = json.loads(sounds.read_text())
    assert new["spellings"]["atropine"] == ["add troy pin", "add true pin"]
    assert new["teach_added"] == {"atropine": ["add troy pin"]}
    assert new["teach_refused"] == {"atropine": {"at the": "everyday words only"}}
    assert json.loads(grammar.read_text()) == {"words": ["new"]}
    # the dry run gets worse: nothing is kept
    sounds.write_text(json.dumps({"spellings": {}}))
    grammar.write_text("{}")
    result.update(heard_as_another_drug=1)
    assert ts._apply({"spellings": {}}, {"atropine": ["add troy pin"]}, {}, "model", print=lambda *a: None) is False
    assert json.loads(sounds.read_text()) == {"spellings": {}} and grammar.read_text() == "{}"


# ── what this PR added ──────────────────────────────────────────────────────

def test_each_spelling_from_the_teach_page_is_in_the_grammar_and_is_that_drug_alone():
    added = SOUNDS["teach_added"]
    assert sum(map(len, added.values())) == 5
    dropped = HISTORY["rebuilt_model_dropped"]  # 2026-12-01: heard as itself by the rebuilt model
    for token, spellings in added.items():
        for s in spellings:
            if s in dropped.get(token, []):
                assert s not in SOUNDS["spellings"].get(token, []) and s not in GRAMMAR["words"], s
                continue
            assert s in SOUNDS["spellings"][token] and s in GRAMMAR["words"], s
            p = parse(spoken.normalise(s), VOCAB)
            assert [d.generics for d in p.drugs] == [VOCAB.drug_terms[token]], s
            assert not (p.unknown or p.controls or p.routes or p.weight or p.bare_number), s


def test_the_dry_run_still_hears_no_drug_as_another():
    d = json.loads((ROOT / "results" / "dryrun_drugs.json").read_text())
    assert d["heard_as_another_drug"] == 0 and d["heard"] >= 177

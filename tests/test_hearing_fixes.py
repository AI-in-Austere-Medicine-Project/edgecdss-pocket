"""Hearing fixes before outside testers (owner, 2026-11-15).

Owner: "1. Routes: accept "i v", "iv", "intravenous", "in the vein"; "i m",
"intramuscular"; "i o", "intraosseous"; "p o", "by mouth", "oral"; "i n", "intranasal".
The clip heard as "i dvt kilos" must parse as IV. 2. The grammar's drug words come only
from the active set's signed drugs. An unsigned drug is not a recognisable word; it gets
"Not recognised." The ertapenem clip must not come back as rifampin. 3. Fix cefazolin's
phonetic spelling so the owner's clip is heard. 4. Any pair the clips or the sound-alike
check confuse always asks "X or Y?" before the read-back."

Fixtures: tests/fixtures/clips/w1_*.wav are Piper (en_US-lessac-low) saying the W1 example
"ketamine for agitation i v eighty kilos" (synthetic; the W1 tunnel run kept no audio, so
these are the same prompt re-synthesised until the same mishearings came back: "i dvt
kilos", "i'd it eighty", "ip eighty", "i viewed eighty"). The owner's gate clips are the
owner's voice and stay out of the repo: POCKET_OWNER_CLIPS (default bench-out/
gate-radxa-usbmic-20261111); those tests skip without them, and without the Vosk model
(POCKET_VOSK_MODEL).

Now on the EMS list (2026-12-07): the session checks run on the EMS list, was the retired PFC
list. The W1 clips are unchanged; the EMS list signs no IV ketamine for agitation, so what
they are checked against is the hold that names that drug, indication and route, with the
weight checked on the parse.
"""
import json
import os
import pathlib
import wave

import pytest

from voice.hearing_list import ADOPTED

from engine.bank import BANK_DIR, load_bank
from engine.session import Session, boot
from grammar.parser import parse
from grammar.vocabulary import build
from voice import spoken

ROOT = pathlib.Path(__file__).resolve().parents[1]
BANK = load_bank(BANK_DIR)
# The grammar hears the one drug list, the EMS set (owner, 2026-11-23).
VOCAB = build(load_bank(BANK_DIR))
GRAMMAR = json.loads((ROOT / "voice" / "hearing_list.json").read_text())
SOUNDS = json.loads((ROOT / "grammar" / "sounds_like.json").read_text())
CLIPS = sorted((ROOT / "tests" / "fixtures" / "clips").glob("w1_*.wav"))
from tests.owner_clips import OWNER  # noqa: E402  (POCKET_OWNER_CLIPS)
MODEL = pathlib.Path(os.getenv("POCKET_VOSK_MODEL", pathlib.Path.home() / "pocket-web" / "models"
                                / ADOPTED["name"]))


def _vosk():
    try:
        import vosk
    except ImportError:
        return None
    return vosk


needs_model = pytest.mark.skipif(not (MODEL.exists() and _vosk()),
                                 reason=f"needs vosk and the model at {MODEL} (POCKET_VOSK_MODEL)")
# Never a quiet skip (owner, 2026-12-05): tests/owner_clips.py fails these on the Jetson
# without the clips, and a skip anywhere else ends the run with a banner.
needs_owner = pytest.mark.usefixtures("owner_clips")


@pytest.fixture(scope="module")
def hearing():
    vosk = _vosk()
    vosk.SetLogLevel(-1)
    from voice.hear import Hearing
    return Hearing(vosk.Model(str(MODEL)), GRAMMAR, VOCAB)


def _heard(hearing, path):
    u = hearing.start()
    with wave.open(str(path)) as w:
        u.feed(w.readframes(w.getnframes()))
    return u.finish()


def _routes(text):
    return parse(text, VOCAB).routes


# ── 1. routes ───────────────────────────────────────────────────────────────

ROUTE_WORDS = [("i v", "IV"), ("iv", "IV"), ("intravenous", "IV"), ("in the vein", "IV"),
               ("i m", "IM"), ("intramuscular", "IM"), ("i o", "IO"), ("intraosseous", "IO"),
               ("p o", "PO"), ("by mouth", "PO"), ("oral", "PO"), ("i n", "IN"), ("intranasal", "IN")]


@pytest.mark.parametrize("said, route", ROUTE_WORDS)
def test_every_route_word_the_owner_listed_parses_as_its_route(said, route):
    assert _routes(f"ketamine for agitation {said} eighty kilos") == [route]


@pytest.mark.parametrize("said, route", ROUTE_WORDS)
def test_every_route_word_can_be_heard(said, route):
    """Each word is in the grammar, or (intraosseous, not in the model) has spellings."""
    entries = set(GRAMMAR["words"])
    spelled = {s for s, token in spoken.spellings().items() if token == said}
    assert set(said.split()) <= entries or spelled & entries, said


def test_the_i_dvt_kilos_hearing_can_no_longer_happen():
    """"dvt" took the v of "i v": it is not in the grammar. Since step 6a (2026-12-12) it is
    not a condition either: no signed EMS line names thrombosis."""
    assert "dvt" not in GRAMMAR["words"] and "dvt" not in GRAMMAR["base_words"]
    assert parse("txa for haemorrhage dvt", VOCAB).conditions == []


@needs_model
@pytest.mark.parametrize("clip", CLIPS, ids=lambda p: p.stem)
def test_the_w1_clips_parse_as_iv(hearing, clip):
    """Including the clips heard as "i dvt kilos" on the old grammar."""
    heard, text, _ = _heard(hearing, clip)
    assert _routes(text) == ["IV"], heard
    assert Session(BANK).handle(text, spoken=True).text == "No signed eye vee dose of ketamine for agitation."
    assert parse(text, VOCAB).weight.value == 80, heard


def test_there_are_w1_iv_fixtures_including_the_i_dvt_ones():
    names = {p.stem for p in CLIPS}
    assert {"w1_iv_091", "w1_iv_104"} <= names and len(CLIPS) >= 8


# ── 2. the grammar's drug words: signed drugs only ──────────────────────────

def _unsigned_only_words():
    signed_words = VOCAB.words(signed_only=True)
    out = set()
    for n in BANK.no_signed_dose:
        for term in [n["drug"], *n["aliases"]]:
            out |= set(term.lower().replace("-", " ").split()) - signed_words
    return out


def test_no_word_only_an_unsigned_drug_uses_is_in_the_grammar():
    words = _unsigned_only_words()
    assert "rifampin" in words and "magnesium" not in words    # magnesium sulfate: signed in the EMS set
    for g in (GRAMMAR["words"], GRAMMAR["base_words"]):
        assert not words & {w for e in g for w in e.split()}, sorted(words & set(g))[:10]


def test_no_spelling_of_an_unsigned_drug_is_in_the_grammar():
    unsigned = {n["drug"] for n in BANK.no_signed_dose}
    signed_words = VOCAB.words(signed_only=True)
    entries = set(GRAMMAR["words"])
    for token, ss in SOUNDS["spellings"].items():
        if not set(token.split()) <= signed_words | set(spoken.SPELLED):
            assert not set(ss) & entries, token
    assert "amiodarone" not in unsigned       # signed: its spellings stay (was ertapenem, PFC)


def test_an_unsigned_name_heard_is_not_recognised():
    """What Vosk gives for a word outside the grammar."""
    assert Session(BANK).handle("[unk]", spoken=True).text == "Not recognised."


def test_typed_an_unsigned_drug_still_holds_by_name():
    """The grammar change is for hearing; typed text is read as before (README C2)."""
    assert boot(BANK_DIR).handle("morphine").text == "No signed dose for morphine."   # was magnesium, signed on EMS


# ── 3. cefazolin ────────────────────────────────────────────────────────────

def test_cefazolin_is_spelled_as_the_owners_clip_is_heard():
    """Cefazolin was signed only in the PFC set, retired 2026-11-23: its spelling is kept for
    the record and is not in the grammar, so the name cannot be heard."""
    assert "suffers own" in SOUNDS["spellings"]["cefazolin"]
    assert "suffers own" not in GRAMMAR["words"]
    assert spoken.normalise("suffers own") == "cefazolin"


# ── 4. a confused pair always asks "X or Y?" before the read-back ───────────

CONFUSABLE = json.loads((ROOT / "grammar" / "confusable.json").read_text())


def test_the_pairs_are_the_ones_the_clips_and_checks_confused():
    drugs = {tuple(sorted(r["pair"])) for r in CONFUSABLE["drugs"]}
    assert ("epinephrine", "norepinephrine") in drugs
    routes = {tuple(r["pair"]): r["terms"] for r in CONFUSABLE["routes"]}
    assert set(routes[("IM", "IN")]) == {"i m", "im", "i n", "in"}
    assert all(r.get("source") for r in CONFUSABLE["drugs"] + CONFUSABLE["routes"])


@pytest.mark.parametrize("pair", [r["pair"] for r in CONFUSABLE["drugs"]])
def test_hearing_either_drug_of_a_pair_asks_x_or_y_first(pair):
    a, b = sorted(pair)
    ask = f"{a.capitalize()} or {b}?"
    for said in pair:
        s = boot(BANK_DIR)
        turn = s.handle(f"{said} eighty kilos", spoken=True)
        assert turn.kind == "ask" and turn.say == ask, (said, turn.text)
        answer = s.handle(said, spoken=True)
        assert answer.say != ask and s.req.drug == said, answer.text


def test_the_pair_is_asked_before_the_read_back():
    s = boot(BANK_DIR)
    turns = [s.handle(p, spoken=True) for p in
             ("epinephrine for anaphylaxis intramuscular eighty kilos", "epinephrine")]
    assert turns[0].say == "Epinephrine or norepinephrine?"
    assert turns[1].kind == "readback"
    assert turns[1].say.startswith("Epinephrine, Anaphylaxis or Respiratory Distress, eye em")


def test_a_letter_spelled_im_or_in_asks_im_or_in_first():
    for said in ("i m", "im", "i n", "in"):
        s = boot(BANK_DIR)
        turn = s.handle(f"fentanyl for pain {said} eighty kilos", spoken=True)
        if said == "in":    # inside a sentence "in" is no route (owner, 2026-12-21): the use's signed routes are asked
            assert turn.say == "Which route: eye vee, eye em or intranasal?", (said, turn.text)
        else:
            assert turn.say == "Eye em or intranasal?", (said, turn.text)
        answer = s.handle("intranasal", spoken=True)
        assert answer.kind == "readback" and ", intranasal," in answer.say


def test_the_route_answer_may_be_the_letters_again():
    s = boot(BANK_DIR)
    s.handle("fentanyl for pain i n eighty kilos", spoken=True)
    assert s.handle("i n", spoken=True).say == "Fentanyl, Pain management, intranasal, eighty kilos. Confirm?"


def test_the_whole_route_words_do_not_ask():
    for said, route in (("intramuscular", "eye em"), ("intranasal", "intranasal")):
        s = boot(BANK_DIR)
        turn = s.handle(f"ketamine for pain {said} eighty kilos" if route == "eye em"
                        else f"fentanyl for pain {said} eighty kilos", spoken=True)
        assert turn.kind == "readback" and f", {route}," in turn.say, turn.text


def test_typed_text_cannot_be_misheard_so_it_does_not_ask():
    """A lowercase "in" inside a sentence is no route, typed too (owner, 2026-12-21; before, it asked "IM or IN?"):
    the use's signed routes are asked."""
    s = boot(BANK_DIR)
    assert s.handle("fentanyl for pain i n eighty kilos").kind == "readback"
    s = boot(BANK_DIR)
    assert s.handle("fentanyl for pain IN eighty kilos").kind == "readback"
    s = boot(BANK_DIR)
    assert s.handle("fentanyl for pain in eighty kilos").written_text == "Which route: IV, IM or IN?"
    s = boot(BANK_DIR)
    assert s.handle("epinephrine for anaphylaxis im eighty kilos").kind == "readback"


# ── the owner's clips ───────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def owner_rows(hearing, owner_clips):      # checked first: no quiet skip
    """The owner's clips decoded once per run (each pass takes about 12 s)."""
    return _owner_rows(hearing)


def _owner_rows(hearing):
    names = [json.loads(l)["typed"] for l in (OWNER / "results.jsonl").read_text().splitlines()]
    rows = []
    for i, name in enumerate(names, 1):
        clip = OWNER / f"{i:03d}.wav"
        with wave.open(str(clip)) as w:
            if w.getnframes() / w.getframerate() > 15:     # Pocket's own 15 s limit
                continue
        heard, text, _ = _heard(hearing, clip)
        got = {g for d in parse(text, VOCAB).drugs for g in d.generics}
        want = {g for d in parse(name, VOCAB).drugs for g in d.generics}
        rows.append((name, heard, got, want))
    return rows


@needs_model
@needs_owner
def test_no_owner_clip_is_heard_as_another_drug(owner_rows):
    """Since the one drug list (2026-11-23) the grammar holds the EMS set's words only. A
    clip of a drug outside it may be heard as several drugs at once ("calcium gluconate"
    as "calcium glucagon eight"); Pocket then asks "One drug at a time." and reads nothing
    back. No clip is heard as one other drug."""
    for name, heard, got, want in owner_rows:
        allowed = set(want) | {x for g in want for x in VOCAB.confusable.get(g, ())}
        if got <= allowed:
            continue
        assert len(got) > 1, (name, heard, sorted(got))
        assert boot().handle(heard, spoken=True).say == "One drug at a time.", (name, heard)


@needs_model
@needs_owner
def test_every_owner_clip_of_an_ems_drug_is_heard_as_that_drug(owner_rows):
    ems = {e["drug"] for e in json.loads((BANK_DIR / "bank.json").read_text())["entries"]}
    checked = 0
    for name, heard, got, want in owner_rows:
        if want and want <= ems:
            assert got == want, (name, heard, sorted(got))
            checked += 1
    assert checked >= 13


@needs_model
@needs_owner
def test_the_ertapenem_and_cefazolin_clips_are_heard_as_no_drug(owner_rows):
    """Both left with the PFC set (2026-11-23): their words are out of the grammar, and
    the clips are heard as no drug at all (ertapenem was once heard as rifampin)."""
    rows = {name: (heard, got) for name, heard, got, _ in owner_rows}
    assert "rifampin" not in rows["ertapenem"][0]
    assert rows["ertapenem"][1] == set() and rows["cefazolin"][1] == set(), rows


# ── 5. the owner's gate misses (2026-11-20) ─────────────────────────────────
# Signed drugs the owner's 2026-11-11 gate clips were not heard as, spelled as the decoders
# heard those clips. Left unspelled, because each decode holds a word that means something
# else: phytomenadione ("fido ten made own": a number; "tim": a word only an unsigned drug
# uses), rocephin ("role seven": a number), "lev", "a" (parser words) and roc (heard as two
# names, "One drug at a time."). Ceftriaxone and rocuronium are heard by their generic names.

OWNER_SPELLINGS = {"ertapenem": ["attempt then", "or attempt then"],
                   "levetiracetam": ["levitt react him", "levitt trick them", "levitt tracked him",
                                     "love attract them"],
                   "moxifloxacin": ["marx if locks him"]}


@pytest.mark.parametrize("drug,said", [(d, s) for d, ss in OWNER_SPELLINGS.items() for s in ss])
def test_the_owners_gate_misses_are_spelled_and_parse_as_that_drug_alone(drug, said):
    """All three were signed only in the PFC set, retired 2026-11-23: the spellings stay for
    the record, out of the grammar; they still parse as that drug (on the EMS list, as a
    name with no signed dose)."""
    assert said in SOUNDS["spellings"][drug]
    assert said not in GRAMMAR["words"]
    p = parse(spoken.normalise(said), build(BANK))
    assert [g for d in p.drugs for g in d.generics] == [drug]
    assert not (p.unknown or p.controls or p.routes or p.weight or p.age or p.bare_number)


def test_the_synthetic_dry_run_still_hears_no_drug_as_another():
    d = json.loads((ROOT / "results" / "dryrun_drugs.json").read_text())
    assert d["heard_as_another_drug"] == 0
    assert d["heard"] >= 177, d["heard"]


@needs_model
@needs_owner
def test_the_owners_gate_misses_left_with_the_pfc_set_and_are_heard_as_no_drug(owner_rows):
    """Heard as their drug while the PFC set was loaded; all three were signed only there."""
    rows = {name: got for name, _, got, _ in owner_rows}
    for drug in OWNER_SPELLINGS:
        assert rows[drug] == set(), (drug, rows[drug])

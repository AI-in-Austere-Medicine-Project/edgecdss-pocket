"""Drug names are spoken as the owner signed them (owner, 2026-12-02): "Use my signed
pronunciation list for speaking as well as hearing ... Where a word has two readings, speak
the first ... What is shown on screen and written to the log stays the correct written name."
"""
import os
import pathlib
import re

import pytest

from engine import words
from engine.session import boot
from model.lexicon import PHONES, VOWELS
from model.lexicon import rows as signed_rows
from voice import say_names
from tools import say_all

ONNX = pathlib.Path(os.getenv("POCKET_PIPER", pathlib.Path.home() / "pocket-web" / "models" / "piper"
                              / "en_US-lessac-low.onnx"))
ROWS = say_names.rows()
NAMES = {w: say_names.ipa(p) for w, p, *_ in ROWS}


def test_every_signed_word_is_spoken_as_its_first_signed_line():
    """Unless the owner ruled it by ear since: the voice only (versed 2026-12-03; pralidoxime,
    atropen 2026-12-05: "Keep my signed hearing lines ... these changes are for speech only")."""
    signed = {}
    for w, phones, _, read in signed_rows():
        if read == "owner 2026-12-12":     # round 4: signed for hearing only; the voice is unchanged
            continue
        signed.setdefault(w, []).append(phones)
    spoken = {w: (re.sub(r"\d", "", p), source) for w, p, source, _ in ROWS}
    assert len(ROWS) == len(spoken) and set(signed) <= set(spoken)
    for w, lines in signed.items():
        said_as, source = spoken[w]
        assert source.startswith("by ear") or said_as == lines[0], w


def test_midazolam_is_said_versed_and_written_midazolam():
    """Owner, 2026-12-03: "change it to simple versed (ver-said)"."""
    assert NAMES["midazolam"] == NAMES["versed"] == "vɚsˈɛd"
    turn = boot().handle("midazolam for fever iv eighty kilos", spoken=True)
    assert turn.written_text == turn.text
    assert turn.text.startswith("No signed dose of midazolam for fever. Signed for: ")


def test_every_line_is_well_formed_and_says_where_it_came_from():
    for w, phones, source, stress in ROWS:
        assert all(part.isalpha() for part in w.split(" ")) and w == w.lower()
        ps = [p for p in phones.split() if p != "|"]
        assert not phones.startswith("|") and not phones.endswith("|") and "| |" not in phones, w
        assert all(p.rstrip("012") in PHONES for p in ps), w
        assert all((p[-1] in "012") == (p.rstrip("012") in VOWELS) for p in ps), w
        assert sum(p.endswith("1") for p in ps) == 1, w              # one main stress
        assert re.fullmatch(r"(signed|by ear) \d{4}-\d\d-\d\d", source), w
        assert stress in ("owner", "proposed"), w


def test_the_phones_as_the_voice_s_symbols():
    assert NAMES["ketalar"] == "kˈɛtəlˌɑːɹ"
    assert NAMES["versed"] == "vɚsˈɛd"
    assert NAMES["atropine"] == "ˈætɹoʊpˌiːn"


def test_the_owner_s_readings_by_ear():
    """Block 1, 2026-12-03: "uh-SEE-tuh-MIN-uh-fen", "uh-DEN-uh-seen", "byoo-preh-NOR-feen",
    "dil-TYE-uh-zem", "ep-ih-NEF-rin", "GLOO-kuh-gon"."""
    assert {w: NAMES[w] for w in ("acetaminophen", "adenosine", "buprenorphine", "diltiazem",
                                  "epinephrine", "glucagon")} == {
        "acetaminophen": "əsˌiːtəmˈɪnəfɛn", "adenosine": "ədˈɛnəsˌiːn",
        "buprenorphine": "bjˌuːpɹɛnˈɔːɹfˌiːn", "diltiazem": "dɪltˈaɪəzˌɛm",
        "epinephrine": "ˌɛpɪnˈɛfɹɪn", "glucagon": "ɡlˈuːkəɡˌɑːn"}


def test_block_2_by_ear():
    """Owner, 2026-12-05: "21A 24B 27A 29B 39A 38A. 32: say the letters "T X A" whenever
    Pocket speaks tranexamic acid. Keep my signed hearing lines for 29, 32 and 39"."""
    assert {w: NAMES[w] for w in ("lidocaine", "naloxone", "olanzapine", "pralidoxime", "atropen",
                                  "asa", "tranexamic acid")} == {
        "lidocaine": "lˈaɪdoʊkˌeɪn", "naloxone": "nælˈɑːksˌoʊn", "olanzapine": "oʊlˈænzəpˌiːn",
        "pralidoxime": "pɹəlˌɪdˈɑːksˌiːm", "atropen": "ˈætɹəpˌɛn", "asa": "ˌeɪ ˌɛs ˈeɪ",
        "tranexamic acid": "tˌiː ˌɛks ˈeɪ"}
    assert NAMES["cyanokit"] == "sˈaɪænoʊkˌɪt"    # block 3: "SYE-an-oh-kit"
    assert NAMES["norepinephrine"] == "nˌɔːɹˌɛpɪnˈɛfɹɪn"           # "to match epinephrine"
    hearing = {(w, p) for w, p, _, _ in signed_rows()}
    assert ("pralidoxime", "P R AE L IH D AA K S IY M") in hearing
    assert ("atropen", "AE T R OW P EH N") in hearing
    assert ("tranexamic", "T R AE N EH K S AE M IH K") in hearing


def test_tranexamic_acid_is_said_t_x_a_and_written_out():
    assert said("tranexamic acid, eye vee. tranexamic.", {"tranexamic acid": "T X A", "tranexamic": "TRX"}) \
        == ["T X A, eye vee.", "TRX."]
    turn = boot().handle("txa iv eighty kilos", spoken=True)
    assert turn.text.startswith("Tranexamic acid, ")


class Voice:
    """Piper's shape: text -> sentences of symbols; every word is its letters."""

    def phonemize(self, text):
        return [list(s.strip()) for s in re.findall(r"[^.?!]+[.?!]?", text) if s.strip()]


def said(text, names=None):
    v = say_names.install(Voice(), names or {"epi": "EPI", "versed": "VERSED"})
    return ["".join(s) for s in v.phonemize(text)]


def test_only_the_name_changes_and_only_as_a_whole_word():
    assert said("Give versed two milligrams, eye vee. Confirm?") == ["Give VERSED two milligrams, eye vee.", "Confirm?"]
    assert said("epinephrine or epi?") == ["epinephrine or EPI?"]
    assert said("epi, epi. versed") == ["EPI, EPI.", "VERSED"]
    assert said("Eighty kilos. Confirm?") == ["Eighty kilos.", "Confirm?"]


def test_the_screen_and_the_log_keep_the_written_name():
    turn = boot().handle("epinephrine", spoken=True)
    assert turn.written_text == turn.text == "Epinephrine or norepinephrine?"
    assert not hasattr(words, "SAY_AS")            # no spelling in the text any more: one place


@pytest.fixture(scope="module")
def piper():
    pytest.importorskip("piper")
    if not ONNX.exists():
        pytest.skip(f"no Piper voice at {ONNX}")
    from piper import PiperVoice
    return PiperVoice.load(str(ONNX))


FRAMES = ["No signed dose for {}.", "{} or ketamine?", "Ketamine or {}?", "Number one. {}.",
          "{}, eye vee, eighty kilos. Confirm?", "{} in ten mils.", "Say {} or ketamine.",
          "{} zero point four milligrams. Zero point four mils of five hundred per ten."]


def test_in_piper_every_name_is_the_owner_s_and_nothing_else_moves(piper):
    plain = piper.phonemize
    assert not set("".join(NAMES.values())) - set(piper.config.phoneme_id_map)
    try:
        say_names.install(piper)
        for w, want in NAMES.items():
            for frame in FRAMES:
                for text in (frame.format(w), frame.format(w.capitalize())):
                    old, new = (" | ".join("".join(s) for s in f(text)) for f in (plain, piper.phonemize))
                    if " " in want:                  # a name said as letters: one span, all of it
                        assert want in new and new.replace(want, "N", 1).count(" ") == old.count(" ") - w.count(" "), (text, new)
                        continue
                    old, new = old.split(), new.split()
                    changed = [(a, b) for a, b in zip(old, new) if a != b]
                    assert len(old) == len(new) and len(changed) <= 1, (text, changed)
                    assert any(x.strip(".,?") == want for x in new), (text, new)
        both = "".join(sum(piper.phonemize("Epinephrine or norepinephrine?"), []))
        assert both.split()[0] == NAMES["epinephrine"] and both.split()[-1] == NAMES["norepinephrine"] + "?"
        assert NAMES["atropen"] in "".join(sum(piper.phonemize("Adult, eye em (AtroPen), page two."), []))
        # routes, numbers, units, procedures and commands: exactly as before
        for n, group, _, spoken in say_all.items():
            if group in ("route", "procedure", "command"):
                assert piper.phonemize(spoken) == plain(spoken)
        for u in words.UNIT_WORDS:
            for x in (1, 0.18, 2.5, 40, 150):
                assert piper.phonemize(words.amount(x, u)) == plain(words.amount(x, u))
        assert piper.phonemize(words.mils(0.4)) == plain(words.mils(0.4))
    finally:
        del piper.phonemize                         # back to the class's own

"""Pocket hears with the model built from the owner's signed pronunciations (owner,
2026-12-01, ADOPTION.md part 3). model/adopted.json names it; the grammar, the device and
install.sh all use that one entry, and the model records the pronunciation file and drug
names it was built from, so a changed grammar/pronunciations.tsv without a rebuild fails here.
"""
import hashlib
import json
import os
import pathlib
import re

import pytest

from model.lexicon import TSV, phrases, rows
from voice import push_to_talk as dev
from voice.hearing_list import ADOPTED, model_fingerprint

ROOT = pathlib.Path(__file__).resolve().parents[1]
GRAMMAR = json.loads((ROOT / "voice" / "hearing_list.json").read_text())
MODEL = pathlib.Path(os.getenv("POCKET_VOSK_MODEL", pathlib.Path.home() / "pocket-web" / "models"
                                / ADOPTED["name"]))
REPO = "https://github.com/AI-in-Austere-Medicine-Project/edgecdss-pocket"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def test_one_entry_names_the_model_and_its_name_carries_its_fingerprint():
    fp12 = ADOPTED["model_sha256"][:12]
    assert ADOPTED["name"] == f"vosk-model-small-en-us-0.15-pocket-{fp12}"
    assert ADOPTED["url"] == f"{REPO}/releases/download/model-{fp12}/{ADOPTED['name']}.zip"
    assert re.fullmatch(r"[0-9a-f]{64}", ADOPTED["zip_sha256"])
    assert "Apache 2.0" in ADOPTED["licence"]


def test_the_grammar_and_the_device_are_for_the_adopted_model():
    assert GRAMMAR["model"] == ADOPTED["name"]
    assert GRAMMAR["model_sha256"] == ADOPTED["model_sha256"]
    assert dev.MODEL.name == ADOPTED["name"]


def test_every_signed_word_is_known_to_the_model():
    assert not {w for w, _, _, _ in rows()} & set(GRAMMAR["not_in_model"])


def test_the_model_hears_every_word_of_the_list_but_two_heard_another_way():
    """Round 4 (owner, 2026-12-12): "txa" is heard by its letters, "intraosseous" by its spellings."""
    assert GRAMMAR["not_in_model"] == ["intraosseous", "txa"]


def test_the_old_am_hash_and_the_dropped_board_script_are_gone():
    """model_am_sha256 was kept "for one release" (FILE_MAP item 5); setup_voice.sh left with the Pi Zero."""
    assert "model_am_sha256" not in GRAMMAR
    assert "setup_voice" not in json.dumps(ADOPTED)


def _model():
    if not MODEL.is_dir():
        pytest.skip(f"no Vosk model at {MODEL}")
    return MODEL


def test_the_installed_model_is_the_adopted_one():
    assert model_fingerprint(_model()) == ADOPTED["model_sha256"]


def test_the_model_was_built_from_the_signed_pronunciations_and_the_drug_names_now():
    built = json.loads((_model() / "POCKET_MODEL.json").read_text())
    assert built["pronunciations_tsv_sha256"] == sha(TSV.read_bytes()), \
        "grammar/pronunciations.tsv changed: rebuild the model (model/build.sh) and adopt it"
    assert built["phrases_sha256"] == sha(phrases().encode()), \
        "the signed drug names changed: rebuild the model (model/build.sh) and adopt it"
    inputs = json.loads((ROOT / "model" / "inputs.json").read_text())
    assert built["inputs"] == {k: v["sha256"] for k, v in inputs.items() if isinstance(v, dict)}

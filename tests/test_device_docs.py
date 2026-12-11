"""The board notes and the ported-test notes point only at what is on main.

GitHub clean-up, items 2.3 and 2.4 (owner, 2026-12-10). #77 moved the Pi Zero
scripts, BOARDS.md and the retired PFC list to tag `pre-v2.0-archive`, so a
step that says "run device/pi-zero/..." can no longer be followed from main.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
RADXA = (ROOT / "device" / "RADXA.md").read_text(encoding="utf-8")
PORTED = (ROOT / "tests" / "ported" / "PORTED.md").read_text(encoding="utf-8")


def _section(text, start, end):
    return text[text.index(start):text.index(end)]


STEPS = _section(RADXA, "## Steps", "## Measured on the ZERO 3W")
FROM_THE_PI = _section(RADXA, "## What changes from the Pi", "## Sources")


def test_the_radxa_steps_run_nothing_that_left_main():
    for gone in ("device/pi-zero/", "BOARDS.md", "setup_voice.sh", "memory.sh",
                 "pre-v2.0-archive", "bluez-alsa-utils"):
        assert gone not in STEPS, gone
        assert gone not in FROM_THE_PI, gone


def test_every_file_and_module_the_radxa_steps_name_is_on_main():
    text = STEPS + FROM_THE_PI
    paths = set(re.findall(r"`((?:device|tools|voice|model|engine)/[\w./-]+\.\w+)`", text))
    modules = set(re.findall(r"python -m ((?:tools|voice)\.\w+)", text))
    assert "device/install.sh" in paths and modules
    for path in paths:
        assert (ROOT / path).exists(), path
    for module in modules:
        assert (ROOT / (module.replace(".", "/") + ".py")).exists(), module


def test_the_radxa_steps_use_the_adopted_hearing_model():
    """install.sh puts the adopted model in models/<name>, not the stock small model."""
    name = json.loads((ROOT / "model" / "adopted.json").read_text())["name"]
    assert "models/vosk-model-small-en-us-0.15 " not in STEPS
    assert "models/$MODEL" in STEPS and "model/adopted.json" in STEPS
    assert name.startswith("vosk-model-small-en-us-0.15-pocket-")


def test_ported_names_its_source_commit_not_a_file_that_left_main():
    first = PORTED.split("\n\n")[1]
    assert "bank/retired/pfc/manifest.json" not in first
    manifest_commit = "0b0af9b"      # edgecdss_commit in that manifest, at the tag
    assert manifest_commit in first

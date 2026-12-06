"""Where the owner's recorded clips are, and what the hearing tests on them do without them
(owner, 2026-12-05): run with them; on the Jetson, where they are kept, fail without them;
anywhere else, skip, and the run ends with a banner (conftest.py) so a green run never hides
the skip. Not a test file; tests/test_owner_clips.py checks it.
"""
import os
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
OWNER = pathlib.Path(os.getenv("POCKET_OWNER_CLIPS", ROOT / "bench-out" / "gate-radxa-usbmic-20261111"))
JETSON_RELEASE = pathlib.Path("/etc/nv_tegra_release")
SKIPPED = "the owner's gate clips are not here"


def on_jetson(release=None) -> bool:
    return (release or JETSON_RELEASE).exists()


def decide(clips: pathlib.Path, jetson: bool) -> tuple:
    """("run" | "skip" | "fail", why)."""
    if (clips / "results.jsonl").exists():
        return "run", ""
    if jetson:
        return "fail", (f"the owner's gate clips are not at {clips}, and this is the Jetson, where they are "
                        f"kept: set POCKET_OWNER_CLIPS to their folder")
    return "skip", f"{SKIPPED} ({clips}; set POCKET_OWNER_CLIPS)"


def banner(skipped: int):
    if not skipped:
        return None
    return (f"{skipped} hearing tests on the owner's voice were SKIPPED: the owner's clips are not here. "
            f"This run did not check hearing on the owner's voice. Set POCKET_OWNER_CLIPS to the clips "
            f"folder (they stay on the Jetson) and run again.")


@pytest.fixture(scope="module")
def owner_clips():
    action, why = decide(OWNER, on_jetson())
    if action == "fail":
        pytest.fail(why)
    if action == "skip":
        pytest.skip(why)
    return OWNER

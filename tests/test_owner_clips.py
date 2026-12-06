"""The hearing tests on the owner's own voice never skip quietly (owner, 2026-12-05, clean-up
PR A): "a loud warning when they skip, and a failure when run on the Jetson without them."

The owner's clips stay on the Jetson by rule (POCKET_OWNER_CLIPS points at them). Elsewhere
(a laptop, the board, a contributor) the four tests skip, and the run ends with a banner
saying so. On the Jetson they fail instead, because the clips belong there.
"""
import pathlib

from tests import owner_clips


def clips(tmp_path) -> pathlib.Path:
    (tmp_path / "results.jsonl").write_text("{}\n")
    return tmp_path


def test_with_the_clips_the_tests_run(tmp_path):
    assert owner_clips.decide(clips(tmp_path), jetson=True)[0] == "run"
    assert owner_clips.decide(clips(tmp_path), jetson=False)[0] == "run"


def test_without_them_on_the_jetson_the_tests_fail(tmp_path):
    action, why = owner_clips.decide(tmp_path / "missing", jetson=True)
    assert action == "fail"
    assert "POCKET_OWNER_CLIPS" in why and "Jetson" in why


def test_without_them_elsewhere_the_tests_skip_and_say_so(tmp_path):
    action, why = owner_clips.decide(tmp_path / "missing", jetson=False)
    assert action == "skip"
    assert why.startswith(owner_clips.SKIPPED)


def test_the_banner_names_how_many_skipped_and_how_to_run_them():
    banner = owner_clips.banner(4)
    assert "4 hearing tests on the owner's voice were SKIPPED" in banner
    assert "POCKET_OWNER_CLIPS" in banner
    assert owner_clips.banner(0) is None


def test_the_jetson_is_recognised_by_its_release_file(tmp_path):
    assert owner_clips.on_jetson(tmp_path / "nv_tegra_release") is False
    (tmp_path / "nv_tegra_release").write_text("# R39\n")
    assert owner_clips.on_jetson(tmp_path / "nv_tegra_release") is True


def test_the_hearing_tests_on_the_owner_s_voice_use_it():
    from tests import test_hearing_fixes as t
    marked = [f for f in vars(t).values() if callable(f) and getattr(f, "__name__", "").startswith("test_")
              and any(m.name == "usefixtures" and "owner_clips" in m.args for m in getattr(f, "pytestmark", []))]
    assert len(marked) == 4

"""The Vosk model's fingerprint covers every file in its folder (owner, 2026-12-01,
ADOPTION.md part 4). A rebuilt graph keeps am/final.mdl byte-identical, so the old check
(am/final.mdl only) passed a grammar made for one model against another. The board's
start-up (voice/push_to_talk.py, voice/autostart.py) and install.sh refuse a
grammar whose model_sha256 is not this folder's: "Hearing is for another model."
"""
import json
import os
import pathlib

import pytest

from voice.hearing_list import ADOPTED

from voice import autostart
from voice import push_to_talk as dev
from voice.hearing_list import WRONG_MODEL, WrongModel, check_model, model_fingerprint, model_id

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODEL = pathlib.Path(os.getenv("POCKET_VOSK_MODEL", pathlib.Path.home() / "pocket-web" / "models"
                                / ADOPTED["name"]))
GRAMMAR = json.loads((ROOT / "voice" / "hearing_list.json").read_text())


def fake_model(d: pathlib.Path) -> pathlib.Path:
    for rel, data in {"am/final.mdl": b"am", "graph/HCLr.fst": b"hclr", "graph/Gr.fst": b"gr",
                      "graph/phones/word_boundary.int": b"1 nonword\n", "conf/model.conf": b"c",
                      "ivector/final.ie": b"ie", "README": b"r"}.items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_bytes(data)
    return d


def test_one_byte_of_the_graph_changes_the_fingerprint_but_not_the_old_am_hash(tmp_path):
    m = fake_model(tmp_path / "m")
    am = (m / "am" / "final.mdl").read_bytes()
    before = model_id(m)
    (m / "graph" / "Gr.fst").write_bytes(b"gR")
    after = model_id(m)
    assert (m / "am" / "final.mdl").read_bytes() == am               # why the old am-only check was blind
    assert after["model_sha256"] != before["model_sha256"]
    assert set(after) == {"model", "model_sha256"}                    # model_am_sha256 gone (2026-12-12)


def test_the_fingerprint_is_the_folder_contents_not_its_place_or_name(tmp_path):
    a, b = fake_model(tmp_path / "a"), fake_model(tmp_path / "elsewhere" / "b")
    assert model_fingerprint(a) == model_fingerprint(b)
    (b / "graph" / "extra.fst").write_bytes(b"")                  # an added file counts
    assert model_fingerprint(a) != model_fingerprint(b)
    a2 = fake_model(tmp_path / "a2")
    (a2 / "README").rename(a2 / "README2")                         # a renamed file counts
    assert model_fingerprint(a) != model_fingerprint(a2)


def test_check_model_refuses_another_model_a_missing_fingerprint_and_no_folder(tmp_path):
    m = fake_model(tmp_path / "m")
    check_model(m, {"model_sha256": model_fingerprint(m)})
    import hashlib
    for grammar in ({"model_sha256": "0" * 64}, {}, {"model_am_sha256": hashlib.sha256(b"am").hexdigest()}):
        with pytest.raises(WrongModel) as e:
            check_model(m, grammar)
        assert str(e.value.code).startswith(WRONG_MODEL)
    with pytest.raises(WrongModel):
        check_model(tmp_path / "none", {"model_sha256": model_fingerprint(m)})


def test_device_refuses_before_loading_anything(tmp_path, monkeypatch):
    m = fake_model(tmp_path / "m")             # not a real model: Vosk would fail if it got there
    g = tmp_path / "vosk_grammar.json"
    g.write_text(json.dumps({**GRAMMAR, "model_sha256": "0" * 64}))
    monkeypatch.setattr(dev, "GRAMMAR", g)
    with pytest.raises(WrongModel) as e:
        dev.main(["--model", str(m), "--out", str(tmp_path / "out"), "--enter"])
    assert str(e.value.code).startswith(WRONG_MODEL)


class _Board:
    def uptime(self):
        return 1.0

    def boot_id(self):
        return "b00710000"

    def clock_synchronized(self):
        return False


def test_autostart_logs_the_refusal_and_stops(tmp_path, monkeypatch):
    m = fake_model(tmp_path / "m")
    g = tmp_path / "vosk_grammar.json"
    g.write_text(json.dumps({**GRAMMAR, "model_sha256": "0" * 64}))
    monkeypatch.setattr(dev, "GRAMMAR", g)
    monkeypatch.setattr(dev, "MODEL", m)
    monkeypatch.setattr(autostart, "ROOT", tmp_path)
    monkeypatch.setattr(autostart, "Board", _Board)
    with pytest.raises(WrongModel):
        autostart.main()
    [log] = list((tmp_path / "bench-out").glob("autostart-*/doses.jsonl"))
    events = [json.loads(line) for line in log.read_text().splitlines()]
    assert [e["event"] for e in events] == ["power_on", "refused"]
    assert events[1]["why"].startswith(WRONG_MODEL)


def test_install_and_setup_check_the_whole_folder():
    for script in ("device/install.sh",):   # the Pi Zero's setup_voice.sh: at tag pre-v2.0-archive
        text = (ROOT / script).read_text()
        assert "check_model(sys.argv[1], g)" in text
        assert 'g["model_am_sha256"] ==' not in text


def test_the_grammar_carries_the_fingerprint_of_the_shipped_model():
    assert len(GRAMMAR["model_sha256"]) == 64
    if not MODEL.is_dir():
        pytest.skip(f"no Vosk model at {MODEL}")
    check_model(MODEL, GRAMMAR)

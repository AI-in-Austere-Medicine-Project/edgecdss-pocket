"""The owner's pronunciations (grammar/pronunciations.tsv) and the model rebuild's inputs
(owner, 2026-12-01, ADOPTION.md part 2). The file is ruled content: 37 words, signed by
the owner as read. The sounds-like column is made from the phones, so the two columns
cannot disagree; a line the owner has not read is refused by the build.
"""
import json
import pathlib
import re

import pytest

from model.lexicon import PHONES, TSV, extra_dic, phrases, problems, respell, rows, unread

ROOT = pathlib.Path(__file__).resolve().parents[1]
SIGNED = set("""acetylsalicylic adenocard amio amiodarone atropen atropine atrovent bicarb
cordarone cyanokit decadron diphenhydramine droperidol epi fentanyl glucagen
hydroxocobalamin inapsine ipratropium ketalar levophed lignocaine midaz narcan norepi
norepinephrine ondansetron pralidoxime protopam proventil rocuronium subutex tranexamic
ventolin versed xylocaine""".split())
BY_EAR = set("acetaminophen adenosine buprenorphine diltiazem epinephrine glucagon".split())   # 2026-12-03
BY_EAR_2 = {"lidocaine", "naloxone", "olanzapine", "cardizem"}                                           # 2026-12-05
# Round 4 (owner, by ear, 2026-12-12): every word of the hearing list the model could not hear,
# but "txa" (heard by its letters) and "intraosseous" (heard by its spellings). All 52 readings right.
ROUND_4 = set("""afib anticonvulsant atro atrop atrov bronchospasm cardioversion emesis epilepticus epistaxis etoh extrapyramidal gluca hydrofluoric hyperk hyperkalaemia hyperkalemia hyperkalemic hypoglycaemia hypotensive hypovolaemia hypovolaemic hypovolemia hypovolemic neonate organophosphate phenobarbital pointes psvt pulseless pvtach rass rvr stemi stridor supraventricular tach torsade torsades toxicologic ttm""".split())


def test_the_file_is_fit_to_build_from():
    assert problems() == []


def test_the_signed_words_each_read_by_the_owner():
    assert {r[0] for r in rows()} == SIGNED | BY_EAR | BY_EAR_2 | ROUND_4
    assert len([r for r in rows() if r[0] in ROUND_4]) == 52
    assert [r[1] for r in rows() if r[0] == "diltiazem"] == ["D IH L T AY AH Z EH M", "D IH L T IY AH Z EH M"]  # TYE said; TEE heard too
    assert [r[1] for r in rows() if r[0] == "lidocaine"] == ["L AY D OW K EY N"]     # owner: "drop the second lido"
    assert [r[1:] for r in rows() if r[0] == "cyanokit"][1] == (
        "S AY AE N OW K IH T", "sy-a-noh-kiht", "owner 2026-12-05")      # "hearing takes both readings"
    assert [r[1:] for r in rows() if r[0] == "glucagen"][1] == (
        "G L UW K AH G AA N", "gloo-kuh-gahn", "owner 2026-12-05")      # "keep both endings"
    assert [r[1:] for r in rows() if r[0] == "epinephrine"][1] == (
        "EH P IH N EH F R IY N", "eh-pih-neh-freen", "owner 2026-12-05")      # hearing only
    assert {r[0]: r[3] for r in rows() if (r[0], r[3]) not in {("epinephrine", "owner 2026-12-05"),
                                                              ("glucagen", "owner 2026-12-05"),
                                                              ("cyanokit", "owner 2026-12-05"),
                                                              ("diltiazem", "owner 2026-12-05")}} == {**dict.fromkeys(SIGNED, "owner 2026-12-01"),
                                            **dict.fromkeys(BY_EAR, "owner 2026-12-03"),
                                            **dict.fromkeys(BY_EAR_2, "owner 2026-12-05"),
                                            **dict.fromkeys(ROUND_4, "owner 2026-12-12")}
    assert "Signed by the owner, Andrew Azelton, 2026-12-01" in TSV.read_text()
    assert "Signed by the owner, Andrew Azelton, 2026-12-05: the readings ruled by ear on 2026-12-03 and 2026-12-05" in TSV.read_text()
    assert "Signed by the owner, Andrew Azelton, 2026-12-12: round 4, all 52 readings right by ear" in TSV.read_text()


def test_the_owner_s_exact_phones():
    got = {(w, p) for w, p, _, _ in rows()}
    for line in ("ketalar K EH T AH L AA R", "narcan N AA R K AE N", "atrovent AE T R OW V EH N T",
                 "hydroxocobalamin HH AY D R AA K S OW K OW B AE L AH M IH N",
                 "atropine AE T R OW P IY N", "epi EH P IY", "bicarb B AY K AA R B"):
        w, p = line.split(" ", 1)
        assert (w, p) in got
    said_two_ways = {w for w, *_ in rows() if sum(r[0] == w for r in rows()) == 2}
    assert said_two_ways == {"amiodarone", "cyanokit", "diltiazem", "epinephrine", "fentanyl", "glucagen", "levophed", "norepinephrine", "versed",
                             "anticonvulsant", "extrapyramidal", "hydrofluoric", "hypovolaemia", "hypovolaemic", "hypovolemia", "hypovolemic", "neonate", "organophosphate", "supraventricular", "torsades"}   # round 4


def test_sounds_like_is_made_from_the_phones():
    assert respell("AE T R OW P IY N") == "a-troh-peen"
    assert respell("B AY K AA R B") == "by-kahrb"
    assert respell("K EH T AH L AA R") == "keh-tuh-lahr"
    assert respell("F EH N T N IH L") == "fehnt-nihl"         # "tn" cannot start a syllable
    assert respell("D EH K AH D R AA N") == "deh-kuh-drahn"    # "dr" can
    assert respell("AE M IY OW") == "a-mee-oh"
    assert all(said == respell(p) for _, p, said, _ in rows())
    with pytest.raises(ValueError):
        respell("AE T R OW P IY N0")


def test_a_typed_sounds_like_or_an_unread_line_is_refused(tmp_path, monkeypatch):
    text = TSV.read_text()
    bad = tmp_path / "p.tsv"
    bad.write_text(text.replace("keh-tuh-lahr", "KET-uh-lar"))
    assert any("ketalar" in p for p in problems(bad))
    bad.write_text(text + "zofran\tZ OW F R AE N\tzohf-ran\t\n")
    assert any("not read by the owner" in p for p in problems(bad))
    with pytest.raises(SystemExit, match="REFUSED"):
        extra_dic(bad)


def test_every_signed_word_is_one_the_model_is_rebuilt_with():
    said = phrases()
    assert "txa" not in said.split("\n")                        # heard by its letters
    words = {w for line in said.splitlines() for w in line.split()}
    assert SIGNED <= words
    assert all(p in PHONES for _, ph, _, _ in rows() for p in ph.split())


def test_a_drug_word_with_no_read_pronunciation_stops_the_build(tmp_path):
    dic, said = tmp_path / "en.dic", tmp_path / "extra.txt"
    dic.write_text("acid AE S AH D\n")
    said.write_text("tranexamic acid\nmysterycillin\n")
    assert unread(dic, said) == ["mysterycillin"]


def test_the_inputs_are_pinned_and_the_build_starts_from_the_shipped_zip():
    inputs = json.loads((ROOT / "model" / "inputs.json").read_text())
    for key in ("model_zip", "compile_package", "kaldi"):
        assert re.fullmatch(r"[0-9a-f]{64}", inputs[key]["sha256"]) and inputs[key]["url"].startswith("https://")
    assert inputs["model_zip"]["url"].endswith("vosk-model-small-en-us-0.15.zip")
    # the build starts from the shipped model, which stays the fallback in model/adopted.json
    adopted = json.loads((ROOT / "model" / "adopted.json").read_text())
    assert (adopted["fallback"]["url"], adopted["fallback"]["zip_sha256"]) == (
        inputs["model_zip"]["url"], inputs["model_zip"]["sha256"])


def test_build_sh_keeps_the_closed_list_and_refuses_what_is_not_read():
    build = (ROOT / "model" / "build.sh").read_text()
    assert "utils/mkgraph_lookahead.sh" in build          # HCLr + Gr: the word list stays at run time
    assert "model.lexicon unread" in build and "model.lexicon extra-dic" in build
    assert "sha256sum -c" in build and "PYTHONHASHSEED=0" in build
    assert not re.search(r"^\s*(sudo|apt|apt-get)\s", build, re.M)    # no system changes

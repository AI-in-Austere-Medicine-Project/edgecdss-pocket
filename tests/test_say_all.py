"""The numbered list of every word Pocket says by name (owner, 2026-11-21):
voice/tools/say_all.py. How a name sounds is grammar/spoken_names.tsv (tests/test_say_names.py).

Owner: "Give me one command on the board that speaks every drug name, route, procedure
name and command word, one at a time, numbered, so I can note the ones that sound wrong.
I will give you the numbers; you fix them with a spoken spelling and I listen again."
Since 2026-12-02 a fix is the name's phones, not a spelling.
"""
from engine.bank import BANK_DIR, load_bank
from grammar.vocabulary import CONTROLS
from voice.tools import say_all

ROWS = say_all.items()


class Speaker:
    def __init__(self):
        self.said = []

    def say(self, text, interrupted=lambda: False):
        self.said.append(text)
        return True


def test_it_lists_every_drug_name_route_procedure_and_command_numbered():
    groups = {}
    for n, group, written, _ in ROWS:
        groups.setdefault(group, []).append(written)
    assert [r[0] for r in ROWS] == list(range(1, len(ROWS) + 1))
    ems = load_bank(BANK_DIR)                         # the one drug list (owner, 2026-11-23)
    assert len(groups["drug"]) == len(ems.signed_drugs | ems.silent_drugs) == 32
    assert len(ROWS) == 325                          # 113, then 212 names with no signed dose
    assert {"narcan", "versed", "txa", "epi", "levophed", "benadryl", "zofran", "bicarb"} <= set(groups["drug name"])
    assert groups["route"] == ["IV", "IM", "IO", "IN", "PO", "NEB"]
    assert groups["procedure"] == ["rapid sequence intubation", "failed airway", "RSI"]
    assert groups["command"] == list(CONTROLS)


def test_the_numbers_stay_the_same_from_run_to_run():
    assert say_all.items() == ROWS
    assert ROWS[0][2] == "acetaminophen" and ROWS[80][2:] == ("IV", "eye vee")


def test_each_word_is_said_numbered_as_pocket_says_it():
    sp, out = Speaker(), []
    say_all.run(sp, say_all.pick(ROWS, only=[1, 31, 81, 89, 113]), pause=0, sleep=lambda s: None,
                print=lambda line, **k: out.append(line))
    assert sp.said == ["Number one. acetaminophen.", "Number thirty-one. sodium bicarbonate.",
                       "Number eighty-one. eye vee.", "Number eighty-nine. R S I.",
                       "Number one hundred and thirteen. what can i say."]
    assert out[2].startswith(" 81. [route] IV  (said: eye vee)")


def test_from_restarts_part_way():
    assert [r[0] for r in say_all.pick(ROWS, start=111)][:3] == [111, 112, 113]
    assert [r[0] for r in say_all.pick(ROWS, start=21, to=23)] == [21, 22, 23]


def test_the_list_shows_how_a_signed_name_sounds():
    assert say_all.sounds_like("atropine") == "a-troh-peen"
    assert say_all.sounds_like("tranexamic acid") == "tee ehks ay"          # owner, 2026-12-05
    assert say_all.sounds_like("acetylsalicylic acid") == "uh-see-tuhl-sa-lih-sih-lihk acid"
    assert say_all.sounds_like("aspirin") == ""


def test_names_with_no_signed_dose_come_last_so_the_numbers_above_never_move():
    assert {r[1] for r in ROWS[113:]} == {"no signed dose"}
    assert {"morphine", "succinylcholine", "propofol", "diprivan"} <= {r[2] for r in ROWS[113:]}
    said = [r[3].lower() for r in ROWS if r[1] in ("drug", "drug name", "no signed dose")]
    assert len(said) == len(set(said))

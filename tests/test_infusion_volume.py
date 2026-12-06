"""Volumes above 60 mL for entries signed as infusions (owner rulings, 2026-12-06).

"Hydroxocobalamin, EMS-113 and EMS-114: yes, give the volume as you showed." (An entry
signed with an infusion time gives its volume even above 60 mL.)
"Dextrose EMS-050, 051, 052: the printed word "infusion" counts. Give the volume and say
"as an infusion"."

So an entry is signed as an infusion when its printed route says "infusion" or it states an
administration time; such an entry gives its volume whatever its size (the signed cap still
holds). Where the printed route says "infusion" and no time is printed, the volume is said
"as an infusion". Any other volume over 60 mL is still refused, as before. Only these six
entries change anywhere in the list: the five ruled on, and EMS-004 (acetaminophen IV, child,
15 mg/kg "over ten minutes"), which the same rule reaches above 40 kg; it was missed from
the list first shown to the owner and is shown before merge.
"""
import pytest

from engine import contracts, vials
from engine.bank import BANK_DIR, load_bank
from engine.session import boot, says_as_an_infusion, signed_as_infusion

BANK = load_bank(BANK_DIR)
CHANGED = {"EMS-004", "EMS-050", "EMS-051", "EMS-052", "EMS-113", "EMS-114"}


def _dose(*phrases):
    s = boot(log=lambda r: None)
    t = None
    for p in phrases:
        t = s.handle(p)
    if t.kind == "readback":
        t = s.handle("confirm")
    assert t.kind == "dose", t.written_text
    return t.written_text


@pytest.mark.parametrize("phrases, said", [
    (["hydroxocobalamin for cyanide poisoning iv eighty kilos adult", "cyanide inhalation known smoke suspected"],
     "Hydroxocobalamin five grams. Two hundred mils of five grams per two hundred. Over fifteen minutes."),
    (["hydroxocobalamin for cyanide poisoning iv child 22 kilos six years", "cyanide inhalation known smoke suspected"],
     "Hydroxocobalamin one thousand five hundred and forty milligrams. Sixty-two mils of five grams per two hundred. Over fifteen minutes."),
    (["hydroxocobalamin for cyanide poisoning iv child 30 kilos ten years", "cyanide inhalation known smoke suspected"],
     "Hydroxocobalamin two thousand one hundred milligrams. Eighty-four mils of five grams per two hundred. Over fifteen minutes."),
    (["hydroxocobalamin for cyanide poisoning iv child 36 kilos twelve years", "cyanide inhalation known smoke suspected"],
     "Hydroxocobalamin two thousand five hundred and twenty milligrams. One hundred and one mils of five grams per two hundred. Over fifteen minutes."),
    (["dextrose for hypoglycemia iv eighty kilos adult", "altered mental status"],
     "Dextrose twenty-five grams. Two hundred and fifty mils of twenty-five grams per two fifty, as an infusion."),
    (["dextrose for hypoglycemia iv child twenty kilos six years"],
     "Dextrose twenty grams. Two hundred mils of twenty-five grams per two fifty, as an infusion."),
    (["dextrose for newborn iv child four kilos zero years", "newborn"],
     "Dextrose four grams. Forty mils of twenty-five grams per two fifty, as an infusion."),
    (["acetaminophen for fever iv child 45 kilos twelve years"],
     "Acetaminophen six hundred and seventy-five milligrams. Sixty-eight mils of one gram per one hundred. Over ten minutes."),
], ids=["004-45kg", "113-adult", "114-22kg", "114-30kg", "114-36kg", "050-adult", "051-20kg", "052-newborn-4kg"])
def test_what_pocket_says(phrases, said):
    assert _dose(*phrases) == said


def test_the_signed_cap_still_holds_above_sixty_mils():
    said = _dose("dextrose for hypoglycemia iv child 36 kilos twelve years")      # 36 g, capped at 25 g
    assert "Two hundred and fifty mils of twenty-five grams per two fifty, as an infusion." in said


def test_a_bolus_over_sixty_mils_is_still_refused():
    kit = {"x": [{"concentration_mg_ml": 1.0, "label": "1 mg / 1 mL"}]}
    bolus = vials.dose_volume(kit, {"drug": "x"}, 61.0)
    assert bolus["volume_ml"] is None and bolus["refusal"] == vials.TOO_LARGE
    assert vials.dose_volume(kit, {"drug": "x"}, 61.0, infusion=True)["volume_ml"] == 61.0


def _over_sixty(e) -> bool:
    for kg in [w / 2 for w in range(4, 73)] + list(range(40, 201, 5)):
        r = contracts.resolve_dose(e, kg)
        if r.get("dose_mg") is None:
            continue
        v = vials.dose_volume(BANK.kit, e, round(r["dose_mg"], 4), contracts.signed_max_mg(e, kg), infusion=True)
        if v["volume_ml"] is not None and v["volume_ml"] > vials.MAX_BOLUS_ML:
            return True
    return False


def test_only_the_five_ruled_entries_change():
    # An entry whose vial is pinned (kit_vial) gives no volume at all (acetaminophen IV, EMS-002, 004).
    assert {e["ems_id"] for e in BANK.entries if signed_as_infusion(e) and e.get("kit_vial") is None
            and _over_sixty(e)} == CHANGED
    said_as_infusion = {e["ems_id"] for e in BANK.entries if says_as_an_infusion(e)
                        and vials.resolve(BANK.kit, e["drug"], e["route"])[0] == vials.RESOLVED
                        and e.get("kit_vial") is None}
    assert said_as_infusion == {"EMS-050", "EMS-051", "EMS-052"}

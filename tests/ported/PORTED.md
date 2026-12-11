# What was ported from EdgeCDSS, and what was not

Source: EdgeCDSS `server/` at commit `0b0af9b` (2026-11-04), the commit the retired PFC list was exported from. That list and its manifest are kept at tag `pre-v2.0-archive`, not on main. The README said "same tests"; this is how far that goes.

**On the EMS list (2026-12-07).** The ported tests now run on the EMS list, not the retired PFC list. A case that used a PFC entry uses the EMS entry with the same unit or rule; the values in a few cases changed with it (mg/kg is diltiazem 0.25 mg/kg, 17.5 mg at 70 kg; micrograms is norepinephrine's 24 mcg push dose). Where no EMS entry has the property (the population-specific entry, the age floor of #65), the case runs on synthetic copies of entries, marked so in the test.

**Code.** `classify_units`, `_limit_mg`, `resolve_dose`, `range_text`, `age_exclusion`, the age band, the population preference, `draw_precision`, `drawable`, `volume_ml` and `resolve_dose_volume` keep their logic. `number_words` is `spoken.py`'s. `tests/test_golden.py` compared them with EdgeCDSS's own output for all 108 PFC entries at 13 weights (1,404 rows); it went with the PFC list (2026-12-07) and is kept at tag `pre-v2.0-archive`. The EMS entries did not come from EdgeCDSS; their independent check is the formulary's printed volume (`tests/test_ems_printed_volume.py`).

**The pre-gate is rewritten, not copied.** `pre_gate()` reads free text and history with regular expressions. Pocket has slots from a closed grammar, so `engine/session.py` keeps its questions and their order, not its code.

| EdgeCDSS tests | Functions there | Here |
|---|---|---|
| `test_dose_units.py` | 21 | Units, refusals, rate, cap: the same cases, on EMS entries (`test_contracts_ported.py`). Drawable table in `test_vials_ported.py`. |
| `test_minimum_dose.py` | 18 | The floor's arithmetic: same cases. Not the signing checks (EdgeCDSS's gate, at export). |
| `test_drug_contracts.py` | 117 | Age floor, band, population, `range_text`. The rest pin the contract file's history, rulings, lints and the RSI cards. |
| `test_drug_concentrations.py` | 62 | Draw precision, resolve, volume. Not the free-text audit, the signing tool, the change log or the vial question (no model output to audit; no vial question in Pocket's grammar). |
| `test_k1_*`, `test_k3_*` | 48 | The arithmetic rulings. Not the card, brief and spoken-brief wording. |
| `test_ask_which_indication.py` | 17 | The live case and the rules, as session phrases (`test_pregate_ported.py`), not verbatim. |
| `test_a39_*`, `test_weight_confidence.py`, `test_fixed_dose_needs_adult.py` | | The behaviour, as session phrases, not verbatim. |

**Not ported, because Pocket's grammar cannot state what they read:** the patient-condition gates: succinylcholine under a P5 condition (A12), depressed-GCS oral route (A4), contraindicated procedures (A6), vitals cautions, pain severity. The RSI, seizure and DCR cards. Everything that checks a model's text (Pocket has no model).

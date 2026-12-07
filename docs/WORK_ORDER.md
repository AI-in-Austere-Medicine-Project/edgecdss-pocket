# Pocket work order

## Rules (owner, 2026-11-20)

1. Only signed entries speak.
2. Every change has a test. The full Pocket test suite must stay fast.
3. One PR per feature. The owner merges.
4. Ask the owner only to sign an entry or to judge something by ear on the device. Decide everything else, and tell the owner after.

## Owner rule (owner, 2026-11-23): provider levels and online medical control

Across the whole EMS list, Pocket ignores provider levels (PL) and online medical control (OLMC). It never gates a dose on them and never says them. If a drug is in the formulary, it is in the system. The signed text keeps every PL and OLMC note, for the record. What is said leaves them out (`engine/session.without_pl_olmc`, `said_indication`):
- a "Provider level:" line is not said;
- a clause naming OLMC is dropped ("Infusion over 10 min; OLMC required." becomes "Infusion over 10 min.");
- "except for OLMC approval" is cut, so the contraindication stands without it;
- a repeat that is only through OLMC is not said;
- "ALS/BLS providers" is left out of a spoken indication or quote.

Weight floors from the dose tables stay.

Pocket has no model, so it has no replays, no validator and no row-by-row rulings.

## Owner's bulk-signature rules (owner, 2026-11-22)

The EMS list was signed by the owner on 2026-11-22; `bank/ems/manifest.json` names these rules. The owner's bulk-signature rules: 1 the numbers as read from the page; 2 a weight table against the per-kg dose: the per-kg dose with its stated maximum, except that a band the table gives no dose ("None", "No IV dose") is a weight floor: Pocket holds below it, "No signed dose at this weight" (14 entries carry `min_weight`, 3 of them from a row that states the limit in words); 3 a card that contradicts itself where no rule picks the number: not signed until the owner rules (four infusion times, ruled: the row's time, the table's disagreement noted); 4 a missing or contradicting strength: milligrams only, no volume, until declared (declared: adenosine 12 mg in 4 mL); 5 naloxone signed with its DRAFT watermark noted; 6 entries Pocket cannot say: signed, silent; 7 the research-prototype notice on everything.

"Fast": the full suite (`python -m pytest -q`) took 105 s on 2026-11-20 (3,045 passed). A PR that makes it slower says why in its description.

The order of the sections is in [ROADMAP.md](ROADMAP.md). Device notes are in [device/RADXA.md](../device/RADXA.md).

## Log

Entries before v2.0, oldest first: this file and `docs/log/` at tag `pre-v2.0-archive` (`git show pre-v2.0-archive:docs/WORK_ORDER.md`). The log from v2.0 is in `docs/log/` (see the last line).

New entries are not added here. Each is its own file in `docs/log/`, named `YYYY-MM-DD-short-name.md` and starting `- YYYY-MM-DD (who): ...`, so two PRs never edit the same lines (owner, 2026-12-05). Read them in name order.

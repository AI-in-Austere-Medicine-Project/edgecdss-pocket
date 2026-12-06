# The formulary's misprints, and what Pocket says instead

The owner's list of 20 lines in the formulary that look like misprints (2026-12-06) is kept outside the repository, for the formulary's maintainer. This table shows, for each line, what the page prints, what Pocket says today (Pocket main, 2026-12-06), and the ruling or declared strength that decides it. `tests/test_misprints.py` pins every answer word for word, so a misprint cannot come back through a re-export or a re-signing. "PDF p." is the page in the compiled formulary PDF.

| # | Card, PDF p. | The page prints | Pocket says | Decided by |
|---|---|---|---|---|
| 1 | Epinephrine, 25 | 500 g band, 1:10,000: 0.5 mL (0.1 mg/kg) | 0.5 kg child, IV arrest (EMS-081): "Epinephrine zero point zero zero five milligrams. Milligrams only, no volume." | Owner ruling 2026-12-06: the per-kg dose (0.01 mg/kg) stands. No 1:10,000 vial is in the kit, so milligrams only. |
| 2 | Fentanyl, 29 | 6 kg, IV/IO/IM: 0.08 mL (the 4 kg row repeated) | 6 kg (EMS-103): "Fentanyl six micrograms. Zero point one two mils of fifty micrograms per mil. Use a one mil syringe." | Owner ruling 2026-12-06: 1 mcg/kg stands. |
| 3 | Hydroxocobalamin, 32 | 2 kg: 8.4 mL (210 mg) | 2 kg (EMS-114): "…one hundred and forty milligrams. Five point six mils of five grams per two hundred. Over fifteen minutes." | Owner ruling 2026-12-06: 70 mg/kg stands. |
| 4 | Hydroxocobalamin, 32 | "15 ml/min using 10 gtts set = rate of 133 gtts/min" (it is 150) | 20 kg: "…Fifty-six mils of five grams per two hundred. Over fifteen minutes." "Why" states no rate. | The row's time ("IV over 15min"). Pocket says no drip rate. |
| 5 | Pralidoxime, 56 | 20–23 kg: 8 mL (400 mg) | 20 kg: "Pralidoxime three hundred milligrams. Six mils of fifty per mil."; 23 kg: 345 mg, 6.9 mL | Owner ruling 2026-12-06: 15 mg/kg stands. |
| 6 | Ketamine, 37 | Pain IV: "None" to 23 kg, then 0.1 mL (10 mg) at 24–36 kg | Under 24 kg: "No signed dose at this weight."; 24 kg: "Ketamine four point eight milligrams. Too small to draw…"; 36 kg: 7.2 mg, 0.07 mL | Owner ruling 2026-12-06: 0.2 mg/kg stands; the signed floor is 24 kg, from the table. |
| 7 | Atropine, 10 | 2 and 4 kg: "0.3 mL / 0.1mg" (0.3 mL is 0.12 mg) | 2 and 4 kg: "Atropine zero point one milligrams. Raised to the signed minimum. Zero point two five mils of zero point four per mil…" | The row's "Min 0.1mg" and the kit's 0.4 mg/mL. |
| 8 | Atropine, 10 | 30–36 kg: 1.3 mL (0.5 mg), as at 24–29 kg | 30 kg: "Atropine zero point six milligrams. One point five mils…"; 36 kg: 0.72 mg, 1.8 mL | Owner ruling 2026-12-06: the row stands; the table's 1.3 mL is a slip. |
| 9 | Diphenhydramine, 21 | PO table: "08.mL"; "10 mL or" cut off | Child, PO: "No signed dose of diphenhydramine for a child." | The pediatric row signs no PO route. |
| 10 | Adenosine, 3 | Header: 100 mg/mL | Adult: "Adenosine twelve milligrams. Four mils of twelve per four."; 10 kg: 2 mg, 0.67 mL | The kit's 12 mg / 4 mL (3 mg/mL), as the rows and the table give. |
| 11 | Calcium chloride, 14–15 | Table: "Concentration = 10mg/1ml" | Adult: "Calcium chloride one gram. Ten mils of one gram per ten…"; 2 kg: 20 mg, 0.2 mL | The kit's 1 g / 10 mL (100 mg/mL), declared by the owner. |
| 12 | Magnesium sulfate, 41 | Header: 5 mg/mL | Adult: "Magnesium sulfate two grams. Four mils of five hundred per mil. Over five minutes." | The kit's 500 mg/mL, declared by the owner. |
| 13 | Pralidoxime, 56 | Table: "Concentration = 30mg.mL" | 2 kg: "Pralidoxime thirty milligrams. Zero point six mils of fifty per mil." | The kit's 50 mg/mL (IM), declared by the owner. |
| 14 | Diphenhydramine, 21 | Header: "1 Tablet = 25mL" | Adult PO: "Diphenhydramine twenty-five milligrams. Milligrams only, no volume." | No tablet is in the kit; Pocket says milligrams. |
| 15 | Dextrose, 18 | First column "500mg" (500 g) | 0.5 kg: "Dextrose zero point five grams. Five mils of twenty-five grams per two fifty, as an infusion." | 1 g/kg (10 mL/kg) and the kit's D10W 25 g / 250 mL. |
| 16 | Amiodarone, 6 | Child: "100cc bag, 60gtts set, 150gtts/min", "over 20min" (it is 40 minutes) | Dose: "…Two mils of fifty per mil. Over twenty minutes." "Why" says "Caution: In 100 cc over 20 min." | The row's time. Owner ruling 2026-12-06: Pocket never speaks a drip rate; "why" logs the signed line in full. |
| 17 | Calcium chloride, 15 | "60 gtts set. Infuse @ 300 gtts/min" under "over 10 Minutes" (it is 20) | Child: "…Four mils of one gram per ten. Over ten minutes." "Why" states no rate. | Owner ruling 2026-11-22: the row's time, 10 minutes. |
| 18 | Magnesium sulfate, 42 | "60 gtts set, then infuse at 600 gtts/min" under "over 5 Minutes" (it is 10) | Child: "Magnesium sulfate one thousand milligrams. Two mils… Over five minutes." Adult "why": "In 100 mL NS over 5 min." | Owner ruling 2026-11-22: the row's time, 5 minutes. Owner ruling 2026-12-06: no drip rate is said, neither the row's 200 gtt/min nor the table's 600. |
| 19 | Ondansetron, 52–53 | Table: 0.3 mL at 6 kg; row: "Only if >6kg" | 6 kg, IV or IM: "No signed dose at this weight." | Owner ruling 2026-12-06: the floor is above 6 kg, as the row prints. |
| 20 | Acetaminophen, 1 | Table: "No IV dose" 2 to 8–9 kg; the row has no floor | 4 and 8 kg, IV: "No signed dose at this weight." | The signed floor, 10 kg, from the table. |

**Drip rates.** Owner ruling 2026-12-06: Pocket never speaks a drip rate, in a dose line or on "why"; it says the time only. Five signed cautions state one, and "why" says each without it:
- EMS-015 (amiodarone, child): "In 100 cc over 20 min." (signed: "… at 150 gtt/min", line 16).
- EMS-144, 145 and 146 (magnesium, adult): "In 100 mL NS over 5 min." (signed: "(200 gtt/min, 10 gtt set)").
- EMS-012 (amiodarone, adult): "Infusion over 10 min." (signed: "…, 60 gtt set wide open").

The signed lines are unchanged in the list, and "why" logs each in full ("Caution as signed: …"). EMS-075 (epinephrine infusion, adult) names a "60 gtt set" with no rate; it is said as signed.

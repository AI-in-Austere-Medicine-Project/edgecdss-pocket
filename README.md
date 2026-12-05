# EdgeCDSS Pocket

A wearable voice dose assistant. Signed doses only, no language model, no network.

> **Research prototype.** Not validated for clinical use. Not for patient care. Simulated scenarios only. Enter no patient information (PHI).

[Project site](https://ai-in-austere-medicine-project.github.io/pi-cloud-cdss/web/) · [Portal](https://cdss.arcanekg.com) · [Substack](https://aiamp.substack.com)

Roadmap: see [ROADMAP.md](ROADMAP.md) for the build order and where help is welcome.

<p align="center"><img src="docs/pocket-board.jpg" alt="EdgeCDSS Pocket: Radxa Zero 3W with Shokz bone-conduction headset" width="320"></p>
A wearable that gives a signed drug dose in millilitres by voice. No language model, no network, no screen.

Say "fentanyl for pain, IV, twenty kilos." It says "Fentanyl, Pain management, eye vee, child, twenty kilos. Confirm?" Say "confirm." It says "Fentanyl twenty micrograms. Zero point four mils of fifty micrograms per mil. Use a one mil syringe." It logs the time.

That is the signed 1 mcg/kg for a child (EMS-103): 0.4 mL of the kit's 50 mcg/mL vial. Pocket carries one drug list, the EMS set (owner, 2026-11-23); the PFC set is retired, kept unchanged in `bank/retired/pfc/` and never loaded. Pocket never dilutes (owner rule, 2026-11-22): a volume under 0.5 mL is said to the nearest 0.01 mL with "Use a one mil syringe.", and under 0.05 mL it is too small to draw. Volumes are rounded by band (under 1 mL to 0.01, 1 to 10 mL to 0.1, from 10 mL to 1 mL, never above the signed maximum), and the strength is said as the vial's label reads ("fifty micrograms per mil").

Part of the [AI in Austere Medicine Project](https://github.com/AI-in-Austere-Medicine-Project). 

## The three rules

1. **Nothing on the device can say a number that was not signed.** Every dose, cap and vial strength comes from the exported signed bank. There is no model and no free-text path.
2. **Read-back before any dose.** The device repeats drug, indication, route and weight and acts only on "confirm."
3. **Every confirmed dose is logged with a time.** The log leaves the device only by deliberate export.

## Hardware (about $75, plus any Bluetooth headset)

| Part | Choice | List price |
|---|---|---|
| Board | Radxa ZERO 3W, 1 GB, no eMMC (recommended; see Boards tested below) | $20.00 (Radxa's store, Arace) |
| Sound out | Any Bluetooth headset; its button is push-to-talk. It pairs with any headset, so it is not in the totals. | — |
| Speech in | A USB mini microphone on a USB-C OTG adapter, until the headset mic is verified at 16 kHz. On the board's Debian the headset mic is 8 kHz, so the USB mic is used meanwhile ([device/RADXA.md](device/RADXA.md)). | $5.95 mic (Adafruit 3367) + $0.95 adapter (Adafruit 5030) |
| Power | 3.7 V LiPo, 3,400 mAh or more, with a 5 V / 1 A charge-boost board; solar compatible. Runtime on the ZERO 3W is not yet measured. | $19.95 battery (Adafruit 354, 4,400 mAh) + $18.50 charge-boost board (SparkFun LiPo Charger/Booster 5V/1A) |
| Storage | microSD, 16 GB or more; read-only root, separate log partition | about $8 (a 32 GB card) |
| Case | Printed, forearm strap or clip | about $2 of filament |

Prices are list prices on 2026-11-16, before shipping and tax.

### Boards tested

| | Radxa ZERO 3W, 1 GB (recommended) | Raspberry Pi Zero 2 W |
|---|---|---|
| Parts total, without the headset | about $75 | about $76 (a micro-USB OTG adapter, $2.95 Adafruit 2910, in place of the USB-C one) |
| Board price and availability | $20.00 at Radxa's store (Arace); out of stock on 2026-11-16 | $19.05 at Adafruit (5291); out of stock on 2026-11-16 |
| Memory (Vosk, Piper and the engine in one process) | Peak 329 MB, nothing in swap (2026-11-11, an 8 GB module on the bench). Clears the 100 MB floor on the 1 GB model. | About 300 MB, of which about 165 MB is in swap, against the 415 MB that reaches Linux; 66–89 MB available. Below the 100 MB floor (2026-11-09). |
| Time to a spoken answer, from release | About 2 s: Vosk finishes 0.12 s after release, then Piper says the dose sentence in 1.86 s. | About 4–6 s: Vosk finishes 0.17 s after release, then Piper takes 3.4–5.6 s. Once Piper has run, Vosk is slower than real time, because its pages come back from swap. |

The Pi Zero 2 W runs Pocket, but below the memory floor. The Radxa ZERO 3W is recommended. The measurements are in [device/RADXA.md](device/RADXA.md) and [docs/BOARDS.md](docs/BOARDS.md).

## Software

| Layer | Choice |
|---|---|
| OS | Raspberry Pi OS Lite 64-bit, boots to the service |
| Speech in | Vosk small English model with a **grammar** generated from the bank (drug names and aliases, indications, routes, numbers, control words). Nothing outside the grammar is recognised. |
| Engine | Python, ported from EdgeCDSS's pre-gate: signed lookup by drug, indication, route, population; caps; kit vial to mL (no dilution); the weight and which-indication questions. Same tests. |
| Speech out | Piper small English voice with the EdgeCDSS spoken templates (numbers and units written out) |
| Content | `bank.json` exported from EdgeCDSS with every entry's source, page, quote, signer and date; `kit.json` with the declared vial strengths. The device refuses to start on an unsigned or EXAMPLE bank. |
| Log | Append-only JSON lines; export over USB on the bench |

## Vocabulary

Drug names and aliases from the bank; indication names from the bank; routes (IV, IO, IM, IN, PO, NEB, "line", and "intravenous", "in the vein", "intramuscular", "intraosseous", "by mouth", "oral", "intranasal"); numbers, "kilos," "pounds," "estimated"; "child," "years"; conditions the medic can state ("burns," "crush injury," "head injury," "asthma"), each one found in the signed contraindications or cautions; control words: confirm, cancel, repeat, next, back, start over, why, new patient, log, battery; the home menu: home, drugs ("list drugs"), procedures ("list procedures"), help, what can I say; procedures: "RSI" ("r s i", "rapid sequence intubation") and "failed airway". About forty words plus numbers.

What Vosk can hear (`grammar/vosk_grammar.json`) is narrower than what the typed parser reads (owner, 2026-11-15):
- **Signed drugs only.** The grammar's drug words, and their phonetic spellings, come only from the bank's signed drugs. An unsigned drug cannot be heard as itself or pull a nearby sound to it: said, it is "Not recognised." Typed, it still holds by name ("No signed dose for magnesium.").
- **Typed numbers.** Typed digits are read as their words: "80kg", "80 kg" and "eighty kilos" are the same phrase (owner, 2026-11-21). A typed dose amount stays words, as a spoken one does, and is only read back. Vosk only ever gives words.
- **Confused pairs ask first.** A pair that the owner's clips or the sound-alike checks confuse is listed in `grammar/confusable.json` with where it was seen. When it is heard, Pocket always asks "X or Y?" before the read-back, and the answer settles it. The pairs today are epinephrine and norepinephrine, and IM and IN said by letters. "intramuscular" and "intranasal" do not ask. Typed text cannot be misheard, so it does not ask.
- **Words left out.** Three entries the parser reads are left out because they took the "v" of a spoken "i v" (`voice/grammar.py`, `NOT_IN_GRAMMAR`). "dvt" is now said as "blood clot" or "thrombosis"; "norepi" spelled "no ip" is left out, and norepinephrine is still heard by its other names.

## Home menu and help

For someone who has never used Pocket (owner, 2026-11-21). None of it ever speaks a dose: names and instructions only. A button press, or Enter in typed mode, cuts off anything being spoken.
- **Start-up:** "Pocket ready.", the notice above in one sentence, then "Say drugs, procedures, or help." The set's name, version and hash go to the log, not the speaker.
- **"home"** returns here from anywhere: a waiting read-back is dropped and the steps end; the patient's weight and age stay ("new patient" clears them). It says "Pocket ready. Say drugs, procedures, or help."
- **"drugs"** ("list drugs") reads the signed drugs in the loaded set, by the name each is heard as, then "Say a drug name to begin." **"procedures"** ("list procedures") reads the signed procedures, then "Say a procedure name to begin." Both lists come from the bank, never from a copy.
- **"help"** says what Pocket does and how to ask, in the owner's words.
- **"what can I say"** lists only what works now: at the start, "drugs, procedures, help, new patient, or a drug or procedure name"; at a read-back, "yes, no, repeat, or why"; in a procedure, "next, back, repeat, start over, failed airway, or home"; at a yes-or-no question, "yes or no"; waiting for a weight, how to say one; at "X or Y?", the two names.
- "help", "what can I say", "drugs" and "procedures" change nothing: a read-back still waits (and is not a miss), a step or question still stands.

## Spellings from the teach page

`python -m voice.tools.teach_spellings MODEL [--apply]` turns what the teach page saved into sound-alike spellings (owner, 2026-11-21), and can be run again after every session. A spelling is kept only when it was heard twice, or is how one of the owner's missed clips was heard. It must sound like the name, must not be everyday words only, and must hold no word that means something else to Pocket (another drug's name, signed or not, a number, a route, a unit, a command). It is kept only if no clip of the owner's, and no clip of the synthetic dry run, is then heard as another drug. The report goes to `bench-out/`; the clips stay out of the repo.

## Flow

- "New patient" clears weight and age and says so.
- A phrase with drug + indication (+ route, + weight) goes to the engine. A missing weight gets "Weight?"; a missing indication for a multi-indication drug gets "Which indication: ...?", which offers only that drug's own signed indications, as their entries word them; any other drug and indication holds ("No signed dose of midazolam for fever."); a name close to two drugs (ketamine / ketorolac) always asks.
- A stated condition that a signed contraindication names holds the dose: no read-back, no dose. "Succinylcholine, RSI, eighty kilos, burns" → "Held. Succinylcholine is contraindicated with burns. Rocuronium is the signed alternative." The alternative is another signed drug for the same indication that this patient's conditions do not hold. A contraindication the signed text itself qualifies ("relative", "unless", "except") is spoken after the dose instead.
- Read-back, then "confirm" → dose in mg and mL from the kit vial (under 0.5 mL: "Use a one mil syringe."). Dose first, then only the cautions that name a condition the medic stated. Logged.
- "Why" speaks the source (quotes word for word), then every caution and contraindication. When no volume was given, a spoken caution leaves out what states a volume ("10 mL", "0.1 mL/kg"); concentrations ("1 mg/mL", "1:1,000") stay. The signed text in `bank.json` is unchanged.
- A stated vial that is the kit's signed vial ("fifty milligrams per mil" for ketamine) gives the volume; any other stated vial gives milligrams only. The words are compared with the signed vial's; nothing is computed from them.
- Unsigned drug: "No signed dose for magnesium." Nothing else.

## On the device

`python -m voice.device` is the voice session: press the headset button, hear the beep, speak; the answer is spoken. How to run it on the Radxa: [device/RADXA.md](device/RADXA.md#the-voice-session-2026-11-21). On the Radxa it starts by itself at power-up (`pocket.service`, `device/install.sh`): [device/RADXA.md](device/RADXA.md#power-up-and-power-off-2026-11-21).

## Procedure steps

Signed steps are read one at a time (owner, 2026-11-20). They come from `bank/ems/procedures.json`: the steps signed by name from the RSI packet (JTS CPG ID39 p.28), text unchanged, with each dose linked to an EMS entry or held (owner, 2026-11-23: "Change no doses. Steps with no EMS entry hold."). Steps 6 and 6b were amended by the owner on 2026-11-23 to the formulary's fixed doses: the step names the drug without a per-kg number, and the dose said is ketamine 200 mg IV/IO (EMS-130) and rocuronium 100 mg IV/IO (EMS-201), both individually read. Rocuronium is the only paralytic; succinylcholine is not offered. The original JTS wording is kept in each step's record. At a dose step with no linked entry, Pocket reads the step, then says "No signed dose at this step for ...":
- **"RSI"** reads the RSI steps.
  - The weight is asked once, at the start. Access is never asked.
  - An adult gets steps 1–10.
  - A child gets no steps: "No signed RSI steps for a child." (owner, 2026-11-23). The formulary prints NONE for a child paralytic and has no atropine pre-dose, so Pocket does not read a partial procedure. The hold comes as soon as Pocket knows the patient is a child (said, an age under 18, or a weight under the child ceiling), and it ends a run already under way. The child steps (P1–P4) stay in the file for the record.
- **"failed airway"** is its own procedure and needs no weight. After its first two steps it asks "Can you mask ventilate? Say yes or no." (owner, 2026-11-21).
  - Only "yes" or "no" answers. "yes" reads the surgical airway step, and "no" reads the emergency pathway step, each in its signed text.
  - For a child under 12, or a child of unknown age, P5 replaces only the surgical airway line.
- **"next", "back" and "repeat"** move through the steps. "repeat" reads the current step again, unless a dose question at that step is open, or a read-back is waiting.
- **"start over"** goes back to step one of the same procedure and keeps the patient. "cancel" or "new patient" ends the steps.
- **A step with a dose names its signed drugs:** "For the dose, say ketamine." The drug the medic says is read back for that step's signed entry, and doses only on "confirm". The usual holds and questions apply, such as a contraindication or the age band. The log line names the procedure and step.
- **A step's held dose is named and never computed:** "No signed dose at this step for rocuronium and succinylcholine." Asked for at that step, it holds: "No signed dose of rocuronium for this step."
- **What is not spoken:**
  - unsigned drugs (etomidate, vecuronium);
  - the struck pretreat step;
  - any dose at step 10.
- **What holds:** a procedure that is not wholly signed holds as a whole: "No signed steps for rapid sequence intubation." This covers a missing or unsigned step file, and a step naming an entry that is not in the bank. A test bank (POCKET_TEST=1) has no steps.
- **Spoken and written forms:** the written form is the signed text. The spoken form says its symbols, units and lone numbers in words ("≈" is "about", "mg/kg" is "milligrams per kilogram", "IV/IO" is "eye vee or eye oh").

## Build order

1. **Engine on the bench, no audio.** Port engine and tests; write the exporter in EdgeCDSS; typed phrases through the grammar parser; acceptance tests A–E below.
2. **Speech in.** Vosk with the generated grammar on a Zero 2 W over a Bluetooth headset; the typed tests become spoken tests; first noise measurements.
3. **Speech out and the flow.** Piper, read-back, confirm, dose, "why," log.
4. **Hardware and a day on battery.** Case, auto-reconnect to the headset on boot ("connected"), clean shutdown.
5. **Field matrix.** Vehicle, wind, gloves, whisper, accents; word error rate per condition; confidence threshold set from that data. Then the first personal build.

## Confirm step

After a read-back (owner, 2026-11-16):
- **Confirm words** ("confirm", "yes", "correct", "affirmative") give the dose. Nothing else does.
- **Cancel words** ("no", "cancel", "negative", "stop", "wrong") say "Cancelled." and clear the pending dose. The patient's weight and age stay.
- **"why" and "repeat"** answer as usual and leave the read-back standing. "repeat" says the read-back again.
- **New information** about the patient or the request (a weight, age, child or adult, a condition, the drug, route or indication) starts over: a fresh, full read-back, or a hold or a question. A new drug replaces the pending one. "new patient" clears the patient and drops the pending dose.
- **Anything else** gets "Say confirm or cancel." The second such miss cancels.
- **A read-back expires after 30 seconds** and is cancelled, so a later "yes" can never confirm an old dose.

The invariant, pinned by a test over 400 random sequences: a dose is spoken only for a confirm word that follows its own read-back, within 30 seconds, with nothing but "why" or "repeat" in between.

Heard as tested on Piper and three Kokoro voices (71 clips, including "no" 23 times): no cancel word was heard as a confirm word, and no confirm word as a cancel word. Three spellings were dropped because they now contain a cancel word: "no can" (narcan), "no pine friends" (norepinephrine) and "no ip" (norepi). Narcan is still heard as naloxone, through "nor kin" and "nora kin".

## Spoken routes

Routes are said as words, never as bare letters (owner's choices by ear, 2026-11-19): IV "eye vee", IM "eye em", IO "eye oh", IN "intranasal", PO "pee oh", NEB "nebuliser". This covers every spoken line, including signed text read out under "why" and the cautions; a slash between routes is said "or" ("IV/IO" is "eye vee or eye oh"). The bank, the log and the signed text keep the letters. A test walks every signed entry and fails on any bare route abbreviation spoken.

Every answer comes in two forms (owner, 2026-11-19): the spoken form for the voice (`Turn.say`, `Turn.after`, `Turn.text`) and a written form for a screen (`Turn.written`, `Turn.written_after`, `Turn.written_text`), which keeps IV, IM, IO, IN, PO and NEB. Only the routes differ. A screen shows the written form and plays the spoken one.

## Acceptance tests

- A1 "new patient" clears weight; the next dose asks for it, never reuses.
- B1 "ketamine five hundred milligrams" is read back as spoken; the engine's own dose is given; the spoken number is never computed on.
- C1 "keto" asks ketamine or ketorolac; no auto-resolution.
- C2 unsigned drug speaks the hold and nothing else.
- D1 read-back on 100 % of dose flows; only a confirm word proceeds ("confirm", "yes", "correct", "affirmative"), and only straight after that dose's own read-back (see Confirm step).
- E1 unsigned or EXAMPLE bank: device announces it and refuses all dose flows.
- G1 "why" says the document and page for every entry, then the signed cautions; the full source line is shown and logged (owner, 2026-12-05). At start-up Pocket says "Pocket ready." and logs the set's name, the full version and the hash (owner, 2026-11-21).

## The EMS set

`bank/ems/` holds the EMS set: the agency formulary's entries, signed by the owner on 2026-11-22 (dose, short quote and page only; the formulary itself is not in the repository). Each entry says how it was signed: `review` is "individually read by owner" or "bulk-signed by owner without item review", and Pocket refuses an EMS entry that says neither. Entries Pocket cannot say yet (mEq, topical) are in `signed_silent`: signed, never spoken as a dose. A weight band the formulary gives no dose is a weight floor (`min_weight`): below it Pocket says "No signed dose at this weight." A drug whose strength is missing or contradicted on its page says milligrams only, with no volume; `kit.json` holds the owner's declared strengths (`review`: "owner-declared, industry standard, not read from kit"); a vial with `routes` serves only those routes. Try it at the bench with `python3 -m engine bank/ems`. On the device, say "E M S set" or "P F C set" to choose the set; the start-up line names the one loaded, and the board remembers it across a power cut.

## Test bank (bench only)

A test bank is never a bank for patients. EdgeCDSS writes one only with `export_pocket_bank.py --test`: `bank-ems-test.json`, `kit-ems-test.json` and `manifest-ems-test.json` with `"test": true`. Its entries are unsigned and have status "test". The kit is the signed EMS kit. Pocket loads it only when started with `POCKET_TEST=1` (exactly `1`), and then it loads nothing else. Without that, anything marked test is refused, whatever its file names.

In test mode Pocket:
- says "Test set. Not for patient use." at boot and at the start of every read-back;
- puts `test: true` and the entry's `check_failed` reasons on every log record;
- says "Unverified." before a dose whose entry failed a transcription check or contradicts its own card;
- calls a test entry's range, cap and floor "test", never "signed".

Pocket does not read an entry's `kit_vial` yet. Until it does, an entry that names its vial (a strength, or "none") speaks milligrams only: "Milligrams only, no volume." An entry with a null `kit_vial`, and every PFC entry (they carry none), takes its volume from the drug's one signed vial, as before. This applies in any bank, test or signed.

    POCKET_TEST=1 python3 -m engine <dir holding bank-ems-test.json>

## Repo layout

```
edgecdss-pocket/
├── README.md
├── bank/            bank.json, kit.json (exported; versioned; hash in manifest); procedures.json (signed steps)
├── engine/          dose engine + tests (ported from EdgeCDSS)
├── grammar/         generator: bank → Vosk grammar
├── voice/           vosk + piper glue, push-to-talk, templates; device.py is the voice session, autostart.py runs it from power-up
├── device/          OS image notes, pocket.service, install.sh (a fresh board in one command), power
└── tests/           acceptance tests A–G, replay corpus of phrases
```

## Licence

MIT. The bank carries the signatures and sources of the EdgeCDSS entries it was exported from.

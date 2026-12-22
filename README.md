# EdgeCDSS Pocket

A wearable voice dose assistant. Signed doses only, no language model, no network.

> **Research prototype.** Not validated for clinical use. Not for patient care. Simulated scenarios only. Enter no patient information (PHI).

[Project site](https://ai-in-austere-medicine-project.github.io/pi-cloud-cdss/web/) · [Try it](https://cdss.arcanekg.com/pocket) · [Substack](https://aiamp.substack.com)

**Proof of concept.**

## What Pocket is

Pocket is a voice dose assistant that runs offline on a $75 board. You say the drug, the use, the route and the patient. Pocket reads the request back, and after you say "confirm" it says the signed dose in milligrams and millilitres. There is no language model: two small neural networks hear and speak, and plain code finds the dose.

## Example

Say "fentanyl for pain, IV, twenty kilos." It says "Fentanyl, Pain management, eye vee, child, twenty kilos. Confirm?" Say "confirm." It says "Fentanyl twenty micrograms. Zero point four mils of fifty micrograms per mil. Use a one mil syringe."

That is the signed 1 mcg/kg for a child (EMS-103): 0.4 mL of the kit's 50 mcg/mL vial.

A condition that a signed contraindication names holds the dose, with no read-back. Say "ketamine for rsi iv eighty kilos hypertension." It says "Held. Ketamine is contraindicated with uncontrolled hypertension." A hold says why it held and stops; it never names another drug (owner, 2026-12-07).

## v2.0 goals

1. Show that a $75 offline board can give signed medication doses by voice, with no language model.
2. One drug list from a published EMS formulary, every entry signed and traced to its page.
3. Understand a clinician's everyday words, and read back before any dose.
4. A web page anyone can try by tap, type or voice.
5. Gather beta feedback to shape the field units in v2.1.

## Try it

**[cdss.arcanekg.com/pocket](https://cdss.arcanekg.com/pocket)**: the same code as the board, on a small server. Tap, type or talk.

## What it knows

| | |
|---|---|
| Drugs | 29 |
| Entries Pocket can say | 178 |
| of these, signed individually, read entry by entry | 65 |
| of these, signed in bulk, against written rules | 113 |
| Signed but silent (not in the 178; Pocket cannot say them yet) | 28 |
| Procedures | 2: RSI (adult) and failed airway |
| Words it can hear | 558 |

The counts above are of the 178 entries Pocket can say. The list's manifest (`bank/ems/manifest.json`) counts all 206 signed entries, the 28 silent ones included: 69 read individually and 137 signed in bulk.

Every entry comes from a published EMS agency medication formulary and names its page. RSI and failed airway steps come from Joint Trauma System guidelines. These sources are used for research and testing only.

## How it works

**Hears** (Vosk) › **Rulebook** (signed doses, plain code) › **Speaks** (Piper)

- **AI.** No chatbot. Two small neural networks: one hears, one speaks. Plain code does the rest, so it cannot invent a dose.
- **Hearing.** Vosk. It hears only Pocket's own 558 words. Anything else is "Not recognised".
- **Doses.** 178 entries for 29 drugs from a published EMS formulary. Procedure steps from Joint Trauma System guidelines. Each is signed by a clinician against its source page. Same request, same answer.
- **Read-back.** Pocket repeats the request and waits for "confirm". A mishearing shows before any dose.
- **Voice.** Piper. It reads the finished line and adds nothing.
- **Offline.** The device needs no internet. About $75 in parts.
- **Power.** About 2 W at rest and 4.5 W answering, measured on one unit.

Hardware and set-up: [device/RADXA.md](device/RADXA.md). What each file does: [docs/FILE_MAP.md](docs/FILE_MAP.md).

## Known limits

- Hearing is tested mostly on synthetic voices and one clinician's recordings, in a quiet room. It has not been measured in noise, wind or a vehicle.
- The headset microphone is 8 kHz on the board, so a USB microphone is used for now.
- Battery runtime is not yet measured.
- 28 signed entries are silent: doses in mEq, topical and sublingual doses, and some weight bands.
- Tablets are said in milligrams only. Pocket does not dilute.
- An entry that names its own vial is said in milligrams only, with no volume, until Pocket reads the entry's vial.
- RSI holds for a child: the formulary has no child paralytic.
- Pocket understands nine stated conditions, and any other condition word stops the request ("Not recognised."). "A fib" is not yet heard.
- No field evaluation yet.

## What is next: v2.1

The full roadmap: [docs/ROADMAP.md](docs/ROADMAP.md).

- Field units built from beta feedback.
- Hearing measured in noise, and a microphone and earpiece chosen from that data.
- A full shift on battery, in a rugged case.
- A written field-evaluation protocol run with clinicians.

## Earlier versions

Everything before v2.0 (the retired drug list, the Pi Zero scripts, the work log) is kept at the tag [`pre-v2.0-archive`](https://github.com/AI-in-Austere-Medicine-Project/edgecdss-pocket/tree/pre-v2.0-archive).

## Licence

MIT. Part of the [AI in Austere Medicine Project](https://ai-in-austere-medicine-project.github.io/pi-cloud-cdss/web/).

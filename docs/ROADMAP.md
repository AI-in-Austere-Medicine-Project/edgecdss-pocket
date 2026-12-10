# Pocket roadmap

Pocket is a voice dose assistant for austere medicine. This roadmap sets the order of work. Each section is a self-contained piece with its own issue, so someone can pick one up without needing the rest.

The targets in the "Done when" column are working targets and may be tightened as results come in.

## v2.0 (current)

- One drug list from a published EMS formulary: every entry signed and traced to its page, read back before any dose.
- A clinician's everyday words for drugs, uses, routes and patients.
- RSI (adult) and failed airway, read one step at a time.
- A web page anyone can try by tap, type or voice: [cdss.arcanekg.com/pocket](https://cdss.arcanekg.com/pocket).
- Runs offline on a Radxa ZERO 3W, about $75 in parts. Speech needs a USB microphone today.

## v2.1 (next)

- Field units shaped by beta feedback from v2.0.
- Headset audio: a headset or Bluetooth microphone in place of the USB microphone.
- Updates over a phone hotspot.
- Field mode: saved speech for lower power.
- Hearing measured in noise, and a microphone and earpiece chosen from that data.
- A full shift on battery, in a rugged case.
- A written field-evaluation protocol run with clinicians.

## Sections

| # | Section | Status | Done when | How to help |
|---|---------|--------|-----------|-------------|
| 1 | **[Drug and voice system](https://github.com/AI-in-Austere-Medicine-Project/edgecdss-pocket/issues/11).** Signed doses by voice, with read-back and confirm. | Done in v2.0 for one EMS list; beta feedback in v2.1 | Every signed drug can be asked for by voice by several different speakers, and no recording is heard as a different drug. "Confirm" and "cancel" work at the read-back. The EMS drug list is reviewed and signed. | Try the web page and flag anything misheard or clinically wrong. Record the word list on the teach page. |
| 2 | **[Sound in noise](https://github.com/AI-in-Austere-Medicine-Project/edgecdss-pocket/issues/12).** Hearing and speaking clearly in vehicles, wind and with gloves on, through a headset. | v2.1 | Word error rate is measured per condition. A headset or Bluetooth microphone and an earpiece are chosen from that data, and the confidence threshold is set from it. | Test microphones and headsets in real noise. Audio and signal-processing experience is welcome. |
| 3 | **[High-risk procedures](https://github.com/AI-in-Austere-Medicine-Project/edgecdss-pocket/issues/13).** Step-by-step read-out, starting with rapid sequence intubation. | In v2.0: RSI (adult) and failed airway are read by step; not yet run in scenarios | RSI is read one step at a time with "next," "back" and "repeat," with each dose computed for the patient at its step. It has been run in scenarios. The same reader then takes other signed procedures. | Clinical review of procedure steps against their sources. Scenario testing. |
| 4 | **[Rugged box and power](https://github.com/AI-in-Austere-Medicine-Project/edgecdss-pocket/issues/14).** The smallest enclosure that survives field use. | v2.1 | Runs a full shift on battery, charges while running, speaks its battery level and shuts down cleanly. A field mode with saved speech lowers the power drawn. USB charging is the main supply, with an optional fold-out solar panel. | Enclosure design, 3D printing, power electronics. |
| 5 | **[Field evaluation](https://github.com/AI-in-Austere-Medicine-Project/edgecdss-pocket/issues/15).** Structured testing with clinicians. | v2.1 | A written protocol is run with a group of clinicians. Hearing accuracy, time to a dose compared with manual calculation, and errors caught at the read-back are measured and published. | Take part as a tester. Help with study design and analysis. |
| 6 | **[Drug lists others can edit](https://github.com/AI-in-Austere-Medicine-Project/edgecdss-pocket/issues/16).** A way for another service to enter and sign its own doses. | Not started (one signed list loads today) | Doses can be entered without a programmer. Every entry requires a source and a named signer and passes automatic checks. A second clinician reviews it. Each list has a version, the device announces it and refuses anything unsigned, and an update reaches the device over a phone hotspot. | Form and tool builders. Pharmacists and medical directors to shape the signing workflow. |
| 7 | **[The record](https://github.com/AI-in-Austere-Medicine-Project/edgecdss-pocket/issues/17).** Timers and an exportable log. | Not started (doses are logged) | Timers such as tourniquet time run and announce themselves. The log of doses and procedures can be exported for review. | Clinicians to say what a useful record contains. |
| 8 | **[Governance for sharing](https://github.com/AI-in-Austere-Medicine-Project/edgecdss-pocket/issues/18).** What is said and checked before others rely on the device. | Not started | A clear statement of responsibility for doses entered by others, a regulatory read before wider distribution, and a licence check on every component. | Regulatory, governance and legal experience. |

## Rules that apply to every section

Pocket only speaks a dose that a named clinician has signed against its source. There is no language model on the device. Every dose is read back and confirmed before it is spoken. Every fix starts with a failing test. Pocket is a research prototype, not validated for clinical use and not for patient care.

## Getting involved

Code and build notes: github.com/AI-in-Austere-Medicine-Project/edgecdss-pocket. Updates: aiamp.substack.com.

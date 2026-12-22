# File map

Every file in edgecdss-pocket, as of Pocket main `0013df3` (2026-12-06), with clean-up PR C. First made at `11370bc` (2026-11-24) as a map only; brought up to date on 2026-12-05 for the hearing-model build, the signed pronunciations, the spoken names and the adopted model. Nothing was moved; a new layout is proposed separately and nothing moves until you approve it. `tests/test_file_map.py` fails if a file is added or removed without this map being updated.

## How to read it

**Made by**
- *hand*: written and edited by a person.
- *generated*: written by a program, which is named. Do not edit it by hand; run the program again.
- *unused*: nothing runs it any more.

**Used by**
- **S**, the device service: what the board runs from power-up (`pocket.service` → `voice/autostart.py`).
- **I**, the install script: `device/install.sh` copies, runs or checks it.
- **W**, the web page pin: the portal's `/pocket` and `/pocket/teach` pages import or read it from the pinned checkout.
- **T**, the tests.
- **H**, run by hand: a tool or document a person runs or reads.

✍ marks **signed or ruled content**: files that hold what you signed or ruled on. Change these only with your signature or ruling.

---

## Top level

| File | What it does | Made by | Used by |
|---|---|---|---|
| `README.md` | The front page: the three rules, the hardware, how to install, the vocabulary, a worked example. ✍ The three rules are yours. | hand | H, T (`test_readme*.py` check its header and worked example) |
| `LICENSE` | MIT licence for the code. | hand | H |
| `pytest.ini` | Tells the test runner the three test folders and to import from the repo root. | hand | T |
| `conftest.py` | Ends a test run with a loud banner when the hearing tests on your voice were skipped (your clips not here). | hand | T |
| `CLAUDE.md` | The short rules every Claude Code session here follows. | hand | H |
| `.claude/settings.json` | Sets the session model, asks first before a release or a force push, and denies reading .env files. | hand | H |
| `pocket_portal.py` | **The one module the web portal imports** (clean-up PR C): the list, the engine session, the start-up line, the tap menu and each question's choices (API 2, 2026-12-06), the word lists (drug names, routes, procedures, commands), the dry-run misses, the grammar file, hearing and the signed name voice, and for EdgeCDSS v6's router (API 4, 2026-12-13) the drugs a free-text turn names, its dose-request shape and a category's signed uses (no doses). Renaming Pocket's other files cannot break the web page; changing this one means changing the portal too (`API_VERSION`). The drug dry run and the words dry run take their lists from it. | hand | W, T (`test_pocket_portal.py`), H (the dry-run tools) |
| `.gitignore` | Keeps out of the repo: caches, `bench-out/` (recordings, including your clips), `models/`, `replay-out/`. | hand | everything (git) |

## `bank/`: the signed drug list and procedures

The only drug content Pocket can speak. Nothing else in the repo holds a dose.

### `bank/ems/`: the one drug list in use (owner, 2026-11-23)

| File | What it does | Made by | Used by |
|---|---|---|---|
| `bank.json` | ✍ **The drug entries.** 178 signed entries for 29 drugs: dose, route, indication, population, weight floor, cap, cautions, and the page and quote from the formulary. Also lists the entries signed but silent (28) and the rows with no signed dose (166). Each entry records how it was signed: individually read (69) or bulk-signed without item review (137); 23 were marked read after the dose check and its rulings (2026-12-06), when "fent" also left fentanyl's aliases. | generated: EdgeCDSS `export_pocket_bank.py`, then signed by `~/formulary/ems_full/sign_bulk.py` (kept outside the repo) | S, W, T |
| `kit.json` | ✍ **The vials.** 26 vials (drug, strength, volume) that a volume in mL may be worked out from, plus the four strengths you declared as the standard product (owner-declared, not read from the kit). | generated (as above), with your declarations | S, W, T |
| `manifest.json` | ✍ **The signature record.** Who signed and when, the counts, the EdgeCDSS commit the list came from, and fingerprints (sha256) of `bank.json` and `kit.json`, so Pocket refuses a list that was changed after signing. | generated (as above) | S, W, T |
| `procedures.json` | ✍ **The signed procedures.** RSI and failed airway: every step's text, order, branches and dose links. Also your rulings Q1–Q10, struck and unspoken steps, the dated amendments (6 and 6b at fixed doses with the original JTS text kept), and the child hold ("No signed RSI steps for a child."). | hand (edited only to carry a signature or ruling) | S, W, T |

## `device/`: setting up the board

| File | What it does | Made by | Used by |
|---|---|---|---|
| `install.sh` | One command that sets up a fresh Radxa. It installs packages and Bluetooth audio, sets up Python with Vosk (hearing) and Piper (speaking), downloads and checks the models, pairs the speaker, makes the card safe to lose power, checks that the grammar matches the model and the drug list, and starts Pocket at boot. | hand | I (it *is* the install), T |
| `pocket.service` | The instruction to the board's start-up system to run Pocket at power-up and restart it if it stops. | hand (install fills in the user and home folder) | I, S, T |
| `pocket-wifi-up` | A small script that joins the saved Wi-Fi if the board has not (the hidden network is otherwise slow or never found). Pocket itself needs no network. | hand | I, T |
| `pocket-wifi-up.service` | Runs the Wi-Fi script once. | hand | I, T |
| `pocket-wifi-up.timer` | Runs the Wi-Fi script every 30 seconds. | hand | I, T |
| `RADXA.md` | Board notes: which board and image, setup steps, what was measured (memory, hearing on your voice), the voice session, how each word is said, and power-up and power-off. | hand | H |

## `docs/`

| File | What it does | Made by | Used by |
|---|---|---|---|
| `WORK_ORDER.md` | ✍ **Your standing rules and owner rules:** the PL/OLMC rule (2026-11-23) and your bulk-signature rules (2026-11-22), which `bank/ems/manifest.json` names. The log before v2.0 is at tag `pre-v2.0-archive`; entries from v2.0 are in `log/`. | hand | H, T (`test_pl_olmc_ignored.py`, `test_work_order_log.py`) |
| `ROADMAP.md` | What v2.0 is, what v2.1 adds, the eight sections of work (each linked from its issue, #11–18) and how to get involved. | hand | H |
| `pocket-board.jpg` | Photo of the board, shown in the README. | hand (photo) | H (README) |
| `FILE_MAP.md` | This map. | hand | H, T (`test_file_map.py`) |
| `MISPRINTS.md` | The 20 lines of the formulary that look like misprints (2026-12-06): what each page prints, what Pocket says instead, and the ruling or declared strength that decides it; drip rates on "why". | hand | H |
| `NEXT_SIGNING.md` | ✍ Changes to the signed list that wait for the next time you sign it for another reason (nothing waiting; "fent" left the list on 2026-12-06). | hand | H, T (`test_next_signing.py`) |
| `log/*.md` (any number of files) | ✍ **The work-order log:** one file per ruling or change, named by date, so PRs do not collide. Read in name order. The entries before v2.0 are at tag `pre-v2.0-archive`. | hand | H, T (`test_work_order_log.py`) |

### `docs/history/`: records kept, not read by Pocket

| File | What it does | Made by | Used by |
|---|---|---|---|
| `sounds_like_dropped.json` | ✍ (ruled) The spellings dropped by your rulings and checks, with their notes (14 sections), moved unchanged from `grammar/sounds_like.json` (layout batch 5, 2026-12-06). | hand; `tools/make_spellings.py` adds to `shared_spellings_dropped` | H, T (`test_sounds_like_split.py`, `test_teach_spellings.py`) |

## `engine/`: the clinical logic (no audio)

Takes words and gives what to say. It is the same on the board, on the web and in the tests.

| File | What it does | Made by | Used by |
|---|---|---|---|
| `__init__.py` | Empty; marks the folder as code. | hand | S, W, T |
| `__main__.py` | Type phrases at a keyboard and see the answers (`python3 -m engine`). | hand | H |
| `bank.py` | **Loads the drug list or refuses it.** It checks the signature fingerprints and that every entry is signed and complete. It refuses a list marked retired and anything marked as a test list (Pocket has no test mode). | hand | S, W, I (the grammar check), T |
| `contracts.py` | **The dose arithmetic,** ported from EdgeCDSS: per-kg times weight, caps, minimum doses, ranges, age limits, adult or child preference. | hand (port) | S, W, T |
| `vials.py` | **Dose to mL,** only from a signed vial in `kit.json`. It rounds by band and adds "Use a one mil syringe." under 0.5 mL; there is no dilution. | hand (port) | S, W, T |
| `words.py` | Numbers and units written out as spoken words ("two hundred milligrams"). | hand | S, W, T |
| `indications.py` | **Which signed entries a spoken indication matches:** only a drug's own; anything else holds. Reads `grammar/indications.tsv`. | hand | S, W, T |
| `procedures.py` | **Loads the signed procedures or refuses them.** A procedure loads only if wholly signed: every step present, every dose link exact, a child hold complete with line, owner, date and why. | hand | S, W, T |
| `session.py` | **One patient conversation.** It asks the missing questions (weight, indication, route, which entry), refuses what is not signed, reads back, waits for "confirm", gives the dose, then the cautions you ruled are said. It also covers "why", "repeat", the home menu and help, stepping through RSI, the child hold, and leaving out PL/OLMC text. ✍ The lines it speaks that you worded (home line, help, holds) are written here. | hand | S, W, T |
| `patient.py` | **The patient and the request** a conversation builds up turn by turn: weight, age, adult or child, conditions; drug, use, route, what was said. Moved out of `session.py` (layout batch 6, 2026-12-06); `engine.session` still exports both. | hand | S, W, T |
| `said.py` | **What is said besides the dose:** a signed line without its volume when none was worked out, the administration time, the PL/OLMC rule, the drip rate taken out, the cautions, and what "why" says and logs. Moved out of `session.py` (layout batch 6); `engine.session` still exports every name. | hand | S, W, T |
| `volume_words.py` | **How a vial and a volume are said,** and how a stated vial is compared with the signed ones. Moved out of `session.py` (layout batch 6); `engine.session` still exports every name. | hand | S, W, T |

## `grammar/`: which words Pocket knows and how it reads them

| File | What it does | Made by | Used by |
|---|---|---|---|
| `__init__.py` | Empty; marks the folder as code. | hand | S, W, T |
| `vocabulary.py` | **Builds the word list from the drug list:** drug names, common names (narcan, `MEDIC_NAMES`), indications, routes, commands, numbers. A name close to two drugs is never guessed. Names you took out (`REMOVED`: "fent") are left out though the bank lists them. | hand | S, W, T |
| `parser.py` | **Reads a phrase into slots** (drug, indication, route, weight, age, command). One word outside the list and the whole phrase is refused; nothing is corrected or guessed. A spoken dose is never read as a number. | hand | S, W, T |
| `confusable.json` | ✍ Pairs that sound alike (from your clips). Hearing either one asks "X or Y?" first. | hand (your ruling, 2026-11-15) | S, W, T |
| `indications.tsv` | ✍ **What each drug can be asked for:** every signed indication, as its entry words it, and the printed words that ask for it. | hand | S, W, T |
| `indication_words.tsv` | ✍ (signed) **Your words for each signed use** (2026-12-06), one row per line of `indications.tsv`: "same" (the same use in other words) and "wider" (owner ruling: accepted as this use). A word that collides with a drug name, number, route or command is refused in code (`engine/indications.py`). | hand (your table) | S, W, T |
| `sounds_like.json` | ✍ (ruled) **Sound-alike spellings** for drug names the hearing model does not know ("pralidoxime" heard as words it does know): only what hearing reads. The record of spellings dropped by your rulings is in `docs/history/`. | generated: `tools/make_spellings.py` and `tools/teach_spellings.py --apply`, with hand edits for rulings | S, W, T |
| `pronunciations.tsv` | ✍ **How the hearing model says 87 words** (107 lines): 46 drug names (owner-read, signed 2026-12-01 and 2026-12-05) and 41 words of the hearing list for hearing only (round 4, signed by ear 2026-12-12): word, phones, sounds like, read. A word here replaces the dictionary's pronunciation; two lines are two ways it is said. The sounds-like column is made from the phones. | hand (your reading; sounds-like column generated by `python3 -m model.lexicon respell`) | T, H (`model/build.sh`) |
| `spoken_names.tsv` | ✍ **How Pocket's voice says a name** (49 lines): 31 signed words as their first signed reading, with the stress the voice needs, and 18 you ruled by ear (8 on 2026-12-03, 10 on 2026-12-05). Speech only; hearing uses `pronunciations.tsv` (round 4's 41 words are for hearing only and are not here). Two names are said as another word: midazolam as "Versed" (ver-SED, your ruling, confirmed 2026-12-05) and tranexamic acid as the letters "T X A"; a bar in the phones separates spoken letters. | hand | S, W (the web page's voice), T, H (`tools/say_all.py`) |

## `model/`: rebuilding the hearing model (off the board)

| File | What it does | Made by | Used by |
|---|---|---|---|
| `__init__.py` | Empty; marks the folder as code. | hand | T, H |
| `lexicon.py` | **Reads `grammar/pronunciations.tsv`**, makes its sounds-like column from the phones, writes the build's pronunciations and the drug names from the bank, and refuses a line you have not read or a drug word with no pronunciation. | hand | T, H (`build.sh`) |
| `build.sh` | **Rebuilds the Vosk graph** with your pronunciations and the signed drug names, on any x86_64 Linux in one folder (no sudo). A lookahead graph, so the closed word list stays. Same inputs, same bytes. | hand | H |
| `adopted.json` | **The hearing model Pocket uses** (`…-pocket-9c0855fea470`, rebuilt 2026-12-12 with round 4, the 41 words signed by ear): its name, download address (a GitHub Release), zip sha256 and fingerprint, and the shipped model to go back to. `install.sh`, `voice/push_to_talk.py` and the portal pin read it. | hand (after each `build.sh` run that is adopted) | S, I, W, T |
| `inputs.json` | Everything the build downloads (the shipped model zip, Alpha Cephei's compile package, prebuilt Kaldi), each pinned by sha256. | hand | T, H (`build.sh`) |

## `voice/`: hearing and speaking

| File | What it does | Made by | Used by |
|---|---|---|---|
| `__init__.py` | Empty; marks the folder as code. | hand | S, W, T |
| `autostart.py` | **What the board runs at power-up.** Loads the models once, waits for the speaker and button, and runs the voice session for as long as there is power, coping with the speaker coming and going. | hand | S, T |
| `push_to_talk.py` | **The push-to-talk loop:** press, hear the beep, speak, release; the session answers aloud. Also `--typed`: type instead of speaking. | hand | S (through `autostart.py`), H, T |
| `listen.py` | **The microphone and the button.** The mic stays open; speech between press and release (plus a short lead-in) goes to hearing. | hand | S, T |
| `hear.py` | **Turns speech into words:** two decoders on the same audio, one with the sound-alike spellings and one without; it picks the one that reads cleanly. A command word ("confirm") is only ever taken from the spelled one. | hand | S, W, T |
| `spoken.py` | Joins spelled-out letters back into a name ("t x a" → TXA) and maps sound-alike spellings back to the drug name, before the parser. | hand | S, W, T |
| `speak.py` | **Speech out:** Piper says one sentence while making the next; a button press stops it. | hand | S, T |
| `say_names.py` | **Names the owner's way:** Piper reads the sentence, then only a listed name's phonemes (from `grammar/spoken_names.tsv`) are replaced. Screen and log keep the written name. | hand | S, W (the web page's voice), T |
| `hearing_list.py` | Builds `hearing_list.json` from the drug list and the model. It also gives the model's fingerprint (used by install and the web page). | hand | I, W, T, H |
| `hearing_list.json` | **The exact list of words the hearing model is allowed to hear** (559 entries), with a fingerprint of the drug list and the model it was built for. | generated: `python -m voice.hearing_list MODEL` (also rewritten by `teach_spellings.py --apply`) | S, W, I (checked against model and list), T |
| `bench.py` | Plays the replay phrases through the hearing model and scores them (used for the 2026-11-11 gate on your voice). | hand | H (`device/RADXA.md`) |

## `tools/`: things run by hand (not on the device's path)

Yours: `say_all.py` (listening) and `teach_spellings.py`. The rest are the developer's.

| File | What it does | Made by | Used by |
|---|---|---|---|
| `__init__.py` | Empty; marks the folder as code. | hand | T, H |
| `dryrun_drugs.py` | Makes and scores the drug-name hearing check (writes `results/dryrun_drugs.json`). Its names are `pocket_portal.drug_names`, the teach page's list, which leaves out the names you took out (`REMOVED`). | hand | H, T |
| `dryrun_words.py` | The same check for routes, procedures and commands (writes `results/dryrun_words.json`); its words are `pocket_portal.words`. | hand | H, T |
| `synth_kokoro.py` | Makes the synthetic voice clips for the checks, using EdgeCDSS's Kokoro voice. It needs the portal's Python. | hand | H |
| `make_spellings.py` | Finds sound-alike spellings by letting the model hear synthetic clips of each name. | hand | H, T (via `teach_spellings.py`) |
| `teach_spellings.py` | **Yours.** The spelling step from the teach page, in one command. It reads your clips and contributors' results, keeps the safe spellings, refuses the rest with reasons, and with `--apply` writes `sounds_like.json` and `voice/hearing_list.json`. | hand | H, T |
| `say_all.py` | **Yours.** Speaks every name Pocket says, numbered, so you can note the ones that sound wrong. | hand | H (on the board), T |
| `memprobe.py` | Measures the device's memory at each stage of start-up. | hand | H (`device/RADXA.md`) |
| `latency_typed.py` | Times one typed phrase from text in to words out, over the EMS replay. | hand | H |

## `results/`: hearing results (outputs, not code)

| File | What it does | Made by | Used by |
|---|---|---|---|
| `dryrun_drugs.json` | **Result of the drug-name hearing check:** every signed drug name said by three synthetic voices; heard 243 of 249 (83 names), none as another drug (242 of 258 on the shipped model). The teach page stars what was missed. | generated: `tools/dryrun_drugs.py score` | W (teach page), T |
| `dryrun_words.json` | **Result of the hearing check for routes, procedures and commands:** 116 of 123 heard (111 on the shipped model, where "no" was missed in every voice). The teach page stars what was missed. | generated: `tools/dryrun_words.py score` | W (teach page), T |

## `tests/`: the checks

Each test file checks one ruling or feature; its first lines quote the ruling. Every test runs on the EMS list (2026-12-07).

| File | What it checks | Made by | Used by |
|---|---|---|---|
| `ported/PORTED.md` | What was ported from EdgeCDSS's tests and what was not. | hand | H |
| `ported/test_contracts_ported.py` | EdgeCDSS's dose-arithmetic tests, ported with their cases, on EMS entries (synthetic copies where no EMS entry has the property). | hand | T |
| `ported/test_pregate_ported.py` | EdgeCDSS's question-asking and hold tests, ported. | hand | T |
| `ported/test_vials_ported.py` | EdgeCDSS's dose-to-mL tests, ported. | hand | T |
| `voice/test_sounds_like.py` | The sound-alike spellings follow your rules: only words the model knows, never a word the parser would read as something else. | hand | T |
| `voice/test_spoken.py` | Hearing pieces that need no microphone or model: the letter joining and the grammar contents. | hand | T |
| `test_acceptance.py` | The README's acceptance tests (A1, B1, C1, C2, E1, G1), typed. | hand | T |
| `test_admin_time.py` | The administration time is said with the dose ("…over five minutes"). | hand | T |
| `test_adopted_model.py` | Pocket hears with the model built from your signed pronunciations: one entry names it, the grammar and the device use it, and a changed pronunciation file without a rebuild fails. | hand | T |
| `test_autostart.py` | Power-up: the service, the install script, the speaker coming and going, the Wi-Fi script. | hand | T |
| `test_cautions.py` | Dose first; a caution is said only when it names a condition you stated, and the rest go to "why". | hand | T |
| `test_confirm_step.py` | The confirm step: "why" and "repeat" at the read-back, two misses cancel, the 30-second expiry, the cancel words. Uses the confirm clips. | hand | T |
| `test_declared_strengths.py` | Your declared standard strengths give volumes; tablets stay milligrams only. | hand | T |
| `test_device_docs.py` | `device/RADXA.md`'s steps and `tests/ported/PORTED.md` name only files, modules and the hearing model that are on main; nothing that left for tag `pre-v2.0-archive` (clean-up 2.3, 2.4). | hand | T |
| `test_push_to_talk.py` | The push-to-talk loop, with a stand-in mic, button and speaker. | hand | T |
| `test_session_rules.py` | CLAUDE.md is the short rules, and .claude/settings.json sets the model and the guards. | hand | T |
| `test_ems_procedures.py` | RSI and failed airway on the EMS list: step text kept, each dose linked or held. | hand | T |
| `test_ems_set.py` | Every EMS entry signed, the record never claims an item review that did not happen, weight floors, silent entries, vials. | hand | T |
| `test_ems_reachable.py` | Every signed EMS entry by typed words alone (171 of 178; the 7 that cannot be are named, with why): it reads back as that entry, and the dose spoken and logged is that entry's. | hand | T |
| `test_ems_cautions.py` | The cautions rulings on the EMS list: nothing follows a dose unless a stated condition is named; no spoken mL without a computed volume; the quote under "why" word for word (less PL/OLMC text); a hold says why it held and stops, naming no other drug (owner, 2026-12-07). | hand | T |
| `test_hold_says_signed_text.py` | Ruling 2 (owner, 2026-12-12): a hold says the signed contraindication text, not the shorter word said; every word that held still holds; "long qt" cites droperidol's and ondansetron's own "Long QT/QTc" line, not the interaction line. | hand | T |
| `test_ems_vocabulary.py` | The word list on the EMS list: every signed drug and indication can be said, nothing outside it is recognised, no name is guessed, the names you took out are gone. | hand | T |
| `test_ems_replay.py` | The EMS replay phrases (`ems_replay_corpus.json`) give exactly the expected answers. | hand | T |
| `test_ems_printed_volume.py` | **The independent dose check:** where the signed formulary row prints a dose and a volume, Pocket's volume equals it (80 entries); where it prints a per-kg dose with a volume cap, Pocket never passes it (24 entries). | hand | T |
| `test_hearing_ems.py` | The grammar is the EMS list: every signed drug can be said, no retired-only word is in it, and "fent" and the "sulphate" spellings are gone (also from the dry run). | hand | T |
| `test_in_and_child_words.py` | Owner rulings 2026-12-13: a lowercase "in" asks "IM or IN?" typed or spoken ("i n", "intranasal" and a typed capital "IN" are the route); the child words kid, peds, pediatric, infant and baby ask the weight before any read-back; a drug with no use asks what it is for. | hand | T |
| `test_child_age_drops_adult_weight.py` | Owner ruling 2026-12-21: an age under 18 with no weight of its own drops a carried weight of 40 kg or more, as a child word does, so the weight is asked again and no adult dose is given to a child. | hand | T |
| `test_age_words_on_their_own.py` | Owner ruling 2026-12-21 (wrong dose): an age typed on Pocket's own page as "6 year old", "18 month old", "6 yo", "6 y/o" or "6 yrs" is read as the age, so a carried adult weight is dropped for a child. | hand | T |
| `test_more_age_forms.py` | Owner ruling 2026-12-21 (the #98 rule): ages in weeks and days, "18 mo", "6 yr old", "age 6", "aged 6", "6 years of age", and the child words newborn, neonate and toddler are read, so a carried adult weight is dropped and the weight asked. | hand | T |
| `test_unknown_words_around_an_age.py` | Owner rulings 2026-12-21: an age phrase is read wherever it appears, unknown words around it ignored; after a turn not recognised, a carried weight is asked about ("Same patient, eighty kilos? Say yes or no.") before the next dose read-back, unless a weight was stated since. | hand | T |
| `test_in_inside_a_sentence.py` | Owner rulings 2026-12-21: "in" inside a sentence ("dose in cardiac arrest", "in a child") is not a route; a bare "in" answering a route question, "i n", "intranasal" and a capital IN still count; a route question offers only routes with a signed entry for the stated use, and one such route is not asked. | hand | T |
| `test_separate_figures.py` | Owner, 2026-12-13 (EdgeCDSS v6 finding 15): numbers typed as separate figures ("30 4 year") are never joined into one number; one figure and numbers said as words are read as before. | hand | T |
| `test_hearing_fixes.py` | Route words ("in the vein" = IV), the "i dvt kilos" clips, confusable pairs. Uses your saved gate clips when `POCKET_OWNER_CLIPS` points at them; skips otherwise. | hand | T |
| `test_hearing_words.py` | The routes and commands hearing check is current and records each miss. | hand | T |
| `test_home_menu.py` | Home, drugs, procedures and help: never a dose. Uses the menu clips. | hand | T |
| `test_indications.py` | Every indication offered is one of the drug's signed entries, and every unsigned drug and indication pair holds (the whole list). | hand | T |
| `test_indication_words.py` | Your words for each signed use (2026-12-06): each accepted word reaches every entry of its use; plurals count; a word fitting two uses asks and never picks; a word signed only for another drug holds and names this drug's uses; the refused words and why; your five rulings on the #55 findings; the questions that tell apart two entries of one use. | hand | T |
| `test_kit_vial_pinned.py` | An entry pinned to a vial says milligrams only. | hand | T |
| `test_model_fingerprint.py` | The Vosk model's fingerprint covers every file in its folder; the board's start-up and install.sh refuse a grammar made for another model: "Hearing is for another model." | hand | T |
| `test_one_list.py` | One drug list: no set switching, a list marked retired refused, and the retired PFC list gone from main. | hand | T |
| `test_pl_olmc_ignored.py` | Provider levels and OLMC are never said or used to hold a dose. | hand | T |
| `test_pronunciations.py` | Your 46 signed pronunciations: each read by you, the sounds-like column made from the phones, an unread line refused; the build's inputs pinned and its graph keeps the closed list. | hand | T |
| `test_readme.py` | The README's worked example is the engine's own output, word for word. Also: the README opens with the shared project header (was `test_readme_header.py`). | hand | T |
| `test_readme_v2.py` | The v2.0 README: every count it states is read from the list (drugs, entries said, signed one by one or in bulk, silent, words heard), and no outdated line from clean-up 2b comes back. | hand | T |
| `test_rounding_labels.py` | Volumes rounded by band; strengths said as the label reads ("five hundred per ten"). Also: under 0.5 mL, the nearest 0.01 mL and "Use a one mil syringe."; no dilution (was `test_one_mil_syringe.py`). | hand | T |
| `test_rsi_adult_fixed_doses.py` | RSI 6 and 6b: ketamine 200 mg, rocuronium 100 mg, no succinylcholine, original text kept. | hand | T |
| `test_failed_airway_ask_first.py` | Failed airway asks "Can you mask ventilate?" first, then reads that answer's steps (owner, 2026-12-18). | hand | T |
| `test_failed_airway_child_both_branches.py` | Failed airway for a child under 12 or of unknown age: the under-12 line on both branches. | hand | T |
| `test_rsi_child_holds.py` | RSI holds whole for a child, by age, weight or "child". | hand | T |
| `test_rsi_fixes.py` | Fixes from your typed RSI run: "80kg", "repeat", "start over", the failed-airway question. | hand | T |
| `test_say_all.py` | The say-every-name tool. | hand | T |
| `test_say_names.py` | Names are spoken as signed and as you ruled by ear (midazolam as "Versed", tranexamic acid as "T X A"); routes, numbers and units are not changed; the screen and log keep the written name. | hand | T |
| `test_spoken_routes.py` | Routes are said as words ("eye vee"), never as bare letters. | hand | T |
| `test_step_reader.py` | The RSI step reader on your signed steps. | hand | T |
| `test_teach_spellings.py` | The spelling step from the teach page. | hand | T |
| `test_sounds_like_split.py` | Layout batch 5: the live spellings file keeps exactly the 10 sections Pocket reads, the 14 history sections are in `docs/history/`, the two together are the old file byte for byte, and hearing loads the same spellings. | hand | T |
| `test_vocabulary.py` | The word list comes from the drug list, and nothing outside it is recognised. | hand | T |
| `test_written_form.py` | The written form on screen shows the route letters (IV); the spoken form says words. | hand | T |
| `test_why_source.py` | "Why" says only the document and page, then the signed cautions; the screen and the log keep the full source line. | hand | T |
| `test_file_map.py` | This map names every file in the repo and nothing that is not there. | hand | T |
| `test_owner_clips.py` | The 4 hearing tests on your voice never skip quietly: a banner when they skip, a failure on the Jetson without your clips. | hand | T |
| `owner_clips.py` | Where your recorded clips are, and what the 4 hearing tests on them do without them: skip with the banner, or fail on the Jetson. Not a test file. | hand | T |
| `test_no_test_mode.py` | Pocket has no test mode: anything marked as a test list is refused, and `POCKET_TEST=1` changes nothing. | hand | T |
| `test_dose_rulings_read.py` | Your dose rulings of 2026-12-06 (signed): eight entries individually read (EMS-024 already was), each record holding your ruling and, where the table disagrees, its disagreement; nothing else in the list changed. | hand | T |
| `test_adult_dose_cap.py` | A child's dose never exceeds the adult dose (owner rule, 2026-12-06), for EMS-004 only so far: acetaminophen IV for a child stops at the adult 1 g, said "Capped at the adult dose." | hand | T |
| `test_child_cap.py` | A child's dose never exceeds the adult's signed maximum for the same drug, route and use, the top of an adult range (owner ruling, 2026-12-06): EMS-003, 036, 037 and 102 to 108 stop at the adult maximum from the first weight where it applies, "Capped at the adult dose."; below it nothing changes. | hand | T |
| `test_no_drip_rate.py` | Pocket never speaks a drip rate, in a dose line or on "why", only the time (owner ruling, 2026-12-06); the signed line stays in the list and in what "why" logs. | hand | T |
| `test_dose_check_read.py` | The dose check (2026-12-06): the 17 entries you read are marked individually read, "fent" left the list in the same signing, and nothing else in any entry changed. | hand | T |
| `test_infusion_volume.py` | An entry signed as an infusion (its printed route says "infusion", or it states a time) gives its volume above 60 mL, under its signed cap; dextrose says "as an infusion" (owner, 2026-12-06). Exactly six entries change: EMS-004, 050, 051, 052, 113, 114. | hand | T |
| `test_misprints.py` | Pocket carries none of the 20 misprints: each answer pinned word for word; no dose line says a drip rate; the four cautions that state one on "why" pinned (EMS-015's waits for a ruling, xfail). | hand | T |
| `test_rulings_2026_12_06.py` | Your dose-check rulings of 2026-12-06: ondansetron IM's floor stays above 6 kg as its row prints; every ranged dose serves its minimum and says the range aloud with the dose. | hand | T |
| `test_next_signing.py` | "fent" stays in the signed list until it is next signed, and the code leaves it out; once `bank.json` changes, the alias must be gone (`docs/NEXT_SIGNING.md`). | hand | T |
| `test_midazolam_adult_category.py` | The adult midazolam anticonvulsant line (EMS-158 to 160) is filed under seizure, not opioid withdrawal (owner, 2026-12-13); opioid withdrawal holds buprenorphine only. | hand | T |
| `test_manifest_label.py` | The signed list's manifest names the EMS set, not the test list, and its bank and kit fingerprints are unchanged. | hand | T |
| `test_list_label.py` | The EMS list carries the v2.0 label (`2.0.0+2026-12-11.ems-signed`) in `bank.json`, `manifest.json` and `voice/hearing_list.json`, and the hearing list names this list's hash (clean-up 2.8). | hand | T |
| `test_pocket_portal_api4.py` | API 4 for EdgeCDSS v6's router: `names_a_drug`, `dose_request` and `signed_uses` read free text, skip what Pocket does not know, and never give a dose. | hand | T |
| `test_pocket_portal.py` | The portal's one interface: exactly what it offers, that a session and the lists are the engine's own, and that the teach page and the dry runs use one name list ("fent" left out once). | hand | T |
| `test_confirm_cancel.py` | At a read-back Pocket asks for confirm or cancel (owner, 2026-12-06): its choices are labelled Confirm and Cancel; help and "what can I say" say confirm and cancel; "yes" and "no" still accepted; failed airway's question keeps Yes and No. | hand | T |
| `test_tap_choices.py` | Taps (v2.0 web page, 2026-12-06): each question carries what it asks and its choices (what a button shows, the words a tap sends); the start menu is the signed drugs and procedures; every signed entry is reached by taps alone with the typed request's dose and log record. | hand | T |
| `test_readback_names_choice.py` | The read-back names the told-apart choice (owner ruling, 2026-12-06): product, dose step or patient size, on its own after the use, for all ten told-apart entries, said at once, answered or tapped. | hand | T |
| `test_work_order_log.py` | New work-order entries are one file each in `docs/log/`, so PRs do not collide on the end of the log; nothing is added to the old log in `docs/WORK_ORDER.md`. | hand | T |
| `ems_replay_corpus.json` | 31 conversations on the EMS list with the exact answers expected; each says what its answer was checked against by hand (the entry's printed dose and volume, the vial, or the ruling). | hand | T |
| `fixtures/clips/w1_iv_*.wav` (4 files) | Piper saying the web example where "IV" was once misheard ("i dvt kilos"). | generated: Piper (synthetic voice) | T (`test_hearing_fixes.py`) |
| `fixtures/clips/w1_miss_*.wav` (4 files) | Piper saying web example phrases that were once missed. | generated: Piper | T (`test_hearing_fixes.py`, through the `w1_*` pattern) |
| `fixtures/clips/confirm/kokoro__*.wav` (30 files) | Confirm, cancel and similar words in three Kokoro voices. | generated: `tools/synth_kokoro.py` | T (`test_confirm_step.py`) |
| `fixtures/clips/confirm/piper__*.wav` (47 files) | The same words in Piper's voice (20 takes of "no"). | generated: Piper | T (`test_confirm_step.py`) |
| `fixtures/clips/menu/kokoro__*.wav` (21 files) | Home, drugs, procedures, help and similar words in three Kokoro voices. | generated: `tools/synth_kokoro.py` | T (`test_home_menu.py`) |
| `fixtures/clips/menu/piper__*.wav` (7 files) | The same words in Piper's voice. | generated: Piper | T (`test_home_menu.py`) |

**Not in the repo, but needed:**
- The hearing model (`models/<name in model/adopted.json>`, built by `model/build.sh` from your pronunciations and published as a GitHub Release asset) and the Piper voice, downloaded by `install.sh` and checked by fingerprint.
- Your recorded clips (`bench-out/…`, `~/pocket-web/owner-clips`). These stay out of the repo by rule; 4 tests (the hearing checks on your voice) need them: without them they fail on the Jetson and skip with a banner anywhere else.
- The formulary, the signing packets and `sign_bulk.py`, in `~/formulary`.

---

## How a spoken request travels through the files

Take "ketamine for RSI, IV, eighty kilos" on the board.

1. **Power-up.** `device/pocket.service` starts `voice/autostart.py`. It loads `bank/ems/*` through `engine/bank.py`, which checks the signature fingerprints in `manifest.json` or refuses. It loads `bank/ems/procedures.json` through `engine/procedures.py`, builds the word list (`grammar/vocabulary.py`), loads the hearing model with `voice/hearing_list.json`, and loads Piper. It says the start-up line.
2. **Press and speak.** `voice/push_to_talk.py` waits for the button (`voice/listen.py`) and plays the beep. `voice/listen.py` sends the microphone audio between press and release.
3. **Hearing.** `voice/hear.py` runs two Vosk decoders limited to the words in `voice/hearing_list.json`, one with the sound-alike spellings (`grammar/sounds_like.json`) and one without. `voice/spoken.py` maps spellings and spelled letters back to names. The result is plain words, such as "ketamine for r s i i v eighty kilos".
4. **Reading.** `grammar/parser.py` reads the words into slots over the word list: drug ketamine, indication RSI, route IV, weight 80 kg. One unknown word and the phrase is refused. A pair from `grammar/confusable.json` asks "X or Y?" first.
5. **The questions.** `engine/session.py` finds the signed entries in `bank.json` that match. It asks for anything missing, holds anything not signed, and reads back: "Ketamine, RSI, IV, eighty kilos. Confirm?"
6. **Confirm.** On "confirm", `engine/contracts.py` works out the dose from the signed entry (here a fixed 200 mg). `engine/vials.py` gives the volume only from a signed vial in `kit.json` (2 mL of 100 mg/mL). `engine/words.py` writes the numbers as words.
7. **Speaking.** `voice/speak.py` has Piper (with `voice/say_names.py` for names as you ruled) say "Ketamine two hundred milligrams. Two mils of one hundred per mil." Only cautions for a condition you stated follow; the rest wait for "why". The dose is logged.

**On the web**, the portal (`pi-cloud-cdss/server/pocket_web.py`) replaces steps 1–3 and 7. It takes the browser's audio, uses `voice/hear.py` and the same grammar and bank from the pinned checkout, runs the same `engine/session.py`, and speaks with its own Piper through Pocket's `voice/say_names.py`. Steps 4–6 are the same files.

---

## Dead, duplicated or confusingly named

Redone 2026-12-05. Each item says which clean-up PR fixes it: **A** (checks for the list in use), **B** (dead code), **C** (one interface for the portal), **layout** (the folder proposal, which moves nothing until you approve it), or **keep** (it stays, with the reason).

**Dead**
1. `device/setup_voice.sh` and `device/memory.sh` are for the Raspberry Pi Zero 2 W, which was dropped. Only the board notes and one test (`test_model_fingerprint.py` checks `setup_voice.sh` refuses a wrong model) still name them. **Done in B:** moved to `device/pi-zero/`, marked "not maintained" (a note in each and a README); not deleted. The board notes and the test point at the new place. **Removed in the v2.0 clean-up, PR C (2026-12-07):** `device/pi-zero/` and `device/BOARDS.md` are kept at tag `pre-v2.0-archive`.
2. `memory.sh` says "A later pocket.service sets Slice=pocket.slice"; `pocket.service` does not. **Done in B:** the line is gone and the note says so.
3. Two-list leftovers in live code, `engine/session.py`: the set names and `set_name` ("PFC set", "EMS set"), the "P F C" and "E M S" menu letters, and a PFC-only ketamine dilution rule. Only one list loads. **Done in B:** gone. The boot log still records the set, now read from the list's own manifest ("EMS set"; the retired PFC files name none). The README's "say E M S set" line went too.
4. The bench test-list switch in `engine/bank.py` (`POCKET_TEST`, the "EMS-TEST" set and its file names). No test list ships; only `test_test_bank.py` builds one to exercise the switch. **Done in B:** both removed. Anything marked test is still refused (`test_no_test_mode.py`). The portal calls `load_bank(d, test=False)` and reads `bank.test`; it changes with the portal PR after C, and must not be pinned to a Pocket commit after B before then.
5. `model_am_sha256` in `voice/hearing_list.json` was kept "for one release" because the portal compared it. The portal now checks the full fingerprint (`model_sha256`) and no longer reads it. **Moved to the next model rebuild:** taking it out changes `voice/hearing_list.json`, which the board and both dry runs carry by hash, so it goes with the next grammar change rather than alone. **Done 2026-12-12** with the round 4 rebuild (`9c0855fea470`).

**Signed content that the code overrides**
6. Fentanyl's signed entries still list the alias "fent", which you took out of Pocket on 2026-12-05. The code leaves it out (`grammar/vocabulary.REMOVED`, and the drug dry run), so the bank is unchanged and still signed. **Done in B, as you ruled (2026-12-05):** the code keeps leaving it out, and the list is not re-signed for an alias. `docs/NEXT_SIGNING.md` says to take it out the next time the list is signed for another reason, and `test_next_signing.py` fails if `bank.json` changes with "fent" still in it. **Done 2026-12-06:** taken out of the list in the dose-check signing; `REMOVED` is empty.

**Duplicated**
7. `bank/retired/pfc/procedures.json` and `bank/ems/procedures.json` both carried the RSI steps, and the EMS file names the retired one as its source (`steps_from`). **Done in the v2.0 clean-up, PR B (2026-12-07):** the retired folder is removed from main and kept at tag `pre-v2.0-archive`, where `steps_from` still resolves; the signed EMS file is unchanged and its bytes are pinned (`test_ems_procedures.test_the_signed_steps_file_is_unchanged`).
8. Two files say how names sound: `grammar/pronunciations.tsv` (hearing; it rebuilds the model) and `grammar/spoken_names.tsv` (speech only). A test holds each signed word's speech to its first signed reading; your by-ear lines may differ on purpose (pralidoxime, AtroPen, ASA, T X A, Versed). **keep** both; **layout** names them so the split is plain.
9. The portal rebuilds Pocket's lists itself: the teach page groups drug names with Pocket's private `_say_term` and had to leave out "fent" on its own, and reads the dry-run files by path. So the "fent" exclusion was written twice (portal #236 and Pocket #52). **Done in C:** `pocket_portal.drug_names` and `pocket_portal.words` are the one list; the teach page and both dry runs use them, so "fent" is left out in one place. `pocket_portal.dry_run_misses` reads the dry-run results, so the portal no longer reads them by path.
10. Small volumes are tested in both `test_one_mil_syringe.py` and `test_rounding_labels.py`. The README is tested by two files. **layout**. **Done in layout batch 2 (2026-12-06):** `test_one_mil_syringe.py` merged into `test_rounding_labels.py`, `test_readme_header.py` into `test_readme.py`, every test kept.

**Confusingly named or placed**
11. "Grammar" means three things: `grammar/` (the word list and phrase reader); `voice/grammar.py` (the program that builds the hearing list); and `grammar/vosk_grammar.json` (that program's output, which sits in the other folder and is also rewritten by `teach_spellings.py`). **layout**. **Done in layout batch 4 (2026-12-07):** `voice/grammar.py` is now `voice/hearing_list.py` and its output `voice/hearing_list.json` (same bytes); "grammar" means only the `grammar/` folder.
12. "Device" means two things: `device/` (setting up the board) and `voice/device.py` (the push-to-talk loop). **layout**. **Done in layout batch 4 (2026-12-07):** `voice/device.py` is now `voice/push_to_talk.py` (and its test `tests/test_push_to_talk.py`); "device" means only the board's `device/` folder.
13. Tests live in three folders (`engine/tests`, `tests`, `voice/tests`). Two files in `tests/` are not tests: `latency_typed.py` (a timer) and `fixtures/gen_edgecdss_golden.py` (a generator). **layout**. **Done in layout batch 2 (2026-12-06), tests part:** `engine/tests` is now `tests/ported/` and `voice/tests` is `tests/voice/`; the two non-tests moved to `tools/` in batch 3 (2026-12-06).
14. Hearing results (`voice/dryrun_*.json`) sat beside the hearing code, and the tools that make them were in `voice/tools/`. `say_all.py`, your listening tool, was among the developer tools. **layout**. **Done in layout batch 3 (2026-12-06):** the tools are in a top-level `tools/`, yours marked; the results are in `results/`.
15. Board notes are split between `device/RADXA.md` and `docs/BOARDS.md`. The roadmap is at the top level, the work order and its log in `docs/`. **layout**. **Done in layout batch 1 (2026-12-06):** `docs/BOARDS.md` is now `device/BOARDS.md` and `ROADMAP.md` is `docs/ROADMAP.md`.
16. `bank/ems/manifest.json` says it was `converted_by` "EdgeCDSS export_pocket_bank.py (EMS-TEST, 2026-11-15)", although the list is the signed EMS set, not the test list. **Done in B** (you approved, 2026-12-05): now "(EMS set, 2026-11-15)"; the bank and kit fingerprints are unchanged (`test_manifest_label.py`).
17. `grammar/sounds_like.json` mixes the live spellings with the history of dropped ones and their notes (24 top-level sections). **layout**. **Done in layout batch 5 (2026-12-06):** the 14 history sections are in `docs/history/sounds_like_dropped.json`; the live file keeps the 10 that are read, and the spellings hearing loads and the hearing list are unchanged.
18. `engine/session.py` is 1,131 lines. It holds the questions, the read-back, the menus, the cautions, "why", the RSI step reader, the child hold and the PL/OLMC filter. **layout** proposes the split. **Done** (layout batch 6, 2026-12-06): `session.py` is 975 lines; `patient.py`, `said.py` and `volume_words.py` hold the rest, and `engine.session` still exports every name.

**Checks that are missing or can pass quietly**
19. Several core checks run only on the **retired PFC list**, not the EMS list in use:
    - every signed entry reachable by typed words, with that entry's dose logged (`test_reachable.py`);
    - the replay phrases with hand-checked answers (`test_replay.py`);
    - the acceptance tests and the cautions;
    - the word-list tests;
    - every dose matching EdgeCDSS (`test_golden.py`) and the ported dose-arithmetic tests.

    **Done in A (2026-12-05):** EMS versions of the first four (`test_ems_reachable.py`, `test_ems_replay.py`, `test_ems_cautions.py`, `test_ems_vocabulary.py`), and in place of the EdgeCDSS match an independent dose check against the formulary's own printed volumes (`test_ems_printed_volume.py`). The PFC files stay, as tests of the code on fixture data.
    **Done in the v2.0 clean-up, PR A (2026-12-07):** every test runs on the EMS list. `test_golden.py`, `test_replay.py` and `test_reachable.py` are removed (kept at tag `pre-v2.0-archive`), each replaced by its EMS test; the other files moved to EMS entries with the same behaviour, and a code path no EMS entry exercises runs on synthetic copies of entries, marked so. The approved table is in the PR.
20. The 4 hearing tests on your own voice skip unless `POCKET_OWNER_CLIPS` points at your saved clips, so a run without them still looks green (3,709 passed, 4 skipped; with them, 3,713 passed, 0 skipped). That is how #36 broke three of them without anyone noticing (fixed in #40). **Done in A (2026-12-05):** a banner at the end of any run that skipped them, and a failure on the Jetson without them (`tests/owner_clips.py`).

**Hidden links to other repos**
21. The portal imports Pocket's internals by name: `grammar.vocabulary` (`_say_term`, `MEDIC_NAMES`, `CONTROLS`, `PROCEDURE_TERMS`, `ROUTES`, `REMOVED`, `build`), `voice.say_names`, `voice.hear`, `voice.grammar`, `voice.spoken`, `engine.bank`, `engine.procedures`, `engine.session`, `grammar.parser`, and `tools.dryrun_drugs` (for its folder, to read `voice/dryrun_*.json`). Renaming or moving any of them breaks the web page at its next pin. **Done in C:** `pocket_portal.py` is that module (`API_VERSION` 1, pinned by `test_pocket_portal.py`). The portal moves to it in its own PR, with the pin bump past PR B.
22. `tools/synth_kokoro.py` and the documented test command need the portal's Python (`~/pi-cloud-cdss/.venv`). **keep**, noted.

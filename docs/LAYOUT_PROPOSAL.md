# Folder layout: a proposal (nothing moves until you approve)

Written 2026-12-06, from the **layout** items in `docs/FILE_MAP.md` ("Dead, duplicated or confusingly named", items 8 and 10–18). Approve, change or strike each batch. Each approved batch becomes **one PR**, based on main, in the order below.

## Rules for every move PR

- **Moves only.** `git mv`, plus the lines that name the moved file (imports, paths, the file map, the README). No other edits ride along. Where two files merge (batch 2), every assertion is kept and the number of tests passed stays the same.
- **The same answers.** Each PR shows:
  - the full suite with your clips, with the same count passed;
  - the EMS replay corpus with every answer unchanged;
  - the same fingerprints for `bank.json`, `kit.json`, the hearing list and the model.
- **The past is not rewritten.** `docs/WORK_ORDER.md` and `docs/log/` keep the paths as they were written. The file map says where each file went.
- **The board.** For every batch the update is `git pull --ff-only` and a restart of `pocket.service`. The service and what it runs (`python -m voice.autostart`) never change name. No batch needs `device/install.sh` to be re-run.
- **The web page.** It is unaffected: since #57 it imports only `pocket_portal.py`, and that module hides every path below.

## What stays where it is, and why

| Path | Why it stays |
|---|---|
| `bank/` (all of it) | The signed files. The manifest fingerprints them, the portal serves `bank/ems`, and the EMS steps name the retired folder as their source. |
| `model/` | `adopted.json` names the release asset and how the model was built. |
| `pocket_portal.py` (top level) | The portal's one import (API_VERSION 1). |
| `voice/autostart.py` | `pocket.service` runs it by name. |
| `device/install.sh`, `device/pocket.service`, `device/pocket-wifi-up*` | The board's setup and its one-command install line name them. |
| `grammar/pronunciations.tsv`, `grammar/spoken_names.tsv` (item 8) | Both stay, under the same names. `pronunciations.tsv` is a model-build input, so renaming it would mean a model rebuild. The file map heads them "for hearing (rebuilds the model)" and "for speaking only", which makes the split plain. |

## The batches

### 1. Documents in their places (item 15)
- `ROADMAP.md` moves to `docs/ROADMAP.md`.
- `docs/BOARDS.md` moves to `device/BOARDS.md`, so everything about the board is in `device/`.

The README and the board notes change their links. No code changes.

### 2. One folder of tests (items 10, 13)
- `engine/tests/*` moves to `tests/ported/` (the dose arithmetic ported from EdgeCDSS, with `PORTED.md`).
- `voice/tests/*` moves to `tests/voice/`.
- `tests/latency_typed.py` (a timer) and `tests/fixtures/gen_edgecdss_golden.py` (a generator) move to `tools/` (batch 3). They are not tests.
- The duplicated tests merge, keeping every assertion:
  - `test_readme_header.py` merges into `test_readme.py`;
  - `test_one_mil_syringe.py` merges into `test_rounding_labels.py`.
- Lines that change: `pytest.ini` (test paths), `tests/test_one_list.py`, and `tools/teach_spellings.py`'s mention of the voice tests.

### 3. One folder of things run by hand (item 14)
- `voice/tools/*` moves to a top-level `tools/`.
  - Your tools: `say_all.py` (listening) and `teach_spellings.py`.
  - The developer tools: the dry runs, `make_spellings.py`, `memprobe.py` and `synth_kokoro.py`.
- The file map marks which tools are yours and which are the developer's.
- The hearing results `voice/dryrun_drugs.json` and `voice/dryrun_words.json` move to `results/`. They are outputs, not code.
- Lines that change:
  - `pocket_portal.py` (its imports, and `dry_run_misses`; the interface stays at version 1);
  - `voice/bench.py` and `voice/hear.py` (comments and paths);
  - five tests;
  - the notes inside `grammar/confusable.json` and `grammar/sounds_like.json`. These are text only, but because they change those files' bytes, batch 5's "identical" check is made against them.

### 4. One word for each thing (items 11, 12)
- "Grammar" means only the `grammar/` folder: the word list and the phrase reader.
- The hearing side gets its own name, "hearing list":
  - `voice/grammar.py` (the program that builds it) moves to `voice/hearing_list.py`;
  - its output `grammar/vosk_grammar.json` moves to `voice/hearing_list.json`, beside the code that builds and loads it. Same bytes, same fingerprint.
- "Device" means only the board's `device/` folder. `voice/device.py` (the push-to-talk loop) moves to `voice/push_to_talk.py`.
- Lines that change:
  - `voice/autostart.py`, `device/install.sh` and `model/build.sh`;
  - the README, `device/RADXA.md`, and the note in `model/adopted.json` (text only);
  - `pocket_portal.grammar_file` (the portal is unaffected);
  - the tests that import them.
- This is the one batch that touches the board's start-up path. The board still needs only a pull and a restart. The PR names the board check: `systemctl status pocket.service` shows it active, and the first `doses.jsonl` line logs the same `bank_hash`.

### 5. Live spellings apart from their history (item 17)
- `grammar/sounds_like.json` has 24 sections, and 14 of them are the history of dropped spellings with their notes.
- The history moves to `docs/history/sounds_like_dropped.json`. The live file keeps the sections that are read: `spellings`, `no_spelling`, `voices`, `model`, `model_am_sha256`, `teach_added`, `teach_refused`, `owner_clips_added` and the notes for them.
- It is read by hearing (`voice/hear.py`, `voice/spoken.py`) and by the model build (`model/lexicon.py`). The PR proves both are unchanged:
  - the spellings each one loads are identical before and after;
  - the hearing list's bytes are unchanged.
- `model_am_sha256` (item 5) still waits for the next model rebuild.

### 6. Split `engine/session.py` (item 18), last
The file is 1,096 lines. It would become:

| File | What | About |
|---|---|---|
| `engine/session.py` | `Session`: the turn flow (questions, read-back, confirm, menus, RSI step reader), `boot`, `jsonl_log` | 750 lines |
| `engine/patient.py` | `Patient`, `Request` | 100 |
| `engine/said.py` | What is said besides the dose: `spoken_line`, `admin_time`, the PL/OLMC filter, `caution_lines`, "why" | 130 |
| `engine/volume_words.py` | How a vial and a volume are said | 60 |

- `engine.session` keeps exporting every name used elsewhere, so `pocket_portal` and the tests change nothing.
- Code moves as it is. The proof is the EMS replay, with every answer and every logged record byte-identical.
- **Do it after the #55 rulings PR.** That PR changes `session.py` (the contraindication reason, the signed uses named), and splitting the file first would make it conflict.

## Recommended order

1. Batch 1, then 2, then 3. These are the lowest risk: no answer can change.
2. Then 5.
3. Then 4, which touches the board's start-up path.
4. Then 6, after the rulings PR.

Each is one PR, reviewed before the next.

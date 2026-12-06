# Pi Zero 2 W scripts: not maintained

The Raspberry Pi Zero 2 W was Pocket's first board and was dropped: at 415 MB it is below
Pocket's memory floor ([docs/BOARDS.md](../../docs/BOARDS.md)). These two scripts set it up.
They are kept for the record, not deleted (owner, 2026-12-05, clean-up PR B), and nothing
runs them. The Radxa is set up by [`device/install.sh`](../install.sh) alone
([device/RADXA.md](../RADXA.md)).

| File | What it did on the Pi Zero |
|---|---|
| `setup_voice.sh` | Vosk, the hearing model (from `model/adopted.json`, checked by fingerprint) and the grammar check. |
| `memory.sh` | A 512 MB swap file under zram and a `pocket.slice` memory ceiling. `pocket.service` never used the slice, and on the Radxa `install.sh` puts no swap on the card. |

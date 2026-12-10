# Radxa Zero: the primary board

The Pi Zero 2 W is below the memory floor (`device/BOARDS.md`, at tag `pre-v2.0-archive`). These
steps match the Pi's, with the differences called out. **Nothing here has run on a Radxa
yet.** The image choice is from published reports, and step 5 is the check that decides it.

## Which board, which image

"Radxa Zero" is three different boards. The markings on the board say which one:

| Board | SoC | Wireless | Image | Why |
|---|---|---|---|---|
| **ZERO 3W** (current module, D8) | Rockchip RK3566 | AIC8800DS2 (Wi-Fi 6, BT 5.4) | **Radxa OS** (Debian 12 bookworm, rsdk b1 or later) | Radxa added the D8 module in its own image (b6 changelog). Reports of Armbian on the AIC8800 say Bluetooth did not come up, or came up only with a manual `hciattach` on `/dev/ttyS1` after every boot. Reports say it works on Radxa's image. |
| **ZERO 3W** (early, AP6212) / **ZERO 3E** (no wireless) | RK3566 | AP6212 (BCM43430) / none | Armbian Debian 13 trixie minimal, else Radxa OS | Broadcom Bluetooth over UART is mainline. The 3E needs a USB Bluetooth adapter. |
| **ZERO** (original) | Amlogic S905Y2 | AP6256 (BCM43456) | **Armbian** Debian 13 trixie minimal (mainline kernel) | Radxa's own image for this board is old (Debian 11). postmarketOS and Armbian list its Bluetooth as working on mainline. |

None of the reports found covers **HFP/SCO headset audio** (the mic) on any of these
boards. Most cover Bluetooth pairing, and some cover A2DP. Step 5 is that test, run before
anything else is installed. If HFP fails on the chosen image, try the other image before
giving up on the board.

Radxa OS for the ZERO 3W now ships the KDE desktop image only (Radxa: "For most systems,
Radxa now only supports the Debian Desktop image"; the b6 CLI image had a boot bug). Boot it
to the console (step 2) so the desktop and its PipeWire don't hold memory or the headset.

RAM: the floor is Vosk, Piper and the engine (about 300 MB together on the Pi) with at
least 100 MB free. Every Radxa Zero variant has 1 GB or more, which clears it with room
to spare. Step 8 measures it.

## Steps

1. **Flash.** Write the image to the microSD (or eMMC through the board's USB boot mode).
   Use `xz -dc IMAGE.img.xz | sudo dd of=/dev/sdX bs=4M conv=fsync status=progress`, or Radxa's
   or Armbian's own tool. First boot: user `andrew`, hostname `pocket`. Armbian asks for both
   on the serial or HDMI console. On Radxa OS, rename the default user (`radxa`) to `andrew`
   or create `andrew` with sudo, and set the hostname with `hostnamectl set-hostname pocket`.
2. **Console only** (Radxa OS desktop image): `sudo systemctl set-default multi-user.target`,
   then reboot.
3. **Network and access** (as on the Pi): connect Wi-Fi with `nmtui`, install Tailscale
   (`curl -fsSL https://tailscale.com/install.sh | sh && sudo tailscale up`), add the SSH key
   to `~/.ssh/authorized_keys`. Make the journal persistent so a failure leaves a log:
   `sudo mkdir -p /var/log/journal && sudo systemctl restart systemd-journald`. On the Pi it
   was volatile, and the crash's log was lost.
4. **Bluetooth up.** `sudo apt install bluez bluez-alsa-utils alsa-utils sox git python3-venv`.
   - Armbian on an AIC8800: if `bluetoothctl list` shows no controller, check `rfkill list`
     (one report found it soft-blocked after first boot: `sudo rfkill unblock bluetooth`).
   - Radxa OS: the image brings the controller up itself.
5. **Headset mic: the gate.** Pair TK-01 (98:D3:31:03:10:42): `bluetoothctl`, then
   `power on`, `scan on`, `pair`, `trust`, `connect`. Then:
   - The repo's bluealsa drop-in adds `hfp-ag` and `hsp-ag`; `device/install.sh` writes it (at first
     bring-up it was the Pi Zero's `device/pi-zero/setup_voice.sh` (at tag `pre-v2.0-archive`), now not maintained).
     Bring it in early: `git clone` the repo, run the script once (it is safe to run again),
     reconnect the headset.
   - `bluealsa-cli list-pcms` must show `.../dev_98_D3_31_03_10_42/hfpag/source`.
   - Record five seconds and play them back:
     `arecord -D bluealsa:DEV=98:D3:31:03:10:42,PROFILE=sco -f S16_LE -r 16000 -c 1 -d 5 /tmp/t.wav`,
     then copy it off and listen. Speech must be clear at 16 kHz (mSBC). 8 kHz CVSD means the
     image or controller lacks wide-band speech: record it as a finding.
   - If PipeWire is running (desktop image), it and bluealsa fight over the headset. Keep
     bluealsa: `systemctl --user mask --now wireplumber pipewire pipewire-pulse`.
6. **Button.** `grep -A4 AVRCP /proc/bus/input/devices` shows the headset's event node.
   `andrew` must be in group `input` (`sudo usermod -aG input andrew`, then log in again).
   Hold the button for 2 s, then press it once quickly, while reading the node, to choose
   `--mode hold` or `--mode toggle`.
7. **Voice.** (First bring-up; `device/install.sh` does this now.) `bash device/pi-zero/setup_voice.sh` (at tag `pre-v2.0-archive`) created the venv `~/pocket-venv`, installs vosk
   0.3.45, downloads the model with its checksum check, and checks the committed grammar
   against this model and bank. For Piper: `~/pocket-venv/bin/pip install piper-tts`, and
   en_US-lessac-low into `models/piper/` (sha256 of the .onnx:
   `f7d01dde371555732c4c314111ac79672b1a5ce2fc19266ab42178fd8df7f375`).
8. **Memory.** (First bring-up only; not maintained: `install.sh` puts no swap on the card.) `bash device/pi-zero/memory.sh` (at tag `pre-v2.0-archive`) added the 512 MB swap file under the image's zram and
   writes pocket.slice. Then
   `~/pocket-venv/bin/python -m tools.memprobe models/vosk-model-small-en-us-0.15 --mic --piper models/piper/en_US-lessac-low.onnx --json bench-out/mem.json`.
   Record the table in device/BOARDS.md (now at tag `pre-v2.0-archive`). Pass: at least 100 MB available at every stage and
   nothing in swap.
9. **Drug-name gate, then the spoken replay** (as planned on the Pi):
   - `~/pocket-venv/bin/python -m voice.bench models/vosk-model-small-en-us-0.15 --names --mode <m>`:
     the owner says the 25 names and 6 medic forms, and each must be heard as its drug.
   - Then the replay without `--names`: 50 phrases, WER and release-to-parse latency.

## Measured on the ZERO 3W (2026-11-11)

Board: ZERO 3W, AIC8800 module, 8 GB, Radxa OS bookworm KDE b1 (kernel 6.1.84), booted to
the console. User `radxa`, hostname `radxa-zero3` (not `andrew`/`pocket`).

**Why the pocket is on a USB mic for now.** Debian 12's bluez-alsa (4.0.0) is built with
CVSD only for HFP/HSP, so every Bluetooth headset mic is 8 kHz on the stock package, and
Debian 12 does not ship `bluealsa-cli` (`voice/listen.py` uses it to find the headset).
The test speaker, a JBL Clip 3 (2C:FD:B4:DD:BD:A5), also connected over HSP, which is
always CVSD.

**The mSBC rebuild happened.** bluez-alsa v4.3.1 built on the board from
https://github.com/arkq/bluez-alsa (`--enable-msbc --enable-cli --enable-aplay
--enable-systemd`, prefix `/usr`, ALSA plugins in `/usr/lib/aarch64-linux-gnu/alsa-lib`).
Debian's `bluez-alsa-utils` and `libasound2-plugin-bluez` were removed (`apt install` them
back to undo). `bluealsa --help` then lists `hfp-*: CVSD, mSBC`. Drop-in
`/etc/systemd/system/bluealsa.service.d/pocket-hfp.conf`:

    ExecStart=/usr/bin/bluealsa -S --a2dp-force-audio-cd -p a2dp-source -p a2dp-sink -p hfp-ag

- `hsp-ag` is left out: a headset that connects over HSP never gets mSBC.
- `--a2dp-force-audio-cd`: 4.3.1 configured the JBL's A2DP link as 16 kHz mono, and the
  JBL played nothing on it. At 44.1 kHz stereo it plays.
- The AIC8800 advertises transparent SCO and eSCO (LMP features `bf 2e 4d fe d8 3f 7b 87`),
  and bluealsa's AG offers codec negotiation (`+BRSF:2784`).
- **JBL Clip 3: 8 kHz only, on any host.** Its `AT+BRSF=31` lacks codec negotiation and it
  sends no `AT+BAC`; HFP still selects CVSD after the rebuild. Its mic works (speech heard
  at 8 kHz on both stacks).
- **TK-01: not yet tested.** Whether the AIC8800 and the TK-01 negotiate mSBC is still open.

**Interim audio path.** Mic: a USB mic (KTMicro, 12d1:0010, 44.1/48 kHz mono; capture gain
was 0 %, set to 80 % and saved with `alsactl store`), resampled to 16 kHz by
`~/.asoundrc`:

    pcm.pocketmic { type plug  slave { pcm "hw:CARD=Microphone,DEV=0" rate 48000 }
                    rate_converter "speexrate_medium" }

(`libasound2-plugins` for speexrate). Run with
`POCKET_CAPTURE="arecord -q -D pocketmic -t raw -f S16_LE -r 16000 -c 1"`; without it
`voice/listen.py` picks a connected headset's SCO mic first. Speech out: the JBL over A2DP.

**Button.** The JBL's play/pause sends `KEY_PLAYCD` down and up 0.1 s apart however long it
is held, and its other buttons send nothing: `--mode toggle` with the JBL.

**Memory** (`memprobe --mic` with the USB mic, console boot): peak 329 MB (Piper spoke),
7132 MB available at the lowest, nothing in swap; Vosk finish 122 ms after release, 8 s of
audio decoded in 3.3 s, Piper says the dose sentence in 1.86 s. `memory.sh` run with
`POCKET_MEMORY_HIGH=450M POCKET_MEMORY_MAX=500M` (about 1.5x the peak); the memory
controller is delegated and the swap file sits under zram (3.8 GB, priority 100).

**Drug-name gate, owner's voice** (USB mic, JBL button in toggle mode, prompts spoken
through the JBL; `bench-out/gate-radxa-usbmic-20261111`, not committed): **24 of 31 heard as
their drug, 0 as another signed drug.** One was heard as an unsigned drug: ertapenem as
"rifampin", which the bank names with no signed dose, so the pocket held. All 7 misses ended
as not recognised, a hold or a question; none reached a dose. Mic levels on the misses were normal (peak 0.32-0.35, RMS 0.04-0.05).

| Said | Heard | Turn | Synthetic voices (dry-run) heard |
|---|---|---|---|
| cefazolin | suffers own | not recognised | zephyrs allen (3/3 ok) |
| ertapenem | rifampin (base decoder) | hold | rape numb (2/3 ok) |
| levetiracetam | levitt trick them | not recognised | levitt tourists adam (3/3 ok) |
| moxifloxacin | marx if locks him | not recognised | marx if locks isn't (2/3 ok) |
| phytomenadione | fido tim might own | not recognised | fido may die any (2/3 ok) |
| rocephin | role seven | ask | rose finn (3/3 ok) |
| roc | rock rock your roni him | ask | rock / rog (3/3 ok) |

The owner's voice decodes to different sound-alikes than the synthetic voices, so the
spellings made from the dry-run do not cover them. The recordings are saved
(`NNN.wav`), so a spellings change can be scored again with `voice.bench --names --wavs`
without saying the names again.

**The same clips, scored again (2026-11-20, `voice.bench --names --wavs`, no new recording).**
- Main after #5 (signed-only grammar, cefazolin spelled) hears 23 of 31.
- With the new spellings in `grammar/sounds_like.json` ("owner_clips_added") it hears 26 of 31: ertapenem, levetiracetam and moxifloxacin are now heard as their drug.
- Epinephrine and norepinephrine each ask "Epinephrine or norepinephrine?". The bench counts that as "another drug", but it is the confused-pair question from #5, and no dose follows it.
- Three are left unspelled, because each decode holds a word that already means something:
  - phytomenadione: "fido ten made own" holds the number "ten";
  - rocephin: "role seven" holds a number;
  - roc: heard as two names, so it answers "One drug at a time.".
- Ceftriaxone and rocuronium are heard by their generic names.
- The synthetic dry run hears 177 of 183, with 0 heard as another drug.

**Other findings.**
- Debian 12's image has no `rsync`, `unzip`, `rfkill` (in `/usr/sbin`), `sox` or venv
  support (`python3-venv`); SSH was not enabled on first boot.
- The first `sudo systemctl reboot` hung after "Journal stopped" for about 9 minutes and
  came back, probably via the 10-minute hardware watchdog. Not yet rechecked.

## The voice session (2026-11-21)

`voice/push_to_talk.py` is the device itself: press, beep, speak, and the answer is spoken. Drugs and the procedure steps work the same way as typed. Run it from the repo on the board, with the JBL connected.

Typed in, spoken out (no mic; the answer plays on the JBL over A2DP):

    cd ~/edgecdss-pocket && ~/pocket-venv/bin/python -m voice.push_to_talk --typed

Type what you would say at the `>` prompt; the written answer is printed and the spoken one played. Enter while it speaks cuts it off (a typed line is then read as the next one). Ctrl-D or Ctrl-C stops it.

**Bluetooth mic input is parked** (owner, 2026-11-21) until the USB speaker-mic arrives: the owner's run on the JBL's own mic gave no beep and nothing heard, in both toggle and `--enter` modes. The code path below is kept but unproven.

With the JBL's own mic (no USB mic; phone-call quality, 8 kHz CVSD; parked):

    cd ~/edgecdss-pocket && ~/pocket-venv/bin/python -m voice.push_to_talk --mode toggle

With the USB mic plugged in (speech then goes to the JBL over A2DP):

    cd ~/edgecdss-pocket
    POCKET_CAPTURE="arecord -q -D pocketmic -t raw -f S16_LE -r 16000 -c 1" \
      ~/pocket-venv/bin/python -m voice.push_to_talk --mode toggle

**The JBL's A2DP link stalls while its mic is open** (2026-11-21): with the SCO mic recording, a 2 s tone sent to A2DP took 5.7 s to play out, finishing only when the recording stopped; the same tone sent to the SCO sink took 2.4 s. So with the headset's mic, speech goes back over the call link (`PROFILE=sco`, 8 kHz mono on CVSD, 16 kHz on mSBC), and the A2DP speaker is used only with a separate mic.

- **Button:** the JBL's play/pause. Press once, wait for the beep, speak, then press again. A press while it is speaking stops it and listens.
- **Speaker:** the headset's call link when its mic is the mic; otherwise the connected A2DP device that `bluealsa-cli list-pcms` shows. `POCKET_PLAY` overrides; `POCKET_PLAY=null` plays nowhere.
- **Keyboard instead of the button:** `--enter`. Enter starts and Enter stops.
- **Output:** `bench-out/device-<time>/` holds `doses.jsonl` (the start-up line, then each dose), `heard.jsonl` (each utterance: what was heard, the answer in both forms, timings) and one WAV per utterance.
- **Stop:** Ctrl-C.

## How Pocket says each word (2026-11-21)

Every drug name, route, procedure name and command word, numbered and one at a time, so the owner can note the ones that sound wrong:

    sudo systemctl stop pocket
    cd ~/edgecdss-pocket && ~/pocket-venv/bin/python -m tools.say_all
    sudo systemctl start pocket

`--only 7,12` says just those again, `--from 40` starts part way, and `--list` prints the list without speaking. `--from 21 --to 40` says one block. A name that sounds wrong gets its phones in `grammar/spoken_names.tsv` (`voice/say_names.py`): it changes only what is said, never what is shown or logged.

## Power-up and power-off (2026-11-21)

Pocket starts by itself at power-up: no login, no keyboard, no network (owner, 2026-11-21). On a fresh board, one command:

    git clone https://github.com/AI-in-Austere-Medicine-Project/edgecdss-pocket ~/edgecdss-pocket \
      && bash ~/edgecdss-pocket/device/install.sh --speaker 2C:FD:B4:DD:BD:A5

`--speaker` pairs and trusts that speaker (switch it to pairing mode first); without it, the speakers already paired are trusted. The script needs the network and sudo while it runs, and is safe to run again.

**What runs.** `pocket.service` runs `python -m voice.autostart` from `~/edgecdss-pocket` as the board's user, after Bluetooth and bluez-alsa and never after the network, and restarts it 3 s after any exit, however often.
- The voice (Piper, 18 s on this board) loads in a thread while Vosk loads and the speaker is asked to connect.
- The speaker: the connected A2DP speaker, else each paired speaker is asked to connect, every 5 s for the first minute, then every 30 s: each try keeps the radio paging for about 5 s, and the AIC8800 does Wi-Fi and Bluetooth on one chip. A trusted speaker that is switched on connects by itself in between. On connecting: the start-up line; after a drop, "Pocket ready."
- The button is the speaker's own (toggle). None within 10 s: "No button found.", and it keeps looking.
- The mic: the first USB sound card that records, through ALSA's plug at 16 kHz (speex, `/etc/asound.conf`). None: "No microphone found.", again on each press, until one is plugged in; pulled out mid-session: the same.
- Its files: `~/edgecdss-pocket/bench-out/autostart-<time>-<boot id>/`: `doses.jsonl`, `heard.jsonl`, the WAVs and `autostart.jsonl` (loaded, ready, speaker lost, no mic, each with seconds since power-on). Its log: `journalctl -u pocket -f`.
- To use the board by hand (`voice.push_to_talk --typed`), stop it first: `sudo systemctl stop pocket`.
- The drug list: the EMS set only (owner, 2026-11-23). There is no set to choose; `~/.config/edgecdss-pocket/set`, if an earlier version left one, is ignored.
- Wi-Fi, for upkeep over Tailscale only: `pocket-wifi-up.timer` asks NetworkManager every 30 s, from 20 s after power-up, to join the saved network while Wi-Fi is on and not connected. On its own NetworkManager joined the saved (hidden) network only once a scan had seen it: after 3 min, after 47 s, and in two boots never (14 h and 7 min off the network, 2026-11-21/22). With the keeper: joined 22 s after power-on. Wi-Fi turned off on purpose (`nmcli radio wifi off`) stays off.

**A power cut at any time.** What was done:
- The dose log is written and fsynced before the dose is spoken; its directory is fsynced when the file is made. A dose that was heard is on the card.
- No swap on the card (the swap file is commented out of `/etc/fstab`; 8 GB of RAM).
- The system journal is kept in RAM (`/etc/systemd/journald.conf.d/pocket.conf`), so the card is not written all the time. The old journal files are left where they were.
- `noatime` on the root file system: reading a file no longer writes to the card.
- No package updates in the background: `apt-daily`, `apt-daily-upgrade` and `man-db` timers are off. A cut in the middle of a package install is the way to break a Debian system.
- ext4's journal replays at the next boot, and the root file system is checked at boot (`fstab` pass 1).

What risk remains:
- **The card itself.** An SD card cut while it is writing can lose more than the last write, or fail, inside its own controller. No setting on the board prevents that. Lower it with a card made for it (industrial or "high endurance", pSLC), or remove it with a read-only root and a small separate partition for the logs; neither is done.
- **The last utterance.** `heard.jsonl` and the WAVs are not fsynced: the last few seconds before a cut can be missing from them. Doses are not.
- **The clock.** The board has no battery clock. Without the network, the time on a log line can be wrong after a power cut. Every dose-log line also carries the boot id and the seconds since power-on, so the order of doses within one power-on is exact; `power_on` records whether the clock was synchronised.

## What changes from the Pi

- **Memory.** The memory floor is met on a 1 GB or larger board. The memory controller is
  normally on (Armbian and Radxa OS do not disable it). `device/pi-zero/memory.sh` (at tag `pre-v2.0-archive`) (not maintained) then reports
  "memory controller delegated", and the pocket.slice ceiling holds. Its defaults (high 260M,
  max 300M, swap 96M) were placeholders sized for the Pi. Set them from step 8
  (`POCKET_MEMORY_MAX=... bash device/pi-zero/memory.sh`, at tag `pre-v2.0-archive`): about 1.5× the measured peak.
- **Swap.** Armbian sets up zram with `armbian-zram-config`; Radxa OS's setup has not been
  checked. The swap file goes under whichever is there, as on the Pi.
- **Bluetooth.** The controller is a different chip (AIC8800 or Broadcom, not the Pi's
  CYW43436). Bring-up is image-specific (step 4), and wide-band speech (mSBC) must be
  rechecked (step 5).
- **Audio stack.** Same bluez-alsa path. `voice/listen.py` picks the bluealsa SCO PCM first,
  so no code change is needed. On the desktop image, mask PipeWire (step 5) rather than
  switch the code to `pw-record`.
- **Python.** Debian 12 (Radxa OS) has Python 3.11 and Debian 13 (Armbian trixie) has 3.13.
  vosk 0.3.45 and piper-tts have aarch64 wheels for both. The engine needs nothing newer
  than 3.11. Run the tests on the board once:
  `~/pocket-venv/bin/pip install pytest && ~/pocket-venv/bin/python -m pytest -q`.
- **Unchanged.** The model, grammar, spellings, bank, engine, bench and setup scripts. The
  committed grammar is checked against the model's own `am/final.mdl` hash, so it is valid
  on any board running the same model.

## Sources

- Radxa ZERO 3 images and the b6 notes (D8 / AIC8800DS2 support, desktop-only):
  https://github.com/radxa-build/radxa-zero3/releases
- AIC8800 Bluetooth on Armbian, manual `hciattach`; works on Radxa bookworm:
  https://forum.armbian.com/topic/50389-bluetooth-not-working-with-armbian-noble-2404-2025-03-07/
- ZERO 3W Bluetooth reports (rfkill soft block; Radxa b6 working; /dev/ttyS1):
  https://dietpi.com/forum/t/radxa-zero-3w-bluetooth-not-working/20555 and
  https://forum.radxa.com/t/bluetooth-not-working-zero-3w-official-os/24072
- ZERO 3W wireless module (D8, AIC8800, earlier AP6212):
  https://www.cnx-software.com/2023/12/08/radxa-zero-3w-sbc-rockchip-rk3566-8gb-ram-wifi6-raspberry-pi-zero-2-w-form-factor/
- Original Radxa Zero on mainline (Bluetooth working, AP6256): https://wiki.postmarketos.org/wiki/Radxa_Zero_(radxa-zero)
  and Armbian: https://www.armbian.com/radxa-zero/

#!/usr/bin/env bash
# NOT MAINTAINED (clean-up PR B, 2026-12-05). The Pi Zero 2 W was dropped: it is below
# Pocket's memory floor (device/BOARDS.md). Kept for the record, not deleted. On the Radxa,
# device/install.sh does this job; do not run this script there.
# Phase 2 on the Pi Zero 2 W: Vosk, the small English model, the grammar from the bank,
# and a report of the headset's audio and button. Safe to run again.
#   bash device/pi-zero/setup_voice.sh
set -euo pipefail
cd "$(dirname "$0")/../.."

adopted() { python3 -c "import json,sys; print(json.load(open('model/adopted.json'))[sys.argv[1]])" "$1"; }
MODEL="$(adopted name)"          # model/adopted.json
MODEL_URL="$(adopted url)"
MODEL_ZIP_SHA256="$(adopted zip_sha256)"

VENV=${POCKET_VENV:-$HOME/pocket-venv}
echo "== python and vosk ($VENV)"
[ -x "$VENV/bin/python" ] || python3 -m venv --system-site-packages "$VENV"
"$VENV/bin/python" -c "import vosk" 2>/dev/null || "$VENV/bin/python" -m pip install -q vosk==0.3.45
"$VENV/bin/python" -c "import vosk; print('vosk', vosk.__file__)"
PY="$VENV/bin/python"

echo "== model"
mkdir -p models
if [ ! -d "models/$MODEL" ]; then
  curl -sSL -o "models/$MODEL.zip" "$MODEL_URL"
  echo "$MODEL_ZIP_SHA256  models/$MODEL.zip" | sha256sum -c -
  (cd models && unzip -q "$MODEL.zip" && rm "$MODEL.zip")
fi
du -sh "models/$MODEL"

echo "== grammar"
# The grammar is generated on the bench (python3 -m voice.hearing_list MODEL); here only check
# that it was made for this model and this bank. Loading the model twice on a Zero 2 W
# (415 MB) is avoided.
"$PY" - "models/$MODEL" <<'PYEOF'
import json, pathlib, sys
from engine.bank import BANK_DIR, load_bank
from voice.hearing_list import check_model, model_id
g = json.loads(pathlib.Path("voice/hearing_list.json").read_text())
m = model_id(sys.argv[1])
check_model(sys.argv[1], g)      # every file of the model folder, not only am/final.mdl
assert g["bank_hash"] == load_bank(BANK_DIR).hash, "voice/hearing_list.json is for another bank"
print(f"grammar ok: {len(g['words'])} entries, model {m['model']}, bank {g['bank_hash'][:8]}")
PYEOF

echo "== headset mic (bluez-alsa HFP/HSP)"
# The headset's mic is its HFP/HSP profile. bluez-alsa on Raspberry Pi OS starts with
# A2DP only; this drop-in adds the headset profiles. Remove the file to undo.
DROPIN=/etc/systemd/system/bluealsa.service.d/pocket-hfp.conf
if command -v bluealsa >/dev/null && [ ! -f "$DROPIN" ]; then
  sudo mkdir -p "$(dirname "$DROPIN")"
  printf "[Service]\nExecStart=\nExecStart=/usr/bin/bluealsa -S -p a2dp-source -p a2dp-sink -p hfp-ag -p hsp-ag\n" | sudo tee "$DROPIN" >/dev/null
  sudo systemctl daemon-reload && sudo systemctl restart bluealsa
  echo "bluealsa restarted with hfp-ag and hsp-ag: reconnect the headset"
fi
command -v bluealsa-cli >/dev/null && bluealsa-cli list-pcms || true

echo "== audio"
for t in parec pw-record arecord pactl wpctl bluetoothctl; do printf '%-12s %s\n' "$t" "$(command -v $t || echo -)"; done
command -v pactl >/dev/null && { pactl info | grep -E "Server Name|Default Source"; pactl list short sources; pactl list cards | grep -E "Name: bluez|Active Profile"; } || true
command -v bluetoothctl >/dev/null && bluetoothctl devices Connected || true

echo "== input devices (push-to-talk)"
grep -E '^N: Name=|^H: Handlers=' /proc/bus/input/devices | paste - - || true

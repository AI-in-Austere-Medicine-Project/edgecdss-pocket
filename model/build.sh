#!/bin/bash
# Rebuild Pocket's hearing model from grammar/pronunciations.tsv and the bank's drug names
# (owner, 2026-12-01, ADOPTION.md part 2). Off the board: any x86_64 Linux, one folder,
# its own venv, no sudo, no system packages. About 2 minutes and 430 MB at nice 19.
#
#   model/build.sh [WORK]      WORK defaults to ~/vosk-build/pocket
#
# Inputs are model/inputs.json (each pinned by sha256), grammar/pronunciations.tsv (the
# owner's reading; a line not read is refused) and the signed drug names from the bank.
# The graph is a lookahead graph (HCLr.fst + Gr.fst), so Pocket still hands the model its
# closed word list at run time. Every other file is the shipped zip's, unchanged.
# Output: WORK/out/vosk-model-small-en-us-0.15-pocket-<fp12>/ and its .zip, where fp12 is the
# start of the model's fingerprint (voice/hearing_list.model_fingerprint). The same inputs give
# byte-identical files.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${1:-$HOME/vosk-build/pocket}"
NAME=vosk-model-small-en-us-0.15-pocket
mkdir -p "$WORK/dl" "$WORK/out"
WORK="$(cd "$WORK" && pwd)"
export PYTHONHASHSEED=0                 # the package's scripts iterate over sets
input() { python3 -c "import json,sys; print(json.load(open('$REPO/model/inputs.json'))['$1']['$2'])"; }

fetch() {   # fetch KEY: download once, refuse a file that does not match its pin
  local url sha f
  url="$(input "$1" url)"; sha="$(input "$1" sha256)"; f="$WORK/dl/$(basename "$url")"
  if [ ! -f "$f" ]; then
    curl -sSL -o "$f.part" "$url"
    mv "$f.part" "$f"
  fi
  echo "$sha  $f" | sha256sum -c --quiet - || { echo "REFUSED: $f does not match model/inputs.json" >&2; exit 1; }
  echo "$f"
}

echo "== inputs"
ZIP="$(fetch model_zip)"; PKG_TGZ="$(fetch compile_package)"; KALDI_TGZ="$(fetch kaldi)"
K="$WORK/kaldi"
[ -d "$K/src" ] || tar -xzf "$KALDI_TGZ" -C "$WORK"
# The tarball was made on Colab: its library links point into /content/kaldi. Point them here.
find "$K" -type l -lname '/content/kaldi/*' | while read -r l; do
  ln -sfn "$K/$(readlink "$l" | sed 's|^/content/kaldi/||')" "$l"
done
[ -z "$(find "$K" -xtype l | head -1)" ] || { echo "REFUSED: broken links in $K" >&2; exit 1; }
PKG="$K/egs/ac/pkg"
if [ ! -d "$PKG/db" ]; then
  mkdir -p "$K/egs/ac" && tar -xzf "$PKG_TGZ" -C "$K/egs/ac"
  mv "$K/egs/ac/vosk-model-small-en-us-0.15-compile-colab" "$PKG"
fi
[ -x "$WORK/venv/bin/python" ] || python3 -m venv "$WORK/venv"
"$WORK/venv/bin/python" -m pip install -q "phonetisaurus==$(python3 -c "import json; print(json.load(open('$REPO/model/inputs.json'))['phonetisaurus'])")"

echo "== the owner's pronunciations and the drug names"
B="$WORK/build"
rm -rf "$B" && mkdir -p "$B" && cd "$B"
cp -r "$PKG/db" "$PKG/conf" . && cp "$PKG/dict.py" "$PKG/get_vocab.py" .
ln -s "$PKG/utils" utils && ln -s "$PKG/steps" steps
mkdir -p exp/tdnn && cp "$PKG"/exp/tdnn/{final.mdl,tree,cmvn_opts,frame_subsampling_factor} exp/tdnn/
(cd "$REPO" && python3 -m model.lexicon extra-dic "$B/db/extra.dic" && python3 -m model.lexicon phrases "$B/db/extra.txt")
(cd "$REPO" && python3 -m model.lexicon unread "$B/db/en.dic.orig" "$B/db/extra.txt")
# The full dictionary the shipped graph was built from, less every word the owner ruled on.
awk 'NR==FNR{o[$1]=1;next} !($1 in o)' db/extra.dic db/en.dic.orig > db/en.dic
cat > path.sh <<PATHEOF
export KALDI_ROOT=$K
export PATH=\$PWD/utils:$K/src/bin:$K/tools/openfst-1.8.0/bin:$K/src/fstbin:$K/src/lmbin:$K/src/latbin:$K/src/nnet3bin:\$PWD:\$PATH
export LD_LIBRARY_PATH=$K/src/lib:$K/tools/openfst-1.8.0/lib:$K/tools/OpenBLAS/install/lib:$K/tools/openfst-1.8.0/lib/fst
PATHEOF
. "$WORK/venv/bin/activate"
. ./path.sh

echo "== lexicon and language model"
mkdir -p data/dict && cp db/phone/* data/dict
python3 ./dict.py > data/dict/lexicon.txt
python3 ./get_vocab.py > data/mix.vocab
ngramsymbols data/mix.vocab data/mix.syms
farcompilestrings --fst_type=compact --symbols=data/mix.syms --keep_symbols --unknown_symbol="[unk]" db/extra.txt data/extra.far
ngramcount --order=3 data/extra.far - | ngramprint --integers | grep -v "<unk>" | ngramread | ngrammake --method=witten_bell - data/extra.mod
gunzip -c db/en-50k-0.4-android.lm.gz | ngramread --renormalize_arpa --ARPA --symbols=data/mix.syms - data/en-us.mod
ngrammerge --method="bayes_model_merge" --normalize --alpha=0.95 --beta=0.05 data/en-us.mod data/extra.mod data/en-us-mix.mod
ngramprint --ARPA data/en-us-mix.mod | gzip -c > data/lm.gz

echo "== lookahead graph"
utils/prepare_lang.sh data/dict "[unk]" data/lang_local data/lang
utils/mkgraph_lookahead.sh --self-loop-scale 1.0 data/lang exp/tdnn data/lm.gz exp/tdnn/lgraph

echo "== the model"
O="$WORK/out/$NAME"
rm -rf "$O" "$WORK/out/unzip" && mkdir -p "$WORK/out/unzip"
python3 -c "import zipfile,sys; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$ZIP" "$WORK/out/unzip"
mv "$WORK/out/unzip/vosk-model-small-en-us-0.15" "$O" && rmdir "$WORK/out/unzip"
G=exp/tdnn/lgraph
cp "$G/HCLr.fst" "$G/Gr.fst" "$G/disambig_tid.int" "$O/graph/"
cp "$G/phones/word_boundary.int" "$O/graph/phones/"
python3 - "$O" "$REPO" "$B" <<'PYEOF'
import hashlib, json, pathlib, sys
o, repo, b = (pathlib.Path(p) for p in sys.argv[1:])
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
inputs = json.loads((repo / "model" / "inputs.json").read_text())
(o / "POCKET_MODEL.json").write_text(json.dumps({
    "built_by": "edgecdss-pocket model/build.sh",
    "inputs": {k: v["sha256"] for k, v in inputs.items() if isinstance(v, dict)},
    "phonetisaurus": inputs["phonetisaurus"],
    "pronunciations_tsv_sha256": sha(repo / "grammar" / "pronunciations.tsv"),
    "phrases_sha256": sha(b / "db" / "extra.txt"),
    "phrases": len((b / "db" / "extra.txt").read_text().splitlines()),
    "graph": {f: sha(o / "graph" / f) for f in ("HCLr.fst", "Gr.fst")},
}, indent=1, sort_keys=True) + "\n")
PYEOF
FP="$(cd "$REPO" && python3 -c "import sys; from voice.hearing_list import model_fingerprint; print(model_fingerprint(sys.argv[1]))" "$O")"
rm -rf "$O-${FP:0:12}" && mv "$O" "$O-${FP:0:12}"
NAME="$NAME-${FP:0:12}"; O="$WORK/out/$NAME"
echo "model_sha256 $FP"
(cd "$WORK/out" && find "$NAME" -exec touch -d 2020-12-08T00:00:00Z {} + && rm -f "$NAME.zip" \
  && find "$NAME" -type f | LC_ALL=C sort | python3 -c "import sys,zipfile
z = zipfile.ZipFile('$NAME.zip', 'w', zipfile.ZIP_DEFLATED)
for f in sys.stdin.read().split():
    z.write(f)
z.close()")
ls -la "$O/graph" && sha256sum "$WORK/out/$NAME.zip"

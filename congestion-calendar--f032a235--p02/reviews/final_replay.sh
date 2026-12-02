#!/usr/bin/env bash
set -euo pipefail
review=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
project=$(dirname -- "$review")
name=congestion-calendar--f032a235--p02
revision=ca1dcb54376c2ec7041da14b9ad388ece1169529
raw=${PSPLIB_DIR:-$PWD}
if [[ ! -r "$raw/j30.zip" || ! -r "$raw/j30opt.txt" ]]; then
    cat >&2 <<'HELP'
Set PSPLIB_DIR to a directory containing the official J30 instance ZIP and OPT table.
To download both into a new temporary directory, run these commands and repeat this script:
export PSPLIB_DIR=$(mktemp -d)
curl -fL 'https://www.om-db.wi.tum.de/psplib/download_dataset.php?format=zip&mode=sm&set=j30' -o "$PSPLIB_DIR/j30.zip"
curl -fL 'https://www.om-db.wi.tum.de/psplib/download_solution.php?mode=sm&set=j30&type=opt' -o "$PSPLIB_DIR/j30opt.txt"
HELP
    exit 2
fi
raw=$(cd -- "$raw" && pwd -P)
if [[ "${project##*/}" != "$name" ]]; then
    echo "Run this script from its published $name/reviews directory." >&2
    exit 2
fi
out=$(mktemp -d "${TMPDIR:-/tmp}/f032-P02-replay.XXXXXXXX")
out=$(cd -- "$out" && pwd -P)
printf 'Reproduction directory: %s\n' "$out"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export XDG_CACHE_HOME="$out/cache" MPLCONFIGDIR="$out/mpl" TMPDIR="$out"
mkdir -p "$out/data" "$out/cache" "$out/mpl"
if repo=$(git -C "$project" rev-parse --show-toplevel 2>/dev/null) &&
   git -C "$repo" cat-file -e "$revision:$name" 2>/dev/null; then
    printf 'Replaying Git revision %s\n' "$revision"
    git -C "$repo" archive "$revision" "$name" | tar -x -C "$out"
else
    printf 'Replaying packaged project, verifying code and data for %s\n' "$revision"
    mkdir "$out/$name"
    tar -C "$project" --exclude='./reviews' --exclude='__pycache__' -cf - . | tar -x -C "$out/$name"
    python - "$out/$name" <<'PYTHON'
from hashlib import sha256
from pathlib import Path
import sys

root = Path(sys.argv[1])
digest = sha256()
for path in sorted(root.rglob("*"), key=lambda p: p.as_posix()):
    if not path.is_file():
        continue
    rel = path.relative_to(root)
    if rel.suffix == ".py" or rel.name == "verify.sh" or rel.parts[0] in ("examples", "results"):
        digest.update(rel.as_posix().encode() + b"\0" + sha256(path.read_bytes()).digest())
if digest.hexdigest() != "7a01fbea9c3eb515cedfccf4c145d3d8955d16ede4261c6850660c2f652af733":
    sys.exit("Project code/data differs from the reviewed snapshot. Use a full clone containing the stated revision.")
PYTHON
fi
cd "$out/$name"
set -x
date -u +%FT%TZ
uname -smr
python -VV
python -c 'import scipy,numpy; print(scipy.__version__,numpy.__version__)'
python v0.py > "$out/data/v0.json"
cmp "$out/data/v0.json" results/v0.json
python -m unittest -v
python experiment.py --out "$out/data"
python "$review/science_r_oracle.py" .
sha256sum "$raw/j30.zip" "$raw/j30opt.txt"
python psplib_j30.py "$raw/j30.zip" "$raw/j30opt.txt" "$out/data/j30.csv" > "$out/data/j30-summary.txt"
cat "$out/data/j30-summary.txt"
for file in "$out"/data/*; do cmp "$file" "results/${file##*/}"; done
python "$review/final_oracle.py" "$out/data" "$raw"
echo OUTPUTS_MATCHED

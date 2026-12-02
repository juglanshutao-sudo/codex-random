#!/usr/bin/env bash
set -euo pipefail
review=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
project=$(dirname -- "$review")
name=step-pair--f032a235--p01
revision=c7a2166059cb923950ca6099c47e547d1a29a765
if [[ "${project##*/}" != "$name" ]]; then
    echo "Run this script from its published $name/reviews directory." >&2
    exit 2
fi
out=$(mktemp -d "${TMPDIR:-/tmp}/f032-P01-replay.XXXXXXXX")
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
if digest.hexdigest() != "168be2f02e53c21abc28b7971a6764afef3a3456e030fb9edbfda9686b481208":
    sys.exit("Project code/data differs from the reviewed snapshot. Use a full clone containing the stated revision.")
PYTHON
fi
cd "$out/$name"
set -x
date -u +%FT%TZ
uname -smr
python -VV
python -c 'import numpy,matplotlib; print(numpy.__version__,matplotlib.__version__)'
python evidence/v0/probe.py
python -m unittest -v
python run_study.py --out "$out/data"
python plot_results.py --data "$out/data"
python gain_study.py --out "$out/data/v3" --edge-data "$out/data/edge_windows.csv"
diff -qr "$out/data" results
python "$review/science_m_probe.py"
python "$review/science_r_oracle.py" "$out/data"
python "$review/final_oracle.py" "$out/data/v3"
echo OUTPUTS_MATCHED

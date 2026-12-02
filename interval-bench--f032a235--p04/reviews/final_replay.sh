#!/usr/bin/env bash
set -euo pipefail
review=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
project=$(dirname -- "$review")
name=interval-bench--f032a235--p04
revision=60ec3c715d42b0eb7e88e1f68f54740c1bdb0797
if [[ "${project##*/}" != "$name" ]]; then
    echo "Run this script from its published $name/reviews directory." >&2
    exit 2
fi
out=$(mktemp -d "${TMPDIR:-/tmp}/f032-P04-replay.XXXXXXXX")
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
if digest.hexdigest() != "22cea65a61afa35bf12a024d14a032a15fd7fcf5d1c9ab39751a90f48e86efcc":
    sys.exit("Project code/data differs from the reviewed snapshot. Use a full clone containing the stated revision.")
PYTHON
fi
cd "$out/$name"
set -x
date -u +%FT%TZ
uname -smr
python -VV
python -c 'import scipy,numpy,matplotlib; print(scipy.__version__,numpy.__version__,matplotlib.__version__)'
python v0.py > "$out/data/v0.csv"
python bench.py examples/lines.csv > "$out/data/example.csv"
python checks.py
python study.py --out "$out/data"
python exact_baselines.py "$out/data/cells.csv" "$out/data/exact_baselines.csv"
python counterexample.py --data "$out/data" --out "$out/data"
python plot.py "$out/data/cells.csv" "$out/data/coverage.png"
for file in "$out"/data/*; do cmp "$file" "results/${file##*/}"; done
python "$review/science_m_probe.py"
python "$review/final_oracle.py" "$out/data"
echo OUTPUTS_MATCHED

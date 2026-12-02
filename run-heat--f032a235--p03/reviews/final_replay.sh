#!/usr/bin/env bash
set -euo pipefail
review=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
project=$(dirname -- "$review")
name=run-heat--f032a235--p03
revision=58d5e9f8171f93b1639471bc679d4bb57b8f3e17
if [[ "${project##*/}" != "$name" ]]; then
    echo "Run this script from its published $name/reviews directory." >&2
    exit 2
fi
out=$(mktemp -d "${TMPDIR:-/tmp}/f032-P03-replay.XXXXXXXX")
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
if digest.hexdigest() != "477bd5f359737e7f526fb3b18b04d8a325cab125db34e570c4a7b33572a8f732":
    sys.exit("Project code/data differs from the reviewed snapshot. Use a full clone containing the stated revision.")
PYTHON
fi
cd "$out/$name"
set -x
date -u +%FT%TZ
uname -smr
python -VV
sh -x verify.sh
PYTHONPATH=. python "$review/lead_m_probe.py"
python "$review/final_oracle.py" .
echo OUTPUTS_MATCHED

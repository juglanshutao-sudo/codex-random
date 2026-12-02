set -uexo pipefail
review=/workspace/scratch/f032-reviews/P03
out=$(mktemp -d /tmp/f032-SFINAL-P03.XXXXXX)
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TMPDIR="$out"
git -C /workspace/codex-random rev-parse 58d5e9f8
git -C /workspace/codex-random archive 58d5e9f8 run-heat--f032a235--p03 | tar -x -C "$out"
cd "$out/run-heat--f032a235--p03"
date -u +%FT%TZ
uname -smr
python -VV
sh -x verify.sh
PYTHONPATH=. python "$review/lead_m_probe.py"
echo OUTPUTS_MATCHED

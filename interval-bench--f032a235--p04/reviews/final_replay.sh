set -uexo pipefail
review=/workspace/scratch/f032-reviews/P04
out=$(mktemp -d /tmp/f032-SFINAL-P04.XXXXXX)
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 XDG_CACHE_HOME="$out/cache" MPLCONFIGDIR="$out/mpl"
mkdir -p "$out/data" "$out/cache" "$out/mpl"
git -C /workspace/codex-random rev-parse 60ec3c71
git -C /workspace/codex-random archive 60ec3c71 interval-bench--f032a235--p04 | tar -x -C "$out"
cd "$out/interval-bench--f032a235--p04"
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
echo OUTPUTS_MATCHED

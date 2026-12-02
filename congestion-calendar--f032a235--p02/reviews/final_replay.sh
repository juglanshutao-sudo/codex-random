set -uexo pipefail
review=/workspace/scratch/f032-reviews/P02
out=$(mktemp -d /tmp/f032-SFINAL-P02.XXXXXX)
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 XDG_CACHE_HOME="$out/cache" MPLCONFIGDIR="$out/mpl"
mkdir -p "$out/data" "$out/cache" "$out/mpl"
git -C /workspace/codex-random rev-parse ca1dcb54
git -C /workspace/codex-random archive ca1dcb54 congestion-calendar--f032a235--p02 | tar -x -C "$out"
cd "$out/congestion-calendar--f032a235--p02"
date -u +%FT%TZ
uname -smr
python -VV
python -c 'import scipy,numpy,matplotlib; print(scipy.__version__,numpy.__version__,matplotlib.__version__)'
python v0.py > "$out/data/v0.json"
cmp "$out/data/v0.json" results/v0.json
python -m unittest -v
python experiment.py --out "$out/data"
python "$review/science_r_oracle.py" .
sha256sum /workspace/scratch/f032-psplib/*
python psplib_j30.py /workspace/scratch/f032-psplib/j30.zip /workspace/scratch/f032-psplib/j30opt.txt "$out/data/j30.csv" > "$out/data/j30-summary.txt"
cat "$out/data/j30-summary.txt"
for file in "$out"/data/*; do cmp "$file" "results/${file##*/}"; done
echo OUTPUTS_MATCHED

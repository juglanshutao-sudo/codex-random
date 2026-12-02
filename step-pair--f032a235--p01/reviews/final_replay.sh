set -uexo pipefail
review=/workspace/scratch/f032-reviews/P01
out=$(mktemp -d /tmp/f032-SFINAL-P01.XXXXXX)
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 XDG_CACHE_HOME="$out/cache" MPLCONFIGDIR="$out/mpl"
mkdir -p "$out/data/v3"
git -C /workspace/codex-random rev-parse c7a21660
git -C /workspace/codex-random archive c7a21660 step-pair--f032a235--p01 | tar -x -C "$out"
cd "$out/step-pair--f032a235--p01"
date -u +%FT%TZ
uname -smr
python -VV
python -c 'import scipy,numpy,matplotlib; print(scipy.__version__,numpy.__version__,matplotlib.__version__)'
python evidence/v0/probe.py
python -m unittest -v
python run_study.py --out "$out/data"
python plot_results.py --data "$out/data"
python gain_study.py --out "$out/data/v3" --edge-data "$out/data/edge_windows.csv"
diff -qr "$out/data" results
python "$review/science_m_probe.py"
python "$review/science_r_oracle.py" "$out/data"
echo OUTPUTS_MATCHED

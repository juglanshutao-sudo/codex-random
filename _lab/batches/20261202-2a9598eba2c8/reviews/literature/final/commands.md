# 冻结终审的命令与环境

评审 /root/review_literature，批次 20261202-2a9598eba2c8。终审在 Python 3.12.14、Node v24.22.3 上运行。四个项目分别从同一提交的子树展开。复验可在库根目录运行下列准备命令，输出目录取新建的临时目录。

```bash
set -eo pipefail
sha=44e09bf54b64356fb7cbf45fe6a309ec8c31ae79
reviews="$PWD/_lab/batches/20261202-2a9598eba2c8/reviews/literature"
audit=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for d in loadmix-odds--2a9598--p01 axis-stripe--2a9598--p02 before-the-draw--2a9598--p03 fringe-ledger--2a9598--p04; do
  mkdir -p "$audit/tree/$d"
  GIT_NO_LAZY_FETCH=1 git archive "$sha:$d" | tar xf - -C "$audit/tree/$d"
done
```

## P01

```bash
cd "$audit/tree/loadmix-odds--2a9598--p01"
python -B -m unittest -v
python -B "$reviews/P01-check.py" "$PWD"
python -B "$reviews/final/P01-area.py" "$PWD"
python -B envelope_study.py "$audit/P01-out"
python -B verify_precision.py
python -B loadmix.py study "$audit/P01-out"
for f in envelopes.csv envelopes.json exact.csv phase.csv simulation.csv study.json; do
  cmp "evidence/$f" "$audit/P01-out/$f"
done
```

## P02

```bash
cd "$audit/tree/axis-stripe--2a9598--p02"
python -B verify.py
python -B "$reviews/P02-check.py" "$PWD"
python -B spectrum.py --out "$audit/P02-out"
python -B subspace.py --out "$audit/P02-out"
for f in spectrum.csv subspace.csv; do cmp "evidence/$f" "$audit/P02-out/$f"; done
```

## P03

```bash
cd "$audit/tree/before-the-draw--2a9598--p03"
python -B -m unittest -v
python -B "$reviews/P03-check.py" "$PWD"
python -B census.py -n 4 --out "$audit/P03-out"
for f in profiles.csv summary.json comparison.csv cross.json; do
  cmp "evidence/census4/$f" "$audit/P03-out/$f"
done
python -B research/check_cross.py "$audit/P03-out/comparison.csv"
python -B draw.py ABCD ABCD BADC BADC
```

## P04

```bash
cd "$audit/tree/fringe-ledger--2a9598--p04"
node test.js
node "$reviews/P04-check.js" "$PWD"
node experiment.js "$audit/P04-out"
node column-experiment.js "$audit/P04-out"
for f in seeds.csv summary.json column-seeds.csv column-summary.json; do
  cmp "evidence/$f" "$audit/P04-out/$f"
done
```

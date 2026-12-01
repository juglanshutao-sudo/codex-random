# 复跑研究 V1 的独立检查

四个项目目录的 reviews/ 下分别保存文献、方法、独立复现报告。报告里的临时路径记录评审当时的运行位置。这里保留原核算代码，主智能体将数据路径改成相对于实验检出目录定位，计算内容未变。Python 3.12、NumPy、SciPy，绘图另需 Matplotlib。

在仓库根目录执行以下命令，可用临时目录单独导出被审版本。实验目录可在复验后保留。

```sh
audit_tools="$PWD/_lab/batches/20261201-33f78d6c/review-tools"
audit_tree="$(mktemp -d)"
git archive 3565899872cb7901187c07f7810504dc7453df13 -- pulse-sieve--33f78d6c--p01 stencil-wind--33f78d6c--p02 clock-orchard--33f78d6c--p03 strata-draw--33f78d6c--p04 | tar -x -C "$audit_tree"
cd "$audit_tree"
for slot in 01 02 03 04; do
  OPENBLAS_NUM_THREADS=1 python -B "$audit_tools/independent.py" "p$slot"
  OPENBLAS_NUM_THREADS=1 python -B "$audit_tools/probe$slot.py"
done
```

check01.py、check03.py、check04.py 是复现评审对重算目录追加的核查。例如 P01 运行 PYTHONPATH 指向其项目目录，并把 study.py 输出目录作为唯一参数传给 check01.py。P02 的反例直接用项目 CLI 即可重现，具体命令在项目报告里。

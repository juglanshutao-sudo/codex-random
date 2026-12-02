# P02 热场罗盘独立复现

独立评审丙（/root/research_reproduce），2026-12-01 UTC，未参与项目实现。被审提交为 `24d3793c3affd901839f9562e5f8dbc12ca9acc5`。只读工作树为 `/workspace/lab-review2`，结果位于 `/tmp/a77-reprod-p02`。Linux x86_64、CPython 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8，绘图后端 Agg。

## 原实验与核对

```sh
cd /workspace/lab-review2/projects/*--p02
d=/tmp/a77-reprod-p02
mkdir -p "$d/mpl"
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$d/mpl" MPLBACKEND=Agg
python -m unittest -v
python verify.py results
python heat_compass.py study --output "$d"
python verify.py "$d"
python v0_symbol.py > "$d/v0_symbol.csv"
for f in convergence.csv equal_radius.csv stability.csv v0_symbol.csv heat-compass.png; do cmp "results/$f" "$d/$f" || exit 1; done
```

8 个测试通过。四份 CSV 分别有 108 个主收敛条件、8 个等波长对照、1,458 个带符号的稳定性记录及 18 个 V0 条件。四份 CSV 与 PNG 均与提交逐字节一致。解析验算器分别在作者表与重跑表上通过。轴向模 r=1/6、对角模 r=1/12 在 48→96 的显式误差阶均约 4.0017，交换比例约为 2.00，混合场约为 2.00。r=0.26 的偶数格点棋盘扰动会放大。

## 独立波向

```sh
python heat_compass.py probe --mode -3 2 --ratio tuned --base-grid 32 --base-steps 8 > "$d/extra.csv"
```

选择已解析的负斜率模 (−3,2)，调谐值为 (81+16)/(6×13²)=97/1014，网格为 32、64、128，步数为 8、32、128。显式相对 RMS 依次为 5.1584921×10⁻⁵、3.1656887×10⁻⁶、1.9695511×10⁻⁷，两档阶数 4.02636、4.00658。独立按上式 r 计算 f=4r[sin²(3π/N)+sin²(2π/N)]、s=4π²×13r/N²，每法的每步对数增益依次取 log(1−f)、−log(1+s)、−log(1+f)、−f。把输出误差与 |expm1(步数×(对数增益+s))| 比较，四方法三网格的 12 行绝对差均小于 2×10⁻¹³。该测试支持可分辨固定单模的方向性抵消，未发现阻断本实验的数值或证据缺陷。

## 修订验收 · 2026-12-01 UTC

独立评审丙从 Git 归档 `06de4de48a83f245d071c9edca400411a06b21b3` 导出本项目，在上文相同环境复验。把 results 复制至临时目录后运行 `python -B verify.py /tmp/a77-reprod-followup-06de4de/change-one`，原表退出 0。只把 convergence.csv 中 axis、fd-backward、r=1/24、N=48 的 order 由 1.9967334897356328 改为 99，原命令退出 1，报出该行并给出正确预期值 1.9967334897356328。恢复原 CSV 后原命令再次退出 0。此前漏检的单值错误已能检出。本项目从该 SHA 到 `f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9` 的目录差异为空。

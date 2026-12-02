# P03 正反读数台独立复现

独立评审丙（/root/research_reproduce），2026-12-01 UTC，未参与项目实现。被审提交为 `24d3793c3affd901839f9562e5f8dbc12ca9acc5`。只读工作树为 `/workspace/lab-review2`，输出位于 `/tmp/a77-reprod-p03`。Linux x86_64、CPython 3.12.14、Matplotlib 3.10.8（Agg），额外验算使用 NumPy 2.3.5。

## 原实验与核对

```sh
cd /workspace/lab-review2/projects/*--p03
d=/tmp/a77-reprod-p03
mkdir -p "$d/mpl"
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$d/mpl" MPLBACKEND=Agg
python -m unittest -v
python exact_check.py > "$d/v0-exact.txt"
python drift.py experiment --out "$d"
python drift.py analyze examples/delayed-abba.csv --sigma 1 > "$d/analyzed-example.json"
for f in conditions.csv readings.csv timing-sweep.csv timing-sweep.svg summary.json v0-exact.txt analyzed-example.json; do cmp "evidence/$f" "$d/$f" || exit 1; done
```

10 个测试通过。固定种子 4107，有噪声条件各重复 10,000 次。9 个场景 × 3 种估计量的 27 行全部满足预定均值与方差容差。上述 7 个产物均与提交逐字节一致，读数表 228 行是规定的示例审计记录，固定窗移时扫描 19 行。另对逐行数据以 NumPy 伪逆 `pinv(column_stack([sign, ones, time]))[0]` 计算时刻校正权，等权使用 sign/4。重算理论偏差 a·(w·t)+q·(w·t²) 与方差 σ²(w·w)，27 行与证据的绝对差都小于 10⁻¹³；经验值逐行重新套用公布的阈值，全部通过。末读迟到时校正消除线性漂移，白噪声方差由 1/4 增至 35/136。

## 新边界输入

```sh
cat > "$d/pickup.csv" <<'CSV'
time_s,sign,reading_uv
7,1,13
8,-1,-7
12,-1,-15
16,1,-5
CSV
python drift.py analyze "$d/pickup.csv" --sigma 0 > "$d/pickup.json"
```

构造真实信号 7 µV、零位 4 µV、斜率 −2 µV/s，叠加与极性同号的 2 µV 串扰。设 τ=t−7，观察式为 y=s×7+4−2τ+s×2。校正权给出的线性矩约 1.39×10⁻¹⁶，估计却为 9 µV，等权为 7.5 µV。无串扰、真实信号为 9 µV 会产生完全相同的数据。这个可识别性边界支持 README 对极性相关偏移的限制。模拟结论可复现，未发现阻断本实验的数值或证据缺陷。

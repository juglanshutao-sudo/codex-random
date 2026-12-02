# P04 V3 最终独立复现

实际 task ID `/root/science_repro`，独立评审丙，未参与实现。2026-12-01 UTC，Linux x86_64、CPython 3.12.14，仅标准库。冻结 commit `54feda50fd6062c8706c337e0859d36c693d90c4`、项目 tree `eab216f155c5cfefe186c0417c10a13839ef10b1`。从 `/workspace/intake-deda/snapshots/P04/54feda50fd60/pipeline-frontier--deda--p04` 运行，`d=/tmp/independent-deda/p04v3`；V1 条件与结果保留于同目录 repro.md。

## 实跑和原反例

```sh
python -B check.py
python -B study.py study "$d/study"
python -B recovery.py "$d/recovery"
hash1="$PWD/evidence/study.sha256"
hash2="$PWD/evidence/recovery.sha256"
(cd "$d/study" && sha256sum -c "$hash1")
(cd "$d/recovery" && sha256sum -c "$hash2")
```

8 项契约测试通过，原研究四文件、新研究三文件共七个 SHA 均通过。另解压 evidence/recovery-traces.csv.gz，内容与新生成 CSV 逐字相同。新原始恢复轨迹 SHA-256 为 `11b6d779ea618790485e138a3a6cd1e3b7d1985ea7ee1e5dcd4f05400d2429bf`。按 repro.md 重放零需求以及仅首期 40 件的需求脉冲，三策略的空需求服务率仍为 None、成本 28；第 3 期到店清还 24 件后，顾客欠单归零。

对超出双精度逐整数可区分范围的 n=2^53+1，24 期常量历史、(2,3) 提前期、缓冲 4，三策略目标均精确为 (27021597764222983,54043195528445966)，等于 (3n+4,6n+8)。另取 h[i]=2^70+((9i+7) mod 23)，独立使用 Fraction 按未来各期逐项加和、最后 ceil 的真值，三策略 × 四种运输期 (1,1)、(2,3)、(15,16)、(43,21) 的 12 对目标全部吻合。大整数检验针对补货目标的精确舍入。

## 恢复与右删失

未调用 first_clear_window，自行从 3456 行新恢复轨迹按种子与策略分组，每组 48 期。用候选窗口 `sum(backlogs[e-12:e]) == 0` 找首个 12≤e≤48 的终点，逐条核对 72 行的 event、observed_periods、confirmation_t；无解的最后一列为空。再从这些独立记录取累计过半时间，以及 min(观察窗,确认时间) 的均值。

| 策略 | 确认 | 右删失 | 半数确认期 | 48 期受限等待均值 |
|---|---:|---:|---:|---:|
|mean|0|24|未达到|48.0000|
|seasonal|24|0|29|31.2917|
|corrected|18|6|38|35.9167|

**判断**　支持原主比较、超大整数目标修正及登记的持续清欠分析。滚动均值 24 次都观察到 48 期，未见确认；不可将 48 当作其实际恢复期。首次连续一季无欠单只刻画该窗口，允许之后再次积欠。成本与服务到真实经营场景的外推仍需实际数据。

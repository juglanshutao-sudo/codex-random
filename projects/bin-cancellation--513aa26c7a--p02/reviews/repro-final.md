# 20261202-513aa26c7a / P02 / 独立复现终审

独立复现终审，冻结提交 `82e4d3744c63ada289196be8ae8d328a8f681f84`。从该提交独立导出项目后，以普通用户 CLI 在 Linux x86_64、CPython 3.12.14 环境执行。

**声明范围内通过。** V1 的图标题误述已修复，新增等频规则在重复概率、等距切点和请求箱数超限时与文档一致。

对 24 次预测的原始完全校准输入重跑，三项 ECE 读数全为 0，Brier=13/96。用 Inkscape 1.4 把新 SVG 实际渲染为 800×520 PNG 并打开观察。标题改为 “Reliability by forecast probability”，四个重合统计点能同时看到橙色外圈与青色菱形。图面列出 4 个占用箱中 0 个有抵消、共 5 箱，符合证书。复验图见 `repro-final-calibrated.png`。

新构造三个概率层，次数 4、2、4，第二层分成 1/2 与 0.50 两条输入。目标秩为 5 时，累计 4 和 6 等距。nearest 遵循先取较小累计量，给 4/6，crossing 给 6/4，两者最大差均为 1。请求 7 箱时给 4、2、4，标出缺 4 箱，最大差 18/7。请求 1 箱时 ECE 由 1/5 降为 0，抵消 1/5，各配置 Brier 均为 1/4。

```sh
python3 -B reviews/repro-final-probe.py
python3 -B run.py reviews/repro-calibrated.csv --edges 0,1/4,1/2,3/4,9/10,1 --reps 19 --seed 713 --out zero
inkscape zero/reliability.svg --export-filename=zero.png
python3 -B verify.py
```

通过 12 项，独立 CLI 逐案输出见 `repro-final-output.txt`。等频切点保持同值层完整。三箱以上 nearest 是按累计秩逐点选取，仍会错过全局最小的最大次数差，README 已给出实测反例。结论适用于固定汇总表和声明的独立抽样假设。

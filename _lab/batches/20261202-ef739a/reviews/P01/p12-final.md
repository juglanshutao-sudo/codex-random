# P01 独立终审 · 时序均衡与局部复测

评审人 p12。复制隔离后的交付源码运行，以下文件与提交 `3a836ac358e8c9b9943718df2a7fa77f0ef6fb30` 对应路径逐字节相同。在同一 Linux 主机 CPython 3.12.14 上复测。

三项原测试通过。重新运行两种 supplement，balanced 的 126 对输入有 1,512 个计时块观测、9,072 次调用；resolution 的 108 对输入有 1,296 个观测、10,368 次调用。作者的审计器重新解算两组数据。另按原始 trials.csv 自行核算两个阶段的归档及复验数据，每个 id 的两种方法各有三次先跑，逐种子比值与对应 summary 完全相符。之前几何组与先后次序的混杂已修正。

P09 和 P13 提出的离散性、极短计时开销有逐种子读数、三种校准函数及两档批量作为依据。复验的 n=512、R=0 打散种子比值为 0.99215 至 1.03948，中位数 1.01195，再次跨过 1。V3 精细采样是另一种频数分布，不能把某次变号区间当作普适边界。V1 的 H2/H3 保留为拒绝。未发现影响所报告有限样本结论的遗留错误。

执行 `python -B -m unittest -v`、`python -B scar.py supplement balanced /tmp/p12f-scar-b`、`python -B scar.py supplement resolution /tmp/p12f-scar-r`、`python -B audit_supplement.py evidence/v2 evidence/v3` 及对两个新目录的同一审计。另从项目目录执行评审脚本并传入各结果目录。[独立核算](p12-final-check.py) · [复验计时与汇总](p12-final-timing.json.gz)

## 复验源码和原始证据的 SHA-256

```text
212ba3fd0e4ca04d6c67a5d3661d38fec8acdf624f4e3b0526c6b38439ad25b1  supplemental.py
b442db3faef433afc95029ef2a678a2773083cabe77d118541c6c1abb36369dd  SUPPLEMENT.md
5af8c716ab8d0fb5ec885c198af7c228d45dcaec42f5d287a7786d4f08c0c107  evidence/v2/trials.csv
097b6a43cae233231b07df02626bea27ac2bb9770566630ba9e608adb4d96b92  evidence/v3/trials.csv
9225e76c1c66e436c4a2deb3d61f78a44edc60e9ab7092dc64f10b495bf68858  evidence/v2/calibration.csv
11c502c4fddc66c08c271b236497e4d3273652e9db1aa6205636dd51a8677e0a  evidence/v3/summary.json
```

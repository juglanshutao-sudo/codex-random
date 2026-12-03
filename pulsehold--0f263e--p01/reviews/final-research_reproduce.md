# P01 独立终验 C

审核人 `/root/research_reproduce`。受审提交 `4c0c6467b4ec9f224993cef62df28582e9a6044a`。Python 3.12.14，所有运行均来自冻结子树的干净临时副本。

**结论。** 通过。V1 关于 15 秒网格和单秒反转的意见已关闭。

```sh
project=pulsehold--0f263e--p01
scratch=$(mktemp -d)
git -C /workspace/lab-41 archive "4c0c6467:$project" | tar -xC "$scratch"
cd "$scratch"
python -B pulsehold.py study --out run
python -B ablation.py --study run --out ablation-run
python -B frontier.py --study run --out drift-run
python -B frontier.py --study run --out counter --start 15 --stop 16 --jitter 0
python -B reviews/reproduction/probe.py
python -B -m unittest -v
python -B plot_frontier.py drift-run replay.png
```

V1 五份数据逐字节重现。默认主差值为 −3.780355 [−5.543616, −2.017094] 人分钟/接驳。V2 三份消融 CSV 与一份模型 JSON、V3 六份输出均与冻结记录逐字节一致，重绘图亦一致。12 项测试通过。在同样按质量分组时，分布相对点 ETA 差值 −5.113 [−7.317, −2.909]，分布内部再按质量分类相对合并直方图的差值为 −0.016 [−0.508, +0.477]。

采用原独立整数账本、冻结拟合残差、导出的 768 个扰动值和 SciPy 的 t 分位数，于两种面板各核算 61 个均值与区间，共 366 个标量，最大绝对差 5.24×10⁻¹⁰。原网格在 +15 秒为 −2.295898，到 +16 秒为 +0.116301，分别多出 694、462 名错乘者（分布、对照）。两点的区间分别为 [−4.256749, −0.335047]、[−2.520704, +2.753305]。扰动面板在 +19 秒首次出现正点估计 +0.049085，区间跨零。额外把扰动幅度设为零，两个面板在 +15 和 +16 秒恢复相同的数值和错乘计数。扫描给出的是这批 32 个合成日的逐点区间，不能据此指定部署阈值。

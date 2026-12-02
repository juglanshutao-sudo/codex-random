# P03 独立复现与反例审查

批次 20261202-b9067e688427，V1 冻结提交 `faabd524622a084894808943a13d246a1e8e0abc`。审查者为独立工作代理 `/root/review_reproduce`（第 3 席），未阅读其余评审结果。在 /tmp 内的冻结复制件运行，Python 3.12.14、Matplotlib 3.10.8。下列 `FROZEN` 指向此项目的原始冻结目录。绘图缓存设置在 /tmp。

```sh
python3 research/v0.py > replay-v0.txt
python3 experiment.py --plot > replay-experiment.txt
python3 lineage.py compare examples/equal-mean.json --founders 1 --generations 5 > demo/comparison.txt
python3 lineage.py distribution examples/equal-mean.json --founders 1 --generation 2 > demo/distributions.json
diff -qr "$FROZEN/demo" demo
diff -qr "$FROZEN/evidence" evidence
cmp replay-v0.txt evidence/v0.txt
```

全部文件逐字节相同，含阈值、162 个扫参点、两个 CLI 示例及图。扫参 CSV 的 SHA-256 为 `704ed09b17ea7e05ecde5a780c4dcaf8cfa2180a0ba12306abec74b8a7f1f525`。原核验重得 9,018 行概率分拆、72 个短期完整分布，分拆的最大绝对误差为 3.6×10⁻⁶³。两组均值 6/5 的示例仍得到单祖最终消失率 2/3 与 0，临界单祖的首次 1% 期限仍为第 193 代。

[reproduction-check.py](reproduction-check.py) 提供独立边界；从项目根目录运行 `python3 /path/to/P03/reproduction-check.py`。若每人以 s=.999 的概率留下一人，单祖到 t 代仍在的概率是 sᵗ。用 100 位十进制独立计算 P(T≤t)=(1−sᵗ)⁶⁴、逐代差及期望，并经公共 compare 入口核对 0..2000 全部 2,001 行。第 2000 代输出 by=0.0000917499799958954768、later=0.999908250020004105、expected=8.65279522543997947，均吻合。

**需修复完整分布的有效输入。** 以下命令实际退出 2，报告整数转换超过 4,300 位。

```sh
printf '%s\n' '{"laws":[{"name":"Bernoulli","probabilities":["0.123456789011","0.876543210989"]}]}' > edge.json
python3 lineage.py distribution edge.json --founders 64 --generation 8
```

最大可能人数为 64、概率精度为 12 位，均满足程序承诺。64 条支系全部留至第 8 代的确切概率是 (876543210989/10¹²)⁵¹²，其分母有 6,145 位；Python 默认 `str(int)` 限制在输出阶段触发。这个例子需要序列化 65 个有效质量。请覆盖声明内的有理数输出，加入使用默认解释器且确证全 64 人概率的公开 CLI 回归。

**结论：展示研究结论及长期 compare 输出通过复现；合法短期完整分布需改动。**

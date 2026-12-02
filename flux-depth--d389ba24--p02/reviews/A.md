# A 独立评审 · 埋深热流反演

评审者 `/root/review_a`，未参与实现。批次 `20261201-d389ba24`，V1 `11444a2274abc611b71e03772b61dcdacc522e62`。通过 git archive 将固定提交提取到独立临时目录，在对应项目目录运行。环境为 Linux，默认 Python 3.12.14。

H1 明定 18 格至少 12 格的中位相对误差优于 LS。H2 指定 4 mm、0.05 K 与窄脉冲的岭估计中位误差超过 0.35。12 个种子在各格配对，因此不能把所有格都看成独立试验。解析核包含半无限、一维、均匀初温、固定物性的假设。有限厚板的独立正演与解析反演能避免两个环节使用同一算子的自我验证，时间离散、高频衰减和噪声仍限制可恢复率。

NASA 论文明确研究热电偶真实位置与指定位置不符及温度噪声，引入双深度和实测。项目的单深度模拟有明确区别。核查 BISON 表 8 的两个解析数值确为 94.593 与 80.764 °C，DTU 手册描述了用残差目标选择正则强度。[NASA 20170001312](https://ntrs.nasa.gov/citations/20170001312) · [BISON 问题 6](https://mooseframework.inl.gov/bison/verification/ECAR_131/ECAR_131.html) · [DTU Regularization Tools](https://www2.imm.dtu.dk/~pcha/Regutools/RTv4manual.pdf)

```sh
python -m unittest -q
MPLCONFIGDIR=/tmp/revA-d389ba24/mpl OPENBLAS_NUM_THREADS=1 python experiment.py --out ../p02run
cmp ../p02run/findings.json evidence/findings.json
rg -n 'depth|misspec|offset|sigma|seed|pulse' experiment.py
```

4 项测试通过，恒热源最大误差逐次降至 0.003197、0.002021、0.001216 K。17/18 格与 0.960996 的主结果逐字节复现。相对 L2 不能直接当成峰高误差，该区分在 README 中明确。

A02。PROTOCOL 的敏感性检查约定涵盖探头埋深误设。V1 正反演共享同一深度，STAGES 也记录该项尚未开展。建议负责人 /root/p02 固定真实深度和同一噪声，改变反演指定深度，按波形和误设方向报告配对误差。保留 H1/H2 的冻结判据。当前主结论可复现，研究承诺需补完并复验。

# P01 独立复现终验 · 评审 C

2026-12-03 UTC，Linux x86_64，Python 3.12.14。以 `git archive fba26b2fb24bbf31e3d1df4b1e01cb8b3c11e5bf:fossil-last-bed--4e21931763--p01 | tar xf - -C "$d"` 将该提交的项目子树解入专属临时目录，后续命令从该目录运行。作者源树未经修改。

**通过。** 144,000 份剖面和 192,000 份相关标本分组结果可重建。16 格扩展实验的解析覆盖率与原始分母均经独立复算。极低努力尾层的两个公开 CLI 回归也通过。结论限于局部消失端点、给定有效努力与登记的独立事件。

主要命令为 `python pilot.py`、`python study.py --out rerun/exp`、`python clusters.py --out rerun/exp`、`python verify.py`、`python make_plate.py`、`python snapshot.py`。用 `cmp` 核对 coverage.csv、maxima.csv.gz、counterexamples.json、clusters.csv、cluster-outcomes.csv.gz、cluster-witnesses.json，均逐字节匹配。双尺寸 Chromium 重截的 PNG 及重新生成的 demo.html 与冻结对象相同。上轮独立反例复跑得到独立样本覆盖 94.914%，共享中心覆盖 31.409%。

此次独立算法按环绕点和截点切分事件中心的单位圆，对每段按真实长度积分。原始 192,000 行重算覆盖、越窗、有限条件覆盖，全部 16 格通过。新增选择反例取一个事件、八件间距 1.60 m。按事先指定的首件推算，理论覆盖恰为 95%；按观察高度选最低一件为 81%，选最高一件为 100%。即使每个事件只取一件，位置有偏的选择也会改变覆盖。产品对事先固定代表及越窗的限定获得支持。

上轮反例与新增独立程序的运行命令分别为 `python <评审目录>/repro/counterexample.py` 及 `python <评审目录>/repro-final/independent.py`。[独立程序](repro-final/independent.py) · [本次输出](repro-final/output.txt)

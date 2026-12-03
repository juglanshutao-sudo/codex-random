# P02 方法与实现终审

批次 20261202-513aa26c7a，任务 method/P02。冻结提交 82e4d3744c63ada289196be8ae8d328a8f681f84。终审通过，适用于二元事件、给定概率层和指定分箱下的校准证书。

**图版复查。** 实际打开已渲染的 zero/one/several 三图，右侧分别有 0、1、2 个抵消箱。中性图题不再断言数据有误差。另从本次 CLI 生成 SVG，经 Inkscape 渲染打开：100 次预报的右栏显示两项 ECE 均为 0.6700，抵消 0.0000、Brier 0.5750、0/2 个占用箱含抵消，与独立输入一致。作为单页图只能读取汇总，具体人数和精确箱界由 CSV 提供。

**V1 反例与 V3 方法。** 原探针在完全校准数据上得到中性图题、Brier=1/8；为兼容旧结果默认 crossing 保留 99/1，同时输出最大偏离目标 49。独立探针另取三层人数 49、50、1，事件 45、3、1。crossing 给 99/1、抵消 11/25；nearest 给 49/51、抵消 0，原始 Brier 均为 23/40。在总共 32 个输入、64 次 CLI 导出上，以全部合法切点组合判定是否可精确等分；核对各箱人数、缺箱数、最大绝对离差和原始 Brier 全部通过。等值概率必须放在同一层。多箱 nearest 选择就近累计目标，文档已给反例说明局部选点的最大全局误差可能更大。零假设重采样依赖事件独立，本次没有测量任何实际业务中的校准表现。

**环境及入口。** Linux x86_64，CPython 3.12.14。下列命令在冻结项目的独立解包目录运行，REVIEWS 为终审所处路径。12 项作者回归全部通过。

```sh
python3 -B reviews/method-probe.py
python3 -B verify.py
python3 -B "$REVIEWS/method-final-probe.py" /tmp/mefin513/method-current.svg
inkscape /tmp/mefin513/method-current.svg --export-filename=/tmp/mefin513/method-current.png
```

[回归及旧反例](method-final-replay.txt) · [独立探针](method-final-probe.py) · [新样本实测](method-final-output.txt) · [本次 PNG](method-final-plate.png)

# 迭代记录

## V0 · 运行时探针

事前目标、失败条件、输入和独立编译探针在 [v0](v0)。`python v0/probe.py`（GNU msgfmt 在 PATH 中，或用 MSGFMT 指定）。用 GNU gettext-tools 0.23.1 检验两个上下文，一项非空译文因 fuzzy 而回退，另一项正常输出。额外实验在复数首槽全空与后续槽空之间发现不同表现。[原始结果](v0/results.json)

## V1 · 两个打包快照的 CI 账目

实现两个目录的发现、模糊与过期过滤、上下文/历史旧键配对、语种及复数分账、矩阵与 JSON、三种门禁。手写例子中，同一个模糊按钮在 fr 是新增丢失，在 de 是旧债。GNU Hello 样本走同一入口。两版样本合计 106 个模板/语言/槽组合已与 GNU msgfmt 编译所得 MO 目录直接核对。没有观察到预测与 MO 不一致。覆盖差异还没经过独立工程评审。

```sh
python fallout.py demo/old demo/new --gate report
python fallout.py demo/hello/2.10 demo/hello/2.12.1 --gate report
python -m unittest -v
python evidence/runtime_oracle.py
```

最后一条需要 msgfmt。以上命令在本目录运行，输出依次见 [演示](evidence/demo-matrix.txt)、[真实目录](evidence/hello-fr.txt)、[11 项测试](evidence/tests.txt) 与 [MO 对照计数](evidence/oracle-counts.json)。未配对项无法再按“全新”与“无历史注释的改写”细分；默认门禁保留此不确定性。后续阶段等待独立评审。

## V2 · 阻止原始复数指令被覆盖

独立实用性评审在 V1 的逐词条字典中发现，重复的 `msgstr[1]` 可以覆盖上一个值。用 [重复输入](demo/plural/duplicate/fr.po) 重现时，V1 默认退出 0，GNU msgfmt 0.23.1 退出 1 并定位到第 11 行。现于构建字典前验证原始 PO 指令、起始为 0 的连续槽序、单复数输出形态及基本引号格式。分行译文保持在同一个槽中。

`python -B fallout.py demo/plural/base demo/plural/duplicate --format json` 的 stdout 为空，stderr 指向 fr.po 第 11 行，进程退出 2。重号、跳号、负索引及误用单数输出均有回归用例。该校验聚焦受支持的 PO 结构，完整打包兼容性仍可在发行流水线运行 GNU msgfmt 检查。

## V3 · 给“还能显示的旧译文”建立来源记录

独立评审指出，单数查找键未变时，新模板 `directories` 能从旧 PO 取到 `fichiers`。为每个槽新增跨两版四个来源的当前及历史原文、定位、POT/PO 对齐状态、模板复数变更字段。运行时可用性指标继续按 MO 的返回结果计数。新增附加计数、STALE 诊断和可选严格门禁使发布者能够决定是否需要复核。

在 10 个权限 0444 的输入副本上，`python -B evidence/plural_oracle.py` 分别编译 stale、fuzzy、fixed、duplicate 四个候选目录，使用 GNUTranslations 实际查询 n=1 和 n=2，并检测输入文件的 SHA-256。三个可编译目录的结果与预期一致，重复索引与 GNU 编译器定位到同一行。原有 106 个槽的 GNU 对照及 V0 探针重放结果与 V1 完全一致。真实 GNU Hello 2.10→2.12.1 法语仍列出 4 项回退、26 项未关联缺译、2 项恢复、14 项保留，新增过期已编译计数为 0。[编译对照](evidence/plural-oracle.json) · [15 项测试](evidence/tests-v3.txt)

此轮覆盖一个真实语种和自编故障输入，不推断译文质量或实际页面曝光。双方复数形态本身冲突时仍返回输入错误。V3 已提交独立复核。

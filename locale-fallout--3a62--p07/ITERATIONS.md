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

# 实验记录

环境为 2026-12-02 的 Linux、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。所有命令从项目根目录执行。本批次独立车模型位于 model.py，参照作者的 Python 程序是另行克隆的固定版本。[研究来源与授权](../../examples/reference/SOURCE.md)

## V0 · 风险验证

在 [试验设计](../../DESIGN.md) 登记误差门槛 1e-7 m/km、反相轮迹反例及变量后，先单独验证车模型，随后接入里程统计。运行 `MPLBACKEND=Agg python tools/compare_oracle.py /workspace/scratch/05f-iri-oracle`。V0 驱动直接对独立模型得到的区间行程求和，在原公开断面及符号取反副本各对照了 27 个 20 m 段，保留原点 478 m、步长 0.25 m、80 km/h、滤波一步、method=0、0.5 秒初始平均坡度。公开样本覆盖最后多出的 4 m 未进入此对照。最大差 1.8572e-11，H1 通过。H2 反相样本分别报 2.476222596 m/km，先平均高程报零。NumPy 的 in1d 弃用提示来自上游。 [内核运行原始输出](v0-run.txt)

## V1 · 按实际输入、输出复核

加入 CSV 合并、工程配置、站点换算、按共同里程平均、逐区间 CSV、统计前导和短窗后，更改同一对照驱动，从与 CLI 共用的分析入口读取双轨 CSV 以及 JSON。逐侧读取最终 sections 字段后，最大差 1.8569e-11 m/km。[端到端参照输出](v1-oracle.txt)

```sh
python -m unittest discover -s tests -v
python roadiri.py examples/job.json examples/survey-a.csv examples/survey-b.csv --output report.json --audit intervals.csv
python roadiri.py examples/job.json examples/bad-order.csv
```

11 项测试覆盖平路、等坡、滤波尾部、反相与幅值、英制等价、读缝连续、真实断档独立复位、部分区间排除、原始行引用、错序和非规则输入。将双文件合并后逐区间悬架行程完全相等。示例有 466 个去重采集点、465 个相邻区间，最高双轮完整窗包含人工突起。坏输入退出码 2。 [单元及入口测试记录](v1-tests.txt) · [CLI 执行摘要](v1-cli.txt)

## 边界与后续

已逐段对齐并实际执行论文程序；尚无 ProVAL 实机交叉输出或现场项目标段验收单。示例的 7.62 m 等于 25 ft，采用该公开指南中的窗口量级，滑步与合格判定须遵从具体项目。软件未识别异常设备标定，也无法证明纵断面具有工程量测质量。独立审查宜关注短窗、部分覆盖和前向平滑边界，并可增加跨段局部事件的重定位。

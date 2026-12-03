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

## V2 · 独立复核后的修正

复现三条形状相同、间隔断开的轮迹时，V1 从 50.5 m 起报最高窗，首个同分窗实际在 0.5 m。分段前缀和相减留下的浮点差异曾改变排序。改为从数值容差内的并列最大值中选首个候选。另将“有无成功初始化”从“最终是否有可计区间”拆开计算，三点、间距 0.05 m、init_m 为 0.075 m 的样本现在两个轮迹都已初始化，缺行程原因均为 filter_tail。用同一测试先在原版本运行，再在修后版本复跑。[修前两例](v2-before.txt) · [修后及旧测试](v2-after.txt)

## V3 · 从一个峰扩展到整条路上的局部事件

按照[试验约定](v3-plan.md)加入阈值、按物理覆盖的窗口归并、每个事件的峰与所有达标起点、交叠统计段和桩号定位。完整窗判定直接计算与缺测或排除子区间的相交数，保留 1e-10 m 合成排除缝测试。相邻窗能否接触用配置中的十进制滑步与窗长判断，避免二进制小数的偶然断开。

运行 `MPLBACKEND=Agg python tools/reference_events.py --oracle /workspace/scratch/05f-iri-oracle --save examples/reference/events.json`，Python 环境及公开样本与 V1 相同。脚本实际调用 CLI、单独执行作者的滑动 method 0、从作者输出独立建立事件，逐一核对达标窗起点、事件两端和峰窗。2161 个候选中，173 个达标起点及 13 个事件的位置全部一致，事件峰最大绝对误差 3.58e-11 m/km。此处的 6 m/km 是验证配置，样本没有项目验收阈值或实际换桩记录。[完整原始输出](v3-reference.txt) · [公开样本事件表](../../examples/reference/events.json)

运行 `python -m unittest discover -s tests -v` 通过 16 项。覆盖三重复峰、滤波基长支持不足、改变统计界线与桩号后的物理位置守恒、采集缺口与极窄免计缝隔开事件、十进制相接窗口、无事件及关闭事件模式。另复跑旧 20 m 双轨论文对照与交付样例。ProVAL 实机及现场合同验收仍待有相应环境与现场资料时核对。[测试输出](v3-tests.txt) · [最终复跑](v3-verification.txt)

## V3 独立复验 · 短窗与免计区间恰好接触

独立评审提供两组十进制端点。原版的 7.62 m 窗保留 19/50，0.1 m 窗保留 198/200；另在非零首桩上发现，末边界比完整末窗短 1e-12 m 时也会被容差进位收录。[修前失败记录](v3-grid-before.txt)

修后按配置十进制坐标推导公共整数刻度，一次求出每个候选的两个端点和完整候选数。积分、有效性判断、事件边界和峰窗查询使用相同端点。与免计区间只有端点相接时保留，发生正长度覆盖时剔除。实跑正常 CLI，左右与共同轮迹均得到 20/50 和 199/200，首个 7.62 m 事件终于 8.12 m。将免计起点向前移动 1e-10 m 以及仅一个可表示浮点数间隔时均变为 19/50，首事件终于 7.87 m。原短排除缝切断事件测试继续通过。[四组 CLI 输出](v3-grid-cli.txt)

执行 `python -m unittest discover -s tests -v`，19 项通过；重新运行 `python tools/reference_events.py --oracle /workspace/scratch/05f-iri-oracle`，2161 个候选中 173 个达标起点及 13 处事件仍与作者程序一致。发布的双轨示例报告、区间审计及公开单轨事件表均逐字节复现。[修后测试输出](v3-grid-tests.txt)

# 气密试验归算台

[本版交付状态与独立复验记录](RELEASE.md)

建筑测量员在现场记录多个压力级后，用本地浏览器或 Node.js 重算建筑包络漏风曲线。打开 [演示](demo.html) 可直接检查格陵兰 Sisimiut 蓝屋的 12 个负压测点。修改某点风量、建筑体积或参考压力后，可查看残差、单点影响与改造前后差，并保存可再次编辑的场册。

## 使用

从本目录运行命令，在浏览器打开 http://127.0.0.1:8077/demo.html 。运行时没有外部服务、字体或包依赖。

```sh
python -m http.server 8077 --bind 127.0.0.1
```

1. 在「编辑读数」填入建筑标识、体积、室内减室外的方向、压力处理状态和记录出处。选定**输入**风量单位后，在文本框粘贴两列或选择本地 CSV。单位选择解释表中现有数字。项目提供 [原始输入表](data/dtu-readings.csv) 和 [样例元数据](data/dtu-meta.json)。
2. 原始压力填入试前和试后基线平均值，净压力为输入值减两次基线均值。已扣基线的仪器数据选择「已校正」，原有基线可留下作为记录。风量须为已换算至包络条件的正值。只有原始风机风量时先按仪器、方向与空气状态换算。
3. 「应用并归算」验证所有读数后更新整场报告。调参考压差后离开输入框即可重算。表中每点同时显示输入与净压力、实测与拟合值、残差和剔除影响。超出实测区间会标明外推，只剩一个压力级无法归算。
4. 「新增场次」分别录入正压、负压和改造阶段。「打开场册」可直接体验 [两组已知幂律的改造对比](data/retrofit-demo.json)。其中两场采用不同风量单位，50 Pa 包络漏风量变化 −21.74%。对比需要等体积、相同建筑标识、方向和封堵状态，两场均须覆盖参考压差且无拟合警示。试验条件的其他差别由审核员结合记录检查。
5. 「导出场册」保存全部输入、元数据和参考压力，重新打开 JSON 即可继续。「导出残差 CSV」和「打印本场报告」对应当前场次。编辑中取消会恢复上次已应用的数据。页面状态存于内存，离开前用导出保存。

命令行可以从元数据和 CSV 创建场册，读取已有场册并生成同样的归算和残差。输出目录包含 workspace.json、summary.json、每场一个 residuals-N.csv。CSV 表头固定为 `pressure_pa,flow`，支持有符号十进制与科学计数法。

```sh
node cli.js import data/dtu-meta.json data/dtu-readings.csv /tmp/p07-dtu
node cli.js open /tmp/p07-dtu/workspace.json /tmp/p07-reopened
node cli.js open data/retrofit-demo.json /tmp/p07-retrofit
```

## 算法与适用边界

用每场各自的有符号建筑压力进行基线修正与方向校验，再取绝对值 p。在对数域对 ln Q = ln Cenv + n ln p 做带截距、无权重的最小二乘。将 L/s、m³/h 或国际英尺定义的 cfm 统一换为 L/s，1 cfm = 0.4719474432 L/s。参考风量为 Cenv × p_ref^n，ACH 为 Q × 3.6 / V(m³)。R² 定义于对数域，恒定风量时无定义。百分比残差 = 100 × (实测 − 拟合) / 拟合。逐点剔除影响 = 100 × (重拟合的参考风量 / 完整拟合的参考风量 − 1)；若子样本没有压力跨度则留空。

单场 2–500 点；两个不同压力级可定线而无法检验残差。指数在 0.5–1 之外提示复核，基线漂移大于最低净压差一半时提示注意，这一阈值是工程提示。输入值标签由使用者提供，软件无法识别伪装成建筑压力的风机压力或误标为 Qenv 的数据。输出以试验包络条件为基准，标准空气状态系数、风机密度校准、采集控制及标准合规判定超出当前范围。

## DTU 原始证据与复算

核对 Vladyková 与 Qu (2011)《Blue House In Sisimiut, Greenland》，附录 F，PDF 第 60 页第 1 场 Method B 密封负压，2011-08-08 15:27–15:45，第 62 页结果。体积 453.9 m³、试前 −0.13 Pa、试后 +0.91 Pa，引入 +0.39 Pa 基线。取 Building Test Pressure 与 Corrected flow Venv 两列。逐行保留的上下文含前后基线序列、风机压与 Vr、报告残差。出处 PDF 的 2026-12-02 下载版本 sha256 为 `a48ce806b0e37d027c3558af44566605a9a2f8f6891a3b85c5e7041f767850c8`。[报告](https://backend.orbit.dtu.dk/ws/portalfiles/portal/5767056/Blue.pdf#page=60) · [12 点事实转录](data/dtu-annex-f.csv) · [逐点误差比对](evidence/report-comparison.csv)

| 指标 | 本项目 | DTU 表列结果 |
|---|---:|---:|
| Cenv (L/s/Paⁿ) | 15.95863 | 15.95 |
| n | 0.823294 | 0.8234 |
| 50 Pa 风量 (L/s) | 399.7128（包络条件） | 401.0（V50） |
| 50 Pa 换气次数 (h⁻¹) | 3.17023（包络条件） | 3.180 |

本项目与报告风量差 −1.2872 L/s（−0.321%）。报告另列 CL=16.01；由表列 CL、n 算得 401.165 L/s，由 Cenv、n 算得 399.662 L/s。两个结果具有不同系数口径，出版表格也有舍入；印刷数值不足以复原厂商全部中间量。每点相对残差与出版误差栏最大差 0.277 个百分点，出现在第 1 点。移去第 12 点使复算 Q50 上升 0.729%。[完整计算](evidence/dtu/summary.json) · [逐点预测与剔除](evidence/dtu/residuals-1.csv)

## 工作流与参照差距

需求证据来自 Retrotec 的 FanTestic 手工测量指南，2026-12-02 查阅。厂商流程要求记录压力与风量、补录偏压、计算试验曲线，并可保存报告与 Excel。目标使用者为抄录现场仪表、复核已出报告的测量人员。此原型使两列表格到逐点影响检查和可重开场册形成一次流程；浏览器演练验证改体积、拒绝风机风量、跨单位比较和保存重开。此处没有实地用户访谈或节时测量。[Retrotec 手工录入指南](https://retrotec.com/blog/fantestic-manual-test/)

| 实际查阅的参照 | 本项目采用的能力 | 保留差距 |
|---|---|---|
| Fairey / Walker，2018，RESNET correction calculations，PDF 页 1–2，Steps 1–5 | 将输入锁定在 Step 3 的 Qenv，修正基线并做无权重对数回归 | 尚未实现 1、2 的仪器与气体修正和 4、5 的标准状态归算。[原文](https://www.resnet.us/wp-content/uploads/Blower-Door-Test-Correction-Calculation-Procedures.pdf) |
| The Energy Conservatory，TECTITE v4，PDF 页 41–44，8.1、手动录入及基线说明 | 手动数据表、建筑压差曲线；仪表已校正时防止重复补偿 | TECTITE 支持多种规范各自的基线协议及仪器配置，本工具只提供前后等权均值与已校正两条路径。[手册](https://www.energyconservatory.com/wp-content/uploads/2014/07/tectite_manual_ver_4.0.pdf#page=41) |
| DTU SR 10-07，附录 F，PDF 页 60、62 | 逐点重算已发表的测量，量化与系数、风量、误差栏的差别 | 对数域回归复现到出版精度附近；尚未重现不确定度与 CL 的空气状态修正。[报告](https://backend.orbit.dtu.dk/ws/portalfiles/portal/5767056/Blue.pdf#page=62) |

## 版本与复现

- **V0** 验证最难的输入口径。用 Python 标准库独立比较扣基线与直接取表列压力，对照公布的 Cenv、n。成功条件为指数差 <0.001 且系数差 <0.05，只在扣均值基线时满足。命令 `python pilot.py`。[原始输出](evidence/v0.txt)
- **V1** 实现从 CSV / JSON、多场管理、读数编辑、物理校验、曲线及影响表到打印与场册重开。运行 `node verify.js` 复核已知参数、单位和方向、逐点剔除、边界、CLI 导出重开文件逐字节相同。运行 `python check_browser.py` 实际操作 Chromium，并校验浏览器下载、重开、打印 PDF 和窄屏布局。环境为 Linux、Node 24.22.3、Python 3.12、Chromium 156.0.8078.79，浏览器验收脚本另需 Python Playwright 和 /usr/bin/chromium。[计算验收](evidence/verification.txt) · [浏览器运行记录](evidence/browser.txt) · [桌面截图](evidence/desktop.png) · [窄屏截图](evidence/mobile.png)
- [设计取舍与作者看图检查](notes/design.md) · [独立评审状态](notes/review.md)。V1 阶段记录的舍入与窄区间外推问题已在 V3 的真实情景复算中检查。

源码、原创版面、合成数据采用 MIT 许可。DTU 数据文件仅录入用于研究复核的事实数值，原报告、图像与手册版权归其权利人，未附原 PDF。示例数据由 `python make_sample.py` 从转录生成。

## V2 · 同目录重复导出

独立评审在同一输出目录先导出两场、后导出一场，观察到第二场的残差 CSV 留在目录。V2 先验证输入，再在本地 POSIX 文件系统上锁住输出目录，暂存本代文件并为上一代留撤销记录。新一代提交时移去多余的 residuals-N.csv。遇到写入错误恢复上一代，进程在提交中退出时下一次有效导出会先恢复再重试。目录中的 workspace.json、summary.json、residuals-N.csv 属于归算工具，其他普通文件保留。命令行导出依赖 Node.js、python3 和支持文件锁与硬链接的本地 POSIX 文件系统。浏览器版仍可独立运行。并发读取多个独立输出文件的程序应在导出命令结束后读取。断电恢复未实测。

复验命令 `python check_export.py`。实际验证两场缩一场、无关笔记保留、同输入逐字节相同、无效输入与路径冲突保留原结果、中途异常回滚、强制进程退出后的重试和六个并发写入者。[V2 原始输出](evidence/v2-export.txt)

## V3 · 区分失去压力覆盖和读数舍入

页面的「压力范围与舍入敏感度」可重拟合当前场次中净压达到下限的测点。输入压力和风量各自的舍入步长，选择「计算情景」。风量步长使用场次原单位。页面的 0.1 是可改的演算假设；对 DTU 表格，它对应压力与 Venv 列印到一位小数的显示步长。每次保留所选子集的成员与基线，先计算完整压力向量，再逐次仅将一个净压力移至 ± 半步端值。每一压力向量都同时允许所有风量在各自半步内独立变化。

在固定压力下，令 x = ln p，目标的预测对数风量为 Σ wᵢ ln Qᵢ，其中 wᵢ = 1/N + (ln p_ref − x̄)(xᵢ − x̄)/Σ(xⱼ − x̄)²。负权点取相反的风量端值，由此得到风量舍入的精确最小和最大值。压力只列举单点端值，未扫描所有压力同时变化或内部极值。这个范围也未纳入仪器校准、风况、基线误差和模型失配。情景 JSON 包含原场次、参数、所选点号及每个压力情景的结果。命令按场册、场次序号、参考 Pa、最低净压 Pa、压力步长 Pa、风量步长给参。

```sh
node study.js evidence/dtu/workspace.json 1 50 0 0.1 0.1
node study.js evidence/dtu/workspace.json 1 50 52 0.1 0.1
node study.js evidence/dtu/workspace.json 1 25 36 0.1 0.1
python check_study.py
```

| DTU 子集 | 参考压力与覆盖 | 子集 Q (L/s) | 相对全场 | 叠加舍入情景 (L/s) |
|---|---|---:|---:|---:|
| 全部 12 点 | 50 Pa，区间内 | 399.713 | 0% | 399.526–399.899 |
| 净压 ≥52 Pa，2 点 | 50 Pa，外推 | 408.960 | +2.31% | 408.418–409.488 |
| 净压 ≥36 Pa，6 点 | 25 Pa，外推 | 241.508 | +6.91% | 241.118–241.898 |

全场 Q50 的舍入情景从中心偏移最多约 0.187 L/s，移去第 12 点使 Q50 上升约 2.912 L/s；这里只能识别该点的影响，实际风况对该点的因果贡献无法从这一场数据分离。仅保留最高两个点时，n 降至 0.4731，且剩余点不足以独立检验残差。对三套情景分别做 102,400、20、832 次独立 Python 标准库回归枚举，所得端点与解析实现相符。[全场](evidence/study-full.json) · [最高两点](evidence/study-high.json) · [25 Pa 外推](evidence/study-outside.json) · [枚举日志](evidence/v3-enumeration.txt)

实操浏览器验证了选点、越界提示、空区间错误恢复、情景下载及浏览器/CLI 数值一致。桌面及窄屏均按实际运行重新截图，窄屏把拟合诊断移至曲线正下方，首屏可见最大残差。原 V1 格式的场册仍能重开。[窄屏诊断](evidence/mobile.png) · [情景操作](evidence/mobile-study.png) · [浏览器记录](evidence/browser-v3.txt) · [V1 计算回归](evidence/verification-v3.txt)

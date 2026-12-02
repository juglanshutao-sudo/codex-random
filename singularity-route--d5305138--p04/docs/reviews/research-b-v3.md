# P04 V3 最终独立差量审查：实现、实验公平性与方法边界

## 结论与身份

**Verdict: `pass`。** 当前明确限定的有限停滞搜索、共同约束、候选接受与预算记账可以复现；没有未解决的 Important/Critical finding。新的独立反例证明该搜索仍会在可达、误差大于触发阈值的目标前完全不动作，符合当前文档明确写出的“有预算、无步长细化、无全局可达性保证”边界。通过只适用于下面精确版本及所检验的有限主张。

- 实际评审身份：`/root/research_b`；独立角色 **B**。本评审者没有参与生产实现、作者修改或参数选择，`implementation_participation=false`，没有读取 A/C 的独立 oracle 实现。
- Reviewed / remote commit：`eb665a5eafc64770f460865916af62aa43357839`。
- 项目 tree：`2afbf33f3a3c0b8479bbd7886419b8f48da2bc9c`。
- Canonical source SHA-256：`17168cc1437a213cfd7376a6577e4b180c84d92329bf0f5a89abcec750c48112`，**85 个生产文件**。
- [初始源码核对](research-b-v3-evidence/initial-source-check.json)与 [2026-12-02 12:11:33 UTC 最终核对](research-b-v3-evidence/final-source-check.json)均与固定 commit 的完整生产清单一致：字节、大小、模式及 canonical hash 一致，没有新增生产文件。评审期间未修改生产文件或执行 Git mutation。
- [原 B V1 报告](research-b-v1.md)只作为历史证据；本次实际新执行了 V3 完整流程、独立几何/代价检查及反例，没有将旧 pass 直接外推。

## 实际读取与视觉初读

先按文件名定位并打开实际 `evidence/escape/radial.png`、`evidence/escape-cli/frame.png`，再从实际 MP4 解码抽取 0、5、10、15、19 帧并查看 [新接触表](research-b-v3-evidence/initial-v3-contact.png)，之后才读作者的解释。[视觉初读记录](research-b-v3-evidence/visual-first.md)保留了顺序与观察：三方法径向误差图的 mm、秒与图例清楚，能看出 poll 的初期误差上冲和后续下降；机械臂动画能辨认连杆、目标和实际轨迹，但大范围比例尺本身不能量化微小残差或加速度。

随后完整读取 [V3 协议](../escape-protocol.md)、`singularity_route/escape.py`、`control.py`、`model.py`、`escape_study.py`、`study.py`、`visual.py`、`__main__.py`、新增测试、README、作者报告及原 B 数据。检查了冻结原始 CSV、政策 JSON、逐候选事件和旧校准结果，没有仅依据 owner-report 判定。

方法材料实际读取 Kolda、Lewis、Torczon 的[作者托管论文](https://www.kolda.net/publication/SIAM-42889.pdf)摘要、引言及 §1.1 的候选目标值比较与步长调整讨论；没有宣称通读全文或核验其中所有收敛定理。这里只采用有限候选搜索这一概念。当前固定步长、有限次数、裁剪后的零空间候选不满足据此宣称全局收敛的条件，项目文档也明确不作这种推断。

## 新执行的完整流程与持久化复核

[命令清单](research-b-v3-evidence/commands.json)包含实际 argv、工作目录、执行时间、返回码及 stdout/stderr 文件。环境为 Python 3.12.16、NumPy 2.3.5、SciPy 1.17.0、mpmath 1.3.0、Matplotlib 3.10.8、FFmpeg 7.1.5；数值主流程固定 `OPENBLAS_NUM_THREADS=1`，详见 [环境输出](research-b-v3-evidence/environment.stdout.txt)。主要命令如下，输出均指向本评审的新 evidence 子树：

```text
python -m singularity_route escape-study --out docs/reviews/research-b-v3-evidence/escape
python docs/reviews/research-b-v3-evidence/independent_poll.py
python -m unittest discover -s tests -v
python -m singularity_route study --out docs/reviews/research-b-v3-evidence/legacy-study
python -m singularity_route track ... --method adaptive-dls --amplitude .025 --threshold .05 --policy ... --out ... --mp4
python docs/reviews/research-b-v3-evidence/replay_audit.py
```

完整 escape study 得到 5 条件 × 3 方法 × 2 模式的 **30 条轨迹**。旧 study 重新执行 72 条校准、48 条留出记录，H1=false、H2=true；6 项回归测试通过。独立重新读取所有 30 条 CSV，重算 final/RMS、整段最大误差、执行速度、由相邻速度差得到的加速度、执行角路程、末端路程比、饱和比例、SVD 与预算计数。原校准 winners 未变，普通远场圆轨迹的 observe/poll 配对逐行相同。

[持久化与媒体复核](research-b-v3-evidence/replay-audit.json)确认 **57 个非 MP4 产物逐字节相同**，覆盖新研究、旧研究及示例 CLI。重新执行带 `--mp4` 的完整示例后，20 个解码帧与生产 MP4 逐帧相同，20 帧均不同，20 fps、1 秒；SVG 含 21 个姿态、1 秒时长。视频首帧对应 0.05 秒、末帧 1.00 秒，SVG 保留初始姿态。实际再次打开了 [新末帧](research-b-v3-evidence/replayed-v3-final.png)、[新径向图](research-b-v3-evidence/escape/radial.png)及新反例静态图。事件 JSONL 的候选和最终动作与重新读取的 trace 一致。

负 budget 的新 CLI 输入实际返回 **2** 并给出明确错误，未创建指定输出目录；这是预期拒绝，不是隐藏的执行失败。另有 mode 非法、负/布尔 budget、NaN 步长四项直接构造拒绝检查。

## 独立几何、候选接受与真实计算成本

[独立探针源码](research-b-v3-evidence/independent_poll.py)用 80 位精度复数指数和累计关节角自行计算 FK，用其解析导数计算 Jacobian。零空间投影通过 2×2 Gram 矩阵的闭式特征值/向量或 Jacobian 两行叉积构造；oracle 没有调用生产 FK、Jacobian 或 SVD 来生成参考候选。实际执行并插桩了完整 30 条冻结轨迹，加上 9 条新边界/偏置轨迹，共 **39 条插桩轨迹**。检查了 **162 个实际求值候选**，最大几何差为 **1.4094628242311558e-16 m**。[原始输出](research-b-v3-evidence/independent-poll-budget-boundary.stdout.txt)与 [结构化结果](research-b-v3-evidence/independent-poll-results.json)均保存。

逐步检查包括：共同速度与位置盒约束、基线限幅、触发条件、固定方向次序、候选步长、当前/基线/候选的真实 FK 距离、最优可接受候选、执行速度与更新后姿态、预算递减、零方向/阻塞计数、拒绝/接受计数及误差/加速度。速度裁剪可能改变严格零空间方向；有限 FK 接受条件正确使用裁剪后的实际候选。测量偏置在整步候选比较中保持固定。

实际包装并计数 `control.fk`、`escape.fk`、Jacobian、`np.linalg.svd` 和 `model.joints`，而非仅相信输出字段：每 N 步有 2N 次基线 FK、N 次 Jacobian、N 次 SVD；Jacobian 也调用连杆链计算，所以连杆链实际调用数为 3N + 额外 FK。

| 条件（每个方法） | 步数 | 尝试/接受 | 实际总 FK | 实际 SVD | 连杆链计算 |
|---|---:|---:|---:|---:|---:|
| 已知径向目标 observe | 20 | 0 / 0 | 40 | 20 | 60 |
| 已知径向目标 poll | 20 | 6 / 1 | 47 | 20 | 67 |
| 外向/紧限位 poll | 20 | 12 / 0 | 54 | 20 | 74 |
| 普通圆轨迹，两模式 | 80 | 0 / 0 | 160 | 80 | 240 |
| 新零方向、budget=2 反例 | 20 | 2 / 0 | 41 | 20 | 61 |

已知案例的额外 7 次 FK 确为 1 次基线比较加 6 次候选；外向/紧限位失败也诚实消耗 2 次基线比较和 12 次候选。新零方向输入的两个尝试均跳过候选求值，但仍消耗两个 budget，实际多一次基线比较 FK。额外 SVD 均为零。这些是操作数量，不是总运行时间、硬件节能或恒定成本的证明。

## 公平性、单位与全程代价

三个方法共享同一 policy、关节/速度限制、时间序列、候选预算和顺序。使用旧校准 winners：pinv `(0,.14)`、fixed `( .008,.14)`、adaptive `( .025,.05)`。已知 50 mm 反例来自原 B V1，因此是明确的针对性后续实验，不能当作新盲测或独立总体样本。另四条件是预声明边界检查；旧校准与旧留出结果保持分离。

新增固定径向测量偏置 −0.002 m、不同各轴速度上限 `[.7,1.1,1.6]` 的条件后，又把杆长、路径、测量偏置、阻尼振幅及奇异值阈值统一换算为 mm。三方法最大关节轨迹差均为 **3.3306690738754696e-16 rad**。政策角步长与速度界保持角单位；阻尼和阈值随长度单位缩放。这同时检查了含偏置情况下候选比较的一致性，未把带测量误差的下降视为无偏真实误差保证。

已知案例的整段指标由原始 trace 重算如下；observe 均为 50 mm、零动作：

| poll 方法 | 最终误差 mm | RMS mm | 全程最大误差 mm | 峰值速度 rad/s | 峰值加速度 rad/s² |
|---|---:|---:|---:|---:|---:|
| pinv | 0.428502 | 25.371030 | 58.128259 | 2 | 32 |
| fixed-dls | 0.417559 | 24.949188 | 56.469693 | 2 | 32 |
| adaptive-dls | 0.428502 | 25.371030 | 58.128259 | 2 | 32 |

第一次接受的动作将 0.050000000000000044 m 降到 0.04955554071761912 m；后续基线控制会使整段误差超过初值。全部满足冻结的终点下降至少 50% 标准，但不代表全程单调、相同执行速度、较低加速度或硬件安全。作者当前 README 明确披露这些代价。旋转条件 fixed observe 本身可达到 2.664386 mm，不能声称所有浮点旋转下基线都精确静止；该差异也已披露。旧 H2 的远场等效发生在自适应阻尼未激活时，仍只是那个有限条件的结果。

## 发现与边界记录

`findings=[]`。没有需要作者修正才能通过的 Important/Critical/Minor 项；以下为有证据的非阻塞方法边界及历史观察复验。

### P04-B-OBS-001：原已知 50 mm 停滞反例的针对性复验

- 位置：`singularity_route/escape.py::decide` 与 `control.py::track`；输入为 `escape/known/arm.json`、`path.csv`。
- 预期：三种 poll 方法在 20 个区间后将误差至少减半，共同限制与有限预算有效。
- 实际：observe 全部不动作；poll 各接受一次且终点误差 0.418–0.429 mm。预算、FK/SVD 数及全程误差/速度代价已独立核对。
- 状态：`targeted_v3_recheck_passed`；原 V1 观察保留，不将针对性改进表述为解决所有可达目标。
- Owner：P04 作者负责保留上述主张范围；本项无待修正动作。证据为 [已知 CLI](research-b-v3-evidence/escape-cli/metrics.json)、[事件](research-b-v3-evidence/escape-cli/events.jsonl)及独立结果。

### P04-B-OBS-002：可达且会触发搜索，仍因固定试探尺度完全不动作

- 分类/严重度：`method_boundary` / `informational`，不构成当前限定主张的失败。
- 定位：`singularity_route/escape.py::decide` 的固定 `step_rad=.05`、六方向序列及全轨迹 budget=12。
- 新输入：[臂 JSON](research-b-v3-evidence/small-inward-arm.json)、[路径 CSV](research-b-v3-evidence/small-inward-path.csv)、[policy](research-b-v3-evidence/poll.json)。0.5/0.3/0.2 m 臂从零角出发，目标由 `[1,0]` 移至 `[.99999,0]` 并保持 20 个 0.05 秒区间；关节在 ±π、速度界 2 rad/s。
- 预期边界检查：10 μm 误差大于 1 μm 触发阈值，几何可达不应被误报为不可达；有限 poll 可以失败但必须诚实记录工作量和无动作。
- 实际：三方法均用尽 12 次候选、0 接受、14 次额外 FK、0 额外 SVD；速度和加速度全零，最终仍为 9.99999999995449e-6 m，之后 18 步显示预算耗尽。前六候选距离依次约为 434.460、434.460、280.296、280.296、171.991、171.991 μm，全比当前 10 μm 更差。
- 可达性独立证据：`q=[−0.0044721396817777506, 0.008944279363555501, 0]` 在限制内；80 位独立 FK 残差为 8.625814891306862e-22 m。实际 CLI 也得到相同无动作结果，保留 [trace](research-b-v3-evidence/small-inward-cli/trace.csv)、[metrics](research-b-v3-evidence/small-inward-cli/metrics.json)、[事件](research-b-v3-evidence/small-inward-cli/events.jsonl)、[静态图](research-b-v3-evidence/small-inward-cli/frame.png)。10 μm 差异在全臂比例尺图中不易分辨，定量结论来自数值证据。
- 影响/建议：预算用尽仅表示当前尺度与方向搜索失败，不能据此诊断不可达，也不能由 50 mm 成功案例推断任意微小径向目标可行动。当前文档已经限定了此点；将来若扩展主张，应保留此回归输入并另行评估步长细化与新增代价。本次不替作者实施新机制。
- Owner：P04 作者；状态 `confirmed_boundary_no_required_change`。

## 旧 B 缺失图像的真实重新生成

在 **2026-12-02T12:00:56.110709+00:00** 真实重新生成并查看了原请求的 7 个派生 PNG，以及清点时发现的另一个缺失 `stuck-output/frame.png`，共 **8 张**。这不是原 PNG 字节恢复，未伪造旧生成日期或修改旧评审结论。详见 [完整来源、命令与新哈希](research-b-v3-evidence/v1-image-restoration.json)及 [恢复说明](research-b-v3-evidence/v1-image-restoration.md)。

生产旧视频 SHA-256 与原 V1 清单一致；原视频及旧 B 重放视频各 80 个解码帧与幸存的旧 framemd5 日志一致。五张抽帧、接触表和最终帧从这些视频重新派生，接触表是当前等价重排而非原接触表字节。额外静态图由幸存旧输入/trace 及与 V1 字节相同的 `visual.py` 重新渲染。没有覆盖任何原本存在的文件。实际打开了恢复后的接触表、最终帧和停滞静态图；新复核又验证了 8 个记录中的文件哈希。

## 有效范围与最终判断

当前证据支持：公共有界 poll 确实改变原已知停滞案例，并在相同输入/约束下向三个控制器公平提供同一机制；候选比较、单位、预算和实际数值操作成本有真实记录；误差及速度/加速度代价没有被终点改善掩盖。当前证据不支持全局可达性判定、所有可达目标都能行动、加速度受限、碰撞安全、动力学稳定性、实物表现或通用方法优越性。

本评审只签 B 责任，V3 verdict **`pass`**。A/C 结论不由本评审代签。报告证据路径及命令日志均在最终完整性检查中核对；无未解决 Important/Critical 问题。

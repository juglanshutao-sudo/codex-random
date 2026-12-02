# P04 · V3 独立科研审查 A

**Verdict: pass。** 有界 poll 对三方法采用共同策略，实际候选评价与预算记账正确；已知可达停滞例的改进经新执行核实。报告和图保留了短暂反升、峰值速度/加速度与额外计算。独立审查还构造了一个确实可达但 poll 零次接受的例子，明确验证其能力边界；它不具备全局求解或不可达判定能力，当前文档没有这样承诺。

## 身份、最终源版本与恢复差异

- 实际 reviewer：`/root/research_a`；role `A`；`implementation_participation=false`；2026-12-02。
- reviewed_commit：`c5ec878d9c78523ec82cee6d94c7d53152d02ead`。
- reviewed_tree：`2afbf33f3a3c0b8479bbd7886419b8f48da2bc9c`。
- reviewed_source_sha256：`17168cc1437a213cfd7376a6577e4b180c84d92329bf0f5a89abcec750c48112`。
- 最终批次 manifest 为 85 个非 bookkeeping 文件，逐文件当前磁盘 SHA256 全部匹配。旧 A 日志已丢失，本报告只依据本轮真实读取和执行。

本轮最初读取 a5fb2bfd 的 81 文件源。root 后续恢复四个视觉附件并冻结 c5ec878d；本轮实际比较两个 manifest，变化只有 `evidence/escape/radial.png`、`evidence/escape/known/frame.png`、`evidence/escape-cli/frame.png`、`evidence/escape-cli/replay.mp4` 四个新增文件，既有源/数值/协议字节不变。两个 manifest 与逐附件 hash 保存在 evidence。未假定初始缺失附件早已存在。

## 读取范围与视觉检查

先打开原主要图 pareto.png 和 demo/frame.png 后记录初始观察。V3 图是在附件恢复后打开；届时已阅读功能解释，故明确不把补件观察称为盲看。radial 图完整显示早期误差超过基线，之后才下降。MP4 经 ffprobe 实测 H.264、700×400、20 fps、20 帧、1 s，并实际打开提取的中间帧。细节在 `research-a-v3/restored-visual-observations.md`。

实际阅读 P04 brief、REVIEW、README、旧 design、escape protocol、model/control/escape/escape_study/study/CLI、30 条 summary、对应全部 960 行轨迹、候选 JSON、旧 calibration/holdout/selected/results。没有依据 owner-report 代替原始数据。

### 一手来源

本轮实际读 Modern Robotics §6.2 官方文字稿的局部线性化、伪逆与初值依赖；Buss 作者 PDF 的直接 open 本轮失败，随后通过作者域的索引原文读取第 10 页 DLS 目标/增广最小二乘和第 12 页 SVD 增益公式，未把摘要说成全文。另读 Kolda–Lewis–Torczon 作者 PDF 第 17–19 页 compass search、失败后缩步及收敛所需条件，第 22 页正生成集定义；读 MoveIt Servo 的 design/limit 概述。没有借这些来源声称本程序有硬件安全、碰撞规避或 GSS 全局收敛保证。

- <https://modernrobotics.northwestern.edu/nu-gm-book-resource/6-2-numerical-inverse-kinematics-part-1-of-2/>
- <https://mathweb.ucsd.edu/~sbuss/ResearchWeb/ikmethods/iksurvey.pdf>
- <https://www.kolda.net/publication/SIAM-42889.pdf>
- <https://moveit.picknik.ai/main/doc/examples/realtime_servo/realtime_servo_tutorial.html>

## 独立理论与执行

### P04-A3-C01：可达性、零空间和有限动作

伸直姿态的 Jacobian 为 \(J=\begin{pmatrix}0&0&0\\1&.5&.2\end{pmatrix}\)。纯径向误差不在其瞬时像空间中，所以三个局部控制器可给零动作，但有限弯曲仍可到达目标。对半径 r，独立解析见证为

\[
q=[-\arccos r,\,2\arccos r,\,0],\qquad
.5e^{-i\arccos r}+.5e^{i\arccos r}=r.
\]

对 r=.95，本轮复数 FK 验证误差为 0，关节范围合法。独立实现复数 FK/Jacobian，检查 960 行位置、积分步、速度、加速度、线性残差及全部候选有限几何。最大残差差异 2.23×10⁻¹⁶，候选 step/distance 差异不超过 9.72×10⁻¹⁷；速度和位置约束全部满足。ordinary 的命令另用增广最小二乘求解，最大命令差 4.72×10⁻¹⁶。

poll 使用已有 thin SVD 中 retained rowspace 形成 \(I-V_r^TV_r\)（按代码行向量记法），不遗漏 rank-one 时的两维零空间。坐标方向投影后的有限步经盒投影可能不再严格留在零空间，接受判断因此必须用有限 FK；代码确实如此。接受比较同时严格优于当前姿态与 baseline 下一姿态，而非仅比当前误差小。

### P04-A3-C02：共同预算与实际计算

三方法都使用同一个 Policy/decide 路径、同一个 rank cutoff、步长 .05 rad、每次最多六个方向、全轨迹 12 次尝试，以及相同速度/位置盒。候选数是实际尝试，不以是否成功规避计数。

用独立 wrapper 实测每个方法已知例的 20 步：baseline FK **40 次**、poll FK **7 次**（6 候选+1 baseline 比较）、SVD **20 次**。外向例 baseline FK=40、poll FK=14（12 候选+2 比较）、SVD=20，随后 18 步标记 budget_exhausted。没有额外 SVD。另构造一个 full-rank Jacobian 但某个 null-projector 坐标轴为零的例子：6 attempts 中 2 skips、4 candidate FK、1 comparison FK、budget_left=0，确认跳过方向也消耗预算。

observe/poll 不是等工作量的算法实验，新增计算已明确列出；三控制器之间的策略与预算相同，实际触发次数可以不同。`rejected=probe_fk−accepted` 表示计算了但未最终选中的候选数，不是循环内部每次暂时改善的次数。`saturated` 仍针对 baseline cmd→base_vel，最终动作见 vel；本轮检查两者一致。

### P04-A3-C03：完整重跑与原始质量指标

完整重新执行 `escape-study` 到 reviewer 自己目录，44 个 CSV/JSON/SVG 与保存结果逐字节相同。独立从每行 q/vel/acc 和几何重算 summary，全部汇总指标一致。已知例为：

| 方法 | observe 终点误差 | poll 终点误差 | poll RMS | 过程峰值误差 |
|---|---:|---:|---:|---:|
| pinv | 50 mm | .428502 mm | 25.3710 mm | 58.1283 mm |
| fixed-dls | 50 mm | .417559 mm | 24.9492 mm | 56.4697 mm |
| adaptive-dls | 50 mm | .428502 mm | 25.3710 mm | 58.1283 mm |

三者均满足声明的“终点至少改善 50%”。每个只接受一次 poll，随后进入常规控制；过程误差反升发生在后续控制，不违反单次 poll 的下降判据，也不能据此声称全程单调。峰值速度都是 **2 rad/s**，峰值加速度 **32 rad/s²**，是显著的运动代价，不能说该策略更平滑或硬件安全。outward/tight 为预算耗尽零接受；ordinary 的两模式数值相同、零次触发。rotated 是预先列出的边界探针，不当作盲留出效果证明。

### P04-A3-C04：独立失败反例、单位与噪声

另取 r=.99999、其余与已知例相同。解析可达见证为 q≈[−.00447214,.00894428,0]，独立 FK 误差 1.09×10⁻¹⁹ m。三个方法的 poll 都尝试 12 次，**零接受**，终点误差仍约 10 μm。这里误差大于 1 μm 触发阈值；固定 .05 rad 候选过大，且策略不缩步，因而可漏掉更近的可达解。这是已验证的能力边界，报告不把“无动作”变成不可达判定。该反例的三条完整 CSV 已保存。

新运行相同 .95 目标的世界坐标旋转 +.7 rad（同步移动 q1 限位），最大关节等变误差 4.45×10⁻¹⁶ rad。长度/目标/λ/threshold 同时从 m 转 mm 后，最大角度差 6.67×10⁻¹⁶ rad，距离还原差 3.47×10⁻¹⁶ m。另加当前径向观测偏移 .002 m，独立验证当前及所有候选用相同 shifted target .948 m 比较；该一步的 measurement-space 距离为 .052 m。没有混用有噪声当前距离与无噪声候选距离。

### P04-A3-C05：原比较没有被 V3 成功例取代

从 calibration.csv 独立按协议重算六候选家族选择，仍得到 fixed (.008,.14)、adaptive (.025,.05)，与 V3 复用参数一致。从 holdout.csv 独立分组均值，near adaptive RMS .265188 mm 对 fixed .197475 mm，而加速度 16.1914 对 16.3481 rad/s²，H1 仍 false。far RMS 两者 .0786800 mm、H2 true；适用的是阻尼未激活的原远场条件，不证明 active adaptive 分支总是不劣。unreachable adaptive travel ratio .955928 也保留，不能把低加速度解释为同样跟踪进度下的绝对优越。

## 复查入口、问题记录和边界

在项目根运行 `OPENBLAS_NUM_THREADS=1 python docs/reviews/research-a-v3/independent.py`；exit 0。完整 study 重跑、FFprobe/FFmpeg 检查也成功。脚本、raw audits、实际计数、单位/旋转/噪声结果、counterexample CSV 和中帧均在 `research-a-v3/`。源绑定更新本身通过指定的 source_manifest.py 完成，没有手工 Git 或生产改动。

`findings=[]`，C01–C05 为稳定核验编号。没有为形式把已明确限定的启发式局限列为生产缺陷，但已用实际可复查反例证明这一局限；若未来承诺任意可达停滞必能逃离，该反例会直接否定承诺。未对所有姿态、噪声、dt、速度/位置盒给出保证；未测碰撞、真实动力学、执行延迟、力矩或加速度约束。预算耗尽和无下降不产生 reachability certificate。固定有限 null-direction 集与无缩步策略不满足所引 GSS 收敛理论的条件，当前代码和文档不声称全局收敛。未完整重跑 V1 的全部 calibration/holdout 轨迹，只从原始条件数据重算调参与假设。

当前无需作者生产修复；任何扩大成功范围的声明，应先改变算法并在这个新失败反例以及更广条件上独立复验。

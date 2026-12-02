# P03 · V3 独立科研审查 A

**Verdict: pass。** 新三子步 RATTLE 的组合系数、带驱动力的有符号时间推进、失败记账和观察到的四阶收敛获得本轮独立解析/数值检查支持。投影 RK4 仍在全部 12 个同力预算的 tight 比较中给出最小端点误差；粗约束容差降阶与全部近 toggle 压力失败也保留。没有发现需要阻塞交付的理论错误。

## 身份和源绑定

- 实际 reviewer `/root/research_a`；role `A`；`implementation_participation=false`；日期 2026-12-02。
- reviewed_commit `a5fb2bfd4ba7f92733f80edd2d6a9c3dd68c746c`。
- reviewed_tree `972cbfa5cb6d8a53a8891fbaecdc8dbf79ff7bcb`。
- reviewed_source_sha256 `a696207fdb06d56eb1e59d6ea351022b0bb755c42cd7a8cc1beba3d87faac189`。
- 批次 source_manifest.py 的 65 个非 bookkeeping 文件与当前磁盘 SHA256 全部相同，清单在 `research-a-v3/source-manifest.json`。

本轮为恢复后的新执行，未复造先前丢失 A 日志；没有修改生产代码。先看 `evidence/composition/convergence.png` 与 `evidence/composed-motion.png`，在读本轮解释前记录观察。收敛图明确显示 RK4 端点误差最低。之后读 P03 brief、REVIEW、README、V3 protocol、model/chart/solver/study/composition_study 和所有关键 raw tables。实际解析 composed GIF：90 帧，每帧 60 ms，播放 5.4 s；又提取并实际打开中帧，标示物理时间 0.700 s，与 demo 的时间显示一致。播放时长不等同于研究 T=.4 s。

## 一手来源及适用边界

实际打开并读 Yoshida 1990 正文 §3–4，尤其 (3.3)–(3.7)、(4.1)–(4.6)。DOI 入口本轮无法访问，随后取得大学镜像的论文全文，未靠摘要代替推导。该论文对称组合的三次误差消除支持系数构造；把它用于带 Newton 容差和分支守卫的约束程序，还需检查局部光滑/唯一性，不能直接移植为数值实现的全域定理。

- Yoshida, *Construction of higher order symplectic integrators*, Physics Letters A 150, 262–268：<https://tlakoba.w3.uvm.edu/math6737/for_final_topics/SSM_1990_Yoshida.pdf>；DOI <https://doi.org/10.1016/0375-9601(90)90092-3>。
- LAMMPS SHAKE/RATTLE 位置、速度约束、tol/iteration 说明：<https://docs.lammps.org/fix_shake.html>。
- GROMACS constraint algorithms 的 SHAKE/RATTLE 与 Jacobian/mass projection 公式：<https://manual.gromacs.org/documentation/2025-current/reference-manual/algorithms/constraint-algorithms.html>。
- IDA 一致初值和 index-one 限制：<https://sundials.readthedocs.io/en/latest/ida/Mathematics_link.html>。

本轮读取后未将 IDA 当作原始 index-three 四杆 DAE 的直接 oracle，也未将分子动力学软件的性能数字移植到本项目。

## 独立核验

### P03-A3-C01：组合与非自治时间

代码的 \(a=1/(2-2^{1/3})\)、\(b=1-2a\) 为 1.3512071919596578、−1.7024143839193155。独立检查 \(2a+b=1\)，二进制算得 \(2a^3+b^3=-8.88\times10^{-16}\)，符合舍入精度。对称二阶映射的对数只有奇次项，消掉 h³ 项得到局部 h⁵；这一推断只在局部规则解支上适用。

把 t 纳入扩展状态，每个有符号子步都在其起点与终点计算外力，反向重放从 T 开始，用相同终态速度和负 dt。该操作测试逆映射，不是将非自治问题简单翻转速度后重新从 t=0 施力。本轮独立 wrapper 记录三子步 20 宏步的每一次真实 force/jac 调用：120 个 force，与日志一致；实际取值时间从 −0.00702414383919 到 .40702414383919 s，和按有符号权重独立生成的时钟最大差 5.56×10⁻¹⁷ s。实际 361 次 Jacobian 与 solver+diagnostic 合计一致；初始化两次 chart solve 单列。

### P03-A3-C02：解析离散解，不用自身细步充当真值

新脚本选择规则平行四边形 \(AB=DC=a=.6\)、\(BC=AD=d=1.4\)，取 C=D+B。无外力时物理解析解为 \(\theta=\theta_0+\omega t\)。更强的是可独立推导单次 RATTLE 的离散角增量为 \(\arcsin(h\omega)\)，三子步角增量为

\[
2\arcsin(ah\omega)+\arcsin(bh\omega).
\]

使用解析位置/速度直接初始化，绕过生产 circle chart，检查 N=10,20,40,80。生产离散态与此有限步长解析式的最大全状态差为 **3.42×10⁻¹³**。三子步相对连续解的位置误差为 5.58386e−7、3.47566e−8、2.17007e−9、1.35531e−10 m；RATTLE 对应呈二阶。这样既检查组合，也独立检验了约束乘子修正方向与速度投影。

### P03-A3-C03：独立受驱单角方程及功账

同一解析几何，质量总和 M=2.6，直接推导

\[
\ddot\theta=-\frac{g}{a}\cos\theta-\frac{2\sin(3t)}{Ma}\sin\theta,
\quad \dot W=-2a\sin(3t)\sin\theta\dot\theta.
\]

它不使用生产 chart 的 tangent/curvature。用独立 DOP853 在 T=.25 s 上作两档精度检查，端点参考差 2.60×10⁻¹⁶ m。生产三子步 N=10,20,40,80 的位置误差为 4.51489e−7、2.86318e−8、1.79599e−9、1.12373e−10 m，邻阶 3.9790、3.9948、3.9984。RATTLE 邻阶趋于 2；RK4 趋于 4 且在同 N 时仍更精确。受驱三子步反向返回全状态误差在 2.18e−14 至 7.52e−13。

独立重算输出宏网格的梯形功，与日志最多差 4.17×10⁻¹⁷ J。相对连续功参考，triple 功误差从 2.84212e−4 降至 4.42706e−6 J，仍主要是二阶梯形诊断误差。因此本项目的能量减功曲线不能被解释成积分器已获得四阶功积分；协议明确所有方法使用共同梯形诊断，未做这种宣称。

### P03-A3-C04：全实验重跑、粗容差与真实失败成本

本轮运行完整 `composition-study` 到 reviewer 自己目录。72 常规格点、对应反向与 9 个 stress 全部保存；**17 个非计时 CSV/JSON 与原结果逐字节相同**。timings 单独保留本轮新测，不要求重现机器时间。原始 regular.csv 独立重算如下：

| case | tight 最细邻阶 | loose 最细邻阶 |
|---|---:|---:|
| branch −1, conservative | 4.0035503 | 0.2253834 |
| branch +1, conservative | 4.0024412 | 3.6169541 |
| branch +1, driven | 4.0025291 | 3.6001196 |

72 个 regular 均成功；tight 下三子步胜普通 RATTLE 12/12，但胜 RK4 **0/12**。研究按实际 forward force 预算 120/240/480/960 配对，分别采用 B/2、B/4、B/6 宏步。约束/Jacobian/solve/newton、初始化与诊断分开记录。unit-weight cost 是比较用代理，timings 才是包含初始化、诊断和 Python 开销的实际一次性 elapsed measurement；它们不等价，也不足以支持跨机器速度优越性。

独立再给近死点失败包上真实 force/jac/solve 计数器：epsilon=1e−5 的 triple 首子步 Newton 失败，实际 force=1、Jacobian=17、solve=17；日志为 force=1、solver Jacobian=16+diagnostic 1、solver solve=15+initialization 2，完全匹配。失败目标时间 .02702414 与宏端点 .02 分列，初始行保留、accepted macrosteps=0。精确 tangent epsilon=0 在初始化即停止，零 force/jac/solve 和零输出行；没有为失败填入伪造零误差。

原 V1 H1 重新从 raw h1.csv 判断为 4/6 通过，故合取假设仍否定；H2 raw matched median 为 RATTLE 5.62231e−14、RK4 1.13111e−6 m，仍仅支持其回归误差结论。没有用该结果抹去 RK4 的端点精度优势。

## 复查入口与未验证边界

在项目根运行：`OPENBLAS_NUM_THREADS=1 python docs/reviews/research-a-v3/independent.py` 和 `OPENBLAS_NUM_THREADS=1 python docs/reviews/research-a-v3/failure-and-cost-audit.py`；两者 exit 0。完整 study 命令及 stdout、重跑数据、独立脚本、JSON、force-clock 全序列和实际查看过的 GIF 中帧在 `research-a-v3/`。

`findings=[]`；C01–C04 为稳定核验编号。没有测离散 symplectic two-form，没有对有限 Newton tolerance 给出全局阶数证明；stage endpoint 守卫不能排除两个端点间发生偶数次分支交叉。精确 tangent 及 near-toggle 的所有 9 个固定步长尝试均失败，这不是已解决边界。DOP853 加密差不是严格误差界；独立解析自由解提供了另一类证据。运行时间只测本机单次，未估计置信区间。未重跑全部 V1 study，仅核对其 raw 判定。

当前无需生产修复；若扩展到碰撞、杆惯量、摩擦、非光滑力或事件定位，不能直接沿用本轮的局部光滑组合结论。

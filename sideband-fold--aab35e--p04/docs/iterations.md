# 阶段与复核记录

## 2026-12-02：恢复的立项证据

恢复的是同批、同槽位的远端 `docs/brief.json`（Git blob `abbcfe6e143bee6d2a60c7905039a833888d2712`）和原对话的调研记录。立项时的 SciPy spike 报告 5/15/30 Hz 的 RMSE 为 3.58e-15、3.84e-15、0.3110063。原执行机中断后没有取回这组 spike 的逐样点文件。

## 2026-12-03：新写的 V0

新写 `v0.js` 按定义逐项计算前向和逆向 DFT，单独对三种频率重做主验证，未调用 SciPy、V1 的 FFT 或回归。V8 实跑的 RMSE 为 4.84e-14、4.63e-14、0.3110063192，均跨过预设阈值。逐项结果保存在 [v0.json](../evidence/v0.json)。V0 项目子树对象为 `1853d3c9192eb20d32f8bb3fb29cddb3f57e73ad`，复验命令为 `node v0.js`。当时尚缺完整参数对照、已知结构拟合与导出。

## 2026-12-03：新写的 V1

本轮新写 FFT、显式三谱线参照、三列 SVD 拟合、CLI、预设实验和复核入口。研究使用数值 CLI 和静态实验图。图、绘图代码和 129 条记录均取自相同计算路径。分配的 V8 隔离环境已运行研究与 26 个算法检查，逐样点 CSV、扫表与主条件 JSON 均来自该次计算。相同 CLI 的参数解析与导出逻辑以内存文件系统适配器执行；详细输出区分了这项自测和实际操作系统执行。[V1 精确检查记录](../evidence/v1/checks.json) · [CLI 自测环境与结果](../evidence/v1/cli-smoke.json)

原 Linux shell 在恢复时不可用。本阶段的 V8 自测不构成 Node 原生文件系统或可选 SciPy 路径的本机证明。`python3 verify.py` 在临时目录实跑 Node 主入口并复核输出；安装 NumPy/SciPy 后 `python3 verify.py --scipy` 再独立检查五条完整记录。实际 Ubuntu CI 与独立审查由批次协调人绑定到冻结提交。当前项目作者的数值结论为“在声明范围内获得支持”，独立审查由批次另行记录。

## V2 · 独立意见的修正与实测

方法评审提供 π/3 与 π/2 错相位反例，复现评审提供 31 点裁剪反例，来源评审指出第 9,216,000 点附近的三角求值精度。现可在同一条观测上改变拟合相位或时钟，归档独立闭式和观测残差；31 点记录对八种裁剪比例复算；大起点先按周期约化。大起点 Hilbert 误差从约 8.45e−10 降到 6.29e−14。[方法评审](../../_lab/batches/20261202-aab35e60dc/reviews/research-v1-method.md) · [复现评审](../../_lab/batches/20261202-aab35e60dc/reviews/p04-replay.md) · [来源评审](../../_lab/batches/20261202-aab35e60dc/reviews/research-v1-sources.md)

恢复环境的 V8 重跑 26 个原算法检查、129 行扫表和 4,918 行观测，并运行 V2 的 10 个相位/时钟组、8 个裁剪比例和起点平移判据。原 V1 两表按冻结容差全部一致。Ubuntu 重跑入口为 `python3 verify.py --scipy`，原 V1 的独立 [SciPy 运行](https://github.com/juglanshutao-sudo/codex-random/actions/runs/47096095896) 与本轮 V8 运行分开留存。[V2 运行记录](../evidence/v2/verification.json)

## V3 · 零频两侧的亚频格对照

来源评审指出 19.99 和 20.01 Hz 在 1 秒下具有接近的有限 FFT 错误，给出了可复核的相位设置。新设原采样率复现对照和固定 128 Hz 的 7 个时长×4 个相位差×2 个频率实验，归档完整扫表、两条代表记录和图。运行 V8 精确模块及直接 DFT 复核，1 秒两条 FFT-真值误差之差 3.44e−6，而对应连续谱线误差之差为 .43631。100 秒时八组最大 FFT-连续谱线误差为 5.25e−13。标签为“在声明范围内获得支持”。[实测输出](../evidence/v3/validation.json) · [方法与可证伪阈值](../METHODS.md)

复现命令为 `node cli.js boundary --out near-dc` 和 `python3 verify.py --scipy`。V3 新增的 58 个原生 SciPy 参照由有相应依赖的 CI 执行；此处记录作者在 V8 中完成的数值实验。[2017 年原研究](https://doi.org/10.1016/j.ymssp.2017.04.020)

# P12 轨迹校对台 · 独立留出及纠错复验

签署人 `/root/formats_review`，2026-12-02 UTC。受审提交 `c078dfbaa919138d315e13127b762ddd801499ce`，使用 Git 独立解包、CPython 3.12.14。本人编写本次留出及泄漏反例，未参与产品实现。

## 使用和数据依据

GraphHopper 用户 geolives 描述其自托管服务用于步行、越野骑行和车辆轨迹，并希望保留真实所走路段。导航偏好可能改变路线的实际限制，支持了逐点对照与人工复核这个目标。算法参照为 Newson 和 Krumm 的带噪 GPS 匹配。公开样例来自 Amazon Science 固定提交的 GNSS 接收机数据，项目注明了 CC BY 4.0、作者、代理标签和局部坐标推导。[一手用户需求](https://discuss.graphhopper.com/t/map-matching-api-raw-snapping/8598) · [原论文](https://www.microsoft.com/en-us/research/publication/hidden-markov-map-matching-noise-sparseness/) · [原始记录](https://github.com/amazon-science/precision-gnss/tree/264270abf9d48fb38068e250f504bed9abd48f40)

运行 `python -B real_extract.py trajectories.zip rebuilt.json` 及 `cmp rebuilt.json examples/public-drive.json`。原 ZIP 摘要 `b7b8a2d878026605d59aa87fbdb88f77e3650b102d59e43fbba8575d583df91e`，重建 JSON 摘要 `13308255f52568ed2723d8f4e89416e890f2f3e63f9298c50ca1e85144439a91`，逐字节一致。项目自带 6 项测试通过。

## 新留出及标签修订

我另取同一路网的四条未见完整节点序列 habeg、febah、defcb、gedh，各生成四条行走记录。每段以约 7 米等距采样，每个坐标加标准差 6 米的独立高斯误差，种子 99211–99226。标签直接取模拟器中所走的边。用原有 24 条训练，正式 CLI 训练、修订、再训练、留出评估、删除所有测试标签后推断。用 `python -B path/to/holdout_oracle.py` 重放。[独立留出脚本](holdout_oracle.py)

| 条件 | 点数 | 最近边正确 | 模型正确 | 模糊点 |
|---|---:|---:|---:|---:|
| 初始训练 | 452 | 334 | 414 | 42 |
| 修正 train-000 第 2 个索引，从 upper0 改为 lower0 | 452 | 334 | 414 | 43 |

留出摘要均为 `31a60c9379dfe510e008f90f0a5d117dfb154da3d5c7d38733652ed4d48029eb`。σ 从 5.41248 降至 5.38576 米，β 从 3.22956 降至 3.08538 米。删掉测试标签后所查轨迹的逐点结果完全相同。修订后旧模型评估、通过 correct 改测试标签，两次均返回 2。新实验验证了同图已知边的四种新组合，城市、模型外道路与人工标注步行数据仍未覆盖。

## 影响及复验

**中等影响。** 直接复制整个 train-000，保留原始坐标、source 及标签，仅将 ID 换为 reimported-under-new-id 并设 split=test。evaluate 返回 0，把重复记录列入正式留出结果。该缺口影响用户导入或改名后验证独立性，本次未发现打包实验本身有此泄漏。复验宜对跨集合的完全相同观测序列进行拒绝或明确标注，同时保留同路径、相同来源但独立采集的数据。若用户更改标签，也须以观测序列识别。进一步建议将整条路线模板留出、独立噪声变化和按轨迹分布统计纳入可复现实验，以限制泛化结论。

## V3 冻结提交复验 · 通过

签署人 `/root/formats_review`，2026-12-02 UTC。用 `git archive` 重新解包 `b0308ff51ce00d01dc27a8b1264845fce29dd679`。原独立 452 点留出仍为最近边 334、模型 414；相同坐标换 ID 的跨分区副本如今返回 2。用真实 V1 的 public-model.json 在 V3 CLI 重开评估成功；将训练副本的 ID、source 和全部标签一起更换，去掉参考坐标，仍返回明确的 overlapping 错误且未写报告。11 项项目测试通过。

从零运行 generalization.py，七份 JSON 与冻结档逐字节相同。独立按边序列检查六条留出路线正反向均未完整出现在训练模板中。对 4×36 条轨迹的逐点错配重新加总。每档各有 1,286 点，模型正确数依次为 1,219、1,164、1,031、826；复核发现数 / 漏检数依次为 61/6、92/30、147/108、192/268。相关漂移的弱项在汇总及逐点记录中均能复现。原泄漏问题已闭合，裁剪或重采样产生的非完全重复轨迹仍需来源分组。复现命令为 `python -B path/to/generalization_replay.py V1/evidence/public-model.json`。[独立复验程序](generalization_replay.py)

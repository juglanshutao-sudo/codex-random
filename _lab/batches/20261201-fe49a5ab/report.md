# 批次 20261201-fe49a5ab

[共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-fe49a5ab) · [开工记录](launch.md) · [候选池](candidates.json) · [代码及复验版本](versions.json) · [独立评审原件](reviews/)

| 槽位 | 作品 | 核心操作 | 进度 | 可核验材料 |
| --- | --- | --- | --- | --- |
| P01 | [SumLedger](../../../sumledger--fe49a5ab--p01/) | 顺序、配对与补偿求和对照精确二进有理数真值，区分问题条件数与舍入误差 | 已修正，待深化复验 | [V1](https://github.com/juglanshutao-sudo/codex-random/commit/93396424b0f3e8ac547b86e78cfd47cc1cf3f7b8) · [V2](https://github.com/juglanshutao-sudo/codex-random/commit/8143245507a3d54baa43e7bfaee55e6f8b50fa6b) |
| P02 | [Calibridge](../../../calibridge--fe49a5ab--p02/) | 保序回归、分箱与恒等预测在分布变化下的独立留出实验 | 已修正，待深化复验 | [V1](https://github.com/juglanshutao-sudo/codex-random/commit/c8cb883cf30f38c9c626a8b8ce5c64fb740f0017) · [V2](https://github.com/juglanshutao-sudo/codex-random/commit/d4d3bf32d32d8d1c9251ac7e10e1a09f87a93d3e) |
| P03 | [Fillfront](../../../fillfront--fe49a5ab--p03/) | 模拟符号 Cholesky 补边与峰值前沿，小图最优次序作对照 | 已修正，待深化复验 | [V1](https://github.com/juglanshutao-sudo/codex-random/commit/1056be39cf857163d8ca0995956dd15ee8c4c599) · [V2](https://github.com/juglanshutao-sudo/codex-random/commit/2e61a47d86bbfeb3c27ba52e3ed8022b2fbf9248) |
| P04 | [Tickcarry](../../../tickcarry--fe49a5ab--p04/) | 对照逐帧取整、按分段重置与保留有理相位三种时钟，分离连续节目和独立素材的参考相位 | 已修正，待深化复验 | [V1](https://github.com/juglanshutao-sudo/codex-random/commit/fb7541c25e48060b69a56e8abf46610af26d7cf7) · [V2](https://github.com/juglanshutao-sudo/codex-random/commit/167f2696200d7db1657f49094dd30c91f6da138a) |
| P05 | [CuePair](../../../cuepair--fe49a5ab--p05/) | 按时间证据以单调动态规划对齐不同拆句，允许多对一、一对多或缺句，保留疑难组 | 审查中 | [V1](https://github.com/juglanshutao-sudo/codex-random/commit/4f723ba30bb9e67521cfb772bf0aa7d743281aa4) |
| P06 | [Servicefold](../../../servicefold--fe49a5ab--p06/) | 把有顺序的站点单调配准到 GTFS 线路折线，环线和折返允许经过同一位置多次 | 审查中 | [V1](https://github.com/juglanshutao-sudo/codex-random/commit/4103c0b0ba92124711f908f710ac22b14d407ef4) |
| P07 | [HDU Atlas](../../../hduatlas--fe49a5ab--p07/) | 以 2880 字节边界遍历 HDU，解析 image 数值缩放、缺失值和二维 cutout | 审查中 | [V1](https://github.com/juglanshutao-sudo/codex-random/commit/ed4ce825ddc2174546b91ea7f0dc4159018e9046) |
| P08 | [Brickbill](../../../brickbill--fe49a5ab--p08/) | 解析多文件子模型实例、颜色继承、重复实例的数量与装配路径 | 审查中 | [V1](https://github.com/juglanshutao-sudo/codex-random/commit/34bb7d0e1f5eed2230a3f1eed8639eb8f12de712) |
| P09 | [Tidal Council](../../../tidal-council--fe49a5ab--p09/) | 调度水位和栖地容量，权衡不同鸟群需求，逐轮揭示潮情 | 审查中 | [V1](https://github.com/juglanshutao-sudo/codex-random/commit/5fb3b81454d5eb7cf2a6140295853829bab237d2) |
| P10 | Strata Press | 沉积、侵蚀和分段断层位移合成可重建的二维剖面 | 开发中 | 见共同登记 |
| P11 | [Fretwalk](../../../fretwalk--fe49a5ab--p11/) | 从调弦与品距生成可选音位，以换把、跨弦和伸展代价解多阶段路径 | 审查中 | [V1](https://github.com/juglanshutao-sudo/codex-random/commit/bc7e11be7e9e94d2b419df22f2b2b4cd8ea3d718) |
| P12 | Replygrove | 用 Message-ID、References 和 In-Reply-To 构造显式缺失节点的会话森林并处理环和重复 | 开发中 | 见共同登记 |
| P13 | Relevance Desk | 语料拟合 TF-IDF 与 Rocchio 反馈，保留标签、排名变化和原文证据 | 开发中 | 见共同登记 |
| P14 | Wavecue | 搜索边界波形相似度并导出帧精确循环、交叉淡化和账单 | 开发中 | 见共同登记 |
| P15 | Lantern Parity | GF(2) 状态变换、可达性和解见证，分章目标与自由种子 | 开发中 | 见共同登记 |
| P16 | Finiteglass | 可达状态划分最小化及乘积自动机 BFS 生成最短区分词，支持部分转移 | 已登记 | 见共同登记 |

## 四项实验

图表由四项实验的原始结果生成。左上为 36 次指定顺序中正确舍入的次数。右上为相对于原概率的总体 Brier 遗憾差，低于零表示在该场景有收益。左下为广度优先编号的完全二叉树。右下只画连续节目时间原点，独立片段原点的结果可在 Tickcarry 中对照。

![数值求和、概率校准、稀疏消元和有理时钟的实验结果](research.png)

在仓库中运行 `python _lab/batches/20261201-fe49a5ab/plot_studies.py` 可重建图片，绘图依赖 Matplotlib。各实验的运行依赖及原始输入见项目目录。

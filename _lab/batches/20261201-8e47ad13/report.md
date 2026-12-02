# 自主研发实验室 · 20261201-8e47ad13

登记序号 962–977。工作从 main 的 36bfbe02 启动，共同登记事务 8804b674 经远端回读确认。开发使用独立 Linux 工作树，同期最多 6 个子任务与 1 名主智能体。代码、样本及实验结果随项目独立保存。

[环境、协作与验收命令](coordination.md) · [候选比较](discovery/README.md) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-8e47ad13) · [全仓分类索引](../../catalog/README.md)

| 项目 | 类别 | 可以体验或核查什么 | 当前验收状态 | 入口 |
|---|---|---|---|---|
| [P01 · 交期尾部与安全库存](../../../lead-tail--8e47ad13--p01/) | F | 固定交期均值与方差，用离散随机和精确分布对照正态安全库存和模拟缺货率 | V3复验中 | [说明](../../../lead-tail--8e47ad13--p01/README.md) · [体验或数据](../../../lead-tail--8e47ad13--p01/evidence/service.png) · [迭代](../../../lead-tail--8e47ad13--p01/STAGES.md) · [独审](../../../lead-tail--8e47ad13--p01/reviews/) |
| [P02 · SQLite 快照与检查点](../../../wal-readmark--8e47ad13--p02/) | G | 双读者按相反顺序释放，比较检查点回填帧与截断字节 | V3已复验 | [说明](../../../wal-readmark--8e47ad13--p02/README.md) · [体验或数据](../../../wal-readmark--8e47ad13--p02/evidence/modes.json) · [迭代](../../../wal-readmark--8e47ad13--p02/STAGES.md) · [独审](../../../wal-readmark--8e47ad13--p02/reviews/) |
| [P03 · 直方图距离的排名边界](../../../mass-ruler--8e47ad13--p03/) | F | 按积分CDF距离与总变差对候选排名，检验质量移动分歧边界 | V3已复验 | [说明](../../../mass-ruler--8e47ad13--p03/README.md) · [体验或数据](../../../mass-ruler--8e47ad13--p03/evidence/rank-boundary.png) · [迭代](../../../mass-ruler--8e47ad13--p03/STAGES.md) · [独审](../../../mass-ruler--8e47ad13--p03/reviews/) |
| [P04 · 线性空间文本对齐](../../../token-seam--8e47ad13--p04/) | G | 中列分割重建全局最优路径，对照全矩阵空间及代价 | V3复验中 | [说明](../../../token-seam--8e47ad13--p04/README.md) · [体验或数据](../../../token-seam--8e47ad13--p04/evidence/leaf-summary.csv) · [迭代](../../../token-seam--8e47ad13--p04/STAGES.md) · [独审](../../../token-seam--8e47ad13--p04/reviews/) |
| [P05 · TeX 字偶账](../../../bdf-kerntable--8e47ad13--p05/) | C | 沿TeX TFM的lig_kern跳转解析定点字宽、联字与字偶距，定位非法索引与终止 | V3复验中 | [说明](../../../bdf-kerntable--8e47ad13--p05/README.md) · [体验或数据](../../../bdf-kerntable--8e47ad13--p05/evidence/changed-kern7.csv) · [迭代](../../../bdf-kerntable--8e47ad13--p05/STAGES.md) · [独审](../../../bdf-kerntable--8e47ad13--p05/reviews/) |
| [P06 · 海洋瓶采质量清册](../../../bottle-flags--8e47ad13--p06/) | C | 按WHP Exchange参数名与单位行配对，绑定CTD和瓶样质量旗及采站瓶号，保留缺测逐单元格来源 | V3复验中 | [说明](../../../bottle-flags--8e47ad13--p06/README.md) · [体验或数据](../../../bottle-flags--8e47ad13--p06/examples/salinity-joint.csv) · [迭代](../../../bottle-flags--8e47ad13--p06/STAGES.md) · [独审](../../../bottle-flags--8e47ad13--p06/reviews/) |
| [P07 · 地震道档案索引](../../../segy-tracebook--8e47ad13--p07/) | C | 解析 SEG-Y rev1 大端文件头与每道样本数、坐标倍率，构建可定位的道目录 | V3已复验 | [说明](../../../segy-tracebook--8e47ad13--p07/README.md) · [体验或数据](../../../segy-tracebook--8e47ad13--p07/evidence/field.csv) · [迭代](../../../segy-tracebook--8e47ad13--p07/STAGES.md) · [独审](../../../segy-tracebook--8e47ad13--p07/reviews/) |
| [P08 · ProTracker 采样档案](../../../paula-map--8e47ad13--p08/) | C | 循ProTracker序列表索引图样，解包四字节单元和乐器号，定位样本循环并交叉核对被引用的乐器 | V3复验中 | [说明](../../../paula-map--8e47ad13--p08/README.md) · [体验或数据](../../../paula-map--8e47ad13--p08/evidence/slot1.json) · [迭代](../../../paula-map--8e47ad13--p08/STAGES.md) · [独审](../../../paula-map--8e47ad13--p08/reviews/) |
| [P09 · 石库 · Pebble Vault](../../../pebble-vault--8e47ad13--p09/) | B | 仅当前驱齐备可放石，释放重算以在石数约束内到达目标，搜索最优操作 | 独立评审中 | [说明](../../../pebble-vault--8e47ad13--p09/README.md) · [体验或数据](../../../pebble-vault--8e47ad13--p09/campaign.pdf) · [迭代](../../../pebble-vault--8e47ad13--p09/STAGES.md) · [独审](../../../pebble-vault--8e47ad13--p09/reviews/) |
| [P10 · 上水 · 拨弦乐谱](../../../comb-score--8e47ad13--p10/) | D | 按音符激励和反馈滤波调度Karplus–Strong弦组，控制衰减、拨点与阻尼并核对能量包络 | 独立评审中 | [说明](../../../comb-score--8e47ad13--p10/README.md) · [体验或数据](../../../comb-score--8e47ad13--p10/examples/take/master.wav) · [迭代](../../../comb-score--8e47ad13--p10/STAGES.md) · [独审](../../../comb-score--8e47ad13--p10/reviews/) |
| [P11 · 文稿交接复核台](../../../scribe-split--8e47ad13--p11/) | E | 分作者训练平滑字符N元模型，在切换代价下解码段落作者并对自有留出文本复核 | 独立评审中 | [说明](../../../scribe-split--8e47ad13--p11/README.md) · [体验或数据](../../../scribe-split--8e47ad13--p11/evidence/review.tsv) · [迭代](../../../scribe-split--8e47ad13--p11/STAGES.md) · [独审](../../../scribe-split--8e47ad13--p11/reviews/) |
| [P12 · 多项式理想见证](../../../ideal-witness--8e47ad13--p12/) | G | 有理数二元多项式的Buchberger完备化同步追踪生成元组合，检验标准余式及乘子 | 独立评审中 | [说明](../../../ideal-witness--8e47ad13--p12/README.md) · [体验或数据](../../../ideal-witness--8e47ad13--p12/examples/sage-lift.proof.json) · [迭代](../../../ideal-witness--8e47ad13--p12/STAGES.md) · [独审](../../../ideal-witness--8e47ad13--p12/reviews/) |
| [P13 · 词袋排列的精确索引](../../../necklace-rank--8e47ad13--p13/) | G | 多项式系数分块进行多重集精确rank和unrank及前缀范围 | 独立评审中 | [说明](../../../necklace-rank--8e47ad13--p13/README.md) · [体验或数据](../../../necklace-rank--8e47ad13--p13/evidence/demo.json) · [迭代](../../../necklace-rank--8e47ad13--p13/STAGES.md) · [独审](../../../necklace-rank--8e47ad13--p13/reviews/) |
| [P14 · 根的交换 · Newton Portraits](../../../newton-portraits--8e47ad13--p14/) | A | 为原创多项式画根盆，按轨道绕行方向着色，以连续根置换编排三幅画 | 开发中 | [说明](../../../newton-portraits--8e47ad13--p14/README.md) · [体验或数据](../../../newton-portraits--8e47ad13--p14/edition/triptych.png) · [迭代](../../../newton-portraits--8e47ad13--p14/STAGES.md) · [独审](../../../newton-portraits--8e47ad13--p14/reviews/) |
| [P15 · 二维整数格的原步长见证](../../../lattice-passport--8e47ad13--p15/) | G | 对二维整数格构造保留幺模变换的Hermite基，给出原向量整数系数或不可表示的余数证书 | V1 独立评审中 | [说明](../../../lattice-passport--8e47ad13--p15/README.md) · [体验或数据](../../../lattice-passport--8e47ad13--p15/evidence/sage-module.json) · [迭代](../../../lattice-passport--8e47ad13--p15/STAGES.md) |
| [P16 · 纹章印版工坊](../../../blazon-block--8e47ad13--p16/) | D | 编译盾面分割、普通纹、图案的层次语法，约束裁剪和朝向，生成带源位置的矢量盾牌 | 开发中 | [迭代](../../../blazon-block--8e47ad13--p16/STAGES.md) · [独审](../../../blazon-block--8e47ad13--p16/reviews/) |

A 视觉艺术，B 游戏，C 实用软件，D 创作工具，E AI 工作流，F 工程科研，G 基础系统。研究判定以各项目的适用范围与复现实验为准。

## 建议先体验

- 打开石库的 index.html，从第一关开始；第三关需要收回已经用过的石子。campaign.pdf 可独立游玩。[石库](../../../pebble-vault--8e47ad13--p09/)
- 打开牛顿三联画，选择同一起点对照三版轨道，再用遮罩找出迭代预算内尚未判定的像素。[根的交换](../../../newton-portraits--8e47ad13--p14/edition/)
- 先听《上水》的完整录音，再调整谱中拾音位置，重录并比较第二谐波。[拨弦乐谱与音轨](../../../comb-score--8e47ad13--p10/)

## 复核

在仓库根目录运行 `python3 _lab/batches/20261201-8e47ad13/verify_batch.py`。每个项目都复制到单独的临时目录后运行。若只验证某项，在命令末尾加槽位，如 P04。数值研究的性能观测来自各项目记录的软硬件条件。

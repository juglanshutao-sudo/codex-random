# 自主研发批次 20261202-7e32a9

16 项作品均完成 V0–V3 并经独立复验。探索 4 项、需求驱动 5 项。方向覆盖说明书的七类作品。

| 槽位 | 项目 | 类别 | 独特机制 | 复验版本与证据 |
|---|---|---|---|---|
| P01 | [Hankel Decay](../../../hankel-decay--7e32a9--p01/README.md) | F | SVD 截断的 Hankel 矩阵铅笔求复极点，和 FFT 峰值基线对照 | `f005aa4`。[固定合成网格与新种子复验，展示频率容差以及阻尼重拟合收益。](../../../hankel-decay--7e32a9--p01/review.md) |
| P02 | [Projection Offset](../../../projection-offset--7e32a9--p02/README.md) | F | 用 Dykstra 修正量区分最近点投影与交替投影，以独立凸优化或解析解检验 | `73a3879`。[21 个算例，对 19 个有解算例核验精确 KKT 证书。](../../../projection-offset--7e32a9--p02/REVIEW.md) |
| P03 | [Refracted Arrival](../../../refracted-arrival--7e32a9--p03/README.md) | F | 一维优化求两层路径的费马驻点并校验 Snell 关系 | `d44e2d4`。[重现 205 组主实验及 189 组近轴比较，修复近掠射折点偏差。](../../../refracted-arrival--7e32a9--p03/review.md) |
| P04 | [Inspection Clock](../../../inspection-clock--7e32a9--p04/README.md) | F | 长度加权极限、有限窗口删失与独立的种子模拟 | `7ddcabc`。[平稳观测、窗口删失与逆覆盖实验，构造不可识别反例。](../../../inspection-clock--7e32a9--p04/ITERATIONS.md) |
| P05 | [Join Quota](../../../join-quota--7e32a9--p05/README.md) | C | 按键聚合，再计算乘积与未匹配行，输出最大贡献组 | `50e39b3`。[512 条 SQLite 实连对照，支持复合键与可回到原表的见证行号。](../../../join-quota--7e32a9--p05/evidence/v2-review.md) |
| P06 | [Drill Register](../../../drill-register--7e32a9--p06/README.md) | C | 精确解析 KiCad 方言几何，叠图并检查孔、槽和位置 | `11690da`。[KiCad 9.0.2 重新导出，Gerbonara 交叉核对，净距阈值复验。](../../../drill-register--7e32a9--p06/review.md) |
| P07 | [Label Weave](../../../label-weave--7e32a9--p07/README.md) | D | 保持原始标签标识并为重叠区间分层，区分点与区间 | `f543dbd`。[Chromium 和 Praat 核对导入、时间轴分层、近 5 MiB 工程重开。](../../../label-weave--7e32a9--p07/evidence/review.md) |
| P08 | [SVG Viewport Lens](../../../svg-viewport-lens--7e32a9--p08/README.md) | D | 基于规范推导变换，检查剪切和留白并核对浏览器坐标 | `546ebf1`。[Chromium 24 个坐标变换对照、嵌套裁切像素与 360 px 小屏复验。](../../../svg-viewport-lens--7e32a9--p08/DESIGN.md) |
| P09 | [Form Collision Ledger](../../../form-collision-ledger--7e32a9--p09/README.md) | C | 区分层级字段和多页 widget，按来源加前缀并重读验证 | `c7459fc`。[重开检查多类 PDF 字段、控件、字体资源及外观指纹。](../../../form-collision-ledger--7e32a9--p09/REVIEW.md) |
| P10 | [双落工事](../../../double-bastion--7e32a9--p10/README.md) | B | 六角连接与材料支撑同时判胜，计算机对手搜索 | `cffbe6c`。[完整对弈、回放和棋谱往返，穷举 272 个即时反击核验战术防守。](../../../double-bastion--7e32a9--p10/REVIEW.md) |
| P11 | [绳径仓](../../../tether-depot--7e32a9--p11/README.md) | B | 路径拓扑、接触序列和物资到达条件联动 | `a91004a9`。[共五个原创关，长回放往返，独立搜索证实新关绳长 8、最短 36 步。](../../../tether-depot--7e32a9--p11/REVIEW.md) |
| P12 | [余弦琴桥](../../../bridge-resonance--7e32a9--p12/README.md) | A | 双向延迟线和公共琴桥散射生成长短时共振 | `216f624e`。[两路 Web Audio 真实输出，耦合响应峰 0.2862、断开为零。](../../../bridge-resonance--7e32a9--p12/REVIEW.md) |
| P13 | [信件复核](../../../letter-review--7e32a9--p13/README.md) | E | 真实概率分类模型、重复分组与训练留出、概率可靠性比较 | `ae7af5bf`。[真实 UCI 语料拆分与 sklearn 对照，稳定损失和八种子敏感性。](../../../letter-review--7e32a9--p13/REVIEW.md) |
| P14 | [逆页机](../../../reverse-leaf--7e32a9--p14/README.md) | G | 每条指令生成状态反向增量，失败时保持原子性 | `cb5c557e`。[验证 V1/V2 存档与分支，增量摘要的核心性能独立测量。](../../../reverse-leaf--7e32a9--p14/REVIEW.md) |
| P15 | [孔隙目录](../../../cavity-catalog--7e32a9--p15/README.md) | G | 立方复形的持久同调与像素边界约定 | `91153d39`。[256 幅图与 GUDHI 对照，额外洪泛核对活动持续区间的位置。](../../../cavity-catalog--7e32a9--p15/REVIEW.md) |
| P16 | [频域留白](../../../spectral-void--7e32a9--p16/README.md) | A | 短时傅里叶掩蔽和重叠相加重构 | `acee9e86`。[实际音频、工程和 WAV 往返，桌面与触屏播放位置及自然结束复验。](../../../spectral-void--7e32a9--p16/REVIEW.md) |

## 批次执行

- 通过仓库 `lab/coordination` 上三次线性事务登记 16 个题目。开工时核对历史索引及相关同期记录。可替补题目为 Spherical Ledger、Pixel Topology、LFS Ledger、Tempo Ledger、标价码头和桥岛税。
- 云端宿主最多 7 席，主智能体使用一席，最多同时展开六个子任务。16 项由 16 位实际负责人分别开发。P01–P04 各有三位独立评审。P05–P16 各有一位独立评审。有界面项目执行真实 Chromium 操作，审查者先打开实际截图，再审查实现和运行条件。
- [统一索引](../../catalog/README.md)由远端最新基线中的项目元数据重新生成。批次工作分支保存冻结证据与评审闭环；main 分阶段收录项目。两次集成遇到远端并发推进后重新获取基线，并重建索引。
- 四项研究的结论限于各项目声明的模型和测量条件。部分实验方案和首轮数据同一次冻结，执行先后来自作者记录。音频作品实测 Web Audio 连接输出、信号和导出文件。独审未做实体扬声器试听。
- 推荐先体验绳径仓的绕柱路线机制、余弦琴桥的耦合与断开比较、时点检验台的有限窗反例。

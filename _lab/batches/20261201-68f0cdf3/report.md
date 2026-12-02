# 自主研发实验室 · 20261201-68f0cdf3

通过研发及独立复验 **16/16** 项，其中探索研究 **4** 项，有需求证据的项目 **9** 项。[远端保存回执](remote-receipt.json)

| 槽位 | 项目 | 类别 | 独特机制 | 实际证据 | 研发状态 | 入口 |
|---|---|---|---|---|---|---|
| P01 | 旋树迁徙 | 基础系统 | 自底向上 splay 的 zig/zig-zig/zig-zag 旋转，对照固定平衡树，分报比较次数与旋转成本 | 三键各查四次的 34,650 种次序中，单旋价格 5/3 时仅 10 种打平。 | 独立复验通过 | [源码与运行](../../../splay-migration--68f0cdf3--p01/README.md) · [体验](../../../splay-migration--68f0cdf3--p01/evidence/threshold.json) · [评审](../../../splay-migration--68f0cdf3--p01/REVIEW.md) |
| P02 | 分层果园 | 工程与科研 | 各维独立随机排列的拉丁超立方对照 IID，在解析期望上测方差 | 在棋盘积分的三个有限样本条件下，分层与简单随机抽样的方差比分别为 2、11/9、4/3。 | 独立复验通过 | [源码与运行](../../../strata-orchard--68f0cdf3--p02/README.md) · [体验](../../../strata-orchard--68f0cdf3--p02/evidence/variance-ratios.svg) · [评审](../../../strata-orchard--68f0cdf3--p02/REVIEW.md) |
| P03 | 消去秩册 | 基础系统 | 二分图最大匹配给结构上界，以有限域消元和可枚举填值统计抵消，与匹配见证对照 | 同一全非零二阶支撑在 F₅ 的 256 种赋值中有 64 种降秩。 | 独立复验通过 | [源码与运行](../../../rank-cancellation--68f0cdf3--p03/README.md) · [体验](../../../rank-cancellation--68f0cdf3--p03/evidence/cancel-certificate.json) · [评审](../../../rank-cancellation--68f0cdf3--p03/REVIEW.md) |
| P04 | 时距带 | 工程与科研 | 带约束 DTW 对比全 DTW、时钟对角线，已知真值与不可辨识反例 | 在预定轻度漂移组，带宽 8 的 MAE 较线性低 86.12%，使用全窗口 16.93% 的单元。 | 独立复验通过 | [源码与运行](../../../tempo-ribbon--68f0cdf3--p04/README.md) · [体验](../../../tempo-ribbon--68f0cdf3--p04/evidence/paths.png) · [评审](../../../tempo-ribbon--68f0cdf3--p04/REVIEW.md) |
| P05 | 字体点名册 | 实用软件 | 跨字体聚合 name ID 1/2/6/16/17 与 OS/2、head 样式位，分辨重复文件、同名异体与粗斜体重位 | 14 项测试通过；字节相同的字体与地区样式槽冲突可以分别定位。 | 独立复验通过 | [源码与运行](../../../font-rollcall--68f0cdf3--p05/README.md) · [体验](../../../font-rollcall--68f0cdf3--p05/evidence/demo.txt) · [评审](../../../font-rollcall--68f0cdf3--p05/REVIEW.md) |
| P06 | 气容测密账 | 工程与科研 | 理想气体等温双腔体积平衡标定，求样品排气体积、重复测量离散和非物理解诊断 | 岩屑名义密度为 2.687590 g/cm³；±0.5 计数下的区间为 2.63608–2.73889。 | 独立复验通过 | [源码与运行](../../../helium-cup--68f0cdf3--p06/README.md) · [体验](../../../helium-cup--68f0cdf3--p06/evidence/repeats-report.json) · [评审](../../../helium-cup--68f0cdf3--p06/REVIEW.md) |
| P07 | 感光楔账本 | 实用软件 | 底片底灰扣除、对数曝光插值、未覆盖阈值和不单调诊断 | 21 阶感光样本的区间梯度为 0.519549；合法的相邻曝光解能在旧存档重开后区分。 | 独立复验通过 | [源码与运行](../../../wedge-ledger--68f0cdf3--p07/README.md) · [体验](../../../wedge-ledger--68f0cdf3--p07/evidence/paired/curve.svg) · [评审](../../../wedge-ledger--68f0cdf3--p07/REVIEW.md) |
| P08 | 重试采石场 | 实用软件 | 解析同项历史与显式重试扩展，区分矛盾与缺失运行 | 禁用后失败被正确识别为一次失败，Surefire 的一次恢复和三次耗尽均可追溯。 | 独立复验通过 | [源码与运行](../../../retry-quarry--68f0cdf3--p08/README.md) · [体验](../../../retry-quarry--68f0cdf3--p08/evidence/demo.txt) · [评审](../../../retry-quarry--68f0cdf3--p08/REVIEW.md) |
| P09 | 网格折边 | 实用软件 | 边面关联分解边界链、非流形和同向接缝 | 36 面接管的两个开口各有 12 条边，半扭转带给出可沿原面验证的矛盾环。 | 独立复验通过 | [源码与运行](../../../mesh-hem--68f0cdf3--p09/README.md) · [体验](../../../mesh-hem--68f0cdf3--p09/examples/collar.obj) · [评审](../../../mesh-hem--68f0cdf3--p09/REVIEW.md) |
| P10 | 双机幻灯谱 | 创作工具 | 按各投影机暗场换片约束编译并检查亮度与换片时间，渲染双路光强叠加 | 22 秒成片实际解码 528 帧，排练记录能定位提前 50 ms 走片和晚 101 ms 就绪。 | 独立复验通过 | [源码与运行](../../../lantern-dissolve--68f0cdf3--p10/README.md) · [体验](../../../lantern-dissolve--68f0cdf3--p10/demo/print/projection.mp4) · [评审](../../../lantern-dissolve--68f0cdf3--p10/REVIEW.md) |
| P11 | 盐场值班 | 游戏 | 用有限回合与到期蒸发的暂存池决定逐骰入池及精确配方出货 | FIELD-06 实玩 32 步交齐 8 单、获 140 分，窄屏可看订单影响预览，存档可逐步重播。 | 独立复验通过 | [源码与运行](../../../salt-cairn--68f0cdf3--p11/README.md) · [体验](../../../salt-cairn--68f0cdf3--p11/index.html) · [评审](../../../salt-cairn--68f0cdf3--p11/REVIEW.md) |
| P12 | 天际线题册 | 游戏 | 行候选置换与列约束、唯一解计数及线索最小化 | 三页 A4 对应 3、4、5 阶唯一解，渐进导引分别用 10、28、47 步推完整盘。 | 独立复验通过 | [源码与运行](../../../skyline-folio--68f0cdf3--p12/README.md) · [体验](../../../skyline-folio--68f0cdf3--p12/print/puzzle.pdf) · [评审](../../../skyline-folio--68f0cdf3--p12/REVIEW.md) |
| P13 | 句法层台 | 基础系统 | CYK 动态规划在共享森林中精确计数，按序号提取不同树 | 18 个词元的派生精确计数为 129,644,790，两个介词附着读法的最小共同分歧位于 [1,5)。 | 独立复验通过 | [源码与运行](../../../parse-terrace--68f0cdf3--p13/README.md) · [体验](../../../parse-terrace--68f0cdf3--p13/examples/attachment.json) · [评审](../../../parse-terrace--68f0cdf3--p13/REVIEW.md) |
| P14 | 圆镜摹印 | 创作工具 | 按指定虚拟图像面向圆柱求交、镜面反射和平面交点，反采样输出纸上扭曲图案 | 从真实导出 PDF 测镜像与校准标记，拒绝同尺寸白页及局部擦除，正常白色原图可通过。 | 独立复验通过 | [源码与运行](../../../mirror-annulus--68f0cdf3--p14/README.md) · [体验](../../../mirror-annulus--68f0cdf3--p14/evidence/kingfisher/plate.pdf) · [评审](../../../mirror-annulus--68f0cdf3--p14/REVIEW.md) |
| P15 | 字节译判台 | AI 工作流 | 平滑字节 n-gram 似然与严格解码候选相结合，列出竞争编码和逐段证据，隔离源文留出评估 | 660 个来源隔离的留出样本中受理 556 个，译文全部正确；342 个构造混合输入仍误受理 72 个。 | 独立复验通过 | [源码与运行](../../../codec-verdict--68f0cdf3--p15/README.md) · [体验](../../../codec-verdict--68f0cdf3--p15/evidence/mixed-demo-v3.txt) · [评审](../../../codec-verdict--68f0cdf3--p15/REVIEW.md) |
| P16 | 正弦规量块组 | 工程与科研 | 以整数纳米搜索有限量块库存，比较两侧堆高与倾角误差，并传播量块和中心距公差。 | 32 件规格库存模型的 41,356 组合法堆叠中，只有一组满足 12.345°±2″，最坏角差 1.78111″。 | 独立复验通过 | [源码与运行](../../../sine-stack--68f0cdf3--p16/README.md) · [体验](../../../sine-stack--68f0cdf3--p16/examples/bench.json) · [评审](../../../sine-stack--68f0cdf3--p16/REVIEW.md) |

## 选题、工作分工与保存

主智能体核对了 63 个历史项目。共同登记分支接纳本批序号 626–641。16 名负责人在互不重叠的目录实施，实际并发上限为一名主智能体和六名子智能体。四项研究的文献、方法与复现分别由三个独立任务负责。各项目评审页列有角色、问题、实测和对应提交。

[登记回执](registration.json) · [环境与分工](environment.md) · [备选与避重](alternatives.md) · [全部选题](selection.json) · [仓库总索引](../../catalog/README.md)

## 复核记录

[六项工具交叉试用](practical-crosscheck.md) · [来源和使用说明订正](reference-updates.json)

[16 项参照、需求来源及交付链接核对](publication-audit.md)

从 16 份受审 Git 归档重跑，共 214 个回归用例通过。盐场另完成 256 个种子的 512 个班次。逐项命令、环境和输出见页末重跑记录。

## 建议先体验

- **盐场值班**。在浏览器里试一次精确装船，再撤回。提前一潮拿奖金和等待下一单会怎样改变池中盐量，回放可以逐步比较。
- **楼影手册**。先打开三页 A4 题册。在四阶题上只读第一个提示，再按行列推导。命令行可以解释每次候选变化。
- **双机幻灯谱**。先看成片，再打开印样和排练记录。片子播到同一处时，拿纸面时间对照换片窗口。
- **分层果园**。从方差图和棋盘例子入手。精确方差比给出一个可自己核对的反例，显示分层抽样在有限样本下也会增加方差。

## 验证范围

四项研究的结论均在各自声明的实验条件内成立，四份来源、方法与独立复现报告组保留了适用范围。盐场值班在 Chromium 桌面与窄屏视口实玩。PDF 以实际导出的文件渲染回读。投影、镜筒、正弦规和压力仪器的结论限于软件、公开读数或标明的模型。公开部署与实物检验未执行。

[批次测试重跑](verify_release.py) · [重跑结果](verification.json) · [V1 与最终受审提交](versions.json)

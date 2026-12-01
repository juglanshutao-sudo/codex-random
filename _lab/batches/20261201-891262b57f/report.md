# 批次作品与证据

[批次背景、登记与环境](README.md) · [共享作品索引](../../catalog/README.md)

| 槽位 | 作品与类别 | 用途和操作 | 实际验证结果 | 研发状态 | 证据与评审 |
| --- | --- | --- | --- | --- | --- |
| P01 | [消去与求和](../../../sum-order--891262b57f--p01/) · F | 在置换和大指数跨度下测量求和误差 | 两种指数解释均未达到 5 个百分点改善门槛。精确复核 15,360 条误差分解记录。 | 研发与独立评审通过 | [示例](../../../sum-order--891262b57f--p01/README.md) · [证据](../../../sum-order--891262b57f--p01/evidence/v3-archive-check.json) · [评审](../../../sum-order--891262b57f--p01/reviews/README.md) |
| P02 | [八度误判谱](../../../octave-trace--891262b57f--p02/) · F | 学习提示既有音高估计发生八度错误的风险 | 1,920 个片段的留族试验否定了预设改善幅度。用冻结模型另测 2,304 个新片段。 | 研发与独立评审通过 | [示例](../../../octave-trace--891262b57f--p02/evidence/octave-example.wav) · [证据](../../../octave-trace--891262b57f--p02/evidence/followup-rebuild.sha256) · [评审](../../../octave-trace--891262b57f--p02/reviews/README.md) |
| P03 | [六面剪影预算](../../../outline-budget--891262b57f--p03/) · F | 对同一网格在相同三角形预算下比较剪影损失 | 12 个留出网格上的轮廓误差改善为 0.20%，95% 区间 −3.53% 至 +4.67%。另测两组训练视向旋转。 | 研发与独立评审通过 | [示例](../../../outline-budget--891262b57f--p03/evidence/example.png) · [证据](../../../outline-budget--891262b57f--p03/transfer-evidence/meshes.csv) · [评审](../../../outline-budget--891262b57f--p03/reviews/README.md) |
| P04 | [残差重启实验](../../../residual-ledger--891262b57f--p04/) · F | 比较递推残差和真实残差失配导致的过早收敛 | 256 个新系统、5 种计算预算共 5,120 次求解；500 次预算下提前复算少成功 7.81 个百分点。 | 研发与独立评审通过 | [示例](../../../residual-ledger--891262b57f--p04/evidence/overview.png) · [证据](../../../residual-ledger--891262b57f--p04/sensitivity/budgets.csv) · [评审](../../../residual-ledger--891262b57f--p04/reviews/README.md) |
| P05 | [余丝排单](../../../spool-queue--891262b57f--p05/) · C | 按实际可用线材和打印作业约束规划多次打印 | 能解释强制插单挤掉哪一单、哪一单需要换卷。6.47 g 切片估计按 6.5 g 预留。 | 研发与独立评审通过 | [示例](../../../spool-queue--891262b57f--p05/evidence/forced-plan.json) · [证据](../../../spool-queue--891262b57f--p05/evidence/forced-infeasible.json) · [评审](../../../spool-queue--891262b57f--p05/reviews/README.md) |
| P06 | [相机时钟校准](../../../clock-trail--891262b57f--p06/) · C | 用校时锚点把照片时间和轨迹对齐 | 在 8 个留出的公开 GPS 实录点上，插值位置偏差中位数为 5.764 m；半微秒失配正确转入复核。 | 研发与独立评审通过 | [示例](../../../clock-trail--891262b57f--p06/evidence/v3-ashland/review.csv) · [证据](../../../clock-trail--891262b57f--p06/evidence/v3-distance.json) · [评审](../../../clock-trail--891262b57f--p06/reviews/README.md) |
| P07 | [节目响度交接](../../../programme-level--891262b57f--p07/) · C | 批量测量节目交付响度并导出可核对的 QC 记录 | 能识别同路径媒体被替换，并把样例 2 ms 超峰定位到 2.000–2.100 s 复听窗口。 | 研发与独立评审通过 | [示例](../../../programme-level--891262b57f--p07/evidence/v3-handoff/peak-events.csv) · [证据](../../../programme-level--891262b57f--p07/evidence/trace-experiments.json) · [评审](../../../programme-level--891262b57f--p07/reviews/README.md) |
| P08 | [字体子集校样](../../../glyph-proof--891262b57f--p08/) · C | 比对原字体与子集在真实排印下的差异 | DejaVu Sans 的 5 种文字、8 条样文全部通过保留功能校样；移除连字与标记定位后，4 条被阻断。 | 研发与独立评审通过 | [示例](../../../glyph-proof--891262b57f--p08/evidence/v3/proof.html) · [证据](../../../glyph-proof--891262b57f--p08/evidence/v3/summary.json) · [评审](../../../glyph-proof--891262b57f--p08/reviews/README.md) |
| P09 | [把一拍借给我](../../../borrow-a-beat--891262b57f--p09/) · A | 将一段原创节奏拆给两人，练习后共同演奏 | 可下载双人分谱和四轮接替练习包。32 组音频条件通过，实际播放与导出逐样本一致。 | 研发与独立评审通过 | [示例](../../../borrow-a-beat--891262b57f--p09/index.html) · [证据](../../../borrow-a-beat--891262b57f--p09/evidence/v3/browser.json) · [评审](../../../borrow-a-beat--891262b57f--p09/reviews/README.md) |
| P10 | [同页异供](../../../common-testimony--891262b57f--p10/) · D | 在同一原创证词上各自涂销，叠起两版看共同保留的词 | 两台独立浏览器交换角色稿后得到相同成品；从 PDF 像素复原了两版共同保留的 5 个词位。 | 研发与独立评审通过 | [示例](../../../common-testimony--891262b57f--p10/index.html) · [证据](../../../common-testimony--891262b57f--p10/evidence/v3/browser.json) · [评审](../../../common-testimony--891262b57f--p10/reviews/README.md) |
| P11 | [柱镜画室](../../../mirror-annulus--891262b57f--p11/) · D | 在镜像画面作画，导出围绕实物圆柱镜铺放的等大畸变画纸 | 四个眼位的 9,600 个格中心与独立正向计算一致；实际签名画纸在眼位移动时保持相同。 | 研发与独立评审通过 | [示例](../../../mirror-annulus--891262b57f--p11/index.html) · [证据](../../../mirror-annulus--891262b57f--p11/evidence/v3/views.json) · [评审](../../../mirror-annulus--891262b57f--p11/reviews/README.md) |
| P12 | [退潮以后](../../../tidal-cache--891262b57f--p12/) · B | 选择潮位与调查地点，以有代价的勘察推断唯一藏物处 | 三张海图的最坏调查预算为 2、3、3。公开证据相同的情况下，提示与隐藏答案无关。 | 研发与独立评审通过 | [示例](../../../tidal-cache--891262b57f--p12/index.html) · [证据](../../../tidal-cache--891262b57f--p12/evidence/v3/browser.json) · [评审](../../../tidal-cache--891262b57f--p12/reviews/README.md) |
| P13 | [控制流铸印](../../../phi-forge--891262b57f--p13/) · G | 把含分支与循环的程序变成 SSA 并核对运行结果 | 可把 SSA 还原为可变控制流。1,296 组并行拷贝和 250 组关键回边交换通过。 | 研发与独立评审通过 | [示例](../../../phi-forge--891262b57f--p13/evidence/critical-swap-trace.json) · [证据](../../../phi-forge--891262b57f--p13/evidence/v3-tests.txt) · [评审](../../../phi-forge--891262b57f--p13/reviews/README.md) |
| P14 | [歧义见证林](../../../forest-witness--891262b57f--p14/) · G | 解析一段输入并找出两个不同的具体推导 | 在算术文法中找到长度 5 的最短歧义输入，可重放两棵树；最短串结果与 930 组穷举输入交叉验证。 | 研发与独立评审通过 | [示例](../../../forest-witness--891262b57f--p14/evidence/shortest-v3.json) · [证据](../../../forest-witness--891262b57f--p14/evidence/tests-release.txt) · [评审](../../../forest-witness--891262b57f--p14/reviews/README.md) |
| P15 | [有序层实验台](../../../run-strata--891262b57f--p15/) · G | 对磁盘键值库写删查并观察合并和恢复 | 226 个查询与参考模型一致。在 96 次均匀点查中，解码字节从 1,016,513 降至 56,203。 | 研发与独立评审通过 | [示例](../../../run-strata--891262b57f--p15/evidence/v3-index-costs.json) · [证据](../../../run-strata--891262b57f--p15/evidence/v3-index-costs.json) · [评审](../../../run-strata--891262b57f--p15/reviews/README.md) |
| P16 | [行铸](../../../line-foundry--891262b57f--p16/) · G | 比较指定行宽下的段落分行并输出排版证明 | 18 格宽样稿的可行行数为 12–42；指定 13 行的代价为 2,108，自由最优为 1,699。 | 研发与独立评审通过 | [示例](../../../line-foundry--891262b57f--p16/evidence/v3/thirteen-lines.svg) · [证据](../../../line-foundry--891262b57f--p16/evidence/v3/frontier.json) · [评审](../../../line-foundry--891262b57f--p16/reviews/README.md) |

## 实际运行画面

**P08　字体子集校样**

<a href="../../../glyph-proof--891262b57f--p08/"><img src="../../../glyph-proof--891262b57f--p08/evidence/v3/screens/desktop.png" width="580" alt="字体子集校样实际操作画面"></a>

**P09　把一拍借给我**

<a href="../../../borrow-a-beat--891262b57f--p09/"><img src="../../../borrow-a-beat--891262b57f--p09/evidence/v3/desktop.png" width="580" alt="把一拍借给我实际操作画面"></a>

**P10　同页异供**

<a href="../../../common-testimony--891262b57f--p10/"><img src="../../../common-testimony--891262b57f--p10/evidence/v3/overlap.png" width="580" alt="同页异供实际操作画面"></a>

**P11　柱镜画室**

<a href="../../../mirror-annulus--891262b57f--p11/"><img src="../../../mirror-annulus--891262b57f--p11/evidence/v3/operated-proof.png" width="580" alt="柱镜画室实际操作画面"></a>

**P12　退潮以后**

<a href="../../../tidal-cache--891262b57f--p12/"><img src="../../../tidal-cache--891262b57f--p12/evidence/v3/strategy.png" width="580" alt="退潮以后实际操作画面"></a>

# 研发与交付核对

本批的 16 个独立项目均有可运行的 V3 和独立终审记录。P01–P04 为四项可复现研究，均由三名独立评审分别核对已有工作、方法和反例。P05–P08 计入四项需求配额，依据分别为树轮年表工作流、FIDE 申和规则、探空水汽积分业务及 EBSD 的局部取向差分析。各项的真实输入和三个参照保存在项目立项与说明文件中。

从 [作品与实验](gallery.md) 可按类别查运行命令。想先体验交互，可打开 P16 的两个分面分支；读研究结果可先看 P01 的阈值反弹；无需运行环境可直接读 P14 的诗册和 P15 的印制包。

| 项目 | 类别 | 实际结果 | 入口 |
|---|---|---|---|
| P01 [发完牌还剩多少次序偏差？](../../../riffle-projection--cee797--p01/README.md) | F | RBRRBR 轮流发牌，容忍度 1/140 时第 1 轮首次达标，第 2 轮反弹，第 3 轮起永久达标。 | [演示](../../../riffle-projection--cee797--p01/examples/rebound.txt) · [审查](reviews/P01/README.md) |
| P02 [相同度数的二分图，匹配计数估计会差多少？](../../../sign-permanent--cee797--p02/README.md) | F | 每侧 8 点、预算 16 时，四环图估计全零的概率为 35.61%，偏离真值超过四分之一的概率为 62.02%。 | [演示](../../../sign-permanent--cee797--p02/evidence/v3/calibration.csv) · [审查](reviews/P02/README.md) |
| P03 [同样的请求频率会颠倒自组织列表的平均查找代价吗？](../../../list-inertia--cee797--p03/README.md) | F | 请求频率 60%、30%、10% 的主例恰有一个交点，持续概率在 19.921875% 至 20.01953125% 之间时两种算法发生换位。 | [演示](../../../list-inertia--cee797--p03/demo/principal/summary.csv) · [审查](reviews/P03/README.md) |
| P04 [相同的分区边际能支持两种相反的组间差吗？](../../../margin-witness--cee797--p04/README.md) | F | 五区合并成两个发布区的 15 种方案中，只有一种能确定差值为负。最窄的方案仍允许正负两种方向。 | [演示](../../../margin-witness--cee797--p04/evidence/v3/decision-k2.json) · [审查](reviews/P04/README.md) |
| P05 [年轮样芯合成年表](../../../ringwidth-chronology--cee797--p05/README.md) | C | 两站点逐一删去样芯再合成年表，24,890 次删除均与 dplR 对照；其中 85 次删后无样芯。 | [演示](../../../ringwidth-chronology--cee797--p05/evidence/influence-1183.txt) · [审查](reviews/P05/README.md) |
| P06 [棋谱重复局面取证](../../../repetition-witness--cee797--p06/README.md) | C | Dubov–Nakamura 实战第 38 手有 18 个合法着，只有 Rb5 能第三次形成同一局面，并可列出之前的证据手数。 | [演示](../../../repetition-witness--cee797--p06/evidence/v3-lindores.txt) · [审查](reviews/P06/README.md) |
| P07 [探空气压层水汽积分](../../../sounding-column--cee797--p07/README.md) | C | 1000–500 hPa 完整水汽柱为 43.74968 mm。另一份探空的缺报影响 16.48 hPa，程序保留分带贡献及缺口。 | [演示](../../../sounding-column--cee797--p07/evidence/v3-interrupted.txt) · [审查](reviews/P07/README.md) |
| P08 [双相钢邻点取向差](../../../cubic-neighbors--cee797--p08/README.md) | C | 实测 11,700 个像素，角阈值从 1° 调至 5° 时有 290 点增加有效邻点，15 点首次可估计。 | [演示](../../../cubic-neighbors--cee797--p08/examples/threshold-comparison.png) · [审查](reviews/P08/README.md) |
| P09 [异常分枝簿](../../../exception-bough--cee797--p09/README.md) | G | 按异常叶身份重建传播树。在三个受支持的 CPython 版本上核对显式与原样重抛，并用五个真实 TaskGroup 任务验证异常上下文。 | [演示](../../../exception-bough--cee797--p09/examples/branch-origins.trace.json) · [审查](reviews/P09/README.md) |
| P10 [保存点外键账](../../../savepoint-debt--cee797--p10/README.md) | G | 在真实 SQLite 连接里用回滚及释放探针识别同名保存点，能区分临时外键违规、失败提交与可继续修复的事务。 | [演示](../../../savepoint-debt--cee797--p10/evidence/v3-shadow-probes.json) · [审查](reviews/P10/README.md) |
| P11 [共用游标](../../../shared-offset--cee797--p11/README.md) | G | 用真实进程树、临时 seek 和恢复动作，识别当前偏移相同、底层打开文件描述不同的描述符。 | [演示](../../../shared-offset--cee797--p11/examples/equal-offsets.json) · [审查](reviews/P11/README.md) |
| P12 [跨块合字](../../../normalization-splice--cee797--p12/README.md) | G | Unicode 17.0.0 全套向量验证流式 NFC。262,144 个组合符的测试中，临时文件后端将 Python 分配峰值降至 113,226 字节。 | [演示](../../../normalization-splice--cee797--p12/evidence/demo-v3.json) · [审查](reviews/P12/README.md) |
| P13 [下一轮的邻居](../../../next-neighbors--cee797--p13/README.md) | D | 按 64 拍逐句领舞，覆盖 3–12 对舞伴的 150 个端点练习；可打印名牌、口令和进退场示意。 | [演示](../../../next-neighbors--cee797--p13/demo/v3/head-return.pdf) · [审查](reviews/P13/README.md) |
| P14 [最后一筐床单](../../../last-laundry--cee797--p14/README.md) | A | 三首复句诗共享「这头你拿着。」。网页、八页诗册和两声部排练谱让同一句话在三种交接场景中改换说话人。 | [演示](../../../last-laundry--cee797--p14/edition/last-laundry.pdf) · [审查](reviews/P14/README.md) |
| P15 [渡口两岸](../../../ferry-counterpart--cee797--p15/README.md) | A | 同一副刀路裁出十四片，互换后形成晨暮双联画。六页 A4 工单可复制文字，发行文件可独立重装验图。 | [演示](../../../ferry-counterpart--cee797--p15/edition/diptych.pdf) · [审查](reviews/P15/README.md) |
| P16 [芽在圈里](../../../inside-the-bud--cee797--p16/README.md) | B | 同一手 D·2—C·3 把 A 分到不同的面会翻转胜负，可从棋谱分辨，并逐手重放到甲第 7 手或乙第 8 手胜。 | [演示](../../../inside-the-bud--cee797--p16/index.html) · [审查](reviews/P16/README.md) |

## 证据与保存

- 批次主智能体 /root 串行处理 Git。每个项目有一名独立的项目负责人 /root/p01 至 /root/p16，分波研发。候选与参考由四个调研任务与两名专项助手准备；实际并发最多是主智能体加六个子智能体。
- 共有 24 份规定角色的首审与终审记录，另有一次无题艺术盲读和一次批次发布核对。前后两次判断均保存在同一份评审报告中。各项目的 project.json 标明被审源码提交，附录链接给出真实反例、作者修正与评审复验。
- [运行入口复查](entry-checks/) 使用隔离副本执行 CLI 或实际加载网页。PDF 的临时重建摘要和已发布文件摘要分别记录。诗册的临时重建文件与发布物摘要有差异，版面与 48 行正文由两种 PDF 引擎核对。渡口印制包另外检查了字体位置切换后的发行文件。
- [共享登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-cee797083aff) 收录 16 个槽位、线性事件、源提交及远端回读回执。公共作品索引按交付分支所有规范记录重新生成。
- [批次发布核对](release-audit.md) 记录归属、索引、字体和数据引用。

## 验证边界

- P13 已验证排练逻辑、手机和打印 PDF。P14 已核对双人分谱。两项均未进行真人舞团排练或现场双人朗读。纸本材料未做实体印刷、叠切或粘合。
- P15 的两名读者都读出夜景，也都认为两幅可分别成画。一人把另一幅读为清晨，另一人先读为黄昏并接受清晨解释。[无题初读原文](reviews/P15/fresh.md)
- 研究结论限于项目明确的模型、参数与精确枚举或实验范围。P12 磁盘后端以可用磁盘容量为界，P11 的内核对照限于支持的 POSIX 普通文件。

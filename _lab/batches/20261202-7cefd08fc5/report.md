# 20261202-7cefd08fc5 · 作品与实验

已完成 0/16 项。四项探索实验中有 0 项通过全部交付条件。P05–P08 的四项需求依据分别来自木工含水率、俱乐部帆船计分、影院放映及海报拼印的公开工作流程；其中 0 项已完成。

从仓库根目录运行下列命令。将 P09 换成表里的槽位即可启动对应体验。浏览器项目默认监听本机 8765 端口，用 Ctrl+C 结束。工程和命令行项目会直接输出样例结果；依赖与版本见对应项目说明。

```sh
python3 _lab/batches/20261202-7cefd08fc5/experience.py P09
python3 _lab/batches/20261202-7cefd08fc5/run_checks.py P09
```

想先试玩，可从 P09 的断脊棋局比较两种跳法。想直接观看作品，可看 P10 的原创新片《最后一扇窗》。想复现实验，可从 P03 切换近轴与球面模型，比较两条强度曲线。

| 槽位 | 作品及运行说明 | 体验与机制 | 状态 | 演示材料 | 独立评审 |
|---|---|---|---|---|---|
| P01 | [晶面消隐](../../../facet-envelope--7cefd08fc5--p01/README.md) · 工程与科研 | 改变晶面边能，观察哪些晶面消失，用解析临界值和独立几何算法复核。 | 待独立复验 | [打开](../../../facet-envelope--7cefd08fc5--p01/evidence/v3/desktop.png) | [A](reviews/P01-referee_a.md) · [B](reviews/P01-referee_b.md) · [C](reviews/P01-referee_c.md) |
| P02 | [评分席位](../../../rater-budget--7cefd08fc5--p02/README.md) · 工程与科研 | 把评分者的系统偏差与排序误差分开，比较改变评审人数后两种信度的差别。 | 待独立复验 | [打开](../../../rater-budget--7cefd08fc5--p02/evidence/v3/desktop-sensitivity.png) | [A](reviews/P02-referee_a.md) · [B](reviews/P02-referee_b.md) · [C](reviews/P02-referee_c.md) |
| P03 | [波带焦线](../../../zone-plate-focus--7cefd08fc5--p03/README.md) · 工程与科研 | 关闭单个透光环或改变波长，测量环带振幅的相干叠加怎样移动轴向焦点。 | 待独立复验 | [打开](../../../zone-plate-focus--7cefd08fc5--p03/evidence/v3/spherical-desktop.png) | [A](reviews/P03-referee_a.md) · [B](reviews/P03-referee_b.md) · [C](reviews/P03-referee_c.md) |
| P04 | [递减捕获](../../../depletion-passes--7cefd08fc5--p04/README.md) · 工程与科研 | 从逐轮移除计数重建种群规模的似然曲线，检查数据何时只能给出很弱的上界。 | 待独立复验 | [打开](../../../depletion-passes--7cefd08fc5--p04/evidence/v3/desktop.png) | [A](reviews/P04-referee_a.md) · [B](reviews/P04-referee_b.md) · [C](reviews/P04-referee_c.md) |
| P05 | [木芯余量](../../../slot-season--7cefd08fc5--p05/README.md) · 实用软件 | 把木芯板的纹向与湿度变化换算成槽内余量，检查卡死及脱槽边界。 | 待独立复验 | [打开](../../../slot-season--7cefd08fc5--p05/evidence/v3/shop-wet.txt) | [A](reviews/P05-referee_a.md) |
| P06 | [让时终点](../../../yardstick-finish--7cefd08fc5--p06/README.md) · 实用软件 | 给俱乐部计时表补上起航组、圈数和本地让时系数，重算每位选手的成绩。 | 待独立复验 | [打开](../../../yardstick-finish--7cefd08fc5--p06/evidence/dusk.txt) | [C](reviews/P06-referee_c.md) |
| P07 | [放映场记卡](../../../reel-cuecard--7cefd08fc5--p07/README.md) · 实用软件 | 把多卷数字电影播放清单的本地标记转换成跨卷放映提示卡。 | 待独立复验 | [打开](../../../reel-cuecard--7cefd08fc5--p07/evidence/v3/revision-print.pdf) | [D](reviews/P07-referee_d.md) |
| P08 | [跨页拼印](../../../poster-seams--7cefd08fc5--p08/README.md) · 实用软件 | 把按实际尺寸设计的图稿分幅，生成带重叠、对位标和校准尺的可打印文件。 | 待独立复验 | [打开](../../../poster-seams--7cefd08fc5--p08/evidence/v3/desktop.png) | [D](reviews/P08-referee_d.md) |
| P09 | [锚堆棋](../../../cairn-drift--7cefd08fc5--p09/README.md) · 游戏 | 移动整叠棋子并预测哪些棋群会因失去与锚点的连接而消失。 | 待独立复验 | [打开](../../../cairn-drift--7cefd08fc5--p09/evidence/v3/desktop-variation.png) | [D](reviews/P09-referee_d.md) |
| P10 | [针幕片场](../../../dusk-pins--7cefd08fc5--p10/README.md) · 创作工具 | 压下或耙过针幕，用斜光和逐帧变化给同一组针制作短片。 | 待独立复验 | [打开](../../../dusk-pins--7cefd08fc5--p10/examples/the-last-window.mp4) | [E](reviews/P10-referee_e.md) |
| P11 | [梭线针样](../../../pillow-pricking--7cefd08fc5--p11/README.md) · 创作工具 | 编排四股线的交叉与扭转，从一张针位图追踪单线的去向。 | 待独立复验 | [打开](../../../pillow-pricking--7cefd08fc5--p11/evidence/v3/copper-lesson.pdf) | [E](reviews/P11-referee_e.md) |
| P12 | [四线谱案](../../../custos-desk--7cefd08fc5--p12/README.md) · 创作工具 | 将音节、音群和谱号排入四线谱，换行时给出下一行的起始音提示。 | 待独立复验 | [打开](../../../custos-desk--7cefd08fc5--p12/evidence/v3/browser/score.svg) | [E](reviews/P12-referee_e.md) |
| P13 | [续算剧场](../../../resumption-room--7cefd08fc5--p13/README.md) · 基础系统 | 在小型语言中恢复同一个续延多次，追踪深层代数效应处理器的执行。 | 待独立复验 | [打开](../../../resumption-room--7cefd08fc5--p13/evidence/v1-forward.txt) | [F](reviews/P13-referee_f.md) |
| P14 | [分区回收机](../../../zone-reclaimer--7cefd08fc5--p14/README.md) · 基础系统 | 在顺序写分区之间搬迁有效块，切换回收策略并验证逻辑数据是否完整。 | 待独立复验 | [打开](../../../zone-reclaimer--7cefd08fc5--p14/evidence/v3/replay.html) | [F](reviews/P14-referee_f.md) |
| P15 | [圆度见证](../../../annulus-witness--7cefd08fc5--p15/README.md) · 工程与科研 | 为有限圆心域内的最小区域圆度计算上下界，给出点集和可核对的误差证据。 | 待独立复验 | [打开](../../../annulus-witness--7cefd08fc5--p15/evidence/v3-checked.json) | [F](reviews/P15-referee_f.md) |
| P16 | [寄存器移时](../../../register-retimer--7cefd08fc5--p16/README.md) · 基础系统 | 沿同步电路移动寄存器，检查指定时钟周期是否可达并输出可核实见证。 | 待独立复验 | [打开](../../../register-retimer--7cefd08fc5--p16/evidence/v3/optimal.json) | [F](reviews/P16-referee_f.md) |

## 版本、来源与范围

共同登记从提交 [5575c47d](https://github.com/juglanshutao-sudo/codex-random/commit/5575c47d66cf4774b8aad6b4a7868ba11846cab4) 起占用第 1144 至 1159 号。立项时核对了 1183 条历史索引与在研登记。同事务前新到的四项登记分别为圆周间距检验、格点面积采样、偏币模式竞赛、相邻首位数分布。

本批主智能体负责登记、整合与保存。16 位负责人各自实现一个项目，评审由独立代理实际执行，同一时间最多七个主、子智能体。需求材料、四方向设计取舍、实测截图、实验原始输出及限制在各作品目录。

[22 个候选及避重理由](candidates.json) · [环境基线](environment.json) · [研发与验收约定](workflow.md) · [项目版本与可执行检查](tracking.json) · [独立评审报告](reviews/)

[整合验证与边界](validation.md)

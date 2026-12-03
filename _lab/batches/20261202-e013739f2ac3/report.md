# 自主研发实验室 · 20261202-e013739f2ac3

当前记录为已通过研发与独立复验的 16 个项目。共享登记位于 lab/coordination 的 registry/20261202-e013739f2ac3；项目源码及证据沿用各自固定目录。

[交互作品集](showcase.html) · [桌面与手机实测截图](showcase/README.md) · [全部参照与需求依据](reference-index.md)

[选题、同步登记与差异比较](charter.md) · [六个备选](alternates.md)

| 槽位 | 作品与源码 | 实际能力 | V3 终验实测 | 运行方法（在项目目录） | 展示与验证 |
| --- | --- | --- | --- | --- | --- |
| P01 · F | [迟报分流台](../../../lagged-dispatch--e013--p01/) | 按同一过期观测快照比较全局最短、二选最短和随机分派，共用服务样本与平局优先级 | 旧广播下全选同台率 62.51%，二选为 17.42% | `python3 -B run.py summarize evidence` | [演示](../../../lagged-dispatch--e013--p01/evidence/sensitivity.txt) · [审查](../../../lagged-dispatch--e013--p01/../_lab/batches/20261202-e013739f2ac3/reviews/P01/README.md) |
| P02 · F | [整簇换签](../../../intact-labels--e013--p02/) | 指定零效应下比较精确整簇枚举与按个体打乱处理的拒绝率 | 独立核对 31,500 个分派，以及两组固定结局的 0/70 与 8/70 | `OPENBLAS_NUM_THREADS=1 python3 -B verify.py` | [演示](../../../intact-labels--e013--p02/evidence/v3/conditional-counts.png) · [审查](../../../intact-labels--e013--p02/../_lab/batches/20261202-e013739f2ac3/reviews/P02/README.md) |
| P03 · F | [热步竞时](../../../heat-supersteps--e013--p03/) | 显式欧拉与阻尼切比雪夫超步在共享离散拉普拉斯上对照精确谱衰减 | 48 个获选方案经实空间复算，重放 1,008 次中间扰动 | `python3 -B study.py compare --n 128 --time .008 --tol .01 --field low` | [演示](../../../heat-supersteps--e013--p03/results/internal-gains.png) · [审查](../../../heat-supersteps--e013--p03/../_lab/batches/20261202-e013739f2ac3/reviews/P03/README.md) |
| P04 · F | [岔口长链](../../../branching-walk--e013--p04/) | 无立即回退的盲采与按自由邻居增长、连乘分支数的 Rosenbluth 估计比较方差 | 从 761,808 次试验复算 9,913,984 次查询，预算改为查询数后效率排序反转 | `python3 -B cost_audit.py evidence/v3` | [演示](../../../branching-walk--e013--p04/evidence/v3/cost-report.md) · [审查](../../../branching-walk--e013--p04/../_lab/batches/20261202-e013739f2ac3/reviews/P04/README.md) |
| P05 · C | [四边齿度检尺](../../../perf-four--e013--p05/) | 四边独立提取纸边、稳健拟合含漏齿的等距齿格并报告证据不足 | 双轴已知标尺复测 10.488 × 10.997 齿/20 mm，实票保留逐边图证 | `python3 -B gauge.py examples/ruler-coupon.png --reference examples/ruler-coupon.json --out stamp-result` | [演示](../../../perf-four--e013--p05/evidence/v3/adams/proof.png) · [审查](../../../perf-four--e013--p05/../_lab/batches/20261202-e013739f2ac3/reviews/P05/README.md) |
| P06 · C | [默认值账本](../../../arff-unfold--e013--p06/) | 解析属性词典与引用语义，分别统计零、名义首值与显式缺失 | 可从公开 Lenses 源档复核每一格，故意改写一格能定位到行列 | `python3 -B unfold.py examples/monitor.arff result` | [演示](../../../arff-unfold--e013--p06/demo/monitor/dictionary.json) · [审查](../../../arff-unfold--e013--p06/../_lab/batches/20261202-e013739f2ac3/reviews/P06/README.md) |
| P07 · C | [磷光检片](../../../phosphor-cue--e013--p07/) | 解释 CD+G 调色表、异或字块与滚屏控制，在目标时间重建索引画面 | 五个取帧时点一次解码 4,591 包，五图与分别导出逐字节相等 | `python3 -B phosphor.py batch examples/night-line.cdg --at 4.5 6.9 7.1 12.5 15.3 -o night-cues.zip` | [演示](../../../phosphor-cue--e013--p07/evidence/v3/contacts.png) · [审查](../../../phosphor-cue--e013--p07/../_lab/batches/20261202-e013739f2ac3/reviews/P07/README.md) |
| P08 · C | [单舞决赛记分台](../../../floor-majority--e013--p08/) | 按 Skating System 规则5至8逐阈累计多数，比较人数及名次和，再深入同分组 | 用 11 位裁判的真实原票复算六对选手，全部 13 个裁决步骤吻合 | `python3 -B skating.py examples/dme117-roster.csv examples/dme117-marks.csv` | [演示](../../../floor-majority--e013--p08/evidence/dme117-report.txt) · [审查](../../../floor-majority--e013--p08/../_lab/batches/20261202-e013739f2ac3/reviews/P08/README.md) |
| P09 · B | [云底折返](../../../cloudmark-rally--e013--p09/) | 有预测的移动热泡改变高度预算，按次序绕标记点，自主选取盘升和滑翔路线 | 96 张航图可完成，390px 试飞改变结局后原成绩仍保留 | `python3 -m http.server 41109` | [演示](../../../cloudmark-rally--e013--p09/index.html) · [审查](../../../cloudmark-rally--e013--p09/../_lab/batches/20261202-e013739f2ac3/reviews/P09/README.md) |
| P10 · D | [四孔练习簿](../../../pendant-phrasebook--e013--p10/) | 整曲移调约束、全半孔指法映射、节奏切分，提供遮去音名的练习稿和试听 | 一条旋律检出 12 个换指，第三小节三遍练习重建七件文件相同 | `python3 -B phrasebook.py practice demo/source.json class-drill --bar 3 --repeat 3 --tempo 72` | [演示](../../../pendant-phrasebook--e013--p10/practice-demo/focus.pdf) · [审查](../../../pendant-phrasebook--e013--p10/../_lab/batches/20261202-e013739f2ac3/reviews/P10/README.md) |
| P11 · A | [最后一枚零钱](../../../last-small-change--e013--p11/) | 有限终止事件钟控制触地声、空间定位与桌面余响，安排三幕间的静止与重现 | 47.8 秒正篇，7.10 秒落稳对照与 19.30 秒姊妹作均可直接播放 | `ffplay -nodisp -autoexit audio/last-small-change.flac` | [演示](../../../last-small-change--e013--p11/audio/last-small-change.flac) · [审查](../../../last-small-change--e013--p11/../_lab/batches/20261202-e013739f2ac3/reviews/P11/README.md) |
| P12 · A | [失物索引](../../../index-of-left-things--e013--p12/) | 互见条目分散可信度不同的证词，三个阅读路线汇合，纸面索引保留同一线索图 | 六页原册有 62 个 PDF 链接，纸签六段引文逐段回查，手机可无脚本跳读 | `python3 -m http.server 41112` | [演示](../../../index-of-left-things--e013--p12/index.html) · [审查](../../../index-of-left-things--e013--p12/../_lab/batches/20261202-e013739f2ac3/reviews/P12/README.md) |
| P13 · G | [合唱投影](../../../chorus-projection--e013--p13/) | 全局递归、发送和选择投影；未被通知的接收方合并外部选择，无法合并的主动分歧给出原因 | 有界搜索生成四步最短证人，1,555 个候选串独立穷举一致 | `python3 -B witness.py examples/handoff.chor Desk Courier 2` | [演示](../../../chorus-projection--e013--p13/evidence/v3-shortest.trace) · [审查](../../../chorus-projection--e013--p13/../_lab/batches/20261202-e013739f2ac3/reviews/P13/README.md) |
| P14 · G | [逆邮时钟](../../../straggler-post--e013--p14/) | 迟到事件在多个逻辑进程触发回滚和反消息，以包含在途消息的全局虚时安全提交 | 同一前缀下八次回滚执行的提交相同，四场景的投递数可对照 | `python3 -B simulate.py examples/settlement.json --schedule examples/queued.json --cancellation direct` | [演示](../../../straggler-post--e013--p14/evidence/v3-direct.txt) · [审查](../../../straggler-post--e013--p14/../_lab/batches/20261202-e013739f2ac3/reviews/P14/README.md) |
| P15 · G | [极大颜色](../../../last-colour--e013--p15/) | 递归吸引域求胜区，独立验证位置策略对抗任意对手路径 | 512 张小图复验 1,024 份证书、461 个反例环 | `python3 -B game.py solve examples/crossroads.json` | [演示](../../../last-colour--e013--p15/evidence/crossroads-check.json) · [审查](../../../last-colour--e013--p15/../_lab/batches/20261202-e013739f2ac3/reviews/P15/README.md) |
| P16 · G | [翻径森林](../../../turning-forest--e013--p16/) | link-cut tree 换根、连接和断边，双向聚合非交换仿射映射 | 独立核对断边重接前后的 675 条有向路径、2,595 个中间值 | `python3 -B forest.py < samples/trace.in` | [演示](../../../turning-forest--e013--p16/evidence/trace-v3.txt) · [审查](../../../turning-forest--e013--p16/../_lab/batches/20261202-e013739f2ac3/reviews/P16/README.md) |

## 复现和审查

下载本批次所在的仓库提交，在表中对应项目目录执行命令。各目录 README 列明依赖、参数、样本出处与边界。P09 和 P12 的本地 HTTP 端口分别为 41109 与 41112。

P01–P04 是探索实验。每项均有三名未参与实现的评审，分别核对方法与文献、实现、独立复现与反例。P05–P08 及 P10 留有可核实的用户工作流依据。P11 音乐经过真实 FFplay/SDL 软件回放与解码验算，本批没有人的听感研究。

批次使用 1 个主线程和至多 6 个同时活跃的子线程，16 个负责人按槽位分波执行。V0 活动和原始证据见各项目，最初的研究预案及结果在同一 V1 Git 提交首次保存，Git 无法单独证明两者先后，P04 的新增等工作量方案另有 V2 提交。

[逐槽源码版本、独立评审身份与证据](release.json) · [索引与交付一致性检查](check_delivery.py)

## 从哪里开始体验

- 想先玩一局，打开 P09《云底折返》009 号航图。用热泡盘升、绕过两个标记，落地后可从早先一拍试飞另一条路，并排看高度与航迹。浏览器保存原局成绩。
- 想看到研究设计怎样改变结论，读 P04《岔口长链》的两张效率表。14、24 步下，生长抽样在相同尝试次数下较稳定，按预期集合查询成本计量时排序反转。
- 想直接读或听，P12《失物索引》可从一件物品追到另一份证词，三张双件纸签适合带走。P11《最后一枚零钱》的三段落稳对照片只有 7.10 秒，方便对比从木桌、瓷面到钢板的余响。[落稳对照片](../../../last-small-change--e013--p11/audio/settle/mix.flac) · [对读纸签](../../../index-of-left-things--e013--p12/slips.pdf)

## 本批证据与边界

本批在 Linux 云环境完成。各负责人维护独立目录，主线程串行提交。V0 至 V3 的目标、差异、真实运行记录与已知限制保存在各项目 README 及其链接的实验文件中。四项探索研究各有三份独立终验，其余十二项均有独立终验，游戏另有一次视觉与操作交叉复验。全批共 25 个项目与评审人的配对，独立性按项目计算。

五项需求依据覆盖扫描邮票齿度、稀疏数据交接、卡拉 OK 图形轨检片、国标舞原票复算和陶笛课堂制谱。证据包括公开支持问题、实物图像、正式比赛的裁判原票、教师手册及既有工具对照。五项均未进行用户访谈。[逐项参照与需求证据](reference-index.md)

研究结果限于已记录的模型、参数和随机样本。P05 历史票图的物理标尺缺少独立实物溯源，P07 的硬件播放器、P10 的实体陶笛课堂、P11 的真人材料听辨和 P12 的实体试印均未验证。游戏实际操作覆盖桌面 Chromium 与窄屏触控模拟。实际辅助技术用户、其他浏览器与实体手机仍待体验。

[16 项常规入口的执行记录](entry-check.json) · [按类别与用途浏览](showcase.html) · [工作分支](https://github.com/juglanshutao-sudo/codex-random/tree/batch/20261202-e013739f2ac3) · [共同登记与远端回执](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-e013739f2ac3)

# 本批 16 项作品

先试玩 P09 的三叶结，或打开 P12 的 13 秒听辨稿。如果想复现实验，P04 可以用同一批标签与种子比较两种阅读器策略。

|槽位|作品与源码|体验与发现|完成状态|运行证据与独立评审|
|---|---|---|---|---|
| P01 | [LU Afterimage · 混合精度回代实验](../../../lu-afterimage--7c41--p01/) · F | 复用同一份单精度 LU 分解作迭代修正。120 个算例中，主组 48/48 达标；条件数 10¹⁰ 组 0/24 达标。 | 已合入 main | [成品或数据](../../../lu-afterimage--7c41--p01/evidence/default/summary.json) · [审查](../../../lu-afterimage--7c41--p01/reviews/README.md) |
| P02 | [导数刻尺 · Skew Stencil](../../../skew-stencil--7c41--p02/) · F | 在偏斜测点区分几何截断、样本舍入与实际运算误差；903 个可计算案例配有最坏扰动见证。 | 已合入 main | [成品或数据](../../../skew-stencil--7c41--p02/evidence/noise-witness.csv) · [审查](../../../skew-stencil--7c41--p02/reviews/README.md) |
| P03 | [Miller Anchor · 球贝塞尔双锚实验](../../../miller-anchor--7c41--p03/) · F | 球贝塞尔双锚倒推覆盖锚点近零的情形，并用尾端深度扫描标出预算不足。 | 已合入 main | [成品或数据](../../../miller-anchor--7c41--p03/evidence/depth-75.json) · [审查](../../../miller-anchor--7c41--p03/reviews/README.md) |
| P04 | [盘点时隙 · Slot Census](../../../slot-census--7c41--p04/) · F | 用相同的标签随机位配对比较时隙盘点。128 个标签的主组，平均用时由 726.25 降至 399.33 个时隙。 | 已合入 main | [成品或数据](../../../slot-census--7c41--p04/evidence/sensitivity.json) · [审查](../../../slot-census--7c41--p04/reviews/README.md) |
| P05 | [Volume Crate · 分卷移交](../../../volume-crate--7c41--p05/) · C | 把不可拆文件装入离线介质，逐卷核验并复原。3,003 组小例对照独立求解，4 组节省一卷。 | 已合入 main | [成品或数据](../../../volume-crate--7c41--p05/evidence/v3-packing.txt) · [审查](../../../volume-crate--7c41--p05/reviews/README.md) |
| P06 | [Album Balance](../../../album-balance--7c41--p06/) · C | 整张专辑用同一个增益保留曲间响度关系。跨轨接缝与末端脉冲均进入峰值约束。 | 已合入 main | [成品或数据](../../../album-balance--7c41--p06/evidence/join-test.json) · [审查](../../../album-balance--7c41--p06/reviews/README.md) |
| P07 | [Course Crate · SCORM 课程发布前检查](../../../course-crate--7c41--p07/) · C | 从 SCORM 活动沿资源依赖找缺件，列出受影响的活动及最短引用路径。 | 已合入 main | [成品或数据](../../../course-crate--7c41--p07/evidence/blocked-activities.txt) · [审查](../../../course-crate--7c41--p07/reviews/README.md) |
| P08 | [Stage Ruler · 显微刻尺量测](../../../stage-ruler--7c41--p08/) · C | 由两轴刻线标定真实长度，将刻线拟合散布与共用标尺的不确定度区分开来。 | 已合入 main | [成品或数据](../../../stage-ruler--7c41--p08/evidence/v3-measurements.csv) · [审查](../../../stage-ruler--7c41--p08/reviews/README.md) |
| P09 | [Fox Thread · 三色缆结](../../../fox-thread--7c41--p09/) · B | 给绳结的整段弧染色，逐交叉推断唯一解。四个关卡可在浏览器游玩或印成 A4 题册。 | 已合入 main | [成品或数据](../../../fox-thread--7c41--p09/evidence/plates.pdf) · [审查](../../../fox-thread--7c41--p09/reviews/README.md) |
| P10 | [Wax Ova · 蜡层星卵](../../../wax-ova--7c41--p10/) · D | 在蛋壳和平展图绘制目标纹样，倒推四道留蜡工序，再逐格正演验色并打印套准样。 | 已合入 main | [成品或数据](../../../wax-ova--7c41--p10/evidence/solar-proof.svg) · [审查](../../../wax-ova--7c41--p10/reviews/README.md) |
| P11 | [听号房 · Selector Chimes](../../../selector-chimes--7c41--p11/) · A | 改变号码和干线占用，听触点、选择器和听筒三声部。导出声部重混与母带最大相差 1 LSB。 | 已合入 main | [成品或数据](../../../selector-chimes--7c41--p11/editions/407-night-call.wav) · [审查](../../../selector-chimes--7c41--p11/reviews/README.md) |
| P12 | [雨落器皿 · Rain Vessels](../../../rain-vessels--7c41--p12/) · A | 223 次雨滴事件组成 32 秒立体声作品。可分听器壁、气泡和飞溅，并从液位谱追溯音色变化。 | 已合入 main | [成品或数据](../../../rain-vessels--7c41--p12/study/close-listening.wav) · [审查](../../../rain-vessels--7c41--p12/reviews/README.md) |
| P13 | [Dot Orchard · 观察删除集合实验台](../../../dot-orchard--7c41--p13/) · G | 重放离线副本的并发增删，并用陈旧消息检验删除是否会被意外撤销。 | 已合入 main | [成品或数据](../../../dot-orchard--7c41--p13/evidence/demo.txt) · [审查](../../../dot-orchard--7c41--p13/reviews/README.md) |
| P14 | [State Lens · 两张状态表会给出同样的响应吗？](../../../state-lens--7c41--p14/) · G | 寻找能区分两台 Mealy 机的最短输入词，或导出最小商机。二态模型经 65,536 组穷举对照。 | 已合入 main | [成品或数据](../../../state-lens--7c41--p14/evidence/divergence.json) · [审查](../../../state-lens--7c41--p14/reviews/README.md) |
| P15 | [Pocket Linker · 口袋静态链接器](../../../pocket-linker--7c41--p15/) · G | 将多个对象的强弱符号和重定位写入同一镜像，根据具体地址反查来源与修补字节。 | 已合入 main | [成品或数据](../../../pocket-linker--7c41--p15/evidence/map.json) · [审查](../../../pocket-linker--7c41--p15/reviews/README.md) |
| P16 | [Decimal Witness · 十进制逐笔复演](../../../decimal-witness--7c41--p16/) · G | 逐笔查看十进制舍入、标志和陷阱，保存收据并复演，比较两种上下文何时产生分歧。 | 已合入 main | [成品或数据](../../../decimal-witness--7c41--p16/evidence/comparison.json) · [审查](../../../decimal-witness--7c41--p16/reviews/README.md) |

类别采用说明书的分类。A 为声音与交互作品，B 为游戏，C 为实用软件，D 为创作工具，F 为工程科研，G 为基础系统。

## 验收口径

研发达标 16 项。P01–P04 为四个可反驳、可复现且分别由三名非作者审查的探索项目。P05–P08 为四个有可查工作流依据的实用工具，需求来源与推断分别保存在项目 README 和批次调研目录。其余八项按艺术、游戏、创作或系统语义验收。

16 名项目负责人对应 P01–P16。四项研究各有三份初审，其余每项各有一份初审，共 24 项独立初审职责；修订后的复验另计。恢复时使用接续开发助手完成已有工作树上的修改。分波使用实际可用席位，首次开发波为 6 名负责人，恢复阶段由 4 名接续助手、1 名自动机专项助手及 1 名独立发布审计者分工。接续助手仅交叉复验他人实现。

评审版本在各项目 project.json 的 validated_commit。浏览器作品使用实际 Chromium 操作与桌面、小屏截图。声音作品有实际渲染、解码或数字播放证据。RFID 结果限于模拟条件，显微量测使用标尺数据和数值对照。试听环节未进行真人盲听，蜡染作品未进行实体套染。

[统一目录](https://github.com/juglanshutao-sudo/codex-random/blob/b44921293d2092cd17a821169cd7242ccb57a758/_lab/catalog/README.md) · [批次起点与共同登记](README.md) · [独立终验抽查](release-audit.md) · [整批验收运行结果](acceptance.json) · [整批验证程序](verify.py)

## 远端保存回执

16 个项目的源码、成品和评审资料均已合入默认分支。逐项从远端核对目录树与发布分支一致，读取项目元数据、说明与评审，并确认演示文件存在。整合时从最新主分支重建公共索引，当时共收录 618 个项目。[源码及评审汇总提交](https://github.com/juglanshutao-sudo/codex-random/commit/efc17715d5e4b790ccdffdb802144308434937c3) · [整批复验版本](https://github.com/juglanshutao-sudo/codex-random/commit/19214c26a2d3ea084ead5e14226ee00a469fca88) · [默认分支合入提交](https://github.com/juglanshutao-sudo/codex-random/commit/b44921293d2092cd17a821169cd7242ccb57a758)

共同登记第 834–849 号均已回读，16 项状态为 `delivered`，每项均指向上述合入提交。验收环境为 Linux x86_64、Python 3.12.14，42 条整批验收命令全部通过。各项目的运行条件、技术边界和复验命令均可从上表进入。[最终共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/dd2a2ba0d466ad4d14d48810696bfc7d27011768/registry/20261201-7c41e938) · [逐条命令及退出状态](acceptance.json)

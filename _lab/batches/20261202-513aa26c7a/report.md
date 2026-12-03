# 20261202-513aa26c7a · 16 项作品与复现入口

16 名负责人分波完成 16 项作品，四项探索、四项以实际工作流程为立项依据的实用软件，另有一款纸牌游戏、三项创作工具和四项基础系统。需求配额计入 P05–P08 及 P10–P12 共七项，各有可查的使用场景、来源与可观察的改善。所有项目都可在本地运行。每行的项目名通向使用说明，样例与评审直接指向本项目。

先体验 [潮汐邮栈的纸牌](../../../projects/tidal-post-stacks--513aa26c7a--p09/examples/cards.svg) 和[三张到站单](../../../projects/tidal-post-stacks--513aa26c7a--p09/examples/journal.svg)。音乐作品可直接[听两版合奏](../../../projects/aggregate-duet--513aa26c7a--p10/examples/ab-study/duet-ab.wav)。数值实验可以从[两次舍入的 28 个回归夹具](../../../projects/midpoint-relay--513aa26c7a--p03/examples/binary32-to-binary16.jsonl)开始。

|项目|作品与实际验证|样例|独立复验|
|---|---|---|---|
|[P01 年龄尾数的两种来历](../../../projects/cohort-echo--513aa26c7a--p01/README.md) · F|792 个合成病例中，396 个有单一真值。算法对其中 227 个给出判读，错判 3 个，都发生在五年间隔。|[打开](../../../projects/cohort-echo--513aa26c7a--p01/evidence/v3/grid/rates.csv)|[问题](../../../projects/cohort-echo--513aa26c7a--p01/reviews/literature-final.md) · [方法](../../../projects/cohort-echo--513aa26c7a--p01/reviews/method-final.md) · [复现](../../../projects/cohort-echo--513aa26c7a--p01/reviews/repro-final.md)|
|[P02 分箱消失的误差](../../../projects/bin-cancellation--513aa26c7a--p02/README.md) · F|把可靠性分箱中的正负误差抵消拆开核算。新分箱使示例的 99/1 改为 49/51，Brier 保持 1/8。|[打开](../../../projects/bin-cancellation--513aa26c7a--p02/evidence/v2/one.png)|[问题](../../../projects/bin-cancellation--513aa26c7a--p02/reviews/literature-final.md) · [方法](../../../projects/bin-cancellation--513aa26c7a--p02/reviews/method-final.md) · [复现](../../../projects/bin-cancellation--513aa26c7a--p02/reviews/repro-final.md)|
|[P03 两次舍入之间](../../../projects/midpoint-relay--513aa26c7a--p03/README.md) · G|无需逐点穷举即可查询 256 位格点。1,524 个解析分歧区间和穷举吻合，另有 28 组 IEEE 位串。|[打开](../../../projects/midpoint-relay--513aa26c7a--p03/examples/binary32-to-binary16.jsonl)|[问题](../../../projects/midpoint-relay--513aa26c7a--p03/reviews/literature-final.md) · [方法](../../../projects/midpoint-relay--513aa26c7a--p03/reviews/method-final.md) · [复现](../../../projects/midpoint-relay--513aa26c7a--p03/reviews/repro-final.md)|
|[P04 检偏角度台](../../../projects/analyzer-aperture--513aa26c7a--p04/README.md) · F|四角偏振反演分别报告模型失配和方向不确定度。40σ 残差样例的 χ² 为 1600，自由度为 1。|[打开](../../../projects/analyzer-aperture--513aa26c7a--p04/evidence/v3_cases.json)|[问题](../../../projects/analyzer-aperture--513aa26c7a--p04/reviews/literature-final.md) · [方法](../../../projects/analyzer-aperture--513aa26c7a--p04/reviews/method-final.md) · [复现](../../../projects/analyzer-aperture--513aa26c7a--p04/reviews/repro-final.md)|
|[P05 引文归址](../../../projects/source-citation-witness--513aa26c7a--p05/README.md) · C|对照源码归档、文件与行范围，能从 33,816,593 字节文件流式提取指定行，并给出无效限定符的独立诊断。|[打开](../../../projects/source-citation-witness--513aa26c7a--p05/example/receipt.json)|[终审](../../../projects/source-citation-witness--513aa26c7a--p05/reviews/independent-final.md)|
|[P06 源卷抽条簿](../../../projects/source-reel-pulls--513aa26c7a--p06/README.md) · C|冻结帧与单轨重叠有逐事件诊断。仅用三段抽条与回剪表重建五镜头的 42 帧，逐帧一致。|[打开](../../../projects/source-reel-pulls--513aa26c7a--p06/evidence/v3-replay.txt)|[终审](../../../projects/source-reel-pulls--513aa26c7a--p06/reviews/independent-final.md)|
|[P07 同引辨名室](../../../projects/author-year-lens--513aa26c7a--p07/README.md) · C|对同一组引文分阶段切换消歧规则，比较书目修改前后真正改变的标签。三篇同年作品构成的反例保留了 V4 误报与 V5 的 citeproc 渲染对照。|[打开](../../../projects/author-year-lens--513aa26c7a--p07/evidence/v3/particle-impact.json)|[终审](../../../projects/author-year-lens--513aa26c7a--p07/reviews/independent-v5-final.md)|
|[P08 侧车溯源簿](../../../projects/bids-sidecar-impact--513aa26c7a--p08/README.md) · C|保持 JSON 内容相同，仅移动侧车即可让默认采集的 TR 从 1 秒变为 3 秒。四组前后结果与 PyBIDS 交叉核对。|[打开](../../../projects/bids-sidecar-impact--513aa26c7a--p08/evidence/v3/pybids-move.txt)|[终审](../../../projects/bids-sidecar-impact--513aa26c7a--p08/reviews/independent-final.md)|
|[P09 潮汐邮栈](../../../projects/tidal-post-stacks--513aa26c7a--p09/README.md) · B|可打印、可重玩的封栈纸牌。导入纸面动作后能回到首次失去胜线前的状态，十牌案例第九步出现分叉。|[打开](../../../projects/tidal-post-stacks--513aa26c7a--p09/examples/cards.svg)|[终审](../../../projects/tidal-post-stacks--513aa26c7a--p09/reviews/independent-final.md)|
|[P10 十二音双签](../../../projects/aggregate-duet--513aa26c7a--p10/README.md) · D|独听低声部或比较两版合奏。样例标出 12 个低声部音高变化和 6 个上声部节奏变化。|[打开](../../../projects/aggregate-duet--513aa26c7a--p10/examples/ab-study/duet-ab.wav)|[终审](../../../projects/aggregate-duet--513aa26c7a--p10/reviews/independent-final.md)|
|[P11 引文经纬](../../../projects/quote-weft--513aa26c7a--p11/README.md) · D|六槽题面可在候选答案间比较、选版和重开。两套长题的 54 个字母逐格回填，末排与页脚保留填写空间。|[打开](../../../projects/quote-weft--513aa26c7a--p11/editions/workshop-choice-2/worksheet.svg)|[终审](../../../projects/quote-weft--513aa26c7a--p11/reviews/independent-final.md)|
|[P12 纸窗深处](../../../projects/aperture-stage--513aa26c7a--p12/README.md) · D|按纸片和层距绘制折边及安全开度。15 mm 宽、60 mm 跨距的示例可算出首次接触位置 58.095 mm。|[打开](../../../projects/aperture-stage--513aa26c7a--p12/evidence/v3/limited.png)|[终审](../../../projects/aperture-stage--513aa26c7a--p12/reviews/independent-final.md)|
|[P13 续帧 · 一次性效应处理器](../../../projects/resume-frame--513aa26c7a--p13/README.md) · G|跟踪捕获、转发、恢复和返回。相同主体搭配两种策略分别返回 16 和 422，可从归档定位未返回的恢复调用。|[打开](../../../projects/resume-frame--513aa26c7a--p13/evidence/v3/import-abort.txt)|[终审](../../../projects/resume-frame--513aa26c7a--p13/reviews/independent-final.md)|
|[P14 控制笼细分台](../../../projects/quad-stencil--513aa26c7a--p14/README.md) · G|折痕持续 0、1、2 级时，立方体同一点高度分别为 0.509259、0.777778、1；全部 98 点可用原权重重放。|[打开](../../../projects/quad-stencil--513aa26c7a--p14/evidence/v3-crease.png)|[终审](../../../projects/quad-stencil--513aa26c7a--p14/reviews/independent-final.md)|
|[P15 逐列会合 · 多表联接执行器](../../../projects/prefix-loom-join--513aa26c7a--p15/README.md) · G|逐列求交并解释键跳转。四表实例的最优左深计划累计 30 行，贪心为 32 行，全部 24 种表序逐步与 SQLite 核对。|[打开](../../../projects/prefix-loom-join--513aa26c7a--p15/evidence/v3-trap-plan.json)|[终审](../../../projects/prefix-loom-join--513aa26c7a--p15/reviews/independent-final.md)|
|[P16 分支应答 · 强互模拟检查器](../../../projects/branch-reply--513aa26c7a--p16/README.md) · G|可将失败策略导出为跨版本复用的区分公式。部分补边通过旧性质后，完整比较仍能定位另一个缺失应答。|[打开](../../../projects/branch-reply--513aa26c7a--p16/examples/protocol/send-property.json)|[终审](../../../projects/branch-reply--513aa26c7a--p16/reviews/independent-final.md)|

## 运行和核验

在各项目目录按 README 的示例运行。批次脚本从各项目 project.json 读取检查命令。完整检查在 Linux/POSIX、Python 3.12 上运行，须安装 NumPy、Pandoc（含 citeproc）及 Git 2.29+。实际渲染使用的 FFmpeg、Inkscape 与参考工具版本见各项目 README。历史 SHA256 清单须在 project.json 对应的阶段提交中核验。

```sh
python3 -B _lab/batches/20261202-513aa26c7a/check_release.py --jobs 4 --log /tmp/513aa26c7a-checks.json
```

[统一分类索引](../../catalog/README.md) · [机器索引](../../catalog/projects.json) · [本批重跑记录](release-checks.json) · [交付审计](release-audit.md)

## 组织与保存依据

主智能体 /root 负责本批登记、整合与提交。项目负责人为 /root/p01 至 /root/p16，并发上限为主智能体加六个子任务。/root/history、/root/registry、/root/design、/root/systems 参与候选与参照研究。四项探索各由 lit、method、repro 三名独立评审负责问题与文献、方法与实现、复现与反例；practical、creativeqa、systemqa 分别独立审查四个实用、四个纸面/声音和四个系统项目。releaseaudit 检查独立交付条件。首轮 24 份独立报告，修正与复验按项目保存，P07 在 V4、V5 继续修正多作者碰撞，历次未通过的报告均已保留。各项目 project.json 列出精确源码提交，评审报告列出实际被审提交与证据。

[启动与登记基线](preflight.md) · [逐项设计与参照](briefs/) · [六个备选](alternatives.json) · [运行中断与接续](recovery.md) · [规范登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-513aa26c7a)

## 验证边界

研究结论受各自的数据和模型范围限制。人口与预报使用合成数据，舍入实验限定于正正规数的指定区间，检偏研究使用理想观测和噪声模型。EDL 和 BIDS 工作流使用构造的可复现夹具。纸样已渲染检查，实物裁切、胶接及真人试玩仍待验证。音频已实际渲染、解码和测量，实际听音设备及课堂听感仍待验证。各项目的输入规模、支持格式及未覆盖条件详见独立报告。

P07 的标准库离线引擎标注为未经 citeproc 核对，旧版无引擎字段的归档可原样重开，显示时没有醒目的旧来源提示。

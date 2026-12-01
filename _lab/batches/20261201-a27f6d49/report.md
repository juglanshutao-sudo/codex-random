# 研发批次 20261201-a27f6d49

本次整合收录 11 个通过独立评审的项目。研究配额 3/4；这里的需求配额仅使用工作流来源明确、已通过审查的 P05—P08，计 4/4。远端回执另行核对，见批次最终交付说明。

初次体验可以从 P09 推过第一扇单向闸门，从 P10 阅读《末班饭》并为一处回声改词，或在 P03 重放已知真值上的插值越界。

| 项目 | 类别 | 体验或观察 | 启动、证据与状态 |
|---|---|---|---|
| P01 replay-budget | F | 按已知微步成本分段并嵌套重放，与固定间隔及小规模最短路径比较 | 在研或待整合，见研发分支 |
| [P02 段长、合并轮数与写入量](../../../run-formation--a27f--p02/) | F | 360 次文件排序。1056 条输入、四路归并时，游程虽减少，8 个种子均多写了 32—384 字节。 | 独立复核通过 · <code>python study.py</code> · [演示](../../../run-formation--a27f--p02/evidence/thresholds.png) · [评审](../../../run-formation--a27f--p02/docs/review-question.md) |
| [P03 阈间 · Monotone Bench](../../../monotone-bench--a27f--p03/) | F | 441 组共 1323 条测量。自然样条在 244 组越界；四次真值给出误差排名逆转的实例。 | 独立复核通过 · <code>python bench.py run --out results</code> · [演示](../../../monotone-bench--a27f--p03/evidence/registered/study.png) · [评审](../../../monotone-bench--a27f--p03/docs/review-question.md) |
| [P04 Spill Order · 表达式寄存器实验台](../../../spill-order--a27f--p04/) | G | 两寄存器的 100 棵树累计由 1406 次访存降为 864 次；改变子树朝向，收益可归零。 | 独立复核通过 · <code>python spill.py trace</code> · [演示](../../../spill-order--a27f--p04/evidence/demo.txt) · [评审](../../../spill-order--a27f--p04/docs/review-method.md) |
| [P05 Hex Strata · 固件档案地址核对](../../../hex-strata--a27f--p05/) | C | 从两份 HEX 对同一地址的不同字节追溯到来源行，重开归档；GNU objcopy 五组输入共 36776 字节完全一致。 | 独立复核通过 · <code>python demo.py</code> · [演示](../../../hex-strata--a27f--p05/evidence/v1-demo.txt) · [评审](../../../hex-strata--a27f--p05/docs/review.md) |
| [P06 ILBM Plate · 位平面复原台](../../../ilbm-plate--a27f--p06/) | C | 对颜色完全相同的两个像素追回不同原索引；四份图像共 67794 像素与独立解码结果比较。 | 独立复核通过 · <code>python plate.py examples/headland-brush.ilbm my-export</code> · [演示](../../../ilbm-plate--a27f--p06/evidence/headland-proof.png) · [评审](../../../ilbm-plate--a27f--p06/docs/review.md) |
| [P07 Tempo Inverse · 给 MIDI 时间线定位](../../../tempo-inverse--a27f--p07/) | C | 精确在 MIDI tick 与播放时间之间往返；同一分歧样本的 tick 960 对应 1.10—1.25 秒。 | 独立复核通过 · <code>python tempo_cli.py examples/cue.mid --tick 480</code> · [演示](../../../tempo-inverse--a27f--p07/evidence/bounds.txt) · [评审](../../../tempo-inverse--a27f--p07/docs/review.md) |
| [P08 DXF Arcbook · 多段线圆弧账本](../../../dxf-arcbook--a27f--p08/) | C | 160 个斜面扇区与 CAD 几何对照，闭合面积最大相对误差 2.91e−14，支持有向优弧与零段。 | 独立复核通过 · <code>python arcbook.py examples/workshop.dxf</code> · [演示](../../../dxf-arcbook--a27f--p08/evidence/workshop.png) · [评审](../../../dxf-arcbook--a27f--p08/docs/review.md) |
| [P09 码头换班 · Dockshift](../../../dockshift--a27f--p09/) | B | 叉车运送不同货类，闸门一经腾空便关闭。8 关实玩及持久化复开；末关 53 步、16 次推动。 | 独立复核通过 · <code>打开 index.html</code> · [演示](../../../dockshift--a27f--p09/examples/two-bills.webm) · [评审](../../../dockshift--a27f--p09/docs/review-play.md) |
| [P10 Refrain Press · 回声排印所](../../../refrain-press--a27f--p10/) | D | 修改整行与局部回声，校对时保留来源。中英文三首原创诗稿，中文版 A4 输出一页十六行。 | 独立复核通过 · <code>python press.py read examples/supper.json</code> · [演示](../../../refrain-press--a27f--p10/examples/supper.pdf) · [评审](../../../refrain-press--a27f--p10/docs/review.md) |
| [P11 Decay Room · 宽带脉冲响应衰减分析](../../../decay-room--a27f--p11/) | F | 以 EDT/T20/T30 三个窗口测混响，噪声或截断时给出拒绝理由；双声道实测录音与独立回归比较。 | 独立复核通过 · <code>python decay.py examples/noisy.wav</code> · [演示](../../../decay-room--a27f--p11/evidence/noisy.png) · [评审](../../../decay-room--a27f--p11/docs/review.md) |
| [P12 Stack Scope · 尺寸链公差研究台](../../../stack-scope--a27f--p12/) | F | 有理数计算尺寸链极限并给出取值见证，区分单向公差和随机合格率。 | 独立复核通过 · <code>python stackscope.py examples/carriage.json</code> · [演示](../../../stack-scope--a27f--p12/evidence/v3-study.txt) · [评审](../../../stack-scope--a27f--p12/docs/review.md) |
| P13 blade-ledger | G | 基向量交换计数和度规处理几何积、外积与反转，并用独立矩阵作用检验 | 在研或待整合，见研发分支 |
| P14 last-post | B | 时刻表、旅行耗时和递送时间窗共同改变作者写作的故事结局 | 在研或待整合，见研发分支 |
| P15 thin-witness | C | 并行子迭代细化、连通分量与孔洞跟踪、重读位图 | 在研或待整合，见研发分支 |
| P16 life-orbit | G | 无界稀疏Life演化、平移规范形与首次重复认证 | 在研或待整合，见研发分支 |

## 组织和证据

16 个稳定项目号由本批分波交给各自独立负责人（/root/p01 至 /root/p16）。宿主上限为主智能体加 6 名子智能体。项目维护者、独立评审身份、实测版本及演示见各项目 project.json 与 docs。P01—P04 分别由三名独立评审实际承担文献、方法与反例复现。普通项目由与实现无关的评审执行，交互项目另有截图盲审。评审中的读者为 AI 代理。

[启动环境与机制清单](startup.md) · [历史索引](../../history/36bfbe02.json) · [12 项选题与六个备选的来源](candidates.json) · [登记回执](coordination-receipt.json) · [登记恢复经过](coordination-check.md) · [研发分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-a27f6d49) · [全仓索引](../../catalog/README.md)

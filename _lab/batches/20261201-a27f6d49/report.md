# 自主研发实验室 · 批次 20261201-a27f6d49

16/16 个项目已完成 V0–V3、独立评审及干净副本复验。探索研发配额由 P01–P04 达成（4/4），需求配额由 P05–P08 的四项实际工作流达成（4/4）。四项工作流分别是固件映像合并、旧图像索引提取、MIDI 时间换算和 CAD 圆弧审核。

**建议先体验**　[《末班邮路》](../../../last-post--a27f--p14/)适合从一次转车选择进入故事。[Dockshift](../../../dockshift--a27f--p09/)可以先看一段推箱回放，再亲自尝试第一道闸门。[插值实验](../../../monotone-bench--a27f--p03/)提供已知真值与原始数据，可复算图上的一次越界。

下表的项目名进入源码与 README。运行命令在相应项目目录中执行。

| 项目 | 类别 | 核心机制 | 体验与实测证据 | 完成状态及入口 |
|---|---|---|---|---|
| [P01 回算预算 · Replay Budget](../../../replay-budget--a27f--p01/) | 工程与科研 | 按已知微步成本分段并嵌套重放，与固定间隔及小规模最短路径比较 | 两槽突发实验中，按步成本选检查点比等距布局少重放 40.74%（36 个预注册样本的中位数）。预测位置错开半条链后，36 例中有 31 例反而花费更多。 | 独立复核通过 · <code>python replay.py</code> · [演示](../../../replay-budget--a27f--p01/evidence/forecast.png) · [评审1](../../../replay-budget--a27f--p01/docs/review-reproduce.md) [评审2](../../../replay-budget--a27f--p01/docs/review-method.md) [评审3](../../../replay-budget--a27f--p01/docs/review-question.md) |
| [P02 段长、合并轮数与写入量](../../../run-formation--a27f--p02/) | 工程与科研 | 相同记录槽数下冻结替换选择与固定长度切块，观察跨越归并层数阈值 | 360 次文件排序。在 1,056 条输入、四路归并时，替换选择虽生成更少游程，8 个种子却都多写了 32—384 字节。 | 独立复核通过 · <code>python study.py</code> · [演示](../../../run-formation--a27f--p02/evidence/thresholds.png) · [评审1](../../../run-formation--a27f--p02/docs/review-question.md) [评审2](../../../run-formation--a27f--p02/docs/review-method.md) [评审3](../../../run-formation--a27f--p02/docs/review-reproduce.md) |
| [P03 阈间 · Monotone Bench](../../../monotone-bench--a27f--p03/) | 工程与科研 | 三种插值在抖动网格的区间极值、倒退与积分误差 | 441 组共 1,323 条测量。自然样条在 244 组越过局部端点范围。已知四次真值还给出了误差排名反转的例子。 | 独立复核通过 · <code>python bench.py run --out results</code> · [演示](../../../monotone-bench--a27f--p03/evidence/registered/study.png) · [评审1](../../../monotone-bench--a27f--p03/docs/review-question.md) [评审2](../../../monotone-bench--a27f--p03/docs/review-method.md) [评审3](../../../monotone-bench--a27f--p03/docs/review-reproduce.md) |
| [P04 Spill Order · 表达式寄存器实验台](../../../spill-order--a27f--p04/) | 基础系统 | Ershov数指导子树顺序，固定策略的最小溢出规划与语义VM复核 | 两寄存器的 100 棵树，交换求值顺序让总访存数由 1,406 降为 864。改变子树原始朝向，收益可归零。 | 独立复核通过 · <code>python spill.py trace</code> · [演示](../../../spill-order--a27f--p04/evidence/demo.txt) · [评审1](../../../spill-order--a27f--p04/docs/review-method.md) [评审2](../../../spill-order--a27f--p04/docs/review-question.md) [评审3](../../../spill-order--a27f--p04/docs/review-reproduce.md) |
| [P05 Hex Strata · 固件档案地址核对](../../../hex-strata--a27f--p05/) | 实用独立软件 | 处理段基址或线性基址及记录和校验，合并重叠地址并归因 | 循地址找回两份 Intel HEX 的冲突来源行。五组输入、36,776 字节与 GNU objcopy 输出一致。 | 独立复核通过 · <code>python demo.py</code> · [演示](../../../hex-strata--a27f--p05/evidence/v1-demo.txt) · [评审](../../../hex-strata--a27f--p05/docs/review.md) |
| [P06 ILBM Plate · 位平面复原台](../../../ilbm-plate--a27f--p06/) | 实用独立软件 | 读IFF块、平面行交错、ByteRun1与透明模式，输出调色图和位平面账 | 从视觉上同色的像素还原不同调色板索引。四份图像的 67,794 个像素经独立解码对照。 | 独立复核通过 · <code>python plate.py examples/headland-brush.ilbm my-export</code> · [演示](../../../ilbm-plate--a27f--p06/evidence/headland-proof.png) · [评审](../../../ilbm-plate--a27f--p06/docs/review.md) |
| [P07 Tempo Inverse · 给 MIDI 时间线定位](../../../tempo-inverse--a27f--p07/) | 实用独立软件 | 合并速度事件并使用有理数双向映射，报告量化残差和同刻冲突 | 以有理数往返 MIDI tick 和播放时间。同刻速度冲突的示例在 tick 960 给出 1.10—1.25 秒。 | 独立复核通过 · <code>python tempo_cli.py examples/cue.mid --tick 480</code> · [演示](../../../tempo-inverse--a27f--p07/evidence/bounds.txt) · [评审](../../../tempo-inverse--a27f--p07/docs/review.md) |
| [P08 DXF Arcbook · 多段线圆弧账本](../../../dxf-arcbook--a27f--p08/) | 实用独立软件 | 读取LWPOLYLINE弓高系数，逐段推导圆心、扫角和带弓形的有向面积 | 重建斜面圆弧并计算有向面积。160 个扇区对照 CAD 几何，面积最大相对误差 2.91×10⁻¹⁴。 | 独立复核通过 · <code>python arcbook.py examples/workshop.dxf</code> · [演示](../../../dxf-arcbook--a27f--p08/evidence/workshop.png) · [评审](../../../dxf-arcbook--a27f--p08/docs/review.md) |
| [P09 码头换班 · Dockshift](../../../dockshift--a27f--p09/) | 完整游戏 | 箱子推动后触发一次性落闸，匹配带型泊位目标，回放完整路线 | 一旦叉车腾空闸口，回程便会改变。8 关有实玩记录，末关 53 步、16 次推动。 | 独立复核通过 · <code>打开 index.html</code> · [演示](../../../dockshift--a27f--p09/examples/two-bills.webm) · [评审1](../../../dockshift--a27f--p09/docs/review-play.md) [评审2](../../../dockshift--a27f--p09/docs/review-visual.md) |
| [P10 Refrain Press · 回声排印所](../../../refrain-press--a27f--p10/) | 创作工具 | 诗节间行身份传递、闭环与有意变奏的出处 | 把整行改词与局部变奏区分开，追溯跨节复用。附三首原创诗，可读《末班饭》的单页十六行排印稿。 | 独立复核通过 · <code>python press.py read examples/supper.json</code> · [演示](../../../refrain-press--a27f--p10/examples/supper.pdf) · [评审1](../../../refrain-press--a27f--p10/docs/review.md) [评审2](../../../refrain-press--a27f--p10/docs/reader-two.md) |
| [P11 Decay Room · 宽带脉冲响应衰减分析](../../../decay-room--a27f--p11/) | 工程与科研 | 向后积分逐频或全带声能并按EDT、T20、T30区间拟合，报告噪底与拟合限制 | 从 WAV 衰减曲线拟合 EDT、T20、T30。用约克实录楼梯间的双声道响应和独立回归核对，保留噪声与截断时的拒绝原因。 | 独立复核通过 · <code>python decay.py examples/noisy.wav</code> · [演示](../../../decay-room--a27f--p11/evidence/noisy.png) · [评审](../../../decay-room--a27f--p11/docs/review.md) |
| [P12 Stack Scope · 尺寸链公差研究台](../../../stack-scope--a27f--p12/) | 工程与科研 | 带符号尺寸链、确定性极值见证与独立分布采样 | 用极值见证和分布分开回答“能否装配”和“有多大概率合格”。示例精确合格率为 41,417/48,000，收紧不同尺寸得到不同改善幅度。 | 独立复核通过 · <code>python stackscope.py examples/carriage.json</code> · [演示](../../../stack-scope--a27f--p12/evidence/v3-study.txt) · [评审](../../../stack-scope--a27f--p12/docs/review.md) |
| [P13 Blade Ledger · 基刃账本](../../../blade-ledger--a27f--p13/) | 基础系统 | 基向量交换计数和度规处理几何积、外积与反转，并用独立矩阵作用检验 | 逐步追踪几何积的符号和消项。在 44 组度规上核对 5,818 个乘积、61,618 个结合性例子，另与 SymPy 核对 192 个四元数例子。 | 独立复核通过 · <code>python blade_ledger.py examples/light-ray.json --trace --verify</code> · [演示](../../../blade-ledger--a27f--p13/evidence/light-ray.txt) · [评审](../../../blade-ledger--a27f--p13/docs/review.md) |
| [P14 末班邮路 · Last Post](../../../last-post--a27f--p14/) | 完整游戏 | 时刻表、旅行耗时和递送时间窗共同改变作者写作的故事结局 | 深夜投递中，停下来多听一句会改变换车和签收机会。遍历 914 个状态、1,644 个转移及全部 8 种收件组合结局。 | 独立复核通过 · <code>python3 -m http.server 8000 --bind 127.0.0.1</code> · [演示](../../../last-post--a27f--p14/examples/night-shift.webm) · [评审](../../../last-post--a27f--p14/docs/review.md) |
| [P15 Thin Witness · 笔画细化见证](../../../thin-witness--a27f--p15/) | 实用独立软件 | 并行子迭代细化、连通分量与孔洞跟踪、重读位图 | 将样稿的 93 个黑像素细化为 38 个，两个孔洞仍在。可重放每一步的删除凭据；统一子阶段朝向后，577 个案例与对照实现相符。 | 独立复核通过 · <code>python thinwitness.py examples/typeproof.pbm my-proof</code> · [演示](../../../thin-witness--a27f--p15/evidence/typeproof.png) · [评审](../../../thin-witness--a27f--p15/docs/review.md) |
| [P16 Life Orbit · 生命游戏轨道判别器](../../../life-orbit--a27f--p16/) | 基础系统 | 无界稀疏Life演化、平移规范形与首次重复认证 | 为灭绝、静物、振荡或平移复现出具证书。648 个初态与稠密实现逐案核对，独立评审核实第 10¹⁸ 代的绝对坐标。 | 独立复核通过 · <code>python3 orbit.py classify examples/glider.rle</code> · [演示](../../../life-orbit--a27f--p16/evidence/demo.txt) · [评审](../../../life-orbit--a27f--p16/docs/review.md) |

## 团队、环境与验证范围

一名主智能体在 Linux x86-64 上协调，实际并发上限为 7（含主智能体）。16 个项目分波交给 /root/p01 至 /root/p16 的各自负责人。P01–P04 每项都有文献与问题、方法与基线、反例与复现三份独立评审。其余项目均经过独立工程、读者或试玩评审；两款游戏另有截图盲审。评审者为 AI 智能体，未采集人类玩家或读者测试数据。

主要执行环境为 Python 3.12、Node.js 24 和 Chromium 156。游戏验证在桌面与移动尺寸的浏览器中运行；命令行、研究图表和可打印成品按各自入口验证。研究结果的实验条件、反例和未覆盖范围保存在对应项目。

[干净副本的逐项测试命令、输出与 Git 树](verification.json) · [启动环境与任务分工](startup.md) · [历史索引](../../history/36bfbe02.json) · [P05–P16 的选题来源与六个备选](candidates.json) · [共同登记回执](coordination-receipt.json) · [避重与登记恢复记录](coordination-check.md) · [研发分支](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261201-a27f6d49) · [全仓作品索引](../../catalog/README.md)

## GitHub 交付

16 个项目目录已整合至默认分支，全部已进入统一索引，共同登记已逐项更新为 completed。最终回读取自 GitHub，研发分支、默认分支和干净副本中的 16 棵项目文件树逐项相符。未完成槽位为 0。两款浏览器游戏按各自 README 在本机运行。

[逐项远端交付回执](delivery-receipt.json) · [16 项代码整合提交](https://github.com/juglanshutao-sudo/codex-random/commit/99fda350146be80da82146a9ad74183b54d60b74) · [共同登记完成记录](https://github.com/juglanshutao-sudo/codex-random/tree/0bed803496d8e1e310b903804dc8c63e1d6fb9d7/registry/20261201-a27f6d49)

# 作品与验证 · 20261202-f706594b80d9

本批 16 项已有 16 项通过独立复验。探索研发按 P01–P04 计，已通过 4/4 项。需求配额按立项时确定的 P05–P08 计，已通过 4/4 项。

[立项、归属与工具版本](START.md) · [候选与避重记录](candidates.json) · [逐项机器可读记录](release.json) · [隔离副本的终版验证命令](verification.json) · [全仓分类目录](../../catalog/README.md) · [共有登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-f706594b80d9)

## 从这里开始

| 演一场纸剧 | 亲手校一张打孔纸样 | 先走一局回弹棋 |
| --- | --- | --- |
| [![第四幕的河岸与渡灯](../../../ferry-scroll-theatre--f706594b80d9--p12/evidence/lampshade.png)](../../../ferry-scroll-theatre--f706594b80d9--p12/) | [![自定义导出的打孔纸样](../../../four-hole-rehearsal--f706594b80d9--p11/evidence/custom-guide.png)](../../../four-hole-rehearsal--f706594b80d9--p11/) | [![回弹车站接力路线](../../../rebound-stations--f706594b80d9--p16/evidence/desktop-relay.png)](../../../rebound-stations--f706594b80d9--p16/) |

看实验可先读 P04 的真实词表与保频对照。核对一项实务分析可从 P05 的两个人群占比差开始，沿输出表追到 80 个副本。

## 按项目运行

先进入项目目录再执行表中命令。Python 和 Node 等依赖及版本见各项目首页。静态网页的本机端口、纸样的纸张与倍率、研究命令的输入数据均有单独说明。

| 槽位与类别 | 作品及实际结果 | 运行命令 | 演示与独立审查 | 状态 |
| --- | --- | --- | --- | --- |
| P01 工程与科研 | [声管双探针的盲频](../../../duct-blind-bands--f706594b80d9--p01/) · 第三探头从 119 移到 100 mm 后，36 个新种子的吸声端试验中，三点法达标频点从 237/256 增至 256/256。声速和孔位同时失配时，刚壁工况可降至 0/256。 | `python study.py invert examples/pressures.csv --output run/inverted.csv` | [演示](../../../duct-blind-bands--f706594b80d9--p01/results/placement/offset-errors.png) · [评审](../../../duct-blind-bands--f706594b80d9--p01/reviews/README.md) | 已通过独立复验 |
| P02 工程与科研 | [闪射后的半升温时间](../../../flash-half-rise--f706594b80d9--p02/) · 1,088 条合成温升曲线。16 组触发偏移下，固定时钟卷积拟合的扩散率绝对相对误差 p95 为 9.94%–12.76%，联合估计时钟后降至 1.12%–2.28%。 | `python flash.py --fit-clock --offset -.0016656 --seed 0 --out flash-output` | [演示](../../../flash-half-rise--f706594b80d9--p02/evidence/joint/joint.png) · [评审](../../../flash-half-rise--f706594b80d9--p02/reviews/README.md) | 已通过独立复验 |
| P03 基础系统 | [并行复制的最短落地序列](../../../parallel-copy-floor--f706594b80d9--p03/) · 把同时寄存器赋值编译为顺序移动。在 1 至 6 个寄存器的全部 50,069 个目标上，追踪已保存副本位置的调度器均达到独立搜索的最短距离。 | `python -B copyfloor.py solve examples/double-fanout.json --distance` | [演示](../../../parallel-copy-floor--f706594b80d9--p03/evidence/v3/double-fanout.txt) · [评审](../../../parallel-copy-floor--f706594b80d9--p03/reviews/README.md) | 已通过独立复验 |
| P04 基础系统 | [词尾共享能省下多少状态](../../../lexicon-right-languages--f706594b80d9--p04/) · 用同一文件格式比较 trie 与最小无环接受器。CMUdict 8,192 词从 401,071 缩至 143,930 字节，三个位置保频对照节省 54.35%–54.54%。 | `python3 lexicon.py demo` | [演示](../../../lexicon-right-languages--f706594b80d9--p04/evidence/cmudict/files.csv) · [评审](../../../lexicon-right-languages--f706594b80d9--p04/reviews/README.md) | 已通过独立复验 |
| P05 实用软件 | [Replicate Table](../../../replicate-table--f706594b80d9--p05/) · 用同一份 DC 人口微数据的 80 组副本权重，配对估计重叠人群的占比差。示例差 −0.960 个百分点，90% 误差界 ±0.285 个百分点。 | `python3 replicate_table.py examples/data/dc_person.csv.gz --definition examples/dc_contrasts.json --report contrasts` | [演示](../../../replicate-table--f706594b80d9--p05/examples/dc_contrast_result/contrasts.csv) · [评审](../../../replicate-table--f706594b80d9--p05/reviews/README.md) | 已通过独立复验 |
| P06 实用软件 | [Tender Rewind](../../../tender-rewind--f706594b80d9--p06/) · 按历史公告重建采购日期快照。赞比亚公开例的金额由 13,363.23 变为 13,452.00 ZMW，10 项净变化都能定位源公告。 | `python rewind.py diff examples/zambia/*.json --ocid ocds-23g63a01-200502 --from 2018-12-31 --to 2019-01-21 --path /awards --format markdown` | [演示](../../../tender-rewind--f706594b80d9--p06/examples/output/zambia-diff.md) · [评审](../../../tender-rewind--f706594b80d9--p06/reviews/README.md) | 已通过独立复验 |
| P07 实用软件 | [Buoy Spectrum Check](../../../buoy-spectrum-check--f706594b80d9--p07/) · 用 NDBC 频谱积分核对波高。在 2023 年样本、40 分钟允许偏移下，两种方法都配对 12 条；保序一对一配对的波高平均绝对差为 0.00234 m，最近邻为 0.16812 m。 | `python3 -B tools/compare_strategies.py` | [演示](../../../buoy-spectrum-check--f706594b80d9--p07/evidence/v3-strategies.csv) · [评审](../../../buoy-spectrum-check--f706594b80d9--p07/reviews/README.md) | 已通过独立复验 |
| P08 实用软件 | [Choice Bank Press](../../../choice-bank-press--f706594b80d9--p08/) · 把 Moodle GIFT 题库迁到 QTI 3。第三方播放器核对原创 27 种、Moodle 26 种和小数 16 种作答。把一个评分改动 10⁻⁹ 后，六种受影响的作答都被检出。 | `python press.py convert examples/field-notes.gift -o bank.zip` | [演示](../../../choice-bank-press--f706594b80d9--p08/examples/field-notes.zip) · [评审](../../../choice-bank-press--f706594b80d9--p08/reviews/README.md) | 已通过独立复验 |
| P09 完整游戏 | [缺号前锋 · The Missing Six](../../../missing-six--f706594b80d9--p09/) · 从同一骰面分岔走棋并保留原局。评审在两个干净页面分别改选与有意收子，导出重开仍能还原两种走法。 | `python -m http.server 8009 --bind 127.0.0.1` | [演示](../../../missing-six--f706594b80d9--p09/examples/variation.json) · [评审](../../../missing-six--f706594b80d9--p09/reviews/README.md) | 已通过独立复验 |
| P10 实用软件 | [Pallet Contents Replay](../../../pallet-contents-replay--f706594b80d9--p10/) · 用 GS1 EPCIS 事件重建托盘。样例两个截点均为 5 件，区间审计仍检出 8 个序列号、11 个有来源的事件及离开后回装。 | `python3 -B compare.py examples/repack-shift.jsonld --pallet urn:epc:id:sscc:0614141.1234567890 --from 2024-01-02T08:00:00Z --to 2024-01-02T14:00:00Z --format csv` | [演示](../../../pallet-contents-replay--f706594b80d9--p10/examples/repack-difference.json) · [评审](../../../pallet-contents-replay--f706594b80d9--p10/reviews/README.md) | 已通过独立复验 |
| P11 创作工具 | [四眼穿书 · Four-Hole Rehearsal](../../../four-hole-rehearsal--f706594b80d9--p11/) · 演练 14 针、导出带中文字形的 A4 纸样并校准双轴。上次倍率为 100% 且两轴都量得 48 mm 时，建议试印 104.2%；48/51 mm 时能识别非均匀缩放。 | `python3 -m http.server 8111 --bind 127.0.0.1` | [演示](../../../four-hole-rehearsal--f706594b80d9--p11/examples/a6-right.pdf) · [评审](../../../four-hole-rehearsal--f706594b80d9--p11/reviews/README.md) | 已通过独立复验 |
| P12 视觉与交互 | [河岸最后一盏灯 · The Ferry Scroll](../../../ferry-scroll-theatre--f706594b80d9--p12/) · 手摇五幕纸剧可录下停顿和倒摇，再按原时间重演。五个停点回放逐像素吻合，六个纸带箭尖与预定轴线相差最多 0.090 mm。 | `python3 -m http.server 8012 --bind 127.0.0.1` | [演示](../../../ferry-scroll-theatre--f706594b80d9--p12/examples/crossing.ferry.json) · [评审](../../../ferry-scroll-theatre--f706594b80d9--p12/reviews/README.md) | 已通过独立复验 |
| P13 基础系统 | [借来的名字](../../../borrowed-atoms--f706594b80d9--p13/) · 在带绑定的方程中生成不可再删的冲突核，并给每种删行情况生成见证。145 个子集用于交叉检查；存在更短冲突时也能区分两种性质。 | `python3 -B atoms.py replay examples/cores/borrowed-name.nom examples/cores/borrowed-name.core.json` | [演示](../../../borrowed-atoms--f706594b80d9--p13/examples/cores/borrowed-name.core.json) · [评审](../../../borrowed-atoms--f706594b80d9--p13/reviews/README.md) | 已通过独立复验 |
| P14 完整游戏 | [没有署名的家书](../../../unsigned-kinletters--f706594b80d9--p14/) · 限量回信破译亲属称谓。十人中选两名不同收件人，90 种有序投递只有一解。每次单独移除一条线索，候选分别增至 5、18、10 种。附九页可打印游戏。 | `python3 -B play.py` | [演示](../../../unsigned-kinletters--f706594b80d9--p14/editions/letters.pdf) · [评审](../../../unsigned-kinletters--f706594b80d9--p14/reviews/README.md) | 已通过独立复验 |
| P15 实用软件 | [Parent Filing Map](../../../parent-filing-map--f706594b80d9--p15/) · 两期 GLEIF 发布的原始名录没有交集。固定 29 家机构后可比 58 个角色，14 个仅前期、36 个仅后期有证据。冲突与缺证混合时分别保留复查和来源。 | `python3 -B compare_filings.py --before-rr examples/releases/2021-11-18/rr.xml --before-exceptions examples/releases/2021-11-18/repex.xml --after-rr examples/releases/2022-02-09/rr.xml --after-exceptions examples/releases/2022-02-09/repex.xml --watchlist examples/releases/fixed-watchlist.txt` | [演示](../../../parent-filing-map--f706594b80d9--p15/demo/changes-fixed.csv) · [评审](../../../parent-filing-map--f706594b80d9--p15/reviews/README.md) | 已通过独立复验 |
| P16 完整游戏 | [回弹车站](../../../rebound-stations--f706594b80d9--p16/) · 同起同终的一对走法，在双方最佳应对下分别导致北方五手胜或六手负。3×3 棋盘至多两枚牌的 2,702 个新开局，按当前行棋方计有 1,204 胜、256 负、1,242 和。 | `python3 -B play.py` | [演示](../../../rebound-stations--f706594b80d9--p16/evidence/classroom-win.png) · [评审](../../../rebound-stations--f706594b80d9--p16/reviews/README.md) | 已通过独立复验 |

## 依据与边界

由本批主智能体负责共享登记、冻结、验证和公共整合。16 个项目各有负责人，最多六名子智能体与主智能体同时工作。P01–P04 各由三人分别核查问题与文献、方法、复现与反例。其余项目由独立评审运行正常入口并复验修订。每个首页的评审入口保留首轮问题、复验输入与提交。

七个实用软件和创作工具的需求材料如下。四个计入配额的项目直接依据美国人口普查局的副本权重、OCDS 公告合并、NDBC 海况谱和 Moodle/1EdTech 试题交换规则。其余三个另有物流标准实例、装订教学和机构母公司披露制度。采纳率与访谈数据只在项目有证据时报告。

[P05 Replicate Table](../../../replicate-table--f706594b80d9--p05/SOURCES.md) · [P06 Tender Rewind](../../../tender-rewind--f706594b80d9--p06/evidence/research.md) · [P07 Buoy Spectrum Check](../../../buoy-spectrum-check--f706594b80d9--p07/README.md) · [P08 Choice Bank Press](../../../choice-bank-press--f706594b80d9--p08/evidence/references.md) · [P10 Pallet Contents Replay](../../../pallet-contents-replay--f706594b80d9--p10/evidence/references.md) · [P11 四眼穿书 · Four-Hole Rehearsal](../../../four-hole-rehearsal--f706594b80d9--p11/evidence/research.md) · [P15 Parent Filing Map](../../../parent-filing-map--f706594b80d9--p15/evidence/research.md)

声学与热扩散测量来自模型仿真；没有硬件测量。装订与卷轴以真实下载的 PDF、矢量测尺和栅格复拼验收，未做实体打样。QTI 验证覆盖固定版本的第三方播放器，商业学习平台的整库导入未测。浏览器示例在本机运行。其余输入范围、性能与反例逐项列在项目首页。

批次工作分支为 [batch/20261202-f706594b80d9](https://github.com/juglanshutao-sudo/codex-random/tree/batch/20261202-f706594b80d9)。被审代码与复验版本可从每条规范记录和评审页追溯。

[主分支整合、共同登记与远端逐文件核对回执](remote.md)

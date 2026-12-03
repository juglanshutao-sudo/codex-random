# 批次 20261202-4870ed28 · 16 项作品

四项可复现实验、四款有需求依据的命令行软件、三件视觉或声音作品、一款完整游戏，以及四个可运行的基础系统。16 项均完成 V0–V3，初审问题和深化结果由独立评审按冻结提交复验。

## 先体验三项

- **玩一局《卒徒》**。在[游戏目录](../../../pawn-apprentice--4870ed28--p12/)运行 `python3 -m http.server 8012 --bind 127.0.0.1`，打开 `http://127.0.0.1:8012/`。走 B1→B2，打完一局后打开“训练对照”，比较同一开局被剔除一颗珠子前后的胜算。
- **翻读《四向书历》**。打开[年历 PDF](../../../cloister-almanac--4870ed28--p09/edition/book.pdf)和[折叠读数钥匙](../../../cloister-almanac--4870ed28--p09/edition/field-key.pdf)，试着读出 2 月 29 日的四象限数字。
- **听《逗音潮》**。先听[完整 FLAC](../../../comma-tide--4870ed28--p10/audio/comma-tide.flac)。如需按落点切换分轨，在[项目目录](../../../comma-tide--4870ed28--p10/)运行 `python3 -m http.server 8000 --bind 127.0.0.1`，打开 `http://127.0.0.1:8000/`。

## 项目、演示与证据

| 编号与类别 | 项目与源码 | 实际体验或实验结果 | 演示与证据 |
|---|---|---|---|
| P01 · 工程与科研 | [停表计数](../../../stop-count--4870ed28--p01/README.md) | 54 组等期望成本对照，分别核对固定样本和按成功数停表的比例风险。 | [体验](../../../stop-count--4870ed28--p01/docs/analysis.md) · [初审及终验](reviews/P01.md) |
| P02 · 工程与科研 | [配对投签簿](../../../pairflip-ledger--4870ed28--p02/README.md) | 七对样例的同一份读数，两种投签机制给出 1/8 与 25/858 两个双侧 p 值。 | [体验](../../../pairflip-ledger--4870ed28--p02/evidence/demo.json) · [初审及终验](reviews/P02.md) |
| P03 · 工程与科研 | [等努力计数林](../../../count-canopy--4870ed28--p03/README.md) | 在 17 个等努力深度找到两次排序翻转，并分别算出单次抽样少、平、多的概率。 | [体验](../../../count-canopy--4870ed28--p03/examples/DEMO.md) · [初审及终验](reviews/P03.md) |
| P04 · 工程与科研 | [周期交织](../../../period-braid--4870ed28--p04/README.md) | 逐项复算 4,096 条估计；四处理保留前三期时，两种排程分别有 6/6 与 0/6 个直接对比可估。 | [体验](../../../period-braid--4870ed28--p04/evidence/study/summary.csv) · [初审及终验](reviews/P04.md) |
| P05 · 实用软件 | [署名迁移簿](../../../byline-roll--4870ed28--p05/README.md) | 用四万枚真实 Git 提交复核身份迁移。计数及见证相同，Python 分配峰值从 10.4 MB 降至约 0.10 MB。 | [体验](../../../byline-roll--4870ed28--p05/evidence/demo.txt) · [初审及终验](reviews/P05.md) |
| P06 · 实用软件 | [测试余迹](../../../context-remnant--4870ed28--p06/README.md) | 用 coverage.py 7.12.0 重采删除测试后的覆盖。独立案例预报和实际均只失去第 10 行。 | [体验](../../../context-remnant--4870ed28--p06/evidence/impact.json) · [初审及终验](reviews/P06.md) |
| P07 · 实用软件 | [上传三联单](../../../upload-triptych--4870ed28--p07/README.md) | 同时核对 Debian 工件、清单和签名。只改包字节与修改签名正文会给出不同诊断。 | [体验](../../../upload-triptych--4870ed28--p07/evidence/v3-mixed.txt) · [初审及终验](reviews/P07.md) |
| P08 · 实用软件 | [终端能力谱](../../../cap-inheritance--4870ed28--p08/README.md) | 64 个终端条目中只选一个，原生查询从 128 次降至 2 次；可解释别名、覆盖和共享祖先。 | [体验](../../../cap-inheritance--4870ed28--p08/evidence/trace-dec.txt) · [初审及终验](reviews/P08.md) |
| P09 · 视觉与交互作品 | [四向书历](../../../cloister-almanac--4870ed28--p09/README.md) | 读一份以四象限数字编码的渡口年历。闰年 366 天可从 PDF 图元解码，并附可折的读数钥匙。 | [体验](../../../cloister-almanac--4870ed28--p09/edition/book.pdf) · [初审及终验](reviews/P09.md) |
| P10 · 视觉与交互作品 | [逗音潮](../../../comma-tide--4870ed28--p10/README.md) | 聆听纯律循环的三次音高漂移，可在 43.96 秒录音的对应落点对听主轨、参考轨与分轨。 | [体验](../../../comma-tide--4870ed28--p10/audio/comma-tide.flac) · [初审及终验](reviews/P10.md) |
| P11 · 视觉与交互作品 | [书口三景](../../../fan-edge-triptych--4870ed28--p11/README.md) | 从 36 个纸叶构成的书口观察三景；以 48 个数字视图和原尺寸试折片检验印版错位。 | [体验](../../../fan-edge-triptych--4870ed28--p11/edition/fan.gif) · [初审及终验](reviews/P11.md) |
| P12 · 完整游戏 | [卒徒](../../../pawn-apprentice--4870ed28--p12/README.md) | 亲手训练六卒棋盒。种子 1962 的同一开局在惩罚前后，模型胜算从 1/8 变为 1/6。 | [体验](../../../pawn-apprentice--4870ed28--p12/evidence/v3/desktop-audit.png) · [初审及终验](reviews/P12.md) |
| P13 · 基础系统 | [双槽迁居](../../../eviction-atlas--4870ed28--p13/README.md) | 重放任意最短或固定择路的搬迁，并逐键验证局部放置失败的极小证书。 | [体验](../../../eviction-atlas--4870ed28--p13/evidence/replay.txt) · [初审及终验](reviews/P13.md) |
| P14 · 基础系统 | [楔积演算本](../../../wedge-notebook--4870ed28--p14/README.md) | 用精确有理数演算微分形式，展开各基片的行列式贡献并追踪符号抵消。 | [体验](../../../wedge-notebook--4870ed28--p14/evidence/demo.txt) · [初审及终验](reviews/P14.md) |
| P15 · 基础系统 | [有限幂级数工坊](../../../series-foundry--4870ed28--p15/README.md) | 复算乘法逆与复合逆证书；构造共享已知系数的两个合法延拓，给出精度边界的见证。 | [体验](../../../series-foundry--4870ed28--p15/evidence/v3-demo.txt) · [初审及终验](reviews/P15.md) |
| P16 · 基础系统 | [逆栈频码](../../../stack-frequency--4870ed28--p16/README.md) | 逐字节查看 rANS 状态栈的编码与逆解，将整帧存储成本与样本熵、量化模型理想码长逐项对照。 | [体验](../../../stack-frequency--4870ed28--p16/evidence/demo.txt) · [初审及终验](reviews/P16.md) |

<details>
<summary>在各项目目录中直接运行的 16 条示例命令</summary>

| 项目目录 | 公开示例 |
|---|---|
| [stop-count--4870ed28--p01](../../../stop-count--4870ed28--p01/) | `python run.py case capped --r 1 --cap 2 --p .5 --states` |
| [pairflip-ledger--4870ed28--p02](../../../pairflip-ledger--4870ed28--p02/) | `python3 -B run.py inspect examples/observation.json --alpha 1/20` |
| [count-canopy--4870ed28--p03](../../../count-canopy--4870ed28--p03/) | `python run.py demo` |
| [period-braid--4870ed28--p04](../../../period-braid--4870ed28--p04/) | `python -B run.py schedule --treatments 5 --design williams` |
| [byline-roll--4870ed28--p05](../../../byline-roll--4870ed28--p05/) | `python -B demo.py` |
| [context-remnant--4870ed28--p06](../../../context-remnant--4870ed28--p06/) | `python -B run.py impact examples/reports/west.json examples/reports/east.json --drop-test 'test_tariff.py::test_rate[night]' --drop-test 'test_tariff.py::test_rate[storm]'` |
| [upload-triptych--4870ed28--p07](../../../upload-triptych--4870ed28--p07/) | `python3 triptych.py examples/clean/paper-folio_1.0-1_all.changes` |
| [cap-inheritance--4870ed28--p08](../../../cap-inheritance--4870ed28--p08/) | `python3 run.py examples/dec/before.ti examples/dec/after.ti --term ci-desk --term ci-locked --cap dch1 --explain` |
| [cloister-almanac--4870ed28--p09](../../../cloister-almanac--4870ed28--p09/) | `python almanac.py publish` |
| [comma-tide--4870ed28--p10](../../../comma-tide--4870ed28--p10/) | `python -B verify.py` |
| [fan-edge-triptych--4870ed28--p11](../../../fan-edge-triptych--4870ed28--p11/) | `python run.py verify` |
| [pawn-apprentice--4870ed28--p12](../../../pawn-apprentice--4870ed28--p12/) | `node examples/demo.mjs` |
| [eviction-atlas--4870ed28--p13](../../../eviction-atlas--4870ed28--p13/) | `python3 -B run.py replay examples/yard.json examples/yard.trace.json` |
| [wedge-notebook--4870ed28--p14](../../../wedge-notebook--4870ed28--p14/) | `python3 -B run.py run examples/surface.json` |
| [series-foundry--4870ed28--p15](../../../series-foundry--4870ed28--p15/) | `python3 series.py run examples/catalan.json` |
| [stack-frequency--4870ed28--p16](../../../stack-frequency--4870ed28--p16/) | `python3 run.py demo` |

</details>

## 运行与复核

在仓库根目录运行以下命令。第一条核对源码、演示、原始检查记录及版本材料。第二条将各项目复制到临时目录，实际执行 16 个项目各自的公开示例。可在命令末尾指定槽位，例如 `P02 P09 P12`。

```sh
python3 _lab/batches/20261202-4870ed28/check_release.py
python3 _lab/batches/20261202-4870ed28/check_release.py --run
```

核验工具使用 Python 3.11+。源码与各自依赖见项目 README。复验在 Linux x86-64 上使用 CPython 3.12、Node、Chromium、Git、ncurses、dpkg、sqv、coverage.py 及项目所列科学计算、音频或出版工具。研究原始表、独立判据与命令见逐项审查入口。运行 16 个示例的实测记录见[入口核验](entrypoints.txt)。

## 版本与审查责任

本批由 1 名批次主智能体、16 名项目负责人及 6 名独立评审分波执行，实际并发上限为 7（含批次负责人）。研究每项分别接受文献与命题、方法与实现、复现与反例三项独立审查。其余每项接受相应类别的独立审查，共 24 个项目与评审配对。评审后只补发布元数据、导航和《四向书历》的嵌入字体许可说明；各项目实际运行版本见下表。

| 项目 | 终验所用源代码 | 独立结论 |
|---|---|---|
| P01–P04 | [`3ed95dd6ff5f`](https://github.com/juglanshutao-sudo/codex-random/commit/3ed95dd6ff5fbd7c046d0afeb12586e3b54c3364) | [问题及文献](reviews/literature/final.md) · [方法及实现](reviews/method/final.md) · [复现及反例](reviews/reproduction/final.md) |
| P05–P08 | [`5773dd3e5752`](https://github.com/juglanshutao-sudo/codex-random/commit/5773dd3e5752bd992ac1401cca7a350446c2a535) | [真实工作流及原生对照](reviews/tools/final.md) |
| P09–P12 | [`1ebadce16c30`](https://github.com/juglanshutao-sudo/codex-random/commit/1ebadce16c30a42eeca2342f8bbb02a706778b1b) | [独立盲审与实际体验](reviews/art/final.md) |
| P13–P16 | [`7075e4e1a635`](https://github.com/juglanshutao-sudo/codex-random/commit/7075e4e1a63580c107a7b04fc90189214947ee5a) | [系统语义及独立基线](reviews/systems/final.md) |

共同登记序号为 1598–1613。[登记事务](https://github.com/juglanshutao-sudo/codex-random/commit/84b8f01a70ef8dcc94e3d4f5362eac2be8eccaf9) · [16 项首版源码检查点](https://github.com/juglanshutao-sudo/codex-random/commit/5781478bd8069e9e9443bf4ad22f028f373effce) · [选题、参照与差异](selection.md) · [发布清单](release.json) · [完整性摘要](SHA256SUMS) · [共同登记与远端交付记录](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-4870ed28)

## 证据边界

四项研究的预案结论均在声明范围内获得支持。P01 的无偏性和覆盖计算限于独立同分布的伯努利抽样；P02 的风险取决于投签机制；P03 的两项排序预测限于给定计数族；P04 的偏差与可估性取决于排程和退出设计。各对照保留原始分母、反例及失效条件。P01 的研究预案先在本机记录，P02–P04 的预案随 V1 保存；GitHub 没有提供早于全部实验的公开预登记时间戳。[预案来源与记录时间](protocols/README.md)

《四向书历》和《书口三景》已按发行的 PDF、图元及数字重建验证；实物印刷、纸张折痕和装订尚待实体打样。《逗音潮》的四方向设计比较发生在 V1 盲审后，最终播放器已做桌面与触屏复验。手机检查使用 Chromium 的移动视口与触屏模拟。实体手机、扬声器声场、个人音高听辨和实体终端硬件均未测量。

各项演示可在本地复现。工作分支为 `batch/20261202-4870ed28`，共有目录与总索引在整合提交中落盘。若需恢复某一实验，使用上表的冻结提交、项目 README 中的版本与原始输入，以及对应独立评审的复验命令。
